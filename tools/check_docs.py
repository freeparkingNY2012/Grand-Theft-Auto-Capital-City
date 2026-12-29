#!/usr/bin/env python3
"""Find markdown references to repository paths that do not exist.

Why: the docs are the only channel between agents, so a reference to a file that
is not there sends the next session looking for something that was never written.
`backlog/BACKLOG.md` is allowed to name files it is asking for; every other
markdown file must point at something that exists.

Usage:
    python3 tools/check_docs.py          # exit 1 if a non-backlog doc points at a missing file
    python3 tools/check_docs.py --all    # also print the backlog's forward references

Stdlib only.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".venv",
    "__pycache__",
    "out",
    "data",
    "node_modules",
    ".godot",
    "bin",
    ".mypy_cache",
    ".pytest_cache",
}
EXTENSIONS = "py|sh|gd|tscn|tres|md|yaml|yml|csv|json|txt|cfg|geojson|pbf"
REF = re.compile(rf"`([A-Za-z0-9_][A-Za-z0-9_./-]*\.(?:{EXTENSIONS}))`")
# Append-only logs quote the names they changed ("WORKFLOW.md said `LOG.md`"), so
# they are not navigation documents and are not link-checked.
SKIP_DOCS = {"docs/LOG.md"}
# The backlog is where work that does not exist yet is named on purpose.
FORWARD_REFERENCE_DOC = "backlog/BACKLOG.md"
# A line that marks its reference as future work, e.g.
#   written by `tools/pack/compile.py` (phase 3, not written yet)
# is a forward reference too, and allowed outside the backlog.
FORWARD_MARKER = re.compile(r"\(phase\s+\d|not written yet|does not exist yet", re.I)


def markdown_files(root: Path):
    for path in sorted(root.rglob("*.md")):
        parts = set(path.relative_to(root).parts)
        if parts & SKIP_DIRS:
            continue
        yield path


def collect(root: Path):
    """Return (references, missing_outside_backlog, missing_in_backlog).

    references maps a referenced path to the set of markdown files naming it.
    """
    references: dict[str, set[str]] = {}
    for doc in markdown_files(root):
        rel_doc = doc.relative_to(root).as_posix()
        if rel_doc in SKIP_DOCS:
            continue
        text = doc.read_text(encoding="utf-8", errors="ignore")
        for line in text.splitlines():
            marked_forward = bool(FORWARD_MARKER.search(line))
            for match in REF.finditer(line):
                doc_name = rel_doc if not marked_forward else f"{rel_doc} (marked as future work)"
                references.setdefault(match.group(1), set()).add(doc_name)

    missing = {ref: docs for ref, docs in references.items() if not (root / ref).exists()}
    outside = {
        ref: docs
        for ref, docs in missing.items()
        if any(
            doc != FORWARD_REFERENCE_DOC and "(marked as future work)" not in doc
            for doc in docs
        )
    }
    inside = {ref: docs for ref, docs in missing.items() if ref not in outside}
    return references, outside, inside


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Check that markdown paths exist.")
    parser.add_argument("--root", default=".", help="repository root (default: .)")
    parser.add_argument("--all", action="store_true", help="also list backlog forward references")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    references, outside, inside = collect(root)
    print(f"{len(references)} distinct path references checked against {root}")

    if inside and args.all:
        print(f"\n{len(inside)} forward reference(s) only from {FORWARD_REFERENCE_DOC} (allowed):")
        for ref in sorted(inside):
            print(f"  {ref}")

    if outside:
        print(f"\nMISSING: {len(outside)} path(s) named by a doc that is not the backlog:")
        for ref in sorted(outside):
            print(f"  {ref}  <- {', '.join(sorted(outside[ref]))}")
        print("\ndocs: NOT OK")
        return 1

    print("docs: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
