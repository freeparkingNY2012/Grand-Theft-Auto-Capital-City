"""Writer test (step 2.3.2): a pack written with two fake roads starts with
the magic bytes DCP1."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

ROADS = [
    {"id": 1, "src": "OSM", "highway": "primary", "name": "Pennsylvania Avenue",
     "lanes": 4, "oneway": "no", "maxspeed": 25,
     "geom": [[-77.0502345, 38.8899541], [-77.0432981, 38.8901213]]},
    {"id": 2, "src": "OSM", "highway": "secondary", "name": "Constitution Avenue",
     "lanes": 2, "oneway": "no", "maxspeed": 35,
     "geom": [[-77.0521112, 38.8930021], [-77.0400123, 38.8930011]]},
]


class TestDcp1Writer(unittest.TestCase):
    def test_first_four_bytes_are_dcp1(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d) / "P_0_0.dcp"
            dcp1.write_pack(pack, "P_0_0", {"roads": ROADS, "buildings": []})
            with open(pack, "rb") as fh:
                self.assertEqual(fh.read(4), b"DCP1")

    def test_pack_is_nonempty(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d) / "P_0_0.dcp"
            dcp1.write_pack(pack, "P_0_0", {"roads": ROADS, "buildings": []})
            self.assertGreater(pack.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
