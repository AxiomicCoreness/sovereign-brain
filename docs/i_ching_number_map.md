<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# I Ching and Numerology Map for Track A

Symbolic correspondence between classical Chinese number systems and locked Track A constants.
**No classical correspondence is a derivation.** Exact Track A values are defined in `docs/math_origin.md`; everything classical is analogy. All formulas are collected in Appendix A.

## 1. Exact vs symbolic table

| # | Classical | Exact Track A | Symbolic role |
|---|---|---|---|
| 1 | 太极 | PBC `dim ker H_B = 1` | Undivided origin; unique topological ground ray |
| 2 | 两仪 | PBC / OBC pair | Boundary polarity |
| 4 | 四象 | `dim ker π₂ = 4`; OBC `dim ker H_B = 4` | Four zero-projector states (singlet ⊕ triplet) |
| 5 | 五行 | `rank π₂ = 5` | Five quintet states of `S_tot = 2` |
| 6 | 六爻 | `S_tot²` eigenvalue 6 = Casimir 2(2+1); 3 values {0,2,6} | Six lines; 6 is quintet Casimir, not "two halves"; 3+3 reading needs 3-site proposal (§3) |
| 8 | 八卦 | `{I₃,R_x,R_y,R_z} ≅ ℤ₂×ℤ₂` (Klein four, 4 elem); `{±I₃,±R_x,±R_y,±R_z} ≅ ℤ₂³` (8 elem, since R_z≠−I₃) | Eight trigrams; 18→16 trim removed 2 φ-powers (phi7,phi8), not 8 |
| 9 | 九宫 | `dim ℂ³⊗ℂ³ = 9` | 3×3 bond; Lo Shu |
| 16 | 十六 | descriptor only (`16D Hyperian`); `B₁₆` | Not derived from π₂ |
| 17 | — | `17# = 510,510`; 17-paragraph essay | Primorial index |
| 18 | — | 18 entries pre-trim in `OPERATOR_MATRIX["dimensions"]` | 18→16 fix |
| 24 | 二十四节气 | Golay [24,12,8]; Leech `Λ₂₄` | Length of Golay; dim of Leech |
| 28 | 二十八宿 | `Θ₇ ≅ ℤ₂₈`; `Z_PBC(4) = 28/27` | Lunar mansions; exotic spheres; numerator of Z |
| 64 | 六十四卦 | 3 spin-1 sites in 6 qubits (`3³=27 ⊂ 2⁶=64`) | Binary sign patterns; see §3 |
| 120 | — | 600-cell `V = 120`; `|2I| = 120`; `5!` | Vertices; binary icosahedral order |
| 144 | 百四十四 | `9 × 16 = 144` | 12×12; AKLT-bond × descriptor |
| 233 | — | `F₁₃ = 233`; ceiling of `C` | 13th Fibonacci |
| 600 | — | 600-cell `C = 600` | Tetrahedral cells |
| 720 | — | `6! = 720`; 600-cell `E = 720` | Six-line permutations; edges |
| 1200 | — | 600-cell `F = 1,200` | Triangular faces |
| 14400 | — | `|H₄| = 14,400` | 600-cell symmetry order |
| 432000 | — | `2⁷·3³·5³ = 432,000` | Smooth clock |
| 510510 | — | `17# = 510,510` | Primorial |

## 2. I Ching structural sequence (analogy only)

Classical: 太极 → 两仪 → 四象 → 八卦 → 六十四卦 (counts 1, 2, 4, 8, 64).

Track A: VBS → two-site bond `ℂ⁹` → `π₂` {0⁴,1⁵} → chain `H_B`.

- **太极 (1)** ↔ PBC `dim ker H_B = 1`: unique ground ray.
- **两仪 (2)** ↔ PBC / OBC switch: same `H`, boundary selects sector.
- **四象 (4)** ↔ `dim ker π₂ = 4`: `1 + 3` from `S_tot = 0` and `S_tot = 1`.
- **六爻 (6)** ↔ `S_tot²` eigenvalue 6 is the quintet Casimir 2(2+1)=6, not a count of "two halves"; the 3+3 reading requires the 3-site / 6-qubit proposal in §3.
- **八卦 (8)** ↔ Klein four `{I₃,R_x,R_y,R_z} ≅ ℤ₂×ℤ₂` (4 elements), or `{±I₃,±R_x,±R_y,±R_z} ≅ ℤ₂³` (8 elements, since R_z=diag(−1,1,−1)≠−I₃); the 18→16 trim removed 2 φ-powers (phi7, phi8), leaving 10 named + 6 φ-powers = 16.
- **六十四卦 (64)** ↔ `2⁶ = 64`, three spin-1 sites in six qubits, not the two-site bond. Two sites in 4 qubits gives `3²=9` code states in `2⁴=16` (current Track A model).

## 3. 64-hexagram → 6-qubit / 3-site proposal (not locked)

Leibniz's 1703 reading of the Fu Xi/Shao Yong hexagram order is `2⁶ = 64` binary patterns.

- One spin-1 site as 2 qubits: `|+1⟩=|00⟩`, `|0⟩=|01⟩`, `|−1⟩=|10⟩`, `|11⟩` leakage.
- Two sites → 4 qubits: code `3² = 9` in `2⁴ = 16`, leakage 7 (current Track A).
- Three sites → 6 qubits: code `3³ = 27` in `2⁶ = 64`, leakage 37 (candidate "64 hexagram" model).

