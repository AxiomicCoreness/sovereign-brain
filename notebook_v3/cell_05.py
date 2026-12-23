# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

import os
import sys
import gc
import mmap
import shutil
import hashlib
import subprocess
import tempfile
import zipfile
import struct
from datetime import datetime
from pathlib import Path
import numpy as np

def log(msg):
    ts = datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"[{ts}] {msg}", flush=True)

try:
    import gguf
    from gguf import GGUFReader, GGUFWriter, GGMLQuantizationType as QT, GGUFValueType
    from gguf.quants import dequantize
except ModuleNotFoundError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gguf==0.19.0"], check=True)
    import gguf
    from gguf import GGUFReader, GGUFWriter, GGMLQuantizationType as QT, GGUFValueType
    from gguf.quants import dequantize

F32 = np.float32
QK_K = 256
Q5_K_TYPE_SIZE = 176
Q6_K_TYPE_SIZE = 210
Q8_0_TYPE_SIZE = 34

# ==========================================
# 1. NPZ SIDECAR (Reader)
# ==========================================
class NPZReader:
    def __init__(self, path):
        self.path = Path(path)
        if not self.path.is_file():
            raise FileNotFoundError(f"NPZ file not found: {self.path}")
        self._zip = zipfile.ZipFile(self.path, "r")
        self._namelist = set(self._zip.namelist())
        self._temp_dir = tempfile.mkdtemp(prefix="npz_read_")
        self.files = [f[:-4] for f in self._zip.namelist() if f.endswith(".npy")]

    def __enter__(self): return self
    def __exit__(self, exc_type, exc_val, exc_tb): self.close()
    def __contains__(self, key): return f"{key}.npy" in self._namelist

    def __getitem__(self, key):
        npy_key = f"{key}.npy"
        if npy_key not in self._namelist:
            raise KeyError(f"Array '{key}' not found in {self.path.name}")
        temp_path = Path(self._temp_dir) / npy_key
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        with self._zip.open(npy_key, "r") as f, open(temp_path, "wb") as out:
            shutil.copyfileobj(f, out, length=16 * 1024 * 1024)
        try:
            return np.load(temp_path, mmap_mode="r", allow_pickle=False)
        except ValueError:
            return np.load(temp_path, allow_pickle=True)

    def release(self, key, arr):
        mm = getattr(arr, "_mmap", None)
        if mm is not None:
            try: mm.madvise(mmap.MADV_DONTNEED)
            except Exception: pass
            del arr
            gc.collect()
            try: mm.close()
            except BufferError: pass
        temp_path = Path(self._temp_dir) / f"{key}.npy"
        if temp_path.exists():
            try: temp_path.unlink()
            except OSError: pass

    def close(self):
        self._zip.close()
        if os.path.exists(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)


# ==========================================
# 2. QUANTIZATION FUNCTIONS (FULLY EXPANDED)
# ==========================================
def quantize_row_q5_K(rows: np.ndarray) -> np.ndarray:
    rows = np.nan_to_num(np.ascontiguousarray(rows, dtype=F32), nan=0.0, posinf=65504.0, neginf=-65504.0)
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


def quantize_row_q6_K(rows: np.ndarray) -> np.ndarray:
    rows = np.nan_to_num(np.ascontiguousarray(rows, dtype=F32), nan=0.0, posinf=65504.0, neginf=-65504.0)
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

    q_u6 = (np.clip(np.round(xb * inv_eff), -32, 31).astype(np.int16) + 32).astype(np.uint8).reshape(n_blocks, 256)
    q_halves = q_u6.reshape(n_blocks, 2, 4, 32)
    q0, q1 = q_halves[:, :, 0, :], q_halves[:, :, 1, :]
    q2, q3 = q_halves[:, :, 2, :], q_halves[:, :, 3, :]

    ql = np.empty((n_blocks, 2, 64), dtype=np.uint8)
    ql[:, :, 0:32] = (q0 & 0x0F) | ((q2 & 0x0F) << 4)
    ql[:, :, 32:64] = (q1 & 0x0F) | ((q3 & 0x0F) << 4)
    
    qh = (((q0 >> 4) & 0x03) | (((q1 >> 4) & 0x03) << 2) | (((q2 >> 4) & 0x03) << 4) | (((q3 >> 4) & 0x03) << 6)).reshape(n_blocks, 64)

    out = np.empty((n_blocks, Q6_K_TYPE_SIZE), dtype=np.uint8)
    out[:, 0:128] = ql.reshape(n_blocks, 128)
    out[:, 128:192] = qh
    out[:, 192:208] = sc_i8.view(np.uint8).reshape(n_blocks, 16)
    out[:, 208:210] = d_f16.view(np.uint8).reshape(n_blocks, 2)

    blocks_per_row = orig_shape[-1] // QK_K
    return out.reshape(orig_shape[:-1] + (blocks_per_row * Q6_K_TYPE_SIZE,))


def quantize_row_q8_0(rows: np.ndarray) -> np.ndarray:
    rows = np.nan_to_num(np.ascontiguousarray(rows, dtype=F32), nan=0.0, posinf=65504.0, neginf=-65504.0)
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


# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================
def gb(n):
    return f"{n / 1e9:.3f} GB ({n / 1024 ** 3:.3f} GiB)"

def drop_pages(r):
    try: r.data._mmap.madvise(mmap.MADV_DONTNEED)
    except Exception: pass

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


# ==========================================
# 4. EXECUTION
# ==========================================
if __name__ == "__main__":
    TARGET_QUANT = os.environ.get("DI_QUANT", "Q5_K_S").upper()
    OUT_DIR = Path("/work/out")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    STU = OUT_DIR / "DeepInfer-132L.gguf"
    
    # Changed this to point to the file in your screenshot
    NPZ = OUT_DIR / "merged_frozen_state.npz"

    if not STU.is_file():
        raise FileNotFoundError(f"Source GGUF not found: {STU}")
    if not NPZ.is_file():
        raise FileNotFoundError(f"NPZ file not found: {NPZ}")

    trained_map = {}
    with NPZReader(NPZ) as npz_reader:
        for key in npz_reader.files:
            arr = npz_reader[key]
            trained_map[key] = np.ascontiguousarray(arr, dtype=F32)
            npz_reader.release(key, arr)
            
    log(f"Loaded {len(trained_map)} tensors from {NPZ.name} using NPZReader")

    _base = f"DI-132L-{TARGET_QUANT}"
    FINAL = OUT_DIR / f"{_base}.gguf"
    _n = 2
    while FINAL.exists() or FINAL.with_name(FINAL.name + ".tmp").exists():
        FINAL = OUT_DIR / f"{_base}-v{_n}.gguf"
        _n += 1
    TMP = FINAL.with_name(FINAL.name + ".tmp")

    log(f"student {STU} ({gb(STU.stat().st_size)})")
    log(f"output  {FINAL} | target={TARGET_QUANT}")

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
                copied_kv += 1
                continue
            elif fname == "general.quantization_version":
                writer.add_quantization_version(2)
                copied_kv += 1
                continue

            val = field.contents()
            if isinstance(val, np.ndarray):
                val = val.tolist()
            
            if isinstance(val, list) and len(val) > 0:
                first = val[0]
                if isinstance(first, int): sub_type = GGUFValueType.INT32
                elif isinstance(first, float): sub_type = GGUFValueType.FLOAT32
                elif isinstance(first, str): sub_type = GGUFValueType.STRING
                elif isinstance(first, bool): sub_type = GGUFValueType.BOOL
                else: raise ValueError(f"Unknown list type for {fname}")
                writer.add_array(fname, val, sub_type)
            elif isinstance(val, bool):
                writer.add_key_value(fname, val, GGUFValueType.BOOL)
            elif isinstance(val, int):
                writer.add_key_value(fname, val, GGUFValueType.INT32)
            elif isinstance(val, float):
                writer.add_key_value(fname, val, GGUFValueType.FLOAT32)
            elif isinstance(val, str):
                writer.add_key_value(fname, val, GGUFValueType.STRING)
            else:
                raise ValueError(f"Unsupported type for {fname}")
            copied_kv += 1
        except Exception as e:
            skipped_kv += 1
            log(f"Skipped KV {fname}: {e}")

    log(f"Metadata copied: {copied_kv} keys ({skipped_kv} skipped) | arch={arch}")

    for t in reader.tensors:
        nm = t.name
        shape = tuple(int(d) for d in t.shape[::-1])
        dtype, b_shape, size = get_quant_info(nm, shape, TARGET_QUANT)
        b_shape = tuple(int(d) for d in b_shape)
        
        if dtype == QT.F32:
            writer.add_tensor_info(nm, shape, np.dtype(np.float32), size)
        elif dtype == QT.F16:
            writer.add_tensor_info(nm, shape, np.dtype(np.float16), size)
        else:
            writer.add_tensor_info(nm, b_shape, np.dtype(np.uint8), size, raw_dtype=dtype)

    writer.write_header_to_file()
    writer.write_kv_data_to_file()
    writer.write_ti_data_to_file()

    f = writer.fout[0] if isinstance(writer.fout, list) else writer.fout
    align = writer.data_alignment
    pad = (align - (f.tell() % align)) % align
    if pad:
        f.write(b"\x00" * pad)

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

        assert len(raw_bytes) == exp_size, f"{nm}: len {len(raw_bytes)} != {exp_size}"
        f.write(raw_bytes)
        f.flush()
        
        pad = (align - (len(raw_bytes) % align)) % align
        if pad:
            f.write(b"\x00" * pad)
            f.flush()

        counts_out[lbl] = counts_out.get(lbl, 0) + 1
        del w, raw_bytes

        if (idx + 1) % 40 == 0 or (idx + 1) == n_tensors:
            drop_pages(reader)
            gc.collect()
            log(f"Streamed {idx + 1}/{n_tensors} tensors...")

    f.flush()
    os.fsync(f.fileno())
    f.close()

    drop_pages(reader)
    del reader, trained_map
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
