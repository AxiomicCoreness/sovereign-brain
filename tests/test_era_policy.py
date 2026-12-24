#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

from garden_surgery.era_policy import IGNORED_ERAS, status

def test_era_ignore():
    assert "anthropic_claude" in IGNORED_ERAS
    assert status()["pid_wigner_runtime"] is False

if __name__ == "__main__":
    test_era_ignore()
    print("test_era_policy: PASS")
