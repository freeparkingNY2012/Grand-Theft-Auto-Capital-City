#!/usr/bin/env bash
# bench.sh — the frame budget for step 6.7.2 (Surface and frame budget).
#
# Runs the backlog Check exactly as written:
#   GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/FrameProbe.tscn out/preview/roads_frame.png 300
# and records the numbers so regressions show up across runs:
#
#   1. prints the PASS: FRAME line the scene writes (frames, p95, worst, mean,
#      median, frames over the 50 ms cap);
#   2. compares them against the tracked baseline in reports/bench.txt (git HEAD)
#      and prints the delta, with the runner-noise caveat;
#   3. writes a per-run record to out/bench/bench-<timestamp>.txt (out/ is
#      git-ignored; the tracked baseline is what ships via a commit).
#
# CI and this sandbox have no GPU. Every number here is rendered by Godot's
# gl_compatibility renderer under xvfb with llvmpipe software rendering, so it
# is a regression signal, not a real frame rate (D-017, docs/PERFORMANCE.md).
# The 16.7 ms budget is the medium/high/ultra frame target from
# docs/PERFORMANCE.md; the sandbox has never measured that target in real
# conditions, and the numbers are reported with that caveat, not as a pass.
#
# Usage:
#   tools/bench.sh
#   BENCH_SCENE=game/scenes/tests/FrameProbe.tscn BENCH_OUT=out/preview/x.png \
#     BENCH_FRAMES=300 tools/bench.sh
#
# Exit codes:
#   0  the Check ran and printed PASS: FRAME (under or over budget — the
#      over-budget verdict is a recorded finding, not a tool error)
#   1  operational failure (shot failed, no PASS: FRAME, unparseable log)
#   2  skipped — no Godot/xvfb on this machine; the Check has nowhere to run
#      here (D-017/D-027). Reported by the CI step as a warning, not a failure.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

GODOT="${GODOT:-tools/bin/godot}"
SCENE="${BENCH_SCENE:-game/scenes/tests/FrameProbe.tscn}"
OUT="${BENCH_OUT:-out/preview/roads_frame.png}"
FRAMES="${BENCH_FRAMES:-300}"
BASELINE="${BENCH_BASELINE:-reports/bench.txt}"

if [ ! -x "$GODOT" ]; then
  echo "bench: no Godot at $GODOT (docs/SANDBOX.md — the sandbox cannot download it; CI renders instead)"
  exit 2
fi

LOG="$(mktemp -t bench.XXXXXX)"
set +e
GODOT="$GODOT" tools/shot.sh "$SCENE" "$OUT" "$FRAMES" >"$LOG" 2>&1
shot_code=$?
set -e

if [ "$shot_code" -ne 0 ]; then
  cat "$LOG"
  echo "bench: FAIL — the scene failed to render (exit $shot_code); see the log above"
  rm -f "$LOG"
  exit 1
fi

PASS_LINE="$(grep -E '^PASS: FRAME' "$LOG" | head -1 || true)"
if [ -z "$PASS_LINE" ]; then
  cat "$LOG"
  echo "bench: FAIL — the scene printed no PASS: FRAME line; see the log above"
  rm -f "$LOG"
  exit 1
fi

# Parse the key numbers off the PASS line. The printed format is fixed by
# game/scripts/frame_probe.gd:
#   PASS: FRAME frames=300 p95=18.23 ms worst=26.26 ms mean=11.63 ms \
#         median=10.42 ms over50=0 budget_p95_ms=16.7 verdict=UNDER BUDGET
field() {  # field() <key> <line>
  echo "$2" | grep -oE "$1=[^ ]+" | head -1 | cut -d= -f2
}
N_FRAMES="$(field frames "$PASS_LINE")"
P95="$(field p95 "$PASS_LINE")"
WORST="$(field worst "$PASS_LINE")"
MEAN="$(field mean "$PASS_LINE")"
MEDIAN="$(field median "$PASS_LINE")"
OVER50="$(field over50 "$PASS_LINE")"
BUDGET="$(field budget_p95_ms "$PASS_LINE")"
VERDICT="$(echo "$PASS_LINE" | grep -oE 'verdict=.*' | head -1 | sed 's/verdict=//' || true)"

