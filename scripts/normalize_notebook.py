#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org/10.5281/zenodo.23378305)

import ast
import hashlib
import json
from pathlib import Path
import sys

SPDX_PROVENANCE_HEADER = (
    "# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀"
    " <mrteanotcoffee@gmail.com>\n"
    "# SPDX-License-Identifier: MIT\n"
    "# timestamp-iso8601: 2026-12-20T00:00:00Z\n"
    "# Zenodo DOI: 10.5281/zenodo.23378305"
    " (https://doi.org/10.5281/zenodo.23378305)\n\n"
)


def normalize_notebook(nb_path: str, out_dir: str) -> list[Path]:
    nb = json.loads(Path(nb_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    seen_hashes = {}
    written = []

    for idx, cell in enumerate(nb.get("cells", [])):
        if cell.get("cell_type") != "code":
            continue
        src = "".join(cell.get("source", [])).strip()
        if not src:
            continue

        digest = hashlib.sha256(src.encode("utf-8")).hexdigest()[:12]
        if digest in seen_hashes:
            continue
        seen_hashes[digest] = idx

        try:
            ast.parse(src)
        except SyntaxError as exc:
            print(f"[skip] cell {idx:02d} has syntax error on line {exc.lineno}: {exc.msg}")
            continue

        if "10.5281/zenodo.23378305" not in src:
            src = SPDX_PROVENANCE_HEADER + src

        target = out / f"cell_{idx:02d}.py"
        target.write_text(src + "\n", encoding="utf-8")
        written.append(target)
        print(f"[ok] wrote {target} ({src.count(chr(10)) + 1} lines)")

    return written


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/normalize_notebook.py <notebook.ipynb> [out_dir]")
        sys.exit(1)
    normalize_notebook(
        sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "deepinfer/normalized"
    )
