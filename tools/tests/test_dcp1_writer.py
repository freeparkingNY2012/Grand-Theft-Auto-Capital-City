"""Test the DCP1 writer (step 2.3.2).

Write a pack with two fake roads and check the file starts with the ``DCP1``
magic.
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pack"))
import dcp1  # noqa: E402


class WriterTest(unittest.TestCase):
    def test_pack_starts_with_magic(self):
        roads = [
            {
                "id": 1,
                "highway": "primary",
                "name": "Main St",
                "lanes": 2,
                "oneway": 0,
                "maxspeed": 50,
                "points": [(100.0, 200.0), (150.0, 210.0), (200.0, 220.0)],
            },
            {
                "id": 2,
                "highway": "residential",
                "name": "Side Rd",
                "lanes": 1,
                "oneway": 1,
                "maxspeed": 25,
                "points": [(300.0, 400.0), (350.0, 410.0)],
            },
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "test.dcp1")
            dcp1.write_pack(path, "P_0_0", roads)
            with open(path, "rb") as fh:
                head = fh.read(4)
            self.assertEqual(head, b"DCP1")


if __name__ == "__main__":
    unittest.main()
