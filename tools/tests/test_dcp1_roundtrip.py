"""Round-trip test (step 2.4.2): write a pack, read it back, check every
value is equal; writing the same pack twice gives identical bytes; corrupt
packs are rejected."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

ROADS = [
    {"id": 1, "src": "OSM", "highway": "primary", "name": "Pennsylvania Avenue",
     "lanes": 4, "oneway": "no", "maxspeed": 25,
     "geom": [[-77.0502345, 38.8899541], [-77.0432981, 38.8901213], [-77.0100123, 38.8901213]]},
    {"id": 2, "src": "TIGER", "highway": "residential", "name": "",
     "lanes": 0, "oneway": "no", "maxspeed": 0,
     "geom": [[-77.0521000, 38.8830000], [-77.0480000, 38.8875000]]},
]
BUILDINGS = [
    {"id": 11, "src": "OSM", "building": "government", "name": "Capitol",
     "height": 39, "levels": 12,
     "geom": [[-76.9999000, 38.8899000], [-76.9990001, 38.8899000],
              [-76.9990001, 38.8905000], [-76.9999000, 38.8905000],
              [-76.9999000, 38.8899000]]},
    {"id": 12, "src": "PROC", "building": "yes", "name": "",
     "height": 0, "levels": 0,
     "geom": [[-77.0200000, 38.8870000], [-77.0190000, 38.8870000],
              [-77.0190000, 38.8880000], [-77.0200000, 38.8870000]]},
]
RECORDS = {"roads": ROADS, "buildings": BUILDINGS}


def fixed(values):
    return [(round(lon * 10000000), round(lat * 10000000)) for lon, lat in values]


def comparable(records):
    out = {}
    for type_name, rows in records.items():
        out[type_name] = [
            {
                **{k: v for k, v in row.items() if k != "geom"},
                "geom": fixed(row.get("geom", [])),
            }
            for row in rows
        ]
    return out


class TestDcp1RoundTrip(unittest.TestCase):
    def test_values_survive_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d) / "P_0_0.dcp"
            dcp1.write_pack(pack, "P_0_0", RECORDS)
            header, read_back = dcp1.read_pack(pack)
        self.assertEqual(header["pack_id"], "P_0_0")
        self.assertEqual(header["schema_version"], 1)
        self.assertEqual(header["counts"], {"roads": len(ROADS), "buildings": len(BUILDINGS)})
        self.assertEqual(comparable(read_back), comparable(RECORDS))

    def test_writing_twice_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as d:
            pack_a = Path(d) / "a.dcp"
            pack_b = Path(d) / "b.dcp"
            dcp1.write_pack(pack_a, "P_0_0", RECORDS)
            dcp1.write_pack(pack_b, "P_0_0", RECORDS)
            self.assertEqual(pack_a.read_bytes(), pack_b.read_bytes())

    def test_corrupt_body_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d) / "P_0_0.dcp"
            dcp1.write_pack(pack, "P_0_0", RECORDS)
            raw = bytearray(pack.read_bytes())
            raw[-1] ^= 0xFF  # flip a byte inside the compressed body
            pack.write_bytes(bytes(raw))
            with self.assertRaises(ValueError):
                dcp1.read_pack(pack)

    def test_bad_magic_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d) / "P_0_0.dcp"
            dcp1.write_pack(pack, "P_0_0", RECORDS)
            raw = bytearray(pack.read_bytes())
            raw[0] = ord("X")
            pack.write_bytes(bytes(raw))
            with self.assertRaises(ValueError):
                dcp1.read_pack(pack)

    def test_truncated_pack_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d) / "P_0_0.dcp"
            dcp1.write_pack(pack, "P_0_0", RECORDS)
            raw = pack.read_bytes()
            pack.write_bytes(raw[: len(raw) - 5])
            with self.assertRaises(ValueError):
                dcp1.read_pack(pack)


if __name__ == "__main__":
    unittest.main()
