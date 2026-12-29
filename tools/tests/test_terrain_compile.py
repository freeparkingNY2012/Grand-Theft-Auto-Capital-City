import base64
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import compile as tc  # noqa: E402
import dtm  # noqa: E402


def _synthetic_clip(path: Path, west, east, south, north, cols=60, rows=60):
    """A DEMR1 clip with a ramp in metres: 0 m at the south-west, 40 m north-east."""
    vals = []
    for r in range(rows):
        for c in range(cols):
            vals.append(40.0 * ((r / (rows - 1)) + (c / (cols - 1))) / 2.0)
    body = struct.pack(f"<{cols * rows}f", *vals)
    header = {
        "format": "DEMR1",
        "sample_type": "float32",
        "byte_order": "little",
        "row_order": "south_to_north",
        "columns": cols,
        "rows": rows,
        "nodata": -9999.0,
        "source": "usgs_dem",
        "bounds_wgs84": {"west": west, "east": east, "south": south, "north": north},
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }
    path.write_text(json.dumps(header), encoding="utf-8")


class TestTerrainCompile(unittest.TestCase):
    def test_every_grid_tile_is_written_and_reads_back(self):
        grid = ROOT / "config" / "terrain_grid.csv"
        tiles = list(tc.read_grid(grid))
        self.assertEqual(len(tiles), 40)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            clip = tmp / "clip.json"
            # Cover the whole pilot grid with the synthetic clip.
            west = min(b["west"] for _, b in tiles) - 0.01
            east = max(b["east"] for _, b in tiles) + 0.01
            south = min(b["south"] for _, b in tiles) - 0.01
            north = max(b["north"] for _, b in tiles) + 0.01
            _synthetic_clip(clip, west, east, south, north)
            count, lo, hi = tc.compile_tiles(clip, grid, tmp / "out")
            self.assertEqual(count, 40)
            self.assertLess(lo, hi)
            self.assertGreaterEqual(lo, 0.0)
            self.assertLessEqual(hi, 40.0)
            written = sorted(p.name for p in (tmp / "out").glob("*.dtm"))
            self.assertEqual(len(written), 40)
            tile = dtm.read_tile(tmp / "out" / written[0])
            self.assertEqual(tile["header"]["columns"], 33)
            self.assertEqual(tile["header"]["rows"], 33)


if __name__ == "__main__":
    unittest.main()
