# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# ============================================================
# 2. Load and Normalize Dataset
#    Expects conversational JSONL (messages, conversations,
#    instruction/input/output, prompt/response, or prompt/completion)
#    and normalizes it into role/content turns. Per-token MoE router JSONL records
#    (request_id, token_idx, layer, expert_ids, gate_weights,
#    aux_loss, accepted, cancelled, capacity) are routing telemetry,
#    not chat/SFT examples; this cell does not reinterpret them.
#    Appends the hand-written synthetic pairs and holds out eval.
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
    Path(p)
    for p in (globals().get("INPUT"), globals().get("WORK"), "/work", "/datasets", "/kaggle/input", ".")
    if p
]
SEARCH_ROOTS = [p for p in _cands if p.exists()]

def find_file(name):
    for root in SEARCH_ROOTS:
        hits = sorted(root.rglob(name), key=lambda p: (len(p.parts), str(p)))
        if hits:
            return hits[0]
    return None

_src = find_file("eternal_now.py")
SOURCE_CODE = _src.read_text(encoding="utf-8", errors="replace") if _src else ""
print(f"SOURCE_CODE : {_src if _src else 'not found'} ({len(SOURCE_CODE):,} chars)")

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
    [
        {"role": "user", "content": "Write the code for the HyperianCipher encrypt method."},
        {"role": "assistant", "content": "def encrypt(plaintext: bytes, key: bytes) -> tuple:" + chr(10) + "    nonce = secrets.token_bytes(12)" + chr(10) + "    ek = hashlib.sha3_256(key + b'enc').digest()" + chr(10) + "    mk = hashlib.sha3_256(key + b'mac').digest()" + chr(10) + "    ciphertext = bytearray()" + chr(10) + "    for i in range(0, len(plaintext), 32):" + chr(10) + "        block = plaintext[i:i + 32]" + chr(10) + "        ks = HyperianCipher._keystream(ek, nonce, i // 32)" + chr(10) + "        for j, b in enumerate(block):" + chr(10) + "            ciphertext.append(b ^ ks[j])" + chr(10) + "    ciphertext = bytes(ciphertext)" + chr(10) + "    tag = hmac.new(mk, nonce + ciphertext, hashlib.sha3_256).digest()" + chr(10) + "    return nonce, ciphertext, tag"}
    ]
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
                print(f"  [bad json] {Path(path).name}:{line_no}")
    return rows, bad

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
        turns = [{"role": "user", "content": row["instruction"]}]
        if row.get("input"):
            turns.append({"role": "user", "content": row["input"]})
        turns.append({"role": "assistant",
                      "content": row.get("output") or row.get("response", "")})
        return turns
    if "prompt" in row:
        response = row.get("response") or row.get("completion")
        if response:
            return [{"role": "user", "content": row["prompt"]},
                    {"role": "assistant", "content": response}]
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
    stats = {"file": str(path) if path else None, "rows": len(rows),
             "kept": len(convs), "skipped": skipped, "bad_json": bad}
    print(f"  {label:<5} {len(rows):5d} rows -> {len(convs):5d} conversations "
          f"({skipped} skipped, {bad} bad json)")
    return convs, stats

TRAIN_PATH = find_file("train.jsonl")
if TRAIN_PATH is None:
    TRAIN_PATH = find_file("2026-10-30-ledger-dynamics.jsonl")
if TRAIN_PATH is None:
    TRAIN_PATH = find_file("deepinfer_moe_chain.jsonl")
EVAL_PATH = find_file("eval.jsonl")
print(f"train.jsonl : {TRAIN_PATH}")
print(f"eval.jsonl  : {EVAL_PATH}")
if TRAIN_PATH is None:
    raise FileNotFoundError(
        "train.jsonl or deepinfer_moe_chain.jsonl not found - Add Input, or set INPUT in cell 1"
    )

print()
print("Loading training data...")
train_convs, TRAIN_STATS = load_split(TRAIN_PATH if MERGE_JSONL else None, "train")
print("Loading evaluation data...")
eval_convs, EVAL_STATS = load_split(EVAL_PATH, "eval")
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
print(f"  synthetic pairs appended: {n_synthetic} of {len(SYNTHETIC_PAIRS)}")

if not train_convs:
    print("WARNING: No training data found. Using smoke test.")
    train_convs = [[{"role": "user", "content": "What is a Merkle chain?"},
                    {"role": "assistant", "content": "A hash tree binding data blocks to one root."}]]

if not eval_convs:
    if len(train_convs) > 1:
        eval_convs = train_convs[:1]
        train_convs = train_convs[1:]
        print("  [note] no usable eval split - held out 1 conversation from train")
    else:
        eval_convs = train_convs[:1]
        print("  [note] single conversation - eval and train overlap")

turns = [len(c) for c in train_convs]
chars = sum(len(m["content"]) for c in train_convs for m in c)
print()
print(f"  Train: {len(train_convs)} conversations ({n_jsonl} jsonl + {n_synthetic} synthetic)")
print(f"  Eval : {len(eval_convs)} conversation(s)")
print(f"  Turns/conversation: min {min(turns)}, max {max(turns)}")
print(f"  Characters: {chars:,}  (rough tokens ~{chars // 4:,})")

summary = pd.DataFrame([{"i": i, "turns": len(c),
                         "chars": sum(len(m["content"]) for m in c)}
                        for i, c in enumerate(train_convs)])
print(f"  mean chars {np.mean(summary['chars']):.0f} | max {int(summary['chars'].max()):,}")

print()
print("Sample conversation:")
print(json.dumps(train_convs[0], indent=2)[:600])
