#!/usr/bin/env python3
"""Write the deterministic DCP1 fixture pack used by the Godot reader test and
by tools/parity.sh.

This pack is synthetic on purpose: it lets the Python and the Godot readers be
compared before the map extract is available (steps 2.5.2 and 2.6.1). It is
written to out/packs/test/, which is git-ignored, so it is rebuilt on demand.

Outputs:
  out/packs/test/P_2_1.dcp      the pack
  out/packs/test/expected.json  what both readers must report

Usage: python3 tools/make_test_pack.py
       python3 tools/make_test_pack.py --synthetic-clean [DIR]

--synthetic-clean also writes the labelled D-016 GeoJSON inputs used by the
fusion/compile pipeline. It defaults to data/clean/ and never overwrites a
non-synthetic collection. Generated files remain git-ignored.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

PACK_ID = "P_2_1"
BOUNDS = {"west": -77.026, "east": -77.0125, "south": 38.892, "north": 38.901}
OUT_DIR = ROOT / "out" / "packs" / "test"

RECORDS = {
    "road": [
        {
            "osm_id": 2101,
            "xy": [(321234567, 4301234567), (321234999, 4301234999), (321235500, 4301235000)],
            "highway": "residential",
            "name": "E Street NW",
            "lanes": 2,
            "oneway": 2,
            "maxspeed_kmh": 40,
            "src_highway": "OSM",
            "src_name": "OSM",
            "src_lanes": "PROC",
            "src_oneway": "PROC",
            "src_maxspeed": "PROC",
        },
        {
            "osm_id": 2102,
            "xy": [(321240000, 4301240000), (321241000, 4301241000)],
            "highway": "footway",
            "name": "",
            "lanes": 0,
            "oneway": 0,
            "maxspeed_kmh": 0,
            "src_highway": "OSM",
            "src_name": "PROC",
            "src_lanes": "PROC",
            "src_oneway": "PROC",
            "src_maxspeed": "PROC",
        },
        {
            "osm_id": 2103,
            "xy": [
                (321250000, 4301250000),
                (321250500, 4301250000),
                (321250500, 4301250500),
                (321250000, 4301250500),
            ],
            "highway": "primary",
            "name": "Sample Avenue NW",
            "lanes": 4,
            "oneway": 1,
            "maxspeed_kmh": 48,
            "src_highway": "OSM",
            "src_name": "OSM",
            "src_lanes": "OSM",
            "src_oneway": "OSM",
            "src_maxspeed": "OSM",
        },
    ],
    "building": [
        {
            "osm_id": 3101,
            "xy": [
                (321260000, 4301260000),
                (321260400, 4301260000),
                (321260400, 4301260400),
                (321260000, 4301260400),
            ],
            "height_mm": 32000,
            "levels": 10,
            "name": "Sample Building",
            "src_height": "OSM",
            "src_levels": "OSM",
            "src_name": "OSM",
        },
        {
            "osm_id": 3102,
            "xy": [(321270000, 4301270000), (321270300, 4301270000), (321270300, 4301270300)],
            "height_mm": 0,
            "levels": 0,
            "name": "",
            "src_height": "PROC",
            "src_levels": "PROC",
            "src_name": "PROC",
        },
    ],
}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--synthetic-clean",
        nargs="?",
        const=str(ROOT / "data" / "clean"),
        default=None,
        metavar="DIR",
        help="also write labelled synthetic GeoJSON inputs (default: data/clean)",
    )
    args = parser.parse_args(argv)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pack_path = OUT_DIR / f"{PACK_ID}.dcp"
    header = dcp1.write_pack(pack_path, PACK_ID, RECORDS, BOUNDS)

    samples = []
    for rtype in ("road", "building"):
        for index, record in enumerate(RECORDS[rtype]):
            fields = {}
            for key, value in record.items():
                fields[key] = [list(point) for point in value] if key == "xy" else value
            samples.append({"type": rtype, "index": index, "fields": fields})

    expected = {
        "pack_id": PACK_ID,
        "body_sha256": header["body_sha256"],
        "body_length": header["body_length"],
        "record_counts": header["record_counts"],
        "samples": samples,
    }
    (OUT_DIR / "expected.json").write_text(
        json.dumps(expected, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    # Prove the Python reader agrees with the fixture before Godot sees it.
    back = dcp1.read_pack(pack_path)
    for rtype, records in RECORDS.items():
        if len(back[rtype]) != len(records):
            raise SystemExit(f"python reader: {rtype} count {len(back[rtype])} != {len(records)}")
        for written, read in zip(records, back[rtype]):
            for key, value in written.items():
                got = read[key]
                want = [tuple(p) for p in value] if key == "xy" else value
                if got != want:
                    raise SystemExit(f"python reader: {rtype}.{key} {got!r} != {want!r}")

    print(f"wrote {pack_path.relative_to(ROOT)} ({pack_path.stat().st_size} bytes)")
    print(f"wrote {(OUT_DIR / 'expected.json').relative_to(ROOT)}")
    print(f"body sha256 {header['body_sha256']}")
    print(f"records {header['record_counts']}")
    if args.synthetic_clean is not None:
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "tools" / "synthetic" / "clean_geojson.py"),
                "--out",
                args.synthetic_clean,
            ],
            cwd=ROOT,
        )
        if result.returncode:
            return result.returncode
        print("synthetic pipeline inputs written; D-016, not the pilot extract")
    return 0


if __name__ == "__main__":
    sys.exit(main())
