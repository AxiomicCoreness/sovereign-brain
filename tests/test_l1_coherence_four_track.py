#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""Tests for the 4-track ℓ₁-norm coherence decomposition."""

import numpy as np
import pytest

from l1_coherence_four_track import (
    DIM_A,
    DIM_B,
    DIM_TOTAL,
    _build_masks,
    branch_l1_four_tracks,
    verify_mask_disjointness,
)


# =====================================================================
# Mask disjointness tests
# =====================================================================

class TestMaskDisjointness:
    """Verify the four track masks partition the off-diagonal set exactly."""

    def test_pairwise_disjoint(self):
        """No entry belongs to more than one track."""
        masks = _build_masks()
        names = list(masks.keys())
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                overlap = np.count_nonzero(masks[names[i]] & masks[names[j]])
                assert overlap == 0, \
                    f"{names[i]} ∩ {names[j]} has {overlap} overlapping entries"

    def test_union_covers_off_diagonal(self):
        """Union of all four masks == all off-diagonal entries."""
        masks = _build_masks()
        a, b, ap, bp = np.indices((DIM_A, DIM_B, DIM_A, DIM_B))
        off_diag = (np.abs(a - ap) > 0) | (np.abs(b - bp) > 0)
        union = np.zeros_like(off_diag)
        for name in masks:
            union |= masks[name]
        assert np.array_equal(union, off_diag)

    def test_no_diagonal_in_any_mask(self):
        """No mask includes any diagonal entry (Δa=0, Δb=0)."""
        masks = _build_masks()
        a, b, ap, bp = np.indices((DIM_A, DIM_B, DIM_A, DIM_B))
        diag = (a == ap) & (b == bp)
        for name in masks:
            assert np.count_nonzero(masks[name] & diag) == 0, \
                f"{name} includes diagonal entries"

    def test_all_masks_nonempty(self):
        """Each track mask has at least one entry."""
        masks = _build_masks()
        for name, mask in masks.items():
            assert np.count_nonzero(mask) > 0, f"{name} is empty"

    def test_mask_sizes_sum_to_off_diagonal(self):
        """Sum of mask sizes equals total off-diagonal entry count."""
        masks = _build_masks()
        a, b, ap, bp = np.indices((DIM_A, DIM_B, DIM_A, DIM_B))
        off_diag_count = int(np.count_nonzero(
            (np.abs(a - ap) > 0) | (np.abs(b - bp) > 0)
        ))
        total = sum(int(np.count_nonzero(m)) for m in masks.values())
        assert total == off_diag_count

    def test_verify_mask_disjointness_passes(self):
        """The built-in verification function returns True."""
        ok, msg = verify_mask_disjointness()
        assert ok, f"Mask disjointness verification failed: {msg}"


# =====================================================================
# Conservation tests
# =====================================================================

class TestConservation:
    """Verify T1 + T2 + T3 + T4 == C_{ℓ₁}(ρ) for various states."""

    def _random_density(self, seed):
        rng = np.random.default_rng(seed)
        A = rng.standard_normal((DIM_TOTAL, DIM_TOTAL)) \
            + 1j * rng.standard_normal((DIM_TOTAL, DIM_TOTAL))
        rho = A @ A.conj().T
        rho /= np.trace(rho)
        return rho

    def test_random_mixed_state(self):
        rho = self._random_density(seed=42)
        result = branch_l1_four_tracks(rho)
        assert result["conserved"]
        assert np.isclose(result["sum_tracks"], result["total_l1"])

    def test_pure_state(self):
        rng = np.random.default_rng(seed=7)
        psi = rng.standard_normal(DIM_TOTAL) \
            + 1j * rng.standard_normal(DIM_TOTAL)
        psi /= np.linalg.norm(psi)
        rho = np.outer(psi, psi.conj())
        result = branch_l1_four_tracks(rho)
        assert result["conserved"]

    def test_maximally_mixed_zero_coherence(self):
        rho = np.eye(DIM_TOTAL) / DIM_TOTAL
        result = branch_l1_four_tracks(rho)
        assert np.isclose(result["T1_local_H16"], 0.0)
        assert np.isclose(result["T2_local_H9"], 0.0)
        assert np.isclose(result["T3_cross_near"], 0.0)
        assert np.isclose(result["T4_global_long"], 0.0)
        assert np.isclose(result["total_l1"], 0.0)
        assert result["conserved"]

    def test_multiple_random_seeds(self):
        for seed in range(10):
            rho = self._random_density(seed=seed)
            result = branch_l1_four_tracks(rho)
            assert result["conserved"], \
                f"Conservation failed for seed={seed}: " \
                f"sum={result['sum_tracks']}, total={result['total_l1']}"


