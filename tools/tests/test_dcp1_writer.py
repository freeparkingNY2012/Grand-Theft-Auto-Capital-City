import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pack"))
import dcp1  # noqa: E402


class TestDcp1Writer(unittest.TestCase):
    def test_magic_is_dcp1(self):
        records = {
            "road": [
                {"id": 1, "x1": 0.0, "y1": 0.0, "x2": 10.0, "y2": 0.0,
                 "width": 6.0, "lanes": 2, "oneway": False,
                 "maxspeed": 13.0, "name": "Main St", "src": "OSM"},
                {"id": 2, "x1": 10.0, "y1": 0.0, "x2": 20.0, "y2": 0.0,
                 "width": 6.0, "lanes": 2, "oneway": False,
                 "maxspeed": 13.0, "name": "Main St", "src": "OSM"},
            ],
        }
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "test.pack")
            dcp1.write_pack(path, "P_0_0", records,
                            bounds={"west": 0, "south": 0, "east": 1000, "north": 1000})
            with open(path, "rb") as fh:
                magic = fh.read(4)
            self.assertEqual(magic, b"DCP1")


if __name__ == "__main__":
    unittest.main()
