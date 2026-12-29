"""Step 2.2.1: split the pilot box into 1 km pack cells.

Reads config/pilot.yaml, writes config/pack_grid.csv with columns
pack_id,west,south,east,north (WGS84 degrees; each cell's lon/lat bounding box).

Layout (decision D-025): 4 columns x 2 rows of 1 km cells = 8 packs, as the backlog
expects. The pilot box is 4.73 km x 1.89 km in UTM 18N, so 8 cells cannot cover all of
it. The grid is therefore placed to cover every must_contain landmark: columns start
at the midpoint of the landmark span minus 2 km, rows are centred on the box. The
script fails if any landmark falls outside the grid.

Run from the repository root: python3 tools/pack/grid.py
"""
import csv
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import utm  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
PILOT = ROOT / "config" / "pilot.yaml"
OUT = ROOT / "config" / "pack_grid.csv"
CELL_M = 1000.0
COLS, ROWS = 4, 2


def read_pilot(path: pathlib.Path) -> tuple[dict, list[tuple[str, float, float]]]:
    """Read the bounds and must_contain points. The file format is fixed (see 1.1.2)."""
    text = path.read_text(encoding="utf-8")
    bounds = {}
    for key in ("west", "east", "south", "north"):
        m = re.search(rf"^\s+{key}:\s*(-?[0-9.]+)\s*$", text, re.M)
        if not m:
            raise SystemExit(f"grid: bounds '{key}' not found in {path}")
        bounds[key] = float(m.group(1))
    points = []
    for m in re.finditer(r"\{\s*name:\s*(\w+),\s*lon:\s*(-?[0-9.]+),\s*lat:\s*(-?[0-9.]+)\s*\}", text):
        points.append((m.group(1), float(m.group(2)), float(m.group(3))))
    if not points:
        raise SystemExit(f"grid: no must_contain points found in {path}")
    return bounds, points


def build_cells(bounds: dict, points: list) -> list[tuple[str, float, float, float, float]]:
    """Return (pack_id, west, south, east, north) in degrees for COLS x ROWS cells."""
    bx0, by0 = utm.to_utm(bounds["west"], bounds["south"])
    bx1, by1 = utm.to_utm(bounds["east"], bounds["north"])
    lm_x = [utm.to_utm(lon, lat)[0] for _, lon, lat in points]
    lm_y = [utm.to_utm(lon, lat)[1] for _, lon, lat in points]
    origin_x = (min(lm_x) + max(lm_x)) / 2 - COLS * CELL_M / 2
    origin_y = (by0 + by1) / 2 - ROWS * CELL_M / 2
    cells = []
    for row in range(ROWS):
        for col in range(COLS):
            x0 = origin_x + col * CELL_M
            y0 = origin_y + row * CELL_M
            corners = [utm.to_lonlat(x, y) for x in (x0, x0 + CELL_M) for y in (y0, y0 + CELL_M)]
            lons = [c[0] for c in corners]
            lats = [c[1] for c in corners]
            cells.append((f"P_{col}_{row}", min(lons), min(lats), max(lons), max(lats)))
    # every landmark must sit inside some cell
    for name, lon, lat in points:
        x, y = utm.to_utm(lon, lat)
        inside = origin_x <= x <= origin_x + COLS * CELL_M and origin_y <= y <= origin_y + ROWS * CELL_M
        if not inside:
            raise SystemExit(f"grid: landmark {name} is outside the {COLS}x{ROWS} grid")
    return cells


def main() -> int:
    bounds, points = read_pilot(PILOT)
    cells = build_cells(bounds, points)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["pack_id", "west", "south", "east", "north"])
        for pid, west, south, east, north in cells:
            w.writerow([pid, f"{west:.7f}", f"{south:.7f}", f"{east:.7f}", f"{north:.7f}"])
    print(f"grid: wrote {len(cells)} packs to {OUT.relative_to(ROOT)}")
    for name, lon, lat in points:
        print(f"grid: landmark {name} inside grid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
