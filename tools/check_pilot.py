#!/usr/bin/env python3
"""Check that every must_contain landmark in config/pilot.yaml is inside the box.

PyYAML is not installed in this environment (pip is PEP 668-managed), so we read
the fixed-shape YAML in config/pilot.yaml with a tiny built-in parser. The four
bounds numbers and the landmark list are read from the file, not hardcoded.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PILOT = os.path.join(ROOT, "config", "pilot.yaml")


def parse_pilot(path):
    """Parse the simple pilot.yaml shape into (bounds, landmarks)."""
    bounds = {}
    landmarks = []
    section = None
    with open(path) as fh:
        for raw in fh:
            line = raw.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            if line.startswith("bounds_wgs84:"):
                section = "bounds"
                continue
            if line.startswith("must_contain:"):
                section = "landmarks"
                continue
            m = re.match(r"^\s*(\w+):\s*(-?\d+\.?\d*)\s*$", line)
            if section == "bounds" and m:
                bounds[m.group(1)] = float(m.group(2))
            elif section == "landmarks":
                m = re.match(
                    r"-\s*\{\s*name:\s*(\S+)\s*,\s*lon:\s*(-?\d+\.?\d*)\s*,\s*lat:\s*(-?\d+\.?\d*)\s*\}",
                    line,
                )
                if m:
                    landmarks.append(
                        {"name": m.group(1), "lon": float(m.group(2)), "lat": float(m.group(3))}
                    )
    return bounds, landmarks


def main():
    bounds, landmarks = parse_pilot(PILOT)
    if len(bounds) != 4:
        print(f"pilot box MISSING bounds (got {len(bounds)})", file=sys.stderr)
        sys.exit(1)
    problems = []
    for lm in landmarks:
        if not (bounds["west"] <= lm["lon"] <= bounds["east"]):
            problems.append(f"{lm['name']}: lon {lm['lon']} outside [{bounds['west']}, {bounds['east']}]")
        if not (bounds["south"] <= lm["lat"] <= bounds["north"]):
            problems.append(f"{lm['name']}: lat {lm['lat']} outside [{bounds['south']}, {bounds['north']}]")
    if problems:
        for p in problems:
            print(f"pilot box PROBLEM: {p}", file=sys.stderr)
        sys.exit(1)
    print("pilot box OK")


if __name__ == "__main__":
    main()
