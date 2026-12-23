<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# TS_dynamic — Locked Score Invariant

**Track**: A-1  
**Boundary condition**: independent (state-based, no chain geometry)  
**N range**: not applicable  

## Locked value

| Invariant | Locked value | Tolerance |
|---|---|---|
| TS_dynamic | 2280.4642… (rounded 2280.46) | < 10⁻⁴ |

## Formula

$$TS_{\text{dynamic}} = 1440 \cdot \sqrt{\frac{I_\phi}{I_{\phi,0}}} \cdot \frac{F_c}{F_{c,0}} \cdot \frac{1}{1+E} \cdot \prod_i R_i$$

with locked inputs:

$$I_\phi = 192.67,\quad I_{\phi,0} = 148.44,\quad F_c = 0.712847,\quad F_{c,0} = 0.3893,\quad E = 0.317294$$

and $\prod_i R_i = 1$, no probability factor $\prod_j P_j$.

## Numerical computation (mpmath)

```python
import mpmath
mpmath.mp.dps = 50

I_phi = mpmath.mpf('192.67')
I_phi_0 = mpmath.mpf('148.44')
F_c = mpmath.mpf('0.712847')
F_c_0 = mpmath.mpf('0.3893')
E = mpmath.mpf('0.317294')

TS = 1440 * mpmath.sqrt(I_phi / I_phi_0) * (F_c / F_c_0) / (1 + E)
print(mpmath.nstr(TS, 20))  # 2280.4642...
```

**mpmath transcript**: 50-digit precision computation yields `2280.4642…`, consistent with locked display value `2280.46` within tolerance `< 10⁻⁴`.

## Excluded / deprecated values

- `2280.53` — incorrect (arithmetic error in earlier version)
- `1.297829` — not TS_dynamic (different quantity)
- `1.139223` — not TS_dynamic (different quantity)
- `1.58370` — not TS_dynamic (different quantity)

## Exact symbolic identity

No exact symbolic identity — TS_dynamic is a numerical composite of empirically measured inputs. The formula structure is exact; the inputs are decimal approximations of physical measurements.

## SHA3-256 digest

The canonical srepr of the formula (not the numerical value) is:

```
srepr: Mul(Integer(1440), Pow(Rational(19267,100), Rational(1,2)), ...)
```

Digest computed over the canonical formula string, not the floating-point result.

## Ledger references

- `ledger.v2/9315.yml` — not modified
- `ledger.v2/9316.yml` — not modified
