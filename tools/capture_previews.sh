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
# PilotStreamed also reads DTM1 terrain. Keep this fixture separate from the
# real out/terrain/pilot directory; a missing fixture must produce a FAIL line.
if [ -f tools/make_test_terrain.py ]; then
  python3 tools/make_test_terrain.py || echo "warning: could not build synthetic terrain; PilotStreamed will report what it sees"
fi

# TerrainTest (5.3.2/5.3.3) reads out/terrain/test/, so build the DTM1 fixture
# before capturing. Stdlib Python, no network, synthetic (D-016).
if [ -f tools/make_test_terrain.py ]; then
  python3 tools/make_test_terrain.py || echo "warning: could not build the DTM1 fixture; the terrain scene will report what it sees"
fi

while read -r scene name; do
  [[ -z "${scene:-}" || "$scene" == \#* ]] && continue
  # PilotStreamed builds road meshes on worker threads; the step 4.4 Check
  # uses 60 frames, so capture it after 60 frames rather than the default 30.
  case "$scene" in
    scenes/PilotStreamed.tscn) tools/shot.sh "game/$scene" "$OUTDIR/$name.png" 60 ;;
    scenes/tests/TerrainTest.tscn) tools/shot.sh "game/$scene" "$OUTDIR/$name.png" 10 ;;
    *) tools/shot.sh "game/$scene" "$OUTDIR/$name.png" ;;
  esac
done < tools/preview_scenes.txt
