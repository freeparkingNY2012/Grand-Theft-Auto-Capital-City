#!/usr/bin/env bash
# Captures every scene listed in tools/preview_scenes.txt. Format per line: <scene.tscn> <name>
set -euo pipefail
OUTDIR="${1:-out/preview}"
mkdir -p "$OUTDIR"

# Some scenes read generated files. The DCP1 reader test scene (2.5.2) reads
# out/packs/test/P_2_1.dcp, so build that fixture first. It is stdlib Python and
# needs no network; if it fails the reader scene renders FAIL, which is honest.
if [ -f tools/make_test_pack.py ]; then
  python3 tools/make_test_pack.py || echo "warning: could not build the DCP1 test pack; the reader scene will report what it sees"
fi

# PilotStreamed (4.4.1/4.4.2, published by 4.6.1) reads
# out/packs/pilot/manifest.json, so build the labelled synthetic pilot packs
# (D-016) first: clean -> fuse -> compile. Stdlib Python, no network. If this
# fails, PilotStreamed renders FAIL and the PASS check below fails the run.
if [ -f tools/synthetic/clean_geojson.py ]; then
  python3 tools/synthetic/clean_geojson.py || echo "warning: could not write synthetic clean data; PilotStreamed will report what it sees"
  python3 tools/fuse/run.py --pilot || echo "warning: fuse failed; PilotStreamed will report what it sees"
  python3 tools/pack/compile.py --pilot || echo "warning: compile failed; PilotStreamed will report what it sees"
fi

while read -r scene name; do
  [[ -z "${scene:-}" || "$scene" == \#* ]] && continue
  # PilotStreamed builds its meshes on worker threads; give it the same
  # 60 frames the CI step uses (tools/shot.sh defaults to 30).
  frames=""
  if [ "$scene" = "scenes/PilotStreamed.tscn" ]; then
    frames="60"
  fi
  log="$OUTDIR/$name.log"
  if ! tools/shot.sh "game/$scene" "$OUTDIR/$name.png" $frames >"$log" 2>&1; then
    echo "capture failed for $scene ($name):"
    cat "$log"
    exit 1
  fi
  cat "$log"
  # PilotStreamed must prove itself in text, on every capture: both PASS
  # lines. A FAIL picture must not ship as a preview (step 4.6.1).
  if [ "$scene" = "scenes/PilotStreamed.tscn" ]; then
    if ! grep -q "^PASS: ROADS" "$log" || ! grep -q "^PASS: BUILDINGS" "$log"; then
      echo "error: PilotStreamed capture $name.png has no PASS: ROADS / PASS: BUILDINGS lines"
      exit 1
    fi
  fi
done < tools/preview_scenes.txt
