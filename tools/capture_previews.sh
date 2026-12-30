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

# PilotStreamed (4.6.1) reads out/packs/pilot/manifest.json, so compile the
# labelled synthetic pilot packs (D-016) before capturing. Stdlib Python, no
# network. If this fails the scene renders FAIL, which is honest.
if [ -f tools/pack/compile.py ] && [ -f tools/synthetic/clean_geojson.py ]; then
  if python3 tools/synthetic/clean_geojson.py && python3 tools/fuse/run.py --pilot && python3 tools/pack/compile.py --pilot; then
    echo "built synthetic pilot packs for PilotStreamed captures"
  else
    echo "warning: could not build synthetic pilot packs; PilotStreamed will report what it sees"
  fi
fi
# TerrainTest (5.3.2/5.3.3) and PilotStreamed (5.3.4) read the synthetic DTM1
# fixture. Keep it separate from the real out/terrain/pilot directory; a
# missing fixture must produce a FAIL line.
if [ -f tools/make_test_terrain.py ]; then
  python3 tools/make_test_terrain.py || echo "warning: could not build the DTM1 fixture; the terrain scene will report what it sees"
fi

# PilotStreamed (5.4.3) reads data/clean/water.geojson, a data-runner output. Use
# the labelled synthetic fixture so the picture shows water instead of a warning.
if [ -f tools/make_test_water.py ]; then
  python3 tools/make_test_water.py || echo "warning: could not build the water fixture; PilotStreamed will report what it sees"
fi

# Every scene is attempted even if an earlier one fails, so one bad scene does
# not hide the rest. A failed scene is listed at the end and the script exits
# non-zero, which fails the preview-release publish step.
FAILED=()
while read -r scene name; do
  [[ -z "${scene:-}" || "$scene" == \#* ]] && continue
  # Delete any earlier PNG first: shot.sh only checks that the file is non-empty,
  # so a stale picture from a previous run would otherwise pass for a fresh one.
  rm -f "$OUTDIR/$name.png"
  # PilotStreamed builds road meshes on worker threads; the step 4.4 Check
  # uses 60 frames, so capture it after 60 frames rather than the default 30.
  # </dev/null: shot.sh and Godot must not read the scene list from stdin.
  case "$scene" in
    scenes/PilotStreamed.tscn) tools/shot.sh "game/$scene" "$OUTDIR/$name.png" 60 </dev/null || FAILED+=("$name") ;;
    scenes/tests/TerrainTest.tscn) tools/shot.sh "game/$scene" "$OUTDIR/$name.png" 10 </dev/null || FAILED+=("$name") ;;
    *) tools/shot.sh "game/$scene" "$OUTDIR/$name.png" </dev/null || FAILED+=("$name") ;;
  esac
done < tools/preview_scenes.txt

if [ "${#FAILED[@]}" -gt 0 ]; then
  echo "capture_previews: FAILED to produce: ${FAILED[*]}" >&2
  exit 1
fi

# Two different scenes must never produce the same picture: that means one of
# them is not really rendering. Fails the run if so.
python3 tools/check_capture_hashes.py "$OUTDIR" tools/preview_scenes.txt
