# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Copyright (c) 2026 Clarke Yoursa Tee (AxiomicCoreness)
# Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org/10.5281/zenodo.23378305)
# DeepInfer model design is by Clarke Yoursa Tee
import os
import sys
import gc
import mmap
import json
import platform
import subprocess
import importlib.metadata
import shutil
import tempfile
import zipfile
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
from gguf import GGUFReader

class NPZReader:
    def __init__(self, path):
        self.path = Path(path)
        if not self.path.is_file():
            raise FileNotFoundError(f"NPZ file not found: {self.path}")
        self._zip = zipfile.ZipFile(self.path, "r")
        self._namelist = set(self._zip.namelist())
        self._temp_dir = tempfile.mkdtemp(prefix="npz_read_")
        self.files = [f[:-4] for f in self._zip.namelist() if f.endswith(".npy")]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __contains__(self, key):
        return f"{key}.npy" in self._namelist

    def __getitem__(self, key):
        npy_key = f"{key}.npy"
        if npy_key not in self._namelist:
            raise KeyError(f"Array '{key}' not found in {self.path.name}")
        temp_path = Path(self._temp_dir) / npy_key
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        with self._zip.open(npy_key, "r") as f, open(temp_path, "wb") as out:
            shutil.copyfileobj(f, out, length=16 * 1024 * 1024)
        try:
            arr = np.load(temp_path, mmap_mode="r", allow_pickle=False)
        except ValueError:
            arr = np.load(temp_path, allow_pickle=True)
        return arr

    def release(self, key, arr):
        mm = getattr(arr, "_mmap", None)
        if mm is not None:
            try:
                mm.madvise(mmap.MADV_DONTNEED)
            except Exception:
                pass
            del arr
            gc.collect()
            try:
                mm.close()
            except BufferError:
                pass
        temp_path = Path(self._temp_dir) / f"{key}.npy"
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass

    def keys(self):
        return self.files

    def close(self):
        self._zip.close()
        if os.path.exists(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)


class NPZWriter:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.part_path = self.path.with_name(self.path.name + ".part")
        self._zip = zipfile.ZipFile(
            self.part_path,
            mode="w",
            compression=zipfile.ZIP_STORED,
            allowZip64=True,
        )
        self._temp_dir = tempfile.mkdtemp(prefix="npz_write_")
        self._closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.abort()
            return False
        self.close()

    def __setitem__(self, key, array):
        npy_key = f"{key}.npy"
        temp_path = Path(self._temp_dir) / npy_key
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        np.save(temp_path, np.ascontiguousarray(array), allow_pickle=False)
        self._zip.write(temp_path, arcname=npy_key)
        temp_path.unlink()

    def abort(self):
        if self._closed:
            return
        self._zip.close()
        if os.path.exists(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)
        if self.part_path.exists():
            self.part_path.unlink()
        self._closed = True

    def close(self):
        if self._closed:
            return
        self._zip.close()
        if os.path.exists(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)
        os.replace(self.part_path, self.path)
        self._closed = True


os.environ.setdefault("DI_OUT_DIR", "/work/out" if os.path.isdir("/work/out") else "/work")
os.environ.setdefault("DI_LR", "1e-5")
os.environ.setdefault("DI_STEPS", "120")
os.environ.setdefault("DI_N_PREDICT", "1024")

OUT_DIR = Path(os.environ["DI_OUT_DIR"])
OUT_DIR.mkdir(parents=True, exist_ok=True)


def gb(n):
    return f"{n / 1e9:.3f} GB ({n / 1024 ** 3:.3f} GiB)"


def drop_pages(r):
    try:
        r.data._mmap.madvise(mmap.MADV_DONTNEED)
    except Exception:
        pass


# ---- 1. BASELINE GGUF & MERGED FROZEN STATE VERIFICATION ----
STU = Path("/work/out/DeepInfer-132L.gguf")
if not STU.is_file():
    raise FileNotFoundError(f"DeepInfer-132L.gguf not found at {STU}")

