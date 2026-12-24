#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-24T00:00:00Z

"""Enumerate symlinks, text stubs, and Windows error codes in the repo tree.

Diagnostic companion to verify_tree.py. Does NOT fail — purely informational.

Categories:
  links    — real symlinks (is_symlink() == True)
  stubs    — regular files that look like core.symlinks=false text stubs
  winerror — symlinks that failed to resolve with WinError 1314/1920

Usage:
  python scripts/diagnose_symlinks.py [--root PATH]
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import List, Dict

SKIP_DIRS = {
    ".git", "__pycache__", ".pytest_cache", ".mypy_cache",
    "node_modules", ".venv", "venv", "env", ".tox", ".nox",
    ".merge", ".worker-hooks",
    "transformers", ".transformers", "site-packages",
}


def find_repo_root(start: Path) -> Path:
    p = start.resolve()
    for candidate in [p, *p.parents]:
        if (candidate / ".git").exists():
            return candidate
    return start.resolve()


def diagnose(root: Path) -> Dict[str, List[str]]:
    links: List[str] = []
    stubs: List[str] = []
    winerrors: List[str] = []

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in dirnames + filenames:
            p = Path(dirpath) / name
            rel = p.relative_to(root)

            if p.is_symlink():
                try:
                    target = p.resolve(strict=True)
                    links.append(f"{rel} -> {target.relative_to(root)}")
                except (OSError, RuntimeError) as e:
                    msg = str(e)
                    if "1314" in msg or "1920" in msg or "WinError" in msg:
                        winerrors.append(f"{rel}: {e}")
                    else:
                        links.append(f"{rel} -> DANGLING: {e}")
            elif p.is_file() and p.stat().st_size < 512:
                try:
                    content = p.read_text(encoding="utf-8", errors="replace").strip()
                except OSError:
                    continue
                if content and "\n" not in content and "/" in content:
                    candidate = (p.parent / content).resolve()
                    if candidate.exists():
                        stubs.append(f"{rel} -> {content}")

    return {"links": links, "stubs": stubs, "winerror": winerrors}


def main() -> int:
    root = find_repo_root(Path.cwd())
    if "--root" in sys.argv:
        idx = sys.argv.index("--root")
        root = Path(sys.argv[idx + 1]).resolve()

    print(f"Symlink Diagnostics — root = {root}")
    print("=" * 60)

    result = diagnose(root)

    print(f"\n[links] {len(result['links'])} real symlink(s):")
    for entry in sorted(result["links"]):
        print(f"  {entry}")

    print(f"\n[stubs] {len(result['stubs'])} text stub(s) "
          f"(core.symlinks=false candidates):")
    for entry in sorted(result["stubs"]):
        print(f"  {entry}")

    print(f"\n[winerror] {len(result['winerror'])} Windows privilege/reparse issue(s):")
    for entry in sorted(result["winerror"]):
        print(f"  {entry}")

    print("\n" + "=" * 60)
    total = sum(len(v) for v in result.values())
    print(f"Total: {total} item(s) "
          f"({len(result['links'])} links, "
          f"{len(result['stubs'])} stubs, "
          f"{len(result['winerror'])} winerror)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
