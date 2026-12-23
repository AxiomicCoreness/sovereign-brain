# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Copyright (c) 2026 Clarke Yoursa Tee (AxiomicCoreness)
# ============================================================
# 1. Setup, Dependencies, and Global Config
#    Installs/pins the training stack & 600-cell manifold deps,
#    removes torchao (peft's dispatcher raises on <0.16), wires
#    HF_TOKEN if a Kaggle secret exists, and sets global constants
#    including the finalized AKLT spectral gap.
# ============================================================
import math
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

PIN_TRANSFORMERS = True      # 5.x ships a broken transformers.data; pin to 4.x
INSTALL_BNB = False          # True -> try 4-bit (needs a cp313 wheel)

def pip(*pkgs):
    cmd = [sys.executable, "-m", "pip", "install", "-q", "-U", *pkgs]
    print("$", " ".join(cmd[3:]))
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"  [pip failed] {(r.stderr or r.stdout).strip().splitlines()[-1][:160]}")

print(f"python {platform.python_version()} | {platform.platform()}")
print(f"cwd {os.getcwd()}")

# --- 1. torchao has to go before peft is used ---------------------------
r = subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"],
                   capture_output=True, text=True)
print("torchao removed" if r.returncode == 0 else "torchao not installed")

# --- 2. pins & 600-cell topological/geometric dependencies --------------
if PIN_TRANSFORMERS:
    pip("transformers>=4.56,<5")
pip(
    "peft>=0.14,<0.18",
    "accelerate>=0.34",
    "safetensors>=0.4",
    "gguf",
    "sentencepiece",
    "scipy>=1.11",
    "networkx>=3.2",
)
if INSTALL_BNB:
    pip("bitsandbytes>=0.46.1")

# --- 3. HF token, if configured as a Kaggle secret ----------------------
try:
    from kaggle_secrets import UserSecretsClient
    os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
    print("HF_TOKEN set from Kaggle secrets")
except Exception:
    print("HF_TOKEN not set (DeepInfer-198L loads from local GGUF)")

# --- 4. verify ----------------------------------------------------------
import torch
try:
    import transformers
    tv = transformers.__version__
except Exception as exc:
    tv = f"IMPORT FAILED: {exc}"
print(f"torch {torch.__version__} | transformers {tv}")
if torch.cuda.is_available():
    cap = torch.cuda.get_device_capability(0)
    print(f"gpu {torch.cuda.get_device_name(0)} (sm_{cap[0]}{cap[1]}) | "
          f"{torch.cuda.mem_get_info()[1] / 1e9:.1f} GB")
else:
    print("no gpu - training will not work")

# --- 5. global config & finalized invariants (cells 2-8) ----------------
WORK = Path("/work")
WORK.mkdir(parents=True, exist_ok=True)
OUT = WORK / "lora_out"
MERGED = WORK / "merged_fp16_198L"
BASE_MODEL = "DeepInfer-198L"

# Finalized 1D Spin-1 AKLT Haldane spectral gap (Delta_AKLT = 0.41050)
# and 600-cell (hexacosichoron: 120 vertices, 720 edges, 1200 faces, 600 cells)
AKLT_GAP = 0.41050
PHI = (1.0 + math.sqrt(5.0)) / 2.0
POLYTOPE_600_CELL = {
    "schlafli": "{3,3,5}",
    "vertices": 120,
    "edges": 720,
    "faces": 1200,
    "cells": 600,
    "phi": PHI,
}

MAX_SEQ_LEN = 1024
EPOCHS = 1
LR = 2e-4
ACCUM = 8

free_gb = shutil.disk_usage(str(WORK)).free / 1e9
print(f"\nWORK {WORK} ({free_gb:.1f} GB free)")
print(f"OUT {OUT} | MERGED {MERGED}")
print(f"AKLT_GAP {AKLT_GAP:.5f} | 600-cell {POLYTOPE_600_CELL['schlafli']} "
      f"({POLYTOPE_600_CELL['vertices']}V/{POLYTOPE_600_CELL['cells']}C)")
print(f"MAX_SEQ_LEN {MAX_SEQ_LEN} | EPOCHS {EPOCHS} | LR {LR:.1e} | ACCUM {ACCUM}")

if PIN_TRANSFORMERS and tv.startswith("5."):
    print("\n[!] transformers pin did not take effect; review the pip output above.")
else:
    print("\n[ok] transformers & 600-cell dependency check complete.")
