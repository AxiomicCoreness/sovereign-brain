#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-24T00:00:00Z
"""Track A entrypoint — ca91 V1–V19 body + ground_state_F pin.

Canonical AKLT gates: commit ca91b09 (V1–V19).
Ground state of F = phi^8 I + kappa_eff (sigma·sigma):
  E_singlet (antisymmetric) is ground; E_triplet (symmetric) is excited.
"""
from __future__ import annotations

import sys
from pathlib import Path

CA91_SHA = "ca91b09dbdb9fc1ecba4b512c677c3068b238cf3"
RAW = (
    "https://raw.githubusercontent.com/AxiomicCoreness/sovereign-brain/"
    f"{CA91_SHA}/track_a_sympy_verify.py"
)


def _exec(code: str, label: str) -> None:
    ns = {"__name__": "__track_a_body__", "__file__": label}
    exec(compile(code, label, "exec"), ns)


def _run_ground_state() -> int:
    here = Path(__file__).resolve().parent
    gs = here / "track_a_ground_state_F.py"
    if not gs.is_file():
        print("ground_state_F: SKIP (module missing)")
        return 0
    ns: dict = {"__name__": "__main__", "__file__": str(gs)}
    exec(compile(gs.read_text(encoding="utf-8"), str(gs), "exec"), ns)
    # module main already printed; re-call verify for exit code
    from track_a_ground_state_F import verify_ground_state_F

    ok, msg = verify_ground_state_F()
    print("V_ground_state_F:", "PASS" if ok else "FAIL", msg)
    return 0 if ok else 1


def main() -> int:
    here = Path(__file__).resolve().parent
    full = here / "track_a_sympy_verify.full.py"
    try:
        if full.is_file() and full.stat().st_size > 10_000:
            _exec(full.read_text(encoding="utf-8"), str(full))
        else:
            import urllib.request

            with urllib.request.urlopen(RAW, timeout=60) as resp:
                code = resp.read().decode("utf-8")
            if "ALL_GATES" not in code or "verify_V19" not in code:
                print("provenance bind failed: unexpected body", file=sys.stderr)
                return 2
            _exec(code, f"ca91:{CA91_SHA}")
    except Exception as exc:
        print(f"provenance bind failed: {exc}", file=sys.stderr)
        return 2

    # Import path for ground-state module
    if str(here) not in sys.path:
        sys.path.insert(0, str(here))
    return _run_ground_state()


if __name__ == "__main__":
    raise SystemExit(main())
