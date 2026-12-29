import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pack"))
import dcp1  # noqa: E402

RECORDS = {
    "road": [
        {"id": 1, "x1": 100.0, "y1": 200.0, "x2": 110.0, "y2": 200.0,
         "width": 6.0, "lanes": 2, "oneway": False,
         "maxspeed": 13.0, "name": "Main St", "src": "OSM"},
        {"id": 2, "x1": 110.0, "y1": 200.0, "x2": 120.0, "y2": 205.0,
         "width": 8.0, "lanes": 4, "oneway": True,
         "maxspeed": 20.0, "name": "Broadway", "src": "TIGER"},
    ],
    "building": [
        {"id": 1, "ring": "0,0 10,0 10,10 0,10", "height": 12.0,
         "levels": 3, "name": "Tower", "src": "OSM"},
        {"id": 2, "ring": "20,20 30,20 30,30 20,30", "height": 5.0,
         "levels": 1, "name": "Hut", "src": "PROC"},
    ],
}


class TestDcp1Roundtrip(unittest.TestCase):
    def _write(self, d):
        path = os.path.join(d, "rt.pack")
        dcp1.write_pack(path, "P_1_2", RECORDS,
                        bounds={"west": 0, "south": 0, "east": 1000, "north": 1000})
        return path

    def test_roundtrip_every_value_equal(self):
        with tempfile.TemporaryDirectory() as d:
            path = self._write(d)
            _, back = dcp1.read_pack(path)
            self.assertEqual(back, RECORDS)

    def test_deterministic_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p1 = self._write(d)
            p2 = os.path.join(d, "rt2.pack")
            dcp1.write_pack(p2, "P_1_2", RECORDS,
                            bounds={"west": 0, "south": 0, "east": 1000, "north": 1000})
            with open(p1, "rb") as fh:
                b1 = fh.read()
            with open(p2, "rb") as fh:
                b2 = fh.read()
            self.assertEqual(b1, b2)


if __name__ == "__main__":
    unittest.main()
