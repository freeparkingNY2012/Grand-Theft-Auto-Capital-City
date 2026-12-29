#!/usr/bin/env python3
"""Check the fusion priority file: every field must have a fallback.

Loads config/fusion.yaml (PyYAML is not installed, so a small built-in parser
reads the fixed shape: top-level field -> sources list + fallback value).
Fails (exit 1) if any field has no `fallback` key.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FUSION = os.path.join(ROOT, "config", "fusion.yaml")


def parse_fusion(path):
    """Return {field: {"sources": [...], "fallback": value_or_None}}."""
    rules = {}
    current = None
    with open(path) as fh:
        for raw in fh:
            line = raw.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            if line.startswith(" "):
                indent = len(line) - len(line.lstrip(" "))
                if current is not None:
                    m = re.match(r"^\s*fallback:\s*(.*)$", line)
                    if m:
                        rules[current]["fallback"] = m.group(1).strip()
                    elif line.strip().startswith("-"):
                        rules[current]["sources"].append(line.strip().lstrip("-").strip())
            else:
                m = re.match(r"^(\w+):\s*$", line)
                if m:
                    current = m.group(1)
                    rules[current] = {"sources": [], "fallback": None}
    return rules


def main():
    rules = parse_fusion(FUSION)
    if not rules:
        print("rules FAIL: no fields found", file=sys.stderr)
        sys.exit(1)
    missing = [f for f, r in rules.items() if r["fallback"] is None]
    if missing:
        print(f"rules FAIL: fields without a fallback: {missing}", file=sys.stderr)
        sys.exit(1)
    print("rules OK")


if __name__ == "__main__":
    main()
