#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Clarke Yoursa Tee Luminara Atlas LUMERIS 🜁 ∀ <mrteanotcoffee@gmail.com>
# SPDX-License-Identifier: MIT
# timestamp-iso8601: 2026-12-20T00:00:00Z

#
# cold-start-gate.sh — prove the Java sidecar builds from a cold Maven state.
#
# Usage:
#   bash cold-start-gate.sh [pom.xml]
#
# Behaviour:
#   * Validates the pom exists.
#   * Reports whether the local Maven repo (~/.m2/repository) is COLD or WARM.
#   * Runs `mvn -q -DskipTests package` against the DEFAULT local repo, so the
#     cache is warmed afterwards and a follow-up `mvn -o package` works offline.
#   * GATE: the jar must exist, declare Main-Class com.fruitfly.brain.SovereignMain,
#     and contain com/fruitfly/brain/SovereignMain.class.
#
# Env:
#   COLD_REPO=1  force a pristine temporary local repo (true cold start; every
#                dependency is re-downloaded and the cache is discarded after).
set -euo pipefail

POM="${1:-pom.xml}"
MAIN_CLASS="com.fruitfly.brain.SovereignMain"
MAIN_CLASS_PATH="com/fruitfly/brain/SovereignMain.class"

if [[ ! -f "$POM" ]]; then
  echo "cold-start-gate: FAIL — no such pom: $POM" >&2
  exit 2
fi

REPO_DIR="${HOME}/.m2/repository"
if [[ -d "$REPO_DIR" && -n "$(ls -A "$REPO_DIR" 2>/dev/null)" ]]; then
  STATE="WARM ($REPO_DIR)"
else
  STATE="COLD (empty/missing $REPO_DIR)"
fi
echo "cold-start-gate: pom=$POM  repo=$STATE"

MVN_ARGS=(-q -DskipTests -f "$POM" package)
CLEANUP=""
if [[ "${COLD_REPO:-0}" == "1" ]]; then
  TMP_REPO="$(mktemp -d)"
  CLEANUP="$TMP_REPO"
  echo "cold-start-gate: COLD_REPO=1 -> isolated temp repo $TMP_REPO"
  MVN_ARGS+=("-Dmaven.repo.local=$TMP_REPO")
fi
cleanup() { [[ -n "$CLEANUP" ]] && rm -rf "$CLEANUP"; }
trap cleanup EXIT

echo "cold-start-gate: running: mvn ${MVN_ARGS[*]}"
if ! mvn "${MVN_ARGS[@]}"; then
  echo "cold-start-gate: FAIL — 'mvn package' returned non-zero" >&2
  exit 1
fi

JAR="$(find target -maxdepth 1 -name '*.jar' ! -name '*-sources.jar' ! -name '*-javadoc.jar' 2>/dev/null | head -1)"
if [[ -z "$JAR" ]]; then
  echo "cold-start-gate: FAIL — no jar produced under target/" >&2
  exit 1
fi

CHECK="$(python3 - "$JAR" "$MAIN_CLASS" "$MAIN_CLASS_PATH" <<'PY'
import sys, zipfile
jar, expected, expected_path = sys.argv[1], sys.argv[2], sys.argv[3]
with zipfile.ZipFile(jar) as z:
    names = z.namelist()
    mf = z.read("META-INF/MANIFEST.MF").decode("utf-8", "replace") if "META-INF/MANIFEST.MF" in names else ""
main = ""
for line in mf.splitlines():
    if line.strip().lower().startswith("main-class:"):
        main = line.split(":", 1)[1].strip()
ok = (main == expected) and (expected_path in names)
print(("OK" if ok else "BAD") + "\t" + main)
PY
)"
STATUS="${CHECK%%$'\t'*}"
ACTUAL_MAIN="${CHECK#*$'\t'}"

if [[ "$STATUS" != "OK" ]]; then
  echo "cold-start-gate: FAIL — jar gate failed" >&2
  echo "cold-start-gate:       Main-Class='$ACTUAL_MAIN' (expected '$MAIN_CLASS')" >&2
  echo "cold-start-gate:       SovereignMain.class present in jar: see listing above" >&2
  exit 1
fi

echo "cold-start-gate: PASS — $JAR  (Main-Class=$ACTUAL_MAIN)"
