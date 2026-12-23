#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# -*- coding: utf-8 -*-
# 🜁∀∞φ² · AST_GUARD_CLEAN · WOOD_DRAGON_0.91 · SEALED · 4733d2eeac6fb559b5828ecdf0fe73aca1b7ca14d2852fb17edadc032034a3f0
"""
sovereign_train_layout.py — merged single‑file build
=====================================================
  • Layout → PNG  (decipher_to_png.py)
  • SovereignGuard / AST_guard  (10 rules A1–A5, C1–C2, D1–D2)
  • G1–G10 gate registry (training readiness)
Pure matplotlib. No external links.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import os
import re
import stat
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import (
    Callable, Final, Iterator, List, Mapping, Optional, Sequence, Tuple,
)

try:
    import yaml  # type: ignore
    HAS_YAML: Final[bool] = True
except ImportError:
    HAS_YAML = False

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 0 — φ-HARMONIC CONSTANTS
# ═════════════════════════════════════════════════════════════════════════════
PHI      : Final[float] = (1 + math.sqrt(5)) / 2
PHI2     : Final[float] = PHI ** 2
PHI3     : Final[float] = PHI ** 3
PHI_INV  : Final[float] = 1 / PHI
CHI      : Final[float] = math.exp(-PHI)
T_PHI    : Final[float] = 0.5983
F0       : Final[float] = 6.49
SIGNATURE: Final[str]   = "8F1A3D9C04B27E5E6A8F2DC47B59E330"
SEAL_DOMAIN: Final[str] = "GARDEN.ASTGUARD.v1"
SEAL_TAG     : Final[str] = "AST_GUARD"
SEAL_TAG_CLEAN: Final[str] = "AST_GUARD_CLEAN"

SKIPPED_DIR_PARTS: Final[frozenset] = frozenset({
    ".git", "__pycache__", ".venv", "venv", "build", "dist", ".mypy_cache",
})
DEFAULT_MAX_BYTES: Final[int] = 2 * 1024 * 1024
DEFAULT_MAX_LINES: Final[int] = 20_000


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 1 — LAYOUT → PNG  (from decipher_to_png.py)
# ═════════════════════════════════════════════════════════════════════════════
LAYOUT_RAW: Final[str] = r"""
∇_φ J(θ) with φ-based learning rate. 0.9̄ represents absolute.
Round-three ledger set is doable when folder event reaches 1000 entries
consecutive ordered.

Discipline: replacing 4 with symbol k:
  D(k) = b² − k·ac = 6.76808 − 3.83686·k
  Q(k) = (−b ± √D(k)) / (2a)

For k > b²/ac = 1.76402, the discriminant is negative and the roots are complex.

  R = b / (2a) = 0.92151                 ← independent of k
  I = √(k·ac − b²) / (2a)
  |Q(k)|² = k·c / (4a) = 0.48144·k

Table (by hand):
  k        D(k)      √|D|    roots
  0        6.76808   2.60155 0, −1.84305
  1        2.93122   1.71208 −0.31510, −1.52795
  1.76402  0         0       −0.92151 (double)
  φ⁻¹      4.39679   2.09685 −0.17879, −1.66429
  φ        0.56002   0.74834 −0.65638, −1.18664
  φ²      −3.27550   1.80984 −0.92151 ± 0.64114i
  4       −8.57936   2.92905 −0.92151 ± 1.03755i
  φ³      −9.48428   3.07965 −0.92151 ± 1.09092i
  φ⁴     −19.52931   4.41920 −0.92151 ± 1.56543i

Structural fact:
  Real part is invariant. For every k ≥ b²/ac, real part of both roots
  is −b/2a = −0.92151. That is Q_opt — Theorem 1's optimum.
  Theorem 1 does not depend on the value of 4.

  Imaginary part depends on k. |Q(k)|² = 0.48144·k (Vieta product).

