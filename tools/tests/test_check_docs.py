#!/usr/bin/env python3
"""Test for tools/check_docs.py on a throwaway tree.

Run: python3 -m unittest tools/tests/test_check_docs.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_docs  # noqa: E402


class CheckDocsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "tools").mkdir()
        (self.root / "tools" / "real.py").write_text("x = 1\n", encoding="utf-8")
        (self.root / "backlog").mkdir()
        (self.root / "docs").mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_naming_an_existing_file_is_clean(self):
        (self.root / "docs" / "OK.md").write_text("see `tools/real.py`\n", encoding="utf-8")
        _refs, outside, inside = check_docs.collect(self.root)
        self.assertEqual(outside, {})
        self.assertEqual(inside, {})

    def test_a_doc_naming_a_missing_file_is_an_error(self):
        (self.root / "docs" / "BAD.md").write_text("see `tools/gone.py`\n", encoding="utf-8")
        _refs, outside, inside = check_docs.collect(self.root)
        self.assertIn("tools/gone.py", outside)
        self.assertEqual(inside, {})
        self.assertEqual(check_docs.main(["--root", str(self.root)]), 1)

    def test_the_backlog_may_name_files_it_asks_for(self):
        (self.root / "backlog" / "BACKLOG.md").write_text("write `tools/later.py`\n", encoding="utf-8")
        _refs, outside, inside = check_docs.collect(self.root)
        self.assertEqual(outside, {})
        self.assertIn("tools/later.py", inside)
        self.assertEqual(check_docs.main(["--root", str(self.root)]), 0)

    def test_the_backlog_does_not_excuse_another_doc(self):
        (self.root / "backlog" / "BACKLOG.md").write_text("write `tools/later.py`\n", encoding="utf-8")
        (self.root / "docs" / "BAD.md").write_text("see `tools/later.py`\n", encoding="utf-8")
        _refs, outside, _inside = check_docs.collect(self.root)
        self.assertIn("tools/later.py", outside)

    def test_generated_and_data_directories_are_not_scanned(self):
        (self.root / "out").mkdir()
        (self.root / "out" / "NOTE.md").write_text("see `tools/missing_in_out.py`\n", encoding="utf-8")
        _refs, outside, inside = check_docs.collect(self.root)
        self.assertEqual(outside, {})
        self.assertEqual(inside, {})

    def test_a_line_marked_as_future_work_may_name_a_missing_file(self):
        (self.root / "docs" / "PLAN.md").write_text(
            "written by `tools/compile.py` (phase 3, not written yet)\n", encoding="utf-8"
        )
        _refs, outside, inside = check_docs.collect(self.root)
        self.assertEqual(outside, {})
        self.assertIn("tools/compile.py", inside)

    def test_the_future_marker_only_covers_its_own_line(self):
        (self.root / "docs" / "PLAN.md").write_text(
            "written by `tools/compile.py` (phase 3)\nand `tools/other.py` here\n", encoding="utf-8"
        )
        _refs, outside, _inside = check_docs.collect(self.root)
        self.assertIn("tools/other.py", outside)
        self.assertNotIn("tools/compile.py", outside)

    def test_the_append_only_log_is_not_link_checked(self):
        (self.root / "docs" / "LOG.md").write_text(
            "WORKFLOW.md used to say `LOG.md` and `STATUS.md`\n", encoding="utf-8"
        )
        _refs, outside, inside = check_docs.collect(self.root)
        self.assertEqual(outside, {})
        self.assertEqual(inside, {})

    def test_non_path_backticks_are_ignored(self):
        (self.root / "docs" / "OK.md").write_text("run `python3 -m unittest` then `--all`\n", encoding="utf-8")
        _refs, outside, inside = check_docs.collect(self.root)
        self.assertEqual(outside, {})
        self.assertEqual(inside, {})


if __name__ == "__main__":
    unittest.main()
