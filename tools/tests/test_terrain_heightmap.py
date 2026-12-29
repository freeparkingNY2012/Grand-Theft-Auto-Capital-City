import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "terrain"))
import gen_heightmap


class TestTerrainHeightmap(unittest.TestCase):
    def test_deterministic_and_river_level(self):
        h1 = gen_heightmap.generate_pack_heights("P_0_0", 0, 0)
        h2 = gen_heightmap.generate_pack_heights("P_0_0", 0, 0)
        self.assertEqual(h1, h2)
        self.assertEqual(len(h1), gen_heightmap.GRID_SIZE)
        self.assertEqual(len(h1[0]), gen_heightmap.GRID_SIZE)
        # River cells on the south edge must be 0.0
        self.assertTrue(all(v == 0.0 for v in h1[0]))


if __name__ == "__main__":
    unittest.main()
