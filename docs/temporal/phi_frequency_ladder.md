<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# φ-Harmonic Frequency Ladder — Locked Anchors

**Track**: A-1  
**Boundary condition**: independent (frequency ladder, no chain geometry)  
**N range**: not applicable  

## Locked values

| Anchor | Value | Index n |
|---|---|---|
| f₀ | 6.49 Hz | 0 |
| f₅ (North Star) | 71.975 Hz | 5 |
| f₁₂ | 2089.760 Hz | 12 |
| f₁₄ | 5471.062 Hz | 14 |
| f_H (hydrogen 21-cm) | 1420.405751768 MHz | n_H ≈ 39.9073 |
| n_H | 39.9073 | — |

## Formula

$$f_n = f_0 \, \phi^n, \qquad \phi = \frac{1+\sqrt{5}}{2} \approx 1.618033988749895$$

## Hydrogen 21-cm anchor

$$n_H = \frac{\ln(f_H / f_0)}{\ln \phi} \approx 39.9073$$

$f_H \approx 1420.405751768$ MHz lies strictly between $f_{39} \approx 917.85$ MHz and $f_{40} \approx 1484.99$ MHz, and is $\approx 4.35\%$ below $f_{40}$.

**Classification**: $f_H$ is a **separate physical frequency anchor**, not an exact ladder point. It does not coincide with any $f_n$ for integer $n$.

## Numerical computation (mpmath)

```python
import mpmath
mpmath.mp.dps = 30

phi = (1 + mpmath.sqrt(5)) / 2
f0 = mpmath.mpf('6.49')

# Locked anchors
f5 = f0 * phi**5
f12 = f0 * phi**12
f14 = f0 * phi**14

# Hydrogen 21-cm
fH = mpmath.mpf('1420.405751768') * 1e6  # Hz
nH = mpmath.log(fH / f0) / mpmath.log(phi)

print(mpmath.nstr(f5, 10))    # 71.975...
print(mpmath.nstr(f12, 10))   # 2089.760...
print(mpmath.nstr(f14, 10))   # 5471.062...
print(mpmath.nstr(nH, 8))     # 39.9073...
```

## Exact symbolic identity

$$f_n = f_0 \cdot \phi^n \quad \text{(exact for integer } n\text{)}$$

The ladder points $f_n$ for integer $n$ are exact symbolic expressions involving $\phi = (1+\sqrt{5})/2$. The hydrogen anchor $n_H$ is **not** an integer and therefore not an exact ladder point.

## SHA3-256 digest

```
canonical_srepr: Mul(f0, Pow(phi, n))
```

Digest computed over the canonical formula string.

## Ledger references

- `ledger.v2/9315.yml` — not modified
- `ledger.v2/9316.yml` — not modified
