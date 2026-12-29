"""Step 2.4.2: write a pack, read it back, every value equal; same records give identical bytes."""
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pack"))
import dcp1  # noqa: E402

RECORDS = [
    {"type": "road", "id": 101, "highway": "primary", "name": "Constitution Ave NW", "lanes": 4,
     "oneway": 0, "maxspeed": 40, "src": "osm:test",
     "pts": [(-77.0365123, 38.8930001), (-77.0300000, 38.8950000), (-77.0250000, 38.8961234)]},
    {"type": "road", "id": 102, "highway": "residential", "name": "", "lanes": None,
     "oneway": 1, "maxspeed": None, "src": "osm:test",
     "pts": [(-77.0100000, 38.8900000), (-77.0200000, 38.8910000)]},
    {"type": "building", "id": 9001, "name": "Capitol", "height_m": 88.125, "levels": None,
     "src": "osm:test", "pts": [(-77.0091000, 38.8899000), (-77.0090000, 38.8899000),
                                (-77.0090000, 38.8898000), (-77.0091000, 38.8898000)]},
    {"type": "building", "id": 9002, "name": "", "height_m": None, "levels": 3,
     "src": "procedural", "pts": [(-77.0400000, 38.8900000), (-77.0410000, 38.8900000),
                                  (-77.0410000, 38.8910000)]},
]


def _same(a, b):
    """Field-by-field equality. A missing name reads back as '' (docs/tech/DCP1.md section 4)."""
    for key in set(a) | set(b):
        av, bv = a.get(key), b.get(key)
        if key in ("name", "highway", "src") and av is None:
            av = ""
        if av != bv:
            return False, key
    return True, None


class RoundTripTest(unittest.TestCase):
    def test_every_value_equal_after_read_back(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "P_0_0.dcp1")
            dcp1.write_pack(path, "P_0_0", RECORDS)
            got = dcp1.read_pack(path)["records"]
            self.assertEqual(len(got), len(RECORDS))
            # order: roads first, then buildings (the file's table order)
            expected = [r for r in RECORDS if r["type"] == "road"] + [r for r in RECORDS if r["type"] == "building"]
            for want, have in zip(expected, got):
                ok, key = _same(want, have)
                self.assertTrue(ok, f"record {want['id']} differs at {key}: {want.get(key)!r} vs {have.get(key)!r}")

    def test_same_pack_written_twice_gives_identical_bytes(self):
        a = dcp1.encode_pack("P_0_0", RECORDS)
        b = dcp1.encode_pack("P_0_0", RECORDS)
        self.assertEqual(a, b)

    def test_body_checksum_is_checked(self):
        data = bytearray(dcp1.encode_pack("P_0_0", RECORDS))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.dcp1")
            data[-3] ^= 0xFF  # flip a bit inside the zlib stream
            with open(path, "wb") as fh:
                fh.write(bytes(data))
            with self.assertRaises(Exception):
                dcp1.read_pack(path)


if __name__ == "__main__":
    unittest.main()
