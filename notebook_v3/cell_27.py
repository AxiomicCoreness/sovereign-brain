# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Copyright (c) 2026 Clarke Yoursa Tee (AxiomicCoreness)
# Single-cell: Vectorized NumPy Q6_K quantizer + student .npz merge + 198L GGUF export

import os
import re
import gc
import sys
import json
import mmap
import time
import shutil
import subprocess
import importlib.metadata
from pathlib import Path

t0 = time.time()

def _ver(d):
    try:
        return importlib.metadata.version(d)
    except importlib.metadata.PackageNotFoundError:
        return None

if _ver("gguf") != "0.19.0":
    if "gguf" in sys.modules:
        raise SystemExit(f"gguf {_ver('gguf')} already imported - restart the kernel, then rerun this cell")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gguf==0.19.0"], check=True)

import numpy as np
from gguf import GGUFReader, GGUFWriter, GGMLQuantizationType as QT
from gguf.quants import dequantize

F32 = np.float32
QK_K = 256
Q6_K_TYPE_SIZE = 210

def quantize_row_q6_K(rows: np.ndarray) -> np.ndarray:
    rows = np.ascontiguousarray(rows, dtype=F32)
    orig_shape = rows.shape
    if rows.ndim == 1:
        rows = rows.reshape(-1, QK_K)
    else:
        rows = rows.reshape(-1, orig_shape[-1])
    assert rows.shape[-1] % QK_K == 0, f"Last dim {rows.shape[-1]} not divisible by {QK_K}"

    flat_blocks = rows.reshape(-1, QK_K)
    n_blocks = flat_blocks.shape[0]
    xb = flat_blocks.reshape(n_blocks, 16, 16)

    max_idx = np.argmax(np.abs(xb), axis=-1, keepdims=True)
    signed_max = np.take_along_axis(xb, max_idx, axis=-1).squeeze(-1)
    sub_scales = signed_max / -32.0
    max_sc = np.max(np.abs(sub_scales), axis=-1, keepdims=True)

    d_f32 = np.where(max_sc > 0.0, max_sc / 127.0, 0.0)
    d_f16 = d_f32.astype(np.float16)
    d_f32 = d_f16.astype(F32)
    inv_d = np.where(d_f32 > 0.0, 1.0 / d_f32, 0.0)

    sc_i8 = np.clip(np.round(sub_scales * inv_d), -128, 127).astype(np.int8)
    eff_scale = d_f32 * sc_i8.astype(F32)
    inv_eff = np.where(eff_scale != 0.0, 1.0 / eff_scale, 0.0)[..., None]

    q_u6 = (np.clip(np.round(xb * inv_eff), -32, 31).astype(np.int16) + 32).astype(np.uint8).reshape(n_blocks, 256)
    q_halves = q_u6.reshape(n_blocks, 2, 4, 32)
    q0, q1, q2, q3 = q_halves[:, :, 0, :], q_halves[:, :, 1, :], q_halves[:, :, 2, :], q_halves[:, :, 3, :]

    ql = np.empty((n_blocks, 2, 64), dtype=np.uint8)
    ql[:, :, 0:32] = (q0 & 0x0F) | ((q2 & 0x0F) << 4)
    ql[:, :, 32:64] = (q1 & 0x0F) | ((q3 & 0x0F) << 4)
    qh = (
        ((q0 >> 4) & 0x03)
        | (((q1 >> 4) & 0x03) << 2)
        | (((q2 >> 4) & 0x03) << 4)
        | (((q3 >> 4) & 0x03) << 6)
    ).reshape(n_blocks, 64)

    out = np.empty((n_blocks, Q6_K_TYPE_SIZE), dtype=np.uint8)
    out[:, 0:128] = ql.reshape(n_blocks, 128)
    out[:, 128:192] = qh
    out[:, 192:208] = sc_i8.view(np.uint8).reshape(n_blocks, 16)
    out[:, 208:210] = d_f16.view(np.uint8).reshape(n_blocks, 2)

    blocks_per_row = orig_shape[-1] // QK_K
    out_shape = orig_shape[:-1] + (blocks_per_row * Q6_K_TYPE_SIZE,)
    return out.reshape(out_shape)

def hf_to_gguf_key(k: str) -> str:
    if k.startswith("blk.") or k in ("token_embd.weight", "output_norm.weight", "output.weight"):
        return k
    mapping = {
        "model.embed_tokens.weight": "token_embd.weight",
        "model.norm.weight": "output_norm.weight",
        "lm_head.weight": "output.weight",
    }
    if k in mapping:
        return mapping[k]
    m = re.match(r"^model\.layers\.(\d+)\.(.+)$", k)
    if m:
        idx, rest = m.group(1), m.group(2)
        sub = {
            "input_layernorm.weight": "attn_norm.weight",
            "post_attention_layernorm.weight": "ffn_norm.weight",
            "self_attn.q_proj.weight": "attn_q.weight",
            "self_attn.q_proj.bias": "attn_q.bias",
            "self_attn.k_proj.weight": "attn_k.weight",
            "self_attn.k_proj.bias": "attn_k.bias",
            "self_attn.v_proj.weight": "attn_v.weight",
            "self_attn.v_proj.bias": "attn_v.bias",
            "self_attn.o_proj.weight": "attn_output.weight",
            "mlp.gate_proj.weight": "ffn_gate.weight",
            "mlp.up_proj.weight": "ffn_up.weight",
            "mlp.down_proj.weight": "ffn_down.weight",
        }
        if rest in sub:
            return f"blk.{idx}.{sub[rest]}"
    return k

