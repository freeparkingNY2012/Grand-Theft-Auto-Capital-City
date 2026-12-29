#!/usr/bin/env python3
"""Precondition test for step 4.1.1 (pack index), synthetic packs (D-016).

The Godot test scene (game/scenes/tests/PackIndexTest.tscn) is the real
4.1.1 test and can only run where Godot exists (CI). This Python test runs
anywhere and verifies the index's input: the compiled synthetic manifest
lists 8 packs, each with sane bounds. It does NOT execute any GDScript.
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "out" / "packs" / "pilot" / "manifest.json"


class PackManifestTest(unittest.TestCase):
    def test_manifest_has_eight_bounded_packs(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "pack" / "compile.py"), "--pilot"],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(len(manifest), 8)
        for pack_id, entry in manifest.items():
            bounds = entry["bounds"]
            self.assertLess(bounds["west"], bounds["east"], pack_id)
            self.assertLess(bounds["south"], bounds["north"], pack_id)
            self.assertIn("sha256", entry, pack_id)


if __name__ == "__main__":
    unittest.main()
