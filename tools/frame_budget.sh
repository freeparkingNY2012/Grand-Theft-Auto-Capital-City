#!/usr/bin/env bash
# Usage: tools/frame_budget.sh [runs] [frames]
# Reproduces the step 6.7.2 frame-budget measurement (FrameProbePilot, roads,
# road markings and kerbs on) the same way ci.yml does, then repeats the probe.
# Defaults: 1 run, 300 frames. Output: one FRAME line per run, then a summary.
#
# Inputs are the SYNTHETIC D-016 fixtures that CI builds (no real OSM extract is
# in the repo). The number says where it ran (llvmpipe, software renderer):
# it is a regression signal, not a GPU measurement (docs/PERFORMANCE.md).
set -euo pipefail
RUNS="${1:-1}"
FRAMES="${2:-300}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -x tools/bin/godot ]; then
  bash tools/get_godot.sh
fi
GODOT_VERSION="$(tools/bin/godot --version 2>/dev/null | head -1)"
case "$GODOT_VERSION" in 4.4.1*) ;; *) echo "frame_budget: need Godot 4.4.1, got '$GODOT_VERSION'" >&2; exit 1 ;; esac

# Same order as ci.yml: synthetic pilot packs, terrain fixture, water fixture.
python3 tools/synthetic/clean_geojson.py
python3 tools/fuse/run.py --pilot --twice
python3 tools/pack/compile.py --pilot
python3 tools/pack/verify.py out/packs/pilot
python3 tools/make_test_terrain.py
python3 tools/make_test_water.py

mkdir -p out/preview

echo "frame_budget: godot=$GODOT_VERSION commit=$(git rev-parse --short HEAD) runs=$RUNS frames=$FRAMES"
for i in $(seq 1 "$RUNS"); do
  LOG="out/preview/frame_budget_run$i.log"
  set +e
  GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/FrameProbePilot.tscn "out/preview/roads_frame_run$i.png" "$FRAMES" > "$LOG" 2>&1
  code=$?
  set -e
  line="$(grep -E '^(PASS|MEASURED): FRAME' "$LOG" | tail -1 || true)"
  if [ "$code" -ne 0 ] || [ -z "$line" ]; then
    echo "frame_budget: run $i FAILED (exit $code); see $LOG" >&2
    exit 1
  fi
  echo "run $i: $line"
done

# Summary over the p95 values of all runs in this invocation.
for i in $(seq 1 "$RUNS"); do grep -h -o 'p95=[0-9.]*' "out/preview/frame_budget_run$i.log" | tail -1; done \
  | sed 's/p95=//' | awk '{ v[NR]=$1; s+=$1; if (NR==1||$1<mn) mn=$1; if (NR==1||$1>mx) mx=$1 }
    END { printf "frame_budget: p95 over %d run(s): min %.2f ms, mean %.2f ms, max %.2f ms, budget 16.7 ms\n", NR, mn, s/NR, mx }'
