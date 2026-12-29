"""Step 2.3.2: the DCP1 writer writes a file that starts with the magic DCP1.

Run: python3 -m unittest tools/tests/test_dcp1_writer.py
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pack"))

import dcp1  # noqa: E402


class WriterTest(unittest.TestCase):
    def test_two_fake_roads_start_with_magic(self):
        records = {
            "road": [
                {"id": 1, "name": "Road A", "highway": "primary", "lanes": 4,
                 "oneway": 1, "maxspeed_kmh": 40, "src": "osm",
                 "points": [(323000.0, 4307000.0), (323100.0, 4307010.0)]},
                {"id": 2, "name": "Road B", "highway": "residential", "lanes": 2,
                 "oneway": 2, "maxspeed_kmh": 0, "src": "osm",
                 "points": [(323200.0, 4307020.0), (323300.0, 4307030.0)]},
            ],
            "building": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "P_test.dcp1")
            dcp1.write_pack(path, "P_test", records)
            with open(path, "rb") as fh:
                head = fh.read(4)
        self.assertEqual(head, b"DCP1")


if __name__ == "__main__":
    unittest.main()