r_chk = GGUFReader(str(STU), "r")
t_counts = {}
for t in r_chk.tensors:
    t_counts[t.tensor_type.name] = t_counts.get(t.tensor_type.name, 0) + 1
n_blocks = sum(1 for t in r_chk.tensors if t.name.endswith("attn_norm.weight"))
drop_pages(r_chk)
del r_chk
gc.collect()
_log_stu_size = gb(STU.stat().st_size)
log("Baseline GGUF: " + str(STU) + " (" + _log_stu_size + ") | blocks=" + str(n_blocks) + " | types=" + str(t_counts))

MERGED_NPZ = OUT_DIR / "merged_frozen_state.npz"
if MERGED_NPZ.is_file():
    with NPZReader(MERGED_NPZ) as r_npz:
        _log_npz_size = gb(MERGED_NPZ.stat().st_size)
        _log_npz_keys = len(r_npz.keys())
        log("Frozen state ready: " + MERGED_NPZ.name + " (" + _log_npz_size + ") | tensors=" + str(_log_npz_keys))


# ---- 2. LOAD & NORMALIZE LOCAL CONVERSATIONAL DATASETS ----
MAX_CHARS_PER_TURN = 2000
MAX_TURNS = 16
MERGE_JSONL = True

print("python " + platform.python_version() + " | " + sys.executable)

_src_code = Path("/work/hello_world.py")
if not _src_code.is_file():
    _src_code = Path("/work/eternal_now.py")
if _src_code.is_file():
    SOURCE_CODE = _src_code.read_text(encoding="utf-8", errors="replace")
    _src_label = str(_src_code)
else:
    SOURCE_CODE = ""
    _src_label = "not found"
print("SOURCE_CODE : " + _src_label + " (" + str(len(SOURCE_CODE)) + " chars)")

SYNTHETIC_PAIRS = [
    [
        {"role": "user", "content": "What are the phi-harmonic constants used in the Hyperian Ground System?"},
        {"role": "assistant", "content": "PHI is the golden ratio (1 + sqrt(5)) / 2. PHI8 is PHI^8, and PHI34 is PHI^34. These are used for the lattice parameters and entropy decay."}
    ],
    [
        {"role": "user", "content": "How does the Merkle chain verification work in eternal_now.py?"},
        {"role": "assistant", "content": "It simulates the chain from Layer 199 up to the current layer using SHA3-256. If the stored root is a placeholder, it returns None (SELF-CONSISTENT). It only returns True if an external anchor is present and matches."}
    ],
    [
        {"role": "user", "content": "Is the HyperianCipher AES?"},
        {"role": "assistant", "content": "No. It is a demonstration stream cipher using a SHA3-256 keystream and HMAC-SHA3-256 for authentication. It is NOT AES-CTR, not audited, and should not be used for real secrets."}
    ],
]


def load_rows(path):
    rows, bad = [], 0
    for line_no, line in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            bad += 1
            if bad <= 3:
                print("  [bad json] " + Path(path).name + ":" + str(line_no))
    return rows, bad


def to_messages(row):
    if isinstance(row, list):
        row = {"messages": row}
    if not isinstance(row, dict):
        return None
    if isinstance(row.get("messages"), list):
        return row["messages"]
    if isinstance(row.get("conversations"), list):
        return [
            {"role": "user" if m.get("from") in ("human", "user") else "assistant", "content": m.get("value", "")}
            for m in row["conversations"]
        ]
    if "instruction" in row:
        turns = [{"role": "user", "content": row["instruction"]}]
        if row.get("input"):
            turns.append({"role": "user", "content": row["input"]})
        turns.append({"role": "assistant", "content": row.get("output") or row.get("response", "")})
        return turns
    if "prompt" in row:
        response = row.get("response") or row.get("completion")
        if response:
            return [{"role": "user", "content": row["prompt"]}, {"role": "assistant", "content": response}]
    return None


