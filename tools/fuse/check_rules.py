#!/usr/bin/env python3
"""Validate config/fusion.yaml (step 3.1.2).

Fails when a field has no fallback, when an order is empty, when an order names
an unknown source, when PROC appears in an order (PROC is a fallback, not a
source), or when a field from the backlog list is missing.

Prints "rules OK" and exits 0 when the file is sound; prints what is wrong and
exits 1 otherwise. No third-party module is required: PyYAML is used when it is
installed, otherwise a small parser for the shape this file uses.

Usage: python3 tools/fuse/check_rules.py [--rules config/fusion.yaml]
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "config" / "fusion.yaml"

# The fields the backlog names for step 3.1.1.
REQUIRED_FIELDS = ["height", "levels", "lanes", "name", "road_class"]


def _parse_inline_list(text: str):
    body = text.strip()
    if body.startswith("[") and body.endswith("]"):
        body = body[1:-1]
    return [item.strip().strip("\"'") for item in body.split(",") if item.strip()]


def parse_fallback(text: str) -> dict:
    """Parse the subset of YAML used by config/fusion.yaml."""
    doc = {"fields": {}}
    section = None
    field = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        stripped = line.strip()

        if indent == 0:
            field = None
            key, _, value = stripped.partition(":")
            key = key.strip()
            if key == "fields":
                section = "fields"
                continue
            section = None
            value = value.strip()
            if value.startswith("["):
                doc[key] = _parse_inline_list(value)
            else:
                doc[key] = value if value else {}
        elif section == "fields":
            if indent == 2:
                field = stripped.rstrip(":")
                doc["fields"][field] = {}
                continue
            if field and ":" in stripped:
                key, _, value = stripped.partition(":")
                key = key.strip()
                value = value.strip().strip("\"'")
                if key == "order":
                    doc["fields"][field][key] = _parse_inline_list(value)
                else:
                    doc["fields"][field][key] = value
    return doc


def load(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
    except ImportError:
        return parse_fallback(text)
    return yaml.safe_load(text) or {}


def check(doc: dict) -> list:
    problems = []
    known = doc.get("known_sources") or []
    if not isinstance(known, list) or not known:
        return ["known_sources is missing or empty"]
    known = [str(s) for s in known]
    if "PROC" not in known:
        problems.append("known_sources does not contain PROC")

    fields = doc.get("fields") or {}
    if not isinstance(fields, dict) or not fields:
        return problems + ["fields is missing or empty"]

    for name in REQUIRED_FIELDS:
        if name not in fields:
            problems.append(f"field {name} is missing")

    for name, rule in fields.items():
        if not isinstance(rule, dict):
            problems.append(f"field {name} is not a mapping")
            continue
        order = rule.get("order")
        if not isinstance(order, list) or not order:
            problems.append(f"field {name} has no order")
        else:
            for source in order:
                if str(source) not in known:
                    problems.append(f"field {name} lists unknown source {source}")
                if str(source) == "PROC":
                    problems.append(f"field {name} lists PROC in its order; PROC is the fallback")
            if len(set(map(str, order))) != len(order):
                problems.append(f"field {name} repeats a source in its order")
        fallback = rule.get("fallback")
        if not fallback:
            problems.append(f"field {name} has no fallback")
        elif str(fallback) not in known:
            problems.append(f"field {name} has unknown fallback {fallback}")
        if not str(rule.get("fallback_rule", "")).strip():
            problems.append(f"field {name} has no fallback_rule")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rules", default=str(RULES))
    args = ap.parse_args(argv)

    path = Path(args.rules)
    if not path.is_file():
        print(f"missing {path}")
        return 1
    doc = load(path)
    problems = check(doc)
    if problems:
        print("rules FAIL:")
        for line in problems:
            print("  " + line)
        return 1
    fields = doc["fields"]
    print(f"{len(fields)} fields, sources {doc['known_sources']}")
    for name in sorted(fields):
        rule = fields[name]
        print(f"  {name}: {' > '.join(map(str, rule['order']))} -> {rule['fallback']}")
    print("rules OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
