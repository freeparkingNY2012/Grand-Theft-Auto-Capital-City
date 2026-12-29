#!/usr/bin/env bash
# Captures every scene listed in tools/preview_scenes.txt.
# Format per line: <scene.tscn> <name> [frames]  (frames default to 30)
set -euo pipefail
OUTDIR="${1:-out/preview}"
mkdir -p "$OUTDIR"

# Some scenes read generated files. The DCP1 reader test scene (2.5.2) reads
# out/packs/test/P_2_1.dcp, so build that fixture first. It is stdlib Python and
# needs no network; if it fails the reader scene renders FAIL, which is honest.
if [ -f tools/make_test_pack.py ]; then
  python3 tools/make_test_pack.py || echo "warning: could not build the DCP1 test pack; the reader scene will report what it sees"
fi

# The streamed city scene (4.4.1/4.4.2) reads out/packs/pilot, so build the
# synthetic packs first (stdlib Python, no network, D-016). If that fails the
# scene renders FAIL, which is honest.
if [ -f tools/pack/compile.py ]; then
  python3 tools/synthetic/clean_geojson.py \
    && python3 tools/fuse/run.py --pilot \
    && python3 tools/pack/compile.py --pilot \
    || echo "warning: could not build the synthetic packs; the streamed city scene will report what it sees"
fi

while read -r scene name frames; do
  [[ -z "${scene:-}" || "$scene" == \#* ]] && continue
  tools/shot.sh "game/$scene" "$OUTDIR/${name}.png" "${frames:-30}"
done < tools/preview_scenes.txt