def clean(messages):
    out = []
    for m in messages or []:
        role, content = m.get("role"), m.get("content")
        if role not in ("system", "user", "assistant") or not content:
            continue
        out.append({"role": role, "content": str(content)[:MAX_CHARS_PER_TURN]})
    return out[:MAX_TURNS]


def has_answer(convs):
    return any(m["role"] == "assistant" for m in convs)


def load_split(path, label):
    rows, bad = load_rows(path) if path else ([], 0)
    convs, skipped = [], 0
    for row in rows:
        msgs = clean(to_messages(row))
        if len(msgs) < 2 or not has_answer(msgs):
            skipped += 1
            continue
        convs.append(msgs)
    stats = {"file": str(path) if path else None, "rows": len(rows), "kept": len(convs), "skipped": skipped, "bad_json": bad}
    print("  " + label + " " + str(len(rows)) + " rows -> " + str(len(convs)) + " conversations (" + str(skipped) + " skipped, " + str(bad) + " bad json)")
    return convs, stats


TRAIN_PATH = Path("/work/out/2026-10-30-ledger-dynamics.jsonl")
if not TRAIN_PATH.is_file():
    TRAIN_PATH = Path("/work/2026-10-30-ledger-dynamics.jsonl")
if not TRAIN_PATH.is_file():
    TRAIN_PATH = Path("/work/train.jsonl")

EVAL_PATH = Path("/work/out/2026-10-30-ci-lessons.jsonl")
if not EVAL_PATH.is_file():
    EVAL_PATH = Path("/work/2026-10-30-ci-lessons.jsonl")
if not EVAL_PATH.is_file():
    EVAL_PATH = Path("/work/eval.jsonl")

_train_label = str(TRAIN_PATH) if TRAIN_PATH.is_file() else "not found"
_eval_label = str(EVAL_PATH) if EVAL_PATH.is_file() else "not found"
print("train.jsonl : " + _train_label)
print("eval.jsonl  : " + _eval_label)

train_convs, TRAIN_STATS = load_split(TRAIN_PATH if MERGE_JSONL and TRAIN_PATH.is_file() else None, "train")
eval_convs, EVAL_STATS = load_split(EVAL_PATH if EVAL_PATH.is_file() else None, "eval")
n_jsonl = len(train_convs)

seen = {json.dumps(c, sort_keys=True) for c in train_convs}
n_synthetic = 0
for conv in SYNTHETIC_PAIRS:
    conv = clean(conv)
    if len(conv) < 2 or not has_answer(conv):
        continue
    key = json.dumps(conv, sort_keys=True)
    if key in seen:
        continue
    seen.add(key)
    train_convs.append(conv)
    n_synthetic += 1
print("  synthetic pairs appended: " + str(n_synthetic) + " of " + str(len(SYNTHETIC_PAIRS)))

if not eval_convs and len(train_convs) > 1:
    eval_convs = train_convs[:1]
    train_convs = train_convs[1:]
    print("  [note] held out 1 conversation from train for eval")

turns = [len(c) for c in train_convs]
chars = sum(len(m["content"]) for c in train_convs for m in c)
print("")
print("  Train: " + str(len(train_convs)) + " conversations (" + str(n_jsonl) + " jsonl + " + str(n_synthetic) + " synthetic)")
print("  Eval : " + str(len(eval_convs)) + " conversation(s)")
print("  Turns/conversation: min " + str(min(turns)) + ", max " + str(max(turns)))
print("  Characters: " + str(chars) + "  (rough tokens ~" + str(chars // 4) + ")")

summary = pd.DataFrame([{"i": i, "turns": len(c), "chars": sum(len(m["content"]) for m in c)} for i, c in enumerate(train_convs)])
_mean_chars = np.mean(summary['chars'])
_max_chars = int(summary['chars'].max())
print("  mean chars " + f"{_mean_chars:.0f}" + " | max " + str(_max_chars))
print("")
print("Sample conversation:")
print(json.dumps(train_convs[0], indent=2)[:600])
