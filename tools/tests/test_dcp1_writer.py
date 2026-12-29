"""Tests for the DCP1 writer (step 2.3.2). Run: python3 -m unittest tools/tests/test_dcp1_writer.py"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))

import dcp1  # noqa: E402


def fake_records():
    return {
        "bounds": {"west": 0.0, "south": 0.0, "east": 1000.0, "north": 1000.0},
        "road": [
            {"id": 101, "name": "Test Ave", "class": "primary", "centreline": "0 0;50 0;100 0", "lanes": 2,
             "width_m": 7.5, "src_lanes": dcp1.SRC_CODES["OSM"], "src_width": dcp1.SRC_CODES["PROC"]},
            {"id": 102, "name": "", "class": "residential", "centreline": "0 10;100 10", "lanes": -1,
             "width_m": 6.0, "src_lanes": dcp1.SRC_CODES["NONE"], "src_width": dcp1.SRC_CODES["PROC"]},
        ],
        "building": [],
    }


class WriterTest(unittest.TestCase):
    def test_writes_magic_DCP1(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "P_0_0.dcp1")
            dcp1.write_pack(path, "P_0_0", fake_records())
            with open(path, "rb") as fh:
                head = fh.read(4)
            self.assertEqual(head, b"DCP1")

    def test_header_counts_two_roads(self):
        import json, struct
        data = dcp1.encode_pack("P_0_0", fake_records())
        hlen = struct.unpack("<I", data[6:10])[0]
        header = json.loads(data[10:10 + hlen].decode("utf-8"))
        self.assertEqual(header["counts"], {"road": 2, "building": 0})
        self.assertEqual(struct.unpack("<H", data[4:6])[0], 1)

    def test_missing_field_is_refused(self):
        bad = fake_records()
        del bad["road"][0]["lanes"]
        with self.assertRaises(ValueError):
            dcp1.encode_pack("P_0_0", bad)

    def test_nan_is_refused(self):
        bad = fake_records()
        bad["road"][0]["width_m"] = float("nan")
        with self.assertRaises(ValueError):
            dcp1.encode_pack("P_0_0", bad)


if __name__ == "__main__":
    unittest.main()


class ReaderTest(unittest.TestCase):
    """Step 2.4.1: read_pack returns the records that were written."""

    def test_read_back_same_records(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "P_0_0.dcp1")
            src = fake_records()
            dcp1.write_pack(path, "P_0_0", src)
            got = dcp1.read_pack(path)
            self.assertEqual(got["pack_id"], "P_0_0")
            self.assertEqual(got["counts"], {"road": 2, "building": 0})
            self.assertEqual(got["records"]["road"], src["road"])
            self.assertEqual(got["records"]["building"], [])
