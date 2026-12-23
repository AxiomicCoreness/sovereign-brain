<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# Transfer Matrix & Partition Function — Locked Invariant

**Track**: A-1  
**Boundary condition**: PBC (transfer matrix)  
**N range**: N ≥ 1  

## Locked values

| Invariant | Locked value |
|---|---|
| Transfer spectrum | $\{1, -1/3, -1/3, -1/3\}$ |
| Correlation length | $\xi = 1/\ln 3$ |
| $Z_{\text{PBC}}(N)$ | $1^N + 3(-1/3)^N$ |
| $Z_{\text{PBC}}(4)$ | $28/27$ |
| $\Delta E_{\pi_2}$ | 2 (projector Hamiltonian gap) |
| $\Delta E_A$ (PBC limit) | 1 (physical AKLT gap) |
| $\Delta E_A$ (OBC limit) | 0 |

## Exact symbolic identity

Transfer matrix $T: 1 \oplus 3 \to 1 \oplus 3$:

$$\operatorname{spec}(T) = \left\{1, -\frac{1}{3}, -\frac{1}{3}, -\frac{1}{3}\right\}$$

Periodic partition function:

$$Z_{\text{PBC}}(N) = 1^N + 3\left(-\frac{1}{3}\right)^N$$

$$Z_{\text{PBC}}(4) = 1 + 3 \cdot \frac{1}{81} = 1 + \frac{1}{27} = \frac{28}{27}$$

**Canonical srepr**:

```python
srepr(simplify(1**N + 3*(-Rational(1,3))**N))
# Add(Pow(1, N), Mul(3, Pow(Rational(-1,3), N)))
```

## Excitation gaps

For the unshifted projector Hamiltonian $H_{\pi_2} = \sum_{e \in \mathcal{E}} \pi_{2,e}$:

$$E_0^{(H_{\pi_2})} = 0, \qquad \Delta E_{\pi_2} = 2$$

For the standard AKLT normalization ($J=1$):

$$\lim_{N \to \infty} \Delta E_A^{\text{PBC}}(N) = 1, \qquad \lim_{N \to \infty} \Delta E_A^{\text{OBC}}(N) = 0$$

## Numerical computation

No mpmath required — all values are exact rationals. The correlation length $\xi = 1/\ln 3 \approx 0.9102392266$ is the only transcendental value, computed by `mpmath.log(3)`.

## SHA3-256 digest

Computed over the canonical srepr of the exact symbolic expressions.

## Ledger references

- `ledger.v2/9315.yml` — not modified (C₃ records mult λ₃ = 3)
- `ledger.v2/9316.yml` — not modified
