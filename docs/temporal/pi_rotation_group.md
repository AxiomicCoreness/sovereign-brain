<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# π-Rotation Group & Commutation — Locked Invariant

**Track**: A-1  
**Boundary condition**: independent (operator algebra on ℂ³ and ℂ⁹)  
**N range**: not applicable  

## Locked values

| Invariant | Locked value |
|---|---|
| $R^\alpha = I_3 - 2(S^\alpha)^2 = e^{i\pi S^\alpha}$ | definition |
| $(R^\alpha)^2 = I_3$ | holds (involution) |
| $\det(R^\alpha) = +1$ | holds |
| $R^x R^y = R^z$ | holds (Klein four-group) |
| $[R^\alpha \otimes R^\alpha, \pi_2] = 0$ | holds (global commutation) |
| $[R^\alpha \otimes I_3, \pi_2] \neq 0$ | holds (local non-commutation) |

## Explicit matrices (S^z eigenbasis)

$$R_x = \begin{pmatrix}0&0&-1\\0&-1&0\\-1&0&0\end{pmatrix}, \quad R_y = \begin{pmatrix}0&0&1\\0&-1&0\\1&0&0\end{pmatrix}, \quad R_z = \operatorname{diag}(-1,1,-1)$$

## Exact symbolic identities

### Involution

$$(R^\alpha)^2 = I_3 \quad \text{for all } \alpha \in \{x,y,z\}$$

### Klein four-group

$$R^x R^y = R^z, \qquad R^y R^x = R^z, \qquad R^x R^z = R^y, \qquad R^y R^z = R^x$$

The set $\{I_3, R_x, R_y, R_z\}$ forms $Z_2 \times Z_2$.

### Global vs local commutation

$$[R^\alpha \otimes R^\alpha, \pi_2] = 0 \quad \text{(global, synchronous rotation)}$$

$$[R^\alpha \otimes I_3, \pi_2] \neq 0 \quad \text{(local, single-site rotation)}$$

The global rotation preserves total-spin sectors; the local rotation does not.

## Canonical srepr

```python
srepr(simplify(Rx * Ry - Rz))  # Zero
srepr(simplify(Rx**2 - I3))     # Zero
srepr(simplify(kron(Rz, Rz) * pi2 - pi2 * kron(Rz, Rz)))  # Zero
```

## SHA3-256 digest

Computed over the canonical srepr of the exact symbolic rotation identities.

## Ledger references

- `ledger.v2/9315.yml` — not modified
- `ledger.v2/9316.yml` — not modified
