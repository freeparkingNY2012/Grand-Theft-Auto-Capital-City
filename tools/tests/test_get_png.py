"""Tests for tools/data/get_png.py, the fetch-back half of post_png.py.

The network call (gh) is not tested here. Everything else is: the part header,
the join, the refusals, and the PNG size read, plus a round trip of a small PNG
through the same base64 chunking post_png.py does.
"""

from __future__ import annotations

import base64
import pathlib
import struct
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "data"))

import get_png  # noqa: E402


def png_bytes(width: int = 3, height: int = 2) -> bytes:
    """A minimal valid PNG header: signature, IHDR length, IHDR, then filler."""
    ihdr = struct.pack(">II", width, height) + bytes(5)
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + ihdr + b"rest-of-file"


def comment(name: str, index: int, total: int, payload: str) -> dict:
    body = "\n".join([
        f"## {name}, part {index} of {total}",
        "",
        "Base64 of a PNG drawn on a runnable machine.",
        "",
        "```base64",
        payload,
        "```",
    ])
    return {"body": body}


class ParsePartTest(unittest.TestCase):
    def test_header_and_payload(self) -> None:
        parsed = get_png.parse_part(comment("roads.png", 1, 2, "QUJD")["body"])
        self.assertEqual(parsed, ("roads.png", 1, 2, "QUJD"))

    def test_newlines_inside_the_payload_are_dropped(self) -> None:
        body = "## a.png, part 1 of 1\n\n```base64\nQUJD\nREVG\n```\n"
        self.assertEqual(get_png.parse_part(body), ("a.png", 1, 1, "QUJDREVG"))

    def test_ordinary_comment_is_ignored(self) -> None:
        self.assertIsNone(get_png.parse_part("just a comment"))
        self.assertIsNone(get_png.parse_part("## roads.png, part 1 of 1\n\nno fence here"))

    def test_empty_comment(self) -> None:
        self.assertIsNone(get_png.parse_part(""))


class CollectPartsTest(unittest.TestCase):
    def test_parts_are_joined_in_order_not_in_comment_order(self) -> None:
        comments = [
            comment("roads.png", 2, 2, "REVG"),
            {"body": "unrelated"},
            comment("roads.png", 1, 2, "QUJD"),
        ]
        self.assertEqual(get_png.collect_parts(comments, "roads.png"), ["QUJD", "REVG"])

    def test_other_pictures_are_ignored(self) -> None:
        comments = [comment("roads.png", 1, 1, "QUJD"), comment("buildings.png", 1, 1, "REVG")]
        self.assertEqual(get_png.collect_parts(comments, "buildings.png"), ["REVG"])

    def test_missing_part_is_refused(self) -> None:
        comments = [comment("roads.png", 1, 3, "QQ=="), comment("roads.png", 3, 3, "Qw==")]
        with self.assertRaises(get_png.PngPartsError) as caught:
            get_png.collect_parts(comments, "roads.png")
        self.assertIn("missing part(s) [2] of 3", str(caught.exception))

    def test_the_newest_comment_wins_when_a_picture_is_posted_again(self) -> None:
        """Every workflow run posts the same name again; the latest is the one used."""
        old = comment("roads.png", 1, 1, "QUJD")
        old["createdAt"] = "2026-12-29T20:00:00Z"
        new = comment("roads.png", 1, 1, "REVG")
        new["createdAt"] = "2026-12-29T21:00:00Z"
        self.assertEqual(get_png.collect_parts([new, old], "roads.png"), ["REVG"])
        self.assertEqual(get_png.collect_parts([old, new], "roads.png"), ["REVG"])

    def test_parts_that_disagree_about_the_count_are_refused(self) -> None:
        comments = [comment("roads.png", 1, 2, "QUJD"), comment("roads.png", 2, 3, "REVG")]
        with self.assertRaises(get_png.PngPartsError) as caught:
            get_png.collect_parts(comments, "roads.png")
        self.assertIn("disagree", str(caught.exception))

    def test_no_parts_for_that_name_is_refused(self) -> None:
        with self.assertRaises(get_png.PngPartsError):
            get_png.collect_parts([comment("roads.png", 1, 1, "QUJD")], "water.png")


class DecodeTest(unittest.TestCase):
    def test_round_trip_through_the_posting_chunk_size(self) -> None:
        png = png_bytes(1280, 720)
        encoded = base64.b64encode(png).decode("ascii")
        parts = [encoded[i:i + 8] for i in range(0, len(encoded), 8)]
        comments = [comment("shot.png", i, len(parts), part) for i, part in enumerate(parts, 1)]
        data = get_png.decode_parts(get_png.collect_parts(comments, "shot.png"))
        self.assertEqual(data, png)
        self.assertEqual(get_png.png_size(data), (1280, 720))

    def test_not_base64_is_refused(self) -> None:
        with self.assertRaises(get_png.PngPartsError):
            get_png.decode_parts(["not base64 at all!"])

    def test_not_a_png_is_refused(self) -> None:
        with self.assertRaises(get_png.PngPartsError):
            get_png.decode_parts([base64.b64encode(b"GIF89a").decode("ascii")])

    def test_short_png_is_refused(self) -> None:
        with self.assertRaises(get_png.PngPartsError):
            get_png.png_size(b"\x89PNG\r\n\x1a\n")


class ListTest(unittest.TestCase):
    def test_names_keep_first_seen_order_and_do_not_repeat(self) -> None:
        comments = [
            comment("roads.png", 1, 2, "QUJD"),
            comment("roads.png", 2, 2, "REVG"),
            comment("buildings.png", 1, 1, "QUJD"),
        ]
        self.assertEqual(get_png.picture_names(comments), ["roads.png", "buildings.png"])

    def test_no_parts_lists_nothing(self) -> None:
        self.assertEqual(get_png.picture_names([{"body": "hello"}]), [])


if __name__ == "__main__":
    unittest.main()
