# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Cell 6 — publish the completed 132L -> 198L GGUF; ignore the 1.5B checkpoint.
from pathlib import Path
import os
import shutil
import gguf

SOURCE = Path("/work/out/DeepInfer-198L.gguf")
DEST = Path("/work/DeepInfer-198L.gguf")
PART = DEST.with_name(DEST.name + ".part")

if not SOURCE.is_file():
    raise FileNotFoundError(f"198L GGUF not found: {SOURCE}")

reader = gguf.GGUFReader(str(SOURCE))
arch_value = reader.fields["general.architecture"].contents()
arch = arch_value.decode() if isinstance(arch_value, bytes) else str(arch_value)
blocks = int(reader.fields[f"{arch}.block_count"].contents())
if blocks != 198:
    raise ValueError(f"Expected a 198-block GGUF; found {blocks}.")

router_field = reader.fields.get("deepinfer.router.shape")
if router_field is not None:
    router_shape = [int(x) for x in router_field.contents()]
    if router_shape[0] != 6:
        raise ValueError(f"Expected a six-output router; found {router_shape}.")

size = SOURCE.stat().st_size
if PART.exists() or PART.is_symlink():
    PART.unlink()

try:
    os.link(SOURCE, PART)  # no extra storage if these paths share a filesystem
    mode = "hard link"
except OSError:
    free = shutil.disk_usage(DEST.parent).free
    if free < size * 1.05:
        raise OSError(f"Need about {size / 1e9:.2f} GB free to publish into {DEST.parent}.")
    shutil.copy2(SOURCE, PART)
    mode = "copy"

os.replace(PART, DEST)
check = gguf.GGUFReader(str(DEST))
if int(check.fields[f"{arch}.block_count"].contents()) != 198:
    raise RuntimeError(f"Published file failed 198-block verification: {DEST}")

print(f"198L GGUF written: {DEST} | {size / 1e9:.2f} GB | {mode}", flush=True)
