# Releases policy

**Rule: whenever an agent makes something that can be looked at, it goes to the GitHub Releases tab.**

This applies no matter how broken, ugly, unfinished or far from a game it is. A grey box, a crashed screenshot, a debug overlay, a half-loaded street, a plot, a log that renders as an image: all of them get a release. The point of the Releases tab is that the owner can see progress at every step.

## What counts as "lookable"
- Screenshots, renders, debug views, plots, maps, diagrams.
- Video, GIFs, animation previews.
- Playable or runnable builds, scenes you can open.
- Audio clips (listenable, so included).
- Reports that are mainly visual (coverage maps, tile grids).

If you are unsure whether something counts, it counts.

## How to publish
1. Finish the step, commit it to `main`, and push.
2. Create a preview tag on that commit: `preview-NNNN`, where NNNN is the next number in sequence. Check the existing tags first (`git tag -l 'preview-*'`) and never reuse a number. Tags are only made on `main`.
3. Push the tag: `git tag preview-NNNN && git push origin preview-NNNN`.
4. The `preview-release` workflow builds the previews from that exact commit, creates a **pre-release**, and attaches the files.
5. Log the release link: `tools/log.sh DONE <step-id> "preview NNNN: <url>"`.

You can also run the workflow by hand from the Actions tab (`workflow_dispatch`).

## What every preview release contains
- Title: `Preview NNNN — <task id> — <one-line description>`.
- Body (generated from the template in the workflow):
  - Task ID and link to the PR.
  - What you are looking at, and which scene or command produced it.
  - Known problems, written plainly. Empty is not allowed; write "none known" if true.
  - The commit SHA.
- Attached files: PNG screenshots from `tools/preview_scenes.txt`, and `preview-bundle.zip` with the project folder.

## Rules
- Previews are always marked **pre-release**. Nothing is marked as a stable release until a milestone gate says so.
- Never delete a preview release to hide a bad one. Mark the problem in the notes instead.
- Preview tags are never moved or force-pushed.
- Binary files are not committed to git for previews. The workflow builds them from the tag.
