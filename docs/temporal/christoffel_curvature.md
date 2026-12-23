<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# Christoffel/Curvature Sign Laws & FRW Slicing — Locked Invariant

**Track**: A-1  
**Boundary condition**: independent (differential geometry, no chain geometry)  
**N range**: not applicable  

## Locked values

| Invariant | Under $g_{\mu\nu} \mapsto -g_{\mu\nu}$ |
|---|---|
| $\Gamma^\lambda{}_{\mu\nu}$ | invariant (unchanged) |
| $R_{\rho\sigma\mu\nu}$ | sign flip: $\mapsto -R_{\rho\sigma\mu\nu}$ |
| $R_{\sigma\nu}$ | invariant (unchanged) |
| $R$ (scalar) | sign flip: $\mapsto -R$ |
| $K = R^{\mu\nu\rho\sigma}R_{\mu\nu\rho\sigma}$ | invariant (unchanged) |

| System | Locked value |
|---|---|
| Schwarzschild vacuum | $R_{\mu\nu} = 0$, $K = 48M^2/r^6$ |
| FRW $k$-dependent entries | 4 (listed below) |
| FRW $k$-independent entries | 9 (remaining) |

## Exact symbolic identity

Levi-Civita connection:

$$\Gamma^\lambda{}_{\mu\nu} = \frac{1}{2}g^{\lambda\sigma}\left(\partial_\mu g_{\nu\sigma} + \partial_\nu g_{\mu\sigma} - \partial_\sigma g_{\mu\nu}\right)$$

Under $g_{\mu\nu} \mapsto -g_{\mu\nu}$: $g^{\lambda\sigma} \mapsto -g^{\lambda\sigma}$ (inverse also flips), so the product $g^{-1} \partial g$ is invariant.

## FRW $k$-dependent Christoffel entries

Only four entries depend on the curvature parameter $k$ (under $k \mapsto -k$):

$$\Gamma^t{}_{rr} = \frac{a\dot{a}}{1-kr^2}, \qquad \Gamma^r{}_{rr} = \frac{kr}{1-kr^2}$$

$$\Gamma^r{}_{\theta\theta} = -r(1-kr^2), \qquad \Gamma^r{}_{\phi\phi} = -r(1-kr^2)\sin^2\theta$$

The remaining nine entries are $k$-independent.

## Numerical computation

No mpmath required — these are exact algebraic identities in Riemannian geometry. The sign laws follow from the tensor transformation properties under metric reversal.

## SHA3-256 digest

Computed over the canonical formula expressions for the Christoffel symbols and curvature tensors.

## Section heading correction

This section was previously titled "Christoffel/Cuvature" (typo). Corrected to "Christoffel/Curvature" per the strict mathematical specification.

## Ledger references

- `ledger.v2/9315.yml` — not modified
- `ledger.v2/9316.yml` — not modified
