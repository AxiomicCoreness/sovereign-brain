# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Scratch: locate training jsonl anywhere, copy usable ones into WORK for cell 5's fallback
import json, shutil
from pathlib import Path
WORK = Path("/datasets/_deepnote_work")
roots = [Path("/datasets"), Path("/work"), Path("/root"), Path("/home"), Path("/tmp")]
found = []
for r in roots:
    if r.exists():
        found += [p for p in r.rglob("*.jsonl") if p.is_file() and "teacher_cache" not in p.name]
for p in found:
    rows, keys = 0, set()
    for l in p.open(errors="ignore"):
        try:
            d = json.loads(l); rows += 1; keys |= set(d)
        except Exception:
            pass
    ok = bool(keys & {"messages", "instruction", "prompt"})
    print(f"{'USE ' if ok else 'skip'} {rows:6d} rows  {sorted(keys)[:6]}  {p}")
    if ok and rows and p.parent != WORK:
        shutil.copy2(p, WORK / p.name)
print("jsonl now in WORK:", [f.name for f in WORK.glob("*.jsonl")])
for z in WORK.glob("*.zip"):
    print("zip (may hold jsonl, not opened):", z.name, z.stat().st_size // 2**20, "MB")
