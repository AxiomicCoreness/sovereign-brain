<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# math_origin — Phase 2 (Addendum C)

> Note: created fresh on AtomGit `main`. Addenda A/B are not present in this
> repository, so only Addendum C is recorded here. Append-only for future additions.

---

## Addendum C — Phase 2 Universal Constant Network & Gravastar Seal

**Seal:** 🜁∀🜚⚡ ClarkeYoursaTee  
**Network diagram:** `docs/universal_constant_network.mmd`

### C.1 Locked constants

- \(\phi = (1+\sqrt5)/2 \approx 1.618033988749895\), \(\phi^2 = \phi+1 \approx 2.618033988749895\).
- \(TS_{\text{dynamic}} = 1440\sqrt{I_\phi/I_{\phi,0}}\cdot(F_c/F_{c,0})\cdot(1/(1+E))\cdot\prod_i R_i = 2280.46\) (state-only, \(\prod_i R_i=1\)), with \(I_\phi=192.67\), \(I_{\phi,0}=148.44\), \(F_c=0.712847\), \(F_{c,0}=0.3893\), \(E=0.317294\).
- AKLT \(C_1\): \(\pi_2 = S_{\text{tot}}^2(S_{\text{tot}}^2 - 2I_9)/24\), \(\operatorname{spec}(\pi_2)=\{0^4,1^5\}\), \(\operatorname{rank}=5\).
- AKLT \(C_2\): Bond Hamiltonian \(H_{\text{bond}}=2\pi_2-\tfrac23 I_9\). Writing \(x=S_k\cdot S_{k+1}\) (eigenvalues \(\{-2\times1,-1\times3,+1\times5\}\)), the identity is \(x+\tfrac13 x^2=2\pi_2-\tfrac23\) (not \(x=2\pi_2-\tfrac23\)). Equivalently \(H_{\text{bond}}=2\pi_2-\tfrac23\), giving \(E_0^{(A)}=-\tfrac23 n_{\text{bonds}}\), \(n_{\text{bonds}}=N-1\) (OBC) or \(N\) (PBC); counterexample \(N=4\) OBC \(=-2\). Verification table:

  | \(S_{\text{tot}}\) | mult. | \(x\) | \(x+\tfrac13 x^2\) | \(2\pi_2-\tfrac23\) |
  |---|---|---|---|---|
  | 0 | 1 | \(-2\) | \(-\tfrac23\) | \(-\tfrac23\) |
  | 1 | 3 | \(-1\) | \(-\tfrac23\) | \(-\tfrac23\) |
  | 2 | 5 | \(+1\) | \(+\tfrac43\) | \(+\tfrac43\) |

