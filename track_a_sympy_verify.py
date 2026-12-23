#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-23T23:42:00Z
"""Track A verifier loader — expands sibling .payload.a / .payload.b zlib+b64 parts."""
from __future__ import annotations
import base64, pathlib, sys, zlib

HERE = pathlib.Path(__file__).resolve().parent
def _load():
    a = (HERE / "track_a_sympy_verify.payload.a").read_text(encoding="ascii")
    b = (HERE / "track_a_sympy_verify.payload.b").read_text(encoding="ascii")
    return zlib.decompress(base64.b64decode(a + b)).decode("utf-8")

if __name__ == "__main__":
    if "--expand" in sys.argv:
        text = _load()
        pathlib.Path(__file__).write_text(text, encoding="utf-8")
        print("expanded", len(text))
        raise SystemExit(0)
    code = _load()
    ns = {"__name__": "__main__", "__file__": str(HERE / "track_a_sympy_verify.py")}
    exec(compile(code, "track_a_sympy_verify.py", "exec"), ns)
