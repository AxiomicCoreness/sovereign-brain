<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# Track A — Mathematical Locks

> Authoritative reference table of all Track A symbolic invariants.
> Each entry is verified by `track_a_sympy_verify.py` (V1–V16) or by
> direct algebraic computation. Values are **locked**: they are formal
> algebraic facts, not physical measurements.
>
> Cross-references: `docs/math_origin.md` (§C.1–C.9), `docs/temporal/`
> sub-documents, `l1_coherence_four_track.py`.

---

## 1. AKLT Two-Site Algebra (ℂ⁹ = ℂ³ ⊗ ℂ³)

| Identity / Invariant | Locked Value | Verification |
|---|---|---|
| $S_{\text{tot}}^2$ | $4I_9 + 2X$, $\operatorname{spec}=\{0^{(1)}, 2^{(3)}, 6^{(5)}\}$ | V1 |
| Quintet projector $\pi_2$ | $\frac{(X+2I_9)(X+I_9)}{6}$, $\operatorname{spec}=\{0^{(4)}, 1^{(5)}\}$, $\operatorname{Tr}=5$ | V2–V5, V12 |
| Ground projector $P_g$ | $I_9 - \pi_2$, $\operatorname{rank}=4$ | V14 |
| Bond Hamiltonian $H_{\text{bond}}$ | $X + X^2/3 = 2\pi_2 - \frac{2}{3}I_9$, $\operatorname{spec}=\{\frac{4}{3}^{(5)}, -\frac{2}{3}^{(4)}\}$ | V11, V15 |
| Ground energy $E_0^{(A)}$ | $-\frac{2}{3}n_{\text{bonds}}$; OBC $N{-}1$, PBC $N$; $N{=}4$: OBC $-2$, PBC $-\frac{8}{3}$ | V11 |
| Transfer spectrum | $\{1, -\frac{1}{3}, -\frac{1}{3}, -\frac{1}{3}\}$, $\xi = 1/\ln 3$ | — |
| Partition function | $Z_{\text{PBC}}(4) = \frac{28}{27}$ | — |
| Projector gap | $\Delta E_{\pi_2} = 2$ | — |
| Physical AKLT gap | $\Delta E_A = 1$ (PBC limit), $0$ (OBC limit) | — |

**Notation:** $X = \mathbf{S}_1 \cdot \mathbf{S}_2$, with $\operatorname{spec}(X) = \{-2^{(1)}, -1^{(3)}, +1^{(5)}\}$.

---

## 2. π-Rotation Group ($Z_2 \times Z_2$)

| Identity / Invariant | Locked Value | Verification |
|---|---|---|
| Rotation definition | $R^\alpha = I_3 - 2(S^\alpha)^2 = e^{i\pi S^\alpha}$ | V8 |
| Involution | $(R^\alpha)^2 = I_3$ | V9 |
| Klein four-group | $R_x R_y = R_z$ | V10 |
| Determinant | $\det R^\alpha = +1$ | V8 |
| Commutator (global) | $[R^\alpha \otimes R^\alpha, \pi_2] = 0$ | V6 |
| Commutator (single-site) | $[R^\alpha \otimes I_3, \pi_2] \neq 0$ | V7 |

---

## 3. DFS Condition for Ground Sector (V14)

**Corrected DFS condition:**

$$P_g = I_9 - \pi_2; \quad L = \pi_2 A \pi_2 \;\Longrightarrow\; L P_g = 0 \;\wedge\; \pi_2 L P_g = 0.$$

**Leak negative case:**

$$L_{\text{neg}} = \pi_2 A P_g \;\Longrightarrow\; \pi_2 L_{\text{neg}} P_g \neq 0.$$

**Scalar phase $c_k \neq 0$:**

$$L = c_k I_9 + \pi_2 A \pi_2 \;\Longrightarrow\; L P_g = c_k P_g \;\text{and}\; P_g L^\dagger L P_g = |c_k|^2 P_g.$$

---

## 4. 144D Tensor Coupling & Four-Track ℓ₁-Coherence

For $H_{144} = H_9 \otimes H_{16}$, index $k = 16a + b$ with $a \in \{0,\ldots,8\}$, $b \in \{0,\ldots,15\}$, off-diagonal couplings are partitioned exactly by $(\Delta a, \Delta b) \neq (0,0)$:

| Track | Predicate | Description |
|---|---|---|
| $T_1$ (Local $H_{16}$) | $\Delta a = 0,\; \Delta b > 0$ | Intra-ancilla coherence |
| $T_2$ (Local $H_9$) | $\Delta a > 0,\; \Delta b = 0$ | Intra-spin coherence |
| $T_3$ (Near-coupled) | $\Delta a = 1,\; \Delta b > 0$ | Adjacent-level cross-correlation |
| $T_4$ (Far-coupled) | $\Delta a > 1,\; \Delta b > 0$ | Long-range global coherence |