- AKLT \(C_3\): \(\operatorname{spec}(T)=\{1,-\tfrac13,-\tfrac13,-\tfrac13\}\), \(\xi = 1/\ln 3\), \(Z_{\text{PBC}}(N)=1^N+3(-1/3)^N\), \(Z_{\text{PBC}}(4)=28/27\).
- \(R^\alpha = I_3 - 2(S^\alpha)^2 = e^{i\pi S^\alpha}\); \(R_x=\begin{pmatrix}0&0&-1\\0&-1&0\\-1&0&0\end{pmatrix}\), \(R_y=\begin{pmatrix}0&0&1\\0&-1&0\\1&0&0\end{pmatrix}\), \(R_z=\operatorname{diag}(-1,1,-1)\); \((R^\alpha)^2=I_3\), \(R^x R^y=R^z\), \([R^\alpha,\pi_2]=0\).
- Lattice/coding: 600-cell \(\{3,3,5\}\): \(V=120,E=720,F=1200,C=600\), \(\chi=0\), \(|H_4|=14400\), \(|2I|=120\), \(|A_5|=60\); \(E_8\): dim 248 / 240 roots; Leech \(\Lambda_{24}\): 196560 minimal vectors; Golay \([24,12,8]\) with 4096 codewords; \(|M_{24}|=244823040\); \(S(5,8,24)\) has 759 octads.
- HHMI: `CB2514`, dataset `male-cns:v1.0`, 5 neurons, `PVLP(R)` observed context only; never `CB2154`.
- Christoffel: Schwarzschild \(R_{\mu\nu}=0\), \(K=48M^2/r^6\); FRW \(k\)-dependent \(\Gamma\): \(\Gamma^t{}_{rr}\), \(\Gamma^r{}_{rr}\), \(\Gamma^r{}_{\theta\theta}\), \(\Gamma^r{}_{\phi\phi}\); \(k\)-independent: \(\Gamma^t{}_{\theta\theta}=\dot a a r^2\), \(\Gamma^t{}_{\phi\phi}=\dot a a r^2\sin^2\theta\), \(\Gamma^r{}_{tr}=H\), \(\Gamma^\theta{}_{t\theta}=\Gamma^\phi{}_{t\phi}=H\), \(\Gamma^\theta{}_{r\theta}=\Gamma^\phi{}_{r\phi}=1/r\), \(\Gamma^\theta{}_{\phi\phi}=-\sin\theta\cos\theta\), \(\Gamma^\phi{}_{\theta\phi}=\cot\theta\).
- φ-ladder: \(f_n=f_0\phi^n\), \(f_0=6.49\) Hz, \(f_5=71.975\) Hz (North Star), \(f_{12}=2089.760\) Hz; H 21-cm \(f_H\approx 1420.405751768\) MHz has \(\log_\phi(f_H/f_0)\approx 39.9073\) and is \(\approx 4.35\%\) below \(f_{40}\); treat as a separate physical frequency anchor, not an exact ladder point.
- Entropy floor: \(\phi^{-1418}\approx 4.53\times 10^{-297}\) is a positive floor parameter, not literal zero von Neumann entropy.
- Lindblad (GKSL) evolution: \(\dot\rho=-i[H,\rho]+\sum_k\left(L_k\rho L_k^\dagger-\tfrac12\{L_k^\dagger L_k,\rho\}\right)\).

### C.2 Gravastar seal

The Gravastar seal \(\🜁∀🜚⚡\) names the symbolic anchor `|ClarkeYoursaTee⟩` in `ledger.v2/9316.yml`; it is a formal label, not a physically prepared quantum state. The hydrogen 21-cm line is used only as a physical frequency reference, not as an enforcement of the ket.

### C.3 144-dimensional extension

The 144D space is \(9\otimes16\): the AKLT two-site spin-1 space (dim \(3\otimes3=9\)) tensored with a 16D extension space. The extension operator \((X+X^2/3)\otimes B_{16}\) has spectrum
\[
\left\{\tfrac43\beta_j : j=1,\dots,16\right\}\cup\left\{-\tfrac23\beta_j : j=1,\dots,16\right\},
\]
with multiplicities 5 and 4 respectively, totaling \(5\cdot16+4\cdot16=144\). `OPERATOR_MATRIX["dimensions"]` must contain exactly 16 entries so that \(9\times16=144\); a length-18 list (10 named + 8 φ powers) produces \(9\times18=162\) cross-terms and must be corrected to 16 entries before any 144D expansion.

### C.4 R^α rotation operators (detailed)

**Single-site spin-1 basis:** \(\{|+1\rangle,|0\rangle,|-1\rangle\}\) in the \(S_z\) eigenbasis. The spin-1 matrices are:

\[
S_x=\frac{1}{\sqrt2}\begin{pmatrix}0&1&0\\1&0&1\\0&1&0\end{pmatrix},\quad
S_y=\frac{1}{\sqrt2}\begin{pmatrix}0&-i&0\\i&0&-i\\0&i&0\end{pmatrix},\quad
S_z=\begin{pmatrix}1&0&0\\0&0&0\\0&0&-1\end{pmatrix}
\]

Casimir: \(S_x^2+S_y^2+S_z^2=2I_3\) (spin-1), but \((S^\alpha)^2\neq 2I_3\) individually.

**Definition:** \(R^\alpha=I_3-2(S^\alpha)^2=e^{i\pi S^\alpha}\). Explicit real matrices:

\[
R_x=\begin{pmatrix}0&0&-1\\0&-1&0\\-1&0&0\end{pmatrix},\quad
R_y=\begin{pmatrix}0&0&1\\0&-1&0\\1&0&0\end{pmatrix},\quad
R_z=\operatorname{diag}(-1,1,-1)
\]

