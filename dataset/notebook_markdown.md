<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# deepseek-r2-1.5b — notebook prose (markdown cells)

Paired with `notebook_full.md` (the code). Two things kept out of the prose
deliberately: the exact loss numbers (they change every run, and a stale figure
in a markdown cell reads as fact) and the cell numbers of earlier failures — the
description should explain the design, not the debugging history.

### 1. Setup, Dependencies, and Global Config

Installs the training stack, pins `transformers` to 4.x and removes `torchao`, then sets the
paths and hyperparameters every later cell reads.

- `transformers>=4.56,<5` — 5.x ships a `transformers.data` package that still imports
  `is_tf_available`, which 5.x deleted, so `Trainer` fails to import.
- `torchao` is uninstalled — peft's LoRA dispatcher raises when it finds a version below
  0.16, and it is never used here.
- `HF_TOKEN` is picked up from Kaggle secrets when present; Qwen2.5-1.5B is not gated.
- `CONTINUE_FROM_ADAPTER` chooses the iteration mode: `True` resumes `lora_out/PREV_RUN`
  at `LR = 5e-5`, `False` trains a fresh adapter at `2e-4`. `RUN_NAME` names the output
  and is never allowed to collide with the adapter being resumed.

### 2. Load and Normalize Dataset

Reads `train.jsonl` from the input, plus any `*.jsonl` in `/kaggle/working/data` — that
directory is the replay set when continuing from a previous adapter — dedupes by exact
turns, appends the synthetic pairs, and holds one conversation out for eval.

| row shape | example keys |
|---|---|
| chat | `messages: [{role, content}]` |
| ShareGPT | `conversations: [{from, value}]` |
| instruction | `instruction`, `input`, `output` |
| prompt | `prompt`, `response` |

Rows with no assistant turn are counted and dropped rather than trained on. Eval is
`eval.jsonl` when present, otherwise one conversation is taken out of train so the split
is genuinely held out.

### 3. Load Base Model & Configure LoRA

Loads `Qwen/Qwen2.5-1.5B-Instruct` — the GGUF is inference-only and cannot be trained —
in fp16 on Turing (T4, sm_75) or bf16 on sm_80+, with 4-bit NF4 only when `bitsandbytes`
is importable. LoRA (r=16, alpha=32) is attached to all seven attention and MLP
projections.

When `CONTINUE_FROM_ADAPTER` is set, the existing adapter is loaded with
`PeftModel.from_pretrained(..., is_trainable=True)` instead of a fresh one, so the run
continues rather than restarts. `enable_input_require_grads()` is called on the
non-quantised path, without which gradient checkpointing returns no gradients for the
adapters.

### 4. Tokenize & Mask Prompts

The chat template is assembled by hand from `<|im_start|>` / `<|im_end|>` segments, so
supervision is exact by construction: assistant content and its closing `<|im_end|>` are
labelled, user and system turns are `-100`.

Qwen's template injects a default system turn when the conversation has none; that block
is mirrored so training sees the same prompt the server will build. The hand-built ids
are cross-checked against `apply_chat_template`, sequences are cut at `MAX_SEQ_LEN`, and
conversations whose answer is entirely past the cut are dropped.

### 5. Train the LoRA Adapter

Batch 1 with gradient accumulation 8, cosine decay, warmup 3 % (1 % when continuing), and
loss computed only on the assistant spans. One epoch over ~3.7k conversations is ~468
optimizer steps and ~30 minutes on a T4.

`save_strategy="no"` means there is no mid-run checkpoint: the adapter, tokenizer and
`run_meta.json` (rank, lr, steps, first/last loss, minutes, `resumed_from`) are written to
`lora_out/RUN_NAME` only after training returns.

### 6. Merge Adapter into Base Model

Frees the GPU, reloads the base in fp16 on CPU and merges with `merge_and_unload()`.

4-bit weights cannot be merged and a second full-precision copy on the GPU is what OOMs
the card, so the merge runs on CPU (~6.5 GB of RAM peak). `merged_fp16/` is deleted and
rewritten so stale shards from an earlier run cannot be mixed in, then verified by
reading the safetensors headers rather than reloading the checkpoint.

### 7. Package the GGUF for Download

Zips `deepseek-r2-1.5b-Q4_K_M.gguf` into `/kaggle/working/deepseek-r2-1.5b-Q4_K_M.zip`
with a `README.txt` carrying the alias, the `--jinja` requirement, the SHA-256 and the
training summary from `run_meta.json`.

The archive is written with `ZIP_STORED` (quantised weights do not compress) and verified
by opening the model inside the zip and checking its `GGUF` magic — a zip can pass
`testzip()` and still hold a truncated model.

### 8. Convert and Quantize to GGUF

Two stages over `merged_fp16/`, and only the second needs a compiled binary.

`convert_hf_to_gguf.py` runs as pure Python (clone gives the script, no build) and writes
`deepseek-r2-1.5b-f16.gguf`; then `llama-quantize` — built once with
`cmake -S llama.cpp -B ...` — writes `deepseek-r2-1.5b-Q4_K_M.gguf`. The converter copies
the tokenizer's chat template into the GGUF metadata, which `llama-server --jinja` applies
at inference; that string is what keeps serving in the same format cells 4–5 trained on.

First run takes ~20 minutes, most of it the build. Both outputs are checked for the `GGUF`
magic and a sane size before the cell reports success.

---

### How the continuation actually behaves

| concern | handling |
|---|---|
| overwriting the adapter you resume from | `RUN_NAME` auto-becomes `adapter_cont` |
| LR | 5e-5 instead of 2e-4, 1 % warmup instead of 3 % |
| forgetting old behaviour | drop earlier jsonl into `/kaggle/working/data/`, cell 2 merges + dedupes it |
| provenance | `run_meta.json` records `resumed_from: "adapter"` |
| merge target | cell 6 reads `OUT/RUN_NAME`, so it merges the run you just made |

One warning worth repeating: mixing old and new data at 5e-5 for one epoch only works if
the combined set is small. If your jsonl grows past a few thousand rows, a fresh 2e-4 run
over everything beats continuing, because the adapter has no memory of rows you dropped
and cannot relearn them at a quarter of the learning rate.
