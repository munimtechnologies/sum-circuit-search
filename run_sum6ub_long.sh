#!/usr/bin/env bash
# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
#
# Job sum6-ub-long-v1 (PLAN-SUM6-UB-LONG-2026-12-08.md): steps U2 and U3 of the
# frozen job_sum6ub.py (unchanged since v0.2.11), each with both solvers, as four
# parallel children with one wall-clock limit each.
#
# Usage: bash run_sum6ub_long.sh PYTHON OUT_DIR LIMIT_SECONDS
# For every run TAG in U2-cadical195 U2-glucose4 U3-cadical195 U3-glucose4 it writes
#   OUT_DIR/TAG.json  the JSON line job_sum6ub.py --one printed (empty on timeout)
#   OUT_DIR/TAG.err   its stderr
#   OUT_DIR/TAG.exit  {"tag": ..., "exit": rc, "seconds": s}; rc 124 = timeout
set -u
PY="$1"
OUT="$2"
LIMIT="$3"
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$OUT"
date -u +%Y-%m-%dT%H:%M:%SZ > "$OUT/started.txt"
for spec in "U2 5 12 0 1 cadical195" "U2 5 12 0 1 glucose4" \
            "U3 5 13 0 1 cadical195" "U3 5 13 0 1 glucose4"; do
  set -- $spec
  tag="$1-$6"
  json=$(printf '{"label": "%s", "n": %s, "k": %s, "m": 3, "c1": %s, "c2": %s, "solver": "%s"}' \
         "$1" "$2" "$3" "$4" "$5" "$6")
  (
    s=$(date +%s)
    timeout "$LIMIT" "$PY" "$HERE/job_sum6ub.py" --one "$json" > "$OUT/$tag.json" 2> "$OUT/$tag.err"
    rc=$?
    e=$(( $(date +%s) - s ))
    echo "{\"tag\": \"$tag\", \"exit\": $rc, \"seconds\": $e}" > "$OUT/$tag.exit"
  ) &
done
wait
date -u +%Y-%m-%dT%H:%M:%SZ > "$OUT/finished.txt"
