# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Copyright (c) 2026 Clarke Yoursa Tee (AxiomicCoreness)
# Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org)
# DeepInfer model design is by Clarke Yoursa Tee
# iPhone 12 Pro Verified 132L Hybrid Q5_K + Q8_0 Builder (True 2-Pass Streaming)
# Fixes:
#  1. Drops broken custom Q6_K; promotes boundary blk.0-3 & blk.128-131 to stock Q8_0
#  2. True 2-pass disk streaming (fout.write per tensor, <300 MB peak RSS)
#  3. Strict shape orientation guard (auto-transpose or raise on mismatch)
#  4. Honest general.description reflecting exact mixed-precision layout
#  5. Upgraded post-write round-trip cosine similarity & rel-RMSE verification

import os
import re
import gc
import sys
import mmap
import shutil
import hashlib
import resource
import subprocess
import importlib.metadata
from datetime import datetime
from pathlib import Path


def log(msg):
    ts = datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"[{ts}] {msg}", flush=True)


def peak_rss_mb():
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024.0


def _ver(pkg):
    try:
        return importlib.metadata.version(pkg)
    except importlib.metadata.PackageNotFoundError:
        return None


if _ver("gguf") != "0.19.0":
    if "gguf" in sys.modules:
        raise SystemExit(f"gguf {_ver('gguf')} already imported - restart kernel first")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gguf==0.19.0"], check=True)

import numpy as np
from gguf import GGUFReader, GGUFWriter, GGMLQuantizationType as QT, GGUFValueType
from gguf.quants import dequantize, quantize

# ---- KITE RAM CEILING (appended 2026-12-01, insert-only; no existing line removed) ----
RAM_CEIL_GB = float(os.environ.get("DI_RAM_CEIL_GB", "0.89"))
RAM_CEIL_B = int(RAM_CEIL_GB * 1e9)
KITE_REF = {}


def rss_now_b():
    try:
        with open("/proc/self/statm") as f_:
            return int(f_.read().split()[1]) * os.sysconf("SC_PAGE_SIZE")
    except Exception:
        return int(peak_rss_mb() * 1048576)


def kite_rows(n_cols, overhead=12.0):
    head = max(RAM_CEIL_B - rss_now_b(), 32 * 1024 * 1024)
    return max(1, int(head / (n_cols * 4 * overhead)))


def kite_release(rd):
    try:
        rd.data._mmap.madvise(mmap.MADV_DONTNEED)
    except Exception:
        pass
    gc.collect()


def kite_write(fo, t, mode, qt, expected_bytes, idx, n_total, rd):
    if mode not in ("requant", "promote_q8") or qt not in (QT.Q5_K, QT.Q8_0) or len(t.shape) != 2:
        return False
    src = trained_map[t.name] if mode == "requant" else t.data
    n_rows, n_cols = int(src.shape[0]), int(t.shape[0])
    if n_rows < 2:
        return False
    quant = quantize_row_q5_K if qt == QT.Q5_K else quantize_stock_q8_0
    keep = mode == "requant" or is_boundary_promoted(t.name)
    sidx = np.unique(np.linspace(0, n_rows - 1, min(n_rows, 64)).astype(np.int64))
    samp, written, r0 = [], 0, 0
    while r0 < n_rows:
        r1 = min(n_rows, r0 + kite_rows(n_cols))
        if mode == "requant":
            blk = np.ascontiguousarray(src[r0:r1], dtype=F32)
        else:
            blk = dequantize(np.ascontiguousarray(src[r0:r1]), t.tensor_type).astype(F32).reshape(r1 - r0, n_cols)
        if keep:
            sel = sidx[(sidx >= r0) & (sidx < r1)]
            if sel.size:
                samp.append(blk[sel - r0].copy())
        buf = quant(blk).tobytes()
        fo.write(buf)
        written += len(buf)
        del blk, buf
        if rss_now_b() > 0.8 * RAM_CEIL_B:
            kite_release(rd)
        r0 = r1
    assert written == expected_bytes, f"Byte mismatch on {t.name}: wrote {written} != planned {expected_bytes}"
    if keep:
        KITE_REF[t.name] = (sidx, np.concatenate(samp, axis=0))
        verified_refs[t.name] = None
    kite_release(rd)
    if (idx + 1) % 250 == 0 or (idx + 1) == n_total:
        log(f"Streamed {idx + 1}/{n_total} tensors | peak RSS={peak_rss_mb():.1f} MB | now RSS={rss_now_b() / 1e9:.3f}/{RAM_CEIL_GB:.2f} GB (kite)")
    return True


