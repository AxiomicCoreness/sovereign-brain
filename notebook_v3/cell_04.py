# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# CELL 2: Quantize DeepInfer-132L.gguf -> Q5_K_S / Q6_K
# ==============================================================================
# Copyright (c) 2026 Clarke Yoursa Tee (AxiomicCoreness)
# Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org)
# DeepInfer model design is by Clarke Yoursa Tee
# Cell 2: Quantizes DeepInfer-132L.gguf straight to Q5_K_S or Q6_K
# (pure numpy + gguf==0.19.0, custom vectorized encoders, mmap-streamed, append-only -vN).
# Overrides: DI_SRC, DI_TRAINED, DI_NPZ, DI_OUT_DIR, DI_QUANT
import os
import sys
import gc
import re
import mmap
import shutil
import hashlib
import subprocess
import importlib.metadata
from datetime import datetime
from pathlib import Path


def log(msg):
    ts = datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"[{ts}] {msg}", flush=True)


def _ver(pkg):
    try:
        return importlib.metadata.version(pkg)
    except importlib.metadata.PackageNotFoundError:
        return None


if _ver("gguf") != "0.19.0":
    if "gguf" in sys.modules:
        raise SystemExit(
            f"gguf {_ver('gguf')} already imported - restart the kernel, then rerun this cell"
        )
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "gguf==0.19.0"],
        check=True,
    )

import numpy as np
from gguf import GGUFReader, GGUFWriter, GGMLQuantizationType as QT
from gguf.quants import dequantize

F32 = np.float32
QK_K = 256
Q5_K_TYPE_SIZE = 176
Q6_K_TYPE_SIZE = 210
Q8_0_TYPE_SIZE = 34


# ---- CUSTOM VECTORIZED NUMPY Q5_K ENCODER (176 B / 256-ELEMENT SUPER-BLOCK) ----
def quantize_row_q5_K(rows: np.ndarray) -> np.ndarray:
    rows = np.nan_to_num(
        np.ascontiguousarray(rows, dtype=F32), nan=0.0, posinf=65504.0, neginf=-65504.0
    )
    orig_shape = rows.shape
    flat_blocks = rows.reshape(-1, QK_K)
    n_blocks = flat_blocks.shape[0]
    xb = flat_blocks.reshape(n_blocks, 8, 32)

    xmin = np.minimum(0.0, np.min(xb, axis=-1))
    xmax = np.maximum(0.0, np.max(xb, axis=-1))
    sub_scales = (xmax - xmin) / 31.0
    sub_mins = -xmin

    max_sc = np.max(sub_scales, axis=-1, keepdims=True)
    max_mn = np.max(sub_mins, axis=-1, keepdims=True)

    d_f32 = np.where(max_sc > 0.0, max_sc / 63.0, 0.0)
    dmin_f32 = np.where(max_mn > 0.0, max_mn / 63.0, 0.0)
    d_f16 = d_f32.astype(np.float16)
    dmin_f16 = dmin_f32.astype(np.float16)
    d_f32 = d_f16.astype(F32)
    dmin_f32 = dmin_f16.astype(F32)

    inv_d = np.where(d_f32 > 0.0, 1.0 / d_f32, 0.0)
    inv_dm = np.where(dmin_f32 > 0.0, 1.0 / dmin_f32, 0.0)

    sc_u6 = np.clip(np.round(sub_scales * inv_d), 0, 63).astype(np.uint8)
    mn_u6 = np.clip(np.round(sub_mins * inv_dm), 0, 63).astype(np.uint8)

    eff_sc = (d_f32 * sc_u6.astype(F32))[..., None]
    eff_mn = (dmin_f32 * mn_u6.astype(F32))[..., None]
    inv_eff = np.where(eff_sc > 0.0, 1.0 / eff_sc, 0.0)

    q_u5 = np.clip(np.round((xb + eff_mn) * inv_eff), 0, 31).astype(np.uint8).reshape(n_blocks, 256)

    scales_packed = np.empty((n_blocks, 12), dtype=np.uint8)
    scales_packed[:, 0:4] = sc_u6[:, 0:4] | ((sc_u6[:, 4:8] >> 4) << 6)
    scales_packed[:, 4:8] = mn_u6[:, 0:4] | ((mn_u6[:, 4:8] >> 4) << 6)
    scales_packed[:, 8:12] = (sc_u6[:, 4:8] & 0x0F) | ((mn_u6[:, 4:8] & 0x0F) << 4)

    q_bits = q_u5.reshape(n_blocks, 8, 32)
    qh = np.zeros((n_blocks, 32), dtype=np.uint8)
    for j in range(8):
        qh |= ((q_bits[:, j, :] >> 4) & 0x01) << j

    q_pairs = q_u5.reshape(n_blocks, 4, 2, 32)
    qs = ((q_pairs[:, :, 0, :] & 0x0F) | ((q_pairs[:, :, 1, :] & 0x0F) << 4)).reshape(n_blocks, 128)

    out = np.empty((n_blocks, Q5_K_TYPE_SIZE), dtype=np.uint8)
    out[:, 0:2] = d_f16.view(np.uint8).reshape(n_blocks, 2)
    out[:, 2:4] = dmin_f16.view(np.uint8).reshape(n_blocks, 2)
    out[:, 4:16] = scales_packed
    out[:, 16:48] = qh
    out[:, 48:176] = qs

    blocks_per_row = orig_shape[-1] // QK_K
    return out.reshape(orig_shape[:-1] + (blocks_per_row * Q5_K_TYPE_SIZE,))


