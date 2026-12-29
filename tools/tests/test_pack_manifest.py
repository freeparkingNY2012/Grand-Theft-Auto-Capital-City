#!/usr/bin/env python3
"""Synthetic-pack precondition test for the Godot pack-index scene (4.1.1).

This test executes the real Python fusion/compiler on temporary, labelled
synthetic inputs. It does not claim to execute GDScript; the Godot scene's own
PASS check remains a separate, Godot-only check.
"""

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fuse"))
import utm  # noqa: E402


def run(*args):
    return subprocess.run(
        [sys.executable, *map(str, args)], cwd=ROOT,
        capture_output=True, text=True,
    )


class PackManifestTest(unittest.TestCase):
    def test_synthetic_manifest_has_eight_bounded_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clean = root / "clean"
            fused = root / "fused"
            packs = root / "packs"
            result = run(ROOT / "tools/make_test_pack.py", "--synthetic-clean", clean)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            result = run(
                ROOT / "tools/fuse/run.py", "--clean-dir", clean,
                "--out-dir", fused,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            result = run(
                ROOT / "tools/pack/compile.py", "--fused-dir", fused,
                "--out-dir", packs,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            manifest = json.loads((packs / "manifest.json").read_text(encoding="utf-8"))
            self.assertTrue(manifest["synthetic"])
            self.assertEqual(manifest["pack_count"], 8)
            self.assertEqual(len(manifest["packs"]), 8)
            with (ROOT / "config/pack_grid.csv").open(newline="", encoding="utf-8") as fh:
                grid = {row["pack_id"]: row for row in csv.DictReader(fh)}
            for pack_id, entry in manifest["packs"].items():
                bounds = entry["bounds_mm"]
                self.assertEqual(len(bounds), 4, pack_id)
                self.assertLess(bounds[0], bounds[2], pack_id)
                self.assertLess(bounds[1], bounds[3], pack_id)
                self.assertEqual(len(entry["pack_sha256"]), 64, pack_id)
                self.assertTrue((packs / f"{pack_id}.dcp").is_file(), pack_id)
                row = grid[pack_id]
                corners = [
                    utm.to_utm18n_mm(float(row[lon]), float(row[lat]))
                    for lon in ("west", "east") for lat in ("south", "north")
                ]
                expected = [
                    min(p[0] for p in corners), min(p[1] for p in corners),
                    max(p[0] for p in corners), max(p[1] for p in corners),
                ]
                self.assertEqual(bounds, expected, pack_id)


if __name__ == "__main__":
    unittest.main()
