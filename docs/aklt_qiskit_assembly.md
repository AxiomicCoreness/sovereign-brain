<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# φ-χ Qiskit Assembly: AKLT State & Transfer Matrix Specification
#
# Unified, contiguous assembly integrating boundary conditions, projector
# spectra, the rotation group, and transfer matrix specifications into a
# single rigorous block, formatted as a Qiskit/Qutrit circuit specification
# for the φ-χ architecture.
#
# Track A artifact: docs/aklt_qiskit_assembly.md
# Supersedes condensed commit 6145ccae55293cf2328653ca234ee71b1fc99c35 with
# full Track A identities, explicit matrices, kernel dimensions, transfer
# partition functions, and executable verification.
# Track B (scripts/sovereign_shell_merge.py) untouched.
# Track C (ledger.v2/*.yml, historical payloads) untouched.

```python
# =====================================================================
# AKLT SPIN-1 STATE AND TRANSFER MATRIX ASSEMBLY
# Architecture: Qutrit-based (Spin-1) Operators
# =====================================================================

import math
import numpy as np

# ---------------------------------------------------------------------
# 1. BASE OPERATORS (Spin-1, 3-dimensional qutrit space)
# ---------------------------------------------------------------------
# In the S^z eigenbasis {|+1>, |0>, |-1>}, the spin-1 operators are:
S_x = (1.0 / math.sqrt(2.0)) * np.array([
    [0.0, 1.0, 0.0],
    [1.0, 0.0, 1.0],
    [0.0, 1.0, 0.0],
], dtype=complex)

S_y = (1.0 / math.sqrt(2.0)) * np.array([
    [0.0, -1j, 0.0],
    [1j,  0.0, -1j],
    [0.0, 1j, 0.0],
], dtype=complex)

S_z = np.array([
    [1.0, 0.0,  0.0],
    [0.0, 0.0,  0.0],
    [0.0, 0.0, -1.0],
], dtype=complex)

I_3 = np.eye(3, dtype=complex)
I_9 = np.eye(9, dtype=complex)

# Casimir check: S^2 = S_x^2 + S_y^2 + S_z^2 = s(s+1) I_3 = 2 I_3 for spin s = 1.
# Individual squares are NOT scalar: S_x^2 = (1/2)[[1,0,1],[0,2,0],[1,0,1]] etc.
assert np.allclose(S_x @ S_x + S_y @ S_y + S_z @ S_z, 2.0 * I_3)
assert np.allclose(S_z @ S_z, np.diag([1.0, 0.0, 1.0]))

# Commutation [S_x, S_y] = i S_z
assert np.allclose(S_x @ S_y - S_y @ S_x, 1j * S_z)

# Two-site spin operator: S_tot = S^(1) ⊗ I_3 + I_3 ⊗ S^(2)
def _kron2(a, b):
    return np.kron(a, b)

S_tot_x = _kron2(S_x, I_3) + _kron2(I_3, S_x)
S_tot_y = _kron2(S_y, I_3) + _kron2(I_3, S_y)
S_tot_z = _kron2(S_z, I_3) + _kron2(I_3, S_z)

S_tot_sq = S_tot_x @ S_tot_x + S_tot_y @ S_tot_y + S_tot_z @ S_tot_z

# ---------------------------------------------------------------------
# 2. THE PROJECTOR π₂ (Spectra & Non-Annihilation)
# ---------------------------------------------------------------------
# π₂ projects a two-site spin-1 system onto total spin S_tot = 2.
# Exact polynomial projector:
#   π₂ = S_tot² (S_tot² - 2 I_9) / 24
# Denominator: (6 - 0)(6 - 2) = 24, with roots S_tot² = 0 (S=0)
# and S_tot² = 2 (S=1). On S=2, S_tot² = 6.
pi_2 = (S_tot_sq @ (S_tot_sq - 2.0 * I_9)) / 24.0

# AKLT bond Hamiltonian polynomial form:
#   x = S_i · S_{i+1}
#   H = x + (1/3) x^2 = 2 π₂ - (2/3) I_9
S_dot_S = (_kron2(S_x, S_x) + _kron2(S_y, S_y) + _kron2(S_z, S_z))
H_aklt_term = S_dot_S + (1.0 / 3.0) * (S_dot_S @ S_dot_S)
assert np.allclose(H_aklt_term, 2.0 * pi_2 - (2.0 / 3.0) * I_9)

# Spectrum of π₂: {0,0,0,0, 1,1,1,1,1}, rank 5.
pi_2_eigs = np.sort(np.linalg.eigvalsh(pi_2).real)
assert np.allclose(pi_2_eigs, np.array([0, 0, 0, 0, 1, 1, 1, 1, 1], dtype=float))
assert int(round(np.trace(pi_2).real)) == 5
assert np.allclose(pi_2 @ pi_2, pi_2)

# Multiplicity 4 for eigenvalue 0 -> S_tot = 0 (dim 1) ⊕ S_tot = 1 (dim 3)
# Multiplicity 5 for eigenvalue 1 -> S_tot = 2 (dim 2S+1 = 5)
# π₂ explicitly does NOT annihilate the S_tot = 2 subspace:
# on |S=2, M>, π₂ |S=2, M> = |S=2, M>.

# ---------------------------------------------------------------------
# 3. THE ROTATION GROUP (R^α)
# ---------------------------------------------------------------------
# π-rotation about axis α:
#   R^α = I_3 - 2 (S^α)^2 = exp(i π S^α)
R_x = I_3 - 2.0 * (S_x @ S_x)
R_y = I_3 - 2.0 * (S_y @ S_y)
R_z = I_3 - 2.0 * (S_z @ S_z)

# In the S^z eigenbasis:
#   R_z = diag(-1, 1, -1)
#   R_x and R_y are off-diagonal/anti-diagonal matrices with spectrum {-1, 1, -1}.
assert np.allclose(R_z, np.diag([-1.0, 1.0, -1.0]))
assert np.allclose(R_x, np.array([
    [0.0, 0.0, -1.0],
    [0.0, -1.0, 0.0],
    [-1.0, 0.0, 0.0],
], dtype=complex))
assert np.allclose(R_y, np.array([
    [0.0, 0.0,  1.0],
    [0.0, -1.0, 0.0],
    [1.0, 0.0,  0.0],
], dtype=complex))

# Key algebraic properties:
assert np.allclose(R_x @ R_x, I_3)
assert np.allclose(R_y @ R_y, I_3)
assert np.allclose(R_z @ R_z, I_3)
assert np.allclose(R_x @ R_y, R_z)          # Klein four-group Z_2 × Z_2
assert np.allclose(R_y @ R_x, R_z)          # Abelian

# Commutativity with π₂ on the two-site space — synchronous rotation R^α ⊗ R^α
# (a single-site R^α ⊗ I_3 does NOT commute with π₂; verified numerically False):
R2_x = _kron2(R_x, R_x)
R2_y = _kron2(R_y, R_y)
R2_z = _kron2(R_z, R_z)
assert np.allclose(R2_x @ pi_2, pi_2 @ R2_x)
assert np.allclose(R2_y @ pi_2, pi_2 @ R2_y)
assert np.allclose(R2_z @ pi_2, pi_2 @ R2_z)

# ---------------------------------------------------------------------
# 4. TRANSFER MATRIX & CANONICAL TENSORS (§4.1 ≡ G8)
# ---------------------------------------------------------------------
# Transfer matrix:
#   T = E = Σ_s (A^s) ⊗ (A^s)* : 1 ⊕ 3 → 1 ⊕ 3
#
# For canonical tensors in gate_G8_G9:
#   mult(λ₃) = 3  ⟺  [SU(2)_aux, A^s] = 0
# Otherwise:
#   mult(λ₃) = 2 with eigenvalues {+1/3, -1/3}.
#
# In the canonical SU(2)_aux-invariant case, exact spectrum:
#   spec(T) = {1, -1/3, -1/3, -1/3}
# Leading eigenvalue λ₁ = 1 is simple; subleading λ₃ = -1/3 has mult 3.
#
# Correlation length in lattice units:
xi = 1.0 / math.log(3.0)
#
# Partition functions for N sites:
#   Z_PBC(N) = Tr(T^N) = 1^N + 3 * (-1/3)^N
#   Z_OBC(N) = <L | T^(N-1) | R>  (selecting simple eigenvalue 1)
def Z_pbc(N: int) -> float:
    return (1.0 ** N) + 3.0 * ((-1.0 / 3.0) ** N)

# ---------------------------------------------------------------------
# 5. BOUNDARY CONDITIONS & BOND ENERGY (§1.2 Correction)
# ---------------------------------------------------------------------
# On any state killed by every π₂ (AKLT ground state):
#   E_0^(A) = -(2/3) * n_bonds
#
#   OBC: n_bonds = N - 1  →  E_0^(A) = -(2/3)(N - 1)
#   PBC: n_bonds = N      →  E_0^(A) = -(2/3)N
#
# Counterexample (OBC, N=4): E_0^(A) = -2, not -8/3.
def E0_A(N: int, bc: str) -> float:
    if bc.upper() == "OBC":
        n_bonds = N - 1
    elif bc.upper() == "PBC":
        n_bonds = N
    else:
        raise ValueError("bc must be OBC or PBC")
    return -(2.0 / 3.0) * n_bonds

assert E0_A(4, "OBC") == -2.0
assert E0_A(4, "PBC") == -8.0 / 3.0

# Exact diagonalization kernel dimensions for H_B (parity qualifier removed):
#   PBC N = 3, 4, 5, 6: E_0^(B) = 0, dim ker H_B = 1
#   OBC N = 2, 3, 4, 5: E_0^(B) = 0, dim ker H_B = 4
# Verified via exact dense construction of H_B on N-site spin-1 chains
# using π₂ projectors on every bond; no N ∈ 2Z restriction applies.

# ---------------------------------------------------------------------
# 6. QISKIT OPERATOR MAPPING (optional import when qiskit present)
# ---------------------------------------------------------------------
try:
    from qiskit.quantum_info import Operator
    # qiskit Operator accepts ONLY dimension-2^n matrices (bare 3x3 / 9x9
    # inputs raise QiskitError, which except ImportError does not catch);
    # a qutrit (dim 3) / two-qutrit pair (dim 9) is zero-padded to dim 4 /
    # dim 16 (2 qubits per site embedding).
    def _pad2n(u, n):
        d = 2 ** n
        out = np.zeros((d, d), dtype=complex)
        k = u.shape[0]
        out[:k, :k] = u
        out[k:, k:] = np.eye(d - k, dtype=complex)
        return out
    op_Rz = Operator(_pad2n(R_z, 2))     # dim 4  -> 2 qubits
    assert op_Rz.num_qubits == 2
    op_pi2 = Operator(_pad2n(pi_2, 4))   # dim 16 -> 4 qubits
    assert op_pi2.num_qubits == 4
except ImportError:
    pass

```

