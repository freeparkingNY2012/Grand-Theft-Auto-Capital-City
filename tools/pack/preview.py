#!/usr/bin/env python3
"""Draw compiled packs coloured by src tag (step 3.5.1).

Usage: python3 tools/pack/preview.py out/preview/pilot_packs.png
Reads out/packs/pilot/*.json (SYNTHETIC-TEST packs from
tools/pack/compile.py, D-016). Buildings are filled by height_src colour,
roads drawn by lanes_src colour. Pure stdlib via tools/data/raster.py.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "data"))

from raster import Canvas, write_png  # noqa: E402

SRC_COLOURS = {
    "OSM": (46, 139, 87),
    "COUNTY": (65, 105, 225),
    "TIGER": (148, 0, 211),
    "DEM": (160, 82, 45),
    "AERIAL": (255, 105, 180),
    "PROC": (232, 126, 4),
}
DEFAULT = (120, 120, 120)
WIDTH, HEIGHT = 960, 480


def points_of(geometry) -> list:
    coords = (geometry or {}).get("coordinates") or []
    node = coords
    while isinstance(node, list) and node and isinstance(node[0], list) \
            and node[0] and isinstance(node[0][0], list):
        node = node[0]
    return node or []


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python3 tools/pack/preview.py <out.png>", file=sys.stderr)
        return 2
    pack_files = sorted(p for p in (ROOT / "out" / "packs" / "pilot").glob("*.json")
                         if p.name != "manifest.json")
    if not pack_files:
        print("preview: no packs in out/packs/pilot; run compile.py --pilot first",
              file=sys.stderr)
        return 2
    packs = [json.loads(p.read_text(encoding="utf-8")) for p in pack_files]
    west = min(p["bounds"]["west"] for p in packs)
    east = max(p["bounds"]["east"] for p in packs)
    south = min(p["bounds"]["south"] for p in packs)
    north = max(p["bounds"]["north"] for p in packs)

    def xy(lon: float, lat: float) -> tuple[float, float]:
        x = (lon - west) / (east - west) * (WIDTH - 20) + 10
        y = HEIGHT - ((lat - south) / (north - south) * (HEIGHT - 20) + 10)
        return x, y

    canvas = Canvas(WIDTH, HEIGHT, background=(246, 246, 242))
    for pack in packs:
        for rec in pack["records"]:
            pts = [xy(lon, lat) for lon, lat in points_of(rec.get("geometry"))]
            if rec["kind"] == "building":
                if len(pts) >= 3:
                    canvas.polygon(pts, SRC_COLOURS.get(rec.get("height_src", ""), DEFAULT))
            else:
                colour = SRC_COLOURS.get(rec.get("lanes_src", ""), DEFAULT)
                for a, b in zip(pts, pts[1:]):
                    canvas.line(a[0], a[1], b[0], b[1], colour, width=2)
    # Pack cell borders.
    for pack in packs:
        b = pack["bounds"]
        corners = [xy(b["west"], b["south"]), xy(b["east"], b["south"]),
                   xy(b["east"], b["north"]), xy(b["west"], b["north"])]
        for a, c in zip(corners, corners[1:] + corners[:1]):
            canvas.line(a[0], a[1], c[0], c[1], (52, 52, 52), width=1)
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    write_png(out, canvas)
    print(f"drew {len(packs)} packs -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
