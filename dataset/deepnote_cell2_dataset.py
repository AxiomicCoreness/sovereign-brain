#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# ==================== CELL 2 ====================
# ============================================================
# 2. Load and Normalize Dataset (Deepnote /datasets & /work)
#    Reads train.jsonl / deepinfer_drive_sft.jsonl / eval.jsonl,
#    normalizes four row shapes into {"role", "content"} turns,
#    appends hand-written synthetic pairs + /datasets corpus
#    fallback if no .jsonl is mounted, and holds 1 row for eval.
# ============================================================
import numpy as np
import pandas as pd
import os
import sys
import subprocess
import platform
import json
from pathlib import Path

MAX_CHARS_PER_TURN = 2000
MAX_TURNS = 16
MERGE_JSONL = True

print(f"python {platform.python_version()} | {sys.executable}")

_cands = [
    Path(p) for p in (
        globals().get("INPUT"),
        "/datasets",
        "/work",
        ".",
    ) if p
]
SEARCH_ROOTS = [p for p in _cands if p.exists()]
WORK = Path("/work")
print("search roots:", *[str(r) for r in SEARCH_ROOTS], sep="\n  ")


def find_file(name):
    for root in SEARCH_ROOTS:
        hits = sorted(root.rglob(name), key=lambda p: (len(p.parts), str(p)))
        if hits:
            return hits[0]


def load_rows(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def to_messages(row):
    if isinstance(row, list):
        row = {"messages": row}
    if not isinstance(row, dict):
        return None
    if isinstance(row.get("messages"), list):
        return row["messages"]
    if isinstance(row.get("conversations"), list):
        return [{"role": "user" if m.get("from") in ("human", "user") else "assistant",
                 "content": m.get("value", "")} for m in row["conversations"]]
    if "instruction" in row:
        t = [{"role": "user", "content": row["instruction"]}]
        if row.get("input"):
            t.append({"role": "user", "content": row["input"]})
        t.append({"role": "assistant", "content": row.get("output") or row.get("response", "")})
        return t
    if "prompt" in row and "response" in row:
        return [{"role": "user", "content": row["prompt"]},
                {"role": "assistant", "content": row["response"]}]


def clean(msgs):
    return [{"role": m["role"], "content": str(m["content"])[:MAX_CHARS_PER_TURN]}
            for m in (msgs or [])
            if m.get("role") in ("system", "user", "assistant") and m.get("content")][:MAX_TURNS]


def usable(m):
    return len(m) >= 2 and any(x["role"] == "assistant" for x in m)


SYNTHETIC = [
    [{"role": "user", "content": "What are the phi-harmonic constants used in the Hyperian Ground System?"},
     {"role": "assistant", "content": "PHI is the golden ratio (1 + sqrt(5)) / 2. PHI8 is PHI^8, and PHI34 is PHI^34. These are used for the lattice parameters and entropy decay."}],
    [{"role": "user", "content": "How does the Merkle chain verification work in eternal_now.py?"},
     {"role": "assistant", "content": "It simulates the chain from Layer 199 up to the current layer using SHA3-256. If the stored root is a placeholder, it returns None (SELF-CONSISTENT). It only returns True if an external anchor is present and matches."}],
    [{"role": "user", "content": "Is the HyperianCipher AES?"},
     {"role": "assistant", "content": "No. It is a demonstration stream cipher using a SHA3-256 keystream and HMAC-SHA3-256 for authentication. It is NOT AES-CTR, not audited, and should not be used for real secrets."}],
]

sources = []
for fname in ("train.jsonl", "deepinfer_drive_sft.jsonl"):
    p = find_file(fname)
    if p:
        sources.append(p)

replay = WORK / "data"
if replay.exists() and MERGE_JSONL:
    sources += sorted(replay.glob("*.jsonl"))

print("sources:", *[str(s) for s in sources], sep="\n  ")

train_convs, seen = [], set()
for path in sources:
    added = 0
    for row in load_rows(path):
        msgs = clean(to_messages(row))
        if not usable(msgs):
            continue
        key = json.dumps(msgs, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        train_convs.append(msgs)
        added += 1
    print(f"  {path.name:<32} +{added}")

n_jsonl = len(train_convs)

if not train_convs:
    for root in SEARCH_ROOTS:
        for fp in sorted(root.rglob("*.txt")):
            try:
                text = fp.read_text(encoding="utf-8", errors="ignore").strip()
            except Exception:
                continue
            if not text:
                continue
            conv = [{"role": "user", "content": f"Summarize: {fp.name}"},
                    {"role": "assistant", "content": text[:MAX_CHARS_PER_TURN]}]
            key = json.dumps(conv, sort_keys=True)
            if key not in seen:
                seen.add(key)
                train_convs.append(conv)
    if train_convs:
        print(f"  /datasets corpus fallback: +{len(train_convs)} (from .txt)")

n_syn = 0
for conv in SYNTHETIC:
    conv = clean(conv)
    key = json.dumps(conv, sort_keys=True)
    if usable(conv) and key not in seen:
        seen.add(key)
        train_convs.append(conv)
        n_syn += 1

eval_convs = []
_ev = find_file("eval.jsonl")
if _ev:
    eval_convs = [c for c in (clean(to_messages(r)) for r in load_rows(_ev)) if usable(c)]
if not eval_convs and len(train_convs) > 1:
    eval_convs = train_convs[:1]
    train_convs = train_convs[1:]
    print("  no eval split - held out 1 conversation")

if not train_convs:
    raise RuntimeError("no training data")

chars = sum(len(m["content"]) for c in train_convs for m in c)
print(f"\nTrain {len(train_convs)} ({n_jsonl} jsonl + {n_syn} synthetic) | Eval {len(eval_convs)}")
print(f"chars {chars:,} (~{chars // 4:,} tokens)")