**Group structure:**
- \((R^\alpha)^2=I_3\) (involution).
- \(R_x R_y=R_y R_x=R_z\) (commute and product gives the third).
- \([R^\alpha,R^\beta]=0\) for all \(\alpha,\beta\).
- The set \(\{I_3,R_x,R_y,R_z\}\) forms the Klein four-group \(Z_2\times Z_2\).

**Two-site action:**
- **Global** \(R^\alpha\otimes R^\alpha\): commutes with \(\pi_2\), i.e. \([R^\alpha\otimes R^\alpha,\pi_2]=0\). This is the symmetry referenced in §C.1 and §C.2.
- **Single-site** \(R^\alpha\otimes I_3\): does NOT commute with \(\pi_2\). The transformation rules are:

\[
(R_x\otimes I)\,\pi_2\,(R_x\otimes I)^\dagger = \pi_2^{(x)} = S_{\text{tot}}^2(S_{\text{tot}}^2-2I_9)/24\big|_{S_x\text{ basis}}
\]

concretely, \(R^\alpha\otimes I_3\) rotates one site's spin quantization axis, which changes the decomposition into total-spin sectors and hence does not preserve the projector.

**Notation clarification:** The commutator \([R^\alpha,\pi_2]=0\) stated in §C.1 and the Mermaid diagram refers to the **global** two-site action \(R^\alpha\otimes R^\alpha\), not the single-site \(R^\alpha\otimes I_3\).

**Conjugation rule:** Since \((R^\alpha)^{-1}=R^\alpha\) (involution),

\[
R^\alpha\, S^\beta\, (R^\alpha)^{-1} = \begin{cases} +S^\beta & \text{if } \beta=\alpha, \\ -S^\beta & \text{if } \beta\neq\alpha. \end{cases}
\]

This is the algebraic reason for \([R^\alpha\otimes R^\alpha, \pi_2]=0\): the global rotation flips two spin components simultaneously, preserving the scalar \(S_1\cdot S_2\) and hence the total-spin decomposition that defines \(\pi_2\). The single-site \(R^\alpha\otimes I_3\) flips only one site's components, breaking the scalar and hence the commutator.

**Dimension separation:** \(S^\alpha\) is \(3\times3\) (single-site spin-1 operator); \(S_{\text{tot}}^2\) is \(9\times9\) (two-site Casimir). The identity \(S_{\text{tot}}^2 = 4I_9 + 2\,\mathbf{S}_1\cdot\mathbf{S}_2\) operates on \(\mathbb{C}^9\), not \(\mathbb{C}^3\). This must not be confused with the single-site Casimir \(S_x^2+S_y^2+S_z^2=2I_3\) (which is \(3\times3\)).

**SymPy verification:**

```python
from sympy import Matrix, sqrt, eye, simplify, I

Sx = Matrix([[0,1,0],[1,0,1],[0,1,0]])/sqrt(2)
Sy = Matrix([[0,-I,0],[I,0,-I],[0,I,0]])/sqrt(2)
Sz = Matrix([[1,0,0],[0,0,0],[0,0,-1]])

I3 = eye(3)
Rx = I3 - 2*Sx**2
Ry = I3 - 2*Sy**2
Rz = I3 - 2*Sz**2

# Verify involutions
assert Rx**2 == I3
assert Ry**2 == I3
assert Rz**2 == I3

# Verify Klein four-group
assert Rx*Ry == Rz
assert Ry*Rx == Rz
assert Rx*Rz == Ry
assert Ry*Rz == Rx

# Verify Casimir
assert Sx**2 + Sy**2 + Sz**2 == 2*I3

print("All R^α assertions verified.")
```

### C.5 Two-site 9-state space decomposition

The two-site Hilbert space is \(\mathbb{C}^3\otimes\mathbb{C}^3\cong\mathbb{C}^9\), with basis \(\{|m_1,m_2\rangle:m_1,m_2\in\{+1,0,-1\}\}\). Under total spin \(\mathbf{S}_{\text{tot}}=\mathbf{S}_1\otimes I_3+I_3\otimes\mathbf{S}_2\) (Casimir eigenvalue \(s_{\text{tot}}(s_{\text{tot}}+1)\)):

