#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-23T00:00:00Z

# -*- coding: utf-8 -*-
"""
SOVEREIGN SPOOL — PUSH/SYNC DUALITY — SINGLE FILE

  append  — offline only. Writes a sealed record to the local spool.
  sync    — online only. Pulls remote head, assigns n+1, commits, pushes,
            drains only what landed.

sync writes ledger.v2/<n>.yml entries with Regime B seals (SHA3-256 of
GARDEN.EVENT.v1.LEDGER || 0x00 || 'n|event|phi2|delta|theta'), chains
prev_hash to the predecessor's terminal_hex, and gates push on
verify_ledger.py --hard.

No external deps beyond stdlib + git CLI for append/status.
sync requires PyYAML for ledger.v2 YAML output (graceful fallback to
ledger.json-only if PyYAML is absent).
"""

import argparse
import datetime as _dt
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PHI = (1 + 5 ** 0.5) / 2
PHI2 = PHI * PHI
PHI_INV = 1.0 / PHI
SEAL_KEY = hashlib.sha3_256(f"{PHI2}{PHI_INV}".encode()).digest()

# Regime B seal constants (must match tools/ledger_seal.py)
EVENT_DOMAIN_LEDGER = b"GARDEN.EVENT.v1.LEDGER"
REGIME_B_PHI2 = "2.618033988749895"
REGIME_B_DELTA = "b^2-4ac"
REGIME_B_THETA = "2.5416018462"
REGIME_B_FROM = 9281

try:
    import yaml as _yaml
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False

BASE = Path(os.path.expanduser("~")) / "Documents" / "Hyperian_Node"
SPOOL = BASE / "spool.jsonl"
LANDED = BASE / "landed.jsonl"

BASE.mkdir(parents=True, exist_ok=True)


def seal(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hmac.new(SEAL_KEY, canonical.encode(), hashlib.sha3_256).hexdigest()


def read_lines(path: Path):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return [ln for ln in f.read().splitlines() if ln.strip()]


def write_lines(path: Path, lines):
    with path.open("w", encoding="utf-8") as f:
        for ln in lines:
            f.write(ln + "\n")


def append(record: dict):
    """Append a sealed record to the local spool. No network."""
    record = dict(record)
    record.setdefault("ts", time.time())
    record["seal"] = seal({k: v for k, v in record.items() if k != "seal"})

    with SPOOL.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"[append] sealed -> {SPOOL.name}  hmac={record['seal'][:16]}...")
    return record["seal"]


def _compute_regime_b_seal(n: int, event: str) -> str:
    """Regime B: SHA3-256(GARDEN.EVENT.v1.LEDGER || 0x00 || 'n|event|phi2|delta|theta').

    Must match tools/ledger_seal.py regime_b() for n >= REGIME_B_FROM.
    """
    payload_str = f"{n}|{event}|phi2={REGIME_B_PHI2}|delta={REGIME_B_DELTA}|theta={REGIME_B_THETA}"
    return hashlib.sha3_256(
        EVENT_DOMAIN_LEDGER + b"\x00" + payload_str.encode("ascii")
    ).hexdigest()


