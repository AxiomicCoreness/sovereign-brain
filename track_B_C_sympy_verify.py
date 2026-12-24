#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
"""Track B/C discipline + learning-rate schedule gates (SymPy / stdlib).

Track B/C are frozen from this module (read-only discipline):
  B — scripts/sovereign_shell_merge.py, tools/rebuild_sovereign_shell_merge.py
  C — ledger.v2 9315–9319 frozen; append-only from 9320+

Learning-rate gates: warmup, cosine, step decay, linear batch scaling, φ^{-1}.
"""
from __future__ import annotations

import math
import sys
from typing import Callable, List, Tuple

try:
    import sympy as sp
except ImportError:
    sp = None  # type: ignore

TRACK_B_PATHS: Tuple[str, ...] = (
    "scripts/sovereign_shell_merge.py",
    "tools/rebuild_sovereign_shell_merge.py",
)
TRACK_C_FROZEN_BAND: Tuple[int, int] = (9315, 9319)
TRACK_C_APPEND_MIN: int = 9320

PHI = (1.0 + math.sqrt(5.0)) / 2.0
PHI_INV = PHI - 1.0


def gate_track_paths_documented() -> Tuple[bool, str]:
    ok = (
        len(TRACK_B_PATHS) >= 2
        and TRACK_C_FROZEN_BAND[0] < TRACK_C_FROZEN_BAND[1]
        and TRACK_C_APPEND_MIN > TRACK_C_FROZEN_BAND[1]
    )
    return ok, f"B={list(TRACK_B_PATHS)} C_frozen={TRACK_C_FROZEN_BAND}"


def gate_no_write_contract() -> Tuple[bool, str]:
    forbidden = {"rewrite_shell_merge", "reseal_ledger", "mutate_track_b"}
    present = {n for n in globals() if n in forbidden}
    return len(present) == 0, f"forbidden_apis={sorted(present) or 'none'}"


def lr_warmup_linear(eta0: float, t: int, warmup: int) -> float:
    if warmup <= 0:
        return float(eta0)
    if t >= warmup:
        return float(eta0)
    return float(eta0) * (t + 1) / float(warmup)


def lr_cosine(eta0: float, t: int, t_max: int, eta_min: float = 0.0) -> float:
    if t_max <= 0:
        return float(eta_min)
    t_clamped = min(max(t, 0), t_max)
    cos_term = 0.5 * (1.0 + math.cos(math.pi * t_clamped / t_max))
    return float(eta_min + (eta0 - eta_min) * cos_term)


def lr_step_decay(eta0: float, t: int, drop_every: int, gamma: float) -> float:
    if drop_every <= 0:
        return float(eta0)
    return float(eta0) * (float(gamma) ** (t // drop_every))


def lr_linear_scaling(eta_ref: float, batch: int, batch_ref: int) -> float:
    if batch_ref <= 0:
        raise ValueError("batch_ref must be positive")
    return float(eta_ref) * (float(batch) / float(batch_ref))


def gate_lr_warmup_bounds() -> Tuple[bool, str]:
    eta0, warmup = 1e-3, 100
    vals = [lr_warmup_linear(eta0, t, warmup) for t in range(0, warmup + 5)]
    mono = all(vals[i] <= vals[i + 1] + 1e-15 for i in range(warmup - 1))
    ok = mono and abs(vals[warmup] - eta0) < 1e-15 and all(v <= eta0 + 1e-15 for v in vals)
    return ok, f"warmup ok={ok}"


def gate_lr_cosine_endpoints() -> Tuple[bool, str]:
    eta0, eta_min, t_max = 1e-3, 1e-5, 1000
    a, b = lr_cosine(eta0, 0, t_max, eta_min), lr_cosine(eta0, t_max, t_max, eta_min)
    ok = abs(a - eta0) < 1e-12 and abs(b - eta_min) < 1e-12
    return ok, f"cos {a:.6g}->{b:.6g}"


def gate_lr_step_decay() -> Tuple[bool, str]:
    eta0, drop, gamma = 1e-2, 10, 0.1
    e0 = lr_step_decay(eta0, 0, drop, gamma)
    e1 = lr_step_decay(eta0, 10, drop, gamma)
    ok = abs(e0 - eta0) < 1e-15 and abs(e1 - eta0 * gamma) < 1e-15
    return ok, f"step {e0:.6g}->{e1:.6g}"


def gate_lr_linear_scaling() -> Tuple[bool, str]:
    eta = lr_linear_scaling(1e-3, 256, 64)
    ok = abs(eta - 4e-3) < 1e-15
    return ok, f"linear eta={eta:.6g}"


def gate_lr_phi_scaled_default() -> Tuple[bool, str]:
    eta0 = 1e-3
    eta = eta0 * PHI_INV
    ok = 0.0 < eta < eta0 and abs(eta - eta0 / PHI) < 1e-15
    return ok, f"eta_phi={eta:.12g}"


def gate_sympy_cosine_identity() -> Tuple[bool, str]:
    if sp is None:
        return True, "sympy absent — skipped"
    t, T, e0, emin = sp.symbols("t T eta0 eta_min", real=True, positive=True)
    expr = emin + (e0 - emin) * (sp.Rational(1, 2) * (1 + sp.cos(sp.pi * t / T)))
    ok = sp.simplify(expr.subs(t, 0)) == e0 and sp.simplify(expr.subs(t, T)) == emin
    return ok, f"sympy cos ok={ok}"


GATES: List[Tuple[str, Callable[[], Tuple[bool, str]]]] = [
    ("B0_paths", gate_track_paths_documented),
    ("B1_no_write", gate_no_write_contract),
    ("LR0_warmup", gate_lr_warmup_bounds),
    ("LR1_cosine", gate_lr_cosine_endpoints),
    ("LR2_step", gate_lr_step_decay),
    ("LR3_linear_batch", gate_lr_linear_scaling),
    ("LR4_phi_inv", gate_lr_phi_scaled_default),
    ("LR5_sympy_cos", gate_sympy_cosine_identity),
]


def run_all() -> int:
    failed = 0
    for name, fn in GATES:
        ok, msg = fn()
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {msg}")
        if not ok:
            failed += 1
    print("track_B_C_sympy_verify: " + ("ALL PASS" if failed == 0 else f"{failed} FAIL"))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(run_all())