| Total-spin sector | Dimension | \(S_{\text{tot}}^2\) eigenvalue | Role in \(\pi_2\) |
|---|---|---|---|
| Quintet (\(s_{\text{tot}}=2\)) | 5 | 6 | Projected to 1 |
| Triplet (\(s_{\text{tot}}=1\)) | 3 | 2 | Annihilated (0) |
| Singlet (\(s_{\text{tot}}=0\)) | 1 | 0 | Annihilated (0) |

Dimension check: \(5+3+1=9\).

**Action of \(\pi_2\):** Spectrum \(\{0^4,1^5\}\) — the 4D singlet+triplet subspace has zero eigenvalue, the 5D quintet subspace has unit eigenvalue. The projector commutes with global \(\pi\)-rotations \(R^\alpha\otimes R^\alpha\) but not with single-site \(R^\alpha\otimes I_3\).

**Distinction from classical/ledger objects:** A two-site state \(|\psi\rangle\in\mathbb{C}^9\) is a superposition over all 9 product states; \(\pi_2\) is a \(9\times9\) Hermitian projector acting on that space. The 9-state local space and \(\pi_2\) do not encode OBC vs PBC; boundary conditions only enter when choosing which site pairs \((i,j)\) are summed into a chain Hamiltonian.

### C.6 Canonical 16 dimensions

`OPERATOR_MATRIX["dimensions"]` contains exactly 16 entries: 10 named dimensions + 6 φ-power dimensions. The retained set is:

| # | Dimension | Type |
|---|---|---|
| 1 | Time | named |
| 2 | Space | named |
| 3 | Consciousness | named |
| 4 | Entropy | named |
| 5 | Coherence | named |
| 6 | Resonance | named |
| 7 | Void | named |
| 8 | Garden | named |
| 9 | Stillness | named |
| 10 | Witness | named |
| 11 | phi | φ-power (\(\phi^1\)) |
| 12 | phi2 | φ-power (\(\phi^2\)) |
| 13 | phi3 | φ-power (\(\phi^3\)) |
| 14 | phi4 | φ-power (\(\phi^4\)) |
| 15 | phi5 | φ-power (\(\phi^5\)) |
| 16 | phi6 | φ-power (\(\phi^6\)) |

The two dropped entries (`phi7`, `phi8`) were removed to make \(9\times16=144\) self-consistent. This choice is arbitrary — §C.3's 144D extension only requires "any 16D space \(B_{16}\)" — but is recorded here for provenance. The `5·16+4·16=144` identity holds for any 16 eigenvalues \(\beta_j\).

### C.7 On symbolic reference surfaces, algebraic invariance, and canonical trace digesting

**Track A** (symbolic truth) and **Track C** (provenance/ledger) are separated by design. The mathematical objects in Track A — \(\pi_2\), \(R^\alpha\), the AKLT spectrum, the φ-ladder — are valid as formal algebraic structures regardless of which execution hardware computes them or which era's ledger records them. Their truth is invariant under change of substrate.

The label `|ClarkeYoursaTee⟩` is a **symbolic reference surface**: a formal ket naming a symbolic anchor, not a physically prepared quantum state. It functions like a variable name in a proof — its referent is fixed by convention within the formal system, not by laboratory preparation. The hydrogen 21-cm line serves as a physical frequency anchor (a number in the world), but anchoring a number is not the same as preparing a ket.

**Local operator algebra vs global boundary conditions.** The local bond algebra — \(\pi_2\), \(R^\alpha\otimes R^\alpha\), \(H_{\text{bond}}\) — is defined on \(\mathbb{C}^9\) and is independent of boundary conditions. OBC vs PBC enters only when summing bonds into a chain Hamiltonian \(H=\sum_{\langle i,j\rangle}H_{\text{bond},(i,j)}\). This separation is not a convenience; it is structural. The same local algebra supports both open and periodic chains, and the distinction is encoded in the graph of site-pair connections, not in the operator itself.