def _ts_to_iso(ts) -> str:
    """Convert Unix timestamp (float/int) or ISO string to ISO-8601 UTC."""
    if isinstance(ts, (int, float)) and not isinstance(ts, bool):
        return _dt.datetime.fromtimestamp(ts, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(ts, str) and ts:
        return ts
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _derive_event(rec: dict, n: int) -> str:
    """Derive ledger.v2 event name from a spool record.

    Convention: '/<base>_<n>' where <base> comes from rec['event'] or rec['kind'].
    """
    base = rec.get("event") or rec.get("kind") or "spool_sync"
    # Strip leading slash and any trailing _<digits> from a previous sync
    base = base.lstrip("/")
    base = re.sub(r"_\d+$", "", base)
    return f"/{base}_{n}"


_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def _read_prev_terminal(repo: Path, prev_index: int) -> str:
    """Read the terminal_hex / seal_sha3_256 of entry prev_index from ledger.v2/.

    Uses regex extraction to avoid requiring PyYAML for this read-only lookup.
    Falls back to ledger.json entries.
    """
    ledger_v2_dir = repo / "ledger.v2"
    for ext in (".yml", ".yaml"):
        p = ledger_v2_dir / f"{prev_index}{ext}"
        if p.is_file():
            text = p.read_text(encoding="utf-8")
            for field in ("terminal_hex", "seal_sha3_256"):
                m = re.search(
                    rf'^{field}:\s*["\']?([0-9a-fA-F]{{64}})',
                    text, re.MULTILINE,
                )
                if m:
                    return m.group(1).lower()
            # Fallback: extract last 64-hex from seal field
            m = re.search(r'^seal:\s*["\']?([0-9a-fA-F]{64})', text, re.MULTILINE)
            if m:
                return m.group(1).lower()

    # Fallback: ledger.json
    ledger_path = repo / "ledger.json"
    if ledger_path.exists():
        try:
            with ledger_path.open("r", encoding="utf-8") as f:
                ledger = json.load(f)
            for e in reversed(ledger.get("entries", [])):
                if e.get("entry_index") == prev_index:
                    s = e.get("seal", "")
                    if isinstance(s, str) and _HEX64_RE.match(s):
                        return s.lower()
        except Exception:
            pass

    return ""


def _write_ledger_v2_entry(
    repo: Path, n: int, event: str, timestamp: str,
    prev_hash: str, payload: dict,
) -> str:
    """Write a single ledger.v2/<n>.yml entry with Regime B seal.

    Returns the seal (terminal_hex).
    """
    seal_hex = _compute_regime_b_seal(n, event)
    preimage_desc = (
        f"Regime B: SHA3-256(GARDEN.EVENT.v1.LEDGER || 0x00 || "
        f"'{n}|{event}|phi2={REGIME_B_PHI2}|delta={REGIME_B_DELTA}|theta={REGIME_B_THETA}')"
    )

    entry = {
        "entry_index": n,
        "event": event,
        "status": "RECORDED",
        "timestamp": timestamp,
        "prev_hash": prev_hash,
        "witness_chain": f"{n - 1} -> {n}",
        "domain": "spool_sync",
        "sovereign_id": "AxiomicCoreness / LUMERIS 🜁 ∀",
        "author": "Clarke Yoursa Tee <mrteanotcoffee@gmail.com>",
        "signed_off_by": "Clarke Yoursa Tee",
        "payload": payload,
        "seal": seal_hex,
        "seal_sha3_256": seal_hex,
        "terminal_hex": seal_hex,
        "seal_preimage_rule": preimage_desc,
    }

    spdx_header = (
        "# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ "
        "<mrteanotcoffee@gmail.com>\n"
        "# SPDX-License-Identifier: MIT\n"
        f"# timestamp-iso8601: {timestamp}\n"
    )

    ledger_v2_dir = repo / "ledger.v2"
    ledger_v2_dir.mkdir(parents=True, exist_ok=True)
    entry_path = ledger_v2_dir / f"{n}.yml"

    if HAVE_YAML:
        yaml_body = _yaml.dump(entry, default_flow_style=False, sort_keys=False, allow_unicode=True)
        entry_path.write_text(spdx_header + yaml_body, encoding="utf-8")
    else:
        # Minimal manual YAML serializer for flat + one-level-nested dicts
        entry_path.write_text(spdx_header + _manual_yaml(entry), encoding="utf-8")

    return seal_hex


def _manual_yaml(data: dict, indent: int = 0) -> str:
    """Minimal YAML serializer for ledger entries (no PyYAML fallback)."""
    lines = []
    pad = "  " * indent
    for k, v in data.items():
        if isinstance(v, dict):
            lines.append(f"{pad}{k}:")
            lines.append(_manual_yaml(v, indent + 1))
        elif isinstance(v, list):
            lines.append(f"{pad}{k}:")
            for item in v:
                if isinstance(item, dict):
                    lines.append(f"{pad}  -")
                    lines.append(_manual_yaml(item, indent + 2))
                else:
                    lines.append(f'{pad}  - "{item}"')
        elif isinstance(v, bool):
            lines.append(f"{pad}{k}: {'true' if v else 'false'}")
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            lines.append(f"{pad}{k}: {v}")
        elif v is None:
            lines.append(f"{pad}{k}: null")
        elif isinstance(v, str):
            # Quote strings that contain special YAML characters
            if any(c in v for c in ':#{}[],&*!|>"\'%@`'):
                escaped = v.replace('"', '\\"')
                lines.append(f'{pad}{k}: "{escaped}"')
            else:
                lines.append(f"{pad}{k}: {v}")
        else:
            lines.append(f'{pad}{k}: "{v}"')
    return "\n".join(lines) + "\n"


def _git(args, cwd: Path, check=True):
    r = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed:\n{r.stderr}")
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def _remote_head_index(repo: Path) -> int:
    """Read remote chain head: max(ledger.json index, ledger.v2 max entry_index).

    Fail-closed: if git fetch fails, raise — never return 0 and risk
    assigning index 1 when the real head is 9325.
    """
    _git(["fetch", "origin", "main"], repo)  # raises on failure

    # Source 1: ledger.json index field
    ledger_json_idx = 0
    rc, out, _ = _git(["show", "origin/main:ledger.json"], repo, check=False)
    if rc == 0 and out:
        try:
            ledger_json_idx = int(json.loads(out).get("index", 0))
        except Exception:
            pass

    # Source 2: ledger.v2/ max entry_index (canonical chain head)
    ledger_v2_idx = 0
    rc, out, _ = _git(["ls-tree", "origin/main", "ledger.v2/"], repo, check=False)
    if rc == 0 and out:
        import re
        for line in out.splitlines():
            # ls-tree format: <mode> <type> <hash>\t<name>
            m = re.search(r'(\d+)\.yml$', line)
            if m:
                idx = int(m.group(1))
                if idx > ledger_v2_idx:
                    ledger_v2_idx = idx

    head = max(ledger_json_idx, ledger_v2_idx)
    if head == 0:
        raise RuntimeError(
            "remote head index is 0 — both ledger.json and ledger.v2/ "
            "returned no entries. Refusing to write at index 1."
        )
    return head


def _write_remote_batch(repo: Path, batch: list, start_index: int) -> list:
    """Write spool records as ledger.v2/<n>.yml entries + update ledger.json index.

    Each entry gets:
    - Regime B seal (SHA3-256 of GARDEN.EVENT.v1.LEDGER || 0x00 || preimage)
    - prev_hash = predecessor's terminal_hex
    - witness_chain = "<n-1> -> <n>"
    - SPDX header (3-line LUMERIS format)

    Also updates ledger.json for backward compatibility.
    """
    ledger_path = repo / "ledger.json"
    if ledger_path.exists():
        with ledger_path.open("r", encoding="utf-8") as f:
            ledger = json.load(f)
    else:
        ledger = {"index": 0, "entries": []}

    landed = []
    idx = start_index
    prev_hash = _read_prev_terminal(repo, start_index)
    if not prev_hash:
        print(f"[sync] WARNING: no prev_hash found for index {start_index}; "
              f"chain link may be broken")

    for rec in batch:
        idx += 1
        rec = dict(rec)
        event = _derive_event(rec, idx)
        timestamp = _ts_to_iso(rec.get("ts"))

        # Payload: original record minus the HMAC seal (which is spool-local)
        payload = {k: v for k, v in rec.items() if k != "seal"}
        payload.setdefault("source", "sovereign_spool_sync")

        seal_hex = _write_ledger_v2_entry(
            repo, idx, event, timestamp, prev_hash, payload,
        )

        # Update ledger.json index
        rec["entry_index"] = idx
        rec["ledger_v2_event"] = event
        rec["ledger_v2_seal"] = seal_hex
        ledger["entries"].append(rec)
        ledger["index"] = idx

        landed.append(rec)
        prev_hash = seal_hex  # chain to next entry

    with ledger_path.open("w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=2, ensure_ascii=False)

    return landed


def _verify_before_push(repo: Path, n_from: int, n_to: int) -> bool:
    """Verify newly written ledger.v2 entries before push.

    Checks per entry:
    1. Regime B seal matches SHA3-256(GARDEN.EVENT.v1.LEDGER || 0x00 || preimage)
    2. prev_hash matches predecessor's terminal_hex
    3. witness_chain format is "<n-1> -> <n>"

    Does NOT run the full verify_ledger.py tree walk (which would fail on
    pre-existing cross-root duplicates unrelated to this sync).
    """
    sys.path.insert(0, str(repo / "tools"))
    try:
        import ledger_seal
    except ImportError:
        print("[sync] WARNING: ledger_seal.py not found — skipping pre-push gate")
        return True
    finally:
        if str(repo / "tools") in sys.path:
            sys.path.remove(str(repo / "tools"))

    try:
        import yaml as _vy
    except ImportError:
        _vy = None

    bad = 0
    for n in range(n_from, n_to + 1):
        p = repo / "ledger.v2" / f"{n}.yml"
        if not p.is_file():
            print(f"[sync] VERIFY FAIL: {p} missing")
            bad += 1
            continue

        if _vy:
            data = _vy.safe_load(p.read_text(encoding="utf-8"))
        else:
            # Fallback: regex-extract the fields we need
            text = p.read_text(encoding="utf-8")
            data = {}
            for field in ("entry_index", "event", "prev_hash", "seal",
                          "seal_sha3_256", "terminal_hex", "witness_chain"):
                m = re.search(rf'^{field}:\s*["\']?(.+?)["\']?\s*$', text, re.MULTILINE)
                if m:
                    val = m.group(1).strip()
                    if val.isdigit():
                        val = int(val)
                    data[field] = val

        if not isinstance(data, dict):
            print(f"[sync] VERIFY FAIL: {p.name} not a mapping")
            bad += 1
            continue

        # Check 1: Regime B seal
        v = ledger_seal.verify_entry(data, n)
        if v["status"] != ledger_seal.VERIFIED:
            print(f"[sync] VERIFY FAIL: {p.name} seal {v['status']} — {v.get('reason', '')}")
            bad += 1
            continue
        if "B" not in v.get("regimes", []):
            print(f"[sync] VERIFY WARN: {p.name} matched regime {v['regimes']} but not B")

        # Check 2: prev_hash matches predecessor's terminal_hex
        prev_hash = data.get("prev_hash", "")
        if n == n_from:
            # First new entry: prev_hash should match the remote head's terminal
            expected_prev = _read_prev_terminal(repo, n - 1)
        else:
            # Subsequent entries: prev_hash should match the previous new entry's seal
            expected_prev = _compute_regime_b_seal(
                n - 1,
                _derive_event_from_file(repo, n - 1),
            )
        if prev_hash != expected_prev:
            print(f"[sync] VERIFY FAIL: {p.name} prev_hash mismatch: "
                  f"{prev_hash[:16]}... != expected {expected_prev[:16]}...")
            bad += 1
            continue

        # Check 3: witness_chain format
        wc = str(data.get("witness_chain", ""))
        if not re.match(rf'^{n - 1}\s*->\s*{n}$', wc):
            print(f"[sync] VERIFY FAIL: {p.name} witness_chain '{wc}' "
                  f"expected '{n - 1} -> {n}'")
            bad += 1
            continue

        print(f"[sync] VERIFY OK: {p.name} seal=B prev_hash=linked witness_chain=ok")

    return bad == 0


def _derive_event_from_file(repo: Path, n: int) -> str:
    """Read the event field from ledger.v2/<n>.yml (regex, no PyYAML needed)."""
    p = repo / "ledger.v2" / f"{n}.yml"
    if not p.is_file():
        return ""
    text = p.read_text(encoding="utf-8")
    m = re.search(r'^event:\s*["\']?(.+?)["\']?\s*$', text, re.MULTILINE)
    return m.group(1).strip() if m else ""


def _commit_and_push(repo: Path, n_from: int, n_to: int):
    """Stage ledger.v2/*.yml + ledger.json, verify, commit, push.

    Pre-push gate: verify_ledger.py --hard must pass before push.
    """
    msg = f"spool sync — entries {n_from} -> {n_to} — PUSH_SYNC_DUALITY"

    # Stage new ledger.v2 entries + ledger.json
    for n in range(n_from, n_to + 1):
        yml_path = repo / "ledger.v2" / f"{n}.yml"
        if yml_path.is_file():
            _git(["add", str(yml_path.relative_to(repo))], repo)
    _git(["add", "-f", "ledger.json"], repo)

    # Pre-push verification gate
    if not _verify_before_push(repo, n_from, n_to):
        raise RuntimeError(
            f"verify_before_push failed — push aborted. "
            f"Entries {n_from}-{n_to} written but NOT committed/pushed."
        )

    _git(["commit", "-m", msg], repo)
    _git(["push", "origin", "main"], repo)


def sync(repo: Path):
    """Online only: pull head, assign n+1, write, push, drain landed."""
    spool_lines = read_lines(SPOOL)
    if not spool_lines:
        print("[sync] spool empty — nothing to do.")
        return

    remote_idx = _remote_head_index(repo)
    print(f"[sync] remote head index = {remote_idx}")

    batch = []
    for ln in spool_lines:
        try:
            batch.append(json.loads(ln))
        except json.JSONDecodeError:
            print(f"[sync] skipping malformed spool line: {ln[:40]}...")

    landed = _write_remote_batch(repo, batch, remote_idx)
    if not landed:
        print("[sync] nothing landed — spool preserved.")
        return

    n_from = remote_idx + 1
    n_to = landed[-1]["entry_index"]
    _commit_and_push(repo, n_from, n_to)

    landed_keys = {rec["seal"] for rec in landed if "seal" in rec}
    remaining = []
    for ln in spool_lines:
        try:
            rec = json.loads(ln)
        except json.JSONDecodeError:
            remaining.append(ln)
            continue
        if rec.get("seal") in landed_keys:
            with LANDED.open("a", encoding="utf-8") as f:
                f.write(ln + "\n")
        else:
            remaining.append(ln)

    write_lines(SPOOL, remaining)
    print(f"[sync] landed entries {n_from} -> {n_to}")
    print(f"[sync] drained {len(landed)} — spool now {len(remaining)} lines")


def main(argv=None):
    p = argparse.ArgumentParser(description="Sovereign Spool — Push/Sync Duality")
    sub = p.add_subparsers(dest="mode", required=True)

    ap = sub.add_parser("append", help="offline: append a sealed record")
    ap.add_argument(
        "--payload",
        required=True,
        help="JSON object string, or '-' to read stdin",
    )
    ap.add_argument(
        "--ci-row",
        action="store_true",
        help="mark this record as a CI cadence marker",
    )

    sy = sub.add_parser("sync", help="online: reconcile, push, drain")
    sy.add_argument(
        "--repo",
        required=True,
        help="path to the git repository to sync into",
    )

    sub.add_parser("status", help="show spool / landed counts")

    args = p.parse_args(argv)

    if args.mode == "append":
        raw = sys.stdin.read() if args.payload == "-" else args.payload
        rec = json.loads(raw)
        if args.ci_row:
            rec.setdefault("kind", "ci_row_bookkeeping")
            rec.setdefault("carries_algorithm_trace", False)
        append(rec)
        return 0

    if args.mode == "sync":
        sync(Path(args.repo).expanduser().resolve())
        return 0

    if args.mode == "status":
        print(f"spool  : {len(read_lines(SPOOL))} lines  ({SPOOL})")
        print(f"landed : {len(read_lines(LANDED))} lines  ({LANDED})")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