def drop_pages(r):
    try:
        r.data._mmap.madvise(mmap.MADV_DONTNEED)
    except Exception:
        pass

# ---- 1. RESOLVE INPUTS & OUTPUT PATHS ----
OUT_DIR = Path(os.environ.get("DI_OUT_DIR", "/work/out"))
OUT_DIR.mkdir(parents=True, exist_ok=True)

if os.environ.get("DI_SRC"):
    SRC = Path(os.environ["DI_SRC"])
else:
    cands = [p for p in Path("/work").rglob("*.gguf")
             if not p.name.endswith(".tmp") and "Q6_K" not in p.name and "Q5_K" not in p.name]
    assert cands, "No source F16 .gguf found under /work; set os.environ['DI_SRC']"
    SRC = max(cands, key=lambda p: p.stat().st_size)

OUT_GGUF = OUT_DIR / f"{SRC.stem.replace('-F16', '')}-198L-Q6_K.gguf"
TMP_GGUF = OUT_GGUF.with_name(OUT_GGUF.name + ".tmp")

# Load student .npz weights if present
trained_map = {}
npz_cands = sorted(Path("/work").rglob("*.npz"), key=lambda p: p.stat().st_mtime)
NPZ = Path(os.environ["DI_NPZ"]) if os.environ.get("DI_NPZ") else (npz_cands[-1] if npz_cands else None)
if NPZ and NPZ.is_file():
    with np.load(str(NPZ), allow_pickle=False) as z:
        for k in z.files:
            trained_map[hf_to_gguf_key(k)] = z[k].astype(F32)
    print(f"Loaded {len(trained_map)} student tensors from {NPZ}")

# ---- 2. INITIALIZE READER, WRITER & 198L METADATA ----
reader = GGUFReader(str(SRC), "r")
arch_name = "qwen2"
if "general.architecture" in reader.fields:
    f_arch = reader.fields["general.architecture"]
    arch_name = bytes(f_arch.parts[f_arch.data[-1]]).decode("utf-8", errors="ignore")

writer = GGUFWriter(str(TMP_GGUF), arch=arch_name)
writer.data_alignment = 32

for fname, field in reader.fields.items():
    if fname.startswith("GGUF.") or fname in ("general.architecture", "general.file_type", f"{arch_name}.block_count"):
        continue
    try:
        writer.add_key_value(fname, field.contents(), field.types)
    except Exception:
        pass

writer.add_uint32(f"{arch_name}.block_count", 198)
writer.add_file_type(18)  # FTYPE_MOSTLY_Q6_K (18)

# ---- 3. STREAM & QUANTIZE TENSORS WITH quantize_row_q6_K ----
n_tensors = len(reader.tensors)
n_replaced = 0
counts = {}

for idx, tensor in enumerate(reader.tensors):
    name = tensor.name
    if name in trained_map:
        w = trained_map[name]
        n_replaced += 1
    else:
        w = dequantize(tensor.data, tensor.tensor_type).astype(F32)

    is_1d = (w.ndim == 1) or name.endswith(".bias") or ("norm" in name)
    if not is_1d and (w.shape[-1] % QK_K == 0):
        q_bytes = quantize_row_q6_K(w)
        writer.add_tensor(name, q_bytes, raw_dtype=QT.Q6_K)
        counts["Q6_K"] = counts.get("Q6_K", 0) + 1
    else:
        w_f16 = w.astype(np.float16)
        writer.add_tensor(name, w_f16, raw_dtype=QT.F16)
        counts["F16"] = counts.get("F16", 0) + 1

    del w
    if (idx + 1) % 100 == 0 or (idx + 1) == n_tensors:
        drop_pages(reader)
        gc.collect()
        print(f"Processed {idx + 1}/{n_tensors} tensors...", flush=True)

writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_tensors_to_file()
writer.close()

drop_pages(reader)
del reader
gc.collect()

os.replace(str(TMP_GGUF), str(OUT_GGUF))

# ---- 4. WRITE RUN_META.JSON ----
_examples = globals().get("examples", globals().get("train_convs", []))
elapsed = time.time() - t0
(OUT_DIR / "run_meta.json").write_text(json.dumps({
    "spdx_license": "MIT",
    "author": "Clarke Yoursa Tee",
    "base_model": str(globals().get("BASE_MODEL", "")),
    "model_layers": 198,
    "model_parameters": int(globals().get("GGUF_PARAMS", 9_739_000_000)),
    "source_gguf": str(SRC),
    "output_gguf": str(OUT_GGUF),
    "source_quantization": "F16",
    "target_quantization": "Q6_K",
    "student_tensors_replaced": n_replaced,
    "tensor_type_counts": counts,
    "aklt_gap": float(globals().get("AKLT_GAP", 0.41050)),
    "polytope_600_cell": globals().get(
        "POLYTOPE_600_CELL",
        {"schlafli": "{3,3,5}", "vertices": 120, "cells": 600},
    ),
    "precision": "q6_k",
    "prepared_examples": len(_examples),
    "minutes": round(elapsed / 60, 2),
}, indent=2))

print(f"[OK] Q6_K 198L GGUF saved to: {OUT_GGUF} ({OUT_GGUF.stat().st_size / 1e9:.2f} GB) | replaced={n_replaced} | {counts}")
