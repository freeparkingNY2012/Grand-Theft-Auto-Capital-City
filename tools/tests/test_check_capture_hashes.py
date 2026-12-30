"""Tests for tools/check_capture_hashes.py, the duplicate-picture guard.

Each test writes fake PNGs (signature plus filler bytes) into a temp folder and
a scene list, then checks the guard's verdict. No Godot or display is needed.
"""
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check_capture_hashes as guard  # noqa: E402

SIG = b"\x89PNG\r\n\x1a\n"


class CaptureHashTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        self.out = self.root / "preview"
        self.out.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def write_png(self, name, filler):
        (self.out / f"{name}.png").write_bytes(SIG + filler)

    def scene_list(self, lines):
        path = self.root / "preview_scenes.txt"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    def test_distinct_captures_pass(self):
        self.write_png("main", b"a")
        self.write_png("reader_test", b"b")
        rows, errors, notes = guard.check(
            self.out, self.scene_list(["scenes/Main.tscn main", "scenes/tests/ReaderTest.tscn reader_test"])
        )
        self.assertEqual(errors, [])
        self.assertEqual(notes, [])
        self.assertEqual([r[0] for r in rows], ["main", "reader_test"])

    def test_identical_images_from_different_scenes_fail(self):
        self.write_png("main", b"same")
        self.write_png("reader_test", b"same")
        _rows, errors, _notes = guard.check(
            self.out, self.scene_list(["scenes/Main.tscn main", "scenes/tests/ReaderTest.tscn reader_test"])
        )
        self.assertEqual(len(errors), 1)
        self.assertIn("different scenes", errors[0])
        self.assertIn("main", errors[0])
        self.assertIn("reader_test", errors[0])

    def test_same_scene_identical_images_are_allowed(self):
        # PilotStreamed is listed twice (roads, buildings) on purpose.
        self.write_png("roads", b"same")
        self.write_png("buildings", b"same")
        _rows, errors, notes = guard.check(
            self.out, self.scene_list(["scenes/PilotStreamed.tscn roads", "scenes/PilotStreamed.tscn buildings"])
        )
        self.assertEqual(errors, [])
        self.assertEqual(len(notes), 1)
        self.assertIn("allowed", notes[0])

    def test_missing_capture_fails(self):
        self.write_png("main", b"a")
        _rows, errors, _notes = guard.check(
            self.out, self.scene_list(["scenes/Main.tscn main", "scenes/Other.tscn other"])
        )
        self.assertEqual(len(errors), 1)
        self.assertIn("other", errors[0])
        self.assertIn("no capture", errors[0])

    def test_empty_capture_fails(self):
        (self.out / "main.png").write_bytes(b"")
        _rows, errors, _notes = guard.check(self.out, self.scene_list(["scenes/Main.tscn main"]))
        self.assertEqual(len(errors), 1)
        self.assertIn("empty", errors[0])

    def test_non_png_fails(self):
        (self.out / "main.png").write_bytes(b"not a picture at all")
        _rows, errors, _notes = guard.check(self.out, self.scene_list(["scenes/Main.tscn main"]))
        self.assertEqual(len(errors), 1)
        self.assertIn("not a PNG", errors[0])

    def test_comments_and_blank_lines_are_skipped(self):
        self.write_png("main", b"a")
        _rows, errors, _notes = guard.check(
            self.out, self.scene_list(["# header", "", "scenes/Main.tscn main"])
        )
        self.assertEqual(errors, [])

    def test_main_returns_1_on_duplicate_and_writes_manifest(self):
        self.write_png("main", b"same")
        self.write_png("reader_test", b"same")
        scenes = self.scene_list(["scenes/Main.tscn main", "scenes/tests/ReaderTest.tscn reader_test"])
        code = guard.main(["check_capture_hashes.py", str(self.out), str(scenes)])
        self.assertEqual(code, 1)
        self.assertTrue((self.out / "capture_hashes.txt").is_file())

    def test_main_returns_0_when_all_distinct(self):
        self.write_png("main", b"a")
        scenes = self.scene_list(["scenes/Main.tscn main"])
        self.assertEqual(guard.main(["check_capture_hashes.py", str(self.out), str(scenes)]), 0)

    def test_main_usage_error(self):
        self.assertEqual(guard.main(["check_capture_hashes.py"]), 2)


if __name__ == "__main__":
    unittest.main()