# ---- CUSTOM VECTORIZED NUMPY Q6_K ENCODER (210 B / 256-ELEMENT SUPER-BLOCK) ----
def quantize_row_q6_K(rows: np.ndarray) -> np.ndarray:
    rows = np.nan_to_num(
        np.ascontiguousarray(rows, dtype=F32), nan=0.0, posinf=65504.0, neginf=-65504.0
    )
    orig_shape = rows.shape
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

    q_u6 = (
        (np.clip(np.round(xb * inv_eff), -32, 31).astype(np.int16) + 32)
        .astype(np.uint8)
        .reshape(n_blocks, 256)
    )
    q_halves = q_u6.reshape(n_blocks, 2, 4, 32)
    q0, q1 = q_halves[:, :, 0, :], q_halves[:, :, 1, :]
    q2, q3 = q_halves[:, :, 2, :], q_halves[:, :, 3, :]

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
    return out.reshape(orig_shape[:-1] + (blocks_per_row * Q6_K_TYPE_SIZE,))


# ---- NaN-SAFE VECTORIZED NUMPY Q8_0 ENCODER (34 B / 32-ELEMENT BLOCK) ----
def quantize_row_q8_0(rows: np.ndarray) -> np.ndarray:
    rows = np.nan_to_num(
        np.ascontiguousarray(rows, dtype=F32), nan=0.0, posinf=65504.0, neginf=-65504.0
    )
    orig_shape = rows.shape
    flat_blocks = rows.reshape(-1, 32)
    n_blocks = flat_blocks.shape[0]
    amax = np.max(np.abs(flat_blocks), axis=-1)
    d_f16 = (amax / 127.0).astype(np.float16)
    d_f32 = d_f16.astype(F32)
    inv_d = np.where(d_f32 > 0.0, 1.0 / d_f32, 0.0)
    q_i8 = np.clip(np.round(flat_blocks * inv_d[:, None]), -127, 127).astype(np.int8)

    out = np.empty((n_blocks, Q8_0_TYPE_SIZE), dtype=np.uint8)
    out[:, 0:2] = d_f16.view(np.uint8).reshape(n_blocks, 2)
    out[:, 2:34] = q_i8.view(np.uint8)

    blocks_per_row = orig_shape[-1] // 32
    return out.reshape(orig_shape[:-1] + (blocks_per_row * Q8_0_TYPE_SIZE,))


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


