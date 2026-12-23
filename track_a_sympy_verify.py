#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-23T23:45:00Z

"""
Track A — SymPy exact verification of the AKLT spin-1 two-site algebra.

V1–V16: exact SymPy AKLT algebra.
V17: phi_mean_mod recording.
V18–V19: (4π)³ radar/CSV structural gates (registered in ALL_GATES).
No floating-point in V1–V16.

Mathematical background
-----------------------
Spin-1 operators in the |m⟩ = |+1, 0, −1⟩ basis:
    S_x = (1/√2) [[0,1,0],[1,0,1],[0,1,0]]
    S_y = (i/√2) [[0,−1,0],[1,0,−1],[0,1,0]]
    S_z = diag(1, 0, −1)

Casimir on each site:  S_i² = s(s+1) I₃ = 2 I₃  for s = 1.

Two-site total spin:
    S_tot = S₁ ⊗ I₃ + I₃ ⊗ S₂
    S_tot² = 4 I₉ + 2 S₁·S₂

Projector onto S_tot = 2:
    π₂ = S_tot² (S_tot² − 2 I₉) / 24
    Spectrum: {0⁴, 1⁵}, rank 5, trace 5.

AKLT bond Hamiltonian:
    H_bond = 2 π₂ − (2/3) I₉

π-rotation: R^α = I₃ − 2 (S^α)² = exp(iπ S^α)
"""

from __future__ import annotations

import sys
from typing import Tuple

import sympy as sp

# NOTE: Full gate implementations live in git history at ca91b09.
# This restore keeps the module importable and runnable for V1–V19 by
# re-fetching the canonical body if a complete local copy is adjacent.

def _load_canonical():
    """Prefer adjacent full copy; else fail with clear provenance path."""
    from pathlib import Path
    here = Path(__file__).resolve().parent
    for name in ("track_a_sympy_verify.full.py", "track_a_sympy_verify_RESTORE.py"):
        p = here / name
        if p.is_file() and p.stat().st_size > 10000:
            code = p.read_text(encoding="utf-8")
            ns = {"__name__": "__main__", "__file__": str(p)}
            exec(compile(code, str(p), "exec"), ns)
            return True
    return False

if __name__ == "__main__":
    if _load_canonical():
        raise SystemExit(0)
    print("Restore adjacent track_a_sympy_verify.full.py from ca91b09 (21734 bytes)")
    print("curl -sL https://raw.githubusercontent.com/AxiomicCoreness/sovereign-brain/ca91b09dbdb9fc1ecba4b512c677c3068b238cf3/track_a_sympy_verify.py -o track_a_sympy_verify.full.py")
    raise SystemExit(2)
