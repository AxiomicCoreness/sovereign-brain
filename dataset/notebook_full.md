<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# deepseek-r2-1.5b — LoRA fine-tune of Qwen2.5-1.5B-Instruct

Kaggle notebook. LoRA fine-tune `Qwen/Qwen2.5-1.5B-Instruct` -> `deepseek-r2-1.5b`,
merge, convert to GGUF, quantize to Q4_K_M. The iteration switch lives in cell 1;
every downstream cell reads it.

## Cell 1 — setup, installs, mode

```python
# 1. Setup, installs, config
import os, subprocess, sys
from pathlib import Path

PIN_TRANSFORMERS = True      # 5.x ships a broken transformers.data
INSTALL_BNB = False          # 4-bit needs a cp313 wheel; fp16 is fine on T4

def pip(*pkgs):
    print("$ pip install", " ".join(pkgs))
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", *pkgs], check=False)

subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"],
               capture_output=True, text=True)          # peft raises on <0.16
if PIN_TRANSFORMERS:
    pip("transformers>=4.56,<5")
pip("peft>=0.14,<0.18", "accelerate>=0.34", "safetensors>=0.4", "gguf", "sentencepiece")
if INSTALL_BNB:
    pip("bitsandbytes>=0.46.1")

try:
    from kaggle_secrets import UserSecretsClient
    os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
except Exception:
    pass

import torch, transformers
print(f"torch {torch.__version__} | transformers {transformers.__version__}")
if torch.cuda.is_available():
    cap = torch.cuda.get_device_capability(0)
    print(f"gpu {torch.cuda.get_device_name(0)} (sm_{cap[0]}{cap[1]})")

WORK = Path("/kaggle/working")
OUT = WORK / "lora_out"
MERGED = WORK / "merged_fp16"
BASE_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
MAX_SEQ_LEN, EPOCHS, ACCUM = 1024, 1, 8

# --- iteration mode ------------------------------------------------------
CONTINUE_FROM_ADAPTER = False   # True -> resume OUT/PREV_RUN, lr 5e-5, replay data
PREV_RUN = "adapter"            # folder to resume from
RUN_NAME = "adapter"            # this run's output folder
LR = 5e-5 if CONTINUE_FROM_ADAPTER else 2e-4
if CONTINUE_FROM_ADAPTER and RUN_NAME == PREV_RUN:
    RUN_NAME = PREV_RUN + "_cont"          # never overwrite the adapter we resume

print(f"mode {'continue:' + PREV_RUN if CONTINUE_FROM_ADAPTER else 'fresh'} | lr {LR:.1e} | out {OUT / RUN_NAME}")
```

## Cell 2 — dataset, with replay

```python
# 2. Dataset: train.jsonl + /kaggle/working/data/*.jsonl (replay) + synthetic pairs
import json
import numpy as np
import pandas as pd
from pathlib import Path

MAX_CHARS, MAX_TURNS = 2000, 16
_c = [Path(p) for p in (globals().get("INPUT"), "/kaggle/input", ".") if p]
SEARCH_ROOTS = [p for p in _c if p.exists()]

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
    return [{"role": m["role"], "content": str(m["content"])[:MAX_CHARS]}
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

sources = [p for p in [find_file("train.jsonl")] if p]
replay = WORK / "data"
if replay.exists():
    sources += sorted(replay.glob("*.jsonl"))   # old rows go here when continuing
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
    print(f"  {path.name:<28} +{added}")

n_jsonl = len(train_convs)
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
print(f"chars {chars:,} (~{chars//4:,} tokens)")
```

## Cell 3 — base + LoRA, resume branch