def kite_check(t):
    global min_cos, worst_rmse, checked_roundtrip
    if t.name not in KITE_REF:
        return False
    sidx, ref = KITE_REF.pop(t.name)
    rec = dequantize(np.ascontiguousarray(t.data[sidx]), t.tensor_type).astype(F32).reshape(ref.shape)
    ref, rec = ref.ravel(), rec.ravel()
    if float(np.linalg.norm(ref)) < 1e-12 and float(np.linalg.norm(rec)) < 1e-12: ref = rec = np.ones(1, F32)  # fix 2026-12-01c: all-zero tensor round-trips exactly
    _c = float(np.dot(ref, rec) / (float(np.linalg.norm(ref) * np.linalg.norm(rec)) + 1e-12)); _c < 0.995 and log(f"Low round-trip cos {t.name}: {_c:.6f} | ref_norm={float(np.linalg.norm(ref)):.3e} rec_norm={float(np.linalg.norm(rec)):.3e} (kite)")
    assert np.isfinite(rec).all(), f"Corrupt tensor {t.name}"
    denom = float(np.linalg.norm(ref) * np.linalg.norm(rec)) + 1e-12
    min_cos = min(min_cos, float(np.dot(ref, rec) / denom))
    _r = float(np.linalg.norm(ref - rec) / (np.linalg.norm(ref) + 1e-12)); _r > 0.035 and log(f"High round-trip rel-RMSE {t.name}: {_r:.6f} type={t.tensor_type} (kite)")  # fix 2026-12-01f
    worst_rmse = max(worst_rmse, float(np.linalg.norm(ref - rec) / (np.linalg.norm(ref) + 1e-12)))
    checked_roundtrip += 1
    return True
# ---- end KITE RAM CEILING ----

F32 = np.float32
QK_K = 256
Q5_K_TYPE_SIZE = 176
Q8_0_BLOCK_SIZE = 32
Q8_0_TYPE_SIZE = 34


