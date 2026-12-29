#!/usr/bin/env python3
"""Fetch a PNG that a workflow posted into a pull request as base64 text.

`tools/data/post_png.py` sends a rendered picture back to a session by cutting
the PNG's base64 into chunks and posting each chunk as a pull-request comment.
This is the other half: it reads those comments back, joins the parts in order,
writes the PNG to a file, and prints the size, sha256 and pixel dimensions so the
session can say what it wrote down.

The sandbox cannot open release assets, artifacts or job logs (docs/SANDBOX.md,
issues #3/#4); comments on api.github.com are the channel that does work. This
tool is how a Check that needs a picture is answered from a session.

Usage:
    python3 tools/data/get_png.py --pr 25 --list
    python3 tools/data/get_png.py --pr 25 --name roads.png --out out/preview/roads.png
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import pathlib
import re
import struct
import subprocess
import sys

PART_HEADER = re.compile(r"^## (?P<name>.+?), part (?P<index>\d+) of (?P<total>\d+)\s*$")
FENCE = re.compile(r"```base64\n(?P<body>.*?)```", re.S)


class PngPartsError(ValueError):
    """The comments for a picture are missing, doubled or not base64."""


def parse_part(body: str) -> tuple[str, int, int, str] | None:
    """Return (name, index, total, base64 text) for one posted part, else None.

    A part is the comment `## <name>, part <i> of <n>` followed by a fenced
    ```base64 block with no line breaks inside the payload.
    """
    lines = body.splitlines()
    if not lines:
        return None
    header = PART_HEADER.match(lines[0].strip())
    if not header:
        return None
    fence = FENCE.search(body)
    if not fence:
        return None
    payload = "".join(fence.group("body").split())
    if not payload:
        return None
    return header.group("name"), int(header.group("index")), int(header.group("total")), payload


def collect_parts(comments: list[dict], name: str) -> list[str]:
    """Join the parts for one picture, newest comment winning for each index.

    A picture is posted again every time a workflow runs, so the same part
    number appears more than once with different text. The newest comment for a
    number is the one used, which is what a session wants: the latest render on
    the pull request. Numbering is one-based and must run from 1 to the total the
    newest parts claim; a gap or a disagreement is refused rather than guessed at.
    """
    by_index: dict[int, tuple[str, int, str]] = {}
    for comment in comments:
        parsed = parse_part(comment.get("body", ""))
        if parsed is None:
            continue
        part_name, index, total, payload = parsed
        if part_name != name:
            continue
        stamp = str(comment.get("createdAt") or "")
        previous = by_index.get(index)
        if previous is None or stamp >= previous[0]:
            by_index[index] = (stamp, total, payload)
    if not by_index:
        raise PngPartsError(f"{name}: no posted parts")
    totals = {total for _, total, _ in by_index.values()}
    if len(totals) != 1:
        raise PngPartsError(f"{name}: parts disagree about how many there are")
    total = totals.pop()
    if max(by_index) > total:
        raise PngPartsError(f"{name}: part {max(by_index)} of {total}")
    missing = [i for i in range(1, total + 1) if i not in by_index]
    if missing:
        raise PngPartsError(f"{name}: missing part(s) {missing} of {total}")
    return [by_index[i][2] for i in range(1, total + 1)]


def decode_parts(parts: list[str]) -> bytes:
    """Base64-decode and join the parts; refuse anything that is not a PNG."""
    try:
        data = base64.b64decode("".join(parts), validate=True)
    except (ValueError, binascii.Error) as error:
        raise PngPartsError(f"not base64: {error}") from error
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise PngPartsError("decoded bytes are not a PNG (no PNG signature)")
    return data


def png_size(data: bytes) -> tuple[int, int]:
    """Width and height from the IHDR chunk of a PNG."""
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise PngPartsError("PNG has no IHDR chunk in the first 24 bytes")
    return struct.unpack(">II", data[16:24])


def pr_comments(pr: str) -> list[dict]:
    """Every comment on a pull request, via gh (api.github.com)."""
    result = subprocess.run(
        ["gh", "pr", "view", str(pr), "--json", "comments"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise PngPartsError(f"gh pr view {pr} failed: {result.stderr.strip()}")
    return json.loads(result.stdout).get("comments", [])


def picture_names(comments: list[dict]) -> list[str]:
    """Every picture name that has at least one posted part, in first-seen order."""
    names: list[str] = []
    for comment in comments:
        parsed = parse_part(comment.get("body", ""))
        if parsed and parsed[0] not in names:
            names.append(parsed[0])
    return names


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr", required=True, help="pull request number")
    parser.add_argument("--name", default="", help="picture name as posted, e.g. roads.png")
    parser.add_argument("--out", default="", help="file to write the PNG to")
    parser.add_argument("--list", action="store_true", help="list posted pictures and stop")
    args = parser.parse_args()

    comments = pr_comments(args.pr)
    if args.list:
        names = picture_names(comments)
        if not names:
            print(f"get_png: no posted parts on PR {args.pr}")
            return 1
        for name in names:
            print(f"get_png: {name}")
        return 0

    if not args.name or not args.out:
        print("get_png: --name and --out are needed unless --list is given", file=sys.stderr)
        return 2

    try:
        data = decode_parts(collect_parts(comments, args.name))
        width, height = png_size(data)
    except PngPartsError as error:
        print(f"get_png: {error}", file=sys.stderr)
        return 1

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    print(f"get_png: wrote {out} {len(data)} bytes {width}x{height} px sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
