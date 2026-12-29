"""Step 2.3.2: write a pack with two fake roads; first 4 bytes are DCP1."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pack"))
import dcp1  # noqa: E402

FAKE_ROADS = [
    {"type": "road", "id": 1, "name": "Alpha St", "highway": "residential",
     "lanes": 2, "oneway": 0, "maxspeed_kmh": 48.0, "length_m": 120.5,
     "nodes": [[-77.010, 38.890], [-77.011, 38.891]], "src": "OSM"},
    {"type": "road", "id": 2, "name": "Beta Ave", "highway": "primary",
     "lanes": 4, "oneway": 1, "maxspeed_kmh": 72.0, "length_m": 240.25,
     "nodes": [[-77.020, 38.880], [-77.021, 38.881], [-77.022, 38.882]],
     "src": "TIGER"},
]


class TestDcp1Writer(unittest.TestCase):
    def test_magic_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "two_roads.dcp1")
            dcp1.write_pack(path, "P_0_0", FAKE_ROADS)
            with open(path, "rb") as f:
                self.assertEqual(f.read(4), b"DCP1")


if __name__ == "__main__":
    unittest.main()