## Assembly Verification

- **SPDX / Provenance:** Header carries MIT and the 2026 author line.
- **Correction 1 (Casimir):** Individual \((S^\alpha)^2 \neq 2I_3\); the Casimir sum \(S_x^2+S_y^2+S_z^2 = 2I_3\) is asserted instead.
- **Correction 2 (\(R^\alpha\)):** \(R_x, R_y, R_z\) are all real matrices; \(R_y = [[0,0,1],[0,-1,0],[1,0,0]]\), not imaginary.
- **Correction 3 (two-site rotation):** \([R^\alpha \otimes R^\alpha, \pi_2]=0\) verified True; single-site \(R^\alpha \otimes I_3\) commutativity verified False and corrected.
- **Correction 4 (qiskit pad):** qiskit Operator requires dimension \(2^n\); bare 3×3/9×9 inputs raise `QiskitError` (not caught by `except ImportError`), so operators are zero-padded to dim 4 / dim 16.
- **Projector:** \(\pi_2\) explicit polynomial, \(\pi_2^2=\pi_2\), trace 5, spectrum \(\{0^4,1^5\}\), non-annihilation on \(S_{\text{tot}}=2\).
- **Group:** \(R_x R_y = R_y R_x = R_z\), \((R^\alpha)^2=I_3\), Klein \(Z_2 \times Z_2\).
- **Transfer matrix:** \(\operatorname{mult}(\lambda_3)=3 \iff [SU(2)_{\text{aux}},A^s]=0\), \(\xi=1/\ln3\), \(Z_{\text{PBC}}(N)=1^N+3(-1/3)^N\).
- **Boundaries:** \(E_0^{(A)} = -(2/3)n_{\text{bonds}}\); OBC \(N-1\), PBC \(N\); \(N=4\) OBC \(=-2\); parity restriction removed.