# ---- 0. LOCATE: DeepInfer-132L.gguf, trained .npz, and output directory ----
TARGET_QUANT = os.environ.get("DI_QUANT", "Q5_K_S").upper()

if os.environ.get("DI_OUT_DIR"):
    OUT_DIR = Path(os.environ["DI_OUT_DIR"]).expanduser()
elif os.path.isdir("/work/out"):
    OUT_DIR = Path("/work/out")
else:
    OUT_DIR = Path("/work")
OUT_DIR.mkdir(parents=True, exist_ok=True)

_stu = [
    p
    for p in _find(["DeepInfer-132L*.gguf", "Ink2-uad-F16*.gguf"])
    if "Q5" not in p.name and "Q6" not in p.name
]
if os.environ.get("DI_SRC"):
    STU = Path(os.environ["DI_SRC"]).expanduser()
elif _stu:
    STU = max(_stu, key=lambda q: q.stat().st_size)
else:
    raise SystemExit("DeepInfer-132L.gguf not found under /work/out or /work - set DI_SRC")

if not STU.is_file():
    raise FileNotFoundError(f"{STU} not found - nothing written")

# Locate trained .npz (ignores boolean flag strings like DI_TRAINED="1")
_npz_env = os.environ.get("DI_NPZ") or os.environ.get("DI_TRAINED")
if _npz_env and _npz_env.strip().lower() in {"1", "true", "yes", "on"}:
    _npz_env = None

_npzs = sorted(
    _find(["DI-132L*trained*.npz", "*ink2unc*trained*.npz", "*trained*.npz"]),
    key=lambda p: p.stat().st_mtime,
)
NPZ = Path(_npz_env).expanduser() if _npz_env else (_npzs[-1] if _npzs else None)
if NPZ is None or not NPZ.is_file():
    raise FileNotFoundError(f"Trained NPZ not found: {NPZ}; run Cell 1")

trained_map = {}
with np.load(str(NPZ), allow_pickle=False) as z:
    for key in z.files:
        trained_map[key] = z[key].astype(F32)
log(f"Loaded {len(trained_map)} trained float32 tensors from {NPZ.name}")

# Append-only output naming (-vN via .tmp then os.replace)
_base = f"DI-132L-{TARGET_QUANT}"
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