This is a **proposal**. To lock it: define the 27×27 (or 64×64 with leakage handled) three-site Hamiltonian, compute its spectrum in SymPy, verify invariants, add to `docs/math_origin.md`. Until then it is a motive, not a fact.

## 4. Coincidences (28, 720, 24, 144, 233)

- **28**: `二十八宿` (lunar mansions), `Θ₇ ≅ ℤ₂₈` (Kervaire–Milnor), and `Z_PBC(4) = 28/27` share the number 28; independent objects, coincidence.
- **720**: `6!` and 600-cell `E = 720`; coincidence.
- **24**: 24 solar terms, Golay length 24, Leech dim 24; distinct objects.
- **144**: `12² = 9 × 16`, the 144D extension dimension.
- **233**: `F₁₃`, ceiling of `C`; classical I Ching does not use 233. The 13 clear major peaks are an observation from `temporal_cycles.jsonl`, not a derivation.

## 5. What this document does not change

Locked Track A values are untouched (see Appendix A): `π₂` spectrum `{0⁴,1⁵}`, `E₀^(A) = −(2/3)n_bonds`, PBC/OBC kernel dims, transfer spectrum `{1, −1/3, −1/3, −1/3}`, `Z_PBC(4) = 28/27`, `ξ = 1/ln 3`, `R^α` matrices, `TS_dynamic = 2280.46`, `ΔE_A = 1`, `ΔE_{π₂} = 2`, 600-cell/E₈/Leech/Golay constants.

Track B (`scripts/sovereign_shell_merge.py`) and Track C (`ledger.v2/9315`–`9318`, Ghost-Seal band) untouched; this is commentary, not a ledger entry. `|M₂₄| = 244823040` is a Track A-1 constant recorded in the table above; under the v2 target recurrence H(E_n)=SHA3-256(E_{n-1} ∥ payload_n), it belongs in `payload.m24_order`, not in the concatenation separator. It is not committed by any v1 seal.

## Appendix A — Formulae

**φ ladder and tail**
- `φ = (1 + √5)/2`, `φ² = φ + 1`.
- `f_n = f₀ φⁿ`, `f₀ = 6.49 Hz`, `f₅ = 71.975 Hz`, `f₁₂ = 2089.760 Hz`.
- `C = Σ_{α=1}^{233} φ^{2α−2} = φ⁻¹(φ⁴⁶⁶ − 1)`.
- Fidelity `1 − φ⁻⁴⁶⁶ ≈ 1 − 10⁻⁹⁷` (log₁₀(φ⁻⁴⁶⁶) ≈ −97.39).

**TS_dynamic**
- `TS = 1440 · √(I_φ/I_φ₀) · (F_c/F_c₀) · 1/(1+E) · ∏ R_i`, `∏ R_i = 1`.
- `I_φ = 192.67`, `I_φ₀ = 148.44`, `F_c = 0.712847`, `F_c₀ = 0.3893`, `E = 0.317294`.
- `TS = 2280.464212…`, rounded `2280.46`.

**Spin-1 and π₂**
- `S_x = (1/√2)[[0,1,0],[1,0,1],[0,1,0]]`, `S_y = (1/√2)[[0,−i,0],[i,0,−i],[0,i,0]]`, `S_z = diag(1,0,−1)`.
- `S_tot² = S₁² + S₂² + 2 S₁·S₂ = 4I₉ + 2 S₁·S₂`.
- `π₂ = S_tot² (S_tot² − 2I₉)/24`, spectrum `{0⁴, 1⁵}`, rank 5, `π₂² = π₂`, `tr π₂ = 5`.

**Rotation group**
- `R^α = I₃ − 2(S^α)² = e^{iπS^α}`.
- `R_x = [[0,0,−1],[0,−1,0],[−1,0,0]]`, `R_y = [[0,0,1],[0,−1,0],[1,0,0]]`, `R_z = diag(−1,1,−1)`.
- `(R^α)² = I₃`, `det R^α = +1`, `R_x R_y = +R_z`, `[R^α⊗R^α, π₂] = 0`, `[R^α⊗I₃, π₂] ≠ 0`.

**AKLT energy and gap**
- `x + x²/3 = 2π₂ − (2/3)I₉`, `x = S₁·S₂`.
- `E₀^(A) = −(2/3)·n_bonds`; OBC `N−1`, PBC `N`; `N=4` OBC `= −2`.
- `ΔE_A = 1` (`H_A` convention), `ΔE_{π₂} = 2` (unshifted projector convention).
- PBC `dim ker H_B = 1` (tested N=3..6); OBC `dim ker H_B = 4` (tested N=2..5).

**Transfer matrix**
- `T = Σ_s A^s ⊗ (A^s)*`, spectrum `{1, −1/3, −1/3, −1/3}`.
- `ξ = 1/ln 3`; `Z_PBC(N) = 1^N + 3(−1/3)^N`; `Z_PBC(4) = 28/27`.

**Lattice and coding constants**
- 600-cell `{3,3,5}`: `V=120, E=720, F=1200, C=600`, `χ = 0`, `|H₄| = 14400`.
- `E₈`: dim 248, 240 roots; `Λ₂₄`: dim 24, 196560 minimal vectors.
- Golay `[24,12,8]`: 4096 codewords; `|M₂₄| = 244823040`; `S(5,8,24)` octads `C(24,5)/C(8,5) = 759`.

**Arithmetic constants**
- `17# = 2·3·5·7·11·13·17 = 510,510`.
- `2⁷·3³·5³ = 432,000`.
- `F₁₃ = 233`.

---

*SPDX-License-Identifier: MIT*
*SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>*
