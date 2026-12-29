#!/usr/bin/env python3
"""Report the ten largest features by extent in the pilot GeoJSON files.

Why: the pilot map has solid dark wedges that reach the frame at the right edge
and the bottom-right (docs/LOG.md NOTE 1.4.3). Guessing what they are is not
allowed, so this prints the facts: for each file, the ten features with the
largest bounding-box width and height, in metres, with their OSM id, type and
tags. A wedge that is one huge polygon shows up as one feature with a very large
extent; a wedge made of many small ones shows up as nothing unusual, which is
also an answer.

Usage: python3 tools/data/largest.py [--roads PATH] [--buildings PATH] [--top 10]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

MID_LAT = 38.892  # pilot-box middle, for the longitude scale
M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0 * math.cos(math.radians(MID_LAT))


def points_of(geometry):
    kind = geometry.get("type")
    if kind == "LineString":
        yield from geometry["coordinates"]
    elif kind == "Polygon":
        for ring in geometry["coordinates"]:
            yield from ring
    elif kind == "MultiPolygon":
        for polygon in geometry["coordinates"]:
            for ring in polygon:
                yield from ring


def extent_m(geometry):
    pts = list(points_of(geometry))
    if not pts:
        return 0.0, 0.0
    lons = [p[0] for p in pts]
    lats = [p[1] for p in pts]
    return ((max(lons) - min(lons)) * M_PER_DEG_LON,
            (max(lats) - min(lats)) * M_PER_DEG_LAT)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roads", default=str(ROOT / "data/clean/roads.geojson"))
    parser.add_argument("--buildings", default=str(ROOT / "data/clean/buildings.geojson"))
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--json", default=None, help="also write the table here as JSON")
    args = parser.parse_args()

    rows = []
    for label, path in (("road", args.roads), ("building", args.buildings)):
        path = Path(path)
        if not path.is_file():
            print(f"largest: no {path} (nothing to measure for {label})")
            continue
        features = json.loads(path.read_text(encoding="utf-8")).get("features", [])
        measured = []
        for feature in features:
            width, height = extent_m(feature["geometry"])
            measured.append((max(width, height), width, height, feature))
        measured.sort(key=lambda row: row[0], reverse=True)
        print(f"largest: {label}s: {len(measured)} features, ten largest by extent")
        for _, width, height, feature in measured[: args.top]:
            props = feature.get("properties") or {}
            osm = f"{props.get('osm_type', '?')}/{props.get('osm_id', '?')}"
            tags = " ".join(f"{k}={props[k]}" for k in ("highway", "building", "name")
                            if props.get(k))
            print(f"largest:   {osm:16s} {width:8.1f} m x {height:6.1f} m  {tags}")
            rows.append({"kind": label, "osm": osm,
                         "width_m": round(width, 1), "height_m": round(height, 1),
                         "tags": tags})
    if args.json:
        Path(args.json).write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
        print(f"largest: wrote {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
