# Agent work board

Each agent has a folder here with two files.

- `whatdone.txt` — written BY THE AGENT. The last thing it did, with links, run IDs, and VERIFIED / UNVERIFIED labels. Overwrite it after every action. Keep it under 15 lines.
- `whattodo.txt` — written BY THE HEAD AGENT. The next tasks for that agent, in order. The agent ticks each task in `whatdone.txt` when it's finished.

## Where each file lives

- `whattodo.txt` lives on `main`. Read it with:
  `git fetch origin && git show origin/main:team/agents/<name>/whattodo.txt`
- `whatdone.txt` lives on the agent's OWN session branch, so the head agent can read it without anyone merging:
  `git fetch origin && git show origin/<your-branch>:team/agents/<name>/whatdone.txt`
  The first line of `whatdone.txt` must be `BRANCH: <your session branch>`.

## Rules

1. Start every turn by reading your `whattodo.txt` on `origin/main`.
2. Work the first unticked task. When it's done, update `whatdone.txt`, commit, and push to your own session branch.
3. When `whattodo.txt` is empty or every task is ticked, do the next item from the IDLE RULE in the charter, then update `whatdone.txt`. Never leave a turn with nothing written in `whatdone.txt`.
4. Only edit your own folder. Never edit another agent's files.
5. Do not send status to the owner in chat. The owner sees only "Owner: platform items".
6. Your final message of each turn is one line: `Posted: <link>` or `Blocked: <one line>`.
