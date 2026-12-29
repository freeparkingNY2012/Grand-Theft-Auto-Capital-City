#!/usr/bin/env python3
"""Split the pilot box into 1 km square pack cells (step 2.2.1, D-019).

Reads config/pilot.yaml (via tools/check_pilot.py's loader) and projects its
corners to UTM 18N metres (EPSG:32618, D-003). Cells are 1000 m squares counted
from the south-west corner; the last column and row are clipped to the box.
Writes config/pack_grid.csv with columns pack_id,west,south,east,north in metres.
Pack ids look like P_<col>_<row>, both counted from 0.

Usage: python3 tools/pack/grid.py
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pack"))

from check_pilot import load_pilot  # noqa: E402
from utm import lonlat_to_utm18n  # noqa: E402

CELL_M = 1000.0
OUT = ROOT / "config" / "pack_grid.csv"


def cells(west, south, east, north, cell=CELL_M):
    """Yield (pack_id, w, s, e, n) for the box in metres. Cells are clipped to the box."""
    ncol = math.ceil((east - west) / cell - 1e-9)
    nrow = math.ceil((north - south) / cell - 1e-9)
    for row in range(nrow):
        for col in range(ncol):
            w = west + col * cell
            s = south + row * cell
            e = min(west + (col + 1) * cell, east)
            n = min(south + (row + 1) * cell, north)
            yield f"P_{col}_{row}", w, s, e, n


def main() -> int:
    pilot, parser = load_pilot(str(ROOT / "config" / "pilot.yaml"))
    b = pilot["bounds_wgs84"]
    x0, y0 = lonlat_to_utm18n(float(b["west"]), float(b["south"]))
    x1, y1 = lonlat_to_utm18n(float(b["east"]), float(b["north"]))
    west, east = min(x0, x1), max(x0, x1)
    south, north = min(y0, y1), max(y0, y1)
    lines = ["pack_id,west,south,east,north"]
    for pid, w, s, e, n in cells(west, south, east, north):
        lines.append(f"{pid},{w:.3f},{s:.3f},{e:.3f},{n:.3f}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"grid: {len(lines) - 1} packs written to {OUT.relative_to(ROOT)} (parser={parser})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
