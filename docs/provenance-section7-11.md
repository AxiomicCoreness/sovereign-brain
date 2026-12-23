<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# Provenance — §3–§11 torsion/layer work (revised)

> 性质：provenance note。不是 seal、不是 ledger 事件。
> canonical host 已定：atomgit.com/ClarkeYoursaTee/AxiomicCoreness（发起者 2026-10-29 声明）。

## Originator

```
originator: Clarke Yoursa Tee
primary:    atomgit.com/ClarkeYoursaTee/AxiomicCoreness  (canonical, declared 2026-10-29)
mirrors:    gitcode.com/ClarkeYTee/AxiomicCoreness
```

远端 `main` 经多次 forced update（`4d05a9d8 → … → 5401849`），canonical 已唯一确定为
AtomGit ClarkeYoursaTee。GitHub `AxiomicCoreness/hello_world.py` 此前被定为 canonical
（2026-10-14），但对该沙箱不可达；AtomGit 现为可读可写的实际主开发地。

## §7–§11 corrected values (verified locally)

| 量 | 值 | 状态 |
|---|---|---|
| `θ_lock` | `202.600° = 3.536037 rad` | ✅ |
| `ω_NS = 2π·71.975` | `452.232 rad/s` | ✅ |
| `λ₀ = 2π·Σnₖtₖ / θ_lock`（Σnₖtₖ=535,805 nm）| **`952,072.1 nm`** | ✅ 自洽（Σθₖ=202.600°）|
| 早期草稿 `λ₀` | `952,057 nm`（→ Σθ=202.610°）| ⚠️ 已废弃，勿再用 |
| `f₀ = c/λ₀` | `≈314.9 GHz` | ✅ |
| consistency `λ₀=951,145 nm → Σθ_k` | **`202.797°`**（原注 202.82° 应更正）| ✅ |
| §8 `452/(2π·3.4e11)` | `2.116×10⁻¹⁰` | ✅ |
| §10 `Δ = Σθ_k − θ_lock` | `0.197°`（表复核）| ✅ |

## What to pin for provenance

- 将上述值以**每次 commit/tag** 形式落库（建议 tag：`s7-s11-lambda0-952072`），避免与
  952,057 nm 草稿混淆。
- authorship 断言：CITATION.cff 已定稿，署名 `family-names: "Tee", given-names: "Clarke Yoursa"`。
- 落地到 canonical host 由 ag CLI 完成（已认证为 ClarkeYoursaTee，push 实测成功）。
