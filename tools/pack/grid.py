#!/usr/bin/env python3
"""Split the pilot box into 1 km pack cells (step 2.2.1).

Usage: python3 tools/pack/grid.py
Writes config/pack_grid.csv with columns pack_id,west,south,east,north.
The pilot box gives 4 columns x 2 rows = 8 packs (D-011). Pack ids P_<col>_<row>.
Bounds come from config/pilot.yaml via tools/check_pilot.load_pilot.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from check_pilot import load_pilot  # noqa: E402

COLS = 4
ROWS = 2
OUT = ROOT / "config" / "pack_grid.csv"


def grid_rows(bounds: dict) -> list[dict]:
    west, east = float(bounds["west"]), float(bounds["east"])
    south, north = float(bounds["south"]), float(bounds["north"])
    rows = []
    for r in range(ROWS):
        for c in range(COLS):
            rows.append({
                "pack_id": f"P_{c}_{r}",
                "west": west + (east - west) * c / COLS,
                "south": south + (north - south) * r / ROWS,
                "east": west + (east - west) * (c + 1) / COLS,
                "north": south + (north - south) * (r + 1) / ROWS,
            })
    return rows


def main() -> int:
    pilot, _how = load_pilot(str(ROOT / "config" / "pilot.yaml"))
    rows = grid_rows(pilot["bounds_wgs84"])
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["pack_id", "west", "south", "east", "north"])
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (f"{v:.7f}" if isinstance(v, float) else v)
                             for k, v in row.items()})
    print(f"wrote {len(rows)} packs to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
