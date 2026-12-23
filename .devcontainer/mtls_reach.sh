#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-23T20:22:00Z
# Thin wrapper: real script lives at .container/mtls_reach.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec bash "${ROOT}/.container/mtls_reach.sh" "$@"
