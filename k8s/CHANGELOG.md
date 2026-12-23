<!--
SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
SPDX-License-Identifier: MIT
timestamp-iso8601: 2026-12-20T00:00:00Z
-->

# Changelog — ledger-sync

All notable changes to the ledger-sync image and its cronjob.
Docker tag stays on the minor line; semver lives here and in OCI labels.

## [0.1.0] — 2026-10-01

### Added
- `Dockerfile.sync` — builds `ledger-sync:0.1`
- `sync.py` — sync worker entrypoint at `/usr/local/bin/sync.py`
- `cronjob-sync.yaml` — runs every 5 minutes, Forbid concurrency
- Mounts: `/spool` (PVC `ledger-spool`), `/keys` (Secret `gitcode-deploy-key`, mode 0400)

### Notes
- No runtime apt-get. Dependencies baked at build time.
- `LEDGER_GIT_REMOTE` sourced from ConfigMap `ledger-config` key `git_remote`.
