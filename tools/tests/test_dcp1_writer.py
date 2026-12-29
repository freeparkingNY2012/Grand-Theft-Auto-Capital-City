#!/usr/bin/env python3
"""Writer test: two fake roads in, DCP1 magic out (step 2.3.2).

Run: python3 -m unittest tools/tests/test_dcp1_writer.py
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402


def two_roads():
    return {
        "road": [
            {
                "osm_id": 101,
                "xy": [(320000000, 4300000000), (320050000, 4300050000)],
                "highway": "residential",
                "name": "Fake Street NW",
                "lanes": 2,
                "oneway": 2,
                "maxspeed_kmh": 40,
                "src_highway": "OSM",
                "src_name": "OSM",
                "src_lanes": "OSM",
                "src_oneway": "PROC",
                "src_maxspeed": "PROC",
            },
            {
                "osm_id": 102,
                "xy": [
                    (320010000, 4300010000),
                    (320020000, 4300020000),
                    (320030000, 4300030000),
                ],
                "highway": "primary",
                "name": "Fake Avenue NW",
                "lanes": 4,
                "oneway": 1,
                "maxspeed_kmh": 48,
                "src_highway": "OSM",
                "src_name": "OSM",
                "src_lanes": "OSM",
                "src_oneway": "OSM",
                "src_maxspeed": "OSM",
            },
        ]
    }


class WriterTest(unittest.TestCase):
    def test_magic_is_dcp1(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P_0_0.dcp"
            header = dcp1.write_pack(path, "P_0_0", two_roads())
            first_four = path.read_bytes()[:4]
            self.assertEqual(first_four, b"DCP1")
            self.assertEqual(header["pack_id"], "P_0_0")
            self.assertEqual(header["record_counts"], {"road": 2})


if __name__ == "__main__":
    unittest.main()
