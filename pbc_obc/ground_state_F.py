#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-23T23:00:00Z
"""pbc_obc — Heisenberg F ground-state constants (antisymmetric singlet).

kappa_eff = phi^4 * sqrt(7)
E_ground  = phi^8 - 3 kappa_eff  (singlet / antisymmetric)
E_excited = phi^8 + kappa_eff    (triplet / symmetric)
"""
from __future__ import annotations

import math
from typing import Dict

PHI = (1.0 + math.sqrt(5.0)) / 2.0
PHI4 = PHI**4
PHI8 = PHI**8
KAPPA_EFF = PHI4 * math.sqrt(7.0)
E_GROUND_SINGLET = PHI8 - 3.0 * KAPPA_EFF
E_EXCITED_TRIPLET = PHI8 + KAPPA_EFF
GROUND_IS_ANTISYMMETRIC = True


def ground_state_record() -> Dict[str, float | bool | str]:
    return {
        "kappa_eff": KAPPA_EFF,
        "E_ground_singlet": E_GROUND_SINGLET,
        "E_excited_triplet": E_EXCITED_TRIPLET,
        "ground_is_antisymmetric": GROUND_IS_ANTISYMMETRIC,
        "operator": "F = phi^8 I + kappa_eff (sigma·sigma)",
    }


def verify() -> bool:
    # Structural: singlet below triplet for +kappa_eff coupling
    return E_GROUND_SINGLET < E_EXCITED_TRIPLET and KAPPA_EFF > 0
