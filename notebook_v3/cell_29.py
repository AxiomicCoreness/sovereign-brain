# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Scratch: reinstall libs after machine/kernel reset (prebuilt wheels, no compile, no model downloads)
import subprocess, sys, shutil
gpu = shutil.which("nvidia-smi") is not None
idx = "https://abetlen.github.io/llama-cpp-python/whl/" + ("cu121" if gpu else "cpu")
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--prefer-binary", "--only-binary=llama-cpp-python",
                "--extra-index-url", idx, "llama-cpp-python"], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--prefer-binary",
                "transformers>=4.45,<5", "peft>=0.12", "accelerate", "gguf>=0.10", "sentencepiece"], check=True)
import llama_cpp, transformers, peft, torch
print("OK llama_cpp", llama_cpp.__version__, "| transformers", transformers.__version__, "| GPU", torch.cuda.is_available())
