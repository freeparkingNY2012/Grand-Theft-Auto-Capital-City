"""Unit tests for tools/data/get_png.py — the read side of post_png.py.

post_png.py posts a PNG as base64 text, one PR comment per chunk, with a
"## {name}, part {i} of {n}" header and a ```base64 fence. get_png.py lists the
PR's comments, extracts the chunks, concatenates them in order, base64-decodes
them, and writes the PNG. These tests exercise the pure parse/completeness/
refusal logic without network by monkeypatching list_comments.
"""
import base64
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "data"))

import get_png  # noqa: E402


def make_comment(name: str, index: int, total: int, b64_chunk: str) -> dict:
    """Build a comment dict matching post_png.py's format.

    b64_chunk is a slice of the base64 string (post_png.py base64-encodes the
    whole PNG into one string, then slices that string into CHUNK-char parts).
    """
    body = f"## {name}, part {index} of {total}\n```base64\n{b64_chunk}\n```\n"
    return {"body": body}


def make_chunks(name: str, total: int, b64: str, chunk_size: int = 10) -> list[dict]:
    """Build a full set of comments for one capture.

    b64 is the full base64 string; it is sliced at chunk_size char boundaries
    (matching how post_png.py slices the base64 string).
    """
    comments = []
    for i in range(1, total + 1):
        part = b64[(i - 1) * chunk_size: i * chunk_size]
        comments.append(make_comment(name, i, total, part))
    return comments


class TestExtractChunks(unittest.TestCase):
    def test_extracts_all_parts_in_order(self):
        b64 = base64.b64encode(bytes(range(256))).decode("ascii")
        comments = make_chunks("roads.png (ci run 1, attempt 1)", 3, b64)
        chunks = get_png.extract_chunks(comments, label="", run_id="")
        self.assertEqual(len(chunks), 3)
        self.assertEqual([c[1] for c in chunks], [1, 2, 3])
        self.assertEqual(chunks[0][2], 3)

    def test_label_filter(self):
        b64 = base64.b64encode(bytes(range(256))).decode("ascii")
        comments = make_chunks("roads.png (ci run 1, attempt 1)", 2, b64)
        chunks = get_png.extract_chunks(comments, label="roads.png (ci run 1, attempt 1)", run_id="")
        self.assertEqual(len(chunks), 2)

    def test_run_id_filter(self):
        b64 = base64.b64encode(bytes(range(256))).decode("ascii")
        comments = make_chunks("roads.png (ci run 52627186678, attempt 1)", 2, b64)
        chunks = get_png.extract_chunks(comments, label="", run_id="52627186678")
        self.assertEqual(len(chunks), 2)
        chunks2 = get_png.extract_chunks(comments, label="", run_id="99999999999")
        self.assertEqual(chunks2, [])

    def test_ignores_non_chunk_comments(self):
        b64 = base64.b64encode(b"x").decode("ascii")
        comments = [{"body": "just a regular comment\n"},
                    make_comment("roads.png", 1, 1, b64)]
        chunks = get_png.extract_chunks(comments, label="", run_id="")
        self.assertEqual(len(chunks), 1)


class TestMainRefusals(unittest.TestCase):
    """main() refuses corrupt or ambiguous captures instead of writing garbage."""

    def _run(self, comments, label="", run_id=""):
        get_png.list_comments = lambda pr, repo: comments
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out.png"
            argv = ["get_png.py", "--pr", "1", "--out", str(out)]
            if label:
                argv += ["--label", label]
            if run_id:
                argv += ["--run", run_id]
            old = sys.argv
            sys.argv = argv
            try:
                rc = get_png.main()
            finally:
                sys.argv = old
            return rc, out.exists()

    def test_refuses_multiple_captures_without_label(self):
        b64 = base64.b64encode(bytes(range(256))).decode("ascii")
        a = make_chunks("roads.png (ci run 1, attempt 1)", 2, b64)
        b = make_chunks("roads_on_ground.png (ci run 1, attempt 1)", 2, b64)
        rc, wrote = self._run(a + b, run_id="1")
        self.assertEqual(rc, 2)
        self.assertFalse(wrote, "must not write a file when captures are ambiguous")

    def test_refuses_missing_parts(self):
        b64 = base64.b64encode(bytes(range(256))).decode("ascii")
        comments = make_chunks("roads.png (ci run 1, attempt 1)", 3, b64)
        # drop part 2
        comments = [c for c in comments if "part 2 of 3" not in c["body"]]
        rc, wrote = self._run(comments, label="roads.png (ci run 1, attempt 1)")
        self.assertEqual(rc, 2)
        self.assertFalse(wrote)

    def test_refuses_no_chunks(self):
        rc, wrote = self._run([{"body": "no chunks here\n"}], label="")
        self.assertEqual(rc, 2)
        self.assertFalse(wrote)

    def test_decodes_valid_png(self):
        # Build a tiny real PNG (8x8) split into 2 chunks of its base64 string.
        png = (b"\x89PNG\r\n\x1a\n"
               b"\x00\x00\x00\rIHDR\x00\x00\x00\x08\x00\x00\x00\x08\x08\x06\x00\x00\x00"
               b"\xff\xff\xff\x00"
               b"\x00\x00\x00\x0cIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\x0d\x0a-\x01"
               b"\x00\x00\x00\x00IEND\xaeB`\x82")
        b64_full = base64.b64encode(png).decode("ascii")
        half = len(b64_full) // 2
        c1 = make_comment("roads.png", 1, 2, b64_full[:half])
        c2 = make_comment("roads.png", 2, 2, b64_full[half:])
        rc, wrote = self._run([c1, c2], label="roads.png")
        self.assertEqual(rc, 0, "expected decode to succeed")
        self.assertTrue(wrote)


if __name__ == "__main__":
    unittest.main()
