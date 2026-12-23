<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# Locked Value Summary — Track A

**Track**: A-1 (all invariants)  
**Boundary condition**: mixed (see individual docs)  
**N range**: mixed (see individual docs)  

## Complete locked value table

> **Full reference:** `docs/track_a_mathematical_locks.md` — authoritative table
> with verification gate index (V1–V17).

| Invariant | Locked value | Document |
|---|---|---|
| $S_{\text{tot}}^2$ | $4I_9 + 2X$, $\operatorname{spec}=\{0^{(1)}, 2^{(3)}, 6^{(5)}\}$ | `track_a_mathematical_locks.md` §1 |
| $\pi_2$ factored | $(X+2I_9)(X+I_9)/6$, $\operatorname{spec}=\{0^{(4)}, 1^{(5)}\}$, $\operatorname{Tr}=5$ | `track_a_mathematical_locks.md` §1 |
| $P_g$ | $I_9 - \pi_2$, $\operatorname{rank}=4$ | `track_a_mathematical_locks.md` §1 |
| $H_{\text{bond}}$ | $X + X^2/3 = 2\pi_2 - \frac{2}{3}I_9$, $\operatorname{spec}=\{\frac{4}{3}^{(5)}, -\frac{2}{3}^{(4)}\}$ | `track_a_mathematical_locks.md` §1 |
| $E_0^{(A)}$ | $-\frac{2}{3}n_{\text{bonds}}$; OBC: $N-1$, PBC: $N$; $N{=}4$: OBC $-2$, PBC $-\frac{8}{3}$ | `aklt_bond_hamiltonian.md` |
| Transfer spectrum | $\{1, -1/3, -1/3, -1/3\}$, $\xi = 1/\ln 3$ | `transfer_matrix.md` |
| $Z_{\text{PBC}}(4)$ | $28/27$ | `transfer_matrix.md` |
| Physical AKLT gap | $\Delta E_A = 1$ (PBC limit); OBC limit $0$ | `transfer_matrix.md` |
| Projector gap | $\Delta E_{\pi_2} = 2$ | `transfer_matrix.md` |
| $R^\alpha$ | $R_x R_y = R_z$, $(R^\alpha)^2 = I_3$, $\det R^\alpha = +1$ | `pi_rotation_group.md` |
| Commutator (global) | $[R^\alpha \otimes R^\alpha, \pi_2] = 0$ | `track_a_mathematical_locks.md` §2 |
| Commutator (single-site) | $[R^\alpha \otimes I_3, \pi_2] \neq 0$ | `track_a_mathematical_locks.md` §2 |
| $TS_{\text{dynamic}}$ | $2280.4642\ldots$, rounded $2280.46$ (tolerance $< 10^{-4}$) | `ts_dynamic.md` |
| Hydrogen anchor | $f_H \approx 1420.405751768$ MHz, $n_H \approx 39.9073$; $\approx 4.35\%$ below $f_{40}$ | `phi_frequency_ladder.md` |
| $M_{24}$ / codes | $|M_{24}|=244823040$; Golay $[24,12,8]$, $4096$ codewords, $759$ octads; Leech $196560$ | `track_a_mathematical_locks.md` §6 |
| Christoffel sign laws | $\Gamma$ invariant, $R_{\rho\sigma\mu\nu} \mapsto -$, $R \mapsto -$, $K$ invariant | `christoffel_curvature.md` |
| DFS annihilation | $L_k = B\pi_2 \Rightarrow L_k P_g = 0$ | `dfs_condition.md` |
| DFS scalar phase | $L_k = \alpha I_9 \Rightarrow P_g L_k P_g = \alpha P_g$ | `dfs_condition.md` |
| DFS leak (negative) | $L_{\text{neg}} = \pi_2 A P_g \Rightarrow \pi_2 L_{\text{neg}} P_g \neq 0$ | `track_a_mathematical_locks.md` §3 |
| 144D ℓ₁ four-track | $C_{\ell_1} = T_1 + T_2 + T_3 + T_4$ on $H_{144} = H_9 \otimes H_{16}$ | `track_a_mathematical_locks.md` §4 |
| 18→16 reduction | $2 \times \dim \mathfrak{sl}_3 = 16$ (strip identities from $M_3$) | `track_a_mathematical_locks.md` §7 |

## Track separation

| Track | Scope | Status |
|---|---|---|
| A-1 | `track_a_sympy_verify.py` V1–V16 | locked, unchanged |
| A-symbolic | `track_a_sympy_verify.py` V17 (`phi_mean_mod`) | symbolic recording, not locked |
| A-2 | `docs/i_ching_number_map.md` + `fact_check_i_ching_number_map.py` | locked, untouched |
| B | `scripts/sovereign_shell_merge.py`, `tools/rebuild_sovereign_shell_merge.py` | locked, untouched |
| C | `9315`, `9316`, `9317` ledger entries | locked, untouched |

## SymPy 1.6 revival report (legacy V12–V15 numbering)

> `track_a_v12_v15_dfs_revival.sha3.json` is a **separate SymPy 1.6
> report** with its own V12–V15 labels that do NOT match the current
> 16-gate file. In the 16-gate file: V12 = π₂ factored, V13 = U(t),
> V14 = DFS, V15 = H_bond spectrum. The revival report's V12–V15 are
> sub-checks of the current V13/V14, recorded under SymPy 1.6.

- Revival report's V12–V15 block is a Track A-1 artifact
- `sympy_version: "1.6"` recorded separately from `9317`'s `1.14.0`
- `dfs_revival_report_sha3_256 = 3dd75039…` is a report digest, NOT `pi2_digest_sha3_256`

## Symbolic recording gates (not locked algebraic values)

| Gate | Symbol | Convention | Status |
|---|---|---|---|
| `phi_mean_mod` (V17) | $\Psi_{\text{obs}}(t) = \phi\sin(2\pi t/\tau_{\text{He}})$ | formal observer-side signal; not an element of $\mathcal L$, not a physical oscillator | recorded, symbolic only |

*Symbolic recording gates do not change any locked Track A value. They record conventions and are verified for internal consistency only.*

## Ledger references

- `ledger.v2/9315.yml` — not modified
- `ledger.v2/9316.yml` — not modified
- `ledger.v2/9317.yml` — not modified
