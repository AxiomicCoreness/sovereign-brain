# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

import os
import sys
import site
import importlib
import subprocess

try:
    import gguf
except ModuleNotFoundError:
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-cache-dir", "gguf==0.19.0"], check=True)
    importlib.invalidate_caches()
    for sp in site.getsitepackages() + [site.getusersitepackages()]:
        if sp and sp not in sys.path and os.path.isdir(sp):
            sys.path.insert(0, sp)
    import gguf
