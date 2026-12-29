import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pack"))
import dcp1


class TestDcp1Roundtrip(unittest.TestCase):
    def test_roundtrip_and_deterministic(self):
        records = {
            "roads": [
                {
                    "id": 201,
                    "highway": "primary",
                    "name": "Constitution Ave NW",
                    "lanes": 4,
                    "oneway": 0,
                    "maxspeed": 45.0,
                    "points": [[0.0, 0.0], [100.0, 0.0], [200.0, 10.0]],
                    "src": "OSM",
                },
                {
                    "id": 205,
                    "highway": "residential",
                    "name": "7th St NW",
                    "lanes": 2,
                    "oneway": 1,
                    "maxspeed": 25.0,
                    "points": [[50.0, -25.0], [50.0, 75.0]],
                    "src": "PROC",
                },
            ],
            "buildings": [
                {
                    "id": 9001,
                    "building": "civic",
                    "name": "National Gallery",
                    "height": 24.5,
                    "levels": 4,
                    "footprint": [[10.0, 10.0], [60.0, 10.0], [60.0, 40.0], [10.0, 40.0]],
                    "src": "DERIVED",
                }
            ],
        }
        bounds = {"west": -77.053, "south": 38.883, "east": -77.0395, "north": 38.892}

        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "pack1.dcp1"
            p2 = Path(tmp) / "pack2.dcp1"
            dcp1.write_pack(p1, "P_0_0", records, bounds=bounds)
            dcp1.write_pack(p2, "P_0_0", records, bounds=bounds)

            self.assertEqual(p1.read_bytes(), p2.read_bytes())

            loaded = dcp1.read_pack(p1)
            self.assertEqual(loaded["header"]["pack_id"], "P_0_0")
            self.assertEqual(loaded["header"]["bounds"], bounds)
            self.assertEqual(loaded["roads"], records["roads"])
            self.assertEqual(loaded["buildings"], records["buildings"])


if __name__ == "__main__":
    unittest.main()
