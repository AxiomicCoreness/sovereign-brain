#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""
4-Track ℓ₁-Norm Coherence Decomposition on H₁₄₄ = H₉ ⊗ H₁₆.

The ℓ₁-norm of coherence is:
    C_{ℓ₁}(ρ) = Σ_{i≠j} |ρ_{ij}|

Factoring H₁₄₄ = H₉ ⊗ H₁₆ with index k = 16a + b (a ∈ {0,…,8}, b ∈ {0,…,15}),
each off-diagonal entry ρ_{(a,b),(a',b')} falls into exactly one of four
mutually exclusive tracks defined by (Δa, Δb) = (|a-a'|, |b-b'|):

    T₁ (Local H₁₆):    Δa = 0, Δb > 0   — intra-ancilla coherence
    T₂ (Local H₉):     Δa > 0, Δb = 0   — intra-spin coherence
    T₃ (Near-coupled): Δa = 1, Δb > 0   — adjacent-level cross-correlation
    T₄ (Far-coupled):  Δa > 1, Δb > 0   — long-range global coherence

Partition is exact: the four predicates are pairwise disjoint and their
union is {(Δa,Δb) ≠ (0,0)} = I_≠, so:

    C_{ℓ₁}(ρ) = T₁ + T₂ + T₃ + T₄

This module provides:
  - branch_l1_four_tracks(): compute the four track values
  - verify_mask_disjointness(): hardened check that masks are pairwise
    disjoint and their union covers all off-diagonal entries
  - run_verification(): end-to-end self-test with synthetic density matrices