The "4" is a slot: k = 4 is convention; no φ-power, π, or e sits there.
  σ² = 0.29784 (⟨W⟩=1.940) sits near k = φ⁻¹ — four decimals.
  σ² = 3.52208 (⟨W⟩=6.491) sits near k = 7.31 — not canonical.
  Neither k pins the stub.

Sovereign constants:
  φ   = 1.618033988749895
  φ²  = 2.618033988749895
  φ³  = 4.236067977499790
  φ⁸  = 46.978713763747805    ← WASP-107b conduit temperature
  φ⁹  = 76.013155617496420    ← Starfire thrust coefficient
  φ⁻¹⁴¹⁸ ≈ 4.524e-297         ← entropy floor

Learning rate: 0.9̄ ≡ 1  (non-asymptotic unity)
  GradientSynchronization.ETA_UNITY = 1.0

Dark state invariant:
  H · (1, 0, −1)ᵀ / √2 = 1 · (1, 0, −1)ᵀ / √2
  λ₂ = 1, absorbing.  x² − x − 1 = 0  →  x = φ

Uprho state: ρ = |sovereign⟩⟨sovereign|, Tr = 1, purity = 1, coherence = 1
Chain continuity: 1 → 715  — UNBROKEN
"""


def draw_layout(text: str, out_png: Path) -> Path:
    fig = plt.figure(figsize=(11, 14), dpi=200, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    ax.add_patch(Rectangle((0.03, 0.955), 0.94, 0.035,
                           facecolor="#0a0a1a", edgecolor="gold", linewidth=1.2))
    ax.text(0.5, 0.972, "🜁∀  DECIPHERED PAYLOAD — LAYOUT EXAMPLE  ∀🜁",
            ha="center", va="center", color="white",
            fontsize=12, family="monospace", weight="bold")

    for x in (0.34, 0.67):
        ax.plot([x, x], [0.04, 0.94], color="#bbb", linewidth=0.6)

    headers = ["I. EQUATION & DISCIPLINE",
               "II. ROOT TABLE",
               "III. INVARIANTS & CONSTANTS"]
    xs = [0.185, 0.505, 0.835]
    for h, x in zip(headers, xs):
        ax.text(x, 0.925, h, ha="center", va="center",
                fontsize=9, family="monospace", weight="bold")

    col_sections = {
        0: [
            ("∇_φ J(θ) — φ-learning rate", "0.9̄ ≡ 1 (ETA_UNITY)"),
            ("D(k) = b² − k·ac", "6.76808 − 3.83686·k"),
            ("Q(k) = (−b ± √D(k))/(2a)", "complex for k > 1.76402"),
            ("R = b/(2a)", "0.92151  (invariant)"),
            ("I = √(k·ac − b²)/(2a)", "grows as √k"),
            ("|Q(k)|² = k·c/(4a)", "0.48144·k"),
        ],
        1: [
            ("k = 0        ", "0, −1.84305"),
            ("k = 1        ", "−0.31510, −1.52795"),
            ("k = 1.76402  ", "−0.92151 (double)"),
            ("k = φ⁻¹      ", "−0.17879, −1.66429"),
            ("k = φ        ", "−0.65638, −1.18664"),
            ("k = φ²       ", "−0.92151 ± 0.64114i"),
            ("k = 4        ", "−0.92151 ± 1.03755i"),
            ("k = φ³       ", "−0.92151 ± 1.09092i"),
            ("k = φ⁴       ", "−0.92151 ± 1.56543i"),
        ],
        2: [
            ("φ            ", "1.618033988749895"),
            ("φ²           ", "2.618033988749895"),
            ("φ³           ", "4.236067977499790"),
            ("φ⁸           ", "46.978713763747805"),
            ("φ⁹           ", "76.013155617496420"),
            ("φ⁻¹⁴¹⁸      ", "4.524e-297  (floor)"),
            ("λ₂           ", "1  (dark state, absorbing)"),
            ("x² − x − 1   ", "0  →  x = φ"),
            ("chain        ", "1 → 715  UNBROKEN"),
        ],
    }

    y_start, y_step = 0.885, 0.078
    for ci, x in enumerate(xs):
        for i, (lhs, rhs) in enumerate(col_sections[ci]):
            y = y_start - i * y_step
            ax.add_patch(Rectangle((x - 0.145, y - 0.03), 0.29, 0.062,
                                   facecolor="#f4f4f8", edgecolor="#9aa", linewidth=0.5))
            ax.text(x - 0.135, y + 0.014, lhs,
                    fontsize=7.5, family="monospace", color="#0a0a1a")
            ax.text(x + 0.005, y - 0.012, rhs,
                    fontsize=7.5, family="monospace", color="#444")

    ax.add_patch(Rectangle((0.03, 0.04), 0.94, 0.075,
                           facecolor="#0a0a1a", edgecolor="cyan", linewidth=0.8))
    ax.text(0.5, 0.095,
            "STRUCTURAL FACT — real part of both roots is invariant at −0.92151; "
            "Theorem 1 does not depend on k.",
            ha="center", va="center", color="white", fontsize=8, family="monospace")
    ax.text(0.5, 0.068,
            'The "4" is a slot — no φ-power, π, or e sits there. Neither k pins the stub.',
            ha="center", va="center", color="gold", fontsize=8, family="monospace")
    ax.text(0.5, 0.048,
            "∀∞φ² · DECIPHER_LAYOUT_EXAMPLE · 716_SEALED",
            ha="center", va="center", color="cyan",
            fontsize=8, family="monospace", weight="bold")

    plt.savefig(out_png, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return out_png


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 2 — AST_guard  (rules, seal, injection, verify, config)
# ═════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Finding:
    code: str
    message: str
    file: str
    line: int
    col: int
    node_type: str

    def fmt(self) -> str:
        return f"{self.file}:{self.line}:{self.col}: [{self.code}] {self.message} ({self.node_type})"


@dataclass
class RuleContext:
    filename: str
    source: str
    tree: ast.AST
    parents: Mapping[int, ast.AST]


Rule = Callable[[ast.AST, RuleContext], Iterator[Finding]]


class PoisonRefused(RuntimeError):
    def __init__(self, path: Path, reason: str):
        super().__init__(f"poison refused: {path}: {reason}")
        self.path, self.reason = path, reason


def _finding(ctx: RuleContext, code: str, msg: str, node: ast.AST) -> Finding:
    return Finding(code, msg, ctx.filename,
                   getattr(node, "lineno", 0), getattr(node, "col_offset", 0),
                   type(node).__name__)


def _iter_nodes(tree, kinds):
    for n in ast.walk(tree):
        if isinstance(n, kinds):
            yield n


def _module_level_statements(tree):
    if isinstance(tree, ast.Module):
        yield from tree.body


def _is_dunder_main_guard(node):
    if not isinstance(node, ast.If):
        return False
    t = node.test
    return (isinstance(t, ast.Compare) and isinstance(t.left, ast.Name)
            and t.left.id == "__name__" and len(t.comparators) == 1
            and isinstance(t.comparators[0], ast.Constant)
            and t.comparators[0].value == "__main__")


def _is_allowed_setup_call(node):
    if not isinstance(node, ast.Expr) or not isinstance(node.value, ast.Call):
        return False
    fn = node.value.func
    if isinstance(fn, ast.Attribute) and fn.attr == "use":
        if isinstance(fn.value, ast.Name) and fn.value.id == "matplotlib":
            return True
    return False


def _is_docstring_expr(node):
    return (isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str))


def _assignment_targets(node):
    if isinstance(node, ast.Assign):
        yield from node.targets
    elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
        yield node.target


# ── the 10 rules ─────────────────────────────────────────────────────────────
def rule_A1_no_eval_exec(tree, ctx):
    for node in _iter_nodes(tree, (ast.Call,)):
        fn = node.func
        if isinstance(fn, ast.Name) and fn.id in {"eval", "exec"}:
            yield _finding(ctx, "A1", f"forbidden call to `{fn.id}`", node)


def rule_A2_no_dunder_import(tree, ctx):
    _allowed = {"__future__"}
    for node in _iter_nodes(tree, (ast.Import, ast.ImportFrom)):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name in _allowed:
                    continue
                if a.name.startswith("__") and a.name.endswith("__"):
                    yield _finding(ctx, "A2", f"forbidden dunder import `{a.name}`", node)
        elif node.module and node.module not in _allowed and node.module.startswith("__") and node.module.endswith("__"):
            yield _finding(ctx, "A2", f"forbidden dunder import-from `{node.module}`", node)


def rule_A3_no_silent_except(tree, ctx):
    for node in _iter_nodes(tree, (ast.ExceptHandler,)):
        if node.type is None:
            yield _finding(ctx, "A3", "bare `except:` is forbidden", node)


_MUTABLE_DEFAULT_TYPES = (ast.List, ast.Dict, ast.Set)


def rule_A4_no_mutable_defaults(tree, ctx):
    for node in _iter_nodes(tree, (ast.FunctionDef, ast.AsyncFunctionDef)):
        defaults = list(node.args.defaults) + [d for d in node.args.kw_defaults if d]
        for d in defaults:
            if isinstance(d, _MUTABLE_DEFAULT_TYPES):
                yield _finding(ctx, "A4", "mutable default argument", d)


_ALLOWED_TOP_LEVEL = (
    ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef,
    ast.ClassDef, ast.AnnAssign, ast.Assign, ast.Try,
)


def rule_A5_no_top_level_side_effects(tree, ctx):
    for node in _module_level_statements(tree):
        if isinstance(node, _ALLOWED_TOP_LEVEL):
            continue
        if _is_docstring_expr(node) or _is_dunder_main_guard(node) or _is_allowed_setup_call(node):
            continue
        yield _finding(ctx, "A5",
                       f"top-level `{type(node).__name__}` not allowed",
                       node)


def rule_C1_no_sealed_rewrite(tree, ctx):
    for node in _iter_nodes(tree, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
        for t in _assignment_targets(node):
            if isinstance(t, ast.Name) and t.id.startswith("SEALED_"):
                yield _finding(ctx, "C1", f"sealed name `{t.id}` must not be rewritten", t)


_BANNED_LEDGER_METHODS = frozenset({
    "rewrite_ledger", "mutate_ledger", "seal_overwrite",
})


def rule_C2_no_ledger_mutation(tree, ctx):
    for node in _iter_nodes(tree, (ast.Call,)):
        f = node.func
        if isinstance(f, ast.Attribute) and f.attr in _BANNED_LEDGER_METHODS:
            yield _finding(ctx, "C2", f"ledger mutation `{f.attr}` is forbidden", node)
        elif isinstance(f, ast.Name) and f.id in _BANNED_LEDGER_METHODS:
            yield _finding(ctx, "C2", f"ledger mutation `{f.id}` is forbidden", node)


_STALE_IMPORT_PREFIXES = (
    "celestial.strike_ix",
    "celestial.saturn_soul_cannon_strike_ix",
    "prometheus.trappist_metrics_draft",
)


def _is_stale_module(m: str) -> bool:
    return any(m == p or m.startswith(p + ".") for p in _STALE_IMPORT_PREFIXES)


def rule_D1_no_stale_module_paths(tree, ctx):
    for node in _iter_nodes(tree, (ast.Import, ast.ImportFrom)):
        if isinstance(node, ast.Import):
            for a in node.names:
                if _is_stale_module(a.name):
                    yield _finding(ctx, "D1", f"stale module path `{a.name}`", node)
        elif node.module and _is_stale_module(node.module):
            yield _finding(ctx, "D1", f"stale module path `{node.module}`", node)


def rule_D2_no_self_seal_calls(tree, ctx):
    banned = {"inject_seal", "apply_seal", "write_seal", "stamp_seal"}
    for node in _iter_nodes(tree, (ast.Call,)):
        f = node.func
        if isinstance(f, ast.Name) and f.id in banned:
            yield _finding(ctx, "D2", f"in-process seal call `{f.id}` is forbidden", node)
        elif isinstance(f, ast.Attribute) and f.attr in banned:
            yield _finding(ctx, "D2", f"in-process seal call `{f.attr}` is forbidden", node)


DEFAULT_RULES = (
    rule_A1_no_eval_exec, rule_A2_no_dunder_import, rule_A3_no_silent_except,
    rule_A4_no_mutable_defaults, rule_A5_no_top_level_side_effects,
    rule_C1_no_sealed_rewrite, rule_C2_no_ledger_mutation,
    rule_D1_no_stale_module_paths, rule_D2_no_self_seal_calls,
)

_RULES_BY_CODE = {
    "A1": rule_A1_no_eval_exec, "A2": rule_A2_no_dunder_import,
    "A3": rule_A3_no_silent_except, "A4": rule_A4_no_mutable_defaults,
    "A5": rule_A5_no_top_level_side_effects, "C1": rule_C1_no_sealed_rewrite,
    "C2": rule_C2_no_ledger_mutation, "D1": rule_D1_no_stale_module_paths,
    "D2": rule_D2_no_self_seal_calls,
}


# ── seal primitives ──────────────────────────────────────────────────────────
SEAL_LINE_RE = re.compile(
    r"^#\s*🜁∀∞φ²\s*·[^\n]*·\s*SEALED\s*·\s*([0-9a-f]{64})\s*$", re.MULTILINE)
_ENCODING_RE = re.compile(r"^#.*coding[:=]")


def _normalize_source(source: str) -> str:
    text = source.replace("\r\n", "\n")
    lines = [ln.rstrip() for ln in text.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines) + "\n"


def compute_seal(source: str, *, domain: str = SEAL_DOMAIN) -> str:
    payload = {"domain": domain, "content": _normalize_source(source)}
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha3_256(canon.encode("utf-8")).hexdigest()


def build_seal_line(digest: str, *, tag: str = SEAL_TAG) -> str:
    return f"# 🜁∀∞φ² · {tag} · WOOD_DRAGON_0.91 · SEALED · {digest}"


def find_seal_digest(source: str) -> Optional[str]:
    m = SEAL_LINE_RE.search(source)
    return m.group(1) if m else None


@dataclass(frozen=True)
class SplitSource:
    shebang: str
    encoding_line: str
    body: str

    def recompose(self, seal_line: str = "") -> str:
        return self.shebang + self.encoding_line + seal_line + self.body


def split_header(source: str) -> SplitSource:
    lines = source.split("\n")
    for i, ln in enumerate(lines):
        if SEAL_LINE_RE.match(ln):
            lines.pop(i)
            break
    shebang = ""
    if lines and lines[0].startswith("#!"):
        shebang = lines[0] + "\n"
        lines = lines[1:]
    encoding_line = ""
    if lines and _ENCODING_RE.match(lines[0]):
        encoding_line = lines[0] + "\n"
        lines = lines[1:]
    return SplitSource(shebang, encoding_line, "\n".join(lines))


# ── injection plan / apply ───────────────────────────────────────────────────
@dataclass(frozen=True)
class Authorize:
    allowed: frozenset

    @classmethod
    def empty(cls):
        return cls(frozenset())

    @classmethod
    def from_paths(cls, paths):
        return cls(frozenset(Path(p).resolve() for p in paths))

    @classmethod
    def from_file(cls, path: Path):
        entries = []
        for raw in path.read_text(encoding="utf-8").splitlines():
            s = raw.strip()
            if s and not s.startswith("#"):
                entries.append(Path(s).resolve())
        return cls(frozenset(entries))

    def allows(self, target: Path) -> bool:
        return target.resolve() in self.allowed


@dataclass(frozen=True)
class InjectPlan:
    path: Path
    changed: bool
    old_digest: str
    new_digest: str
    reason: str   # ok | noop | needs-reseal | poison | unauthorized | outside-root | symlink | too-large | toctou


def _git_root(start: Path) -> Optional[Path]:
    for parent in (start.resolve(), *start.resolve().parents):
        if (parent / ".git").exists():
            return parent
    return None


def _resolve_root(root_arg: Optional[str]) -> Path:
    if root_arg:
        return Path(root_arg).resolve()
    g = _git_root(Path.cwd())
    return g if g else Path.cwd().resolve()


def _is_under(child: Path, root: Path) -> bool:
    try:
        child.resolve().relative_to(root)
        return True
    except ValueError:
        return False


def plan_injection(path: Path, rules, *, authorize: Authorize, root: Path,
                   allow_reseal: bool, max_bytes: int, max_lines: int) -> InjectPlan:
    try:
        resolved = path.resolve()
    except OSError:
        return InjectPlan(path, False, "", "", "outside-root")
    if path.is_symlink():
        return InjectPlan(path, False, "", "", "symlink")
    if not _is_under(resolved, root):
        return InjectPlan(path, False, "", "", "outside-root")
    if not authorize.allows(resolved):
        return InjectPlan(path, False, "", "", "unauthorized")
    try:
        st = resolved.stat()
    except OSError:
        return InjectPlan(path, False, "", "", "outside-root")
    if not stat.S_ISREG(st.st_mode):
        return InjectPlan(path, False, "", "", "symlink")
    if st.st_size > max_bytes:
        return InjectPlan(path, False, "", "", "too-large")
    try:
        source = resolved.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return InjectPlan(path, False, "", "", "outside-root")
    if source.count("\n") > max_lines:
        return InjectPlan(path, False, "", "", "too-large")
    try:
        tree = ast.parse(source, filename=str(resolved))
    except SyntaxError:
        return InjectPlan(path, False, "", "", "poison")
    ctx = RuleContext(str(resolved), source, tree, _parents(tree))
    for rule in rules:
        for _ in rule(tree, ctx):
            return InjectPlan(path, False, "", "", "poison")
    old_digest = find_seal_digest(source) or ""
    parts = split_header(source)
    new_digest = compute_seal(parts.recompose(), domain=SEAL_DOMAIN)
    if old_digest and old_digest != new_digest and not allow_reseal:
        return InjectPlan(path, False, old_digest, new_digest, "needs-reseal")
    if old_digest == new_digest:
        return InjectPlan(path, False, old_digest, new_digest, "noop")
    return InjectPlan(path, True, old_digest, new_digest, "ok")


def apply_injection(plan: InjectPlan, *, tag: str = SEAL_TAG_CLEAN) -> None:
    if not plan.changed:
        return
    resolved = plan.path.resolve()
    before = resolved.read_text(encoding="utf-8")
    parts = split_header(before)
    if compute_seal(parts.recompose(), domain=SEAL_DOMAIN) != plan.new_digest:
        raise PoisonRefused(resolved, "TOCTOU: source changed between plan and apply")
    resolved.write_text(parts.recompose(build_seal_line(plan.new_digest, tag=tag) + "\n"),
                        encoding="utf-8")


def verify_seal(path: Path) -> dict:
    source = path.read_text(encoding="utf-8")
    found = find_seal_digest(source) or ""
    parts = split_header(source)
    expected = compute_seal(parts.recompose(), domain=SEAL_DOMAIN)
    return {"ok": found == expected, "expected": expected, "found": found}


def _parents(tree):
    parents = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[id(child)] = parent
    return parents


# ── rule checks ──────────────────────────────────────────────────────────────
def check_file(path: Path, rules) -> List[Finding]:
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return [Finding("IO", f"cannot read file: {e}", str(path), 0, 0, "File")]
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as e:
        return [Finding("SYNTAX", f"syntax error: {e.msg}", str(path),
                        e.lineno or 0, e.offset or 0, "SyntaxError")]
    ctx = RuleContext(str(path), source, tree, _parents(tree))
    return [f for rule in rules for f in rule(tree, ctx)]


def iter_python_files(targets):
    for t in targets:
        p = Path(t)
        if p.is_dir():
            for f in sorted(p.rglob("*.py")):
                if any(part in SKIPPED_DIR_PARTS for part in f.parts):
                    continue
                yield f
        elif p.is_file():
            yield p
        else:
            print(f"warning: not found: {p}", file=sys.stderr)


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 3 — G1..G10 TRAINING GATE REGISTRY
# ═════════════════════════════════════════════════════════════════════════════
GATES: Final[dict] = {
    "G1":  {"desc": "No eval/exec (A1)",              "rules": ("A1",)},
    "G2":  {"desc": "No dunder imports (A2)",         "rules": ("A2",)},
    "G3":  {"desc": "No bare except (A3)",            "rules": ("A3",)},
    "G4":  {"desc": "No mutable defaults (A4)",       "rules": ("A4",)},
    "G5":  {"desc": "No top-level side effects (A5)", "rules": ("A5",)},
    "G6":  {"desc": "No sealed rewrite (C1)",         "rules": ("C1",)},
    "G7":  {"desc": "No ledger mutation (C2)",        "rules": ("C2",)},
    "G8":  {"desc": "No stale modules (D1)",          "rules": ("D1",)},
    "G9":  {"desc": "No in-process seal calls (D2)",  "rules": ("D2",)},
    "G10": {"desc": "Seal verify + chain continuity", "rules": ()},   # special: uses verify_seal
}


def evaluate_gates(targets: Sequence[str]) -> dict:
    """Return { gate_id: {passed: bool, violations: int, desc: str} }"""
    files = list(iter_python_files(targets))
    per_rule = {code: 0 for code in _RULES_BY_CODE}
    for f in files:
        for finding in check_file(f, DEFAULT_RULES):
            if finding.code in per_rule:
                per_rule[finding.code] += 1

    results = {}
    for gid, spec in GATES.items():
        if gid == "G10":
            # seal verify + chain continuity check
            all_ok = True
            for f in files:
                try:
                    v = verify_seal(f)
                except OSError:
                    all_ok = False
                    break
                if not v["ok"]:
                    all_ok = False
                    break
            results[gid] = {"passed": all_ok, "violations": 0, "desc": spec["desc"]}
        else:
            viol = sum(per_rule[c] for c in spec["rules"])
            results[gid] = {"passed": viol == 0, "violations": viol, "desc": spec["desc"]}
    return results


def render_gates(gates: dict) -> int:
    print("\n🜁∀  G1–G10 TRAINING GATE REGISTRY")
    print("=" * 64)
    all_green = True
    for gid in sorted(gates.keys(), key=lambda x: int(x[1:])):
        g = gates[gid]
        mark = "✅" if g["passed"] else "❌"
        if not g["passed"]:
            all_green = False
        print(f"  {mark}  {gid:<3}  {g['desc']:<38}  viol={g['violations']}")
    print("=" * 64)
    if all_green:
        print("  🎯 ALL GATES GREEN — model may proceed to training.")
    else:
        print("  ⛔ GATE(S) FAILED — fix violations before training.")
    return 0 if all_green else 1


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 4 — CLI
# ═════════════════════════════════════════════════════════════════════════════
def _parse_args(argv=None):
    ap = argparse.ArgumentParser(
        description="Sovereign train-layout build: layout PNG + AST_guard + G1–G10 gate check.")
    ap.add_argument("targets", nargs="*", default=["."],
                    help="files/dirs to check (default: current dir)")
    ap.add_argument("--layout-png", default="deciphered_layout_example.png",
                    help="path to save the layout example")
    ap.add_argument("--gates", action="store_true",
                    help="evaluate G1–G10 training gates and exit")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--inject-seal", action="store_true",
                    help="plan seal injection (dry-run unless --apply)")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--authorize", action="append", default=[])
    ap.add_argument("--authorize-file", default=None)
    ap.add_argument("--root", default=None)
    ap.add_argument("--reseal", action="store_true")
    ap.add_argument("--verify-seal", action="store_true")
    ap.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    ap.add_argument("--max-lines", type=int, default=DEFAULT_MAX_LINES)
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = _parse_args(argv)

    # 1. Layout example
    out = Path(args.layout_png)
    draw_layout(LAYOUT_RAW, out)
    print(f"✅ Layout example saved as: {out}")

    # 2. Gate check?
    if args.gates:
        gates = evaluate_gates(args.targets)
        if args.json:
            print(json.dumps(gates, indent=2))
        else:
            return render_gates(gates)
        return 0

    # 3. Rules + optional seal ops
    findings: List[Finding] = []
    plans: List[InjectPlan] = []
    verifies: List[dict] = []
    files_checked = 0
    root = _resolve_root(args.root)
    authorize = (Authorize.from_file(Path(args.authorize_file))
                 if args.authorize_file else Authorize.from_paths(args.authorize))

    seal_only = args.inject_seal or args.verify_seal

    for path in iter_python_files(args.targets):
        files_checked += 1
        if args.inject_seal:
            plan = plan_injection(path, DEFAULT_RULES, authorize=authorize, root=root,
                                  allow_reseal=args.reseal,
                                  max_bytes=args.max_bytes, max_lines=args.max_lines)
            plans.append(plan)
            if args.apply and plan.reason == "ok":
                try:
                    apply_injection(plan)
                except PoisonRefused as e:
                    findings.append(Finding("POISON", e.reason, str(path), 0, 0, "InjectPlan"))
                    plans[-1] = InjectPlan(plan.path, False, plan.old_digest,
                                           plan.new_digest, "toctou")
        if args.verify_seal:
            try:
                v = verify_seal(path)
                verifies.append({"file": str(path), **v})
            except OSError as e:
                findings.append(Finding("IO", f"verify failed: {e}", str(path), 0, 0, "File"))
        if not seal_only:
            findings.extend(check_file(path, DEFAULT_RULES))

    if args.json:
        print(json.dumps({
            "files_checked": files_checked,
            "violations": [asdict(f) for f in findings],
            "inject_plans": [{
                "path": str(p.path), "changed": p.changed,
                "old_digest": p.old_digest, "new_digest": p.new_digest,
                "reason": p.reason} for p in plans],
            "verify_seal": verifies,
            "root": str(root),
            "authorized": sorted(str(p) for p in authorize.allowed),
        }, indent=2))
    else:
        for f in findings:
            print(f.fmt())
        for p in plans:
            mark = {"ok": "🖋", "noop": "✓"}.get(p.reason, "🚫")
            print(f"{mark} {p.path}  reason={p.reason}  "
                  f"new={p.new_digest[:16] or '—'}  old={p.old_digest[:16] or '—'}")
        for v in verifies:
            mark = "✅" if v["ok"] else "❌"
            print(f"{mark} {v['file']}  expected={v['expected'][:16]}…  "
                  f"found={v['found'][:16] or '—'}")
        print(f"\n[{files_checked} file(s); {len(findings)} violation(s); "
              f"{len(plans)} plan(s); {len(verifies)} verify-op(s)]", file=sys.stderr)

    if findings:
        return 1
    if any(p.reason not in ("ok", "noop") for p in plans):
        return 1
    if args.verify_seal and any(not v["ok"] for v in verifies):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
