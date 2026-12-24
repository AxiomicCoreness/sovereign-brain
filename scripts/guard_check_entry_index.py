#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""guard_check_entry_index.py — lexical check for the entry_index normalization
proposed in docs/verify_ledger-entry_index-fix.patch.

Standalone: mirrors the patched logic (float rejected explicitly because
int(1.5) truncates to 1 in Python 3) and asserts the behaviour matrix.
"""
SEALED_CONCRETE_FROM = 9286


def sealed_concrete_violations(data):
    raw = data.get("entry_index", -1)
    if isinstance(raw, float):
        return [f"entry_index not int-parseable (float): {raw!r}"]
    try:
        idx = int(raw)
    except (TypeError, ValueError):
        return [f"entry_index not int-parseable: {raw!r}"]
    if idx < SEALED_CONCRETE_FROM:
        return []
    return ["gated"]


CASES = [
    # (entry_index, expect_unparseable, expect_gate)
    (9286, False, True),
    ("9286", False, True),
    ("0001", False, False),
    (9284, False, False),
    (None, True, False),
    ("abc", True, False),
    (1.5, True, False),
]

ok = True
for value, expect_err, expect_gate in CASES:
    res = sealed_concrete_violations({"entry_index": value})
    is_err = len(res) > 0 and res[0].startswith("entry_index not int-parseable")
    is_gate = len(res) > 0 and res == ["gated"]
    good = (is_err == expect_err) and (is_gate == expect_gate)
    ok &= good
    print(f"  entry_index={value!r:>10} -> {res!r:>48}  "
          f"err={int(is_err)} gate={int(is_gate)}  {'PASS' if good else 'FAIL'}")

print("ALL PASS" if ok else "SOME FAILED")
raise SystemExit(0 if ok else 1)
