"""Round-trip and determinism tests for DCP1 (step 2.4.2).

Run: python3 -m unittest tools/tests/test_dcp1_roundtrip.py
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))

import dcp1  # noqa: E402

S = dcp1.SRC_CODES


def pack_records():
    roads = [
        {"id": 1000000000001, "name": "Constitution Avenue", "class": "primary", "centreline": "0 0;50 0;100 0", "lanes": 4,
         "width_m": 14.25, "src_lanes": S["OSM"], "src_width": S["PROC"]},
        {"id": 999999999999, "name": "", "class": "service", "centreline": "5 5;6 5", "lanes": -1,
         "width_m": 3.0, "src_lanes": S["NONE"], "src_width": S["PROC"]},
        {"id": 5, "name": "Rue de l'Église — ünïcode", "class": "tertiary", "centreline": "1 1;2 2;3 1", "lanes": 2,
         "width_m": 9.0, "src_lanes": S["OSM"], "src_width": S["OSM"]},
    ]
    buildings = [
        {"id": -7, "name": "Capitol", "height_m": 88.0, "levels": -1,
         "footprint": "0 0;10 0;10 10;0 10;0 0", "src_height": S["OSM"]},
        {"id": 8, "name": "", "height_m": 0.0, "levels": 3,
         "footprint": "100.5 200.25;110.5 200.25;110.5 210.25;100.5 210.25;100.5 200.25",
         "src_height": S["PROC"]},
    ]
    return {"bounds": {"west": 321926.565, "south": 4305796.248,
                       "east": 322926.565, "north": 4306796.248},
            "road": roads, "building": buildings}


class RoundTripTest(unittest.TestCase):
    def test_every_value_comes_back_equal(self):
        src = pack_records()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "P_0_0.dcp1")
            dcp1.write_pack(path, "P_0_0", src)
            got = dcp1.read_pack(path)
        self.assertEqual(got["records"]["road"], src["road"])
        self.assertEqual(got["records"]["building"], src["building"])
        self.assertEqual(got["bounds"], src["bounds"])
        self.assertEqual(got["counts"], {"road": 3, "building": 2})

    def test_same_pack_twice_gives_identical_bytes(self):
        a = dcp1.encode_pack("P_0_0", pack_records())
        b = dcp1.encode_pack("P_0_0", pack_records())
        self.assertEqual(a, b)
        with tempfile.TemporaryDirectory() as d:
            p1, p2 = os.path.join(d, "a.dcp1"), os.path.join(d, "b.dcp1")
            dcp1.write_pack(p1, "P_0_0", pack_records())
            dcp1.write_pack(p2, "P_0_0", pack_records())
            with open(p1, "rb") as f1, open(p2, "rb") as f2:
                self.assertEqual(f1.read(), f2.read())

    def test_flipped_body_byte_is_refused(self):
        data = bytearray(dcp1.encode_pack("P_0_0", pack_records()))
        data[-1] ^= 0xFF
        with self.assertRaises(dcp1.DCP1Error):
            dcp1.read_pack(bytes(data))

    def test_wrong_magic_is_refused(self):
        data = b"XXXX" + dcp1.encode_pack("P_0_0", pack_records())[4:]
        with self.assertRaises(dcp1.DCP1Error):
            dcp1.read_pack(data)


if __name__ == "__main__":
    unittest.main()
