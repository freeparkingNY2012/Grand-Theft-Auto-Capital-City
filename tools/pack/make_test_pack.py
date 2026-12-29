#!/usr/bin/env python3
"""Write a small test pack, for steps 2.5.2 and 2.6.1.

Two roads and one building with a hole, on a 1 m grid, in the pack cell P_0_0 of
`config/pack_grid.csv`. Nothing here is real city data: it exists so the Godot
reader and the parity script have a file to agree about.

Also writes `out/packs/test/expected.json` with what the Python reader says about
the pack (counts and the body sha256), which is what the Godot scene compares
itself against.

Usage:
  python3 tools/pack/make_test_pack.py                 # out/packs/test/
  python3 tools/pack/make_test_pack.py --out /tmp/x    # somewhere else
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402


def test_records() -> dict:
    return {
        "road": [
            {"osm_id": 101, "class": dcp1.ROAD_CLASS["primary"], "lanes": 4,
             "lanes_src": dcp1.SRC["OSM"], "oneway": 0, "maxspeed_kph": 48,
             "maxspeed_src": dcp1.SRC["OSM"], "name": "Constitution Ave NW",
             "name_src": dcp1.SRC["OSM"],
             "geom": [[1000, 2000], [1100, 2050], [1200, 2060], [1300, 2060]]},
            {"osm_id": 102, "class": dcp1.ROAD_CLASS["service"], "lanes": 0,
             "lanes_src": dcp1.SRC["PROC"], "oneway": 1, "maxspeed_kph": 0,
             "maxspeed_src": dcp1.SRC["PROC"], "name": "", "name_src": dcp1.SRC["PROC"],
             "geom": [[1000, 2000], [1000, 2100], [1000, 2200]]},
        ],
        "building": [
            {"osm_id": 201, "levels": 3, "levels_src": dcp1.SRC["OSM"], "height_mm": 11000,
             "height_mm_src": dcp1.SRC["PROC"], "name": "15th St NW", "name_src": dcp1.SRC["OSM"],
             "geom": [[[0, 0], [10000, 0], [10000, 8000], [0, 8000], [0, 0]],
                      [[2000, 2000], [3000, 2000], [3000, 3000], [2000, 2000]]]},
        ],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=str(ROOT / "out/packs/test"))
    parser.add_argument("--pack-id", default="P_0_0")
    args = parser.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{args.pack_id}{dcp1.PACK_SUFFIX}"

    # the cell's real bounds, so the test pack looks like a pack the compiler
    # will later write for this cell
    from grid import read_csv
    grid_rows = {row["pack_id"]: row for row in read_csv(ROOT / "config/pack_grid.csv")}
    bounds = grid_rows[args.pack_id]

    header = dcp1.write_pack(path, args.pack_id, test_records(), bounds=bounds,
                             cell_km=(1.170, 0.995))
    pack = dcp1.read_pack(path)
    expected = {
        "pack_id": args.pack_id,
        "counts": header["counts"],
        "body_sha256": header["body_sha256"],
        "body_bytes": header["body_bytes"],
        "geometry": header["geometry"],
        "records": {kind: len(rows) for kind, rows in pack["records"].items()},
        "file_bytes": path.stat().st_size,
    }
    (out / "expected.json").write_text(json.dumps(expected, indent=2, sort_keys=True) + "\n",
                                       encoding="utf-8")

    print(f"test pack: {path} ({expected['file_bytes']} bytes)")
    print(f"test pack: counts {expected['counts']} body_sha256 {expected['body_sha256'][:16]}…")
    print(f"test pack: expected.json written next to it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
