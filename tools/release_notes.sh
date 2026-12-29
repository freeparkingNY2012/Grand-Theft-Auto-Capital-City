#!/usr/bin/env bash
# Prints the markdown body for a preview pre-release. See docs/RELEASES.md.
# Usage: tools/release_notes.sh <tag> [png_dir]
# Reads the standard GITHUB_* environment variables when the workflow sets them.
set -euo pipefail
TAG="${1:?usage: tools/release_notes.sh <tag> [png_dir]}"
PNG_DIR="${2:-out/preview}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SHA="$(git -C "$ROOT" rev-parse HEAD 2>/dev/null || echo unknown)"
SHORT="$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo unknown)"
BRANCH="${GITHUB_REF_NAME:-$(git -C "$ROOT" rev-parse --abbrev-ref HEAD)}"
RUN_URL=""
if [ -n "${GITHUB_SERVER_URL:-}" ] && [ -n "${GITHUB_REPOSITORY:-}" ]; then
  RUN_URL="$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/${GITHUB_RUN_ID:-}"
fi
SCENES="$(grep -v -e '^[[:space:]]*#' -e '^[[:space:]]*$' "$ROOT/tools/preview_scenes.txt" | awk '{print "  - `game/" $1 "` -> `" $2 ".png`"}')"
PNGS="$(cd "$PNG_DIR" 2>/dev/null && ls -1 *.png 2>/dev/null | sed 's/^/  - /' || true)"

cat <<EOF
Preview ${TAG#preview-} — step 0.4.4 — first engine render of the placeholder scene

## Task
- Backlog step **0.4.4** (publish the first preview), in \`backlog/BACKLOG.md\`.
- Rules followed: \`docs/RELEASES.md\`.
- Built from branch \`$BRANCH\`, commit \`$SHA\`.
EOF
if [ -n "$RUN_URL" ]; then echo "- Workflow run: $RUN_URL"; fi
cat <<EOF

## What you are looking at
The phase-0 placeholder scene, rendered by Godot 4.4.1 (Compatibility renderer) on a
GitHub runner under Xvfb with Mesa software rendering. The capture command is
\`tools/capture_previews.sh\`, which runs \`tools/shot.sh\` once per line of
\`tools/preview_scenes.txt\`:

$SCENES

Files attached:

$PNGS

The world in these captures is not map data. \`game/scripts/main.gd\` builds a seeded
grid of boxes (block_count 12 x 12, seed 20261229) on a flat ground plane, with one
directional light, a procedural sky and light fog. Real roads and buildings arrive in
phases 1 to 4.

## Known problems
- This is a placeholder scene: no real data, no textures, no street layout.
- Rendering is Mesa software rendering in CI, not the owner's GPU. Effects that need
  Forward+ (SSAO, SSIL, SDFGI, volumetric fog) are not in these images, and lighting
  and anti-aliasing here do not represent what the GPU machine produces.
- The preview tag points at the session branch commit that produced it. The session
  branch is merged to \`main\` by the owner's tooling; the tag is not moved afterwards.
- No frame-time measurement is made by this workflow. The bench is phase 14.

## Commit
\`$SHA\` (\`$SHORT\`)
EOF
