#!/usr/bin/env bash
# Usage: tools/shot.sh <scene.tscn> <out.png> [frames]
# Renders one frame of a scene in a virtual display and saves a PNG.
set -euo pipefail
SCENE="$1"; OUT="$2"; FRAMES="${3:-30}"
GODOT="${GODOT:-tools/bin/godot}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$(dirname "$OUT")"
# Scene path relative to game/ for Godot's res:// paths.
REL="${SCENE#game/}"
cd "$ROOT"
xvfb-run -a -s "-screen 0 1280x720x24" "$GODOT" --path game --rendering-method gl_compatibility \
  --scene "res://$REL" -- --shot="$ROOT/$OUT" --frames="$FRAMES" 2>&1 | grep -v -E 'ALSA|snd_|audio|SSAO|SSIL|Forward\+|^\s*at:' || true
test -s "$ROOT/$OUT" && echo "wrote $OUT"
