#!/usr/bin/env python3
"""Draw the pilot box: buildings as filled shapes, roads as grey lines.

Usage: python3 tools/data/plot_pilot.py out/preview/pilot_map.png

No external libraries: tools/data/raster.py writes the PNG with zlib + struct,
so this runs on a bare python3 (the sandbox has no Pillow and pip is blocked by
PEP 668 there, see docs/LOG.md).

Latitude and longitude are scaled so the picture is not stretched: one degree of
longitude is cos(latitude) times as wide as one degree of latitude.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

from check_pilot import load_pilot  # noqa: E402
from raster import Canvas, write_png  # noqa: E402
from credit import draw_credit  # noqa: E402  (OSM/ODbL credit, D-057 step E)

BACKGROUND = (246, 246, 242)
BUILDING_FILL = (203, 199, 192)
BUILDING_EDGE = (158, 152, 144)
ROAD = (108, 108, 112)
BORDER = (52, 52, 52)


def read_features(path: Path):
    if not path.is_file():
        return []
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("features", [])


def rings_of(geometry):
    """Yield every ring of a Polygon or MultiPolygon."""
    kind = geometry.get("type")
    if kind == "Polygon":
        yield from geometry["coordinates"]
    elif kind == "MultiPolygon":
        for polygon in geometry["coordinates"]:
            yield from polygon


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", nargs="?", default=str(ROOT / "out/preview/pilot_map.png"))
    parser.add_argument("--roads", default=str(ROOT / "data/clean/roads.geojson"))
    parser.add_argument("--buildings", default=str(ROOT / "data/clean/buildings.geojson"))
    parser.add_argument("--box", default=str(ROOT / "config/pilot.yaml"))
    parser.add_argument("--width", type=int, default=1400, help="final picture width in pixels")
    parser.add_argument("--scale", type=int, default=2, help="supersampling factor")
    args = parser.parse_args()

    pilot, parser_name = load_pilot(args.box)
    bounds = pilot["bounds_wgs84"]
    west, east = float(bounds["west"]), float(bounds["east"])
    south, north = float(bounds["south"]), float(bounds["north"])

    roads = read_features(Path(args.roads))
    buildings = read_features(Path(args.buildings))
    if not roads and not buildings:
        print(f"plot_pilot: no features in {args.roads} or {args.buildings}.\n"
              f"plot_pilot: build them first (steps 1.3.2 and 1.3.3); in the Arena sandbox the "
              f"extract cannot be downloaded, so .github/workflows/data-pilot.yml does it.",
              file=sys.stderr)
        return 2

    mid_lat = math.radians((south + north) / 2)
    span_km_x = (east - west) * 111.320 * math.cos(mid_lat)
    span_km_y = (north - south) * 110.574
    width = args.width
    height = max(1, int(round(width * span_km_y / span_km_x)))

    canvas = Canvas(width, height, BACKGROUND, scale=args.scale)
    w, h = canvas.width, canvas.height

    def project(lon, lat):
        return ((lon - west) / (east - west) * (w - 1),
                (north - lat) / (north - south) * (h - 1))

    for feature in buildings:
        for ring in rings_of(feature["geometry"]):
            points = [project(lon, lat) for lon, lat in ring]
            canvas.polygon(points, BUILDING_FILL)
            for i in range(len(points) - 1):
                canvas.line(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1],
                            BUILDING_EDGE, max(1, args.scale))

    road_width = max(1, args.scale)
    for feature in roads:
        geometry = feature["geometry"]
        if geometry["type"] != "LineString":
            continue
        points = [project(lon, lat) for lon, lat in geometry["coordinates"]]
        for i in range(len(points) - 1):
            canvas.line(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1],
                        ROAD, road_width)

    # Box border, so the frame is obviously the pilot box and not a crop.
    for i in range(max(1, args.scale)):
        canvas.line(0, i, w - 1, i, BORDER)
        canvas.line(0, h - 1 - i, w - 1, h - 1 - i, BORDER)
        canvas.line(i, 0, i, h - 1, BORDER)
        canvas.line(w - 1 - i, 0, w - 1 - i, h - 1, BORDER)

    draw_credit(canvas, ink=(40, 40, 40), paper=BACKGROUND)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_png(out, canvas)

    print(f"plot_pilot: box parser={parser_name} span {span_km_x:.2f} km x {span_km_y:.2f} km")
    print(f"plot_pilot: drew {len(buildings)} buildings and {len(roads)} roads")
    print(f"plot_pilot: wrote {out} ({width}x{height} px, supersampled {args.scale}x)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
