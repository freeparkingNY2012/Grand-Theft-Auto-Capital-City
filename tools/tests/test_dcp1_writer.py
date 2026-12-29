#!/usr/bin/env python3
"""DCP1 writer test (step 2.3.2) on synthetic fake roads (D-016)."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402


def fake_roads():
    return [
        {"kind": "road", "id": "r1", "lanes": 3, "lanes_src": "OSM",
         "name": "Alpha", "name_src": "OSM", "road_class": "primary",
         "road_class_src": "OSM",
         "coordinates": [[-77.04, 38.89], [-77.03, 38.891]]},
        {"kind": "road", "id": "r2", "lanes": 2, "lanes_src": "PROC",
         "name": "", "name_src": "PROC", "road_class": "service",
         "road_class_src": "PROC",
         "coordinates": [[-77.02, 38.90], [-77.01, 38.901], [-77.0, 38.902]]},
    ]


class Dcp1WriterTest(unittest.TestCase):
    def test_magic_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P_0_0.dcp1"
            dcp1.write_pack(path, "P_0_0", fake_roads())
            self.assertEqual(path.read_bytes()[:4], b"DCP1")


if __name__ == "__main__":
    unittest.main()