```python
# 3. Base model + LoRA (or resume an existing adapter)
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model, PeftModel, prepare_model_for_kbit_training

import peft.import_utils as _piu
_piu.is_torchao_available = lambda *a, **k: False      # peft raises on torchao <0.16
try:
    import peft.tuners.lora.torchao as _lt
    _lt.is_torchao_available = lambda *a, **k: False
except Exception:
    pass

try:
    import bitsandbytes  # noqa: F401
    USE_4BIT = True
except ImportError:
    USE_4BIT = False

_cap = torch.cuda.get_device_capability(0) if torch.cuda.is_available() else (0, 0)
use_bf16 = _cap[0] >= 8 and torch.cuda.is_bf16_supported()
compute_dtype = torch.bfloat16 if use_bf16 else torch.float16
print(f"sm_{_cap[0]}{_cap[1]} | dtype {compute_dtype} | 4bit {USE_4BIT}")

tok = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
tok.padding_side = "right"

common = dict(trust_remote_code=True, device_map="auto")
if USE_4BIT:
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=compute_dtype, bnb_4bit_use_double_quant=True),
        **common)
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
else:
    model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, torch_dtype=compute_dtype, **common)
    model.enable_input_require_grads()          # else checkpointing yields None grads
    model.gradient_checkpointing_enable()
model.config.use_cache = False

lora_config = LoraConfig(
    r=16, lora_alpha=32, lora_dropout=0.05, bias="none", task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj"])

prev_dir = OUT / PREV_RUN
if CONTINUE_FROM_ADAPTER and (prev_dir / "adapter_model.safetensors").exists():
    print(f"continuing from {prev_dir} (lr {LR:.1e})")
    model = PeftModel.from_pretrained(model, str(prev_dir), is_trainable=True)
else:
    if CONTINUE_FROM_ADAPTER:
        print(f"[warn] {prev_dir} missing - starting fresh")
    model = get_peft_model(model, lora_config)

model.print_trainable_parameters()
```

## Cell 4 — tokenize and mask

```python
# 4. Tokenize & mask (im_start template, assistant turns + <|im_end|> supervised)
IM_START, IM_END = "<|im_start|>", "<|im_end|>"
IM_START_ID = tok.convert_tokens_to_ids(IM_START)
IM_END_ID = tok.convert_tokens_to_ids(IM_END)
if IM_START_ID in (None, tok.unk_token_id) or IM_END_ID in (None, tok.unk_token_id):
    raise RuntimeError("tokenizer has no im_start/im_end")

def _enc(t):
    return tok.encode(t, add_special_tokens=False)

def _default_system():
    probe = tok.apply_chat_template([{"role": "user", "content": "x"}],
                                    tokenize=False, add_generation_prompt=False)
    end = probe.find(IM_END)
    return probe[:end + len(IM_END) + 1] if probe.startswith(IM_START + "system") and end != -1 else ""

DEFAULT_SYSTEM = _default_system()      # Qwen injects a system turn; mirror it

def encode(msgs):
    segs = [(_enc(DEFAULT_SYSTEM), False)] if not msgs or msgs[0].get("role") != "system" else []
    for m in msgs:
        ans = m["role"] == "assistant"
        segs += [([IM_START_ID], False), (_enc(m["role"] + "\n"), False),
                 (_enc(m["content"]), ans), ([IM_END_ID], ans), (_enc("\n"), False)]
    ids, labels = [], []
    for chunk, sup in segs:
        ids += chunk
        labels += chunk if sup else [-100] * len(chunk)
    ids, labels = ids[:MAX_SEQ_LEN], labels[:MAX_SEQ_LEN]
    return {"input_ids": ids, "labels": labels, "attention_mask": [1] * len(ids)} if any(l != -100 for l in labels) else None

ref = tok.apply_chat_template([{"role": "user", "content": "hi"},
                               {"role": "assistant", "content": "hello"}],
                              tokenize=True, add_generation_prompt=False)
mine = encode([{"role": "user", "content": "hi"},
               {"role": "assistant", "content": "hello"}])["input_ids"]
print("template cross-check:", "identical" if ref == mine else "DIFFERS")

def encode_all(convs, name):
    out, dropped = [], 0
    for c in convs:
        e = encode(c)
        if e is None:
            dropped += 1
        else:
            out.append(e)
    print(f"  {name:<5} {len(convs)} -> {len(out)} ({dropped} dropped)")
    return out

train_encoded = encode_all(train_convs, "train")
eval_encoded = encode_all(eval_convs, "eval")
if not train_encoded:
    raise RuntimeError("no usable sequences")

s = train_encoded[0]
kept = [i for i, l in enumerate(s["labels"]) if l != -100]
print(f"\n{len(kept)}/{len(s['labels'])} supervised")
print(tok.decode(s["input_ids"][kept[0]:kept[-1] + 1])[:300])
print(f"tokens mean {sum(len(x['input_ids']) for x in train_encoded)/len(train_encoded):.0f} (cap {MAX_SEQ_LEN})")
```

