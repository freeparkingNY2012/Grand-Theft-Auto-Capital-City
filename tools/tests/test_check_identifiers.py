"""Tests for tools/check_identifiers.py (issue #154, PR #150).

gdtoolkit's gdparse accepts a reserved word used as an identifier, so
tools/ready.sh [4/6] printed a clean run on a file Godot refuses to parse:
`static func _class_bucket(buckets, class_order, class_name: String)` at
game/world/roads/road_mesh.gd:488 on PR #150. The engine's own words came from
the runner: "SCRIPT ERROR: Parse Error: Expected parameter name." /
"at: GDScript::reload (res://_gdcheck_negative.gd:14)" (ci run 52641034396).

These tests prove the scanner fails on that construct and does not invent
problems in real files, so the check is not decorative.
"""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import check_identifiers  # noqa: E402


BROKEN = """extends Node
static func _class_bucket(buckets: Dictionary, class_order: Array, class_name: String) -> Dictionary:
\treturn buckets
"""

RENAMED = """extends Node
static func _class_bucket(buckets: Dictionary, class_order: Array, highway_class: String) -> Dictionary:
\tclass_order.append(highway_class)
\treturn buckets
"""

# Legal uses of the same words: dictionary keys and string contents. The scanner
# must not flag them, or every lane will start ignoring it.
LEGAL_KEYS = """extends Node
func record() -> Dictionary:
\treturn {"class_name": "residential", "signal": 3, "when": "now"}

func draw(match_id: int, in_range: bool) -> void:
\tpass
"""


class ScanSourceTest(unittest.TestCase):
    def test_reserved_parameter_is_a_problem(self) -> None:
        problems = check_identifiers.scan_source(BROKEN)
        self.assertEqual(len(problems), 1)
        self.assertIn("parameter `class_name` is a reserved word", problems[0])
        self.assertIn("line 2", problems[0])

    def test_renamed_parameter_is_clean(self) -> None:
        self.assertEqual(check_identifiers.scan_source(RENAMED), [])

    def test_dictionary_keys_and_strings_are_clean(self) -> None:
        self.assertEqual(check_identifiers.scan_source(LEGAL_KEYS), [])

    def test_reserved_function_name_is_a_problem(self) -> None:
        problems = check_identifiers.scan_source("extends Node\n\nfunc class_name() -> void:\n\tpass\n")
        self.assertEqual(len(problems), 1)
        self.assertIn("func name", problems[0])

    def test_reserved_variable_declaration_is_a_problem(self) -> None:
        problems = check_identifiers.scan_source("extends Node\n\nvar preload := 1\n")
        self.assertEqual(len(problems), 1)
        self.assertIn("var name `preload`", problems[0])

    def test_comment_text_is_not_scanned(self) -> None:
        problems = check_identifiers.scan_source("extends Node\nvar value := 1  # the class_name key lives here\n")
        self.assertEqual(problems, [])


class RepositoryTest(unittest.TestCase):
    def test_tracked_scripts_have_no_reserved_identifiers(self) -> None:
        """Regression guard: the shipped repo must be clean, not just the fixtures."""
        files = check_identifiers.tracked_gd_files()
        self.assertGreater(len(files), 0)
        found = []
        for path in files:
            text = (ROOT / path).read_text(encoding="utf-8", errors="replace")
            for problem in check_identifiers.scan_source(text):
                found.append(f"{path}:{problem}")
        self.assertEqual(found, [], "reserved word used as an identifier: " + "; ".join(found))

    def test_script_exit_codes(self) -> None:
        script = ROOT / "tools" / "check_identifiers.py"
        clean = subprocess.run([sys.executable, str(script), "--self-test"], capture_output=True, text=True)
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
        self.assertIn("SELF-TEST OK", clean.stdout)


if __name__ == "__main__":
    unittest.main()
