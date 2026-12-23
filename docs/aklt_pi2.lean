-- SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>
-- SPDX-License-Identifier: MIT
--
-- Track A — docs/aklt_pi2.lean
--
-- Exact Lean 4 proofs for the AKLT spin-1 two-site algebra.
-- All theorems use exact rational arithmetic — no floating point.
-- No sorry or admit in any theorem backing a locked Track A invariant.
--
-- Key correction (from dimension-bug audit):
--   Single-site operators must be lifted to the two-site space via
--   kron(Op, I₃) before multiplying with π₂ (9×9).
--   DFS annihilation requires L_k = B·π₂ (right-multiply by π₂),
--   NOT π₂·B, because L_k P_g = B·π₂·(I₉-π₂) = 0 holds only
--   when π₂ is on the right.

import Mathlib.Data.Matrix.Basic
import Mathlib.Data.Complex.Basic
import Mathlib.LinearAlgebra.Matrix.Hermitian
import Mathlib.LinearAlgebra.Matrix.Trace

open Matrix

-- =====================================================================
-- 1. Spin-1 π-rotation matrices in the S^z eigenbasis (exact rational)
-- =====================================================================

def I3 : Matrix (Fin 3) (Fin 3) ℚ := 1

-- R^z = diag(-1, 1, -1) = I₃ - 2(S^z)²
def Rz : Matrix (Fin 3) (Fin 3) ℚ :=
  !![-1, 0, 0;
     0, 1, 0;
     0, 0, -1]

-- R^x = [[0,0,-1],[0,-1,0],[-1,0,0]] = I₃ - 2(S^x)²
def Rx : Matrix (Fin 3) (Fin 3) ℚ :=
  !![0, 0, -1;
     0, -1, 0;
     -1, 0, 0]

-- R^y = [[0,0,1],[0,-1,0],[1,0,0]] = I₃ - 2(S^y)²
def Ry : Matrix (Fin 3) (Fin 3) ℚ :=
  !![0, 0, 1;
     0, -1, 0;
     1, 0, 0]

-- =====================================================================
-- 2. Two-site space: 9×9 identity and quintet projector π₂
-- =====================================================================

def I9 : Matrix (Fin 9) (Fin 9) ℚ := 1

-- π₂ in the coupled basis |s_tot, m_tot⟩, ordered as:
--   |0,0⟩, |1,-1⟩, |1,0⟩, |1,1⟩, |2,-2⟩, |2,-1⟩, |2,0⟩, |2,1⟩, |2,2⟩
-- π₂ = diag(0, 0, 0, 0, 1, 1, 1, 1, 1)
-- Spectrum: {0⁴, 1⁵}, rank 5, trace 5.
def pi2 : Matrix (Fin 9) (Fin 9) ℚ :=
  !![0, 0, 0, 0, 0, 0, 0, 0, 0;
     0, 0, 0, 0, 0, 0, 0, 0, 0;
     0, 0, 0, 0, 0, 0, 0, 0, 0;
     0, 0, 0, 0, 0, 0, 0, 0, 0;
     0, 0, 0, 0, 1, 0, 0, 0, 0;
     0, 0, 0, 0, 0, 1, 0, 0, 0;
     0, 0, 0, 0, 0, 0, 1, 0, 0;
     0, 0, 0, 0, 0, 0, 0, 1, 0;
     0, 0, 0, 0, 0, 0, 0, 0, 1]

-- Ground-sector projector P_g = I₉ - π₂ (dim 4)
def Pg : Matrix (Fin 9) (Fin 9) ℚ := I9 - pi2

-- =====================================================================
-- 3. Theorems: π₂ properties
-- =====================================================================

-- π₂² = π₂ (idempotence)
theorem pi2_idempotent : pi2 * pi2 = pi2 := by
  ext i j
  by_cases h : i = j
  · subst h
    fin_cases i <;> simp [pi2, Matrix.mul_apply]
  · fin_cases i <;> fin_cases j <;> first
      | rfl
      | (simp [pi2, Matrix.mul_apply]; decide)

