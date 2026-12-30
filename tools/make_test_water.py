#!/usr/bin/env python3
"""Write the synthetic water polygons that step 5.4.3's Check runs against.

Why this file exists: 5.4.3's Check is
`GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/water.png 60`
printing `PASS: WATER`, and the scene only prints that when
`data/clean/water.geojson` exists (`game/scripts/pilot_streamed.gd`,
`_build_water_polygons`). That file is produced by `tools/data/extract_water.py`
on a data runner from the real OSM extract, so a plain `ci` checkout has no water
at all and the step could never pass there. This script writes a stand-in with
the same shape.

Synthetic on purpose (D-016): the polygons are rectangles inside the pilot box
from `config/pilot.yaml`, not the Potomac. Every feature carries
`"src": "SYNTHETIC"` and the collection says so in `note`/`synthetic`, so nothing
downstream can mistake them for OSM. Same layout as the real extractor's output:
a GeoJSON FeatureCollection in WGS84 lon/lat with `mode: "water"`, the box, and
`properties` carrying `src`, `osm_id`, `osm_type` (this file uses `osm_type:
"synthetic"` and ids starting at 900001 so they cannot be confused with OSM ids).

Geometry is deliberately varied: a closed quad, a multipolygon of two rings, and
a triangle, plus one feature outside the box that the reader must clip away
(load_water clips each ring to the box this file carries, so the outside
feature contributes no ring and the Check prints polygons=4, not 5).

The output is git-ignored (`data/`) and rebuilt on demand, like the DCP1 pack
fixture and the DTM1 fixture tile.

Usage:
    python3 tools/make_test_water.py
    python3 tools/make_test_water.py --out data/clean/water.geojson --box config/pilot.yaml
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from check_pilot import load_pilot  # noqa: E402

DEFAULT_OUT = ROOT / "data" / "clean" / "water.geojson"
DEFAULT_BOX = ROOT / "config" / "pilot.yaml"


def ring(west: float, south: float, east: float, north: float) -> list:
    """A closed rectangle ring, counter-clockwise, first point repeated."""
    return [[west, south], [east, south], [east, north], [west, north], [west, south]]


def build_features(bounds: dict) -> list[dict]:
    """Three water features inside `bounds` and one outside it."""
    west = float(bounds["west"])
    east = float(bounds["east"])
    south = float(bounds["south"])
    north = float(bounds["north"])
    width = east - west
    height = north - south

    def at(fx: float, fy: float) -> tuple[float, float]:
        return west + width * fx, south + height * fy

    # Fractional positions, so the fixture follows whatever box the pilot uses.
    quad_a = at(0.10, 0.10)
    quad_b = at(0.40, 0.35)
    multi_a = at(0.50, 0.55)
    multi_b = at(0.72, 0.78)
    multi_c = at(0.80, 0.58)
    multi_d = at(0.92, 0.72)
    tri_a = at(0.20, 0.70)
    tri_b = at(0.32, 0.70)
    tri_c = at(0.26, 0.88)
    outside = at(1.30, 1.30)

    def feature(geom: dict, idx: int, name: str) -> dict:
        return {
            "type": "Feature",
            "properties": {
                "src": "SYNTHETIC",
                "osm_type": "synthetic",
                "osm_id": 900000 + idx,
                "natural": "water",
                "water": "synthetic",
                "name": name,
            },
            "geometry": geom,
        }

    return [
        feature({"type": "Polygon", "coordinates": [ring(quad_a[0], quad_a[1], quad_b[0], quad_b[1])]},
                1, "Synthetic basin"),
        feature({"type": "MultiPolygon", "coordinates": [
            [ring(multi_a[0], multi_a[1], multi_b[0], multi_b[1])],
            [ring(multi_c[0], multi_c[1], multi_d[0], multi_d[1])],
        ]}, 2, "Synthetic river reach"),
        feature({"type": "Polygon", "coordinates": [
            [list(tri_a), list(tri_b), list(tri_c), list(tri_a)],
        ]}, 3, "Synthetic pond"),
        feature({"type": "Polygon", "coordinates": [ring(outside[0], outside[1], outside[0] + 0.002, outside[1] + 0.002)]},
                4, "Synthetic outside the box"),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--box", default=str(DEFAULT_BOX))
    args = parser.parse_args()

    pilot, parser_name = load_pilot(args.box)
    bounds = pilot["bounds_wgs84"]
    features = build_features(bounds)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    collection = {
        "type": "FeatureCollection",
        "note": "SYNTHETIC water polygons for the 5.4.3 Check (D-016). Not OSM: src=SYNTHETIC.",
        "synthetic": True,
        "mode": "water",
        "box": {k: float(bounds[k]) for k in ("west", "east", "south", "north")},
        "source": "tools/make_test_water.py",
        "features": features,
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(collection, fh, sort_keys=True)
        fh.write("\n")

    polygons = sum(1 for f in features if f["geometry"]["type"] == "Polygon")
    multi = sum(1 for f in features if f["geometry"]["type"] == "MultiPolygon")
    print(f"make_test_water: box {args.box} ({parser_name}) west {bounds['west']} east {bounds['east']} "
          f"south {bounds['south']} north {bounds['north']}")
    print(f"make_test_water: wrote {out} ({len(features)} features: {polygons} polygons, {multi} multipolygons, "
          f"SYNTHETIC per D-016)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
