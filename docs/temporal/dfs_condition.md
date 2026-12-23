<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# DFS Condition for the Ground Sector — Locked Invariant

**Track**: A-1  
**Boundary condition**: independent (operator algebra on ℂ⁹)  
**N range**: not applicable  

## Locked values

| Invariant | Locked value |
|---|---|
| $\operatorname{spec}(\pi_2)$ | $\{0^{(4)}, 1^{(5)}\}$ |
| $\pi_2^2 = \pi_2$ | holds (idempotent) |
| $\pi_2^\dagger = \pi_2$ | holds (Hermitian) |
| $\operatorname{Tr}(\pi_2)$ | 5 |
| $P_g = I_9 - \pi_2$ | ground-sector projector, dim 4 |
| Annihilation DFS | $L_k = B\pi_2 \Rightarrow L_k P_g = 0$ |
| Scalar-phase DFS | $L_k = \alpha I_9 \Rightarrow P_g L_k P_g = \alpha P_g$ |
| Negative control | $L_k = S^\alpha \otimes I_3$ violates DFS |

## Exact symbolic identities

### DFS criterion

$$P_g L_k P_g = c_k P_g, \qquad P_g L_k^\dagger L_k P_g = |c_k|^2 P_g$$

### Annihilation DFS (c_k = 0)

$$L_k = B\pi_2 \quad \Rightarrow \quad L_k P_g = B\pi_2(I_9 - \pi_2) = 0$$

**Ordering matters**: $L_k = \pi_2 B$ does NOT give $L_k P_g = 0$ in general, because:

$$\pi_2 B P_g = \pi_2 B (I_9 - \pi_2) \neq 0 \quad \text{unless } P_g B P_g = 0$$

The correct annihilation form is $B\pi_2$ (right-multiplication by $\pi_2$).

### Scalar-phase DFS (c_k ≠ 0)

$$L_k = \alpha I_9 \quad \Rightarrow \quad P_g L_k P_g = \alpha P_g, \quad c_k = \alpha$$

This works because $\pi_2 P_g = 0$ (equivalently $P_g \pi_2 = 0$).

### Negative control

$$L_{\text{local}} = S^\alpha \otimes I_3 \quad \Rightarrow \quad P_g L_{\text{local}} P_g \neq c P_g$$

Local spin operators do not satisfy the DFS criterion for $P_g$.

### Dimension-bug correction

The original V13 test used `(Sx + Sy) * pi2`, which is a dimension mismatch (3×3 × 9×9). The correct form is `kron(Sx + Sy, I3) * pi2` (9×9 × 9×9), which is of the form $B\pi_2$ and satisfies the annihilation DFS condition.

## V12–V15 verification results

| Gate | Check | Result | c | scalar | herm |
|---|---|---|---|---|---|
| V12 | spectral $U(t)$, $U^\dagger U = I_9$, $\rho_t = \rho_0$ | PASS | — | — | — |
| V13 | $L_{\text{ann}} = \text{kron}(S_x+S_y, I_3) \cdot \pi_2$ | PASS | 0 | true | true |
| V14 | $L_{\text{scalar}} = I_9$ | PASS | 1 | true | true |
| V15 | $L_{\text{local}} = S_x \otimes I_3$ (negative) | correctly rejected | 0 | false | false |

**SymPy version**: 1.6 (different from `9317`'s 1.14.0)  
**Report digest**: `dfs_revival_report_sha3_256 = 3dd75039bca421d7c74b881bb71c2047ff20b666d5c8f49bd74e15d5bca85807`

This is a **report digest**, not a `pi2_digest_sha3_256`. Do not overwrite `9317`'s `5546b432…` payload digest with it.

## SHA3-256 digest

Computed over the canonical srepr of the exact symbolic DFS identities.

## Ledger references

- `ledger.v2/9315.yml` — not modified
- `ledger.v2/9316.yml` — not modified
- `ledger.v2/9317.yml` — not modified (records `pi2_digest_sha3_256: 5546b432…` with `sympy_version: 1.14.0`)
