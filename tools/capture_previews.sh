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

# PilotStreamed (4.4.1/4.4.2) reads out/packs/pilot/manifest.json, so build the
# pilot packs first (labelled synthetic set, D-016; same pipeline as ci.yml).
# The preview-release workflow used to build these only after capturing, which
# left the streamed-city pictures showing the missing-manifest error.
if [ -f tools/synthetic/clean_geojson.py ] && [ -f tools/fuse/run.py ] && [ -f tools/pack/compile.py ]; then
  python3 tools/synthetic/clean_geojson.py && python3 tools/fuse/run.py --pilot && python3 tools/pack/compile.py --pilot \
    || echo "warning: could not build pilot packs; the PilotStreamed scenes will report what they see"
fi

while read -r scene name; do
  [[ -z "${scene:-}" || "$scene" == \#* ]] && continue
  tools/shot.sh "game/$scene" "$OUTDIR/$name.png"
done < tools/preview_scenes.txt