# =====================================================================
# Track isolation tests
# =====================================================================

class TestTrackIsolation:
    """Verify each track can be independently populated and detected."""

    def test_t1_only(self):
        """Coherence only within H₁₆ blocks → only T₁ nonzero."""
        rho = np.zeros((DIM_TOTAL, DIM_TOTAL), dtype=complex)
        for a in range(DIM_A):
            block = np.eye(DIM_B) / DIM_B
            block[0, 1] = block[1, 0] = 0.1
            start = a * DIM_B
            rho[start:start + DIM_B, start:start + DIM_B] = block
        rho /= np.trace(rho)
        result = branch_l1_four_tracks(rho)
        assert result["T1_local_H16"] > 0.0
        assert result["T2_local_H9"] == 0.0
        assert result["T3_cross_near"] == 0.0
        assert result["T4_global_long"] == 0.0
        assert result["conserved"]

    def test_t2_only(self):
        """Coherence only within H₉ at fixed b → only T₂ nonzero."""
        rho = np.zeros((DIM_TOTAL, DIM_TOTAL), dtype=complex)
        for b in range(DIM_B):
            small = np.eye(DIM_A) / DIM_A
            small[0, 1] = small[1, 0] = 0.1
            for a in range(DIM_A):
                for ap in range(DIM_A):
                    rho[a * DIM_B + b, ap * DIM_B + b] = small[a, ap]
        rho /= np.trace(rho)
        result = branch_l1_four_tracks(rho)
        assert result["T1_local_H16"] == 0.0
        assert result["T2_local_H9"] > 0.0
        assert result["T3_cross_near"] == 0.0
        assert result["T4_global_long"] == 0.0
        assert result["conserved"]

    def test_t3_only(self):
        """Coherence only at Δa=1, Δb>0 → only T₃ nonzero."""
        rho = np.zeros((DIM_TOTAL, DIM_TOTAL), dtype=complex)
        for a in range(DIM_A - 1):
            for b in range(DIM_B):
                bp = (b + 1) % DIM_B
                idx1 = a * DIM_B + b
                idx2 = (a + 1) * DIM_B + bp
                rho[idx1, idx2] = rho[idx2, idx1] = 0.01
        np.fill_diagonal(rho, 1.0 / DIM_TOTAL)
        rho /= np.trace(rho)
        result = branch_l1_four_tracks(rho)
        assert result["T1_local_H16"] == 0.0
        assert result["T2_local_H9"] == 0.0
        assert result["T3_cross_near"] > 0.0
        assert result["T4_global_long"] == 0.0
        assert result["conserved"]

    def test_t4_only(self):
        """Coherence only at Δa>1, Δb>0 → only T₄ nonzero."""
        rho = np.zeros((DIM_TOTAL, DIM_TOTAL), dtype=complex)
        for a in range(DIM_A - 2):
            for b in range(DIM_B):
                bp = (b + 2) % DIM_B
                idx1 = a * DIM_B + b
                idx2 = (a + 2) * DIM_B + bp
                rho[idx1, idx2] = rho[idx2, idx1] = 0.01
        np.fill_diagonal(rho, 1.0 / DIM_TOTAL)
        rho /= np.trace(rho)
        result = branch_l1_four_tracks(rho)
        assert result["T1_local_H16"] == 0.0
        assert result["T2_local_H9"] == 0.0
        assert result["T3_cross_near"] == 0.0
        assert result["T4_global_long"] > 0.0
        assert result["conserved"]


# =====================================================================
# Input validation
# =====================================================================

class TestInputValidation:
    def test_wrong_shape_raises(self):
        rho = np.eye(10)
        with pytest.raises(AssertionError):
            branch_l1_four_tracks(rho)

    def test_identity_matrix(self):
        """I/144 has zero coherence in all tracks."""
        rho = np.eye(DIM_TOTAL) / DIM_TOTAL
        result = branch_l1_four_tracks(rho)
        assert all(np.isclose(result[k], 0.0) for k in
                   ["T1_local_H16", "T2_local_H9",
                    "T3_cross_near", "T4_global_long"])
