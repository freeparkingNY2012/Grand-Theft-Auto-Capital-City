#!/usr/bin/env python3
"""Validate config/fusion.yaml (step 3.1.2).

Fails (exit 1, listing every problem) if any of the five fields is missing,
has an empty source list, names an unknown source, lists PROC among its
sources, or has no fallback. Prints "rules OK" and exits 0 otherwise.

Loads YAML with PyYAML when available; otherwise falls back to a small
stdlib parser for exactly the shape config/fusion.yaml uses (fields ->
field -> sources list + fallback scalar).

Run: python3 tools/fuse/check_rules.py [path-to-fusion.yaml]
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / "config" / "fusion.yaml"
REQUIRED_FIELDS = ["height", "levels", "lanes", "name", "road_class"]
KNOWN_SOURCES = {"OSM", "TIGER", "COUNTY", "DEM", "AERIAL", "PROC"}


def load_rules(path):
    text = Path(path).read_text(encoding="utf-8")
    try:
        import yaml

        data = yaml.safe_load(text)
        return data["fields"]
    except ImportError:
        return parse_subset(text)


def parse_subset(text):
    fields = {}
    current = None
    in_sources = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        m_field = re.match(r"^  ([A-Za-z_]+):\s*$", line)
        if m_field:
            current = m_field.group(1)
            fields[current] = {"sources": [], "fallback": None}
            in_sources = False
            continue
        if current is None:
            continue
        if re.match(r"^    sources:\s*$", line):
            in_sources = True
            continue
        if in_sources:
            m_item = re.match(r"^      -\s*(\S+)\s*$", line)
            if m_item:
                fields[current]["sources"].append(m_item.group(1))
                continue
            in_sources = False
        m_fb = re.match(r"^    fallback:\s*(\S+)\s*$", line)
        if m_fb:
            fields[current]["fallback"] = m_fb.group(1)
    return fields


def check(fields):
    problems = []
    for field in REQUIRED_FIELDS:
        if field not in fields:
            problems.append(f"{field}: missing entirely")
            continue
        entry = fields[field] or {}
        sources = entry.get("sources") or []
        if not sources:
            problems.append(f"{field}: empty source list")
        for src in sources:
            if src not in KNOWN_SOURCES:
                problems.append(f"{field}: unknown source {src!r}")
            if src == "PROC":
                problems.append(f"{field}: PROC must be the fallback, not a listed source")
        fallback = entry.get("fallback")
        if not fallback:
            problems.append(f"{field}: no fallback")
        elif fallback not in KNOWN_SOURCES:
            problems.append(f"{field}: unknown fallback {fallback!r}")
    return problems


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    try:
        fields = load_rules(path)
    except (OSError, KeyError, ValueError) as exc:
        print(f"rules FAIL: cannot load {path}: {exc}")
        return 1
    problems = check(fields)
    if problems:
        print("rules FAIL:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    print("rules OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
