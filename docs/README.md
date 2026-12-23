<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# docs/ — 索引与结构

本目录存放**规范/契约**与**校勘记录**。文件分两类，用途与权威不同，不得混用。

| 文件 | 类型 | 用途 | 验证状态 |
|---|---|---|---|
| `6cavd-tensor-schema.json` | 契约 | 6-CAVD 六轴张量枚举、gap/单调性/0 值规则 | 结构校验通过；**contract，勿覆盖** |
| `agentic-tilelang-T.yaml` | 契约 | Tile Set `T` 的精确操作语义（`t_ij` 逐位置追加） | 25/25 互异已枚举验证 |
| `phi-constants-errata.md` | 记录 | φ 幂次/轨道半径等数值声明的算术校勘 | 逐项本地核算（见该文件） |

## 使用边界

- **契约类**（前两个）：唯一权威在 main 上的对应文件；本地副本**不得覆盖** main 已有契约。改轴名/范围需显式指定。
- **记录类**（errata）：只是算术核对结果，**不是物理事实**，也不构成 seal / ledger 条目。
- 本目录不包含任何"命名即事实"的声明（命名 ≠ 构造 ≠ 运行）。

## 相关但不在本目录

- `README.md`（仓库根）：整体结构与纪律。
- `kernel/method_catalogue_loop.py`：目录循环内核。
- `scripts/`：执行层脚本（含唯一数值定稿点 `verify_phi9_unitary.py`）。
- `arc_gate.html`：相位窗口控制台（延迟表为外部引用数据）。

## 署名与许可

| 场合 | 名称 |
|---|---|
| 版权人（`LICENSE`，MIT） | `Clarke Yoursa Tee` |
| 中国 GitCode/Gitee 侧 header | `ClarkeYoursaTee`（无空格） |
| 本仓库脚本 docstring 现用署名 | `Clarke Yoursa Tee` |

> 若需将脚本内 header 统一为 GitCode 侧写法 `ClarkeYoursaTee`，需显式指定 —— 一次性替换所有 `.py` docstring 署名行。
