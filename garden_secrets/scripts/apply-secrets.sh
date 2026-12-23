#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

# Apply sealed Garden secrets. Does not echo secret values.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
kubectl apply -f "${ROOT}/sealed-secrets/garden-secrets.yaml"
kubectl apply -f "${ROOT}/sealed-secrets/mcp-connector-secrets.yaml"
echo "Applied sealed secrets in namespace garden"