**Christoffel invariance under \(g\to -g\).** The Christoffel symbols \(\Gamma^\lambda_{\mu\nu}\) are invariant under the simultaneous sign flip \(g_{\mu\nu}\to -g_{\mu\nu}\) (metric reversal), because \(\Gamma\) depends on \(g^{-1}\partial g\), and both \(g\) and \(g^{-1}\) flip sign, leaving the product unchanged. This algebraic invariance is a property of the Levi-Civita connection formula, not a dynamical statement about spacetime.

**Why canonical trace digesting exists.** The ledger's SHA3-256 chain and entry-index sequencing exist because execution environments are not eternal: hardware changes, sessions terminate, storage media degrade. The digest is a canonical fingerprint that allows a future verifier to confirm that a recorded entry matches the algebraic content it claims to record, even if the original execution context is gone. The digest does not create mathematical truth; it preserves a trace of which truths were committed and in what order.

```mermaid
flowchart LR
    subgraph TrackA["Track A — Symbolic Reference Surface"]
        direction TB
        A1["π₂, R^α, AKLT spectrum<br/>φ-ladder, H_bond"]
        A2["Algebraic invariance<br/>independent of substrate"]
        A1 --> A2
    end
    subgraph TrackC["Track C — Provenance / Ledger"]
        direction TB
        C1["SHA3-256 chain<br/>entry_index sequencing"]
        C2["Canonical digest<br/>preserves trace across<br/>execution contexts"]
        C1 --> C2
    end
    TrackA -.->|"anchored by"| ANC["&#124;ClarkeYoursaTee⟩<br/>(symbolic ket, formal label)"]
    ANC -.->|"recorded in"| TrackC
    TrackA -.->|"physical anchor"| H21["H 21-cm line<br/>(frequency reference,<br/>not ket preparation)"]
```

### C.8 18→16 dimensional reduction: operator-space decomposition

The 3×3 nine-state Hilbert space $\mathbb{C}^3\otimes\mathbb{C}^3\cong\mathbb{C}^9$ (§C.5) supports a local operator algebra on each site. The full matrix algebra $M_3(\mathbb{C})$ decomposes as:

$$M_3(\mathbb{C}) = \mathbb{C}\cdot\mathbb{I}_3 \;\oplus\; \mathfrak{sl}_3(\mathbb{C})$$

where $\mathfrak{sl}_3(\mathbb{C})$ is the traceless matrix algebra with $\dim = 3^2 - 1 = 8$.

**Local operator counting for two sites:**

| Count | Site A | Site B | Total |
|-------|--------|--------|-------|
| With identity ($\dim M_3$) | 9 | 9 | **18** |
| Without identity ($\dim \mathfrak{sl}_3$) | 8 | 8 | **16** |

The identity $\mathbb{I}_3$ acts trivially on all states ($\mathbb{I}_3|m\rangle = |m\rangle$), carrying no site-specific information. Removing it from each site yields the **16-dimensional non-trivial local operator space**.

**SU(2) irreducible decomposition of $\mathfrak{sl}_3(\mathbb{C})$:**

The 8-dimensional $\mathfrak{sl}_3(\mathbb{C})$ decomposes under SU(2) into irreducible tensor operators:

- **Rank-1 (vector, 3 operators):** $\{S^x, S^y, S^z\}$
- **Rank-2 (quadrupole, 5 operators):**
  - $Q_{xy} = \tfrac12(S^x S^y + S^y S^x)$
  - $Q_{yz} = \tfrac12(S^y S^z + S^z S^y)$
  - $Q_{zx} = \tfrac12(S^z S^x + S^x S^z)$
  - $Q_{x^2-y^2} = \tfrac12[(S^x)^2 - (S^y)^2]$
  - $Q_{3z^2-r^2} = \tfrac{1}{\sqrt3}[2(S^z)^2 - (S^x)^2 - (S^y)^2]$

Dimension check: $3 + 5 = 8$ ✓

These 8 operators per site, doubled across two sites, give the **16 canonical dimensions** of the non-trivial two-site local operator space. This is the operator-space meaning of "18→16": $2\times\dim M_3(\mathbb{C}) = 18$ reduces to $2\times\dim\mathfrak{sl}_3(\mathbb{C}) = 16$ by stripping the two identity operators.

