#!/usr/bin/env python3
"""Round-trip test: write a pack, read it back, compare every value.

Also checks that writing the same records twice gives byte-identical files
(step 2.4.2; the reader itself is step 2.4.1).

Run: python3 -m unittest tools/tests/test_dcp1_roundtrip.py
"""

import json
import struct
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
    elevation = [
        {"osm_id": 0, "xy": [(321230000, 4301230000)], "elev_mm": 12000, "src_elev": "DEM"},
        {"osm_id": 1, "xy": [(321230000, 4301355000)], "elev_mm": -450, "src_elev": "PROC"},
        {"osm_id": 2, "xy": [(321358000, 4301230000)], "elev_mm": 12500, "src_elev": "DEM"},
    ]
    return {"road": roads, "building": buildings, "elevation": elevation}


class RoundTripTest(unittest.TestCase):
    def test_every_value_survives(self):
        records = sample_records()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P_2_1.dcp"
            dcp1.write_pack(path, "P_2_1", records, BOUNDS)
            back = dcp1.read_pack(path)

        self.assertEqual(back["header"]["pack_id"], "P_2_1")
        self.assertEqual(back["header"]["record_counts"], {"road": 2, "building": 2, "elevation": 3})
        for rtype in ("road", "building", "elevation"):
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

    def test_body_sha_is_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P_2_1.dcp"
            dcp1.write_pack(path, "P_2_1", sample_records(), BOUNDS)
            raw = bytearray(path.read_bytes())
            raw[-1] ^= 0xFF  # corrupt the last body byte
            path.write_bytes(bytes(raw))
            with self.assertRaises(ValueError):
                dcp1.read_pack(path)

    def test_schema_mismatch_is_refused(self):
        # A pack written under the previous schema must be refused, not
        # misread (docs/tech/DCP1.md section 6).
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P_2_1.dcp"
            dcp1.write_pack(path, "P_2_1", sample_records(), BOUNDS)
            raw = path.read_bytes()
            header_length = struct.unpack("<I", raw[6:10])[0]
            header = json.loads(raw[10 : 10 + header_length].decode("utf-8"))
            header["schema"] = dcp1.SCHEMA - 1
            new_header = json.dumps(
                header, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode("utf-8")
            body = raw[10 + header_length :]
            path.write_bytes(raw[:6] + struct.pack("<I", len(new_header)) + new_header + body)
            with self.assertRaises(ValueError):
                dcp1.read_pack(path)


if __name__ == "__main__":
    unittest.main()