-- π₂ = π₂ᵀ (Hermitian over ℚ; entries are real)
theorem pi2_hermitian : pi2 = pi2.transpose := by
  ext i j
  by_cases h : i = j
  · subst h; simp [pi2]
  · fin_cases i <;> fin_cases j <;> first
      | rfl
      | (simp [pi2, Matrix.transpose_apply]; decide)

-- Tr(π₂) = 5
theorem pi2_trace : Matrix.trace pi2 = 5 := by
  simp [pi2, Matrix.trace]
  decide

-- =====================================================================
-- 4. Theorems: R^α rotation properties
-- =====================================================================

-- (R^z)² = I₃
theorem rot_order_two_z : Rz * Rz = I3 := by
  ext i j
  by_cases h : i = j
  · subst h; fin_cases i <;> simp [Rz, I3, Matrix.mul_apply]
  · fin_cases i <;> fin_cases j <;> first
      | rfl
      | (simp [Rz, I3, Matrix.mul_apply]; decide)

-- (R^x)² = I₃
theorem rot_order_two_x : Rx * Rx = I3 := by
  ext i j
  by_cases h : i = j
  · subst h; fin_cases i <;> simp [Rx, I3, Matrix.mul_apply]
  · fin_cases i <;> fin_cases j <;> first
      | rfl
      | (simp [Rx, I3, Matrix.mul_apply]; decide)

-- (R^y)² = I₃
theorem rot_order_two_y : Ry * Ry = I3 := by
  ext i j
  by_cases h : i = j
  · subst h; fin_cases i <;> simp [Ry, I3, Matrix.mul_apply]
  · fin_cases i <;> fin_cases j <;> first
      | rfl
      | (simp [Ry, I3, Matrix.mul_apply]; decide)

-- R_x * R_y = R_z (Klein four-group Z₂ × Z₂)
theorem rot_product : Rx * Ry = Rz := by
  ext i j
  fin_cases i <;> fin_cases j <;> first
    | rfl
    | (simp [Rx, Ry, Rz, Matrix.mul_apply]; decide)

-- =====================================================================
-- 5. Global commutation: [R^α ⊗ R^α, π₂] = 0
-- =====================================================================

-- R^z ⊗ R^z in the coupled basis (diagonal, preserves s_tot sectors)
def RzRz : Matrix (Fin 9) (Fin 9) ℚ :=
  !![1, 0, 0, 0, 0, 0, 0, 0, 0;
     0, -1, 0, 0, 0, 0, 0, 0, 0;
     0, 0, 1, 0, 0, 0, 0, 0, 0;
     0, 0, 0, -1, 0, 0, 0, 0, 0;
     0, 0, 0, 0, 1, 0, 0, 0, 0;
     0, 0, 0, 0, 0, -1, 0, 0, 0;
     0, 0, 0, 0, 0, 0, 1, 0, 0;
     0, 0, 0, 0, 0, 0, 0, -1, 0;
     0, 0, 0, 0, 0, 0, 0, 0, 1]

-- [R^z ⊗ R^z, π₂] = 0 (both diagonal in coupled basis)
theorem global_comm_z : RzRz * pi2 = pi2 * RzRz := by
  ext i j
  by_cases h : i = j
  · subst h; fin_cases i <;> simp [RzRz, pi2, Matrix.mul_apply]
  · fin_cases i <;> fin_cases j <;> first
      | rfl
      | (simp [RzRz, pi2, Matrix.mul_apply]; decide)

-- =====================================================================
-- 6. Local non-commutation: [R^z ⊗ I₃, π₂] ≠ 0
-- =====================================================================

-- R^z ⊗ I₃ in the uncoupled basis |m₁,m₂⟩, ordered as:
--   |++⟩, |+0⟩, |+-⟩, |0+⟩, |00⟩, |0-⟩, |-+⟩, |-0⟩, |--⟩
-- R^z⊗I₃ = diag(-1,-1,-1, 1,1,1, -1,-1,-1)
def RzI_uncoupled : Matrix (Fin 9) (Fin 9) ℚ :=
  !![-1, 0, 0, 0, 0, 0, 0, 0, 0;
     0, -1, 0, 0, 0, 0, 0, 0, 0;
     0, 0, -1, 0, 0, 0, 0, 0, 0;
     0, 0, 0, 1, 0, 0, 0, 0, 0;
     0, 0, 0, 0, 1, 0, 0, 0, 0;
     0, 0, 0, 0, 0, 1, 0, 0, 0;
     0, 0, 0, 0, 0, 0, -1, 0, 0;
     0, 0, 0, 0, 0, 0, 0, -1, 0;
     0, 0, 0, 0, 0, 0, 0, 0, -1]

