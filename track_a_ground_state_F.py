#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-23T23:00:00Z
"""Track A — Heisenberg F ground state (antisymmetric singlet).

  F = phi^8 I_4 + kappa_eff (sigma · sigma)
  kappa_eff = phi^4 * sqrt(7)
  sigma · sigma = 2P - I   (P = swap)

  E_triplet (sym, P=+1)  = phi^8 + kappa_eff
  E_singlet (anti, P=-1) = phi^8 - 3 kappa_eff   ← GROUND STATE

Rounded display values: kappa≈18.135, E_t≈65.114, E_s≈-7.427.
"""
from __future__ import annotations

import math
from typing import Tuple

import numpy as np

PHI = (1.0 + math.sqrt(5.0)) / 2.0
PHI4 = PHI**4
PHI8 = PHI**8
KAPPA_EFF = PHI4 * math.sqrt(7.0)
E_TRIPLET = PHI8 + KAPPA_EFF
E_SINGLET = PHI8 - 3.0 * KAPPA_EFF


def build_F() -> np.ndarray:
    sx = np.array([[0, 1], [1, 0]], dtype=complex)
    sy = np.array([[0, -1j], [1j, 0]], dtype=complex)
    sz = np.array([[1, 0], [0, -1]], dtype=complex)
    I2 = np.eye(2, dtype=complex)
    sigma_dot = np.kron(sx, sx) + np.kron(sy, sy) + np.kron(sz, sz)
    return PHI8 * np.kron(I2, I2) + KAPPA_EFF * sigma_dot


def verify_ground_state_F(rtol: float = 1e-9) -> Tuple[bool, str]:
    F = build_F()
    evals = np.sort(np.linalg.eigvalsh(F).real)
    # spectrum: one singlet + three-fold triplet
    ok_singlet = abs(evals[0] - E_SINGLET) <= rtol * max(1.0, abs(E_SINGLET))
    ok_triplet = all(
        abs(evals[i] - E_TRIPLET) <= rtol * max(1.0, abs(E_TRIPLET)) for i in range(1, 4)
    )
    psi_f = np.array([1, 0], dtype=complex)
    psi_2 = np.array([0, 1], dtype=complex)
    omega_sym = (np.kron(psi_f, psi_2) + np.kron(psi_2, psi_f)) / math.sqrt(2)
    omega_anti = (np.kron(psi_f, psi_2) - np.kron(psi_2, psi_f)) / math.sqrt(2)
    e_sym = float(np.vdot(omega_sym, F @ omega_sym).real)
    e_anti = float(np.vdot(omega_anti, F @ omega_anti).real)
    ok_order = e_anti < e_sym
    ok = ok_singlet and ok_triplet and ok_order
    msg = (
        f"kappa_eff={KAPPA_EFF:.6f} E_s={E_SINGLET:.6f} E_t={E_TRIPLET:.6f} "
        f"E(anti)={e_anti:.6f} E(sym)={e_sym:.6f} ground=antisymmetric:{ok_order}"
    )
    return ok, msg


def main() -> int:
    ok, msg = verify_ground_state_F()
    print("V_ground_state_F:", "PASS" if ok else "FAIL", msg)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
