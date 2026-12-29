import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data"))
import dem


class TestDem(unittest.TestCase):
    def test_tiny_tile_interpolation_and_nodata(self):
        # 3x3 big-endian int16 tile (row 0 = north, row 2 = south)
        samples = [
            10, 20, 30,
            40, 50, 60,
            70, dem.NODATA, 90,
        ]
        raw = struct.pack(">9h", *samples)
        with tempfile.TemporaryDirectory() as tmp:
            tile_path = Path(tmp) / "N38W078.hgt"
            tile_path.write_bytes(raw)
            reader = dem.DemReader(tmp, size=3)

            # Top-left corner (lat=39.0 -> frac 1.0, lon=-78.0 -> frac 0.0)
            self.assertAlmostEqual(reader.elevation(-78.0, 38.999999), 10.0, places=3)
            # Center (lat=38.5, lon=-77.5) -> sample 50
            self.assertAlmostEqual(reader.elevation(-77.5, 38.5), 50.0, places=5)
            # Tile edge midpoint between 10 and 20
            self.assertAlmostEqual(reader.elevation(-77.75, 38.999999), 15.0, places=3)
            # Exact nodata sample returns None
            self.assertIsNone(reader.elevation(-77.5, 38.0))
            # Nodata fallback near bottom-middle (between 50, 60, NODATA, 90)
            val = reader.elevation(-77.4, 38.1)
            self.assertIsNotNone(val)


if __name__ == "__main__":
    unittest.main()
