# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

import os, re, shutil
from pathlib import Path

parts = sorted(
    Path("/work").rglob("Ink2-uad-F16.gguf.part*"),
    key=lambda p: int(re.search(r"part(\d+)$", p.name).group(1))
)
assert parts, "No Ink2-uad-F16.gguf.part* files found under /work"

# Deduplicate if any part appears in multiple search paths
seen_names = set()
unique_parts = []
for p in parts:
    if p.name not in seen_names:
        seen_names.add(p.name)
        unique_parts.append(p)

dest = Path("/work/out/Ink2-uad-F16.gguf")
dest.parent.mkdir(parents=True, exist_ok=True)
tmp = dest.with_suffix(".gguf.tmp")

total_expected = sum(p.stat().st_size for p in unique_parts)
free_disk = shutil.disk_usage(dest.parent).free
print(f"Found {len(unique_parts)} parts ({total_expected / 1e9:.2f} GB) | Free disk: {free_disk / 1e9:.2f} GB")
assert free_disk > total_expected, f"Insufficient disk space: need {total_expected / 1e9:.2f} GB, have {free_disk / 1e9:.2f} GB"

with open(tmp, "wb") as out_f:
    for p in unique_parts:
        print(f"  appending {p.name} ({p.stat().st_size / 1e9:.2f} GB)...", flush=True)
        with open(p, "rb") as in_f:
            shutil.copyfileobj(in_f, out_f, length=16 * 1024 * 1024)
    out_f.flush()
    os.fsync(out_f.fileno())

os.replace(tmp, dest)

# Verify GGUF magic header ('GGUF') and exact byte count
with open(dest, "rb") as chk:
    magic = chk.read(4)
assert magic == b"GGUF", f"Invalid GGUF header after join: {magic!r}"
assert dest.stat().st_size == total_expected, "Joined file size mismatch"

print(f"[OK] Joined {dest} ({dest.stat().st_size / 1e9:.2f} GB) | header={magic.decode()}")
