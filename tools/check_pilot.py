#!/usr/bin/env python3
"""Check every must_contain point in config/pilot.yaml is inside the pilot box.

Stdlib only: PyYAML is not installed in every environment (verified absent in
the 2026-12-29 sandbox), so this parses the small, fixed pilot.yaml shape
with regexes instead of a YAML library. Prints `pilot box OK` and exits 0
when all points are inside; otherwise prints the failures and exits 1.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "config" / "pilot.yaml"


def parse_pilot(text):
    bounds = {}
    in_bounds = False
    points = []
    for line in text.splitlines():
        if line.startswith("bounds_wgs84:"):
            in_bounds = True
            continue
        if in_bounds:
            m = re.match(r"\s+(west|east|south|north):\s*(-?[\d.]+)", line)
            if m:
                bounds[m.group(1)] = float(m.group(2))
                continue
            if line.strip() and not line.startswith((" ", "\t")):
                in_bounds = False
        m = re.search(
            r"name:\s*(\S+).*?lon:\s*(-?[\d.]+).*?lat:\s*(-?[\d.]+)", line
        )
        if m and "must_contain" not in line:
            points.append((m.group(1), float(m.group(2)), float(m.group(3))))
    return bounds, points


def main():
    bounds, points = parse_pilot(PILOT.read_text())
    missing = [k for k in ("west", "east", "south", "north") if k not in bounds]
    if missing:
        print(f"pilot box FAIL: missing bounds {missing}")
        return 1
    failures = [
        f"{name} ({lon}, {lat}) outside box"
        for name, lon, lat in points
        if not (bounds["west"] <= lon <= bounds["east"]
                and bounds["south"] <= lat <= bounds["north"])
    ]
    if failures:
        print("pilot box FAIL:")
        for f in failures:
            print(f"  {f}")
        return 1
    print("pilot box OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
