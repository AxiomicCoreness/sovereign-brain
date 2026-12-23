# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""
Deterministic Sofic Shift automaton step guaranteeing prototype-to-production parity
between direct in-memory invocation and /mcp/tool HTTP dispatch.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

DEFAULT_TRANSITIONS: dict[tuple[str, str], tuple[str, str]] = {
    ("S0", "0"): ("S0", "a"),
    ("S0", "1"): ("S1", "b"),
    ("S1", "0"): ("S2", "b"),
    ("S1", "1"): ("S1", "a"),
    ("S2", "0"): ("S0", "c"),
    ("S2", "1"): ("S2", "c"),
}


def sofic_shift(
    q_t: str,
    sigma_t: str,
    transitions: dict[tuple[str, str], tuple[str, str]] = DEFAULT_TRANSITIONS,
) -> dict[str, Any]:
    """
    Deterministic state transition q_{t+1} = delta(q_t, sigma_t)
    and 1-block label emission y_t = lambda(q_t, sigma_t).
    """
    key = (str(q_t), str(sigma_t))
    if key not in transitions:
        return {
            "ok": False,
            "q_t": str(q_t),
            "sigma_t": str(sigma_t),
            "q_next": str(q_t),
            "y_t": None,
            "text": f"invalid_transition: ({q_t}, {sigma_t})",
            "text_consumed": True,
        }

    q_next, y_t = transitions[key]
    canonical = json.dumps(
        {"q_t": str(q_t), "sigma_t": str(sigma_t), "q_next": q_next, "y_t": y_t},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    step_digest = hashlib.sha256(canonical).hexdigest()

    return {
        "ok": True,
        "q_t": str(q_t),
        "sigma_t": str(sigma_t),
        "q_next": q_next,
        "y_t": y_t,
        "step_hash": step_digest,
        "text": f"{q_t} --({sigma_t}/{y_t})--> {q_next}",
        "text_consumed": True,
    }
