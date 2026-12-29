#!/usr/bin/env python3
"""Incremental compiler tests on small, explicitly synthetic records."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import compile as compiler  # noqa: E402
import dcp1  # noqa: E402


class CompileTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.grid = self.root / "grid.csv"
        self.grid.write_text(
            "pack_id,west,south,east,north\n"
            "P_0_0,-77.053,38.883,-77.0395,38.892\n"
            "P_1_0,-77.0395,38.883,-77.026,38.892\n",
            encoding="utf-8",
        )
        self.fused = self.root / "fused"
        self.out = self.root / "packs"
        self.fused.mkdir()
        self._write_fused([self._road(1, "P_0_0")])

    @staticmethod
    def _road(osm_id, pack_id):
        return {
            "osm_id": osm_id,
            "pack_id": pack_id,
            "synthetic": True,
            "xy_mm": [[321000000, 4306000000], [321001000, 4306001000]],
            "highway": "residential",
            "name": "Synthetic road",
        }

    def _write_fused(self, roads):
        for mode, records in (("roads", roads), ("buildings", [])):
            (self.fused / f"{mode}.json").write_text(
                json.dumps({"synthetic": True, "records": records}),
                encoding="utf-8",
            )

    def test_unchanged_packs_keep_counts_and_only_changed_pack_rebuilds(self):
        first, error = compiler.compile_packs(self.grid, self.fused, self.out)
        self.assertIsNone(error)
        self.assertEqual((first["built"], first["rebuilt"], first["skipped"]), (2, 0, 0))
        self.assertEqual(sum(c.get("road", 0) for c in first["counts"].values()), 1)

        second, error = compiler.compile_packs(self.grid, self.fused, self.out)
        self.assertIsNone(error)
        self.assertEqual((second["built"], second["rebuilt"], second["skipped"]), (0, 0, 2))
        self.assertEqual(sum(c.get("road", 0) for c in second["counts"].values()), 1)
        manifest = json.loads((self.out / "manifest.json").read_text(encoding="utf-8"))
        old_hashes = {k: v["inputs_sha256"] for k, v in manifest["packs"].items()}

        self._write_fused([self._road(1, "P_0_0"), self._road(2, "P_1_0")])
        third, error = compiler.compile_packs(self.grid, self.fused, self.out)
        self.assertIsNone(error)
        self.assertEqual((third["built"], third["rebuilt"], third["skipped"]), (0, 1, 1))
        self.assertEqual(sum(c.get("road", 0) for c in third["counts"].values()), 2)
        manifest = json.loads((self.out / "manifest.json").read_text(encoding="utf-8"))
        self.assertNotEqual(manifest["packs"]["P_1_0"]["inputs_sha256"], old_hashes["P_1_0"])
        self.assertEqual(manifest["packs"]["P_0_0"]["inputs_sha256"], old_hashes["P_0_0"])
        for pack_id in ("P_0_0", "P_1_0"):
            header = dcp1.read_pack(self.out / f"{pack_id}.dcp")["header"]
            self.assertTrue(header["synthetic"])


if __name__ == "__main__":
    unittest.main()
