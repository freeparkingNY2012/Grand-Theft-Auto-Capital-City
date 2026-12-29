#!/usr/bin/env python3
"""Round-trip test: write a pack, read it back, compare every value.

Also checks that writing the same records twice gives byte-identical files
(step 2.4.2; the reader itself is step 2.4.1).

Run: python3 -m unittest tools/tests/test_dcp1_roundtrip.py
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

BOUNDS = {"west": -77.026, "east": -77.0125, "south": 38.892, "north": 38.901}


def sample_records():
    roads = [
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
    ]
    buildings = [
        {
            "osm_id": 3101,
            "xy": [
                (321250000, 4301250000),
                (321250400, 4301250000),
                (321250400, 4301250400),
                (321250000, 4301250400),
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
            "xy": [(321260000, 4301260000), (321260300, 4301260000), (321260300, 4301260300)],
            "height_mm": 0,
            "levels": 0,
            "name": "",
            "src_height": "PROC",
            "src_levels": "PROC",
            "src_name": "PROC",
        },
    ]
    return {"road": roads, "building": buildings}


class RoundTripTest(unittest.TestCase):
    def test_every_value_survives(self):
        records = sample_records()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P_2_1.dcp"
            dcp1.write_pack(path, "P_2_1", records, BOUNDS)
            back = dcp1.read_pack(path)

        self.assertEqual(back["header"]["pack_id"], "P_2_1")
        self.assertEqual(back["header"]["record_counts"], {"road": 2, "building": 2})
        for rtype in ("road", "building"):
            self.assertEqual(len(back[rtype]), len(records[rtype]), rtype)
            for written, read in zip(records[rtype], back[rtype]):
                for key, value in written.items():
                    if key == "xy":
                        # points come back as a list of (x, y) tuples
                        self.assertEqual([tuple(p) for p in value], read["xy"], "xy")
                    else:
                        self.assertEqual(value, read[key], f"{rtype}.{key}")

    def test_header_bounds_survive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P_2_1.dcp"
            dcp1.write_pack(path, "P_2_1", sample_records(), BOUNDS)
            header = dcp1.read_pack(path)["header"]
        for key, value in BOUNDS.items():
            self.assertAlmostEqual(header["bounds_wgs84"][key], value, places=9)
        self.assertEqual(header["src_enum"], dcp1.SRC_ENUM)
        self.assertEqual(header["schema"], dcp1.SCHEMA)

    def test_two_writes_are_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "a.dcp"
            second = Path(tmp) / "b.dcp"
            dcp1.write_pack(first, "P_2_1", sample_records(), BOUNDS)
            dcp1.write_pack(second, "P_2_1", sample_records(), BOUNDS)
            self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_terrain_roundtrip(self):
        # Step 5.3.2: one terrain record, 81 corner heights (9x9), including
        # negatives; values equal and bytes deterministic.
        heights = [(-1500 + 137 * i) for i in range(81)]
        records = sample_records()
        records["terrain"] = [
            {"osm_id": 0, "h_mm": heights, "src_h": "DEM"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "a.dcp"
            second = Path(tmp) / "b.dcp"
            dcp1.write_pack(first, "P_2_1", records, BOUNDS)
            dcp1.write_pack(second, "P_2_1", records, BOUNDS)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            back = dcp1.read_pack(first)
        self.assertEqual(back["header"]["schema"], 2)
        self.assertEqual(len(back["terrain"]), 1)
        self.assertEqual(back["terrain"][0]["h_mm"], heights)
        self.assertEqual(back["terrain"][0]["src_h"], "DEM")
        self.assertEqual(back["terrain"][0]["osm_id"], 0)

    def test_body_sha_is_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P_2_1.dcp"
            dcp1.write_pack(path, "P_2_1", sample_records(), BOUNDS)
            raw = bytearray(path.read_bytes())
            raw[-1] ^= 0xFF  # corrupt the last body byte
            path.write_bytes(bytes(raw))
            with self.assertRaises(ValueError):
                dcp1.read_pack(path)


if __name__ == "__main__":
    unittest.main()
