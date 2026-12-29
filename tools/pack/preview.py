#!/usr/bin/env python3
"""Draw compiled packs coloured by src tag (step 3.5.1).

Reads every .dcp pack in the packs directory (default out/packs/pilot),
draws roads as polylines and building footprints as polygon outlines on the
pilot bounds, coloured by provenance: roads by highway_src, buildings by
height_src (falling back to building_src). Saves a PNG with the dependency
free raster canvas from tools/data/raster.py.

Run: python3 tools/pack/preview.py out/preview/pilot_packs.png
Exit 2 with a needs-data message when no packs are present.
"""

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "tools" / "data"))
import dcp1  # noqa: E402
from raster import Canvas, write_png  # noqa: E402

SRC_COLOURS = {
    "OSM": (70, 110, 180),
    "TIGER": (140, 90, 180),
    "COUNTY": (60, 160, 90),
    "DEM": (150, 110, 60),
    "AERIAL": (40, 170, 170),
    "PROC": (230, 110, 40),
}
DEFAULT_COLOUR = (170, 170, 170)


def parse_geom(geom):
    pts = []
    for pair in str(geom or "").split(";"):
        if not pair:
            continue
        lon, lat = pair.split(",")
        pts.append((float(lon), float(lat)))
    return pts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_png")
    parser.add_argument("--packs-dir", default=str(ROOT / "out" / "packs" / "pilot"))
    parser.add_argument("--grid", default=str(ROOT / "config" / "pack_grid.csv"))
    args = parser.parse_args()

    pack_dir = Path(args.packs_dir)
    pack_files = sorted(pack_dir.glob("*.dcp")) if pack_dir.exists() else []
    if not pack_files:
        print(f"preview: no packs in {pack_dir}; compile them first (step 3.4.1)", file=sys.stderr)
        return 2

    west = south = float("inf")
    east = north = float("-inf")
    grid_path = Path(args.grid)
    if grid_path.exists():
        with grid_path.open(newline="") as fh:
            for row in csv.DictReader(fh):
                west = min(west, float(row["west"]))
                east = max(east, float(row["east"]))
                south = min(south, float(row["south"]))
                north = max(north, float(row["north"]))
    packs = []
    for path in pack_files:
        pack = dcp1.read_pack(path)
        packs.append(pack)
        if pack.get("bounds"):
            b = pack["bounds"]
            west = min(west, b["west"]); east = max(east, b["east"])
            south = min(south, b["south"]); north = max(north, b["north"])
    if west == float("inf"):
        print("preview: no bounds available from grid or packs", file=sys.stderr)
        return 2

    width, height = 1200, 600
    canvas = Canvas(width, height, background=(248, 248, 244), scale=1)

    def project(lon, lat):
        x = (lon - west) / (east - west) * (width - 1) if east > west else 0
        y = (north - lat) / (north - south) * (height - 1) if north > south else 0
        return x, y

    drawn = {"road": 0, "building": 0}
    for pack in packs:
        records = pack.get("records", {})
        for record in records.get("road", []):
            colour = SRC_COLOURS.get(record.get("highway_src", ""), DEFAULT_COLOUR)
            pts = [project(lon, lat) for lon, lat in parse_geom(record.get("geom", ""))]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                canvas.line(x0, y0, x1, y1, colour, width=2)
            drawn["road"] += 1
        for record in records.get("building", []):
            src = record.get("height_src") or record.get("building_src") or ""
            colour = SRC_COLOURS.get(src, DEFAULT_COLOUR)
            pts = [project(lon, lat) for lon, lat in parse_geom(record.get("geom", ""))]
            if len(pts) >= 2:
                canvas.polygon(pts, colour)
            drawn["building"] += 1

    out = Path(args.out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_png(out, canvas)
    print(f"wrote {out}: {drawn['road']} roads, {drawn['building']} buildings from {len(packs)} packs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
