#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-24T00:00:00Z
"""Cold-start BACnet / codec tree walker.

On Windows clones, symlink privilege (WinError 1314) and reparse (1920)
failures must be caught *before* os.walk descends into vendor binary trees
(transformers, torch, *.gguf dumps). followlinks=False always.

Usage:
  python scripts/cold_start_bacnet_tree.py [root]
Default root: src/BACnetCodec4cj or BACnetCodec4cj if present, else cwd.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

PRUNE = {
    ".git", "__pycache__", "node_modules", ".venv", "venv",
    "transformers", "torch", "onnx", "bin", ".cache",
}


def _onerror(err: OSError) -> None:
    winerr = getattr(err, "winerror", None)
    if winerr in (1314, 1920) or isinstance(err, FileNotFoundError):
        return
    print(f"walk skip: {err}", file=sys.stderr)


def find_bacnet_root(start: Path) -> Path | None:
    for name in ("src/BACnetCodec4cj", "BACnetCodec4cj"):
        p = start / name
        if p.is_dir():
            return p
    return None


def walk_safe(root: Path) -> list[Path]:
    out: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(
        root, followlinks=False, onerror=_onerror
    ):
        dirnames[:] = [d for d in dirnames if d not in PRUNE and "transformers" not in d.lower()]
        for name in filenames:
            out.append(Path(dirpath) / name)
    return out


def main() -> int:
    start = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    root = find_bacnet_root(start) or start
    print(f"cold_start_bacnet_tree root={root}")
    files = walk_safe(root)
    cj = [p for p in files if p.suffix == ".cj"]
    print(f"files={len(files)} cj={len(cj)}")
    for p in cj[:20]:
        print(f"  {p.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