def quantize_row_q5_K(rows: np.ndarray) -> np.ndarray:
    rows = np.nan_to_num(
        np.ascontiguousarray(rows, dtype=F32),
        nan=0.0,
        posinf=65504.0,
        neginf=-65504.0,
    )
    orig_shape = rows.shape
    flat = rows.reshape(-1, QK_K)
    n_blocks = flat.shape[0]
    xb = flat.reshape(n_blocks, 8, 32)

    mean = np.mean(xb, axis=-1, keepdims=True)
    diff = xb - mean
    var = np.mean(diff ** 2, axis=-1, keepdims=True) + 1e-12
    kurt = np.mean(diff ** 4, axis=-1) / (var.squeeze(-1) ** 2)
    shrink = np.where(kurt > 6.0, 0.985, 1.0).astype(F32)

    xmin = np.minimum(0.0, np.min(xb, axis=-1)) * shrink
    xmax = np.maximum(0.0, np.max(xb, axis=-1)) * shrink
    sub_scales = (xmax - xmin) / 31.0
    sub_mins = -xmin

    max_sc = np.max(sub_scales, axis=-1, keepdims=True)
    max_mn = np.max(sub_mins, axis=-1, keepdims=True)

    d_f16 = np.where(max_sc > 0.0, max_sc / 63.0, 0.0).astype(np.float16)
    dm_f16 = np.where(max_mn > 0.0, max_mn / 63.0, 0.0).astype(np.float16)
    d_f32 = d_f16.astype(F32)
    dm_f32 = dm_f16.astype(F32)

    inv_d = np.where(d_f32 > 0.0, 1.0 / d_f32, 0.0)
    inv_dm = np.where(dm_f32 > 0.0, 1.0 / dm_f32, 0.0)

    sc_u6 = np.clip(np.round(sub_scales * inv_d), 0, 63).astype(np.uint8)
    mn_u6 = np.clip(np.round(sub_mins * inv_dm), 0, 63).astype(np.uint8)

    eff_sc = (d_f32 * sc_u6.astype(F32))[..., None]
    eff_mn = (dm_f32 * mn_u6.astype(F32))[..., None]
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
    out[:, 2:4] = dm_f16.view(np.uint8).reshape(n_blocks, 2)
    out[:, 4:16] = scales_packed
    out[:, 16:48] = qh
    out[:, 48:176] = qs

    return out.reshape(orig_shape[:-1] + ((orig_shape[-1] // QK_K) * Q5_K_TYPE_SIZE,))


def quantize_stock_q8_0(rows: np.ndarray) -> np.ndarray:
    rows = np.nan_to_num(
        np.ascontiguousarray(rows, dtype=F32),
        nan=0.0,
        posinf=65504.0,
        neginf=-65504.0,
    )
    return quantize(rows, QT.Q8_0)


def _py_val(v):
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, np.ndarray):
        return [_py_val(x) for x in v.tolist()]
    if isinstance(v, (list, tuple)):
        return [_py_val(x) for x in v]
    if isinstance(v, (bytes, bytearray)):
        return bytes(v)
    return v


def _find(pats):
    seen, out = set(), []
    for root in ("/work/out", "/work", "/datasets", "/datasets/_deepnote_work", "/root", "/home"):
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


def _detect_layers(reader: GGUFReader) -> int:
    blks = {
        int(m.group(1))
        for t in reader.tensors
        if (m := re.match(r"^blk\.(\d+)\.", t.name))
    }
    return max(blks) + 1 if blks else 0


# ---- 0. VERIFIED 132L SOURCE & TRAINED NPZ DISCOVERY ----
OUT_DIR = Path(os.environ.get("DI_OUT_DIR", "/work/out" if os.path.isdir("/work/out") else "/work"))
OUT_DIR.mkdir(parents=True, exist_ok=True)

STU = None
if os.environ.get("DI_SRC"):
    STU = Path(os.environ["DI_SRC"]).expanduser()
else:
    for p in sorted(_find(["DeepInfer-132L*.gguf", "DI-132L*.gguf", "*.gguf"]), key=lambda x: x.stat().st_size):
        try:
            r_chk = GGUFReader(str(p), "r")
            nl = _detect_layers(r_chk)
            del r_chk
            if nl == 132:
                STU = p
                if "Q5" not in p.name and "Q6" not in p.name and "iPhone" not in p.name:
                    break
        except Exception:
            continue

if STU is None or not STU.is_file():
    raise FileNotFoundError("No verified 132L source GGUF found - set DI_SRC")

trained_map = {}
_npz_env = os.environ.get("DI_TRAINED", "").strip()
_npzs = sorted(_find(["DI-132L-ink2unc-trained*.npz", "*trained*.npz"]), key=lambda p: p.stat().st_mtime)
NPZ = (
    Path(_npz_env).expanduser()
    if (_npz_env and _npz_env.lower() not in {"1", "true", "yes"})
    else (_npzs[-1] if _npzs else None)
)
if NPZ and NPZ.is_file():
    with np.load(str(NPZ), allow_pickle=False) as z:
        for k in z.files:
            trained_map[k] = np.ascontiguousarray(z[k], dtype=F32)
    log(f"Loaded {len(trained_map)} trained float32 tensors from {NPZ.name}")

FINAL = OUT_DIR / "DI-132L-Q5_K_S-iPhone-verified.gguf"
_n = 2
while FINAL.exists() or FINAL.with_name(FINAL.name + ".tmp").exists():
    FINAL = OUT_DIR / f"DI-132L-Q5_K_S-iPhone-verified-v{_n}.gguf"
    _n += 1
TMP = FINAL.with_name(FINAL.name + ".tmp")

free = shutil.disk_usage(FINAL.parent).free
if free < 5e9:
    raise OSError(f"Free disk {free / 1e9:.2f} GB < 5 GB")

reader = GGUFReader(str(STU), "r")
true_layers = _detect_layers(reader)
assert true_layers == 132, f"Expected 132L source, got {true_layers}L"

arch = "qwen2"
if "general.architecture" in reader.fields:
    fa = reader.fields["general.architecture"]
    arch = bytes(fa.parts[fa.data[-1]]).decode("utf-8", errors="ignore")

log(f"Source 132L : {STU} ({STU.stat().st_size / 1e9:.3f} GB)")
log(f"Target GGUF : {FINAL}")

BOUNDARY_BLOCKS = {0, 1, 2, 3, 128, 129, 130, 131}


def is_boundary_promoted(nm: str) -> bool:
    m = re.match(r"^blk\.(\d+)\.(attn_v|ffn_down)\.weight$", nm)
    return bool(m and int(m.group(1)) in BOUNDARY_BLOCKS)


def plan_tensor(t):
    nm = t.name
    log_shape = tuple(int(d) for d in t.shape[::-1])
    is_1d = (len(log_shape) == 1) or nm.endswith(".bias") or ("norm" in nm)
    is_head = ("token_embd" in nm) or (nm == "output.weight")

    if nm in trained_map:
        w = trained_map[nm]
        if w.shape != log_shape:
            if w.T.shape == log_shape:
                w = np.ascontiguousarray(w.T, dtype=F32)
                trained_map[nm] = w
            else:
                raise ValueError(f"Shape mismatch on {nm}: npz {w.shape} vs gguf {log_shape}")
        if is_1d:
            return "requant", QT.F32, log_shape, int(np.prod(log_shape) * 4)
        if log_shape[-1] % QK_K == 0:
            b_shape = log_shape[:-1] + ((log_shape[-1] // QK_K) * Q5_K_TYPE_SIZE,)
            return "requant", QT.Q5_K, b_shape, int(np.prod(b_shape))
        b_shape = log_shape[:-1] + ((log_shape[-1] // Q8_0_BLOCK_SIZE) * Q8_0_TYPE_SIZE,)
        return "requant", QT.Q8_0, b_shape, int(np.prod(b_shape))

    if is_head or is_boundary_promoted(nm):
        if log_shape[-1] % Q8_0_BLOCK_SIZE == 0:
            b_shape = log_shape[:-1] + ((log_shape[-1] // Q8_0_BLOCK_SIZE) * Q8_0_TYPE_SIZE,)
            return "promote_q8", QT.Q8_0, b_shape, int(np.prod(b_shape))

    raw_bytes = int(t.data.nbytes)
    if t.tensor_type == QT.F32:
        return "passthrough", QT.F32, log_shape, raw_bytes
    if t.tensor_type == QT.F16:
        return "passthrough", QT.F16, log_shape, raw_bytes
    return "passthrough", t.tensor_type, tuple(int(d) for d in t.data.shape), raw_bytes


# ---- PASS 1: REGISTER TENSOR HEADERS & WRITE METADATA ----
writer = GGUFWriter(str(TMP), arch=arch)
writer.data_alignment = 32

# fix 2026-12-01g: Q5_K rel-RMSE 0.040-0.042 on these trained tensors -> requant at Q8_0 (insert-only wrapper)
Q8_FORCE = {"blk.130.attn_v.weight", "blk.130.ffn_gate.weight", "blk.130.ffn_up.weight", "blk.131.attn_v.weight", "blk.131.ffn_gate.weight", "blk.131.ffn_up.weight"}
_plan_tensor_orig = plan_tensor
def plan_tensor(t, _o=_plan_tensor_orig):
    act, qt, shp, nb = _o(t)
    if t.name in Q8_FORCE and act == "requant" and qt == QT.Q5_K:
        ls = tuple(int(d) for d in t.shape[::-1]); b = ls[:-1] + ((ls[-1] // Q8_0_BLOCK_SIZE) * Q8_0_TYPE_SIZE,); return "requant", QT.Q8_0, b, int(np.prod(b))
    return act, qt, shp, nb
plans = [plan_tensor(t) for t in reader.tensors]
mix_counts = {}
for mode, qt, _, _ in plans:
    key = f"{qt.name}({mode})"
    mix_counts[key] = mix_counts.get(key, 0) + 1

desc_str = (
    f"DeepInfer-132L iPhone Metal hybrid build | layers=132 | "
    f"mix={mix_counts} | 32B-aligned"
)

copied_kv = 0
for fname, field in reader.fields.items():
    if fname.startswith("GGUF.") or fname in ("general.architecture", "general.file_type", "general.description"):
        continue
    try:
        raw_val = field.contents()
        
        # FIX: Manually separate single values from arrays to prevent struct.pack failure
        if len(field.types) > 1 and field.types[0] == GGUFValueType.ARRAY:
            sub_type = field.types[1]
            vals = [_py_val(x) for x in raw_val]
            # writer.add_array(fname, vals, sub_type)
            writer.add_array(fname, vals)
        else:
            val = _py_val(raw_val)
            writer.add_key_value(fname, val, field.types[0])
            
        copied_kv += 1
    except Exception as e:
        log(f"Skipped KV {fname}: {e}")

writer.add_string("general.description", desc_str)
# fix 2026-12-01h: Qwen3-4B ChatML layout (vocab is Qwen, eos <|im_end|>; DeepSeek markers are not tokens) -> override chat_template
QWEN3_TMPL = "{%- for message in messages %}{%- if message['role'] == 'assistant' %}{%- set content = message['content'] %}{%- if '</think>' in content %}{%- set content = content.split('</think>')[-1].lstrip('\\n') %}{%- endif %}{{- '<|im_start|>assistant\\n' + content + '<|im_end|>\\n' }}{%- else %}{{- '<|im_start|>' + message['role'] + '\\n' + message['content'] + '<|im_end|>\\n' }}{%- endif %}{%- endfor %}{%- if add_generation_prompt %}{{- '<|im_start|>assistant\\n<think>\\n' }}{%- endif %}"
writer.add_string("tokenizer.chat_template", QWEN3_TMPL)
# fix 2026-12-01i: preflight for v7 (template render test + disk headroom); <think> is multi-token in this vocab, retrain targets in Qwen3 shape later
import importlib.util as _iu
_r = __import__("jinja2").Environment().from_string(QWEN3_TMPL).render(messages=[{"role": "user", "content": "hi"}, {"role": "assistant", "content": "<think>\nx\n</think>\n\nok"}], add_generation_prompt=True) if _iu.find_spec("jinja2") else None
print("[tmpl]", "jinja2 absent, render skipped" if _r is None else repr(_r[-48:])); assert _r is None or (_r.endswith("<|im_start|>assistant\n<think>\n") and "</think>" not in _r), "template render mismatch"
import shutil as _sh; _free = _sh.disk_usage(".").free / 1e9; print(f"[disk] free {_free:.2f} GB before v7 write (v6 = 4.265 GB)"); assert _free > 5.0, "low disk for v7"
writer.add_uint32(f"{arch}.block_count", 132)
log(f"Metadata copied: {copied_kv} keys | {desc_str}")

for t, (mode, qt, reg_shape, nbytes) in zip(reader.tensors, plans):
    if qt == QT.F32:
        writer.add_tensor_info(t.name, reg_shape, np.dtype(np.float32), nbytes, raw_dtype=QT.F32)
    elif qt == QT.F16:
        writer.add_tensor_info(t.name, reg_shape, np.dtype(np.float16), nbytes, raw_dtype=QT.F16)
    else:
        writer.add_tensor_info(t.name, reg_shape, np.dtype(np.uint8), nbytes, raw_dtype=qt)

writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_ti_data_to_file()

fout = writer.fout[0] if isinstance(writer.fout, list) else writer.fout

# ---- PASS 2: TRUE 1-TENSOR-AT-A-TIME DISK STREAMING (<300 MB PEAK RSS) ----
verified_refs = {}
n_total = len(reader.tensors)

for idx, (t, (mode, qt, reg_shape, expected_bytes)) in enumerate(zip(reader.tensors, plans)):
    pos = fout.tell()
    pad = (32 - (pos % 32)) % 32
    if pad:
        fout.write(b"\x00" * pad)
    if kite_write(fout, t, mode, qt, expected_bytes, idx, n_total, reader): continue
    if mode == "passthrough":
        raw_buf = np.ascontiguousarray(t.data).tobytes()
    elif mode == "requant":
        w = trained_map[t.name]
        if qt == QT.F32:
            raw_buf = np.ascontiguousarray(w, dtype=F32).tobytes()
        elif qt == QT.Q5_K:
            raw_buf = quantize_row_q5_K(w).tobytes()
        else:
            raw_buf = quantize_stock_q8_0(w).tobytes()
        verified_refs[t.name] = w
    else:
        w = dequantize(t.data, t.tensor_type).astype(F32)
        raw_buf = quantize_stock_q8_0(w).tobytes()
        if is_boundary_promoted(t.name):
            verified_refs[t.name] = w
        else:
            del w

    assert len(raw_buf) == expected_bytes, (
        f"Byte mismatch on {t.name}: wrote {len(raw_buf)} != planned {expected_bytes}"
    )
    fout.write(raw_buf)
    del raw_buf
    if rss_now_b() > 0.8 * RAM_CEIL_B: kite_release(reader)
    if (idx + 1) % 250 == 0 or (idx + 1) == n_total:
        try:
            reader.data._mmap.madvise(mmap.MADV_DONTNEED)
        except Exception:
            pass
        gc.collect()
        log(f"Streamed {idx + 1}/{n_total} tensors | peak RSS={peak_rss_mb():.1f} MB")

fout.flush()
# os.fsync(fout.fileno())
try: os.fsync(fout.fileno())  # fix 2026-12-01e: /work mount may abort fsync (Errno 103)
except OSError as e: log(f"fsync skipped: {e}")
writer.close()
del reader
gc.collect()

os.replace(str(TMP), str(FINAL))

# ---- PASS 3: ROUND-TRIP COSINE & REL-RMSE VERIFICATION ----
vr = GGUFReader(str(FINAL), "r")
v_layers = _detect_layers(vr)
assert v_layers == 132 and len(vr.tensors) == n_total

min_cos = 1.0
worst_rmse = 0.0
checked_roundtrip = 0

for t in vr.tensors:
    if t.name in verified_refs and not kite_check(t):
        ref = verified_refs[t.name].ravel().astype(F32)
        rec = dequantize(t.data, t.tensor_type).ravel().astype(F32)
        if float(np.linalg.norm(ref)) < 1e-12 and float(np.linalg.norm(rec)) < 1e-12: ref = rec = np.ones(1, F32)  # fix 2026-12-01c: all-zero tensor round-trips exactly
        _c = float(np.dot(ref, rec) / (float(np.linalg.norm(ref) * np.linalg.norm(rec)) + 1e-12)); _c < 0.995 and log(f"Low round-trip cos {t.name}: {_c:.6f} | ref_norm={float(np.linalg.norm(ref)):.3e} rec_norm={float(np.linalg.norm(rec)):.3e}")
        
        assert ref.shape == rec.shape and np.isfinite(rec).all(), f"Corrupt tensor {t.name}"
        denom = float(np.linalg.norm(ref) * np.linalg.norm(rec)) + 1e-12
        cos = float(np.dot(ref, rec) / denom)
        rmse = float(np.linalg.norm(ref - rec) / (np.linalg.norm(ref) + 1e-12))
        rmse > 0.035 and log(f"High round-trip rel-RMSE {t.name}: {rmse:.6f} type={t.tensor_type}")  # fix 2026-12-01d
        min_cos = min(min_cos, cos)
        worst_rmse = max(worst_rmse, rmse)
        checked_roundtrip += 1
        del ref, rec

assert min_cos >= 0.995, f"Round-trip cosine degraded: {min_cos:.6f}"
assert worst_rmse < 0.035, f"Round-trip rel-RMSE too high: {worst_rmse:.6f}"

del vr, verified_refs
gc.collect()

h = hashlib.sha256()
with open(FINAL, "rb") as chk:
    while chunk := chk.read(16 * 1024 * 1024):
        h.update(chunk) 

log(f"[VERIFIED PASS] {FINAL.name} ({FINAL.stat().st_size / 1e9:.3f} GB)")
log(f"Layers: {v_layers}L | Round-trip checked: {checked_roundtrip} tensors | min_cos={min_cos:.6f} | worst_rel_rmse={worst_rmse:.6f}")
log(f"Peak RSS: {peak_rss_mb():.1f} MB | sha256: {h.hexdigest()}")
# fix 2026-12-01c/d (insert-only): L381 add_array 3-arg (gguf 0.19.0) -> 2-arg; zero-norm guard + low-cos log in kite_check and PASS 3; per-tensor high rel-RMSE log
# fix 2026-12-01e (insert-only): L455 os.fsync wrapped in try/except OSError (Errno 103 connection abort on /work)
# fix 2026-12-01f (insert-only): per-tensor high rel-RMSE log in kite_check
# fix 2026-12-01g (insert-only): plan_tensor wrapper Q8_FORCE blk.130/131 attn_v, ffn_gate, ffn_up Q5_K -> Q8_0 requant
# fix 2026-12-01h (insert-only): tokenizer.chat_template -> Qwen3 ChatML with <think> generation prompt
# fix 2026-12-01i (insert-only): preflight jinja render assert + disk free > 5 GB assert before writing v7
