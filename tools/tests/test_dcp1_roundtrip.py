"""Step 2.4.2: DCP1 round-trip — values equal, bytes deterministic."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pack"))
import dcp1  # noqa: E402

RECORDS = [
    {"type": "road", "id": 1, "name": "Alpha St", "highway": "residential",
     "lanes": 2, "oneway": 0, "maxspeed_kmh": 48.0, "length_m": 120.5,
     "nodes": [[-77.010, 38.890], [-77.011, 38.891]], "src": "OSM"},
    {"type": "road", "id": 5, "name": "", "highway": "service",
     "lanes": 1, "oneway": 1, "maxspeed_kmh": 16.0, "length_m": 30.0,
     "nodes": [[-77.020, 38.880]], "src": "PROC"},
    {"type": "building", "id": 9, "name": "Hall", "height_m": 12.5,
     "levels": 4, "area_m2": 800.0,
     "ring": [[-77.0, 38.8], [-77.001, 38.8], [-77.001, 38.801], [-77.0, 38.801]],
     "src": "COUNTY"},
]


class TestDcp1Roundtrip(unittest.TestCase):
    def _write(self, tmp, name):
        path = str(Path(tmp) / name)
        dcp1.write_pack(path, "P_1_0", RECORDS,
                        bounds={"west": -77.04, "south": 38.88,
                                "east": -77.03, "north": 38.89})
        return path

    def test_roundtrip_equal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "a.dcp1")
            self.assertEqual(dcp1.read_pack(path), RECORDS)

    def test_deterministic_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = self._write(tmp, "a.dcp1")
            p2 = self._write(tmp, "b.dcp1")
            self.assertEqual(Path(p1).read_bytes(), Path(p2).read_bytes())

    def test_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "a.dcp1")
            data = bytearray(Path(path).read_bytes())
            data[-1] ^= 0xFF
            Path(path).write_bytes(bytes(data))
            with self.assertRaises(Exception):
                dcp1.read_pack(path)


if __name__ == "__main__":
    unittest.main()
