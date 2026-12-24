#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas (MrTeanotCoffee) <mrteanotcoffee@gmail.com>
"""Rebuild scripts/sovereign_shell_merge.py byte-exactly from pinned upstream commits.

Rejects symlinks (git mode 120000) and non-regular files before hashing to
prevent symlink pollution from substituting script bodies.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import stat as _stat
import subprocess
import sys
from pathlib import Path

CRAFT_URL = "https://github.com/storytold/craft-anything.git"
AFFINE_URL = "https://github.com/toeverything/AFFiNE.git"
HELLO_URL = "https://github.com/AxiomicCoreness/hello_world.py.git"

CRAFT_COMMIT = "6c7d1f07f9f33643714bd203e1e004f04481f28e"
AFFINE_COMMIT = "5b779b42fa036f7a29fa7913ce8a2ef2c44bb094"
PR209_COMMIT = "9bc6be6a5672a18e9612047bb29f24a5e7e3e11a"

CRAFT_ORIGIN = "storytold/craft-anything"
AFFINE_ORIGIN = "toeverything/AFFiNE"
PR209_ORIGIN = "AxiomicCoreness/hello_world.py PR #209"
MTLS_ORIGIN = "AxiomicCoreness/hello_world.py"

MANIFEST_CRAFT = [
    ("packaging/env.sh", "df2e7faa62a601f52b668aceab7feab0784ebbe658f43de516012ca71360972d", 105),
    ("packaging/freebsd/package.sh", "190ed19cf24bca5496dc42ae567110e32800aff5882203e5ce6663fe774fb3e6", 125),
    ("packaging/icons.sh", "c054bf176b0c390fd65b63c4bc2fe13121102b1c2d56701b586b99f089d4f647", 56),
    ("packaging/linux/apprun-test.sh", "965abb9b0730cfb4c0d38e7bbb27bb8b0b361dee3deb6f1e8462bccc613a1187", 133),
    ("packaging/linux/flatpak-bundle.sh", "e1d172c2345574629da2cbec74ab26b0f5a4d30c4a3ae228bf8a604a20e7b59a", 127),
    ("packaging/linux/flatpak-oci.sh", "8f9b0600205baedb8db07d1409504de353d08e24f5ee866bcff3a8f8d5b33416", 64),
    ("packaging/linux/nightly-arch-launch.sh", "7bf7d1fa76bb0a5bdf9bd7da6a59134b8e7ac0ee552fdb6efc4c57e4254ce82e", 13),
    ("packaging/linux/nightly-arch-tar.sh", "50b3cdcdca851dd78a8334c0604e2453069fc2e9a10b5a1cea0ba9b1f4a0aab6", 19),
    ("packaging/linux/nightly-launch.sh", "b855c2aeec26ac7a4a3bf8f4a4c5d0275da8ae8a5303babf5b176e78ed2c68ff", 16),
    ("packaging/linux/nightly.sh", "e7cede3f53d23725feab4555f8544e007c76ef2e6a0a0cb8410c8ce8d3d61ac0", 31),
    ("packaging/linux/package.sh", "3efe45665f59a7e84662a9202e3e3e6702a440722fc66542f23e269371f90dad", 327),
    ("packaging/linux/postinst.sh", "dd71f9ebaae3a82d0e7c917630b456fd1f6b4bc55c238d9973d7c86fefd57440", 13),
    ("packaging/macos/import-cert.sh", "49cb93de1b7f9800755123f00bd6a2fc1bb352f3bf69a694631d17ae0fa2173c", 50),
    ("packaging/macos/nightly-lib.sh", "8fe2e991a1106d26ccb3339795c306600c932105e10b522a3e2da6224b601623", 95),
    ("packaging/macos/nightly-sign.sh", "e1c787ee295f8c9a351d12ab1968d12a9b48bd15968e5bf9529d9ba4c022bf86", 140),
    ("packaging/macos/nightly-verify.sh", "52768f51bab99f1573e350b36c4333c6385f7f42a78700b18efece8dc2dd04f4", 74),
    ("packaging/macos/nightly.sh", "4b3f472e1f8e75a2566aa68a9e1d64b0cc7b2b18618426ae2b0f8e38119c25a4", 50),
    ("packaging/macos/package.sh", "bdff6ca3d8e24b2d9480fe1970c78ed30e3487269d58399c1ba2ee340fc7ef4c", 219),
    ("packaging/macos/verify.sh", "cd6c77759feb5103f23c54d10f2cb29e8193877407e3e8b6211da7265512cd3f", 153),
    ("packaging/nightly-common.sh", "55bf7edd03178ec64e792f54b00731076ccdbe81b279e67bed4f0be05bde25dd", 100),
    ("packaging/web/package.sh", "9851d67f4c792aa4e4e95bf3ed3730eed126b524ccd0cfb4e85746bf75ee0e06", 56),
]

MANIFEST_AFFINE = [
    (".devcontainer/build.sh", "98ff85bf20305260b4b7df0891efb2d5e641a45bedd027f8af2a44e96bf122a0", 11),
    (".devcontainer/setup-user.sh", "de68d7e60670a8e99c415d2d1a49b10820f54dbabbcd0a180010b641910b5b62", 9),
    (".render/start.sh", "88135285838788ef7d0d0a8779f6e4b175288632fac223ffaf0c2ce9e24d9bb2", 12),
    ("packages/frontend/apps/ios/App/xc-universal-binary.sh", "5e00bba23702eb953d24b9fc51c03e963615a9e61e98115f04060e5f0fe132dc", 119),
    ("packages/frontend/apps/ios/apollo-codegen-chore.sh", "4d0ff986daeeb95904478c5c3cd2c9d59c194d905bae773def1333ca44c091a5", 27),
    ("packages/frontend/apps/ios/setup.sh", "75e35bf5f81d2ad3e35d74907b53bb6f603b994d0db4a217223a8b4563afbe1e", 60),
    ("scripts/cleanup-canary-releases.sh", "79199b6cf81b3b3721753332b2a9f092e6b834139a5c47baad2c0e39110c23d0", 219),
    ("scripts/set-version.sh", "0c69804f8b73ee2ccb34052d4a2c4fd67f7c4f33dff6f17697a0dce2bf8a18ab", 126),
]

PR209 = ("snap/tests/smoke-test.sh", "0efb9d1dab9567b56cce10d51cbd51625e77bc40a47524777063c03db5e7edb2", 684)
MTLS = (".container/mtls_reach.sh", "8e5c2d4437149c25ae4d8803b78dad23f835f794965e57d66e7368ddbeec8abb", 487)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_fetch_paths(url: str, commit: str, dest: Path, paths: list[str]) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    if not (dest / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=str(dest), check=True)
        subprocess.run(["git", "remote", "add", "origin", url], cwd=str(dest), check=True)
    try:
        subprocess.run(["git", "fetch", "--depth", "1", "--filter=blob:none", "origin", commit], cwd=str(dest), check=True)
    except subprocess.CalledProcessError:
        subprocess.run(["git", "fetch", "--depth", "1", "origin", commit], cwd=str(dest), check=True)
    subprocess.run(["git", "checkout", "--quiet", "FETCH_HEAD", "--"] + paths, cwd=str(dest), check=True)


def is_regular_no_symlink(p: Path) -> bool:
    try:
        st = p.lstat()
    except OSError:
        return False
    return _stat.S_ISREG(st.st_mode) and not _stat.S_ISLNK(st.st_mode)


def _require_regular_bytes(path: Path, label: str) -> bytes:
    if path.is_symlink():
        target = os.readlink(path)
        raise SystemExit(f"symlink rejected (git mode 120000 pollution): {label} {path} -> {target}")
    if not is_regular_no_symlink(path):
        raise SystemExit(f"{label} is not a regular file: {path}")
    return path.read_bytes()


def read_entry(
    base: Path,
    origin: str,
    path: str,
    expect_sha: str,
    expect_lines: int,
) -> tuple[str, str, str, str]:
    p = base / path
    if not p.exists() and not p.is_symlink():
        raise SystemExit(f"missing file: {p}")
    raw = _require_regular_bytes(p, f"manifest entry {origin}:{path}")
    actual = sha256_hex(raw)
    if actual != expect_sha:
        raise SystemExit(f"sha mismatch for {path}: actual={actual} expected={expect_sha}")
    text = raw.decode("utf-8")
    lines = len(text.splitlines())
    if lines != expect_lines:
        raise SystemExit(f"line count mismatch for {path}: actual={lines} expected={expect_lines}")
    return (origin, path, expect_sha, text)


def collect_entries(args: argparse.Namespace) -> list[tuple[str, str, str, str]]:
    if args.craft_dir:
        craft_base = Path(args.craft_dir)
    else:
        craft_base = Path("/tmp/ssm_craft")
        git_fetch_paths(CRAFT_URL, CRAFT_COMMIT, craft_base, [p for p, _, _ in MANIFEST_CRAFT])
    craft_entries = [read_entry(craft_base, CRAFT_ORIGIN, p, s, n) for (p, s, n) in MANIFEST_CRAFT]

    if args.affine_dir:
        affine_base = Path(args.affine_dir)
    else:
        affine_base = Path("/tmp/ssm_affine")
        git_fetch_paths(AFFINE_URL, AFFINE_COMMIT, affine_base, [p for p, _, _ in MANIFEST_AFFINE])
    affine_entries = [read_entry(affine_base, AFFINE_ORIGIN, p, s, n) for (p, s, n) in MANIFEST_AFFINE]

    repo_root = Path(args.repo_root)

    if args.smoke_file:
        smoke_path = Path(args.smoke_file)
        smoke_origin = PR209_ORIGIN
        smoke_rel = PR209[0]
        raw = _require_regular_bytes(smoke_path, "smoke-test")
        smoke_text = raw.decode("utf-8")
        if sha256_hex(raw) != PR209[1]:
            raise SystemExit("smoke-test sha mismatch")
        if len(smoke_text.splitlines()) != PR209[2]:
            raise SystemExit("smoke-test line mismatch")
        pr209_entry = (smoke_origin, smoke_rel, PR209[1], smoke_text)
    else:
        p209 = repo_root / PR209[0]
        if p209.exists() or p209.is_symlink():
            pr209_entry = read_entry(repo_root, PR209_ORIGIN, PR209[0], PR209[1], PR209[2])
        else:
            tmp = Path("/tmp/ssm_hello_pr209")
            git_fetch_paths(HELLO_URL, PR209_COMMIT, tmp, [PR209[0]])
            pr209_entry = read_entry(tmp, PR209_ORIGIN, PR209[0], PR209[1], PR209[2])

    if args.mtls_file:
        mtls_path = Path(args.mtls_file)
        raw = _require_regular_bytes(mtls_path, "mtls_reach")
        mtls_text = raw.decode("utf-8")
        if sha256_hex(raw) != MTLS[1]:
            raise SystemExit("mtls sha mismatch")
        if len(mtls_text.splitlines()) != MTLS[2]:
            raise SystemExit("mtls line mismatch")
        mtls_entry = (MTLS_ORIGIN, MTLS[0], MTLS[1], mtls_text)
    else:
        mtls_path = repo_root / MTLS[0]
        if not mtls_path.exists() and not mtls_path.is_symlink():
            raise SystemExit(f"missing {mtls_path}; pass --mtls-file or run from repo root")
        mtls_entry = read_entry(repo_root, MTLS_ORIGIN, MTLS[0], MTLS[1], MTLS[2])

    if not pr209_entry[3].startswith("#!/bin/bash\n"):
        raise SystemExit("smoke-test must start with #!/bin/bash\n")
    if not mtls_entry[3].startswith("#!/bin/bash\n"):
        raise SystemExit("mtls_reach must start with #!/bin/bash\n")

    return craft_entries + affine_entries + [pr209_entry, mtls_entry]


HEADER = '''# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Clarke Yoursa Tee
# Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org/10.5281/zenodo.23378305)
#
# Provenance
# ----------
# This module embeds shell scripts for inspection, listing, sha256
# verification, and path-preserving extract only. It never executes
# an embedded script. There is no subprocess usage.
#
# 1) storytold/craft-anything
#    commit: 6c7d1f07f9f33643714bd203e1e004f04481f28e
#    license: MIT OR Apache-2.0
# 2) toeverything/AFFiNE
#    commit: 5b779b42fa036f7a29fa7913ce8a2ef2c44bb094
#    license: MIT (embedded scripts in MIT portion)
# 3) AxiomicCoreness/hello_world.py PR #209
#    commit: 9bc6be6a5672a18e9612047bb29f24a5e7e3e11a
#    path: snap/tests/smoke-test.sh
#    per-file license: GPL-3.0-only
# 4) AxiomicCoreness/hello_world.py .container/mtls_reach.sh
#    sha256=8e5c2d4437149c25ae4d8803b78dad23f835f794965e57d66e7368ddbeec8abb
#    lines=487  license: MIT
#    First-party script; not third-party content.
'''

MODULE_TEMPLATE_HEAD = '''"""Embed shell-script sets for inspect / verify / extract.

