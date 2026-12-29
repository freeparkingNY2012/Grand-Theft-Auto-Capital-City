import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pack"))
import dcp1


class TestDcp1Writer(unittest.TestCase):
    def test_magic_header_two_fake_roads(self):
        records = {
            "roads": [
                {
                    "id": 101,
                    "highway": "primary",
                    "name": "Pennsylvania Ave NW",
                    "lanes": 4,
                    "oneway": 0,
                    "maxspeed": 40.0,
                    "points": [[0.0, 0.0], [100.0, 0.0]],
                    "src": "OSM",
                },
                {
                    "id": 102,
                    "highway": "residential",
                    "name": "14th St NW",
                    "lanes": 2,
                    "oneway": 1,
                    "maxspeed": 30.0,
                    "points": [[50.0, -50.0], [50.0, 50.0]],
                    "src": "OSM",
                },
            ],
            "buildings": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "test.dcp1"
            dcp1.write_pack(out_path, "P_0_0", records)
            magic = out_path.read_bytes()[:4]
            self.assertEqual(magic, b"DCP1")


if __name__ == "__main__":
    unittest.main()
