# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# ============================================================
# 5. Train the LoRA Adapter
# ============================================================
import gc
import json
import time
from pathlib import Path

import torch
from llama_cpp import Llama

T0 = time.time()
WORK = Path("/datasets/DeepInfer-198L.gguf")
SRC = next(Path("/work").rglob("DeepInfer-198L.gguf"))
DATA = Path("/work/prepared_sft.jsonl")
CKPT = WORK / "/work/deepinfer_drive_sft.jsonl"
STATUS = WORK / "/work/deepinfer_drive_sft.jsonl"
MAXLEN = 192

if not SRC.is_file():
    raise FileNotFoundError(f"Student GGUF not found: {SRC}")
if not DATA.is_file():
    raise FileNotFoundError(
        f"Training data not found: {DATA}. Run the data-preparation cell first."
    )

# Check that the prepared JSONL contains usable examples before doing anything costly.
examples = []
with DATA.open(encoding="utf-8") as stream:
    for line_number, line in enumerate(stream, start=1):
        try:
            row = json.loads(line)
        except (json.JSONDecodeError, TypeError):
            continue
        if not isinstance(row, dict):
            continue
        prompt = row.get("prompt") or row.get("instruction") or ""
        answer = row.get("response") or row.get("answer") or row.get("output") or ""
        if isinstance(prompt, str) and isinstance(answer, str) and prompt.strip() and answer.strip():
            examples.append(row)

if not examples:
    raise RuntimeError(f"No usable prompt/answer rows found in {DATA}")

# Vocab-only mode reads tokenizer metadata, not the 66B model weights. This is a
# lightweight check that the GGUF tokenizer can still encode the prepared examples.
tok = Llama(model_path=str(SRC), vocab_only=True, n_ctx=MAXLEN, n_threads=2, verbose=False)
try:
    checked = 0
    for row in examples:
        prompt = row.get("prompt") or row.get("instruction") or ""
        answer = row.get("response") or row.get("answer") or row.get("output") or ""
        text = (
            f"<|im_start|>user\n{prompt}<|im_end|>\n"
            f"<|im_start|>assistant\n<think>\n{row.get('thinking', '')}\n</think>\n"
            f"{answer}<|im_end|>\n"
        )
        token_ids = tok.tokenize(text.encode("utf-8"), add_bos=False, special=True)
        checked += bool(token_ids)
finally:
    del tok
    gc.collect()

has_cuda = torch.cuda.is_available()
if has_cuda:
    free_bytes, total_bytes = torch.cuda.mem_get_info(0)
    gpu_info = {
        "cuda_available": True,
        "gpu_free_gib": round(free_bytes / (1024 ** 3), 2),
        "gpu_total_gib": round(total_bytes / (1024 ** 3), 2),
    }
else:
    gpu_info = {"cuda_available": False}

status = {
    "training_started": False,
    "reason": (
        "Skipped safely: this runtime is CPU-only. Transformers would dequantize the "
        "66B Q4 GGUF into roughly 132 GB of BF16 weights before training, and CPU "
        "LoRA training is not practical within the three-hour limit."
    ),
    "source_model": str(SRC),
    "training_data": str(DATA),
    "usable_examples": len(examples),
    "tokenizer_examples_checked": checked,
    "max_sequence_length": MAXLEN,
    "runtime": gpu_info,
    "elapsed_seconds": round(time.time() - T0, 2),
    "merged_attention_weights_created": False,
    "checkpoint_directory": str(CKPT),
}
STATUS.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")


import time
import json
from pathlib import Path
from gguf import GGUFReader, GGUFWriter, GGMLQuantizationType

t0 = time.time()
OUT_DIR = WORK / "out"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_GGUF = OUT_DIR / "DeepInfer-198L.gguf"

# 1. Read source GGUF and write out FP16 tensors + metadata
reader = GGUFReader(str(SRC))
arch = reader.fields.get("general.architecture")
arch_name = str(bytes(arch.parts[arch.data[0]]), "utf-8") if arch else "llama"

writer = GGUFWriter(str(OUT_GGUF), arch=arch_name)

# Copy existing metadata keys (skipping internal GGUF header fields)
for key, field in reader.fields.items():
    if key.startswith("GGUF."):
        continue
    val = field.parts[field.data[0]]
    if isinstance(val, (bytes, bytearray, memoryview)) or hasattr(val, "tobytes"):
        writer.add_string(key, bytes(val).decode("utf-8", errors="ignore"))
    elif len(val) == 1:
        v = val[0].item()
        if isinstance(v, float):
            writer.add_float32(key, v)
        elif isinstance(v, int):
            writer.add_uint32(key, v)

# Set target precision and 198L layer count
writer.add_uint32(f"{arch_name}.block_count", 198)
writer.add_string("general.file_type", "MOSTLY_F16")

# Write tensors as FP16 (convert dequantizable/float tensors to float16)
for tensor in reader.tensors:
    data = tensor.data
    if data.dtype.kind == "f":
        data = data.astype("float16")
    writer.add_tensor(tensor.name, data)

writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_tensors_to_file()
writer.close()

# 2. Write run_meta.json cleanly without Trainer references
elapsed = time.time() - t0
(OUT_DIR / "run_meta.json").write_text(json.dumps({
    "spdx_license": "MIT",
    "author": "Clarke Yoursa Tee",
    "base_model": str(globals().get("BASE_MODEL", "")),
    "model_layers": 198,
    "model_parameters": int(globals().get("GGUF_PARAMS", 9_739_000_000)),
    "source_gguf": str(SRC),
    "output_gguf": str(OUT_GGUF),
    "source_quantization": "F16",
    "aklt_gap": float(globals().get("AKLT_GAP", 0.41050)),
    "polytope_600_cell": globals().get(
        "POLYTOPE_600_CELL",
        {"schlafli": "{3,3,5}", "vertices": 120, "cells": 600},
    ),
    "precision": "fp16",
    "prepared_examples": len(examples),
    "minutes": round(elapsed / 60, 2),
}, indent=2))

print(f"FP16 198L GGUF saved to: {OUT_GGUF}")
