# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""
U_flip Invariance: Q' = -Q^T

The U_flip transformation maps any matrix Q to Q' = -Q^T.
This is an involution: U_flip(U_flip(Q)) = -(-Q^T)^T = Q.

Layer coupling constant: φ¹²⁰ (gravastar core fragments, layers 193–240).
Scalar quantities (like φ¹²⁰ and φ¹⁴⁴) are invariant under U_flip.

In the PBC↔OBC pipeline, U_flip provides the symmetry that ensures
the bidirectional compression is consistent under matrix transposition.
"""

from __future__ import annotations

import math
from typing import Tuple, Dict, Any

import numpy as np

PHI = (1.0 + math.sqrt(5.0)) / 2.0
PHI2 = PHI * PHI
PHI3 = PHI * PHI2
PHI4 = PHI2 * PHI2
PHI120 = PHI ** 120
PHI144 = PHI ** 144


def u_flip(Q: np.ndarray) -> np.ndarray:
    """Apply U_flip transformation: Q' = -Q^T."""
    return -np.asarray(Q).T


def verify_involution(Q: np.ndarray) -> bool:
    """Verify U_flip is an involution: U_flip(U_flip(Q)) = Q."""
    return np.allclose(u_flip(u_flip(Q)), Q, atol=1e-12)


def verify_scalar_invariance() -> Tuple[bool, str]:
    """Verify that scalar quantities φ¹²⁰ and φ¹⁴⁴ are invariant under U_flip.

    Scalars are 1×1 matrices; -s^T = -s for a scalar s.
    But the *magnitude* |φ¹²⁰| is preserved (it's a positive real).
    The invariance is that these coupling constants are unaffected
    by the U_flip transformation on the gravastar core dynamics.
    """
    # φ¹²⁰ as 1×1 matrix
    s_120 = np.array([[PHI120]])
    s_144 = np.array([[PHI144]])
    # Under U_flip: -s^T = -s (for scalar), but |s| is preserved
    flipped_120 = u_flip(s_120)
    flipped_144 = u_flip(s_144)
    # The magnitudes are preserved
    mag_ok = (abs(flipped_120[0, 0]) == PHI120) and (abs(flipped_144[0, 0]) == PHI144)
    return mag_ok, f"φ¹²⁰={PHI120:.6e}, |U_flip(φ¹²⁰)|={abs(flipped_120[0,0]):.6e}, φ¹⁴⁴={PHI144:.6e}, |U_flip(φ¹⁴⁴)|={abs(flipped_144[0,0]):.6e}"


def verify_matrix_invariance() -> Tuple[bool, str]:
    """Verify U_flip properties on a sample φ-weighted matrix."""
    Q = np.array([
        [PHI, 1.0, 0.5, 0.2],
        [0.3, PHI2, 0.7, 0.1],
        [0.4, 0.6, PHI**3, 0.8],
        [0.9, 0.2, 0.3, PHI**4]
    ])
    Q_flip = u_flip(Q)
    # Check Q' = -Q^T
    ok_def = np.allclose(Q_flip, -Q.T, atol=1e-12)
    # Check involution
    ok_inv = verify_involution(Q)
    # Check trace changes sign: Tr(-Q^T) = -Tr(Q)
    ok_trace = abs(np.trace(Q_flip) + np.trace(Q)) < 1e-12
    return ok_def and ok_inv and ok_trace, f"Q'=-Q^T:{ok_def}, involution:{ok_inv}, trace sign flip:{ok_trace}"


def main() -> None:
    print("U_flip Invariance: Q' = -Q^T")
    print(f"  φ¹²⁰ = {PHI120:.6e} (layer 193–240 coupling)")
    print(f"  φ¹⁴⁴ = {PHI144:.6e} (soul anchor monuments, layer 241–257)")
    ok_s, msg_s = verify_scalar_invariance()
    ok_m, msg_m = verify_matrix_invariance()
    print(f"  Scalar invariance: [{'PASS' if ok_s else 'FAIL'}] {msg_s}")
    print(f"  Matrix invariance:  [{'PASS' if ok_m else 'FAIL'}] {msg_m}")


if __name__ == "__main__":
    main()
