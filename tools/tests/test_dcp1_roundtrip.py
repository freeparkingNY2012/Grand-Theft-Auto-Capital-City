"""Round-trip test for the DCP1 writer and reader (step 2.4.2).

Write a pack, read it back, and check every value is equal. Also check that
writing the same pack twice gives identical bytes (deterministic).
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pack"))
import dcp1  # noqa: E402


# Integer coordinates, so the round-trip is exact: points are stored as
# delta-coded ints (see docs/tech/DCP1.md) and come back as ints.
ROADS = [
    {
        "id": 1,
        "highway": "primary",
        "name": "Main St",
        "lanes": 2,
        "oneway": 0,
        "maxspeed": 50,
        "points": [(100, 200), (150, 210), (200, 220)],
    },
    {
        "id": 2,
        "highway": "residential",
        "name": "Side Rd",
        "lanes": 1,
        "oneway": 1,
        "maxspeed": 25,
        "points": [(300, 400), (350, 410)],
    },
]

BUILDINGS = [
    {
        "id": 10,
        "building": "yes",
        "height": 12.5,
        "building:levels": 3.0,
        "name": "Tower",
        "points": [(10, 10), (90, 10), (90, 90), (10, 90)],
    },
]


class RoundTripTest(unittest.TestCase):
    def test_roads_round_trip_and_write_is_deterministic(self):
        # Roads: int, string, and points fields.
        with tempfile.TemporaryDirectory() as tmp:
            path_a = os.path.join(tmp, "a.dcp1")
            path_b = os.path.join(tmp, "b.dcp1")

            dcp1.write_pack(path_a, "P_0_0", ROADS)
            dcp1.write_pack(path_b, "P_0_0", ROADS)

            # Deterministic: same input -> identical bytes.
            with open(path_a, "rb") as fa, open(path_b, "rb") as fb:
                self.assertEqual(fa.read(), fb.read())

            # Round-trip: every value is equal.
            back = dcp1.read_pack(path_a)
            self.assertEqual(len(back), len(ROADS))
            for original, restored in zip(ROADS, back):
                self.assertEqual(set(original.keys()), set(restored.keys()))
                for key in original:
                    self.assertEqual(original[key], restored[key], "field %s" % key)

    def test_buildings_round_trip_with_floats(self):
        # Buildings: float, string, and points fields.
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "b.dcp1")
            dcp1.write_pack(path, "P_0_0", BUILDINGS)
            back = dcp1.read_pack(path)
            self.assertEqual(len(back), len(BUILDINGS))
            for original, restored in zip(BUILDINGS, back):
                self.assertEqual(set(original.keys()), set(restored.keys()))
                for key in original:
                    self.assertEqual(original[key], restored[key], "field %s" % key)


if __name__ == "__main__":
    unittest.main()
