# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

import gc
import mmap
import os
import shutil
import tempfile
import zipfile
from pathlib import Path
import numpy as np

class NPZReader:
    """
    Memory-safe .npz reader.
    Extracts requested arrays to a temp file and memory-maps them.
    Never loads the entire archive into RAM.
    """
    def __init__(self, path: str | Path):
        self.path = Path(path)
        if not self.path.is_file():
            raise FileNotFoundError(f"NPZ file not found: {self.path}")
        self._zip = zipfile.ZipFile(self.path, "r")
        self._namelist = set(self._zip.namelist())
        self._temp_dir = tempfile.mkdtemp(prefix="npz_read_")
        self.files = [f[:-4] for f in self._zip.namelist() if f.endswith(".npy")]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __contains__(self, key: str) -> bool:
        return f"{key}.npy" in self._namelist

    def __getitem__(self, key: str) -> np.ndarray:
        npy_key = f"{key}.npy"
        if npy_key not in self._namelist:
            raise KeyError(f"Array '{key}' not found in {self.path.name}")

        temp_path = Path(self._temp_dir) / npy_key
        temp_path.parent.mkdir(parents=True, exist_ok=True)

        with self._zip.open(npy_key, "r") as f, open(temp_path, "wb") as out:
            shutil.copyfileobj(f, out, length=16 * 1024 * 1024)

        try:
            arr = np.load(temp_path, mmap_mode="r", allow_pickle=False)
        except ValueError:
            # Fallback for object/string arrays
            arr = np.load(temp_path, allow_pickle=True)

        return arr

    def release(self, key: str, arr: np.ndarray):
        """
        Evicts OS page cache, closes memmap safely, and deletes the temp .npy file.
        Caller must drop its own reference (`del w`) right after calling release().
        """
        mm = getattr(arr, "_mmap", None)
        if mm is not None:
            try:
                mm.madvise(mmap.MADV_DONTNEED)
            except Exception:
                pass
            del arr
            gc.collect()
            try:
                mm.close()
            except BufferError:
                pass

        temp_path = Path(self._temp_dir) / f"{key}.npy"
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass

    def keys(self) -> list[str]:
        return self.files

    def close(self):
        self._zip.close()
        if os.path.exists(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)


class NPZWriter:
    """
    Memory-safe .npz writer.
    Writes one array at a time to disk and appends it to the zip archive.
    """
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.part_path = self.path.with_name(self.path.name + ".part")

        self._zip = zipfile.ZipFile(
            self.part_path,
            mode="w",
            compression=zipfile.ZIP_STORED, # Raw numpy arrays do not compress well
            allowZip64=True,
        )
        self._temp_dir = tempfile.mkdtemp(prefix="npz_write_")
        self._closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.abort()
            return False
        self.close()

    def __setitem__(self, key: str, array: np.ndarray):
        npy_key = f"{key}.npy"
        temp_path = Path(self._temp_dir) / npy_key
        temp_path.parent.mkdir(parents=True, exist_ok=True)

        # Ensure contiguous memory layout before saving (required for mmap slices)
        np.save(temp_path, np.ascontiguousarray(array), allow_pickle=False)
        self._zip.write(temp_path, arcname=npy_key)
        temp_path.unlink()

    def abort(self):
        if self._closed:
            return
        self._zip.close()
        if os.path.exists(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)
        if self.part_path.exists():
            self.part_path.unlink()
        self._closed = True

    def close(self):
        if self._closed:
            return
        self._zip.close()
        if os.path.exists(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)
        
        # Atomically replace the destination file
        os.replace(self.part_path, self.path)
        self._closed = True


# ============================================================
# Merge execution
# ============================================================
if __name__ == "__main__":
    PATH_A = Path("/work/out/DI-198L-ink2unc-trained.npz")
    PATH_B = Path("/work/out/trained_sd.npz")
    OUT_MERGED = Path("/work/out/merged_frozen_state.npz")

    print(f"Merging frozen states (Priority: {PATH_A.name} > {PATH_B.name})...")

    with NPZReader(PATH_A) as r_a, \
         NPZReader(PATH_B) as r_b, \
         NPZWriter(OUT_MERGED) as writer:

        all_keys = list(dict.fromkeys(r_a.keys() + r_b.keys()))
        total = len(all_keys)

        for i, k in enumerate(all_keys):
            if k in r_a:
                w = r_a[k]
                writer[k] = w
                r_a.release(k, w)
                del w
            elif k in r_b:
                w = r_b[k]
                writer[k] = w
                r_b.release(k, w)
                del w

            if (i + 1) % 50 == 0 or (i + 1) == total:
                gc.collect()
                print(f"  merged {i + 1}/{total} tensors...")

    print(f"\n[OK] Merged file written to {OUT_MERGED} ({OUT_MERGED.stat().st_size / 1e9:.3f} GB)")