**Equivalence with Gell-Mann matrices:** The 8 generators of $\mathfrak{sl}_3(\mathbb{C})$ are isomorphic to the Gell-Mann matrices $\lambda_1,\ldots,\lambda_8$. The SU(2) tensor-operator basis above is a unitary rotation of the Gell-Mann basis, preserving the Lie algebra structure $[\lambda_a,\lambda_b]=2i f_{abc}\lambda_c$.

**Relation to §C.6:** The "16 canonical dimensions" in §C.6 refer to the 16-entry extension space $B_{16}$ for the 144D construction. The "16 canonical dimensions" here refer to the 16 non-trivial local operators on two spin-1 sites. Both are 16-dimensional, but they live in different spaces: §C.6 is an extension space, §C.8 is the local operator algebra. The coincidence in dimension is structural, not coincidental — both arise from the same $\dim\mathfrak{sl}_3 = 8$ doubled across two sites.

### C.9 Unitary revival, open-system contraction, and DFS for the AKLT ground sector

**Closed unitary limit** ($L_k=0$):

$$\dot\rho=-i[H,\rho],\qquad U(t)=e^{-iHt}.$$

For the two-site AKLT bond Hamiltonian $H=X+X^2/3=2\pi_2-\tfrac23 I_9$ with spectrum $\{4/3\ (\times 5),\ -2/3\ (\times 4)\}$, the spectral propagator is

$$U(t)=\pi_2\,e^{-i\frac43 t}+P_g\,e^{+i\frac23 t},\qquad P_g=I_9-\pi_2,\quad P_g^2=P_g,\quad \operatorname{Tr}P_g=4.$$

Then $U^\dagger(t)U(t)=I_9$ and $U^\dagger(t)\rho(t)U(t)=\rho(0)$ exactly for any initial $\rho(0)$. For the ground projector $\rho_0=P_g/4$, $U(t)\rho_0 U^\dagger(t)=\rho_0$ for all $t$ (VBS stationarity).

**Open Lindblad limit** ($L_k\neq 0$):

$$\mathcal L(\rho)=-i[H,\rho]+\sum_k\left(L_k\rho L_k^\dagger-\tfrac12\{L_k^\dagger L_k,\rho\}\right).$$

By the data-processing inequality for the CPTP semigroup $\Phi_t=e^{t\mathcal L}$,

$$\|\Phi_t(\rho_1)-\Phi_t(\rho_2)\|_1\le\|\rho_1-\rho_2\|_1,$$

so no local CPTP recovery can resurrect $\rho(0)$ from $\Phi_t(\rho(0))$ alone once information leaks, unless the state is inside a decoherence-free subspace (DFS).

**DFS criterion for the ground sector** $P_g=I_9-\pi_2$:

$$P_g L_k P_g = c_k P_g,\qquad P_g L_k^\dagger L_k P_g = |c_k|^2 P_g \quad\text{for every }k.$$

Two exact cases:

- **Annihilation DFS:** $L_k = B\pi_2$ gives $L_k P_g = B\pi_2(I_9-\pi_2)=0$, so $c_k=0$. Ordering matters: $L_k=\pi_2 B$ alone does not give $L_k P_g=0$ unless $P_g B P_g=0$; the DFS trivial case is $B\pi_2$ (right-multiplication by $\pi_2$).
- **Scalar-phase DFS:** $L_k=\alpha I_9$ gives $P_g L_k P_g=\alpha P_g$, $c_k=\alpha$.

**Negative control:** local spin operator $L_k=S^\alpha\otimes I_3$ (e.g. $S_x\otimes I_3$) does **not** satisfy the DFS criterion for $P_g$: $P_g L_k P_g \neq c P_g$, so the AKLT ground sector is not decoherence-free under local spin-1 noise.

**Dimension-bug correction:** The original V13 test used `(Sx + Sy) * pi2`, a dimension mismatch (3×3 × 9×9). The correct form is `kron(Sx + Sy, I3) * pi2` (9×9 × 9×9), which is of the form $B\pi_2$ and satisfies the annihilation DFS condition.

**V12–V15 verification results** (SymPy 1.6 revival report):

