# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

import sys
import subprocess
import importlib
import os

def install_and_verify(*packages):
    print(f"Installing {packages} into {sys.executable}...")
    
    # Use sys.executable to ensure it installs into the active venv/kernel environment
    cmd = [sys.executable, "-m", "pip", "install", "-q", "--upgrade", *packages]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"[pip failed] {result.stderr[-500:]}")
        raise RuntimeError(f"Failed to install {packages}")
    
    print("Installation complete. Flushing import caches...")
    
    # Flush import caches to ensure Python sees the new packages
    importlib.invalidate_caches()
    
    # Verify imports
    for pkg in packages:
        mod_name = pkg.split("==")[0].split(">=")[0].strip()
        try:
            mod = importlib.import_module(mod_name)
            version = getattr(mod, "__version__", "unknown")
            print(f"[OK] {mod_name} imported successfully (version: {version})")
        except ImportError as e:
            print(f"[FATAL] Could not import {mod_name} after installation: {e}")
            raise

# Install the required packages for Cell 3
install_and_verify(
    "transformers>=4.56,<5",
    "peft>=0.14,<0.18",
    "accelerate>=0.34",
    "safetensors>=0.4",
    "gguf==0.19.0",
    "sentencepiece"
)

print("\nEnvironment ready. You can now run Cell 3.")