if [ -z "$P95" ] || [ -z "$WORST" ] || [ -z "$MEAN" ] || [ -z "$MEDIAN" ]; then
  cat "$LOG"
  echo "bench: FAIL — could not parse the PASS: FRAME line: $PASS_LINE"
  rm -f "$LOG"
  exit 1
fi

# Baseline comparison (the regression signal): the committed record in git.
BASELINE_P95=""; BASELINE_WORST=""; BASELINE_MEAN=""
if BASELINE_TEXT="$(git show "HEAD:$BASELINE" 2>/dev/null)" && [ -n "$BASELINE_TEXT" ]; then
  BASELINE_P95="$(echo "$BASELINE_TEXT" | grep -E '^p95_ms ' | head -1 | awk '{print $2}')"
  BASELINE_WORST="$(echo "$BASELINE_TEXT" | grep -E '^worst_ms ' | head -1 | awk '{print $2}')"
  BASELINE_MEAN="$(echo "$BASELINE_TEXT" | grep -E '^mean_ms ' | head -1 | awk '{print $2}')"
fi

# The per-run record: out/ is git-ignored, so a run never dirties the tree.
WORST_AFTER_10="$(grep -E '^worst_after_first_10_ms ' reports/frames_probe.txt 2>/dev/null | head -1 | cut -d' ' -f2)"
WORST_AFTER_10="${WORST_AFTER_10:-?}"

mkdir -p out/bench
STAMP="$(date -u '+%Y%m%dT%H%M%SZ')"
RECORD="out/bench/bench-$STAMP.txt"
{
  echo "# bench record — step 6.7.2 (tools/bench.sh)"
  echo "# run: $(date -u '+%Y-%m-%d %H:%M UTC')"
  echo "# workflow run: ${GITHUB_RUN_ID:-local (not on CI)}"
  echo "# head commit: ${GITHUB_SHA:-local}"
  echo "# scene: $SCENE"
  echo "# renderer: gl_compatibility under xvfb (llvmpipe) — software rendering, NOT a real frame rate"
  echo "# resolution: 1280x720 (game/project.godot window/size; shot.sh screen)"
  echo "frames $N_FRAMES"
  echo "p95_ms $P95"
  echo "worst_ms $WORST"
  echo "mean_ms $MEAN"
  echo "median_ms $MEDIAN"
  echo "worst_after_first_10_ms $WORST_AFTER_10"
  echo "frames_over_50_ms $OVER50"
  echo "budget_p95_ms $BUDGET"
  echo "budget_verdict $VERDICT"
  if [ -n "$BASELINE_P95" ]; then
    echo "baseline_p95_ms $BASELINE_P95"
    echo "baseline_worst_ms $BASELINE_WORST"
  else
    echo "baseline not set yet (no tracked $BASELINE in HEAD)"
  fi
} > "$RECORD"

echo "bench: scene=$SCENE frames=$N_FRAMES"
echo "bench: PASS $PASS_LINE"
echo "bench: baseline p95 ${BASELINE_P95:-none} -> this run $P95"
if [ -n "$BASELINE_P95" ]; then
  DELTA="$(python3 -c "p95=$P95; b=$BASELINE_P95; print(f'{(p95-b)/b*100:+.1f}')" 2>/dev/null || echo "?")"
  echo "bench: delta p95 vs baseline: $DELTA% (reports/bench.txt)"
  echo "bench: NOTE — runner noise is large (the 4.5.1 history moved worst frames\n       39.9 -> 144.3 ms between runs); treat any delta as a signal, not a verdict"
fi
echo "bench: record written to $RECORD"
echo "bench: $VERDICT — numbers are software-rendered (llvmpipe), not a real frame rate (D-017)"
echo "--- record ---"
cat "$RECORD"
echo "---"
rm -f "$LOG"
