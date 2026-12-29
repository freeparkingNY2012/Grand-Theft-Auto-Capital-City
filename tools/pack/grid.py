#!/usr/bin/env python3
"""Cut the pilot box into its packs and write config/pack_grid.csv.

The pilot box (`config/pilot.yaml`) is cut into COLS x ROWS cells, per
D-011: eight packs for downtown DC, 4 across and 2 up. Cells are equal in
degrees, which is what the CSV stores; the metre sizes printed below are for
the log only.

Output columns: pack_id,west,south,east,north
Pack ids: P_<col>_<row>, col 0 = west edge, row 0 = south edge.

Usage: python3 tools/pack/grid.py [--cols 4] [--rows 2] [--out config/pack_grid.csv]
"""

import argparse
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "config" / "pilot.yaml"

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON_AT_EQUATOR = 111320.0


def read_bounds(path: Path):
    """Return (west, east, south, north) from config/pilot.yaml."""
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        bord = (yaml.safe_load(text) or {}).get("bounds_wgs84") or {}
        return tuple(float(bord[k]) for k in ("west", "east", "south", "north"))
    except ImportError:
        pass
    # Stdlib fallback: the four numbers under the bounds_wgs84 key.
    block = re.search(r"^bounds_wgs84:\s*$(.*?)(?=^\S|\Z)", text, re.M | re.S)
    if not block:
        raise SystemExit(f"no bounds_wgs84 block in {path}")
    values = {}
    for key, number in re.findall(r"^\s+([a-z]+):\s*(-?\d+(?:\.\d+)?)", block.group(1), re.M):
        values[key] = float(number)
    missing = [k for k in ("west", "east", "south", "north") if k not in values]
    if missing:
        raise SystemExit(f"bounds_wgs84 in {path} is missing: {', '.join(missing)}")
    return values["west"], values["east"], values["south"], values["north"]


def build_grid(bounds, cols: int, rows: int):
    west, east, south, north = bounds
    if not (west < east and south < north):
        raise SystemExit(f"pilot box is not a box: {bounds}")
    dlon = (east - west) / cols
    dlat = (north - south) / rows
    cells = []
    for row in range(rows):
        for col in range(cols):
            c_west = west + col * dlon
            c_east = c_west + dlon
            c_south = south + row * dlat
            c_north = c_south + dlat
            cells.append((f"P_{col}_{row}", c_west, c_south, c_east, c_north))
    return cells


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cols", type=int, default=4, help="cells across (default 4, see D-011)")
    ap.add_argument("--rows", type=int, default=2, help="cells up (default 2, see D-011)")
    ap.add_argument("--out", default=str(ROOT / "config" / "pack_grid.csv"))
    ap.add_argument("--pilot", default=str(PILOT))
    args = ap.parse_args(argv)

    bounds = read_bounds(Path(args.pilot))
    cells = build_grid(bounds, args.cols, args.rows)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = ["pack_id,west,south,east,north"]
    for pack_id, w, s, e, n in cells:
        lines.append(f"{pack_id},{w:.6f},{s:.6f},{e:.6f},{n:.6f}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    west, east, south, north = bounds
    lat_mid = (south + north) / 2.0
    width_m = (east - west) * M_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat_mid))
    height_m = (north - south) * M_PER_DEG_LAT
    print(
        f"pilot box {width_m / 1000:.2f} km x {height_m / 1000:.2f} km -> "
        f"{args.cols} x {args.rows} = {len(cells)} packs, "
        f"cell {width_m / args.cols:.0f} m x {height_m / args.rows:.0f} m"
    )
    print(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