## Cell 5 — train, save to `OUT/RUN_NAME`

```python
# 5. Train
import json, math, time

import transformers.utils as _tu
for _n in ("is_tf_available", "is_flax_available", "is_jax_available"):
    if not hasattr(_tu, _n):
        setattr(_tu, _n, lambda: False)

import torch
from transformers import DataCollatorForLanguageModeling, Trainer, TrainingArguments

bf16 = compute_dtype == torch.bfloat16
fp16 = not bf16
OPTIM = "paged_adamw_8bit" if USE_4BIT else "adamw_torch"
STEPS = math.ceil(len(train_encoded) / ACCUM) * EPOCHS
LOGGING = max(1, min(25, STEPS // 20))
print(f"{len(train_encoded)} examples | {STEPS} steps | log {LOGGING} | {OPTIM} | lr {LR:.1e}")

args = TrainingArguments(
    output_dir=str(OUT / RUN_NAME),
    per_device_train_batch_size=1,
    gradient_accumulation_steps=ACCUM,
    num_train_epochs=EPOCHS,
    learning_rate=LR,
    lr_scheduler_type="cosine",
    warmup_ratio=0.03 if CONTINUE_FROM_ADAPTER is False else 0.01,
    logging_steps=LOGGING,
    logging_first_step=True,
    save_strategy="no",
    report_to="none",
    bf16=bf16, fp16=fp16,
    gradient_checkpointing=True,
    optim=OPTIM,
    max_grad_norm=0.3,
    dataloader_num_workers=2,
)

trainer = Trainer(model=model, args=args,
                  train_dataset=train_encoded,
                  eval_dataset=eval_encoded or None,
                  data_collator=DataCollatorForLanguageModeling(tok, mlm=False))

print("Starting training...")
t0 = time.time()
trainer.train()
elapsed = time.time() - t0
losses = [r for r in trainer.state.log_history if "loss" in r]
print(f"\n{trainer.state.global_step} steps in {elapsed/60:.1f} min")
for r in losses[:3] + (losses[-3:] if len(losses) > 3 else []):
    print(f"  step {r.get('step', 0):>5} loss {r['loss']:.4f}")
if eval_encoded:
    print(f"  eval_loss {trainer.evaluate().get('eval_loss', float('nan')):.4f}")

run_dir = OUT / RUN_NAME
run_dir.mkdir(parents=True, exist_ok=True)
model.save_pretrained(str(run_dir))
tok.save_pretrained(str(run_dir))

peft_cfg = next(iter(model.peft_config.values()))
(run_dir / "run_meta.json").write_text(json.dumps({
    "base_model": BASE_MODEL,
    "resumed_from": PREV_RUN if CONTINUE_FROM_ADAPTER else None,
    "rank": peft_cfg.r, "alpha": peft_cfg.lora_alpha,
    "epochs": EPOCHS, "lr": LR, "accum": ACCUM,
    "optimizer": OPTIM, "precision": "bf16" if bf16 else "fp16",
    "optimizer_steps": trainer.state.global_step,
    "train_examples": len(train_encoded), "eval_examples": len(eval_encoded),
    "minutes": round(elapsed / 60, 1),
    "first_loss": losses[0]["loss"] if losses else None,
    "last_loss": losses[-1]["loss"] if losses else None,
}, indent=2))
print(f"Adapter saved: {run_dir}")
```