Stdlib only. Python 3.10 compatible.
Generated by tools/rebuild_sovereign_shell_merge.py from pinned commits.
"""

from __future__ import annotations

import hashlib
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

__all__ = [
    "EmbeddedScript",
    "SCRIPTS",
    "SCRIPT_COUNT",
    "script_digest",
    "list_scripts",
    "get_script",
    "show",
    "extract",
    "unique_destination",
    "verify",
    "verify_results",
    "CAPABILITY_CHAIN",
    "CAPABILITY_CHAIN_INDEX",
    "format_chain",
    "appendbeforemain",
    "main",
]

USAGE = """\\
Usage: python3 sovereign_shell_merge.py [command]

Commands:
  list              print index, origin, path, sha256, line count
  show N            print embedded script at 0-based index N
  extract DIR       write scripts under DIR, preserving relative paths
  verify            recompute sha256 of each embedded text vs recorded
  chain             print entry 29 -> npz -> gguf capability chain with shas
  appendbeforemain  verify, print the capability chain, optional ledger hint
  help              print this usage
"""


@dataclass(frozen=True)
class EmbeddedScript:
    origin: str
    path: str
    sha256: str
    text: str

    @property
    def line_count(self) -> int:
        return len(self.text.splitlines())


def script_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


SCRIPTS: tuple[EmbeddedScript, ...] = (
'''

MODULE_TEMPLATE_TAIL = ''')

SCRIPT_COUNT = len(SCRIPTS)

CAPABILITY_CHAIN = {
    "index": 29,
    "path": "snap/tests/smoke-test.sh",
    "origin": "AxiomicCoreness/hello_world.py PR #209",
    "entry_sha256": "0efb9d1dab9567b56cce10d51cbd51625e77bc40a47524777063c03db5e7edb2",
    "label": "emergent: </think>-closed reasoning then plain reply (close rate 1.000 in Deepnote Q8think log, step 500, 96.8 min)",
    "npz": {
        "name": "DI-132L-ink2unc-trained.npz",
        "location": "Deepnote /work/out/",
        "role": "base npz",
    },
    "gguf": {
        "name": "Deepinfer-qwen3-132L-Q8_0.gguf",
        "size_bytes": 4277213504,
        "sha256": "ac5d0791c70c95d77271db147bddf4cf2c7d66972f2c8bdc03e36230259d978b",
    },
}
CAPABILITY_CHAIN_INDEX = 29


def format_chain() -> str:
    rec = CAPABILITY_CHAIN
    return "\\n".join([
        f"{rec['index']}  {rec['origin']}  {rec['path']}",
        f"    sha256={rec['entry_sha256']}",
        f"-> npz   {rec['npz']['name']}  {rec['npz']['location']}",
        f"-> gguf  {rec['gguf']['name']}  sha256={rec['gguf']['sha256']}  bytes={rec['gguf']['size_bytes']}",
        f"    {rec['label']}",
    ])


def list_scripts() -> list[str]:
    return [f"{i}  {s.origin}  {s.path}  {s.sha256}  {s.line_count}" for i, s in enumerate(SCRIPTS)]


def get_script(index: int) -> EmbeddedScript:
    return SCRIPTS[index]


def show(index: int) -> None:
    s = get_script(index)
    print(f"--- {s.origin} :: {s.path} ---")
    print(s.text)


def unique_destination(directory: Path, rel_path: Path) -> Path:
    dest = directory / rel_path
    if not dest.exists():
        return dest
    stem, ext = dest.stem, dest.suffix
    counter = 2
    while True:
        cand = dest.with_name(f"{stem}-v{counter}{ext}")
        if not cand.exists():
            return cand
        counter += 1


def extract(directory: Path) -> list[tuple[str, str]]:
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for s in SCRIPTS:
        dest = unique_destination(directory, Path(s.path))
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".tmp")
        tmp.write_text(s.text, encoding="utf-8")
        os.replace(tmp, dest)
        written.append((s.path, str(dest)))
    return written


def verify_results() -> Iterable[tuple[int, str, str, str, bool]]:
    for i, s in enumerate(SCRIPTS):
        actual = script_digest(s.text)
        yield i, s.path, s.sha256, actual, actual == s.sha256


def verify() -> bool:
    return all(ok for _, _, _, _, ok in verify_results())


def appendbeforemain() -> bool:
    if not verify():
        print("VERIFY FAIL")
        return False
    print("VERIFY PASS")
    for i, path, _, _, _ in verify_results():
        print(f"PASS  {i:02d}  {path}")
    print()
    print(format_chain())
    print()
    if Path("tools/ledger_index.py").is_file():
        print("hint: python tools/ledger_index.py --root . --check")
        print("chain-of-links: this script does not spawn a subprocess.")
    return True


def main(argv: Iterable[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    if not args:
        verify()
        for row in list_scripts():
            print(row)
        return 0
    cmd = args[0]
    if cmd in ("help", "--help", "-h"):
        print(USAGE)
    elif cmd == "list":
        for row in list_scripts():
            print(row)
    elif cmd == "show" and len(args) == 2:
        show(int(args[1]))
    elif cmd == "extract" and len(args) == 2:
        extract(Path(args[1]))
    elif cmd == "verify":
        return 0 if verify() else 1
    elif cmd == "chain":
        sys.stdout.write(format_chain())
    elif cmd == "appendbeforemain":
        return 0 if appendbeforemain() else 1
    else:
        print(f"Unknown command or wrong arguments: {args}", file=sys.stderr)
        print(USAGE)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def emit_entry(origin: str, path: str, sha: str, text: str) -> str:
    return (
        "    EmbeddedScript(\n"
        f"        origin={origin!r},\n"
        f"        path={path!r},\n"
        f"        sha256={sha!r},\n"
        f"        text={text!r},\n"
        "    ),\n"
    )


def build_module(entries: list[tuple[str, str, str, str]]) -> str:
    body = [HEADER, MODULE_TEMPLATE_HEAD]
    for origin, path, sha, text in entries:
        body.append(emit_entry(origin, path, sha, text))
    body.append(MODULE_TEMPLATE_TAIL)
    return "".join(body)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--craft-dir", default=None)
    ap.add_argument("--affine-dir", default=None)
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--smoke-file", default=None)
    ap.add_argument("--mtls-file", default=None)
    ap.add_argument("--out", default="scripts/sovereign_shell_merge.py")
    args = ap.parse_args()

    entries = collect_entries(args)
    if len(entries) != 31:
        raise SystemExit(f"expected 31 entries, got {len(entries)}")

    source = build_module(entries)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(source, encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size} bytes)")

    spec = importlib.util.spec_from_file_location("ssm_generated", str(out))
    if spec is None or spec.loader is None:
        raise SystemExit("could not load generated module")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ssm_generated"] = mod
    spec.loader.exec_module(mod)
    if getattr(mod, "SCRIPT_COUNT", None) != 31:
        raise SystemExit(f"generated SCRIPT_COUNT != 31: {getattr(mod, 'SCRIPT_COUNT', None)}")
    if not mod.verify():
        raise SystemExit("generated module verify() failed")
    print("verify(): OK (31/31 sha256 match)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
