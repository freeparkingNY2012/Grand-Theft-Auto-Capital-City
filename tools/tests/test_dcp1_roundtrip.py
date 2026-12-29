"""Step 2.4.2: DCP1 round trip and determinism (write, read back, compare; same bytes twice)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

import dcp1  # noqa: E402

BOUNDS = {"west": 322000.0, "south": 4306000.0, "east": 323000.0, "north": 4307000.0}


def sample_records():
    roads = [
        {"id": 10, "name": "Constitution Ave", "highway": "primary", "lanes": 4, "oneway": 0,
         "maxspeed_kmh": 40, "geom": [[322000.0, 4306000.0], [322500.5, 4306010.25]],
         "src": {"id": "OSM", "name": "OSM", "highway": "OSM", "lanes": "OSM", "oneway": "OSM",
                 "maxspeed_kmh": "OSM", "geom": "OSM"}},
        {"id": 7, "highway": "residential", "geom": [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]],
         "src": {"id": "OSM", "highway": "OSM", "geom": "OSM"}},
        {"id": 12, "name": "Fake Rd", "highway": "service", "lanes": 1, "geom": [[9.0, 9.0], [8.0, 8.0]],
         "src": {"name": "OSM", "highway": "OSM", "lanes": "PROC", "geom": "OSM"}},
    ]
    buildings = [
        {"id": -5, "height_m": 12.5, "levels": 4, "footprint": [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]],
         "src": {"height_m": "OSM", "levels": "OSM", "footprint": "OSM"}},
        {"id": 99, "name": "Capitol", "building": "yes", "height_m": 0.0,
         "footprint": [[5.0, 5.0], [6.0, 5.0], [6.0, 6.0], [5.0, 6.0]],
         "src": {"id": "OSM", "name": "OSM", "building": "OSM", "height_m": "PROC", "footprint": "OSM"}},
    ]
    return {"road": roads, "building": buildings}


class RoundTripTest(unittest.TestCase):
    def _write(self, records, name):
        fd, path = tempfile.mkstemp(suffix=".dcp1", prefix=name)
        os.close(fd)
        self.addCleanup(os.remove, path)
        dcp1.write_pack(path, "P_0_0", records, bounds=BOUNDS)
        return path

    def test_every_value_reads_back_equal(self):
        records = sample_records()
        path = self._write(records, "rt")
        back = dcp1.read_pack(path)
        self.assertEqual(back["records"], records)
        self.assertEqual(back["header"]["record_counts"], {"road": 3, "building": 2})
        self.assertEqual(back["header"]["pack_id"], "P_0_0")
        self.assertEqual(back["header"]["bounds"], BOUNDS)

    def test_same_pack_written_twice_gives_identical_bytes(self):
        a = self._write(sample_records(), "det_a")
        b = self._write(sample_records(), "det_b")
        with open(a, "rb") as fa, open(b, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())

    def test_empty_pack_round_trips(self):
        path = self._write({}, "empty")
        back = dcp1.read_pack(path)
        self.assertEqual(back["records"], {"road": [], "building": []})

    def test_corrupt_body_is_rejected(self):
        path = self._write(sample_records(), "corrupt")
        data = bytearray(open(path, "rb").read())
        data[-3] ^= 0xFF
        open(path, "wb").write(bytes(data))
        with self.assertRaises(ValueError):
            dcp1.read_pack(path)


if __name__ == "__main__":
    unittest.main()
