#!/usr/bin/env python3
"""Three-way schema parity for DCP1, without Godot.

docs/tech/DCP1.md, tools/pack/dcp1.py and game/world/streaming/dcp1_reader.gd all
carry the field order. If they drift, the two readers disagree on a real file and
nobody notices until the game runs — which is exactly the half this sandbox cannot
run. So this test compares the three lists here, in pure Python.

Run: python3 -m unittest tools/tests/test_dcp1_schema_parity.py
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

SPEC = ROOT / "docs" / "tech" / "DCP1.md"
GDSCRIPT = ROOT / "game" / "world" / "streaming" / "dcp1_reader.gd"


def fields_from_spec(rtype: str) -> list[str]:
    """Field names in the section of the spec that starts '### <n>.<m> `<rtype>`'."""
    text = SPEC.read_text(encoding="utf-8")
    match = re.search(rf"^### \d+\.\d+ `{rtype}`\s*$(.*?)(?=^### |\Z)", text, re.M | re.S)
    if not match:
        raise AssertionError(f"{SPEC}: no section for record type {rtype!r}")
    names = []
    for line in match.group(1).splitlines():
        row = re.match(r"^\|\s*`([a-z0-9_]+)`\s*\|", line)
        if row:
            names.append(row.group(1))
    return names


def fields_from_gdscript(rtype: str) -> list[str]:
    text = GDSCRIPT.read_text(encoding="utf-8")
    # Start at the FIELDS constant: the file's header comment also contains
    # '"building": [record, ...]' and must not be mistaken for the real table.
    start = text.index("const FIELDS := {")
    block = re.search(rf'"{rtype}": \[(.*?)\n\t\],', text[start:], re.S)
    if not block:
        raise AssertionError(f"{GDSCRIPT}: no FIELDS entry for record type {rtype!r}")
    return re.findall(r'\["([a-z0-9_]+)",\s*"[a-z]+"\]', block.group(1))


def fields_from_python(rtype: str) -> list[str]:
    return [name for name, _kind in dcp1.FIELDS[rtype]]


class SchemaParityTest(unittest.TestCase):
    def test_spec_python_and_gdscript_agree_on_field_order(self):
        for rtype in ("road", "building"):
            with self.subTest(rtype=rtype):
                spec = fields_from_spec(rtype)
                py = fields_from_python(rtype)
                gd = fields_from_gdscript(rtype)
                self.assertTrue(spec, f"spec listed no fields for {rtype}")
                self.assertEqual(py, spec, f"{rtype}: tools/pack/dcp1.py differs from the spec")
                self.assertEqual(gd, spec, f"{rtype}: dcp1_reader.gd differs from the spec")

    def test_record_order_agrees(self):
        text = GDSCRIPT.read_text(encoding="utf-8")
        gd_order = re.search(r"const RECORD_ORDER := \[(.*?)\]", text, re.S)
        self.assertIsNotNone(gd_order, "dcp1_reader.gd has no RECORD_ORDER")
        gd = re.findall(r'"([a-z]+)"', gd_order.group(1))
        self.assertEqual(gd, dcp1.RECORD_ORDER)

    def test_src_enum_agrees(self):
        text = GDSCRIPT.read_text(encoding="utf-8")
        gd_enum = re.search(r"const SRC_ENUM := \[(.*?)\]", text, re.S)
        self.assertIsNotNone(gd_enum, "dcp1_reader.gd has no SRC_ENUM")
        gd = re.findall(r'"([A-Z]+)"', gd_enum.group(1))
        self.assertEqual(gd, dcp1.SRC_ENUM)

    def test_the_parsers_really_read_the_files(self):
        # A parser that silently returned [] would make the comparisons above pass
        # for the wrong reason, so pin the expected first and last field names.
        self.assertEqual(fields_from_spec("road")[0], "osm_id")
        self.assertEqual(fields_from_spec("road")[-1], "src_maxspeed")
        self.assertEqual(fields_from_spec("building")[0], "osm_id")
        self.assertEqual(fields_from_spec("building")[-1], "src_name")
        self.assertEqual(fields_from_gdscript("building")[-1], "src_name")


if __name__ == "__main__":
    unittest.main()