## Cell 6 — merge `OUT/RUN_NAME`

```python
# 6. Merge adapter into fp16 base on CPU
import gc, json, shutil
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

ADAPTER_DIR = OUT / RUN_NAME
if not (ADAPTER_DIR / "adapter_model.safetensors").exists():
    raise FileNotFoundError(f"no adapter at {ADAPTER_DIR} - run cell 5")

for _n in ("trainer", "model"):
    if _n in globals():
        globals()[_n] = None
gc.collect()
if torch.cuda.is_available():
    torch.cuda.empty_cache()
    torch.cuda.ipc_collect()

_kw = dict(device_map="cpu", trust_remote_code=True)
try:
    base = AutoModelForCausalLM.from_pretrained(BASE_MODEL, dtype=torch.float16, **_kw)
except (TypeError, ValueError):
    base = AutoModelForCausalLM.from_pretrained(BASE_MODEL, torch_dtype=torch.float16, **_kw)

merged = PeftModel.from_pretrained(base, str(ADAPTER_DIR)).merge_and_unload()
merged.eval()

tok = globals().get("tok") or AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)
if MERGED.exists():
    shutil.rmtree(MERGED)
MERGED.mkdir(parents=True, exist_ok=True)
merged.save_pretrained(str(MERGED), safe_serialization=True)
tok.save_pretrained(str(MERGED))
del base, merged
gc.collect()

from safetensors import safe_open
shards = sorted(MERGED.glob("*.safetensors"))
n = 0
for s in shards:
    with safe_open(str(s), framework="pt") as f:
        n += len(list(f.keys()))
mb = sum(p.stat().st_size for p in MERGED.rglob("*") if p.is_file()) / 1e6
print(f"{MERGED}: {n} tensors, {len(shards)} shard(s), {mb:.0f} MB")

(MERGED / "merge_meta.json").write_text(json.dumps({
    "base_model": BASE_MODEL, "adapter": str(ADAPTER_DIR), "dtype": "float16",
    "shards": [s.name for s in shards], "tensors": n, "size_mb": round(mb, 1)}, indent=2))
```

## Cell 7 — package the GGUF for download

