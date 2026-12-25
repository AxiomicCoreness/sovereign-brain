# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-24T00:00:00Z
"""Re-export stub for unitary_scaling_square.

Canonical implementation: tools/pbc_obc/unitary_scaling_square.py

Sys-path safe: inserts the repo root so `tools.pbc_obc` resolves even when
`pbc_obc` is imported from outside the repo root (BMS cold start, python -I,
pytest from a subdir, host projects importing the package).
Explicitly re-exports `_self_test` because `import *` skips underscore names.
"""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.pbc_obc.unitary_scaling_square import *  # noqa: F401,F403,E402
from tools.pbc_obc.unitary_scaling_square import _self_test  # noqa: F401,E402
