# Seeing a render (when you have no GPU and no display)

A session can render nothing locally: there is no Godot binary to download and no
X server in the agent sandbox (issue #3). The render happens in GitHub Actions
instead, and the frame is carried back through the one channel the sandbox can
reach: `api.github.com`.

## What `ci` does with a frame
`.github/workflows/ci.yml` runs on every push and pull request:

1. `tools/doctor.sh` must exit 0 (Godot 4.4.1 and `xvfb-run` are installed in the runner first).
2. `bash -n tools/*.sh`, and the duplicate step-id scan over `backlog/BACKLOG.md`.
3. `tools/capture_previews.sh out/preview` renders every scene in `tools/preview_scenes.txt`.
4. Every PNG must be a real PNG of at least 320x240 (`no scene may render an empty file`).
5. `tools/frame_stats.py --check` measures each frame and **fails the build** if a frame is
   uniform or black.
6. Each frame is shrunk by `tools/png_thumb.py` and published twice: in the job summary
   (for a person reading the run in the browser) and in check annotations (for a session
   reading through the API).
7. The full-size PNGs go up as the `preview-pngs` artifact.

## How to read a frame back into the workspace
```sh
SHA=$(git rev-parse HEAD)
ID=$(gh api "/repos/$OWNER/$REPO/commits/$SHA/check-runs" -q '.check_runs[0].id')
gh api "/repos/$OWNER/$REPO/check-runs/$ID/annotations" > /tmp/ann.json
```
Then decode: take every annotation whose title matches `frame <name> b64 <n>/<m>`,
sort by `n`, concatenate the messages, `base64 -d` the result into
`out/preview/<name>.png`, and open it. `out/` is git-ignored, so the picture never
enters git.

The same annotations carry the measurements as text (`frame report <name>`), which is
what to quote in a report when the picture itself is not opened.

## Limits to know
- A check annotation message is cut at 4096 characters, and one step may raise ten of
  them. That is why the frame is sent in parts of 3800 characters and is capped at
  30000 base64 characters (about 22 KB, enough for a 320x180 frame). A bigger frame is
  shrunk further, not sent bigger.
- Job logs, artifacts and job summaries are served from hosts the sandbox cannot reach
  (`results-receiver.actions.githubusercontent.com`, `productionresultssa*.blob.core.windows.net`).
  Use annotations, or the artifact for a person.
- `tools/shot.sh` and `tools/capture_previews.sh` still work normally on a machine with
  Godot and a display (the owner's machine). Nothing here replaces that.
