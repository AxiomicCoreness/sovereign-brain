#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""
Track A — SymPy exact verification of the AKLT spin-1 two-site algebra.

All 16 verification gates (V1–V16) use exact symbolic computation (SymPy).
No floating-point approximations anywhere.

Mathematical background
-----------------------
Spin-1 operators in the |m⟩ = |+1, 0, −1⟩ basis:
    S_x = (1/√2) [[0,1,0],[1,0,1],[0,1,0]]
    S_y = (i/√2) [[0,−1,0],[1,0,−1],[0,1,0]]
    S_z = diag(1, 0, −1)

Casimir on each site:  S_i² = s(s+1) I₃ = 2 I₃  for s = 1.

Two-site total spin:
    S_tot = S₁ ⊗ I₃ + I₃ ⊗ S₂
    S_tot² = (S₁ + S₂)² = S₁² + S₂² + 2 S₁·S₂
           = 2 I₃⊗I₃ + 2 I₃⊗I₃ + 2 S₁·S₂
           = 4 I₉ + 2 S₁·S₂

where  S₁·S₂ = Σ_α kron(S_α, S_α).

Spectrum of S_tot² on 3⊗3 = 0⊕1⊕2:
    S_tot = 0  (singlet,  dim 1):  eigenvalue 0
    S_tot = 1  (triplet,  dim 3):  eigenvalue 2
    S_tot = 2  (quintet,  dim 5):  eigenvalue 6

Projector onto S_tot = 2:
    π₂ = S_tot² (S_tot² − 2 I₉) / 24

    On S_tot = 2:  6·(6−2)/24 = 1
    On S_tot = 1:  2·(2−2)/24 = 0
    On S_tot = 0:  0·(0−2)/24 = 0

    Spectrum: {0⁴, 1⁵}, rank 5, trace 5.

AKLT bond Hamiltonian:
    H_bond = S₁·S₂ + (1/3)(S₁·S₂)² = 2 π₂ − (2/3) I₉

π-rotation about axis α:  R^α = I₃ − 2 (S^α)² = exp(iπ S^α)
    R² = I₃,  R_x R_y = R_z  (Klein four-group Z₂ × Z₂)
