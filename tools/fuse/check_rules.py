#!/usr/bin/env python3
"""Check config/fusion.yaml (step 3.1.2): every field has at least one source and a fallback.

Usage: python3 tools/fuse/check_rules.py
Prints "rules OK" and exits 0, or lists the problems and exits 1.
The file is JSON, which is also valid YAML 1.2, so the standard json module reads it.
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RULES = os.path.join(ROOT, "config", "fusion.yaml")


def problems(rules: dict) -> list[str]:
    out = []
    fields = rules.get("fields")
    if not isinstance(fields, dict) or not fields:
        return ["no 'fields' mapping"]
    for name, spec in fields.items():
        if not isinstance(spec, dict):
            out.append(f"{name}: not a mapping")
            continue
        sources = spec.get("sources")
        if not isinstance(sources, list) or not sources:
            out.append(f"{name}: no sources")
        fallback = spec.get("fallback")
        if not isinstance(fallback, str) or not fallback.strip():
            out.append(f"{name}: no fallback")
    return out


def main() -> int:
    with open(RULES, encoding="utf-8") as fh:
        rules = json.load(fh)
    bad = problems(rules)
    if bad:
        for line in bad:
            print(f"check_rules: {line}")
        return 1
    print("rules OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
