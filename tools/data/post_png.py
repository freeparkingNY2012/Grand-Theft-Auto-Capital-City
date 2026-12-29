#!/usr/bin/env python3
"""Post a PNG into a pull request as base64 text, in chunks.

The sandbox cannot read release assets, artifacts or job logs (docs/SANDBOX.md,
issues #3/#4), but it can read PR comments. This is how a rendered picture gets
back to a session: the workflow base64s the PNG and posts it, a session fetches
the comments and decodes them.

Usage:
    python3 tools/data/post_png.py --file out/preview/roads.png --pr 25
"""

from __future__ import annotations

import argparse
import base64
import pathlib
import subprocess
import sys

CHUNK = 58_000  # GitHub's comment limit is 65,536 bytes; stay well under it


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True)
    parser.add_argument("--pr", required=True)
    parser.add_argument("--label", default="")
    parser.add_argument("--repo", default="")
    args = parser.parse_args()

    path = pathlib.Path(args.file)
    if not path.is_file():
        print(f"post_png: no {path}", file=sys.stderr)
        return 2
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    name = args.label or path.name
    parts = [data[i:i + CHUNK] for i in range(0, len(data), CHUNK)]
    print(f"post_png: {path.name} {path.stat().st_size} bytes, {len(parts)} part(s)")
    for index, part in enumerate(parts, 1):
        body = "\n".join([
            f"## {name}, part {index} of {len(parts)}",
            "",
            "Base64 of a PNG drawn on a runnable machine. The sandbox cannot open",
            "release assets or artifacts, so the picture comes back as text: join the",
            "parts in order and base64-decode them to a .png.",
            "",
            "```base64",
            part,
            "```",
        ])
        out = pathlib.Path(f"/tmp/part_{path.stem}_{index}.md")
        out.write_text(body, encoding="utf-8")
        cmd = ["gh", "pr", "comment", str(args.pr), "--body-file", str(out)]
        if args.repo:
            cmd += ["--repo", args.repo]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"post_png: comment {index} failed: {result.stderr.strip()}", file=sys.stderr)
            return 1
        print(f"post_png: part {index} posted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