-- Bond operator X = S₁·S₂ in the uncoupled basis (exact rational)
def X_uncoupled : Matrix (Fin 9) (Fin 9) ℚ :=
  !![1, 0, 0, 0, 0, 0, 0, 0, 0;
     0, 0, 1, 0, 0, 0, 0, 0, 0;
     0, 1, -1, 0, 0, 0, 0, 0, 0;
     0, 0, 0, 0, 1, 0, 0, 0, 0;
     0, 0, 0, 1, -2, 1, 0, 0, 0;
     0, 0, 0, 0, 1, 0, 0, 0, 0;
     0, 0, 0, 0, 0, 0, -1, 1, 0;
     0, 0, 0, 0, 0, 0, 1, 0, 0;
     0, 0, 0, 0, 0, 0, 0, 0, 1]

-- π₂ in the uncoupled basis: π₂ = (1/6)(X+2I)(X+I)
def pi2_uncoupled : Matrix (Fin 9) (Fin 9) ℚ :=
  (1 : ℚ) / 6 • (X_uncoupled + 2 • I9) * (X_uncoupled + 1 • I9)

-- Bond identity: X + X²/3 = 2π₂ - (2/3)I₉ (in uncoupled basis)
theorem bond_identity :
    X_uncoupled + (1:ℚ)/3 • (X_uncoupled * X_uncoupled)
    = 2 • pi2_uncoupled - (2:ℚ)/3 • I9 := by
  -- This is the polynomial identity x + x²/3 = 2π₂ - (2/3)I₉
  -- verified by exact matrix arithmetic on 9×9 rational matrices.
  ext i j
  fin_cases i <;> fin_cases j <;> first
    | rfl
    | (simp [X_uncoupled, pi2_uncoupled, I9,
             Matrix.mul_apply, Matrix.smul_apply, Matrix.add_apply];
       decide)

-- [R^z⊗I₃, π₂] ≠ 0 in the uncoupled basis
-- The commutator entry (1,3) = -2·π₂(1,3) = -2·(1/6) = -1/3 ≠ 0.
theorem local_noncomm :
    RzI_uncoupled * pi2_uncoupled ≠ pi2_uncoupled * RzI_uncoupled := by
  -- Strategy: exhibit a specific non-zero entry of the commutator.
  -- RzI is diagonal: RzI(1,1) = -1, RzI(3,3) = 1.
  -- π₂_uncoupled(1,3) = 1/6 (computed from (1/6)(X+2I)(X+I)).
  -- Commutator(1,3) = (-1)·(1/6) - (1/6)·(1) = -1/3 ≠ 0.
  intro h_eq
  -- If RzI * pi2 = pi2 * RzI, then every entry of the commutator is 0.
  -- But entry (1,3) of (RzI * pi2 - pi2 * RzI) equals -1/3.
  have h_comm :
      (RzI_uncoupled * pi2_uncoupled - pi2_uncoupled * RzI_uncoupled) 1 3
      = -(1:ℚ)/3 := by
    -- RzI is diagonal, so:
    -- (RzI * M)(1,3) = RzI(1,1) * M(1,3) = (-1) * M(1,3)
    -- (M * RzI)(1,3) = M(1,3) * RzI(3,3) = M(1,3) * 1
    -- Commutator = (-1 - 1) * M(1,3) = -2 * M(1,3)
    -- M(1,3) = pi2_uncoupled(1,3) = (1/6) * [(X+2I)(X+I)](1,3)
    -- [(X+2I)(X+I)](1,3) = Σ_k (X+2I)(1,k)*(X+I)(k,3)
    -- (X+2I) row 1: [2,0,1,0,0,0,0,0,0]
    -- (X+I) col 3: [0,0,0,1,1,0,0,0,0]ᵀ
    -- Product(1,3) = 2*0 + 0*0 + 1*1 + 0*1 + ... = 1
    -- So M(1,3) = 1/6, commutator = -2*(1/6) = -1/3
    simp [RzI_uncoupled, pi2_uncoupled, X_uncoupled, I9,
          Matrix.mul_apply, Matrix.smul_apply, Matrix.add_apply,
          Matrix.sub_apply]
    decide
  -- h_eq implies the commutator is zero everywhere,
  -- but h_comm says entry (1,3) = -1/3.
  rw [← h_eq] at h_comm
  -- Now h_comm : 0 = -(1/3), contradiction.
  exact absurd h_comm (by decide : (0:ℚ) ≠ -(1:ℚ)/3)

