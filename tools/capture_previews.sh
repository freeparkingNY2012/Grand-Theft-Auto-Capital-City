#!/usr/bin/env bash
# Captures every scene listed in tools/preview_scenes.txt. Format per line: <scene.tscn> <name>
set -euo pipefail
OUTDIR="${1:-out/preview}"
mkdir -p "$OUTDIR"
while read -r scene name; do
  [[ -z "${scene:-}" || "$scene" == \#* ]] && continue
  tools/shot.sh "game/$scene" "$OUTDIR/$name.png"
done < tools/preview_scenes.txt
