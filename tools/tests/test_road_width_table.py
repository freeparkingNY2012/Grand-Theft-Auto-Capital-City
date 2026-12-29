#!/usr/bin/env python3
"""The road class width table must be the same in GDScript and in Python.

Step 6.2.1 puts the width rule in `game/world/roads/road_mesh.gd`, but the same
numbers are what the compiler fills into packs (`tools/fuse/run.py`,
`config/fusion.yaml`). Two tables that drift apart would mean the game drawing a
primary road 11 m wide from a pack that said 12 m, with nothing to catch it: the
game's rule cannot be run in this sandbox, so it is read here instead.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import run as fuse_run  # noqa: E402


def gdscript_width_table() -> dict:
    text = (ROOT / "game" / "world" / "roads" / "road_mesh.gd").read_text(encoding="utf-8")
    match = re.search(r"const WIDTH_BY_CLASS_M := \{(.*?)\n\}", text, re.S)
    if not match:
        raise AssertionError("WIDTH_BY_CLASS_M is not in road_mesh.gd any more")
    table = {}
    for key, value in re.findall(r'"([a-z_]+)":\s*([0-9.]+)', match.group(1)):
        table[key] = float(value)
    return table


class TestRoadWidthTable(unittest.TestCase):
    def test_gdscript_matches_python(self):
        gd = gdscript_width_table()
        self.assertEqual(gd, fuse_run.WIDTH_BY_CLASS_M)

    def test_table_is_not_empty(self):
        self.assertGreaterEqual(len(gdscript_width_table()), 10)

    def test_known_widths(self):
        table = gdscript_width_table()
        self.assertEqual(table["motorway"], 14.0)
        self.assertEqual(table["primary"], 11.0)
        self.assertEqual(table["residential"], 7.0)
        self.assertEqual(table["footway"], 2.0)

    def test_the_rule_documents_its_order(self):
        text = (ROOT / "game" / "world" / "roads" / "road_mesh.gd").read_text(encoding="utf-8")
        rule = text[text.find("static func width_m_for"):]
        rule = rule[: rule.find("\n\n\n")]
        # width_mm first, then lanes, then the class table: the order DCP2 §3 sets
        self.assertLess(rule.find("width_mm"), rule.find("lanes"))
        self.assertLess(rule.find("lanes"), rule.find("WIDTH_BY_CLASS_M"))


if __name__ == "__main__":
    unittest.main()
