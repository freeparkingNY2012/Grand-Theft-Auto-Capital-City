#!/usr/bin/env python3
"""Recount the step 6.7.2 frame numbers from main's CI runs (Perf, PERF-2).

Reads the 'ready' job of the most recent completed ci runs on main through the
GitHub API, finds the 'PASS|MEASURED: FRAME ... p95=...' line in its log, and
prints one row per run plus the spread. Each run also says whether its
game/ tree matches the next-older sample (same code, different number is
runner noise).

Needs GH_TOKEN in the environment (read-only is enough). The token is never
printed or written to a file.

Usage:
    GH_TOKEN=... python3 tools/frame_ci_samples.py [count]    # default 28
Exit: 0 when at least one sample was read, 1 otherwise.
"""

from __future__ import annotations

import json
import os
import re
import statistics
import subprocess
import sys
import urllib.request

REPO = "freeparkingNY2012/Grand-Theft-Auto-Capital-City"
API = f"https://api.github.com/repos/{REPO}"
FRAME_RE = re.compile(r"(PASS|MEASURED): FRAME[^\r\n\\]*?p95=([0-9.]+) ms")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get(url: str, token: str, raw: bool = False):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    })
    # Job logs answer with a redirect to blob storage. The token must not be
    # sent there, so the redirect is followed by hand without the header.
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=60) as resp:
            body = resp.read()
    except urllib.error.HTTPError as err:
        if err.code not in (301, 302, 303, 307, 308):
            raise
        location = err.headers.get("Location")
        with urllib.request.urlopen(location, timeout=120) as resp:
            body = resp.read()
    return body.decode("utf-8", "replace") if raw else json.loads(body)


def ready_job_log(run_id: int, token: str) -> str | None:
    jobs = get(f"{API}/actions/runs/{run_id}/jobs", token)["jobs"]
    ready = [j for j in jobs if j["name"] == "ready"]
    if not ready:
        return None
    return get(f"{API}/actions/jobs/{ready[0]['id']}/logs", token, raw=True)


def same_game_tree(older: str, newer: str) -> bool | None:
    # Only meaningful when both commits are in the local clone.
    r = subprocess.run(["git", "diff", "--quiet", older, newer, "--", "game"],
                       capture_output=True)
    if r.returncode in (0, 1):
        return r.returncode == 0
    return None


def main(argv: list[str]) -> int:
    token = os.environ.get("GH_TOKEN", "")
    if not token:
        print("frame-ci: GH_TOKEN is not set", file=sys.stderr)
        return 1
    count = int(argv[0]) if argv else 28
    runs = get(f"{API}/actions/workflows/ci.yml/runs?branch=main&status=completed&per_page={count}", token)
    rows = []
    for run in runs["workflow_runs"]:
        if run.get("conclusion") != "success":
            continue
        log = ready_job_log(run["id"], token)
        if not log:
            continue
        m = FRAME_RE.search(log)
        if not m:
            continue
        rows.append({"run": run["id"], "sha": run["head_sha"][:7],
                     "full": run["head_sha"], "when": run["created_at"],
                     "verdict": m.group(1), "p95": float(m.group(2))})
    if not rows:
        print("frame-ci: no samples read")
        return 1
    print(f"{'run':<12}{'sha':<9}{'when (UTC)':<22}{'verdict':<10}{'p95 ms':>8}  game/ same as older sample")
    for i, r in enumerate(rows):
        if i + 1 < len(rows):
            same = same_game_tree(rows[i + 1]["full"], r["full"])
            note = {True: "yes", False: "no", None: "unknown"}[same]
        else:
            note = "(oldest)"
        print(f"{r['run']:<12}{r['sha']:<9}{r['when']:<22}{r['verdict']:<10}{r['p95']:>8.2f}  {note}")
    vals = [r["p95"] for r in rows]
    print(f"frame-ci: {len(vals)} samples, min {min(vals):.2f}, max {max(vals):.2f}, "
          f"median {statistics.median(vals):.2f}, mean {statistics.mean(vals):.2f}, "
          f"stdev {statistics.stdev(vals) if len(vals) > 1 else 0:.2f} ms; "
          f"over 16.7 ms: {sum(v > 16.7 for v in vals)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