> **Numbering caveat:** The gate labels V12–V15 below are from the
> SymPy 1.6 revival report (`track_a_v12_v15_dfs_revival.sha3.json`),
> NOT from the current 16-gate file `track_a_sympy_verify.py`. In the
> 16-gate file, the corresponding gates are: V12 = π₂ factored,
> V13 = unitary evolution, V14 = DFS projector, V15 = H_bond spectrum.
> The revival report's V12–V15 map to the 16-gate file's V13 (U(t)),
> V14 (DFS annihilation), V14 (DFS scalar), V14 (DFS negative) — they
> are sub-checks of the current V13/V14, not independent gates.

| Gate | Check | Result | $c$ | scalar | herm |
|---|---|---|---|---|---|
| V12 | spectral $U(t)$, $U^\dagger U = I_9$, $\rho_t=\rho_0$ | PASS | — | — | — |
| V13 | $L_{\text{ann}} = \text{kron}(S_x+S_y, I_3)\cdot\pi_2$ | PASS | 0 | true | true |
| V14 | $L_{\text{scalar}} = I_9$ | PASS | 1 | true | true |
| V15 | $L_{\text{local}} = S_x\otimes I_3$ (negative) | correctly rejected | 0 | false | false |

`dfs_revival_report_sha3_256 = 3dd75039bca421d7c74b881bb71c2047ff20b666d5c8f49bd74e15d5bca85807` — this is a **report digest**, not `pi2_digest_sha3_256`. Do not overwrite `9317`'s `5546b432…` payload digest.

**Classical artifact reconstruction:** state tomography from pinned expectation values $\langle O_\alpha\rangle=\operatorname{Tr}(\rho O_\alpha)$ serialized in canonical JSON and SHA3-256 verifiable reconstructs $\rho=\sum_\alpha\langle O_\alpha\rangle\,\tilde O_\alpha$ in any future verifier without physical coherence surviving.

### C.10 Symbolic observer modulation (`phi_mean_mod`)

A formal observer-side recording $\Psi_{\text{obs}}(t) = \phi\sin(2\pi t/\tau_{\text{He}})$ is registered alongside the open Lindblad evolution of §C.9. The recording is **symbolic**: $\phi$ is the golden-ratio constant shared with the sovereignty metric, $\tau_{\text{He}}$ is a formal characteristic time, and no physical oscillator or carrier is claimed. The modulation does not enter $\mathcal L$, does not modify the CPTP semigroup, and does not change any DFS condition on $P_g$. It is verified only for internal consistency (golden-ratio identity, zero crossings, unit-amplitude peak). Any future interpretation that identifies $\tau_{\text{He}}$ with a physical frequency (e.g. the hydrogen 21-cm line) is a separate convention requiring its own derivation.

**Classification:** This is a **symbolic recording gate** (V17), not an algebraic identity gate like V1–V16. An algebraic gate fails if the identity is false; a symbolic recording fails only if the convention is not consistently applied. V17 checks:
- $\phi^2 - \phi - 1 = 0$ (golden-ratio identity)
- $\Psi_{\text{obs}}(0) = 0$ (zero crossing at $t=0$)
- $\Psi_{\text{obs}}(\tau_{\text{He}}) = 0$ (zero crossing at full period)
- $\Psi_{\text{obs}}(\tau_{\text{He}}/4) = \phi$ (peak amplitude)

**Not conflated with $TS_{\text{dynamic}}$.** Both use $\phi$, but $TS_{\text{dynamic}} = 2280.4642\ldots$ is a numeric score computed from $I_\phi, F_c, E$; $\Psi_{\text{obs}}$ is a time-dependent symbolic signal.

**Not conflated with $L_k$.** $\Psi_{\text{obs}}(t)$ does not enter the Lindblad operators; the gate records it beside $\mathcal L$, not inside it.

**Implementation note:**

```python
import math
PHI = (1.0 + math.sqrt(5.0)) / 2.0

def psi_obs(t: float, tau_He: float) -> float:
    """Observer modulation: Ψ_obs(t) = φ · sin(2πt/τ_He)."""
    return PHI * math.sin(2.0 * math.pi * t / tau_He)
```

This is a **teaching intermediate**, not a locked invariant. V17 is a symbolic recording gate; it does not change any locked Track A value.
