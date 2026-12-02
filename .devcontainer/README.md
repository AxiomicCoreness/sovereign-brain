<!--
SPDX-License-Identifier: MIT
Copyright (c) 2026 Clarke Yoursa Tee
Zenodo DOI: 10.5281/zenodo.23378305 (https://doi.org/10.5281/zenodo.23378305)
-->

# .devcontainer

This directory was not present on `main` and is added in full:

```
.devcontainer/
├── README.md           # this file
├── build.sh            # AFFiNE-derived; yarn/prisma omitted; Maven compile
├── devcontainer.json   # Python 3.10 image, Java 17 + Maven feature
└── setup-user.sh       # AFFiNE-derived; trunk is main
```

## Container

`devcontainer.json` uses `mcr.microsoft.com/devcontainers/python:3.10` and the `ghcr.io/devcontainers/features/java:1` feature with Java 17 and Maven. `onCreateCommand` runs `build.sh`; `postCreateCommand` runs `setup-user.sh`.

## Scripts

- `build.sh` and `setup-user.sh` are derived from `toeverything/AFFiNE` at commit `5b779b42fa036f7a29fa7913ce8a2ef2c44bb094`, MIT, Copyright (c) 2022-present TOEVERYTHING PTE. LTD. and its affiliates.
- Adaptations: AFFiNE yarn / Prisma steps omitted in favor of a `python3 -I` version check and `mvn -B -DskipTests compile`; Graphite trunk is `main` (not `canary`); Graphite install is skipped when `npm` is absent.
