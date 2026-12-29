#!/usr/bin/env python3
"""Check the fusion priority file (step 3.1.2).

Loads ``config/fusion.yaml`` and fails if any field has no fallback, or if a
field has no sources. Prints ``rules OK`` when every field is well-formed.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FUSION = os.path.join(ROOT, "config", "fusion.yaml")


def main():
    try:
        import yaml
    except ImportError:
        print("check_rules: PyYAML is required (pip install pyyaml)", file=sys.stderr)
        return 1

    with open(FUSION, "r", encoding="utf-8") as fh:
        config = yaml.safe_load(fh)

    fields = config.get("fields", {})
    if not fields:
        print("check_rules: no fields found in %s" % FUSION, file=sys.stderr)
        return 1

    problems = []
    for name, spec in fields.items():
        if not isinstance(spec, dict):
            problems.append("field %s: not a mapping" % name)
            continue
        sources = spec.get("sources")
        fallback = spec.get("fallback")
        if not sources:
            problems.append("field %s: no sources" % name)
        if not fallback:
            problems.append("field %s: no fallback" % name)

    if problems:
        for p in problems:
            print("check_rules: %s" % p, file=sys.stderr)
        return 1

    print("rules OK (%d fields, all have sources and a fallback)" % len(fields))
    return 0


if __name__ == "__main__":
    sys.exit(main())
