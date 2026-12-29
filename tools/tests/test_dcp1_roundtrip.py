"""Step 2.4.2: write a pack, read it back, compare every value; writing twice gives identical bytes.

Run: python3 -m unittest tools/tests/test_dcp1_roundtrip.py
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pack"))

import dcp1  # noqa: E402


def _sample():
    return {
        "road": [
            {"id": 1, "name": "Constitution Ave", "highway": "primary", "lanes": 4,
             "oneway": 1, "maxspeed_kmh": 40, "src": "osm",
             "points": [(323000.0, 4307000.0), (323100.5, 4307010.25), (323250.0, 4307020.0)]},
            {"id": 2, "name": "", "highway": "residential", "lanes": 0,
             "oneway": 0, "maxspeed_kmh": 0, "src": "proc",
             "points": [(323300.0, 4307030.0), (323299.99, 4307029.99)]},
            {"id": 9000000000, "name": "Constitution Ave", "highway": "primary", "lanes": 2,
             "oneway": 3, "maxspeed_kmh": 25, "src": "osm",
             "points": [(323400.0, 4307040.0), (323410.0, 4307045.0)]},
        ],
        "building": [
            {"id": 42, "name": "Capitol", "building": "yes", "height_cm": 6000000,
             "levels": 3, "src": "osm",
             "points": [(325700.0, 4306400.0), (325800.0, 4306400.0), (325800.0, 4306500.0), (325700.0, 4306500.0)]},
            {"id": 43, "name": "", "building": "office", "height_cm": 0,
             "levels": 0, "src": "proc", "points": []},
        ],
    }


class RoundTripTest(unittest.TestCase):
    def test_every_value_comes_back_equal(self):
        records = _sample()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "P_rt.dcp1")
            dcp1.write_pack(path, "P_rt", records)
            back = dcp1.read_pack(path)

        self.assertEqual(back["pack_id"], "P_rt")
        self.assertEqual(back["counts"], {"road": 3, "building": 2})
        for rtype in ("road", "building"):
            self.assertEqual(len(back[rtype]), len(records[rtype]), rtype)
            for got, want in zip(back[rtype], records[rtype]):
                for key, value in want.items():
                    if key == "points":
                        # the reader returns integer centimetres
                        expected = [(round(x * 100), round(y * 100)) for x, y in value]
                        self.assertEqual(got["points"], expected, key)
                    else:
                        self.assertEqual(got[key], value, key)

    def test_same_pack_gives_identical_bytes(self):
        a = dcp1.encode_pack("P_rt", _sample())
        b = dcp1.encode_pack("P_rt", _sample())
        self.assertEqual(a, b)

    def test_bad_checksum_is_rejected(self):
        data = bytearray(dcp1.encode_pack("P_rt", _sample()))
        data[-1] ^= 0xFF
        with self.assertRaises(ValueError):
            dcp1.decode_pack(bytes(data))


if __name__ == "__main__":
    unittest.main()