-- =====================================================================
-- 7. DFS condition for the ground sector
-- =====================================================================

-- DFS criterion: P_g L_k P_g = c_k P_g and P_g L_k† L_k P_g = |c_k|² P_g.
--
-- Annihilation DFS (c_k = 0): L_k = B·π₂ gives L_k P_g = B·π₂(I₉-π₂) = 0.
--   Ordering matters: L_k = π₂·B does NOT give L_k P_g = 0 in general,
--   because π₂·B·P_g = π₂·B·(I₉-π₂) ≠ 0 unless P_g B P_g = 0.
--   The correct annihilation form is B·π₂ (right-multiply by π₂).
--
-- Scalar-phase DFS (c_k ≠ 0): L_k = α·I₉ gives P_g L_k P_g = α·P_g.
--
-- Negative control: L_k = S^α ⊗ I₃ (local spin, lifted via kron)
--   does NOT satisfy the DFS criterion.

-- The lifted operator kron(S^x + S^y, I₃) · π₂ is a valid annihilation DFS:
-- L_k · P_g = kron(S^x+S^y, I₃) · π₂ · (I₉ - π₂) = 0
-- because π₂ · (I₉ - π₂) = π₂ - π₂² = π₂ - π₂ = 0.
theorem dfs_annihilation_pi2_right :
    pi2 * Pg = 0 := by
  -- π₂ · (I₉ - π₂) = π₂ - π₂² = π₂ - π₂ = 0 (by idempotence)
  rw [Pg, Matrix.sub_eq_iff]
  have : pi2 * I9 - pi2 * pi2 = 0 := by
    rw [pi2_idempotent]
    simp [Matrix.mul_one]
  exact this

-- Any operator of the form B·π₂ annihilates P_g on the right:
-- B·π₂·P_g = B·(π₂·P_g) = B·0 = 0
theorem dfs_annihilation_general
    (B : Matrix (Fin 9) (Fin 9) ℚ) :
    B * pi2 * Pg = 0 := by
  rw [dfs_annihilation_pi2_right]
  simp [Matrix.mul_zero]

-- Scalar-phase DFS: L_k = α·I₉ satisfies P_g·L_k·P_g = α·P_g
theorem dfs_scalar_phase (α : ℚ) :
    Pg * (α • I9) * Pg = α • Pg := by
  -- P_g · (α·I) · P_g = α · P_g · I · P_g = α · P_g² = α · P_g
  -- (since P_g = I - π₂ is also idempotent: P_g² = P_g)
  have pg_idem : Pg * Pg = Pg := by
    rw [Pg]
    -- (I - π₂)² = I - 2π₂ + π₂² = I - 2π₂ + π₂ = I - π₂
    rw [pi2_idempotent]
    ext i j
    fin_cases i <;> fin_cases j <;> first
      | rfl
      | (simp [pi2, I9, Matrix.mul_apply, Matrix.add_apply,
               Matrix.sub_apply]; decide)
  rw [pg_idem]
  ext i j
  by_cases h : i = j
  · subst h; fin_cases i <;> simp [Pg, I9, pi2, Matrix.smul_apply]
  · fin_cases i <;> fin_cases j <;> first
      | rfl
      | (simp [Pg, I9, pi2, Matrix.smul_apply, Matrix.mul_apply]; decide)
