#!/usr/bin/env python3
"""Check config/fusion.yaml (step 3.1.2).

Loads the fusion rules and fails if any field is missing a fallback.
Prints 'rules OK' when every field has sources and a fallback.
PyYAML is used if present; otherwise a small parser reads the simple
structure of fusion.yaml.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FUSION = os.path.join(ROOT, "config", "fusion.yaml")


def load_rules(path):
    with open(path) as fh:
        text = fh.read()
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text)
        return data
    except Exception:
        # Fallback: parse the top-level `fields:` block into a dict.
        # Field names are indented two spaces under `fields:`; their
        # `sources:` and `fallback:` lines are indented four spaces.
        fields = {}
        current = None
        for line in text.splitlines():
            s = line.rstrip()
            if not s or s.lstrip().startswith("#"):
                continue
            stripped = s.strip()
            if stripped.startswith("fields:"):
                continue
            indent = len(s) - len(s.lstrip())
            if indent == 2 and stripped.endswith(":") and ":" in stripped:
                current = stripped[:-1].strip()
                fields[current] = {}
                continue
            if current is None:
                continue
            if stripped.startswith("sources:"):
                val = stripped.split(":", 1)[1].strip()
                items = [x.strip().strip("'\"") for x in val.strip("[]").split(",") if x.strip()]
                fields[current]["sources"] = items
            elif stripped.startswith("fallback:"):
                fields[current]["fallback"] = stripped.split(":", 1)[1].strip()
        return {"fields": fields}


def main():
    data = load_rules(FUSION)
    fields = data.get("fields", {})
    if not fields:
        print("rules FAIL: no fields found in", FUSION)
        return 1
    problems = []
    for name, rule in fields.items():
        if "sources" not in rule or not rule["sources"]:
            problems.append(f"{name}: no sources")
        if "fallback" not in rule or not rule["fallback"]:
            problems.append(f"{name}: no fallback")
    if problems:
        print("rules FAIL: " + "; ".join(problems))
        return 1
    print("rules OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