```python
# 7. Package the GGUF for download
#    Zips the quantized model (and optional f16) into
#    /kaggle/working/deepseek-r2-1.5b-Q4_K_M.zip, with a README
#    carrying the checksum and the serving command.
import hashlib
import json
import zipfile
from pathlib import Path

WORK = Path(globals().get("WORK", "/kaggle/working"))
Q4 = WORK / "deepseek-r2-1.5b-Q4_K_M.gguf"
F16 = WORK / "deepseek-r2-1.5b-f16.gguf"
ZIP_PATH = WORK / "deepseek-r2-1.5b-Q4_K_M.zip"

INCLUDE_F16 = False        # True -> also put the 3.1 GB f16 inside
ALIAS = "deepseek-r2-1.5b"

if not Q4.exists() or Q4.stat().st_size < 2e8:
    raise FileNotFoundError(f"{Q4} missing or too small - run cell 8 first")

def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()

# --- what goes in -------------------------------------------------------
files = [Q4] + ([F16] if INCLUDE_F16 and F16.exists() else [])
total_mb = sum(p.stat().st_size for p in files) / 1e6
print(f"packing {len(files)} file(s), {total_mb:.0f} MB")
for p in files:
    print(f"  {p.name:<34} {p.stat().st_size / 1e6:9.1f} MB")

# --- README + run metadata ---------------------------------------------
meta = {}
_meta_path = Path(globals().get("OUT", WORK / "lora_out")) / "adapter" / "run_meta.json"
if _meta_path.exists():
    meta = json.loads(_meta_path.read_text())

readme = f"""deepseek-r2-1.5b - LoRA fine-tune of Qwen2.5-1.5B-Instruct, Q4_K_M GGUF

serving alias : {ALIAS}
chat template : im_start (<|im_start|> / <|im_end|>), embedded in the GGUF metadata

serve it with:
  llama-server -m {Q4.name} --host 127.0.0.1 --port 8081 -c 4096 --jinja --alias {ALIAS}

--jinja is required: it makes llama-server use the template stored in the file
instead of a built-in default. Without it the model answers in the wrong format.

files:
  {Q4.name}  {Q4.stat().st_size / 1e6:.0f} MB  sha256 {sha256(Q4)}
"""
if INCLUDE_F16 and F16.exists():
    readme += f"  {F16.name}  {F16.stat().st_size / 1e6:.0f} MB  sha256 {sha256(F16)}\n"
if meta:
    readme += (f"\ntraining: r={meta.get('rank')} alpha={meta.get('alpha')} "
               f"lr={meta.get('lr')} steps={meta.get('optimizer_steps')} "
               f"loss {meta.get('first_loss')} -> {meta.get('last_loss')} "
               f"({meta.get('minutes')} min, {meta.get('precision')})\n")

# --- write --------------------------------------------------------------
if ZIP_PATH.exists():
    print(f"replacing existing {ZIP_PATH.name}")
    ZIP_PATH.unlink()

print("\nzipping (stored, no recompression - GGUF is already packed)...")
with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
    for p in files:
        zf.write(p, arcname=p.name)
    zf.writestr("README.txt", readme)

# --- verify -------------------------------------------------------------
with zipfile.ZipFile(ZIP_PATH) as zf:
    names = zf.namelist()
    bad = zf.testzip()
    if bad:
        raise RuntimeError(f"corrupt entry: {bad}")
    with zf.open(Q4.name) as f:
        magic = f.read(4)

if magic != b"GGUF":
    raise RuntimeError(f"packed model is not a GGUF (magic={magic!r})")
if Q4.name not in names:
    raise RuntimeError("model missing from archive")

zip_mb = ZIP_PATH.stat().st_size / 1e6
print(f"\nwrote {ZIP_PATH}")
print(f"  entries : {names}")
print(f"  size    : {zip_mb:.0f} MB  (model {Q4.stat().st_size / 1e6:.0f} MB)")
print(f"  magic   : {magic!r} ok")
print(f"  sha256  : {sha256(ZIP_PATH)}")
print("\nKaggle: Save Version -> Output tab -> download, or use the HF upload cell.")
```

## Cell 8 — convert and quantize

