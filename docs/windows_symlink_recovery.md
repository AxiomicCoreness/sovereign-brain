# Windows symlink recovery

## `mklink` argument order

```bat
mklink Link Target
```

Example:

```bat
mklink tools\pbc_obc\unitary_scaling_square.py C:\full\path\to\canonical\unitary_scaling_square.py
```

Needs elevated cmd or Developer Mode. Without it, use a hard link on the same volume:

```bat
mklink /H Link Target
```

## `core.symlinks=false` text stubs

Git may check out a plain text file containing the target path. Import fails until the stub is replaced by a real link/hard link, or import the canonical path:

```python
from tools.pbc_obc.unitary_scaling_square import unitary_step, phi_inv
```

```bat
git config core.symlinks true
git checkout -- tools/pbc_obc/unitary_scaling_square.py
```

## Diagnose

```bat
python scripts\debug_windows_symlinks.py
python scripts\verify_tree.py
```
