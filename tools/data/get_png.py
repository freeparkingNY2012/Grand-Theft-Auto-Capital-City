#!/usr/bin/env python3
"""Fetch a PNG posted to a pull request by tools/data/post_png.py and decode it.

The sandbox cannot read release assets, artifacts or job logs (docs/SANDBOX.md,
issues #3/#4), but it can read PR comments. post_png.py posts a rendered PNG as
base64 text, in chunks, one PR comment per chunk. This script is the read side:
it lists the PR's comments, finds the base64 chunks, concatenates them in order,
base64-decodes them, and writes the PNG to disk.

Usage:
    python3 tools/data/get_png.py --pr 122 --out out/preview/water.png
    python3 tools/data/get_png.py --pr 122 --label water --out out/preview/water.png
    python3 tools/data/get_png.py --pr 122 --run 52630055170 --out out/preview/water.png

The --label filters to chunks whose comment header matches that name (the
"## {name}, part N of M" header posted by post_png.py). The --run id is
recorded in the output filename and printed for traceability; it does not filter
comments (comments are not tagged by run id).

Output: the PNG file at --out, and a line printed to stdout with the file name,
byte size, first 12 characters of the sha256, and the file path.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import pathlib
import re
import subprocess
import sys

# Pattern matching the header line posted by post_png.py:
# "## {name}, part {index} of {total}"
HEADER_RE = re.compile(r"^##\s+(.+?),\s+part\s+(\d+)\s+of\s+(\d+)\s*$")


def list_comments(pr: int, repo: str) -> list[dict]:
    """Return the PR's review/issue comments as a list of dicts (via gh api).

    The repo is embedded in the endpoint path (repos/{owner}/{repo}/...); gh api
    does not take a --repo flag.
    """
    api_path = f"repos/{repo}/issues/{pr}/comments"
    cmd = ["gh", "api", api_path, "--paginate", "--jq", ".[]"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"get_png: failed to list comments for PR {pr}: {result.stderr.strip()}",
              file=sys.stderr)
        return []
    # --jq .[] emits one JSON object per line
    comments = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            comments.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return comments


def extract_chunks(comments: list[dict], label: str, run_id: str) -> list[tuple[str, int, int, str]]:
    """Extract (name, index, total, base64) tuples from comment bodies.

    Only comments whose header line matches the post_png.py format are parsed.
    If label is given, only chunks whose name matches are returned.
    If run_id is given, only chunks whose name contains that string are returned
    (post_png.py tags the label with the CI run id, e.g. "roads.png (ci run
    52627186678, attempt 1)").
    """
    chunks: list[tuple[str, int, int, str]] = []
    for comment in comments:
        body = comment.get("body", "")
        lines = body.split("\n")
        name = None
        index = None
        total = None
        b64_start = None
        b64_end = None
        for i, line in enumerate(lines):
            m = HEADER_RE.match(line.strip())
            if m:
                name = m.group(1).strip()
                index = int(m.group(2))
                total = int(m.group(3))
                continue
            if line.strip() == "```base64":
                b64_start = i + 1
                continue
            if b64_start is not None and b64_end is None and line.strip() == "```":
                b64_end = i
                break
        if name is None or b64_start is None:
            continue
        if label and name != label:
            continue
        if run_id and run_id not in name:
            continue
        b64_text = "\n".join(lines[b64_start:b64_end]) if b64_end is not None \
            else "\n".join(lines[b64_start:])
        # strip whitespace
        b64_text = b64_text.strip()
        chunks.append((name, index, total, b64_text))
    return chunks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr", required=True, type=int,
                        help="pull request number")
    parser.add_argument("--label", default="",
                        help="name to filter chunks (the '## name, part N of M' header)")
    parser.add_argument("--run", default="",
                        help="CI run id, recorded in the output filename for traceability")
    parser.add_argument("--out", required=True,
                        help="output PNG path")
    parser.add_argument("--repo", default="freeparkingNY2012/Grand-Theft-Auto-Capital-City",
                        help="owner/repo (default: the project repo)")
    args = parser.parse_args()

    comments = list_comments(args.pr, args.repo)
    if not comments:
        print(f"get_png: no comments found on PR {args.pr}", file=sys.stderr)
        return 2

    chunks = extract_chunks(comments, args.label, args.run)
    if not chunks:
        print(f"get_png: no post_png chunks found on PR {args.pr}"
              + (f" (label='{args.label}', run='{args.run}')" if args.label or args.run else ""),
              file=sys.stderr)
        return 2

    # Group by name. Without a --label, multiple captures may share the same run
    # id; concatenating them produces a corrupt file that still has a valid PNG
    # signature. Refuse and tell the user to pass --label.
    names = sorted({c[0] for c in chunks})
    if not args.label and len(names) > 1:
        print("get_png: multiple captures found with no --label; "
              f"cannot safely decode. Names found: {', '.join(names)}",
              file=sys.stderr)
        print("get_png: pass --label '<name>' to select one", file=sys.stderr)
        return 2

    # Determine the expected total and sort by index
    totals = {c[2] for c in chunks}
    total = max(totals)
    present = {c[1] for c in chunks}
    missing = [i for i in range(1, total + 1) if i not in present]
    if missing:
        print(f"get_png: missing parts {missing} (expected {total}); "
              "the decoded file would be corrupt", file=sys.stderr)
        return 2
    if len(totals) > 1:
        print(f"get_png: warning: mixed total counts {totals}", file=sys.stderr)

    # Sort by index and concatenate
    chunks.sort(key=lambda c: c[1])
    b64_concat = "".join(c[3] for c in chunks)

    # Decode
    try:
        png_data = base64.b64decode(b64_concat)
    except (ValueError, base64.binascii.Error) as e:
        print(f"get_png: base64 decode failed: {e}", file=sys.stderr)
        return 1

    # Verify it looks like a PNG
    if png_data[:8] != b"\x89PNG\r\n\x1a\n":
        print("get_png: decoded data does not start with a PNG signature", file=sys.stderr)
        return 1

    # Write
    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(png_data)

    sha = hashlib.sha256(png_data).hexdigest()
    name = chunks[0][0]
    size = len(png_data)
    run_tag = f" run={args.run}" if args.run else ""
    print(f"get_png: {name} {size} bytes sha256:{sha[:12]}{run_tag} -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
