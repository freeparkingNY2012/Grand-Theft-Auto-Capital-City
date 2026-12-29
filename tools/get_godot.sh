#!/usr/bin/env bash
# Downloads Godot 4.4.1 (stable, Linux x86_64) into tools/bin/godot. tools/bin is git-ignored.
# Safe to run again: it skips the download if the right version is already there.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="4.4.1-stable"
URL="https://github.com/godotengine/godot/releases/download/${VERSION}/Godot_v${VERSION}_linux.x86_64.zip"
BIN="$ROOT/tools/bin/godot"
mkdir -p "$ROOT/tools/bin"
if [ -x "$BIN" ] && "$BIN" --version 2>/dev/null | grep -q '^4\.4\.1'; then
  echo "godot 4.4.1 already at $BIN"; exit 0
fi
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
curl -fsSL -o "$TMP/godot.zip" "$URL"
unzip -q -o "$TMP/godot.zip" -d "$TMP"
mv "$TMP/Godot_v${VERSION}_linux.x86_64" "$BIN"
chmod +x "$BIN"
"$BIN" --version
echo "installed $BIN"
