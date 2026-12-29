"""Step 2.3.2: the DCP1 writer writes the magic (one test, as the step asks)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

import dcp1  # noqa: E402


class WriterTest(unittest.TestCase):
    def test_pack_with_two_fake_roads_starts_with_magic(self):
        roads = [
            {"id": 1, "name": "Fake Ave", "highway": "primary", "lanes": 4, "oneway": 0,
             "maxspeed_kmh": 40, "geom": [[0.0, 0.0], [100.0, 0.0]],
             "src": {"name": "OSM", "highway": "OSM", "lanes": "OSM", "maxspeed_kmh": "OSM", "geom": "OSM"}},
            {"id": 2, "name": "Fake St", "highway": "residential", "geom": [[0.0, 10.0], [50.0, 10.0]],
             "src": {"geom": "OSM", "highway": "OSM"}},
        ]
        fd, path = tempfile.mkstemp(suffix=".dcp1")
        os.close(fd)
        try:
            dcp1.write_pack(path, "P_0_0", {"road": roads})
            with open(path, "rb") as fh:
                self.assertEqual(fh.read(4), b"DCP1")
        finally:
            os.remove(path)


if __name__ == "__main__":
    unittest.main()
