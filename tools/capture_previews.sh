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

while read -r scene name; do
  [[ -z "${scene:-}" || "$scene" == \#* ]] && continue
  tools/shot.sh "game/$scene" "$OUTDIR/$name.png"
done < tools/preview_scenes.txt
