#!/usr/bin/env python3
"""Check that every landmark in config/pilot.yaml sits inside the pilot box.

Usage: python3 tools/check_pilot.py
Prints "pilot box OK" and exits 0 when every must_contain point is inside
bounds_wgs84. Prints the offending landmarks and exits 1 otherwise.

PyYAML is used when it is importable. It is not installed in every
environment (the sandbox's system python3 has no yaml module), so a small
parser for exactly the two shapes this file uses is the fallback: a
"key: number" block under bounds_wgs84, and "- { name: x, lon: y, lat: z }"
lines under must_contain. The fallback prints which path it took, so a log
line or CI log always says which one ran.
"""

from __future__ import annotations

import re
import sys

PILOT = "config/pilot.yaml"


def _parse_with_yaml(text: str) -> dict:
    import yaml  # noqa: PLC0415 - optional dependency, imported only when available

    return yaml.safe_load(text)


def _parse_without_yaml(text: str) -> dict:
    """Parse the subset of YAML that config/pilot.yaml uses."""
    out: dict = {"bounds_wgs84": {}, "must_contain": []}
    section = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if not line.startswith((" ", "\t")):  # top-level key
            section = line.strip().rstrip(":")
            if section != "bounds_wgs84" and section != "must_contain":
                section = None
            continue
        if section == "bounds_wgs84":
            key, _, value = line.strip().partition(":")
            out["bounds_wgs84"][key.strip()] = float(value)
        elif section == "must_contain":
            entry = line.strip().lstrip("-").strip().strip("{}").strip()
            point = {}
            for part in re.split(r",\s*", entry):
                key, _, value = part.partition(":")
                key = key.strip()
                value = value.strip()
                point[key] = value if key == "name" else float(value)
            if point:
                out["must_contain"].append(point)
    return out


def load_pilot(path: str = PILOT) -> tuple[dict, str]:
    """Return (pilot data, name of the parser that was used)."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    try:
        return _parse_with_yaml(text), "pyyaml"
    except ImportError:
        return _parse_without_yaml(text), "built-in fallback"


def main() -> int:
    try:
        pilot, parser = load_pilot()
    except OSError as exc:
        print(f"check_pilot: cannot read {PILOT}: {exc}", file=sys.stderr)
        return 1

    bounds = pilot["bounds_wgs84"]
    west, east = float(bounds["west"]), float(bounds["east"])
    south, north = float(bounds["south"]), float(bounds["north"])
    print(f"check_pilot: parser={parser}")
    print(f"check_pilot: box west {west} east {east} south {south} north {north}")

    points = pilot["must_contain"]
    if not points:
        print("check_pilot: must_contain is empty", file=sys.stderr)
        return 1

    outside = []
    for point in points:
        name, lon, lat = point["name"], float(point["lon"]), float(point["lat"])
        inside = west <= lon <= east and south <= lat <= north
        print(f"check_pilot: {name:18s} lon {lon:10.4f} lat {lat:9.4f} {'inside' if inside else 'OUTSIDE'}")
        if not inside:
            outside.append(name)

    if outside:
        print(f"pilot box BAD: outside the box: {', '.join(outside)}", file=sys.stderr)
        return 1
    print("pilot box OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
