"""Steps 2.3.2 and 2.4.1: the DCP1 writer writes the magic, and the reader reads it back."""
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pack"))
import dcp1  # noqa: E402


def two_fake_roads():
    return [
        {"type": "road", "id": 1, "highway": "primary", "name": "Fake Road A", "lanes": 4,
         "oneway": 0, "maxspeed": 40, "src": "test", "pts": [(-77.0500000, 38.8900000), (-77.0490000, 38.8900000)]},
        {"type": "road", "id": 2, "highway": "residential", "name": "", "lanes": None,
         "oneway": 1, "maxspeed": None, "src": "test", "pts": [(-77.0400000, 38.8910000), (-77.0390000, 38.8920000)]},
    ]


class WriterTest(unittest.TestCase):
    def test_first_four_bytes_are_magic(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "P_0_0.dcp1")
            dcp1.write_pack(path, "P_0_0", two_fake_roads())
            with open(path, "rb") as fh:
                self.assertEqual(fh.read(4), b"DCP1")

    def test_reader_returns_the_two_roads_written(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "P_0_0.dcp1")
            dcp1.write_pack(path, "P_0_0", two_fake_roads())
            got = dcp1.read_pack(path)
            self.assertEqual(got["header"]["counts"], {"road": 2, "building": 0})
            self.assertEqual(len(got["records"]), 2)
            self.assertEqual(got["records"][0]["name"], "Fake Road A")
            self.assertIsNone(got["records"][1]["lanes"])


if __name__ == "__main__":
    unittest.main()
