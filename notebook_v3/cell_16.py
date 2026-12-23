# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Copyright (c) 2026 Clarke Yoursa Tee (AxiomicCoreness)
# Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org)
# DeepInfer model design is by Clarke Yoursa Tee
# Cell 2: Quantizes DeepInfer-132L.gguf (3.8 GB) straight to Q5_K_S
# (pure numpy + gguf==0.19.0, mmap-streamed, append-only -vN).
# Overrides: DI_SRC (student GGUF path), DI_NPZ (optional trained .npz path), DI_OUT_DIR.
# Next: Cell 3 (Q5_K_S -> Q6_K training & export).
import os, sys, gc, mmap, shutil, subprocess, importlib.metadata
from datetime import datetime
from pathlib import Path

def log(msg): print(f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {msg}", flush=True)
def _ver(d):
    try: return importlib.metadata.version(d)
    except importlib.metadata.PackageNotFoundError: return None
if _ver("gguf") != "0.19.0":
    if "gguf" in sys.modules:
        raise SystemExit(f"gguf {_ver('gguf')} already imported - restart the kernel, then rerun this cell")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gguf==0.19.0"], check=True)

import numpy as np
from gguf import GGUFReader, GGUFWriter, GGMLQuantizationType as QT
from gguf.quants import dequantize, quantize

F32 = np.float32

def gb(n): return f"{n / 1e9:.3f} GB ({n / 1024 ** 3:.3f} GiB)"
def drop_pages(r):
    try: r.data._mmap.madvise(mmap.MADV_DONTNEED)
    except Exception: pass

def _find(pats):
    seen, out = set(), []
    for root in ("/work/out", "/work", "/datasets", "/root", "/home"):
        if not os.path.isdir(root): continue
        for pat in pats:
            for p in Path(root).rglob(pat):
                rp = p.resolve()
                if rp in seen or not p.is_file() or p.name.endswith(".tmp"): continue
                seen.add(rp); out.append(p)
    return out

# ---- 0. LOCATE: DeepInfer-132L.gguf and output directory (/work/out) ----
if os.environ.get("DI_OUT_DIR"):
    OUT_DIR = Path(os.environ["DI_OUT_DIR"])
elif os.path.isdir("/work/out"):
    OUT_DIR = Path("/work/out")
else:
    OUT_DIR = Path("/work")

_stu = [p for p in _find(["DeepInfer-132L*.gguf"]) if "Q5" not in p.name and "Q6" not in p.name]
if os.environ.get("DI_SRC"):
    STU = Path(os.environ["DI_SRC"])
elif _stu:
    STU = max(_stu, key=lambda q: q.stat().st_size)
else:
    raise SystemExit("DeepInfer-132L.gguf not found under /work/out or /work - nothing written; set DI_SRC")

if not STU.is_file():
    raise FileNotFoundError(f"{STU} not found - nothing written")

# Optional trained .npz delta for 132L (skipped cleanly if none exists)
trained_map = {}
_npzs = sorted(OUT_DIR.glob("DI-132L*trained*.npz"), key=lambda p: p.stat().st_mtime)
NPZ = Path(os.environ["DI_NPZ"]) if os.environ.get("DI_NPZ") else (_npzs[-1] if _npzs else None)
if NPZ and NPZ.is_file():
    with np.load(str(NPZ), allow_pickle=False) as z:
        for k in z.files:
            trained_map[k] = z[k].astype(F32)
    log(f"Loaded {len(trained_map)} trained float32 tensors from {NPZ.name}")

# Append-only output naming (-vN via .tmp then os.replace)
_base = "DI-132L-Q5_K_S"
FINAL = OUT_DIR / f"{_base}.gguf"; _n = 2
while FINAL.exists() or FINAL.with_name(FINAL.name + ".tmp").exists():
    FINAL = OUT_DIR / f"{_base}-v{_n}.gguf"; _n += 1
TMP = FINAL.with_name(FINAL.name + ".tmp")

free = shutil.disk_usage(FINAL.parent).free
if free < 2e9:
    raise OSError(f"free disk {gb(free)} < 2 GB - nothing written")

log(f"student {STU} ({gb(STU.stat().st_size)})")
log(f"output  {FINAL} (free disk {gb(free)})")

# ---- 1. INITIALIZE GGUF WRITER & COPY METADATA ----
reader = GGUFReader(str(STU), "r")

arch = "qwen2"
if "general.architecture" in reader.fields:
    f_arch = reader.fields["general.architecture"]
    arch = bytes(f_arch.parts[f_arch.data[-1]]).decode("utf-8", errors="ignore")

writer = GGUFWriter(str(TMP), arch=arch)
writer.data_alignment = 32  # 32-byte alignment for zero-copy Apple Silicon Metal mmap speed

copied_kv, skipped_kv = 0, 0
for fname, field in reader.fields.items():
    if fname.startswith("GGUF.") or fname == "general.architecture":
        continue
    try:
        if fname == "general.file_type":
            writer.add_file_type(16)  # FTYPE_MOSTLY_Q5_K_S
        elif fname == "general.quantization_version":
            writer.add_quantization_version(2)
        else:
            writer.add_key_value(fname, field.contents(), field.types)
        copied_kv += 1
    except Exception:
        skipped_kv += 1

log(f"Metadata copied: {copied_kv} keys ({skipped_kv} skipped) | arch={arch} | align=32B")

# ---- 2. STREAM TENSORS -> Q5_K_S QUANTIZATION ----
#  - 1D norms & biases -> F32 (fuses Metal RMSNorm kernels for maximum tokens/sec)
#  - token_embd.weight & output.weight -> Q8_0 (prevents </think> -> plaintext logit drift)
#  - 2D attention & FFN matrices -> Q5_K (Q5_K_S profile across all 132 blocks)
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

    is_1d = (len(w.shape) == 1) or name.endswith(".bias") or ("norm" in name)
    is_head_or_embd = ("token_embd" in name) or (name == "output.weight")

    if is_1d:
        out_arr = w.astype(F32)
        out_qt = QT.F32
    elif is_head_or_embd:
        out_arr = quantize(w, QT.Q8_0)
        out_qt = QT.Q8_0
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
log("Ready for Cell 3: Q5_K_S -> fine-tune -> Q6_K.")
