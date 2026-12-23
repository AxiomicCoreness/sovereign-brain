#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-23T23:45:00Z
"""Track A entrypoint — provenance bind to sealed gate body.

Canonical implementation: commit ca91b09 track_a_sympy_verify.py
(V1–V19 including V18/V19 (4π)³ radar/CSV gates). ALL PASS at seal.

Resolution order:
  1. Sibling track_a_sympy_verify.full.py (offline / offline CI artifact)
  2. Same-repo raw blob at CA91_SHA (network)
"""
from __future__ import annotations

import sys
from pathlib import Path

CA91_SHA = "ca91b09dbdb9fc1ecba4b512c677c3068b238cf3"
RAW = (
    "https://raw.githubusercontent.com/AxiomicCoreness/sovereign-brain/"
    f"{CA91_SHA}/track_a_sympy_verify.py"
)


def _exec(code: str, label: str) -> int:
    ns = {"__name__": "__main__", "__file__": label}
    exec(compile(code, label, "exec"), ns)
    return 0


def main() -> int:
    here = Path(__file__).resolve().parent
    full = here / "track_a_sympy_verify.full.py"
    if full.is_file() and full.stat().st_size > 10_000:
        return _exec(full.read_text(encoding="utf-8"), str(full))

    try:
        import urllib.request

        with urllib.request.urlopen(RAW, timeout=60) as resp:
            code = resp.read().decode("utf-8")
        if "ALL_GATES" not in code or "verify_V19" not in code:
            print("provenance bind failed: unexpected body", file=sys.stderr)
            return 2
        return _exec(code, f"ca91:{CA91_SHA}")
    except Exception as exc:
        print(f"provenance bind failed: {exc}", file=sys.stderr)
        print(f"Place full body at {full} or ensure network to {RAW}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
