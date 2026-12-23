<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# notebook_v3 — Normalized from v3_Untitled_notebook.ipynb

Source: `v3_Untitled_notebook.ipynb` (36 cells: 34 code + 2 markdown, 870 KB).
Normalized: 33 unique code cells extracted, 3 syntax errors fixed, 1 normalized notebook rebuilt.

## Fixes applied

| Cell | Error | Fix |
|------|-------|-----|
| `cell_12.py:889` | `SyntaxError: invalid decimal literal` — dangling f-string fragment `T_GB:.2f} GB...` | Removed orphaned fragment (line 888 `print("DI132L_REASONING_VERIFY_OK")` is the complete statement) |
| `cell_21.py:9` | `SyntaxError: invalid syntax` — Jupyter magic `!pip install` | Converted to `subprocess.run([sys.executable, "-m", "pip", "install", ...])` |
| `cell_34.py:278` | `IndentationError: unexpected indent` — 6 spaces instead of 4 | Fixed to 4-space indent |

## Cell inventory (33 unique)

| Cell | Lines | Description |
|------|-------|-------------|
| 00 | 1653 | SPDX header + setup, installs, global config |
| 01 | 526 | SPDX header + setup (alternate) |
| 03 | 381 | Imports (os, sys, gc, mmap, shutil, hashlib, subprocess, ...) |
| 04 | 430 | CELL 2: Quantize DeepInfer-132L.gguf -> Q5_K_S / Q6_K |
| 05 | 418 | Imports (alternate) |
| 06 | 198 | CELL 2: Quantize DeepInfer-132L + Train |
| 07 | 333 | Imports + datetime |
| 08 | 888 | CELL 1: Train Student Tensors (.npz) Against Inkling-2-Mini |
| 09 | 43 | install_and_verify helper |
| 10 | 15 | gguf import stub |
| 11 | 327 | Imports (alternate) |
| 12 | 888 | CELL 1: Train Student Tensors (near-duplicate of 08, +1 line) |
| 13 | 13 | Imports |
| 14 | 325 | SPDX header + quantize |
| 15 | 349 | Copyright header + quantize |
| 16 | 165 | SPDX header + merge |
| 17 | 43 | Reassemble Ink2-uad-F16.gguf parts |
| 18 | 180 | gc/mmap/zip imports + audit |
| 19 | 109 | SPDX header + package |
| 20 | 191 | Load and Normalize Dataset |
| 21 | 170 | Load DeepInfer 198L GGUF for FP16 LoRA |
| 22 | 23 | Locate training jsonl (scratch) |
| 24 | 23 | Repair peft torchao probe; apply LoRA |
| 25 | 125 | Tokenize & Mask Prompts |
| 26 | 163 | Train the LoRA Adapter |
| 27 | 237 | Vectorized NumPy single-cell |
| 28 | 102 | prepared_sft.jsonl builder |
| 29 | 10 | Reinstall libs after reset (scratch) |
| 30 | 46 | Publish 132L -> 198L GGUF |
| 31 | 123 | Package LoRA adapter for download |
| 32 | 12 | Merge LoRA into 198L FP16 base |
| 33 | 162 | Locate and package 198L FP16 merge |
| 34 | 293 | ink2_cell2_quantize_and_audit |

## Files

- `cell_NN.py` — individual extracted code cells (all pass `py_compile`)
- `v3_normalized.ipynb` — rebuilt notebook (nbformat 4.5, 33 code cells, no outputs)
