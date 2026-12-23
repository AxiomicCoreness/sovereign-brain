# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# ============================================================
# 7b. Package the LoRA adapter for download
# ============================================================
import hashlib
import json
import zipfile
from pathlib import Path

WORK = Path(globals().get("WORK", "/kaggle/working"))
OUT = Path(globals().get("OUT", WORK / "lora_out"))
ZIP_PATH = WORK / "lora_out.zip"

if not (OUT / "adapter" / "adapter_model.safetensors").exists():
    raise FileNotFoundError(f"no adapter under {OUT} - run cell 5 first")

def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()

src_mb = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) / 1e6
print(f"source: {OUT}  ({src_mb:.1f} MB)")

meta = {}
_meta_path = OUT / "adapter" / "run_meta.json"
if _meta_path.exists():
    meta = json.loads(_meta_path.read_text())

_meta_base = str(meta.get("base_model") or "")
if _meta_base and "deepinfer-198l" not in _meta_base.lower():
    raise RuntimeError(
        f"Adapter metadata names a different base model: {_meta_base!r}. "
        "Run the adapter training cell with the current DeepInfer 198L loader before packaging."
    )

readme_base = _meta_base or "DeepInfer-198L GGUF"
model_params = meta.get("model_parameters", 9_730_000_000)
try:
    model_params_display = f"{int(model_params):,} ({int(model_params) / 1e9:.2f}B)"
except (TypeError, ValueError):
    model_params_display = str(model_params)
source_gguf = meta.get("source_gguf") or globals().get("GGUF_PATH", "DeepInfer-198L.gguf")
source_quantization = meta.get("source_quantization", "Q4_K_M")
training_precision = meta.get("precision", "fp16")
capability_lineage = meta.get(
    "capability_lineage",
    "H3/MiniMax capabilities baked into early layers of the historical DeepInfer stack (owner-provided provenance)",
)
aklt_gap = meta.get("aklt_gap", globals().get("AKLT_GAP", 0.41050))
polytope = meta.get(
    "polytope_600_cell",
    globals().get(
        "POLYTOPE_600_CELL",
        {"schlafli": "{3,3,5}", "vertices": 120, "cells": 600},
    ),
)

readme = f"""# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Clarke Yoursa Tee (AciomicCoreness)

DeepInfer-198L — LoRA adapter (r={meta.get('rank', '?')}, alpha={meta.get('alpha', '?')})

base model        : {readme_base}
architecture      : DeepInfer, {meta.get('model_layers', 198)} layers
parameters        : {model_params_display}
source GGUF       : {source_gguf}
GGUF quantization : {source_quantization} (on disk)
training dtype    : {training_precision} (loaded/dequantized to this dtype for LoRA training)
AKLT spectral gap : {aklt_gap}
600-cell manifold : {polytope.get('schlafli', '{3,3,5}')} ({polytope.get('vertices', 120)} vertices, {polytope.get('cells', 600)} cells)
capability lineage: {capability_lineage}
steps             : {meta.get('optimizer_steps', '?')}  ({meta.get('minutes', '?')} min, lr {meta.get('lr', '?')})
loss              : {meta.get('first_loss', '?')} -> {meta.get('last_loss', '?')}

This is a LoRA adapter, not a standalone model. It is for the matching
DeepInfer-198L base and tokenizer/config; it is not a Qwen 1.5B adapter.

To attach it, load the matching DeepInfer-198L base first, then:
  from peft import PeftModel
  model = PeftModel.from_pretrained(deepinfer_base_model, "lora_out/adapter")

To merge before exporting a new GGUF:
  merged = model.merge_and_unload()
  merged.save_pretrained("merged_fp16_198L", safe_serialization=True)
  tok.save_pretrained("merged_fp16_198L")
  # Convert the merged FP16 model to GGUF, then quantize that new GGUF.
"""
readme += f"\nadapter_model.safetensors sha256: {sha256(OUT / 'adapter' / 'adapter_model.safetensors')}\n"

if ZIP_PATH.exists():
    print(f"replacing existing {ZIP_PATH.name}")
    ZIP_PATH.unlink()

print("zipping...")
with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            zf.write(p, arcname=str(p.relative_to(WORK)))
    zf.writestr("README.txt", readme)

with zipfile.ZipFile(ZIP_PATH) as zf:
    names = zf.namelist()
    bad = zf.testzip()
    if bad:
        raise RuntimeError(f"corrupt entry: {bad}")

must = ["lora_out/adapter/adapter_model.safetensors",
        "lora_out/adapter/adapter_config.json"]
missing = [m for m in must if m not in names]

zip_mb = ZIP_PATH.stat().st_size / 1e6
print(f"\nwrote {ZIP_PATH}")
print(f"  entries : {len(names)}")
for n in names:
    print(f"    {n}")
print(f"  size    : {zip_mb:.1f} MB  (source {src_mb:.1f} MB)")
print(f"  sha256  : {sha256(ZIP_PATH)}")

if missing:
    raise RuntimeError(f"archive is missing: {missing}")
print("\nKaggle: Save Version -> Output tab -> lora_out.zip")
