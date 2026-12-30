#!/usr/bin/env bash
# Run before every push to main. Ends with READY or exits non-zero with the reason.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export GODOT="${GODOT:-tools/bin/godot}"

echo "[1/6] on branch main (or the session branch that will merge to main)"
BRANCH="$(git branch --show-current)"
case "$BRANCH" in
  main|arena/*|"") ;;  # "" = detached HEAD, e.g. a CI checkout
  *) echo "NOT READY: you are not on main (branch: $BRANCH)"; exit 1 ;;
esac
echo "    branch: ${BRANCH:-detached (CI)}"

echo "[2/6] tools and docs parse"
bash -n tools/*.sh
python3 -m py_compile $(find tools -name '*.py' 2>/dev/null) 2>/dev/null || true
python3 -m unittest discover -s tools/tests -t . 2>&1 | tail -3
python3 -m unittest discover -s tools/tests -t . >/dev/null 2>&1 \
  || { echo "NOT READY: tools/tests failed (run: python3 -m unittest discover -s tools/tests -t .)"; exit 1; }

echo "[3/6] backlog has no duplicate step ids"
DUP="$(grep -oE '^\s*- \[[ x]\] \*\*[0-9.]+\*\*' backlog/BACKLOG.md | sort | uniq -d || true)"
test -z "$DUP" || { echo "NOT READY: duplicate step ids: $DUP"; exit 1; }

echo "[4/6] every GDScript file parses"
# No Godot in the Arena sandbox (docs/SANDBOX.md), so a syntax error in a .gd file
# used to survive until CI ran. gdtoolkit's gdparse is a Python parser for
# GDScript and installs from PyPI, which the sandbox can reach:
#   python3 -m pip install --user --break-system-packages gdtoolkit
# It is a parser, not the engine: it proves a file parses, never that it runs.
# Absent gdparse it skips, the same way the render check below does.
GDPARSE="$(command -v gdparse || echo "$HOME/.local/bin/gdparse")"
if [ -x "$GDPARSE" ]; then
  BAD=0
  for f in $(git ls-files '*.gd'); do
    if ! ERR="$("$GDPARSE" "$f" 2>&1)"; then
      BAD=$((BAD + 1))
      echo "    PARSE ERROR: $f"
      echo "$ERR" | head -3 | sed 's/^/      /'
    fi
  done
  test "$BAD" -eq 0 || { echo "NOT READY: $BAD GDScript file(s) do not parse (see above)"; exit 1; }
  echo "    $(( $(git ls-files '*.gd' | wc -l) - BAD )) GDScript files parse"
else
  echo "    skipped: no gdparse (pip install --user --break-system-packages gdtoolkit)"
fi

# gdparse is a parser, not the engine, and it accepts a reserved word used as an
# identifier: road_mesh.gd:488 declared `class_name: String` as a parameter and
# printed a clean [4/6] while ci failed on "Parse Error: Expected parameter
# name." (PR #150, issue #154). This scanner catches that without Godot, so the
# sandbox sees the same failure the engine would. The engine stays the authority
# in ci (.github/workflows/ci.yml, step "GDScript parses, checked by the engine").
if [ -f tools/check_identifiers.py ]; then
  if ! IDERR="$(python3 tools/check_identifiers.py 2>&1)"; then
    echo "$IDERR"
    echo "NOT READY: a reserved word is used where an identifier must be (gdparse cannot see this)"
    exit 1
  fi
  echo "    $(echo "$IDERR" | tail -1)"
fi

echo "[5/6] main scene renders"
if [ -x "$GODOT" ] || command -v "$GODOT" >/dev/null 2>&1; then
  tools/shot.sh game/scenes/Main.tscn out/preview/ready_check.png 10 >/dev/null
  test -s out/preview/ready_check.png || { echo "NOT READY: main scene did not render"; exit 1; }
else
  echo "    skipped: no Godot at $GODOT (set GODOT=/path/to/godot)"
fi

echo "[6/6] working tree is what you think it is"
git status --short

echo "READY"