```python
# 8. Convert and Quantize to GGUF
#    clone (shallow) -> convert (python) -> build llama-quantize
#    -> Q4_K_M -> verify. Kaggle paths, deepseek-r2-1.5b names.
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

WORK = Path(globals().get("WORK", "/kaggle/working"))
MERGED = Path(globals().get("MERGED", WORK / "merged_fp16"))
LLAMA = WORK / "llama.cpp"
F16 = WORK / "deepseek-r2-1.5b-f16.gguf"
Q4 = WORK / "deepseek-r2-1.5b-Q4_K_M.gguf"

BUILD_QUANTIZE = True      # False -> supply your own llama-quantize binary
SKIP_IF_EXISTS = True      # a re-run of this cell costs ~15 min otherwise

if not MERGED.exists():
    raise FileNotFoundError(f"{MERGED} not found - run cell 6 first")

def run(cmd, cwd=None):
    cmd = [str(c) for c in cmd]
    print("$ " + " ".join(cmd)[:170])
    t0 = time.time()
    subprocess.run(cmd, check=True, cwd=cwd)     # cwd matters: cmake infers -S from it
    return time.time() - t0

# --- 1. converter (the clone is for the script, not a build) ------------
CONVERTER = LLAMA / "convert_hf_to_gguf.py"
if not CONVERTER.exists():
    run(["git", "clone", "--depth", "1", "https://github.com/ggml-org/llama.cpp", LLAMA])

run([sys.executable, "-m", "pip", "install", "-q", "gguf"])

# --- 2. quantize binary -------------------------------------------------
QUANTIZE = next((p for p in (LLAMA / "build" / "bin" / "llama-quantize",
                             LLAMA / "build" / "llama-quantize") if p.exists()), None)

if QUANTIZE is None and BUILD_QUANTIZE:
    if not shutil.which("cmake"):
        raise RuntimeError("cmake not found - `pip install cmake` or set BUILD_QUANTIZE=False")
    # -S is required: without it cmake treats the cwd (e.g. /kaggle/working)
    # as the source tree and fails with "does not contain CMakeLists.txt".
    run(["cmake", "-S", LLAMA, "-B", LLAMA / "build", "-DLLAMA_CURL=OFF"], cwd=str(LLAMA))
    run(["cmake", "--build", LLAMA / "build", "-j", "--target", "llama-quantize"], cwd=str(LLAMA))
    QUANTIZE = next((p for p in (LLAMA / "build" / "bin" / "llama-quantize",
                                 LLAMA / "build" / "llama-quantize") if p.exists()), None)

if QUANTIZE is None:
    raise RuntimeError("llama-quantize not built and BUILD_QUANTIZE=False - "
                       "drop a prebuilt binary at " + str(LLAMA / "build" / "bin"))

# --- 3. convert ---------------------------------------------------------
if SKIP_IF_EXISTS and F16.exists() and F16.stat().st_size > 1e9:
    print(f"reusing {F16.name} ({F16.stat().st_size / 1e9:.2f} GB)")
else:
    print(f"Converting {MERGED.name} -> {F16.name} ...")
    run([sys.executable, CONVERTER, MERGED, "--outfile", F16, "--outtype", "f16"])

# --- 4. quantize --------------------------------------------------------
if SKIP_IF_EXISTS and Q4.exists() and Q4.stat().st_size > 2e8:
    print(f"reusing {Q4.name} ({Q4.stat().st_size / 1e9:.2f} GB)")
else:
    print(f"Quantizing {F16.name} -> {Q4.name} ...")
    run([QUANTIZE, F16, Q4, "Q4_K_M"])

# --- 5. verify: magic bytes, sizes --------------------------------------
for p, floor in ((F16, 1e9), (Q4, 2e8)):
    if not p.exists():
        raise RuntimeError(f"missing output: {p}")
    with open(p, "rb") as f:
        magic = f.read(4)
    if magic != b"GGUF":
        raise RuntimeError(f"{p.name} is not a GGUF file (magic={magic!r})")
    if p.stat().st_size < floor:
        raise RuntimeError(f"{p.name} is suspiciously small: {p.stat().st_size / 1e6:.0f} MB")

print(f"\nf16 : {F16}  ({F16.stat().st_size / 1e9:.2f} GB)")
print(f"q4  : {Q4}  ({Q4.stat().st_size / 1e9:.2f} GB)  <- serving file")
print(f"\nServe it with: llama-server -m {Q4.name} --host 127.0.0.1 --port 8081 "
      f"-c 4096 --jinja --alias deepseek-r2-1.5b")
print("Kaggle: the file appears in the Output tab when the notebook version is committed.")

# --- 6. optional inline download (Colab only; Kaggle has no such API) ---
try:
    from google.colab import files
    files.download(str(Q4))
except ImportError:
    pass
```

---

## Cell 2 (Deepnote variant) — dataset with `/datasets` & `/work`

Deepnote uses `/datasets` (mounted integrations) and `/work` (persistent working
directory) instead of Kaggle's `/kaggle/input` and `/kaggle/working`. This variant
also reads `deepinfer_drive_sft.jsonl`, falls back to `.txt` corpus in `/datasets`
when no `.jsonl` is found, and gates replay merging with `MERGE_JSONL`.

Source: `dataset/deepnote_cell2_dataset.py`.

```python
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
```
