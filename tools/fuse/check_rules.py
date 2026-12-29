#!/usr/bin/env python3
"""Step 3.1.2: load config/fusion.yaml; fail if any field has no fallback
(or no priority sources). Prints "rules OK" and exits 0 when all pass."""

import re
import sys
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent.parent / "config" / "fusion.yaml"


def load(path=PATH):
    text = path.read_text()
    try:
        import yaml  # type: ignore

        return yaml.safe_load(text)["fields"]
    except ImportError:
        fields, current = {}, None
        for line in text.splitlines():
            m = re.match(r"^  (\w+):\s*$", line)
            if m:
                current = m.group(1)
                fields[current] = {}
                continue
            m = re.match(r"^    priority:\s*\[(.*)\]\s*$", line)
            if m and current:
                fields[current]["priority"] = [s.strip() for s in m.group(1).split(",") if s.strip()]
                continue
            m = re.match(r'^    fallback:\s*"(.*)"\s*$', line)
            if m and current:
                fields[current]["fallback"] = m.group(1)
        return fields


def main():
    fields = load()
    problems = []
    for name, rule in sorted(fields.items()):
        if not rule.get("priority"):
            problems.append(f"{name}: no priority sources")
        if not rule.get("fallback"):
            problems.append(f"{name}: no fallback")
    if problems:
        print("rules FAIL:", "; ".join(problems))
        return 1
    print("rules OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
