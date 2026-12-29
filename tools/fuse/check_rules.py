#!/usr/bin/env python3
"""Check config/fusion.yaml (step 3.1.2): every field must have a fallback.

Prints "rules OK" and exits 0, or lists the fields with no fallback and exits 1.
Usage: python3 tools/fuse/check_rules.py [path]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def problems(rules: dict) -> list:
    bad = []
    fields = rules.get("fields")
    if not isinstance(fields, dict) or not fields:
        return ["no fields section"]
    for name, spec in sorted(fields.items()):
        fb = spec.get("fallback") if isinstance(spec, dict) else None
        if not isinstance(fb, dict) or not fb.get("src") or not fb.get("rule"):
            bad.append("%s has no fallback" % name)
        if isinstance(spec, dict) and not spec.get("sources"):
            bad.append("%s has no sources list" % name)
    return bad


def main(argv) -> int:
    path = Path(argv[0]) if argv else ROOT / "config" / "fusion.yaml"
    rules = json.loads(path.read_text(encoding="utf-8"))
    bad = problems(rules)
    if bad:
        print("rules BAD: " + "; ".join(bad))
        return 1
    print("rules OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
