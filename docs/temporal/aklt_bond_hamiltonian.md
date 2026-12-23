<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# AKLT Bond Hamiltonian & Ground Energy — Locked Invariant

**Track**: A-1  
**Boundary condition**: OBC and PBC (both recorded)  
**N range**: N ≥ 1  

## Locked values

| Invariant | Locked value |
|---|---|
| Bond identity | $X + \frac{1}{3}X^2 = 2\pi_2 - \frac{2}{3}I_9$ |
| Sector value (quintet, s_tot=2) | $4/3$ |
| Sector value (singlet+triplet, s_tot∈{0,1}) | $-2/3$ |
| $E_0^{(A)}$ | $-\frac{2}{3} n_{\text{bonds}}$ |
| $n_{\text{bonds}}$ (OBC) | $N-1$ |
| $n_{\text{bonds}}$ (PBC) | $N$ |
| $E_0^{(A),\text{OBC}}(N=4)$ | $-2$ |
| $E_0^{(A),\text{PBC}}(N=4)$ | $-8/3$ |
| $\dim\ker H_B^{\text{OBC}}(N)$ | 4 for N=2,3,4,5 |
| $\dim\ker H_B^{\text{PBC}}(N)$ | 1 for N=3,4,5,6 |

## Exact symbolic identity

$$X + \frac{1}{3}X^2 = 2\pi_2 - \frac{2}{3}I_9$$

where $X = \mathbf{S}_1 \cdot \mathbf{S}_2 = \sum_\alpha S^\alpha \otimes S^\alpha$.

**Canonical srepr** (SymPy):

```python
srepr(simplify(X + Rational(1,3)*X**2 - (2*pi2 - Rational(2,3)*I9)))
# Add(Mul(Rational(1,3), Pow(X, 2)), X, Mul(-2, pi2), Mul(Rational(2,3), I9))
```

**SHA3-256 digest** of canonical srepr: computed over the exact symbolic expression, not numerical values.

## Verification table

| $s_{\text{tot}}$ | mult | $x$ | $x + \frac{1}{3}x^2$ | $2\pi_2 - \frac{2}{3}$ |
|---|---|---|---|---|
| 0 | 1 | $-2$ | $-2/3$ | $-2/3$ |
| 1 | 3 | $-1$ | $-2/3$ | $-2/3$ |
| 2 | 5 | $+1$ | $+4/3$ | $+4/3$ |

## Kernel dimensions (parity restriction removed)

The earlier claim that PBC requires $N \in 2\mathbb{Z}$ for the kernel is **false**. Odd periodic rings are in the kernel. Corrected in `ledger.v2/9315.yml` (C₂ correction).

| BC | N | $\dim\ker H_B$ |
|---|---|---|
| OBC | 2,3,4,5 | 4 |
| PBC | 3,4,5,6 | 1 |

## Numerical computation

No mpmath required — all values are exact rationals. Verified by SymPy exact symbolic computation in `track_a_sympy_verify.py` (V11, V15).

## Ledger references

- `ledger.v2/9315.yml` — not modified (records C₁, C₂, C₃ corrections)
- `ledger.v2/9316.yml` — not modified
