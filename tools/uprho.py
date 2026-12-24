#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

"""uprho — in-process isolation equivalent to ``python3 -I``.

``python3 -I`` (isolated mode) implies ``-E -s`` and, on 3.11+, ``-P``:
  * ignore all ``PYTHON*`` environment variables  (-E)
  * don't add the user site-packages to sys.path   (-s)
  * don't prepend the script directory to sys.path (-P, 3.11+)

This module reproduces those three effects **inside** a running process,
so callers can get ``-I`` semantics without spawning a subprocess or
requiring the interpreter to have been launched with ``-I``.

The function is exposed as ``/uprho`` via the re-export stub
``garden_surgery/uprho.py`` (canonical: ``tools/uprho.py``) and as a
POST route on port380_mcp.py, mirroring the ``/mcp/tool`` automaton
dispatch pattern.

Stdlib only; runs under ``python3 -I`` itself.
"""
from __future__ import annotations

import os
import sys
import runpy
import site
import importlib
from pathlib import Path
from typing import Any, Callable, Optional, Sequence, Union

__all__ = ["uprho", "isolate", "IsolationError"]

UPRHO_VERSION = "1.0.0"


class IsolationError(RuntimeError):
    """Raised when isolation cannot be established or the target fails."""


def isolate() -> dict:
    """Apply in-process isolation matching ``python3 -I`` semantics.

    Returns a snapshot dict for later :func:`restore`.
    Safe to call multiple times; each call snapshots the *current* state.
    """
    snapshot: dict = {
        "sys_path": list(sys.path),
        "env_keys": {k: os.environ[k] for k in os.environ if k.startswith("PYTHON")},
    }

    # -s: remove user site-packages from sys.path
    try:
        user_site = site.getusersitepackages()
    except Exception:
        user_site = None
    if user_site:
        while user_site in sys.path:
            sys.path.remove(user_site)

    # -P (3.11+): don't prepend the script directory.
    # In a running process the equivalent is removing the empty string
    # or the script's parent from sys.path[0].
    if sys.path and sys.path[0] in ("", str(Path.cwd())):
        sys.path.pop(0)

    # -E: clear PYTHON* environment variables
    for key in list(os.environ.keys()):
        if key.startswith("PYTHON"):
            del os.environ[key]

    return snapshot


def restore(snapshot: dict) -> None:
    """Restore pre-isolation state captured by :func:`isolate`."""
    sys.path[:] = snapshot["sys_path"]
    for key, val in snapshot["env_keys"].items():
        os.environ[key] = val


def uprho(
    target: Union[str, Path, Callable[..., Any]],
    args: Optional[Sequence[str]] = None,
    *,
    do_restore: bool = True,
) -> Any:
    """Run *target* under in-process ``-I`` isolation.

    Parameters
    ----------
    target
        * A **callable** — called with no arguments; its return value is
          passed through.
        * A **file path** (str or Path) — executed as a script via
          :func:`runpy.run_path` with ``run_name='__main__'``.
        * A **dotted module name** — executed via
          :func:`runpy.run_module`.
    args
        Arguments to set as ``sys.argv[1:]`` for script/module targets.
        Ignored for callable targets.
    do_restore
        If True (default), restore the pre-isolation environment after
        execution.  Set to False to keep isolation in effect for
        subsequent calls.

    Returns
    -------
    Any
        The callable's return value, or the ``runpy`` namespace dict for
        script/module targets.

    Raises
    ------
    IsolationError
        If the target is not found or raises during execution.

    Examples
    --------
    Instead of ``python3 -I tools/ledger_index.py --root .``::

        from tools.uprho import uprho
        uprho("tools/ledger_index.py", ["--root", "."])

    Instead of ``python3 -I -c "import json; print(json.load(open(f)))"``::

        uprho(lambda: __import__("json").load(open(f)))
    """
    snapshot = isolate()
    try:
        if callable(target) and not isinstance(target, (str, Path)):
            return target()

        if isinstance(target, (str, Path)):
            path = Path(target)
            if path.is_file():
                sys.argv = [str(path)] + list(args or [])
                return runpy.run_path(str(path), run_name="__main__")
            # treat as module name
            sys.argv = [str(target)] + list(args or [])
            return runpy.run_module(str(target), run_name="__main__")

        raise IsolationError(
            f"target must be callable, str, or Path; got {type(target).__name__}"
        )
    except Exception as exc:
        raise IsolationError(f"uprho target failed: {exc}") from exc
    finally:
        if do_restore:
            restore(snapshot)


# ---------------------------------------------------------------------------
# CLI entry point — mirrors `python3 -I script.py [args...]`
# ---------------------------------------------------------------------------

def main() -> int:
    """CLI: ``python3 tools/uprho.py <script> [args...]``."""
    if len(sys.argv) < 2:
        sys.stderr.write(
            "uprho — in-process isolation (equivalent to python3 -I)\n"
            "Usage: uprho <script.py> [args...]\n"
            "       uprho -c <code>\n"
        )
        return 2

    if sys.argv[1] == "-c" and len(sys.argv) >= 3:
        code = sys.argv[2]
        uprho(lambda: exec(compile(code, "<uprho -c>", "exec"), {"__name__": "__main__"}))
        return 0

    script = sys.argv[1]
    script_args = sys.argv[2:]
    path = Path(script)
    if not path.is_file():
        sys.stderr.write(f"uprho: {script}: No such file\n")
        return 2
    uprho(script, script_args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
