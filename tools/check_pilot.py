#!/usr/bin/env python3
"""Check that every must_contain landmark in config/pilot.yaml lies inside the box.

Usage: python3 tools/check_pilot.py [path/to/pilot.yaml]
Prints "pilot box OK" and exits 0 when every landmark is inside; otherwise prints
each failure and exits 1.

No third-party YAML library is used: PyYAML is not installed in the agent sandbox,
and the file has one fixed shape (a scalar, a four-key block, and a list of inline
maps). This parser is deliberately strict so a shape change is an error, not a
silent pass.
"""
from __future__ import annotations

import math
import re
import sys

DEFAULT_PATH = "config/pilot.yaml"

SCALAR_RE = re.compile(r"^([A-Za-z_][\w]*):\s*(\S(?:.*\S)?)\s*$")
POINT_RE = re.compile(
    r"^\s*-\s*\{\s*name:\s*(?P<name>[A-Za-z0-9_]+)\s*,"
    r"\s*lon:\s*(?P<lon>-?\d+(?:\.\d+)?)\s*,"
    r"\s*lat:\s*(?P<lat>-?\d+(?:\.\d+)?)\s*\}\s*$"
)


def parse(path: str) -> tuple[str, dict[str, float], list[dict[str, object]]]:
    name = ""
    bounds: dict[str, float] = {}
    points: list[dict[str, object]] = []
    section = ""
    with open(path, encoding="utf-8") as fh:
        for number, raw in enumerate(fh, start=1):
            line = raw.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            indent = len(line) - len(line.lstrip())
            stripped = line.strip()
            if indent == 0:
                section = stripped.rstrip(":")
                match = SCALAR_RE.match(stripped)
                if section == "name":
                    name = match.group(2) if match else ""
                continue
            if section == "bounds_wgs84":
                match = SCALAR_RE.match(stripped)
                if not match:
                    raise SystemExit(f"{path}:{number}: cannot read bounds line: {stripped!r}")
                bounds[match.group(1)] = float(match.group(2))
            elif section == "must_contain":
                match = POINT_RE.match(line)
                if not match:
                    raise SystemExit(f"{path}:{number}: cannot read landmark line: {stripped!r}")
                points.append(
                    {
                        "name": match.group("name"),
                        "lon": float(match.group("lon")),
                        "lat": float(match.group("lat")),
                    }
                )
            else:
                raise SystemExit(f"{path}:{number}: unexpected section {section!r}")
    missing = {"west", "east", "south", "north"} - set(bounds)
    if missing:
        raise SystemExit(f"{path}: bounds_wgs84 is missing {sorted(missing)}")
    if not points:
        raise SystemExit(f"{path}: must_contain has no landmarks")
    return name, bounds, points


def size_km(bounds: dict[str, float]) -> tuple[float, float]:
    """Approximate width and height of the box in km (equirectangular, mid-latitude)."""
    lat_mid = math.radians((bounds["north"] + bounds["south"]) / 2.0)
    km_per_deg_lat = 111.32
    km_per_deg_lon = 111.32 * math.cos(lat_mid)
    width = (bounds["east"] - bounds["west"]) * km_per_deg_lon
    height = (bounds["north"] - bounds["south"]) * km_per_deg_lat
    return width, height


def main(argv: list[str]) -> int:
    path = argv[0] if argv else DEFAULT_PATH
    name, bounds, points = parse(path)
    failed = []
    for point in points:
        lon = point["lon"]
        lat = point["lat"]
        if not (bounds["west"] <= lon <= bounds["east"] and bounds["south"] <= lat <= bounds["north"]):
            failed.append(point)
    width, height = size_km(bounds)
    print(f"{path}: {name} {width:.2f} km x {height:.2f} km, {len(points)} landmarks")
    for point in points:
        mark = "OUT" if point in failed else "in "
        print(f"  {mark} {point['name']}: lon {point['lon']:.4f}, lat {point['lat']:.4f}")
    if failed:
        print(f"pilot box FAILED: {len(failed)} landmark(s) outside the box")
        return 1
    print("pilot box OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
