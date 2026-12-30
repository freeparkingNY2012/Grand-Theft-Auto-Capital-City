#!/usr/bin/env python3
"""Fail when a GDScript file uses a reserved word where an identifier must be.

Why this exists (issue #154, PR #150): `tools/ready.sh` [4/6] parses every
tracked `.gd` with gdtoolkit's `gdparse`, and `gdparse` accepts

    static func _class_bucket(buckets: Dictionary, class_order: Array,
                              class_name: String) -> Dictionary:

Godot does not: `SCRIPT ERROR: Parse Error: Expected parameter name.` was
proved on the runner by the negative control in `.github/workflows/ci.yml`
(run 52641034396, res://_gdcheck_negative.gd:14). So a sandbox session, which
has no Godot binary (docs/SANDBOX.md), could not see the error at all before
this script.

It is a scanner, not a parser: it checks the identifier slot after `func`,
`var`, `const`, `signal` and `enum`, and every parameter name inside a
function signature. It never claims a file is valid GDScript — the engine
decides that, and ci runs the engine.

Usage:
    python3 tools/check_identifiers.py [path ...]      # default: git ls-files '*.gd'
    python3 tools/check_identifiers.py --self-test     # prove it can fail
"""

from __future__ import annotations

import re
import subprocess
import sys

# GDScript keywords that cannot be identifiers (Godot 4.x `GDScriptTokenizerText`
# reserved words plus the annotations-as-words that are still keywords).
RESERVED = {
    "as", "await", "break", "breakpoint", "class", "class_name", "const",
    "continue", "elif", "else", "enum", "extends", "for", "func", "if", "in",
    "is", "match", "namespace", "not", "or", "pass", "preload", "return",
    "self", "signal", "static", "super", "trait", "var", "void", "when",
    "while", "yield",
}

FUNC_RE = re.compile(r"\bfunc\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*\((?P<args>[^)]*)\)")
DECL_RE = re.compile(r"^\s*(?P<kind>var|const|signal|enum)\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)")
COMMENT_RE = re.compile(r"#.*$")


def strip_comment(line: str) -> str:
    """Drop a trailing '#' comment, ignoring '#' inside quotes."""
    out, quote = [], ""
    for ch in line:
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch == "#":
            break
        out.append(ch)
    return "".join(out)


def param_names(args: str) -> list[str]:
    names = []
    for part in args.split(","):
        part = part.strip()
        if not part:
            continue
        part = re.sub(r"^[A-Za-z_][A-Za-z0-9_]*\s*=\s*", "", part)  # default value
        match = re.match(r"^(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*(:|$)", part)
        if match:
            names.append(match.group("name"))
    return names


def scan_source(text: str) -> list[str]:
    problems: list[str] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = strip_comment(raw)
        match = FUNC_RE.search(line)
        if match:
            if match.group("name") in RESERVED:
                problems.append(f"line {number}: func name `{match.group('name')}` is a reserved word")
            for name in param_names(match.group("args")):
                if name in RESERVED:
                    problems.append(f"line {number}: parameter `{name}` is a reserved word")
        decl = DECL_RE.match(line)
        if decl and decl.group("name") in RESERVED:
            problems.append(f"line {number}: {decl.group('kind')} name `{decl.group('name')}` is a reserved word")
    return problems


def tracked_gd_files() -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files", "*.gd"], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return []
    return [path for path in out.stdout.split() if path]


def main(argv: list[str]) -> int:
    paths = argv
    if not paths:
        paths = tracked_gd_files()
    total = 0
    for path in paths:
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                problems = scan_source(handle.read())
        except OSError as error:
            print(f"cannot read {path}: {error}", file=sys.stderr)
            return 2
        for problem in problems:
            print(f"RESERVED: {path}:{problem}")
        total += len(problems)
    print(f"identifiers: {len(paths)} file(s) scanned, {total} reserved-word identifier(s)")
    return 1 if total else 0


SELF_TEST_BROKEN = """extends Node
static func _class_bucket(buckets: Dictionary, class_order: Array, class_name: String) -> Dictionary:
\treturn buckets
"""

SELF_TEST_CLEAN = """extends Node
static func _class_bucket(buckets: Dictionary, class_order: Array, bucket_class: String) -> Dictionary:
\tclass_order.append(bucket_class)
\treturn buckets
"""


def self_test() -> int:
    broken = scan_source(SELF_TEST_BROKEN)
    clean = scan_source(SELF_TEST_CLEAN)
    print(f"self-test: reserved-word parameter detected -> {broken}")
    print(f"self-test: renamed parameter detected -> {clean}")
    if not broken or clean:
        print("SELF-TEST FAILED: the scanner cannot tell the two files apart")
        return 1
    print("SELF-TEST OK: the scanner fails on the construct gdparse accepts")
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        raise SystemExit(self_test())
    raise SystemExit(main([arg for arg in sys.argv[1:]]))
