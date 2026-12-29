#!/usr/bin/env python3
"""Check config/fusion.yaml (step 3.1.2): every field needs a fallback.

Usage: python3 tools/fuse/check_rules.py  -> prints "rules OK", exit 0.
Uses PyYAML when importable, else a small parser for this file's shape
(the sandbox python3 has no yaml module; canonical check_pilot does the same).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "config" / "fusion.yaml"
REQUIRED = ("height", "levels", "lanes", "name", "road_class")


def load_fields(text: str) -> dict:
    try:
        import yaml  # noqa: PLC0415
        data = yaml.safe_load(text)
        return data.get("fields", {})
    except ImportError:
        fields: dict = {}
        current = None
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].rstrip()
            m = re.match(r"^  ([A-Za-z_]+):\s*$", line)
            if m:
                current = m.group(1)
                fields[current] = {}
                continue
            m = re.match(r"^    fallback:\s*(\S+)\s*$", line)
            if m and current:
                fields[current]["fallback"] = m.group(1)
        return fields


def main() -> int:
    if not PATH.is_file():
        print(f"check_rules: no {PATH}", file=sys.stderr)
        return 1
    fields = load_fields(PATH.read_text(encoding="utf-8"))
    bad = []
    for name in REQUIRED:
        entry = fields.get(name) or {}
        if not str(entry.get("fallback", "")).strip():
            bad.append(name)
    if bad:
        print(f"check_rules: fields with no fallback: {', '.join(bad)}",
              file=sys.stderr)
        return 1
    print("rules OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