def get_quant_info(nm, shape, target_quant="Q5_K_S"):
    if len(shape) == 1 or nm.endswith(".bias") or ("norm" in nm):
        return QT.F32, shape, int(np.prod(shape) * 4)
    elif ("token_embd" in nm) or (nm == "output.weight"):
        b_shape = (*shape[:-1], (shape[-1] // 32) * Q8_0_TYPE_SIZE)
        return QT.Q8_0, b_shape, int(np.prod(b_shape))
    elif shape[-1] % QK_K == 0:
        if target_quant == "Q6_K":
            b_shape = (*shape[:-1], (shape[-1] // QK_K) * Q6_K_TYPE_SIZE)
            return QT.Q6_K, b_shape, int(np.prod(b_shape))
        b_shape = (*shape[:-1], (shape[-1] // QK_K) * Q5_K_TYPE_SIZE)
        return QT.Q5_K, b_shape, int(np.prod(b_shape))
    elif shape[-1] % 32 == 0:
        b_shape = (*shape[:-1], (shape[-1] // 32) * Q8_0_TYPE_SIZE)
        return QT.Q8_0, b_shape, int(np.prod(b_shape))
    else:
        return QT.F16, shape, int(np.prod(shape) * 2)


def _get_out_file(w):
    fout = getattr(w, "fout", None)
    if isinstance(fout, list):
        return fout[0]
    return fout


# ---- 1. INITIALIZE GGUF WRITER & WRITE HEADER / KV / TENSOR INFOS ----
reader = GGUFReader(str(STU), "r")

arch = "qwen2"
if "general.architecture" in reader.fields:
    f_arch = reader.fields["general.architecture"]
    arch = bytes(f_arch.parts[f_arch.data[-1]]).decode("utf-8", errors="ignore")

writer = GGUFWriter(str(TMP), arch=arch)
writer.data_alignment = 32

ftype_code = 18 if TARGET_QUANT == "Q6_K" else 16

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

expected_bytes_map = {}
for t in reader.tensors:
    nm = t.name
    shape = tuple(int(d) for d in t.shape[::-1])
    dtype, b_shape, size = get_quant_info(nm, shape, TARGET_QUANT)
    expected_bytes_map[nm] = size
    if dtype == QT.F32:
        writer.add_tensor_info(nm, shape, np.dtype(np.float32), size)
    elif dtype == QT.F16:
        writer.add_tensor_info(nm, shape, np.dtype(np.float16), size)
    else:
        writer.add_tensor_info(nm, b_shape, np.dtype(np.uint8), size, raw_dtype=dtype)

writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_ti_data_to_file()

f = _get_out_file(writer)
align = writer.data_alignment
pad = (align - (f.tell() % align)) % align
if pad:
    f.write(b"\x00" * pad)

# ---- 2. STREAM QUANTIZED TENSOR PAYLOADS ----
n_tensors = len(reader.tensors)
n_replaced = 0
counts_out = {}

for idx, t in enumerate(reader.tensors):
    nm = t.name
    if nm in trained_map:
        w = trained_map[nm]
        n_replaced += 1
    else:
        w = dequantize(t.data, t.tensor_type).astype(F32)

    shape = w.shape
    dtype, _, exp_size = get_quant_info(nm, shape, TARGET_QUANT)

    if dtype == QT.F32:
        raw_bytes = np.ascontiguousarray(w, dtype=np.float32).tobytes()
        lbl = "F32"
    elif dtype == QT.F16:
        raw_bytes = np.ascontiguousarray(w, dtype=np.float16).tobytes()
        lbl = "F16"
    elif dtype == QT.Q8_0:
        raw_bytes = quantize_row_q8_0(w).tobytes()
        lbl = "Q8_0"
    elif dtype == QT.Q6_K:
        raw_bytes = quantize_row_q6_K(w).tobytes()
        lbl = "Q6_K"
    else:
        raw_bytes = quantize_row_q5_K(w).tobytes()
        lbl = "Q5_K_S"

    assert len(raw_bytes) == exp_size, f"{nm}: byte len {len(raw_bytes)} != expected {exp_size}"
    f.write(raw_bytes)
    pad = (align - (len(raw_bytes) % align)) % align
    if pad:
        f.write(b"\x00" * pad)

    counts_out[lbl] = counts_out.get(lbl, 0) + 1
    del w, raw_bytes

    if (idx + 1) % 40 == 0 or (idx + 1) == n_tensors:
        drop_pages(reader)
        gc.collect()
        log(f"Quantized & Streamed {idx + 1}/{n_tensors} tensors...")

f.flush()
os.fsync(f.fileno())
f.close()
if isinstance(getattr(writer, "fout", None), list):
    writer.fout.clear()
else:
    writer.fout = None

drop_pages(reader)
del reader
gc.collect()

os.replace(str(TMP), str(FINAL))

digest = hashlib.sha256()
with open(FINAL, "rb") as hf:
    while chunk := hf.read(16 * 1024 * 1024):
        digest.update(chunk)
FILE_SHA256 = digest.hexdigest()

log(f"Replaced {n_replaced} tensors from {NPZ.name} | output mix: {counts_out}")
log(f"[OK] Exported {FINAL} ({gb(FINAL.stat().st_size)})")
log(f"sha256 {FINAL.name}: {FILE_SHA256}")

os.environ["DI_TRAINED"] = "1"
log("DI_TRAINED=1 set (after successful hash)")
