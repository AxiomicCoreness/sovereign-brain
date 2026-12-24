# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""Terminal axiom — T₀ Location / ⊕."""

from .axiom import (
    AXIOM_TEXT,
    VALENCE,
    IDENTITY_ADD,
    Propagation,
    Root,
    Location,
    axiom_t0,
    TerminalAxiom,
    MANEUVERS,
)
from .verification import verify, certificate

__all__ = [
    "AXIOM_TEXT",
    "VALENCE",
    "IDENTITY_ADD",
    "Propagation",
    "Root",
    "Location",
    "axiom_t0",
    "TerminalAxiom",
    "MANEUVERS",
    "verify",
    "certificate",
]

__version__ = "0.2.0"
