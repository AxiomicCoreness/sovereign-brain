# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# ==============================================================================
# File: ink2_cell2_quantize_and_audit.txt
# Purpose: Stream-quantize /work/out/Ink2-uad-F16.gguf + trained student .npz
#          into Q6_K (or Q4_K_M / Q5_K_S) using gguf==0.19.0, audit train_convs,
#          and plot tensor shapes & inference memory footprint.
# ==============================================================================
import os
import sys
import gc
import re
import mmap
import shutil
import subprocess
import importlib.metadata
from datetime import datetime
from pathlib import Path

def log(msg):
    print(f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {msg}", flush=True)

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
import pandas as pd
import matplotlib.pyplot as plt
from gguf import GGUFReader, GGUFWriter, GGMLQuantizationType as QT
from gguf.quants import dequantize, quantize

F32 = np.float32

def gb(n):
    return f"{n / 1e9:.3f} GB ({n / 1024 ** 3:.3f} GiB)"

def drop_pages(r):
    try:
        r.data._mmap.madvise(mmap.MADV_DONTNEED)
    except Exception:
        pass

def _find(pats):
    seen, out = set(), []
    for root in ("/work/out", "/work", "/datasets", "/root", "/home"):
        if not os.path.isdir(root):
            continue
        for pat in pats:
            for p in Path(root).rglob(pat):
                rp = p.resolve()
                if rp in seen or not p.is_file() or p.name.endswith(".tmp"):
                    continue
                seen.add(rp)
                out.append(p)
    return out

def hf_to_gguf_key(k: str) -> str:
    """Normalize Hugging Face tensor names to GGUF blk.N.* names if needed."""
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
        layer_idx, rest = m.group(1), m.group(2)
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
            return f"blk.{layer_idx}.{sub[rest]}"
    return k

# ---- 0. CONFIGURATION & LOCATE SOURCE GGUF + TRAINED .NPZ ----
# Target quantization profile: "Q6_K" (highest accuracy) or "Q4_K_M" (fastest/smallest)
TARGET_QUANT = os.environ.get("DI_QUANT", "Q6_K").upper()

OUT_DIR = Path(os.environ["DI_OUT_DIR"]) if os.environ.get("DI_OUT_DIR") else (
    Path("/work/out") if os.path.isdir("/work/out") else Path("/work")
)

_stu = [p for p in _find(["Ink2-uad-F16*.gguf", "DeepInfer-132L*.gguf"])
        if not any(q in p.name for q in ("Q4", "Q5", "Q6"))]
if os.environ.get("DI_SRC"):
    STU = Path(os.environ["DI_SRC"])
elif _stu:
    STU = max(_stu, key=lambda q: q.stat().st_size)
else:
    raise SystemExit("Source F16 GGUF not found under /work/out or /work - set DI_SRC")

if not STU.is_file():
    raise FileNotFoundError(f"{STU} not found - nothing written")

# Load trained student .npz (supports DI_NPZ override or auto-discovery)
trained_map = {}
_npzs = sorted(_find(["*student*.npz", "*trained*.npz"]), key=lambda p: p.stat().st_mtime)
NPZ = Path(os.environ["DI_NPZ"]) if os.environ.get("DI_NPZ") else (_npzs[-1] if _npzs else None)

sampled_shapes = []
if NPZ and NPZ.is_file():
    with np.load(str(NPZ), allow_pickle=False) as z:
        for k in z.files:
            gguf_k = hf_to_gguf_key(k)
            arr = z[k].astype(F32)
            trained_map[gguf_k] = arr
            if len(sampled_shapes) < 16:
                sampled_shapes.append((gguf_k.split(".")[-2] if "." in gguf_k else gguf_k, arr.shape, int(np.prod(arr.shape))))
    log(f"Loaded {len(trained_map)} trained float32 tensors from {NPZ.name}")

# Append-only output naming (-vN via .tmp then os.replace)
_base = f"Ink2-uad-{TARGET_QUANT}"
FINAL = OUT_DIR / f"{_base}.gguf"
_n = 2
while FINAL.exists() or FINAL.with_name(FINAL.name + ".tmp").exists():
    FINAL = OUT_DIR / f"{_base}-v{_n}.gguf"
    _n += 1
TMP = FINAL.with_name(FINAL.name + ".tmp")

free = shutil.disk_usage(FINAL.parent).free
if free < 2e9:
    raise OSError(f"free disk {gb(free)} < 2 GB - nothing written")

log(f"student {STU} ({gb(STU.stat().st_size)})")
log(f"output  {FINAL} | target={TARGET_QUANT} | free disk {gb(free)}")

# ---- 1. INITIALIZE GGUF WRITER & COPY METADATA ----
reader = GGUFReader(str(STU), "r")

arch = "qwen2"
if "general.architecture" in reader.fields:
    f_arch = reader.fields["general.architecture"]
    arch = bytes(f_arch.parts[f_arch.data[-1]]).decode("utf-8", errors="ignore")

writer = GGUFWriter(str(TMP), arch=arch)
writer.data_alignment = 32  # 32-byte alignment for zero-copy Metal/CPU mmap speed

ftype_code = {"Q4_K_M": 15, "Q5_K_S": 16, "Q6_K": 18}.get(TARGET_QUANT, 18)

copied_kv, skipped_kv = 0, 0
for fname, field in reader.fields.items():
    if fname.startswith("GGUF.") or fname == "general.architecture":
        continue
    try:
        if fname == "general.file_type":
            writer.add_file_type(ftype_code)
        elif fname == "general.quantization_version":
            writer.add_quantization_version(2)
        else:
            writer.add_key_value(fname, field.contents(), field.types)
        copied_kv += 1
    except Exception:
        skipped_kv += 1

log(f"Metadata copied: {copied_kv} keys ({skipped_kv} skipped) | arch={arch} | align=32B")

# ---- 2. STREAM TENSORS -> TARGET QUANTIZATION ----
n_tensors = len(reader.tensors)
n_replaced = 0
counts_out = {}

for idx, t in enumerate(reader.tensors):
    name = t.name
    if name in trained_map:
        w = trained_map[name]
        n_replaced += 1
    else:
        w = dequantize(t.data, t.tensor_type).astype(F32)

    if len(sampled_shapes) < 16:
        sampled_shapes.append((name[-22:], w.shape, int(np.prod(w.shape))))

    is_1d = (len(w.shape) == 1) or name.endswith(".bias") or ("norm" in name)
    is_head_or_embd = ("token_embd" in name) or (name == "output.weight")

    if is_1d:
        out_arr = w.astype(F32)
        out_qt = QT.F32
    elif is_head_or_embd:
        out_arr = quantize(w, QT.Q8_0)
        out_qt = QT.Q8_0
    elif TARGET_QUANT == "Q6_K":
        out_arr = quantize(w, QT.Q6_K)
        out_qt = QT.Q6_K
    elif TARGET_QUANT == "Q4_K_M":
        # Q4_K_M uses Q6_K on attention V and FFN down projections for stability
        if "attn_v" in name or "ffn_down" in name:
            out_arr = quantize(w, QT.Q6_K)
            out_qt = QT.Q6_K
        else:
            out_arr = quantize(w, QT.Q4_K)
            out_qt = QT.Q4_K
    else:
        out_arr = quantize(w, QT.Q5_K)
        out_qt = QT.Q5_K

    writer.add_tensor(name, out_arr, raw_dtype=out_qt)
    counts_out[out_qt.name] = counts_out.get(out_qt.name, 0) + 1

    del w, out_arr
    if (idx + 1) % 80 == 0 or (idx + 1) == n_tensors:
        drop_pages(reader)
        gc.collect()
        log(f"Quantized {idx + 1}/{n_tensors} tensors...")

log("Writing GGUF header, KV metadata, and tensor payload to .tmp...")
writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_tensors_to_file()
writer.close()

drop_pages(reader)
del reader
gc.collect()

os.replace(str(TMP), str(FINAL))
log(f"[OK] Written {FINAL} | {gb(FINAL.stat().st_size)} | replaced={n_replaced} | types={counts_out}")

# ---- 3. CLEAN TRAIN_CONVS SUMMARY AUDIT (IF DEFINED IN KERNEL) ----
if "train_convs" in globals() and train_convs:
    summary = pd.DataFrame([
        {
            "i": i,
            "turns": len(c),
            "chars": sum(len(m["content"]) for m in c),
        }
        for i, c in enumerate(train_convs)
    ])
    print(f"train_convs: {len(summary)} convs | mean chars {np.mean(summary['chars']):.0f} | max {int(summary['chars'].max()):,}")

# ---- 4. MATPLOTLIB TENSOR SHAPE & INFERENCE FOOTPRINT ----
if sampled_shapes:
    labels = [s[0] for s in sampled_shapes][::-1]
    shapes = [s[1] for s in sampled_shapes][::-1]
    m_params = [s[2] / 1e6 for s in sampled_shapes][::-1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

    bars = ax1.barh(labels, m_params, color="#2563eb")
    ax1.set_xlabel("Parameters per Tensor (Millions)")
    ax1.set_title("Sampled Student Tensor Shapes")
    ax1.grid(axis="x", linestyle="--", alpha=0.5)
    for bar, shp in zip(bars, shapes):
        ax1.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                 f"{shp}", va="center", fontsize=8)
    ax1.set_xlim(0, max(m_params) * 1.38)

    src_gb = STU.stat().st_size / 1e9
    out_gb = FINAL.stat().st_size / 1e9
    est_q4_gb = src_gb * (4.85 / 16.0)
    kv_gb = 2.4

    cats = ["Source F16", f"Built {TARGET_QUANT}", "Est. Q4_K_M"]
    w_vals = [src_gb, out_gb, est_q4_gb]
    kv_vals = [kv_gb, kv_gb, kv_gb]

    x = np.arange(len(cats))
    ax2.bar(x, kv_vals, width=0.48, bottom=w_vals, label="KV Cache (~8k ctx)", color="#d97706")
    ax2.axhline(24, color="#dc2626", linestyle="--", linewidth=1.2, label="24 GB VRAM Limit")
    ax2.set_xticks(x)
    ax2.set_xticklabels(cats)
    ax2.set_ylabel("Memory Footprint (GB)")
    ax2.set_title("Inference Memory Scaling")
    ax2.legend(loc="upper right", fontsize=8)
    ax2.grid(axis="y", linestyle="--", alpha=0.5)
    for i, (w, kv) in enumerate(zip(w_vals, kv_vals)):
        ax2.text(i, w + kv + 0.7, f"{w + kv:.1f} GB", ha="center", fontweight="bold", fontsize=9)
    ax2.set_ylim(0, max(w_vals) + 8)
    plt.tight_layout()
    plot_path = OUT_DIR / f"ink2_{TARGET_QUANT.lower()}_shape_audit.png"
    plt.savefig(plot_path, dpi=150)
    plt.show()
    log(f"Saved diagnostic plot to {plot_path}")
