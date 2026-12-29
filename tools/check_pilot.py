#!/usr/bin/env python3
"""Check that every must_contain landmark in config/pilot.yaml is inside the pilot box.

Uses PyYAML when installed; otherwise falls back to a small stdlib regex
parser for the exact pilot.yaml shape (bounds_wgs84 numbers and inline
must_contain entries). Prints "pilot box OK" and exits 0 when all points
are inside; prints the failures and exits 1 otherwise.
"""
import re
import sys
from pathlib import Path

PILOT = Path(__file__).resolve().parent.parent / "config" / "pilot.yaml"


def load_with_yaml(text):
    import yaml  # optional dependency

    data = yaml.safe_load(text)
    bounds = data["bounds_wgs84"]
    points = [(p["name"], float(p["lon"]), float(p["lat"])) for p in data["must_contain"]]
    return bounds, points


def load_with_regex(text):
    bounds = {}
    for key in ("west", "east", "south", "north"):
        m = re.search(rf"^\s+{key}:\s*(-?\d+(?:\.\d+)?)\s*$", text, re.M)
        if not m:
            raise ValueError(f"missing bounds_wgs84.{key}")
        bounds[key] = float(m.group(1))
    points = []
    for m in re.finditer(
        r"name:\s*([A-Za-z0-9_]+),\s*lon:\s*(-?\d+(?:\.\d+)?),\s*lat:\s*(-?\d+(?:\.\d+)?)",
        text,
    ):
        points.append((m.group(1), float(m.group(2)), float(m.group(3))))
    return bounds, points


def main():
    text = PILOT.read_text()
    try:
        bounds, points = load_with_yaml(text)
        parser = "yaml"
    except ImportError:
        bounds, points = load_with_regex(text)
        parser = "stdlib regex fallback (yaml not installed)"
    if not points:
        print("pilot box FAIL: no must_contain points found")
        return 1
    failures = [
        f"{name} ({lon}, {lat}) outside west={bounds['west']} east={bounds['east']} "
        f"south={bounds['south']} north={bounds['north']}"
        for name, lon, lat in points
        if not (bounds["west"] <= lon <= bounds["east"] and bounds["south"] <= lat <= bounds["north"])
    ]
    if failures:
        print("pilot box FAIL:")
        for line in failures:
            print("  " + line)
        return 1
    print(f"pilot box OK ({len(points)} landmarks inside, parser: {parser})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
