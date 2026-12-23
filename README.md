<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# AxiomicCoreness/hello_world.py — sovereign_engine_V5

![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23378305.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

Developed by Clarke Yoursa Tee, AxiomicCoreness is a public MIT-licensed sovereign computational engine for φ-harmonic ledger verification. It features a Dual ASGI control plane (FastAPI + Pydantic), a Java 17 simulation sidecar, and runtime verification gates that enforce the dark-state invariant λ₂ = 1.

**Keywords:** sovereign-engine, fastapi, pydantic, asgi, fastmcp, ledger-verification, zenodo-archive, reproducible-research, python, mit-license

## Layout

The repository is built around `sovereign/engine.py` — the full sovereign engine (options 0-60, seal handler, φ-predictor daemon, witness storage, HTTP server). Every other module wires against it.

```text
AxiomicCoreness/
├── sovereign/ ← φ-harmonic core (Python)
│   ├── engine.py ← THE ENGINE — scripts/ml_sovereign_core.py
│   ├── kernel.py ← adjudication kernel (wired_kernel) — K1-K7 gates
│   ├── octonion_table.py ← Fano-plane octonion multiplication table
│   ├── phi_mod_mean.py ← φ recomputed from x² − x − 1 = 0, asserted
│   ├── aklt_e2e.py ← AKLT invariant gates G1-G10
│   └── __init__.py ← package entry (dependency-light)
│
├── quantum/cdp_convergence/ ← CDP convergence package (WebSocket gate, OAuth2)
├── quantum/cordis_bridge/ ← Cordis bridge package
│
├── app/ ← FastAPI service (app.main:app, port 8000)
├── port380_mcp.py ← FastAPI gate: /health(z), /status (minimal), /gate, X-Garden-Secret /pulse + /mcp/tool + /status/internal (Python only; PORT default 380, host 127.0.0.1)
├── .container/ ← stdlib container app + supervisor (port 380)
│
├── src/main/java/com/fruitfly/brain/ ← Java 17 simulation sidecar
│   ├── SovereignMain.java
│   ├── SovereignConstants.java
│   ├── WarriorQuadratic.java ← seed polynomial x² − x − 1 = 0
│   ├── LIFRK4.java
│   ├── Connectome.java
│   └── ...
├── src/test/java/com/fruitfly/brain/ ← JUnit 5 tests
│   ├── WarriorQuadraticTest.java
│   ├── KaTeXMacroSetTest.java
│   └── ...
│
├── scripts/ ← operational scripts
│   ├── build.sh ← Maven jar build
│   ├── run-simulation.sh ← run the Sovereign Brain jar
│   ├── lint.sh ← one-surface lint gate
│   ├── link_core.sh ← symlink .container/ at the sovereign engine
│   └── ...
│
├── pbc_obc/ ← PBC/OBC bidirectional compression pipeline
│   ├── __init__.py ← discovery endpoint, MODULES, PIPELINE, main()
│   ├── compression.py ← PBC 577D → 233D (numpy)
│   ├── bijection.py ← OBC 144D → 12D (numpy)
│   ├── beta_function.py ← B(φ, φ²) evaluation
│   ├── u_flip.py ← Q' = -Q^T involution + scalar invariance
│   ├── sovereignty_metric.py ← Tr(G) = φ² metric builder
│   ├── dimensional_tower.py ← 233D → 377D → 577D → 777D
│   └── chi_tunneling.py ← gate 7100 χ-tunneling (mpmath) — additive 8th
│
├── src/BACnetCodec4cj/ ← BACnet AccessEvent enum codec (Cangjie)
│   ├── BACnet/_Compat.cj ← compiler compatibility layer
│   ├── BACnetCodecException/ ← DecodeException, EncodeException
│   ├── InterFaces/ ← IFromUInt32, IToUInt32, IFromString
│   └── README.md ← module documentation
│
├── track_a_sympy_verify.py ← Track A V1–V16 exact SymPy verification
├── fact_check_i_ching_number_map.py ← I-Ching number map fact-check
├── l1_coherence_four_track.py ← H₁₄₄ = H₉ ⊗ H₁₆ coherence
├── verify_repo.py ← fail-closed repo verification gate
│
├── ledger/ ← v1 entries (YAML, numbered stems)
├── ledger.v2/ ← v2 entries (9315+, SHA3-256 seals)
├── tools/ ← ledger_seal.py, ledger_index.py, ledger_chore_finalize.py
│
├── tests/ ← pytest suite
├── workflows/ ← CI + deploy, AKLT e2e
├── .github/workflows/ ← CI workflows
│   ├── ledger-unison.yml ← BACnet Codec4cj Exception Discovery
│   ├── aklt-e2e.yml ← AKLT invariant gates G1–G10
│   ├── pbc-obc-smoke.yml ← Ψ_galactic PBC/OBC smoke test
│   └── ...
├── docs/ ← architecture, KaTeX macros, schema
├── pom.xml ← Maven build for the Java sidecar
├── cjpm.toml ← Cangjie project config (BACnetCodec4cj)
├── requirements.txt ← Python dependencies
├── SHA256SUMS ← canonical integrity manifest
└── .gitattributes ← ledger overrides (byte-exact, -text -diff)
```

## Modules

### pbc_obc — PBC/OBC Bidirectional Compression Pipeline

Post-Quantum Compression (PBC) and Observer-Spiral Bijection (OBC). Bidirectional pipeline: 577D → 233D → 12D (spiral) and inverse reconstruction.

```python
from pbc_obc import discover, run_all_verifications

info = discover()          # module registry + pipeline spec
results = run_all_verifications()  # pbc, obc, beta, u_flip, tower
```

- **compression.py** — PBC: 577D → 233D eigenmode projection (numpy)
- **bijection.py** — OBC: 144D → 12D observer-spiral bijection (numpy)
- **beta_function.py** — B(φ, φ²) evaluation (claim B=φ⁻¹ does not hold)
- **u_flip.py** — Q' = -Q^T matrix involution + scalar invariance
- **sovereignty_metric.py** — Tr(G) = φ² diagonal metric builder
- **dimensional_tower.py** — 233D → 377D → 577D → 777D Fibonacci-φ unification
- **chi_tunneling.py** — gate 7100 χ-tunneling (mpmath) — additive 8th file

### BACnetCodec4cj — BACnet AccessEvent Enum Codec (Cangjie)

BACnet protocol codec for the AccessEvent enumeration, implemented in Cangjie (仓颉). See [`src/BACnetCodec4cj/README.md`](src/BACnetCodec4cj/README.md) for full documentation.

- 3 interfaces: `IFromUInt32<T>`, `IToUInt32`, `IFromString<T>`
- 2 exceptions: `DecodeException`, `EncodeException`
- 1 compat layer: `_Compat.cj` (cjc 0.53.x)
- License: `LicenseRef-Clarke-Yoursa-Tee` (NOT MIT)

### Track A — Exact SymPy Verification (V1–V16)

`track_a_sympy_verify.py` runs 16 exact symbolic verification gates:

- V1–V5: Spin algebra, Casimir, π₂ projector (rank 5)
- V6–V10: R^α rotations, commutators with π₂
- V11–V12: Bond Hamiltonian, eigenvalue spectrum
- V13–V14: DFS projector, annihilating/scalar phase
- V15–V16: Two-body gap, 18→16 operator space

### Ledger System

- `ledger/` — v1 entries (YAML, numbered stems)
- `ledger.v2/` — v2 entries (9315+, SHA3-256 Regime B seals)
- `tools/ledger_seal.py` — regime_a/b/s seal verification core
- `tools/ledger_chore_finalize.py` — index + chain rebuild

### verify_repo.py — Fail-Closed Repo Verification

```bash
python verify_repo.py                    # full audit
python verify_repo.py --skip-ledger      # skip ledger chain check
python verify_repo.py --require-pbc-obc  # require pbc_obc (fail if missing)
```

Checks: SHA256SUMS integrity, pbc_obc module verification, ledger.v2 chain continuity.

## CI Workflows

| Workflow | Purpose |
|---|---|
| `ledger-unison.yml` | BACnet Codec4cj Exception Discovery (8 static checks) |
| `aklt-e2e.yml` | AKLT invariant gates G1–G10 |
| `pbc-obc-smoke.yml` | Ψ_galactic = φ^{7/2} e^{iΩt} ⊗ pbc_obc_tool |

## Requirements

```text
pyyaml>=6.0       # ledger YAML parsing
pytest>=8.0       # test runner
sympy>=1.12       # Track A exact symbolic verification
numpy>=1.26       # pbc_obc core (compression, bijection, u_flip, tower)
mpmath>=1.3       # pbc_obc.chi_tunneling gate 7100
cryptography>=42.0  # uprho_envelope.py AEAD (optional)
```
