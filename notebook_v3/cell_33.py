# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# ============================================================
# 7. Locate and package the 198L FP16 merge
#    Searches the Deepnote /work and /datasets mounts.
#    Source may be a merged HF directory or an F16 GGUF.
# ============================================================
import glob
import hashlib
import os
import shutil
import zipfile
from pathlib import Path

configured_work = globals().get("WORK") or os.environ.get("WORK")
if configured_work:
    WORK = Path(configured_work)
elif Path("/work").exists():
    WORK = Path("/work")
else:
    WORK = Path.cwd()

if not WORK.exists():
    raise FileNotFoundError(f"WORK directory does not exist: {WORK}")

explicit_merged = (globals().get("MERGED198") or os.environ.get("MERGED198")
                  or globals().get("MERGED") or os.environ.get("MERGED"))
explicit_f16 = globals().get("F16_SOURCE") or os.environ.get("F16_SOURCE")

SEARCH_ROOTS = [WORK, Path("/work"), Path("/datasets")]
SEARCH_ROOTS = list(dict.fromkeys(p for p in SEARCH_ROOTS if p.exists()))

def is_complete_hf_model(path):
    path = Path(path)
    return (
        path.is_dir()
        and (path / "config.json").is_file()
        and (path / "tokenizer_config.json").is_file()
        and any(path.glob("*.safetensors"))
    )

# Prefer an explicitly configured merged directory; otherwise search the
# Deepnote /work and /datasets mounts.
merged_candidates = []
if explicit_merged:
    merged_candidates.append(Path(explicit_merged))

for root in SEARCH_ROOTS:
    merged_candidates.append(root / "merged_fp16_198L")
    pattern = str(root / "**" / "merged_fp16_198L")
    merged_candidates.extend(Path(p) for p in glob.glob(pattern, recursive=True))

MERGED198 = next(
    (p.resolve() for p in merged_candidates if is_complete_hf_model(p)),
    None,
)

# FIX 1: the same Path.rglob scan that Cell 7b uses, appended without
# removing any of the glob-based candidates above. This catches directories
# whose name is not exactly "merged_fp16_198L" but which are a complete HF
# merge (e.g. merged_fp16_198L_v2, merged_198L, or a renamed copy under a
# mounted dataset), as long as config.json + tokenizer_config.json +
# *.safetensors are all present inside the folder itself.
if MERGED198 is None:
    for root in SEARCH_ROOTS:
        if not root.is_dir():
            continue
        for candidate in root.rglob("*"):
            if candidate.is_dir() and is_complete_hf_model(candidate):
                MERGED198 = candidate.resolve()
                break
        if MERGED198 is not None:
            break

if MERGED198 is not None:
    ZIP_PATH = WORK / "merged_fp16_198L.zip"
    PART_PATH = ZIP_PATH.with_suffix(".zip.part")

    source_bytes = sum(p.stat().st_size for p in MERGED198.rglob("*") if p.is_file())
    free_bytes = shutil.disk_usage(WORK).free
    if free_bytes < source_bytes + (64 << 20):
        raise OSError(
            f"Not enough space to package {MERGED198}: "
            f"need about {source_bytes / 1e9:.2f} GB free in {WORK}."
        )

    if PART_PATH.exists():
        PART_PATH.unlink()

    # Safetensors are already compressed; ZIP_STORED avoids a slow recompression pass.
    with zipfile.ZipFile(
        PART_PATH, "w", compression=zipfile.ZIP_STORED, allowZip64=True
    ) as archive:
        for path in sorted(MERGED198.rglob("*")):
            if path.is_file():
                archive.write(path, arcname=str(Path("merged_fp16_198L") / path.relative_to(MERGED198)))

    with zipfile.ZipFile(PART_PATH) as archive:
        bad = archive.testzip()
        names = archive.namelist()
    if bad:
        raise RuntimeError(f"Corrupt ZIP entry: {bad}")
    if not any(name.endswith(".safetensors") for name in names):
        raise RuntimeError("Archive contains no safetensors weights.")
    if "merged_fp16_198L/config.json" not in names:
        raise RuntimeError("Archive is missing config.json.")

    os.replace(PART_PATH, ZIP_PATH)
    digest = hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest()
    print(f"Source: {MERGED198}")
    print(f"198L HF merge packaged: {ZIP_PATH} ({ZIP_PATH.stat().st_size / 1e9:.2f} GB)")
    print(f"SHA-256: {digest}")

else:
    # If no HF directory exists, stage a genuine F16 GGUF for Cell 8.
    f16_candidates = []
    if explicit_f16:
        f16_candidates.append(Path(explicit_f16))
    f16_candidates.append(WORK / "DeepInfer-198L-f16.gguf")

    for root in SEARCH_ROOTS:
        pattern = str(root / "**" / "DeepInfer-198L-f16.gguf")
        f16_candidates.extend(Path(p) for p in glob.glob(pattern, recursive=True))

    F16_SOURCE = next((p.resolve() for p in f16_candidates if p.is_file()), None)

    if F16_SOURCE is not None:
        with F16_SOURCE.open("rb") as source:
            if source.read(4) != b"GGUF":
                raise RuntimeError(f"Not a GGUF file: {F16_SOURCE}")

        F16_TARGET = WORK / "DeepInfer-198L-f16.gguf"
        if F16_SOURCE != F16_TARGET.resolve():
            temp = F16_TARGET.with_name(F16_TARGET.name + ".part")
            if temp.exists() or temp.is_symlink():
                temp.unlink()
            try:
                os.link(F16_SOURCE, temp)
            except OSError:
                free_bytes = shutil.disk_usage(WORK).free
                if free_bytes < F16_SOURCE.stat().st_size * 1.05:
                    raise OSError(f"Not enough space to stage {F16_SOURCE} in {WORK}.")
                shutil.copy2(F16_SOURCE, temp)
            os.replace(temp, F16_TARGET)

        print(f"F16 GGUF ready for Cell 8: {F16_TARGET}")
        print("Cell 8 can quantize this source directly; no HF merge ZIP was made.")

    else:
        quantized = []
        for root in SEARCH_ROOTS:
            pattern = str(root / "**" / "DeepInfer-198L*.gguf")
            quantized.extend(Path(p) for p in glob.glob(pattern, recursive=True))

        if quantized:
            raise RuntimeError(
                "No merged_fp16_198L HF directory or F16 GGUF was found. "
                f"Found an existing GGUF such as {quantized[0]}, but it is not an F16 source "
                "for this quantization step. Set MERGED198 or F16_SOURCE to the actual source path."
            )
        raise FileNotFoundError(
            "No 198L merged HF directory or F16 GGUF found. Set MERGED198 or F16_SOURCE "
            "to its mounted /work or /datasets path."
        )
