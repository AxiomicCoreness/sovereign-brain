# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""Garden plugin namespace — zero external deps."""
from .base import Plugin
from .loader import discover_plugins, run_plugins

__all__ = ["Plugin", "discover_plugins", "run_plugins"]
