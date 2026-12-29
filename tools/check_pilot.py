#!/usr/bin/env python3
"""Check every must_contain point in config/pilot.yaml is inside its box.

Uses PyYAML if installed; otherwise falls back to a small stdlib parser for
the exact shape of config/pilot.yaml (no third-party module required).
Exit 0 and print "pilot box OK" on success; exit 1 otherwise.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "config" / "pilot.yaml"


def parse_fallback(text):
    data = {"bounds_wgs84": {}, "must_contain": []}
    section = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        stripped = line.strip()
        if not line.startswith((" ", "\t", "-")):
            section = stripped.rstrip(":") if stripped.endswith(":") else None
            continue
        if section == "bounds_wgs84":
            m = re.match(r"^([a-z_]+):\s*(-?\d+(?:\.\d+)?)\s*$", stripped)
            if m:
                data["bounds_wgs84"][m.group(1)] = float(m.group(2))
        elif section == "must_contain" and stripped.startswith("-"):
            item = {}
            body = stripped.lstrip("- ").strip().strip("{}")
            for key, value in re.findall(r"([a-z_]+):\s*([^,}]+)", body):
                item[key] = value.strip().strip("\"'")
            if item:
                data["must_contain"].append(item)
    return data


def load_pilot(path):
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
    except ImportError:
        return parse_fallback(text)
    return yaml.safe_load(text)


def main():
    if not PILOT.is_file():
        print(f"missing file: {PILOT}")
        return 1
    doc = load_pilot(PILOT)
    bounds = doc.get("bounds_wgs84", {})
    try:
        west, east = float(bounds["west"]), float(bounds["east"])
        south, north = float(bounds["south"]), float(bounds["north"])
    except (KeyError, TypeError, ValueError):
        print(f"bad bounds_wgs84 in {PILOT}: {bounds!r}")
        return 1
    points = doc.get("must_contain", [])
    if not points:
        print("no must_contain points in config/pilot.yaml")
        return 1
    failures = []
    for p in points:
        try:
            lon, lat = float(p["lon"]), float(p["lat"])
        except (KeyError, TypeError, ValueError):
            failures.append(f"{p.get('name', '?')}: bad lon/lat {p!r}")
            continue
        if not (west <= lon <= east and south <= lat <= north):
            failures.append(f"{p.get('name', '?')}: ({lon}, {lat}) outside box")
    if failures:
        for f in failures:
            print(f)
        return 1
    print("pilot box OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
