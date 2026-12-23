#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""Spool -> GitCode sync — Clarke Yoursa Tee.
No MCP, no JSON-RPC, no network listener."""
import json
import os
import sys
import time
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(os.environ["LEDGER_ROOT"])
SPOOL = ROOT / "spool.jsonl"
STATE = ROOT / "state.json"
REPO = ROOT / "repo"
LEDGER = REPO / "ledger"
BUCKET = 1000


def seal(payload: dict) -> str:
    return hashlib.sha3_256(
        json.dumps(payload, sort_keys=True).encode()
    ).hexdigest()


def entry_path(i: int) -> Path:
    b = (i - 1) // BUCKET + 1
    s = (b - 1) * BUCKET + 1
    return LEDGER / f"{s:04d}-{s + BUCKET - 1:04d}" / f"{i:04d}.yaml"


def remote_head() -> int:
    if not entry_path(1).is_file():
        return 0
    lo, step = 1, 1
    while entry_path(lo + step).is_file():
        lo += step
        step *= 2
    hi = lo + step
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if entry_path(mid).is_file():
            lo = mid
        else:
            hi = mid
    return lo


def pending() -> list[dict]:
    if not SPOOL.exists():
        return []
    return [json.loads(line) for line in SPOOL.read_text().splitlines() if line.strip()]


def main() -> int:
    items = pending()
    if not items:
        print("spool empty", flush=True)
        return 0

    remote = os.environ["LEDGER_GIT_REMOTE"]
    if not (REPO / ".git").exists():
        subprocess.run(["git", "clone", remote, str(REPO)], check=True)
    else:
        subprocess.run(["git", "fetch", "origin"], cwd=REPO, check=True)
        subprocess.run(["git", "pull", "--rebase"], cwd=REPO, check=True)

    head = remote_head()
    prev = json.loads(entry_path(head).read_text()).get("seal") if head else None
    written = []
    for e in items:
        head += 1
        path = entry_path(head)
        path.parent.mkdir(parents=True, exist_ok=True)
        rec = {
            "entry_index": head,
            "payload": e["payload"],
            "seal": seal(e["payload"]),
            "prev": prev,
        }
        path.write_text(json.dumps(rec, sort_keys=True, indent=2))
        prev = rec["seal"]
        written.append(head)

    subprocess.run(["git", "add", "-A"], cwd=REPO, check=True)
    subprocess.run(
        ["git", "commit", "-m", f"ledger: +{len(written)} from spool"],
        cwd=REPO, check=True,
    )
    subprocess.run(["git", "push"], cwd=REPO, check=True)

    SPOOL.write_text("")  # only after successful push

    s = json.loads(STATE.read_text()) if STATE.exists() else {}
    s["last_sync"] = time.time()
    STATE.write_text(json.dumps(s, indent=2))

    print(f"pushed {len(written)} -> head={head}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
