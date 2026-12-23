#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# -*- coding: utf-8 -*-
"""Plugin base class — minimal, no external deps."""

from typing import Any, Dict


class Plugin:
    name: str = "base"
    description: str = "A Garden plugin"
    soft: bool = True

    def check(self, strict: bool = False) -> Dict[str, Any]:
        raise NotImplementedError("Plugins must implement check()")
