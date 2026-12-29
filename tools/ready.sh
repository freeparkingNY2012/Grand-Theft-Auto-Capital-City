#!/usr/bin/env bash
# Run before every push to main. Ends with READY or exits non-zero with the reason.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export GODOT="${GODOT:-tools/bin/godot}"

echo "[1/5] on branch main (or the session branch that will merge to main)"
BRANCH="$(git branch --show-current)"
case "$BRANCH" in
  main|arena/*|"") ;;  # "" = detached HEAD, e.g. a CI checkout
  *) echo "NOT READY: you are not on main (branch: $BRANCH)"; exit 1 ;;
esac
echo "    branch: ${BRANCH:-detached (CI)}"

echo "[2/5] tools and docs parse"
bash -n tools/*.sh
python3 -m py_compile $(find tools -name '*.py' 2>/dev/null) 2>/dev/null || true
python3 -m unittest discover -s tools/tests -t . 2>&1 | tail -3
python3 -m unittest discover -s tools/tests -t . >/dev/null 2>&1 \
  || { echo "NOT READY: tools/tests failed (run: python3 -m unittest discover -s tools/tests -t .)"; exit 1; }

echo "[3/5] backlog has no duplicate step ids"
DUP="$(grep -oE '^\s*- \[[ x]\] \*\*[0-9.]+\*\*' backlog/BACKLOG.md | sort | uniq -d || true)"
test -z "$DUP" || { echo "NOT READY: duplicate step ids: $DUP"; exit 1; }

echo "[4/5] main scene renders"
RENDER_SKIPPED=0
if [ -x "$GODOT" ] || command -v "$GODOT" >/dev/null 2>&1; then
  tools/shot.sh game/scenes/Main.tscn out/preview/ready_check.png 10 >/dev/null
  test -s out/preview/ready_check.png || { echo "NOT READY: main scene did not render"; exit 1; }
else
  echo "    skipped: no Godot at $GODOT (set GODOT=/path/to/godot)"
  RENDER_SKIPPED=1
fi

echo "[5/5] working tree is what you think it is"
git status --short

if [ "$RENDER_SKIPPED" = 1 ]; then
  echo "READY (render check skipped, not verified this run)"
else
  echo "READY"
fi
