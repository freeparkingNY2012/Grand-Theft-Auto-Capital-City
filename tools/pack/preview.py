#!/usr/bin/env python3
"""Draw the compiled packs, coloured by the src tag of each field (step 3.5.1).

Reads every pack in a directory through the DCP1 reader and draws, on one
picture: the pack grid, the roads as lines and the buildings as filled shapes.
Colour says where a value came from, which is the point of the format:

    roads      grey  = src OSM        blue  = src PROC (filled in)
    buildings  beige = src_height OSM red   = src_height PROC (filled in)

A pack with no records keeps its cell outline and nothing else, so an empty cell
is visible rather than mistakable for a missing one.

Usage: python3 tools/pack/preview.py out/preview/pilot_packs.png [--packs out/packs/pilot]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))
sys.path.insert(0, str(ROOT / "tools" / "data"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import dcp1  # noqa: E402
import raster  # noqa: E402
from credit import draw_credit  # noqa: E402  (OSM/ODbL credit, D-057 step E)

BACKGROUND = (26, 28, 32)
PACK_FILL = (38, 41, 47)
PACK_EDGE = (78, 84, 96)
ROAD_OSM = (168, 170, 178)
ROAD_PROC = (86, 138, 200)
BUILDING_OSM = (214, 198, 160)
BUILDING_PROC = (198, 108, 108)

DEFAULT_PACKS = ROOT / "out" / "packs" / "pilot"


def load_packs(pack_dir: Path):
    packs = []
    for path in sorted(pack_dir.glob("*.dcp")):
        data = dcp1.read_pack(path)
        packs.append(data)
    return packs


def pack_bounds_mm(header):
    from utm import to_utm18n_mm  # tools/fuse

    bounds = header.get("bounds_wgs84") or {}
    west, south = to_utm18n_mm(float(bounds["west"]), float(bounds["south"]))
    east, north = to_utm18n_mm(float(bounds["east"]), float(bounds["north"]))
    return west, south, east, north


def draw(packs, width: int = 900):
    if not packs:
        raise SystemExit("preview: no packs to draw")
    boxes = [pack_bounds_mm(p["header"]) for p in packs]
    min_x = min(b[0] for b in boxes)
    max_x = max(b[2] for b in boxes)
    min_y = min(b[1] for b in boxes)
    max_y = max(b[3] for b in boxes)

    # keep the picture in proportion; UTM northing grows up, pixels grow down
    span_x = max(1, max_x - min_x)
    span_y = max(1, max_y - min_y)
    scale = 2
    height = max(120, int(round(width * span_y / span_x)))
    canvas = raster.Canvas(width, height, BACKGROUND, scale=scale)

    pad = 12
    inner_w = (width - 2 * pad) * scale
    inner_h = (height - 2 * pad) * scale

    def to_px(x_mm, y_mm):
        fx = (x_mm - min_x) / span_x
        fy = (y_mm - min_y) / span_y
        return pad * scale + fx * inner_w, pad * scale + (1.0 - fy) * inner_h

    # pack cells first, so geometry draws on top of its cell
    cells = []
    for pack in packs:
        box = pack_bounds_mm(pack["header"])
        x0, y0 = to_px(box[0], box[3])
        x1, y1 = to_px(box[2], box[1])
        cells.append((pack, x0, y0, x1, y1))
        canvas.fill_rect(int(x0) + 1, int(y0) + 1, int(x1) - 1, int(y1) - 1, PACK_FILL)

    drawn = {"road": 0, "building": 0}
    for pack, x0, y0, x1, y1 in cells:
        for road in pack.get("road") or []:
            colour = ROAD_PROC if str(road.get("src_highway")) == "PROC" else ROAD_OSM
            width_px = scale if road.get("highway") in ("primary", "secondary", "trunk", "motorway") else max(1, scale // 2)
            points = [to_px(x, y) for x, y in road.get("xy") or []]
            for (ax, ay), (bx, by) in zip(points, points[1:]):
                canvas.line(ax, ay, bx, by, colour, width=width_px)
            drawn["road"] += 1
        for building in pack.get("building") or []:
            colour = BUILDING_PROC if str(building.get("src_height")) == "PROC" else BUILDING_OSM
            points = [to_px(x, y) for x, y in building.get("xy") or []]
            if len(points) >= 3:
                canvas.polygon(points, colour)
                drawn["building"] += 1
        # pack edge last, so it stays visible over the geometry
        canvas.fill_rect(int(x0), int(y0), int(x0) + scale, int(y1), PACK_EDGE)
        canvas.fill_rect(int(x0), int(y1) - scale, int(x1), int(y1), PACK_EDGE)
        canvas.fill_rect(int(x1) - scale, int(y0), int(x1), int(y1), PACK_EDGE)
        canvas.fill_rect(int(x0), int(y0), int(x1), int(y0) + scale, PACK_EDGE)
    return canvas, drawn, cells


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", nargs="?", default=str(ROOT / "out" / "preview" / "pilot_packs.png"))
    ap.add_argument("--packs", default=str(DEFAULT_PACKS))
    args = ap.parse_args(argv)

    pack_dir = Path(args.packs)
    if not pack_dir.is_dir():
        print(f"preview: no pack directory at {pack_dir} (run tools/pack/compile.py --pilot)",
              file=sys.stderr)
        return 2
    packs = load_packs(pack_dir)
    canvas, drawn, cells = draw(packs)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    draw_credit(canvas, ink=(220, 220, 224), paper=BACKGROUND)
    raster.write_png(out, canvas)

    empty = [p["header"].get("pack_id") for p, *_ in cells
             if not (p.get("road") or p.get("building"))]
    synthetic = sum(1 for p in packs if p["header"].get("synthetic"))
    print(f"preview: {len(packs)} packs ({synthetic} labelled synthetic), "
          f"{drawn['road']} roads, {drawn['building']} buildings")
    print(f"preview: empty cells: {', '.join(empty) if empty else 'none'}")
    print(f"preview: wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