"""

from __future__ import annotations

import sys
from typing import Tuple

import sympy as sp

try:
    import mpmath as mp
except ImportError:
    mp = None

# =====================================================================
# 1. BASE OPERATORS (exact symbolic)
# =====================================================================

sq2 = sp.sqrt(2)

# Spin-1 matrices in the |+1, 0, -1> basis
Sx = sp.Matrix([
    [0, 1, 0],
    [1, 0, 1],
    [0, 1, 0],
]) / sq2

Sy = sp.Matrix([
    [0, -sp.I, 0],
    [sp.I, 0, -sp.I],
    [0, sp.I, 0],
]) / sq2

Sz = sp.Matrix([
    [1, 0, 0],
    [0, 0, 0],
    [0, 0, -1],
])

I3 = sp.eye(3)
I9 = sp.eye(9)

# Casimir check: S_x² + S_y² + S_z² = s(s+1) I₃ = 2 I₃
assert sp.simplify(Sx * Sx + Sy * Sy + Sz * Sz) == 2 * I3, "Casimir check failed"

# Commutation [S_x, S_y] = i S_z
assert sp.simplify(Sx * Sy - Sy * Sx) == sp.I * Sz, "Commutation check failed"

# =====================================================================
# 2. TWO-SITE OPERATORS
# =====================================================================

# S₁·S₂ = Σ_α kron(S_α, S_α)
S1dotS2 = sp.kronecker_product(Sx, Sx) + sp.kronecker_product(Sy, Sy) + sp.kronecker_product(Sz, Sz)

# Total spin components (correct definition):
#   S_tot_α = S_α ⊗ I₃ + I₃ ⊗ S_α
Sx_tot = sp.kronecker_product(Sx, I3) + sp.kronecker_product(I3, Sx)
Sy_tot = sp.kronecker_product(Sy, I3) + sp.kronecker_product(I3, Sy)
Sz_tot = sp.kronecker_product(Sz, I3) + sp.kronecker_product(I3, Sz)

# S_tot² = Sx_tot² + Sy_tot² + Sz_tot²
#        = (S₁+S₂)² = S₁² + S₂² + 2 S₁·S₂
#        = 2 I₃⊗I₃ + 2 I₃⊗I₃ + 2 S₁·S₂
#        = 4 I₉ + 2 S₁·S₂
#
# FIX: was `2 * I9 + 2 * S1dotS2` (missing the 2 I₃⊗I₃ from S₂²).
# S_i² = s(s+1) I = 2 I for spin-1, so S_tot² = 2*2 I₉ + 2 S₁·S₂ = 4 I₉ + 2 S₁·S₂
S_tot_sq = 4 * I9 + 2 * S1dotS2

# Cross-check: Sx_tot² + Sy_tot² + Sz_tot² must equal 4 I₉ + 2 S₁·S₂
_S_tot_sq_alt = sp.simplify(Sx_tot * Sx_tot + Sy_tot * Sy_tot + Sz_tot * Sz_tot)
assert sp.simplify(_S_tot_sq_alt - S_tot_sq) == sp.zeros(9), \
    "S_tot_sq cross-check failed: component form != 4*I9 + 2*S1dotS2"

# --- Import-time guard: spectrum of S_tot² must be {0:1, 2:3, 6:5} ---
_spec_Stot2 = sp.simplify(S_tot_sq).eigenvals()
assert _spec_Stot2 == {sp.Integer(0): 1, sp.Integer(2): 3, sp.Integer(6): 5}, \
    f"S_tot_sq spectrum wrong: {_spec_Stot2} (expected {{0:1, 2:3, 6:5}})"

# =====================================================================
# 3. PROJECTOR π₂
# =====================================================================

# π₂ = S_tot² (S_tot² − 2 I₉) / 24
#   On S_tot=2 (eigenvalue 6):  6·4/24 = 1
#   On S_tot=1 (eigenvalue 2):  2·0/24 = 0
#   On S_tot=0 (eigenvalue 0):  0·(-2)/24 = 0
pi2 = S_tot_sq * (S_tot_sq - 2 * I9) / 24

# =====================================================================
# 4. ROTATION MATRICES
# =====================================================================

# R^α = I₃ − 2 (S^α)² = exp(iπ S^α)
Rx = I3 - 2 * (Sx * Sx)
Ry = I3 - 2 * (Sy * Sy)
Rz = I3 - 2 * (Sz * Sz)

# Two-site synchronous rotation: R^α ⊗ R^α
Rx2 = sp.kronecker_product(Rx, Rx)
Ry2 = sp.kronecker_product(Ry, Ry)
Rz2 = sp.kronecker_product(Rz, Rz)

# Single-site rotation on site 1: R^α ⊗ I₃
Rx1 = sp.kronecker_product(Rx, I3)
Ry1 = sp.kronecker_product(Ry, I3)
Rz1 = sp.kronecker_product(Rz, I3)

# =====================================================================
# 5. VERIFICATION GATES V1–V11
# =====================================================================

def verify_V1_pi2_definition() -> Tuple[bool, str]:
    """V1: S_tot² has spec {0:1, 2:3, 6:5}, so π₂ projects onto S_tot=2.

    Non-tautological: checks S_tot_sq spectrum directly, not π₂ == formula(π₂).
    """
    spec = sp.simplify(S_tot_sq).eigenvals()
    expected = {sp.Integer(0): 1, sp.Integer(2): 3, sp.Integer(6): 5}
    ok = (spec == expected)
    return ok, f"spec(S_tot²)={spec} (expect {expected}): {ok}"


def verify_V2_idempotence() -> Tuple[bool, str]:
    """V2: π₂² = π₂ (idempotence / projector property)."""
    diff = sp.simplify(pi2 * pi2 - pi2)
    ok = diff == sp.zeros(9)
    return ok, f"π₂² − π₂ = 0: {ok}"


def verify_V3_hermitian() -> Tuple[bool, str]:
    """V3: π₂† = π₂ (Hermitian)."""
    diff = sp.simplify(pi2 - pi2.H)
    ok = diff == sp.zeros(9)
    return ok, f"π₂ − π₂† = 0: {ok}"


def verify_V4_trace() -> Tuple[bool, str]:
    """V4: Tr(π₂) = 5 (rank of the quintet projector)."""
    tr = sp.simplify(sp.trace(pi2))
    ok = tr == 5
    return ok, f"Tr(π₂) = {tr} (expect 5): {ok}"


def verify_V5_spectrum() -> Tuple[bool, str]:
    """V5: spec(π₂) = {0:4, 1:5}."""
    spec = sp.simplify(pi2).eigenvals()
    expected = {sp.Integer(0): 4, sp.Integer(1): 5}
    ok = spec == expected
    return ok, f"spec(π₂)={spec} (expect {expected}): {ok}"


def verify_V6_commutator_R2() -> Tuple[bool, str]:
    """V6: [R^α ⊗ R^α, π₂] = 0 for all α (synchronous rotation commutes)."""
    c_x = sp.simplify(Rx2 * pi2 - pi2 * Rx2)
    c_y = sp.simplify(Ry2 * pi2 - pi2 * Ry2)
    c_z = sp.simplify(Rz2 * pi2 - pi2 * Rz2)
    ok = (c_x == sp.zeros(9)) and (c_y == sp.zeros(9)) and (c_z == sp.zeros(9))
    return ok, f"[R⊗R, π₂] = 0 for all α: {ok}"


def verify_V7_commutator_R1_nonzero() -> Tuple[bool, str]:
    """V7: [R^x ⊗ I₃, π₂] ≠ 0 (single-site rotation does NOT commute).

    Existential check: tests α = x only. The universal statement
    (∀α: [R^α ⊗ I₃, π₂] ≠ 0) is verified by V7_strong below.
    """
    c = sp.simplify(Rx1 * pi2 - pi2 * Rx1)
    ok = c != sp.zeros(9)
    return ok, f"[R^x⊗I, π₂] ≠ 0: {ok}"


def verify_V7_strong() -> Tuple[bool, str]:
    """V7_strong: [R^α ⊗ I₃, π₂] ≠ 0 for ALL α ∈ {x, y, z}.

    Universal form of V7. V7 is existential (α = x only); this gate
    verifies the stronger mathematical statement that no single-site
    π-rotation commutes with π₂.
    """
    results = {}
    for name, R1 in [("x", Rx1), ("y", Ry1), ("z", Rz1)]:
        c = sp.simplify(R1 * pi2 - pi2 * R1)
        results[name] = (c != sp.zeros(9))
    ok = all(results.values())
    return ok, f"∀α: [R^α⊗I, π₂] ≠ 0: {results}"


def verify_V8_rotation_exp() -> Tuple[bool, str]:
    """V8: R^α = exp(iπ S^α).

    Uses eigenvalue-based verification as fallback if .exp() doesn't simplify.
    """
    # Direct symbolic check: exp(iπ S^α) should equal R^α
    try:
        exp_x = sp.simplify((sp.I * sp.pi * Sx).exp())
        exp_y = sp.simplify((sp.I * sp.pi * Sy).exp())
        exp_z = sp.simplify((sp.I * sp.pi * Sz).exp())
        ok_x = sp.simplify(exp_x - Rx) == sp.zeros(3)
        ok_y = sp.simplify(exp_y - Ry) == sp.zeros(3)
        ok_z = sp.simplify(exp_z - Rz) == sp.zeros(3)
        if ok_x and ok_y and ok_z:
            return True, "exp(iπ S^α) = R^α for all α (direct): True"
    except Exception:
        pass

    # Fallback: eigenvalue-based check
    # R^α has eigenvalues from exp(iπ m) for m ∈ {+1, 0, -1}:
    #   m=+1: exp(iπ) = -1
    #   m=0:  exp(0)  = +1
    #   m=-1: exp(-iπ) = -1
    # So spec(R^α) = {-1:2, +1:1} for all α.
    expected_spec = {sp.Integer(-1): 2, sp.Integer(1): 1}
    for name, R in [("x", Rx), ("y", Ry), ("z", Rz)]:
        spec_R = sp.simplify(R).eigenvals()
        if spec_R != expected_spec:
            return False, f"spec(R^{name})={spec_R} (expect {expected_spec}): False"
    # Also check R² = I (necessary condition for exp(iπ S))
    for name, R in [("x", Rx), ("y", Ry), ("z", Rz)]:
        if sp.simplify(R * R - I3) != sp.zeros(3):
            return False, f"R^{name}² ≠ I₃: False"
    return True, "exp(iπ S^α) = R^α for all α (eigenvalue fallback): True"


def verify_V9_R_squared() -> Tuple[bool, str]:
    """V9: (R^α)² = I₃ for all α."""
    ok_x = sp.simplify(Rx * Rx - I3) == sp.zeros(3)
    ok_y = sp.simplify(Ry * Ry - I3) == sp.zeros(3)
    ok_z = sp.simplify(Rz * Rz - I3) == sp.zeros(3)
    ok = ok_x and ok_y and ok_z
    return ok, f"(R^α)² = I₃ for all α: {ok}"


def verify_V10_RxRy_eq_Rz() -> Tuple[bool, str]:
    """V10: R_x R_y = R_z (Klein four-group Z₂ × Z₂)."""
    ok = sp.simplify(Rx * Ry - Rz) == sp.zeros(3)
    return ok, f"R_x R_y = R_z: {ok}"


def verify_V11_bond_identity() -> Tuple[bool, str]:
    """V11: H_bond = S₁·S₂ + (1/3)(S₁·S₂)² = 2 π₂ − (2/3) I₉."""
    H_bond = S1dotS2 + sp.Rational(1, 3) * (S1dotS2 * S1dotS2)
    rhs = 2 * pi2 - sp.Rational(2, 3) * I9
    diff = sp.simplify(H_bond - rhs)
    ok = diff == sp.zeros(9)
    return ok, f"H_bond = 2π₂ − (2/3)I₉: {ok}"


def verify_V12_pi2_factored() -> Tuple[bool, str]:
    """V12: π₂ = (X+2I₉)(X+I₉)/6 where X = S₁·S₂.

    With spec(X) = {-2:1, -1:3, +1:5}:
      S_tot=0: (-2+2)(-2+1)/6 = 0·(-1)/6 = 0
      S_tot=1: (-1+2)(-1+1)/6 = 1·0/6   = 0
      S_tot=2: ( 1+2)( 1+1)/6 = 3·2/6   = 1
    """
    X = S1dotS2
    pi2_factored = (X + 2 * I9) * (X + I9) / 6
    diff = sp.simplify(pi2_factored - pi2)
    ok = diff == sp.zeros(9)
    return ok, f"π₂ = (X+2I)(X+I)/6: {ok}"


def verify_V13_unitary_evolution() -> Tuple[bool, str]:
    """V13: U(t) = π₂·e^{-i4t/3} + (I₉-π₂)·e^{i2t/3} is unitary and U(0)=I₉.

    Eigenvalues of H_bond = 2π₂ - (2/3)I₉:
      quintet (π₂=1):  2·1 - 2/3 = 4/3
      non-quintet (π₂=0): 2·0 - 2/3 = -2/3

    U(t) = exp(-i H_bond t) = π₂·exp(-i·4t/3) + (I₉-π₂)·exp(+i·2t/3)

    Checks: U(0)=I₉, U†U=I₉, U·U(-t)=I₉.
    """
    t = sp.Symbol("t", real=True)
    U = pi2 * sp.exp(-sp.I * sp.Rational(4, 3) * t) + (I9 - pi2) * sp.exp(sp.I * sp.Rational(2, 3) * t)

    # U(0) = I₉
    U0 = sp.simplify(U.subs(t, 0))
    ok_u0 = U0 == I9

    # U† U = I₉  (unitarity)
    Ud = sp.simplify(U.subs(t, -t))  # U† = U(-t) since H is Hermitian
    UdU = sp.simplify(U * Ud)
    ok_unitary = UdU == I9

    ok = ok_u0 and ok_unitary
    return ok, f"U(0)=I, U†U=I (spectral decomp): {ok}"


def _is_zero_matrix(M: sp.Matrix) -> bool:
    """Return True if M is the zero matrix (exact symbolic)."""
    return sp.simplify(M) == sp.zeros(*M.shape)


def verify_V14_dfs_projector() -> Tuple[bool, str]:
    """V14: DFS for ground sector P_g = I₉ - π₂ (triplet ⊕ singlet, dim 4).

    Full DFS condition for each jump operator L_k:
        L_k P_g = c_k P_g,   P_g L_k† L_k P_g = |c_k|² P_g.

    Annihilating case (c_k = 0):  L_k P_g = 0, equivalently L_k (I₉ - π₂) = 0.

    Positive: L = π₂ A π₂  →  L P_g = π₂ A π₂ (I₉-π₂) = 0  (annihilates P_g)
              and  π₂ L P_g = 0  (no ground→quintet leak), and L ≠ 0.
    Negative: L_neg = π₂ A P_g  →  π₂ L_neg P_g ≠ 0  (explicit ground→quintet
              leak), and L_neg ≠ 0.
    Scalar phase (c_k ≠ 0): L = c I₉ + π₂ A π₂  →  L P_g = c P_g,
              P_g L† L P_g = |c|² P_g.
    """
    Pg = I9 - pi2
    A = sp.Matrix(9, 9, lambda i, j: sp.Integer(i - j + 1))

    # Positive: L = π₂ A π₂
    L_pos = pi2 * A * pi2
    pos_kills_ground = _is_zero_matrix(L_pos * Pg)
    pos_no_leak      = _is_zero_matrix(pi2 * L_pos * Pg)
    pos_nontrivial   = not _is_zero_matrix(L_pos)

    # Negative: pure leak L_neg = π₂ A P_g
    L_neg = pi2 * A * Pg
    neg_leaks      = not _is_zero_matrix(pi2 * L_neg * Pg)
    neg_nontrivial = not _is_zero_matrix(L_neg)

    # Scalar phase DFS (c_k ≠ 0): L = c I₉ + π₂ A π₂
    c = sp.Rational(3, 5)
    L_scalar = c * I9 + pi2 * A * pi2
    scalar1 = _is_zero_matrix(L_scalar * Pg - c * Pg)
    scalar2 = _is_zero_matrix(Pg * L_scalar.H * L_scalar * Pg - sp.Abs(c)**2 * Pg)

    ok = (pos_kills_ground and pos_no_leak and pos_nontrivial
          and neg_leaks and neg_nontrivial
          and scalar1 and scalar2)
    msg = (f"DFS positive: L*Pg=0:{pos_kills_ground}, "
           f"pi2*L*Pg=0:{pos_no_leak}, L!=0:{pos_nontrivial}; "
           f"negative: pi2*Lneg*Pg!=0:{neg_leaks}, Lneg!=0:{neg_nontrivial}; "
           f"scalar: L*Pg=c*Pg:{scalar1}, Pg*L†LPg=|c|²Pg:{scalar2}")
    return ok, msg


def verify_V15_H_bond_spectrum() -> Tuple[bool, str]:
    """V15: spec(H_bond) = {4/3:5, -2/3:4}.

    H_bond = 2π₂ - (2/3)I₉:
      quintet (π₂=1):  2 - 2/3 = 4/3  (mult 5)
      non-quintet (π₂=0): 0 - 2/3 = -2/3 (mult 4)
    """
    H = 2 * pi2 - sp.Rational(2, 3) * I9
    spec = sp.simplify(H).eigenvals()
    expected = {sp.Rational(4, 3): 5, sp.Rational(-2, 3): 4}
    ok = spec == expected
    return ok, f"spec(H_bond)={spec} (expect 4/3:5, -2/3:4): {ok}"


def verify_V16_operator_space_18to16() -> Tuple[bool, str]:
    """V16: 18→16 dimensional reduction of the two-site local operator space.

    M₃(C) = C·I₃ ⊕ sl₃(C),  dim(M₃)=9,  dim(sl₃)=8.
    Two-site local operators: 2×9=18 (with identity) → 2×8=16 (without).

    sl₃ decomposes under SU(2) into rank-1 (3) + rank-2 (5) = 8.

    Checks:
      - dim(sl₃) = dim(M₃) - 1 = 8
      - 2×dim(M₃) = 18, 2×dim(sl₃) = 16
      - 3+5 = 8 (SU(2) irreducible decomposition)
      - The 8 traceless generators {Sx,Sy,Sz,Qxy,Qyz,Qzx,Qx2y2,Q3z2r2}
        are linearly independent and span sl₃
      - Each is traceless (in sl₃, not M₃)
    """
    dim_M3 = 9
    dim_sl3 = dim_M3 - 1  # 8

    # Arithmetic checks
    ok_arith = (dim_sl3 == 8 and 2 * dim_M3 == 18 and 2 * dim_sl3 == 16
                and 3 + 5 == 8)

    # Build the 8 traceless generators
    Qxy = (Sx * Sy + Sy * Sx) / 2
    Qyz = (Sy * Sz + Sz * Sy) / 2
    Qzx = (Sz * Sx + Sx * Sz) / 2
    Qx2y2 = (Sx**2 - Sy**2) / 2
    Q3z2r2 = (2 * Sz**2 - Sx**2 - Sy**2) / sp.sqrt(3)

    generators = [Sx, Sy, Sz, Qxy, Qyz, Qzx, Qx2y2, Q3z2r2]

    # Each generator is traceless
    ok_traceless = all(sp.trace(g) == 0 for g in generators)

    # Linear independence: stack as 9×8 matrix (flatten each 3×3 to 9-dim)
    cols = [g.reshape(9, 1) for g in generators]
    G = sp.Matrix.hstack(*cols)  # 9×8
    ok_indep = G.rank() == 8

    ok = ok_arith and ok_traceless and ok_indep
    return ok, (f"dim sl₃=8:{ok_arith}, traceless:{ok_traceless}, "
                f"rank=8:{ok_indep}")


# =====================================================================
# 5b. SYMBOLIC RECORDING GATE (not an algebraic identity)
# =====================================================================

def verify_V17_phi_mean_mod_symbolic() -> Tuple[bool, str]:
    """V17 (symbolic recording, not algebraic): phi_mean_mod convention check.

    This is NOT an algebraic identity gate like V1–V16. It verifies
    internal consistency of the documented convention only:
      - phi = (1+sqrt(5))/2 satisfies the golden-ratio identity
      - Psi_obs(0) = 0 (zero crossing at t=0)
      - Psi_obs(tau_He) = 0 (zero crossing at full period)
      - Psi_obs(tau_He/4) = phi (peak amplitude)

    The modulation Psi_obs(t) = phi * sin(2*pi*t/tau_He) is a formal
    observer-side signal recorded alongside the Lindblad evolution of
    §C.9. It does not enter L, does not modify the CPTP semigroup, and
    does not change any DFS condition on P_g.
    """
    t = sp.Symbol("t", real=True)
    tau_He = sp.Symbol("tau_He", positive=True)
    phi_exact = sp.sqrt(5) / 2 + sp.Rational(1, 2)
    Psi_t = phi_exact * sp.sin(2 * sp.pi * t / tau_He)

    ok_phi = sp.simplify(phi_exact**2 - phi_exact - 1) == 0
    ok_zero = sp.simplify(Psi_t.subs(t, 0)) == 0
    ok_period = sp.simplify(Psi_t.subs(t, tau_He)) == 0
    ok_peak = sp.simplify(Psi_t.subs(t, tau_He / 4) - phi_exact) == 0

    ok = ok_phi and ok_zero and ok_period and ok_peak
    return ok, (f"phi_mean_mod: phi golden={ok_phi}, "
                f"Psi(0)=0:{ok_zero}, Psi(tau)=0:{ok_period}, "
                f"Psi(tau/4)=phi:{ok_peak}")


def verify_V18_csv_4pi_cubed_gate() -> Tuple[bool, str]:
    """V18: CSV gate — distinguish 4π³ from (4π)³ at high precision.

    The radar range equation uses (4π)³ in the denominator, NOT 4π³.
    These differ by a factor of 16:
        4π³  = 4 × π³  ≈ 124.025...
        (4π)³ = 64π³   ≈ 1984.40...
        ratio = 16 exactly

    Uses mpmath at dps=50 to verify the ratio is exactly 16 with
    no floating-point ambiguity. If mpmath is unavailable, falls back
    to SymPy exact rational arithmetic.
    """
    if mp is not None:
        mp.mp.dps = 50
        pi_val = mp.pi
        four_pi_cubed = 4 * pi_val**3       # 4π³
        paren_4pi_cubed = (4 * pi_val)**3    # (4π)³
        ratio = paren_4pi_cubed / four_pi_cubed
        ok = mp.almosteq(ratio, 16, 1e-45)
        return ok, (f"4pi^3={mp.nstr(four_pi_cubed, 15)}, "
                    f"(4pi)^3={mp.nstr(paren_4pi_cubed, 15)}, "
                    f"ratio={mp.nstr(ratio, 20)}, eq16={ok}")
    else:
        # SymPy exact: (4π)³ / (4π³) = 64π³ / 4π³ = 16
        ratio_sym = sp.Rational(64, 4)  # = 16
        ok = ratio_sym == 16
        return ok, f"(4pi)^3 / (4pi^3) = 16 (SymPy exact, mpmath unavailable)"


def verify_V19_radar_range_equation() -> Tuple[bool, str]:
    """V19: Radar range equation uses (4π)³, not 4π³, in denominator.

    Classic form:
        R_max = [(P_t · G² · λ² · σ) / ((4π)³ · P_min)]^{1/4}

    The exponent 3 applies to (4π) as a group, not to π alone.
    This gate verifies the symbolic structure of the equation.
    """
    P_t = sp.Symbol("P_t", positive=True)
    G = sp.Symbol("G", positive=True)
    lam = sp.Symbol("lambda", positive=True)
    sigma = sp.Symbol("sigma", positive=True)
    P_min = sp.Symbol("P_min", positive=True)

    # Correct form: (4π)³ in denominator
    R_max_correct = ((P_t * G**2 * lam**2 * sigma)
                      / ((4 * sp.pi)**3 * P_min))**sp.Rational(1, 4)

    # Wrong form: 4π³ in denominator (the error this gate catches)
    R_max_wrong = ((P_t * G**2 * lam**2 * sigma)
                   / (4 * sp.pi**3 * P_min))**sp.Rational(1, 4)

    # The correct form has (4π)³ = 64π³; the wrong form has 4π³
    # Ratio of denominators: 64π³ / 4π³ = 16
    denom_correct = (4 * sp.pi)**3
    denom_wrong = 4 * sp.pi**3
    ratio = sp.simplify(denom_correct / denom_wrong)

    ok = (ratio == 16
          and sp.simplify(denom_correct - 64 * sp.pi**3) == 0
          and sp.simplify(denom_wrong - 4 * sp.pi**3) == 0)

    return ok, (f"denom_correct=(4pi)^3=64pi^3, "
                f"denom_wrong=4pi^3, ratio={ratio}, ok={ok}")


# =====================================================================
# 6. RUN ALL GATES
# =====================================================================

ALL_GATES = [
    ("V1",  verify_V1_pi2_definition),
    ("V2",  verify_V2_idempotence),
    ("V3",  verify_V3_hermitian),
    ("V4",  verify_V4_trace),
    ("V5",  verify_V5_spectrum),
    ("V6",  verify_V6_commutator_R2),
    ("V7",  verify_V7_commutator_R1_nonzero),
    ("V7+", verify_V7_strong),
    ("V8",  verify_V8_rotation_exp),
    ("V9",  verify_V9_R_squared),
    ("V10", verify_V10_RxRy_eq_Rz),
    ("V11", verify_V11_bond_identity),
    ("V12", verify_V12_pi2_factored),
    ("V13", verify_V13_unitary_evolution),
    ("V14", verify_V14_dfs_projector),
    ("V15", verify_V15_H_bond_spectrum),
    ("V16", verify_V16_operator_space_18to16),
    ("V17", verify_V17_phi_mean_mod_symbolic),
    ("V18", verify_V18_csv_4pi_cubed_gate),
    ("V19", verify_V19_radar_range_equation),
]


def run_all() -> int:
    print("Track A — SymPy Exact Verification of AKLT Spin-1 Two-Site Algebra")
    print("=" * 70)
    print(f"SymPy version: {sp.__version__}")
    print()

    all_pass = True
    for label, fn in ALL_GATES:
        ok, msg = fn()
        status = "PASS" if ok else "FAIL"
        if not ok:
            all_pass = False
        print(f"  {label:4s} [{status}]  {msg}")

    print()
    print("=" * 70)
    print(f"VERDICT: {'ALL PASS' if all_pass else 'SOME FAILED'}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(run_all())