"""

from __future__ import annotations

import sys
from typing import Dict, Tuple

import numpy as np

# =====================================================================
# Dimensions
# =====================================================================

DIM_A = 9   # H₉  (spin-1 ⊗ spin-1)
DIM_B = 16  # H₁₆ (ancilla/register)
DIM_TOTAL = DIM_A * DIM_B  # 144


# =====================================================================
# Core decomposition
# =====================================================================

def _build_masks() -> Dict[str, np.ndarray]:
    """Build boolean masks for the four tracks on the (9,16,9,16) reshaped index grid.

    Each mask is True exactly on the entries belonging to that track.
    The masks are pairwise disjoint by construction and their union (over
    off-diagonal entries) equals the full off-diagonal set.
    """
    a, b, ap, bp = np.indices((DIM_A, DIM_B, DIM_A, DIM_B))
    da = np.abs(a - ap)
    db = np.abs(b - bp)

    masks = {
        "T1_local_H16":   (da == 0) & (db > 0),    # Δa=0, Δb>0
        "T2_local_H9":    (da > 0) & (db == 0),    # Δa>0, Δb=0
        "T3_cross_near":  (da == 1) & (db > 0),    # Δa=1, Δb>0
        "T4_global_long": (da > 1) & (db > 0),     # Δa>1, Δb>0
    }
    return masks


def branch_l1_four_tracks(rho: np.ndarray) -> Dict[str, float]:
    """Partition C_{ℓ₁}(ρ) on H₁₄₄ = H₉ ⊗ H₁₆ into 4 disjoint tracks.

    Parameters
    ----------
    rho : np.ndarray
        144×144 density matrix (Hermitian, PSD, trace 1).

    Returns
    -------
    dict
        Keys: T1_local_H16, T2_local_H9, T3_cross_near, T4_global_long,
        sum_tracks, total_l1, conserved.
    """
    assert rho.shape == (DIM_TOTAL, DIM_TOTAL), \
        f"Expected {DIM_TOTAL}×{DIM_TOTAL} density matrix, got {rho.shape}"

    R = np.abs(rho.reshape(DIM_A, DIM_B, DIM_A, DIM_B))
    masks = _build_masks()

    t1 = float(R[masks["T1_local_H16"]].sum())
    t2 = float(R[masks["T2_local_H9"]].sum())
    t3 = float(R[masks["T3_cross_near"]].sum())
    t4 = float(R[masks["T4_global_long"]].sum())

    # Direct total: sum of all |ρ_{ij}| for i≠j
    total_l1 = float(np.sum(np.abs(rho)) - np.sum(np.abs(np.diag(rho))))
    track_sum = t1 + t2 + t3 + t4

    return {
        "T1_local_H16": t1,
        "T2_local_H9": t2,
        "T3_cross_near": t3,
        "T4_global_long": t4,
        "sum_tracks": track_sum,
        "total_l1": total_l1,
        "conserved": bool(np.isclose(track_sum, total_l1)),
    }


# =====================================================================
# Hardened mask disjointness verification
# =====================================================================

def verify_mask_disjointness() -> Tuple[bool, str]:
    """Verify that the four track masks are pairwise disjoint and cover all off-diagonal entries.

    Checks:
      1. Pairwise disjoint: for every pair (i,j), mask_i & mask_j has no True entries.
      2. Union covers off-diagonal: mask_1 | mask_2 | mask_3 | mask_4 == I_≠
         (all entries where (Δa,Δb) ≠ (0,0)).
      3. No mask includes any diagonal entry (Δa=0, Δb=0).
    """
    masks = _build_masks()
    names = list(masks.keys())

    # Check 1: pairwise disjoint
    pairwise_ok = True
    pairwise_detail = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            overlap = np.count_nonzero(masks[names[i]] & masks[names[j]])
            if overlap > 0:
                pairwise_ok = False
                pairwise_detail.append(
                    f"{names[i]} ∩ {names[j]} = {overlap} (should be 0)"
                )
    if pairwise_ok:
        pairwise_detail.append("all pairs disjoint")

    # Check 2: union covers all off-diagonal entries
    a, b, ap, bp = np.indices((DIM_A, DIM_B, DIM_A, DIM_B))
    off_diag = (np.abs(a - ap) > 0) | (np.abs(b - bp) > 0)  # (Δa,Δb) ≠ (0,0)
    union = np.zeros_like(off_diag)
    for name in names:
        union |= masks[name]
    covers_ok = bool(np.array_equal(union, off_diag))

    # Check 3: no mask includes diagonal entries
    diag = (a == ap) & (b == bp)
    no_diag_ok = True
    no_diag_detail = []
    for name in names:
        diag_in_mask = np.count_nonzero(masks[name] & diag)
        if diag_in_mask > 0:
            no_diag_ok = False
            no_diag_detail.append(
                f"{name} includes {diag_in_mask} diagonal entries"
            )
    if no_diag_ok:
        no_diag_detail.append("no diagonal entries in any mask")

    # Check 4: each mask is non-empty (has at least one True entry)
    nonempty_ok = all(np.count_nonzero(masks[name]) > 0 for name in names)

    # Check 5: mask sizes sum to total off-diagonal count
    mask_sizes = {name: int(np.count_nonzero(masks[name])) for name in names}
    total_off_diag = int(np.count_nonzero(off_diag))
    size_sum_ok = sum(mask_sizes.values()) == total_off_diag

    ok = (pairwise_ok and covers_ok and no_diag_ok
          and nonempty_ok and size_sum_ok)

    detail_parts = [
        "; ".join(pairwise_detail),
        f"union==I_≠:{covers_ok}",
        "; ".join(no_diag_detail),
        f"all nonempty:{nonempty_ok}",
        f"sizes={mask_sizes}, sum={sum(mask_sizes.values())}, "
        f"off_diag={total_off_diag}, match:{size_sum_ok}",
    ]
    msg = " | ".join(detail_parts)
    return ok, msg


# =====================================================================
# End-to-end self-test with synthetic density matrices
# =====================================================================

def _random_density_matrix(seed: int = 42) -> np.ndarray:
    """Generate a random 144×144 density matrix (Hermitian, PSD, trace 1)."""
    rng = np.random.default_rng(seed)
    A = rng.standard_normal((DIM_TOTAL, DIM_TOTAL)) \
        + 1j * rng.standard_normal((DIM_TOTAL, DIM_TOTAL))
    rho = A @ A.conj().T
    rho /= np.trace(rho)
    return rho


def _pure_state_density(seed: int = 7) -> np.ndarray:
    """Generate a pure-state density matrix |ψ⟩⟨ψ|."""
    rng = np.random.default_rng(seed)
    psi = rng.standard_normal(DIM_TOTAL) + 1j * rng.standard_normal(DIM_TOTAL)
    psi /= np.linalg.norm(psi)
    return np.outer(psi, psi.conj())


def _maximally_mixed() -> np.ndarray:
    """Return I₁₄₄/144 — maximally mixed state (zero coherence)."""
    return np.eye(DIM_TOTAL) / DIM_TOTAL


def run_verification() -> int:
    """Run all verification checks for the 4-track ℓ₁ decomposition."""
    print("4-Track ℓ₁-Norm Coherence Decomposition on H₁₄₄ = H₉ ⊗ H₁₆")
    print("=" * 70)
    print(f"Dimensions: H₉ (a∈{{0,…,8}}) ⊗ H₁₆ (b∈{{0,…,15}}) → H₁₄₄")
    print()

    all_pass = True

    # --- Gate M1: Mask disjointness ---
    ok, msg = verify_mask_disjointness()
    status = "PASS" if ok else "FAIL"
    if not ok:
        all_pass = False
    print(f"  M1   [{status}]  Mask disjointness: {msg}")

    # --- Gate M2: Conservation on random mixed state ---
    rho_rand = _random_density_matrix(seed=42)
    result = branch_l1_four_tracks(rho_rand)
    ok = result["conserved"]
    status = "PASS" if ok else "FAIL"
    if not ok:
        all_pass = False
    print(f"  M2   [{status}]  Random mixed: "
          f"T1={result['T1_local_H16']:.4f}, "
          f"T2={result['T2_local_H9']:.4f}, "
          f"T3={result['T3_cross_near']:.4f}, "
          f"T4={result['T4_global_long']:.4f}, "
          f"sum={result['sum_tracks']:.4f}, "
          f"C_ℓ₁={result['total_l1']:.4f}, "
          f"conserved:{ok}")

    # --- Gate M3: Conservation on pure state ---
    rho_pure = _pure_state_density(seed=7)
    result_p = branch_l1_four_tracks(rho_pure)
    ok = result_p["conserved"]
    status = "PASS" if ok else "FAIL"
    if not ok:
        all_pass = False
    print(f"  M3   [{status}]  Pure state: "
          f"T1={result_p['T1_local_H16']:.4f}, "
          f"T2={result_p['T2_local_H9']:.4f}, "
          f"T3={result_p['T3_cross_near']:.4f}, "
          f"T4={result_p['T4_global_long']:.4f}, "
          f"sum={result_p['sum_tracks']:.4f}, "
          f"C_ℓ₁={result_p['total_l1']:.4f}, "
          f"conserved:{ok}")

    # --- Gate M4: Maximally mixed state has zero coherence ---
    rho_mixed = _maximally_mixed()
    result_m = branch_l1_four_tracks(rho_mixed)
    ok = (np.isclose(result_m["T1_local_H16"], 0.0)
          and np.isclose(result_m["T2_local_H9"], 0.0)
          and np.isclose(result_m["T3_cross_near"], 0.0)
          and np.isclose(result_m["T4_global_long"], 0.0)
          and np.isclose(result_m["total_l1"], 0.0))
    status = "PASS" if ok else "FAIL"
    if not ok:
        all_pass = False
    print(f"  M4   [{status}]  Maximally mixed: all tracks = 0: {ok}")

    # --- Gate M5: T₁-only state (coherence only within H₁₆ blocks) ---
    # Construct ρ = (1/9) Σ_a |a⟩⟨a| ⊗ σ_a where σ_a has off-diagonal
    # entries only within the 16×16 block (same a, different b).
    rho_t1 = np.zeros((DIM_TOTAL, DIM_TOTAL), dtype=complex)
    for a in range(DIM_A):
        block = np.eye(DIM_B) / DIM_B
        # Add off-diagonal coherence within this block
        block[0, 1] = block[1, 0] = 0.1
        block[2, 3] = block[3, 2] = 0.05
        start = a * DIM_B
        rho_t1[start:start + DIM_B, start:start + DIM_B] = block
    rho_t1 /= np.trace(rho_t1)
    result_t1 = branch_l1_four_tracks(rho_t1)
    ok = (result_t1["conserved"]
          and result_t1["T2_local_H9"] == 0.0
          and result_t1["T3_cross_near"] == 0.0
          and result_t1["T4_global_long"] == 0.0
          and result_t1["T1_local_H16"] > 0.0)
    status = "PASS" if ok else "FAIL"
    if not ok:
        all_pass = False
    print(f"  M5   [{status}]  T₁-only state: "
          f"T1={result_t1['T1_local_H16']:.4f} (>0), "
          f"T2={result_t1['T2_local_H9']:.4f} (=0), "
          f"T3={result_t1['T3_cross_near']:.4f} (=0), "
          f"T4={result_t1['T4_global_long']:.4f} (=0)")

    # --- Gate M6: T₂-only state (coherence only within H₉, same b) ---
    rho_t2 = np.zeros((DIM_TOTAL, DIM_TOTAL), dtype=complex)
    for b in range(DIM_B):
        # Create a 9×9 block with off-diagonal entries at fixed b
        small = np.eye(DIM_A) / DIM_A
        small[0, 1] = small[1, 0] = 0.1
        small[2, 4] = small[4, 2] = 0.05
        for a in range(DIM_A):
            for ap in range(DIM_A):
                rho_t2[a * DIM_B + b, ap * DIM_B + b] = small[a, ap]
    rho_t2 /= np.trace(rho_t2)
    result_t2 = branch_l1_four_tracks(rho_t2)
    ok = (result_t2["conserved"]
          and result_t2["T1_local_H16"] == 0.0
          and result_t2["T3_cross_near"] == 0.0
          and result_t2["T4_global_long"] == 0.0
          and result_t2["T2_local_H9"] > 0.0)
    status = "PASS" if ok else "FAIL"
    if not ok:
        all_pass = False
    print(f"  M6   [{status}]  T₂-only state: "
          f"T1={result_t2['T1_local_H16']:.4f} (=0), "
          f"T2={result_t2['T2_local_H9']:.4f} (>0), "
          f"T3={result_t2['T3_cross_near']:.4f} (=0), "
          f"T4={result_t2['T4_global_long']:.4f} (=0)")

    # --- Gate M7: T₃-only state (near-coupled, Δa=1, Δb>0) ---
    rho_t3 = np.zeros((DIM_TOTAL, DIM_TOTAL), dtype=complex)
    # Place coherence only at (a,b)-(a+1,b') with b≠b'
    for a in range(DIM_A - 1):
        for b in range(DIM_B):
            bp = (b + 1) % DIM_B
            idx1 = a * DIM_B + b
            idx2 = (a + 1) * DIM_B + bp
            rho_t3[idx1, idx2] = rho_t3[idx2, idx1] = 0.01
    np.fill_diagonal(rho_t3, 1.0 / DIM_TOTAL)
    rho_t3 /= np.trace(rho_t3)
    result_t3 = branch_l1_four_tracks(rho_t3)
    ok = (result_t3["conserved"]
          and result_t3["T1_local_H16"] == 0.0
          and result_t3["T2_local_H9"] == 0.0
          and result_t3["T4_global_long"] == 0.0
          and result_t3["T3_cross_near"] > 0.0)
    status = "PASS" if ok else "FAIL"
    if not ok:
        all_pass = False
    print(f"  M7   [{status}]  T₃-only state: "
          f"T1={result_t3['T1_local_H16']:.4f} (=0), "
          f"T2={result_t3['T2_local_H9']:.4f} (=0), "
          f"T3={result_t3['T3_cross_near']:.4f} (>0), "
          f"T4={result_t3['T4_global_long']:.4f} (=0)")

    # --- Gate M8: T₄-only state (far-coupled, Δa>1, Δb>0) ---
    rho_t4 = np.zeros((DIM_TOTAL, DIM_TOTAL), dtype=complex)
    # Place coherence only at (a,b)-(a+2,b') with b≠b' (Δa=2>1)
    for a in range(DIM_A - 2):
        for b in range(DIM_B):
            bp = (b + 2) % DIM_B
            idx1 = a * DIM_B + b
            idx2 = (a + 2) * DIM_B + bp
            rho_t4[idx1, idx2] = rho_t4[idx2, idx1] = 0.01
    np.fill_diagonal(rho_t4, 1.0 / DIM_TOTAL)
    rho_t4 /= np.trace(rho_t4)
    result_t4 = branch_l1_four_tracks(rho_t4)
    ok = (result_t4["conserved"]
          and result_t4["T1_local_H16"] == 0.0
          and result_t4["T2_local_H9"] == 0.0
          and result_t4["T3_cross_near"] == 0.0
          and result_t4["T4_global_long"] > 0.0)
    status = "PASS" if ok else "FAIL"
    if not ok:
        all_pass = False
    print(f"  M8   [{status}]  T₄-only state: "
          f"T1={result_t4['T1_local_H16']:.4f} (=0), "
          f"T2={result_t4['T2_local_H9']:.4f} (=0), "
          f"T3={result_t4['T3_cross_near']:.4f} (=0), "
          f"T4={result_t4['T4_global_long']:.4f} (>0)")

    print()
    print("=" * 70)
    print(f"VERDICT: {'ALL PASS' if all_pass else 'SOME FAILED'}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(run_verification())
