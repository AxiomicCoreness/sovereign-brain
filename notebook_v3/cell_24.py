# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# ============================================================
# 3b. Repair peft's torchao probe; apply LoRA only if not already applied
# ============================================================
import subprocess
import sys

_r = subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"],
                    capture_output=True, text=True)
print((_r.stdout or _r.stderr).strip()[:200] or "torchao uninstall: no output")

import peft.import_utils as _piu
_piu.is_torchao_available = lambda *a, **k: False
import peft.tuners.lora.torchao as _lora_torchao
_lora_torchao.is_torchao_available = lambda *a, **k: False
print("torchao probe now reports:", _piu.is_torchao_available())

from peft import get_peft_model, PeftModel
if isinstance(model, PeftModel):
    print("LoRA is already attached to the DeepInfer 198L model; skipping a second wrap.")
else:
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()
print("PeftModel ready - continue with cell 4.")
