# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# ============================================================
# 7c. Merge LoRA into the 198L FP16 base for Cells 7 and 8
#    Run after Cell 5 training and Cell 7b adapter packaging.
# ============================================================
from pathlib import Path

MERGED = Path(globals().get("MERGED", "/work/merged_fp16_198L"))
MERGED.mkdir(parents=True, exist_ok=True)
merged_model = model.merge_and_unload()
merged_model.save_pretrained(str(MERGED), safe_serialization=True)
tok.save_pretrained(str(MERGED))
print(f"Merged 198L FP16 model saved to: {MERGED}")