**Partition identity:** $C_{\ell_1}(\rho) = T_1 + T_2 + T_3 + T_4$.

The four predicates are pairwise disjoint and their union is $\{(\Delta a, \Delta b) \neq (0,0)\}$.

**Implementation:** `l1_coherence_four_track.py` (verification gates M1–M8).

---

## 5. Scalar Invariants & Frequency Anchors

| Identity / Invariant | Locked Value |
|---|---|
| $TS_{\text{dynamic}}$ | $2280.4642\ldots$, rounded $2280.46$ (tolerance $< 10^{-4}$) |
| Hydrogen anchor | $f_H \approx 1420.405751768$ MHz, $n_H \approx 39.9073$; not exact ladder point; $\approx 4.35\%$ below $f_{40}$ |

---

## 6. Lattice / Coding Theory

| Identity / Invariant | Locked Value |
|---|---|
| Mathieu group $M_{24}$ | $|M_{24}| = 244\,823\,040$ |
| Extended Golay code | $[24, 12, 8]$, $4096$ codewords, $759$ octads |
| Leech lattice $\Lambda_{24}$ | $196\,560$ minimal vectors |

---

## 7. 18→16 Operator-Space Reduction (V16)

$M_3(\mathbb{C}) = \mathbb{C} \cdot I_3 \oplus \mathfrak{sl}_3(\mathbb{C})$, $\dim(\mathfrak{sl}_3) = 8$.

Two-site local operators: $2 \times 9 = 18 \to 2 \times 8 = 16$ (strip identities).

SU(2) decomposition of $\mathfrak{sl}_3(\mathbb{C})$: rank-1 (3) + rank-2 (5) = 8.

---

## Verification Gate Index

| Gate | Function | Content |
|---|---|---|
| V1 | `verify_V1_pi2_definition` | $S_{\text{tot}}^2$ spec $\{0{:}1, 2{:}3, 6{:}5\}$ |
| V2 | `verify_V2_idempotence` | $\pi_2^2 = \pi_2$ |
| V3 | `verify_V3_hermitian` | $\pi_2^\dagger = \pi_2$ |
| V4 | `verify_V4_trace` | $\operatorname{Tr}(\pi_2) = 5$ |
| V5 | `verify_V5_spectrum` | $\operatorname{spec}(\pi_2) = \{0{:}4, 1{:}5\}$ |
| V6 | `verify_V6_commutator_R2` | $[R^\alpha \otimes R^\alpha, \pi_2] = 0$ |
| V7 | `verify_V7_commutator_R1_nonzero` | $[R^x \otimes I_3, \pi_2] \neq 0$ (existential) |
| V7+ | `verify_V7_strong` | $[R^\alpha \otimes I_3, \pi_2] \neq 0$ for all $\alpha$ (universal) |
| V8 | `verify_V8_rotation_exp` | $R^\alpha = e^{i\pi S^\alpha}$, spec $\{-1{:}2, +1{:}1\}$ |
| V9 | `verify_V9_R_squared` | $(R^\alpha)^2 = I_3$ |
| V10 | `verify_V10_RxRy_eq_Rz` | $R_x R_y = R_z$ (Klein four-group) |
| V11 | `verify_V11_bond_identity` | $H_{\text{bond}} = 2\pi_2 - \frac{2}{3}I_9$ |
| V12 | `verify_V12_pi2_factored` | $\pi_2 = (X+2I_9)(X+I_9)/6$ |
| V13 | `verify_V13_unitary_evolution` | $U(t)$ unitary, $U(0)=I_9$ |
| V14 | `verify_V14_dfs_projector` | DFS for $P_g = I_9 - \pi_2$ (positive + negative + scalar) |
| V15 | `verify_V15_H_bond_spectrum` | $\operatorname{spec}(H_{\text{bond}}) = \{\frac{4}{3}{:}5, -\frac{2}{3}{:}4\}$ |
| V16 | `verify_V16_operator_space_18to16` | $2 \times \dim \mathfrak{sl}_3 = 16$ |

### Symbolic recording gate (not an algebraic identity)

| Gate | Function | Content |
|---|---|---|
| V17 | `verify_V17_phi_mean_mod_symbolic` | $\Psi_{\text{obs}}(t) = \phi\sin(2\pi t/\tau_{\text{He}})$ — internal consistency only (golden-ratio identity, zero crossings, peak); **not** a locked algebraic value |
