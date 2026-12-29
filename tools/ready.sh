#!/usr/bin/env bash
# Run before every push. Ends with READY or exits non-zero with the reason.
# [1/5] accepts main, an Arena session branch (arena/*, pinned by the sandbox,
# merged to main by pull request), or a detached CI checkout (CI=true, where
# actions/checkout leaves HEAD detached). See issue #1.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export GODOT="${GODOT:-tools/bin/godot}"

echo "[1/5] on branch main (or an Arena session branch, or CI)"
BRANCH_NAME="$(git branch --show-current)"
case "$BRANCH_NAME" in
  main|arena/*) ;;
  "")
    if [ "${CI:-}" != "true" ]; then
      echo "NOT READY: detached HEAD outside CI (not on main)"; exit 1
    fi
    ;;
  *) echo "NOT READY: you are not on main or an Arena session branch ($BRANCH_NAME)"; exit 1 ;;
esac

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
if [ -x "$GODOT" ] || command -v "$GODOT" >/dev/null 2>&1; then
  tools/shot.sh game/scenes/Main.tscn out/preview/ready_check.png 10 >/dev/null
  test -s out/preview/ready_check.png || { echo "NOT READY: main scene did not render"; exit 1; }
else
  echo "    skipped: no Godot at $GODOT (set GODOT=/path/to/godot)"
fi

echo "[5/5] working tree is what you think it is"
git status --short

echo "READY"
