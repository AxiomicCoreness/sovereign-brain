# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

#==============================================================================
# CELL 2: Quantize DeepInfer-132L + Trained NPZ to Q5_K_S or Q6_K
# ==============================================================================
# Copyright (c) 2026 Clarke Yoursa Tee (AxiomicCoreness)
# Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org)
# DeepInfer model design is by Clarke Yoursa Tee
# Cell 2: Quantizes DeepInfer-132L.gguf / Ink2-uad-F16.gguf to Q5_K_S/Q6_K
# Overrides: DI_SRC, DI_TRAINED (or DI_NPZ), DI_OUT_DIR, DI_QUANT
import os
import sys
import gc
import mmap
import shutil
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
            f"gguf {_ver('gguf')} already imported - restart kernel first"
        )
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "gguf==0.19.0"],
        check=True,
    )

import numpy as np
from gguf import GGUFReader, GGUFWriter, GGMLQuantizationType as QT
from gguf.quants import dequantize, quantize

F32 = np.float32
QK_K = 256
Q5_K_TYPE_SIZE = 176
Q6_K_TYPE_SIZE = 210


def quantize_row_q5_K(rows: np.ndarray) -> np.ndarray:
    rows = np.ascontiguousarray(rows, dtype=F32)
    if rows.ndim == 0 or rows.shape[-1] % QK_K:
        raise ValueError(f"Q5_K rows must end in a multiple of {QK_K}")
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

    q_u5 = (
        np.clip(np.round((xb + eff_mn) * inv_eff), 0, 31)
        .astype(np.uint8)
        .reshape(n_blocks, 256)
    )

    scales_packed = np.empty((n_blocks, 12), dtype=np.uint8)
    scales_packed[:, 0:4] = sc_u6[:, 0:4] | ((sc_u6[:, 4:8] >> 4) << 6)
    scales_packed[:, 4:8] = mn_u6[:, 0:4] | ((mn_u6[:, 4:8] >> 4) << 6)
    scales_packed[:, 8:12] = (
        (sc_u6[:, 4:8] & 0x0F) | ((mn_u6[:, 4:8] & 0x0F) << 4)
    )

    q_bits = q_u5.reshape(n_blocks, 8, 32)
    qh = np.zeros((n_blocks, 32), dtype=np.uint8)
    for j in range(8):
        qh |= ((q_bits[:, j, :] >> 4) & 0x01) << j

    q_pairs = q_u5.reshape(n_blocks, 4, 2, 32)
    qs = (
        (q_pairs[:, :, 0, :] & 0x0F) | ((q_pairs[:, :, 1, :] & 0x0F) << 4)
    ).reshape(n_blocks, 128)

    out = np.empty((n_blocks, Q5_K_TYPE_SIZE), dtype=np.uint8)
    out[:, 0:2] = d_f16.view(np.uint8).reshape(n_blocks, 2)
    out[:, 2:4] = dmin_f16.view(np.uint8).reshape(n_blocks, 2)
    out[:, 4:16] = scales_packed
    out[:, 16:48] = qh
    out[:, 48:176] = qs

    blocks_per_row = orig_shape[-1] // QK_K
    return out.reshape(orig_shape[:-1] + (blocks_per_row * Q5_K_TYPE_SIZE,))


def quantize_row_q6_K(rows: np.ndarray) -> np.ndarray:
    rows = np.ascontiguousarray(rows, dtype=F32)
    if rows.ndim == 0 or rows.shape[-1] % QK_K:
        raise ValueError(f"Q6_K rows must end in a multiple of {QK_K}")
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
    q0 = q_halves[:, :, 0, :]
    q1 = q_halves[:, :, 1, :]
    q2 = q_halves[:, :, 2, :]
    q3 = q_halves[:, :, 3, :]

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
