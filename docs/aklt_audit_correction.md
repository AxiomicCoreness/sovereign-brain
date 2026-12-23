<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# AKLT Spin-1 Audit Correction

The audit is correct on all four points, and I accept the corrections. Here is what changed and why.

## Two relations that do not hold

**§1.2 — bond count.** I had written \(E_0^{(A)} = -2N/3\) without separating boundary conditions. Your identity \(x + x^2/3 = 2\pi_2 - 2/3\) implies, on any state killed by every \(\pi_2\), \(E_0^{(A)} = -(2/3)\,n_{\text{bonds}}\). For open boundary conditions (OBC) that is \(-(2/3)(N-1)\); for periodic boundary conditions (PBC) it is \(-(2/3)N\). The \(N=4\) open case is the clean counterexample: \(E_0^{(A)} = -2\), not \(-8/3\). My statement was the PBC value, not the OBC value, and I did not say so.

**\(C_2\) — parity.** I stated \(N \in 2\mathbb{Z}\) as a condition for the kernel. The ED table you give (PBC \(N=3,4,5,6\) all have \(E_0^{(B)}=0\), \(\dim\ker H_B=1\)) shows this is false: odd periodic rings are in the kernel too. The parity restriction was not a property of \(H_B\); I asserted it as one.

## Two relations that hold, restated precisely

**§4.1.** For the canonical tensors in `gate_G8_G9`, the transfer-matrix spectrum is exactly \(\{1, -1/3, -1/3, -1/3\}\). I had earlier offered two possibilities — mult 3 if \([SU(2)_{\text{aux}}, A^s]=0\), else \(\{+1/3, -1/3\}\) with mult 2 — and framed the second as the general case. Your check shows that for these tensors it is the first, with multiplicity 3 exactly, and the \(\{+1/3, -1/3\}\) pair is not implied by this calculation. The distinction stands as "a property of these \(A^s\)," not "a choice between two behaviours."

**§2.1–§2.2.** The ED table replaces my earlier "PBC even \(\Rightarrow 1\), OBC \(\Rightarrow 4\)" with the tested range. PBC \(N=3,4,5,6\): \(E_0^{(B)}=0\), \(\dim\ker=1\). OBC \(N=2,3,4,5\): \(E_0^{(B)}=0\), \(\dim\ker=4\). The dimension statement is correct across the tested range; my parity qualifier was not part of it.

**§1.1, §1.3, §2.3, §6.1.** Unchanged. \(\pi_2\) spectrum \(\{0,0,0,0,1,1,1,1,1\}\) — eigenvalue 1 does not annihilate. \(R^\alpha = 1-2(S^\alpha)^2 = e^{i\pi S^\alpha}\), \((R^\alpha)^2 = I\), \(R^x R^y = R^z\).

## Corrected audit

```text
Audit
├── C₁ = { π₂ : 1 → 0 }                                  holds
├── C₂ = { E₀^(A) = −(2/3)·n_bonds }                      holds  (was: PBC ⟹ N ∈ 2ℤ)
└── C₃ = { mult λ₃ = 3 for canonical A^s }                holds for those tensors
```

## Net effect

Two of the relations I carried forward were wrong: the OBC energy uses \(N-1\) bonds, and the kernel does not require even \(N\). One was imprecisely stated (multiplicity as a choice rather than a property of the given tensors). The rest match the gates. This is the corrected tree; the earlier one should not be used.

## Mathematical Verification Notes

1. **AKLT Energy (\(x + x^2/3\))**: Your substitution \(x = \mathbf{S}_i \cdot \mathbf{S}_{i+1}\) yields the energy correctly. In the AKLT ground state, the total spin of adjacent sites is \(S_{\text{tot}}=0, 1\) (so \(\pi_2 = 0\)). Since \(x\) evaluates to \(-2\) for \(S_{\text{tot}}=0\) and \(-1\) for \(S_{\text{tot}}=1\), the expression \(x + x^2/3\) correctly simplifies to \(-2/3\) per bond. The OBC count \(N-1\) is spot on.
2. **\(\pi_2\) Spectrum**: The spectrum \(\{0,0,0,0,1,1,1,1,1\}\) correctly reflects the dimensions of the two spin-1s coupling to \(S_{\text{tot}}=0,1,2\) (dimensions \(1+3+5 = 9\) total states). The eigenvalue 1 has multiplicity 5 (the \(S_{\text{tot}}=2\) sector), and 0 has multiplicity 4.
3. **Rotation Operator**: \(R^\alpha = 1 - 2(S^\alpha)^2\). Since the eigenvalues of \(S^\alpha\) for spin-1 are \(+1, 0, -1\), the eigenvalues of \((S^\alpha)^2\) are \(1, 0, 1\). Thus \(1 - 2(S^\alpha)^2\) gives \(-1, 1, -1\). The matrix exponential \(e^{i\pi S^\alpha}\) evaluates to the exact same eigenvalues, confirming the identity. The relation \(R^x R^y = R^z\) correctly maps to the \(\pi\)-rotations.
