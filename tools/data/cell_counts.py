#!/usr/bin/env python3
"""Count roads and buildings in each 1 km pack cell of the pilot box.

Why: step 3.5.2 asks whether every pack has something in it. The only honest way
to answer that from a sandbox that cannot hold the extract is to count on the
runner and read the table back. A cell with 0 roads and 0 buildings is a real
finding about the data, not a rendering problem.

Cells come from `config/pack_grid.csv` (written by `tools/pack/grid.py`), which
uses the column names of that file. A feature counts for a cell when any of its
points falls inside it, the same rule the extractor uses for the box.

Usage:
    python3 tools/data/cell_counts.py
    python3 tools/data/cell_counts.py --md reports/cell_counts.md
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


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


def load_cells(path: Path):
    if not path.is_file():
        print(f"cell_counts: no {path}; run tools/pack/grid.py first", file=sys.stderr)
        return None
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    cells = []
    for row in rows:
        cells.append({
            "pack_id": row["pack_id"],
            "west": float(row["west"]), "south": float(row["south"]),
            "east": float(row["east"]), "north": float(row["north"]),
            "roads": 0, "buildings": 0,
        })
    return cells


def count(cells, features, key):
    for feature in features:
        pts = list(points_of(feature["geometry"]))
        if not pts:
            continue
        lons = [p[0] for p in pts]
        lats = [p[1] for p in pts]
        for cell in cells:
            if (max(lons) >= cell["west"] and min(lons) <= cell["east"]
                    and max(lats) >= cell["south"] and min(lats) <= cell["north"]):
                cell[key] += 1
                break  # one cell per feature keeps the counts add up to the total


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", default=str(ROOT / "config/pack_grid.csv"))
    parser.add_argument("--roads", default=str(ROOT / "data/clean/roads.geojson"))
    parser.add_argument("--buildings", default=str(ROOT / "data/clean/buildings.geojson"))
    parser.add_argument("--md", default=None, help="also write the table as markdown")
    args = parser.parse_args()

    cells = load_cells(Path(args.grid))
    if cells is None:
        return 2

    for key, path in (("roads", args.roads), ("buildings", args.buildings)):
        path = Path(path)
        if not path.is_file():
            print(f"cell_counts: no {path}; counts for {key} stay 0")
            continue
        features = json.loads(path.read_text(encoding="utf-8")).get("features", [])
        count(cells, features, key)

    empty = [cell["pack_id"] for cell in cells if cell["roads"] == 0 and cell["buildings"] == 0]
    lines = ["| pack | roads | buildings |", "|---|---|---|"]
    lines += [f"| {cell['pack_id']} | {cell['roads']} | {cell['buildings']} |" for cell in cells]
    lines += ["", f"empty cells: {', '.join(empty) if empty else 'none'} "
                  f"({len(empty)} of {len(cells)})"]
    for line in lines:
        print(f"cell_counts: {line}" if line.startswith("|") else f"cell_counts: {line}")
    if args.md:
        Path(args.md).write_text("\n".join(
            ["# Per-cell counts", "",
             "Written by `tools/data/cell_counts.py` from `config/pack_grid.csv` and the",
             "cleaned GeoJSON, on the runner that could download the extract.", ""] + lines
        ) + "\n", encoding="utf-8")
        print(f"cell_counts: wrote {args.md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
