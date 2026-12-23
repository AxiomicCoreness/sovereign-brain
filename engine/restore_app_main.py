#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

import base64, gzip
from pathlib import Path
here = Path(__file__).resolve().parent
b64 = (here / "app_main.py.gz.b64").read_text().strip()
out = here / "app_main.py"
out.write_bytes(gzip.decompress(base64.b64decode(b64)))
print("restored", out, out.stat().st_size, "bytes")
