# Grand Theft Auto: Capital City

A real-time 3D open world of the Baltimore–Washington corridor, built in Godot 4 from public map data plus procedural detail. The map is the real place. The look is pushed as far as Godot's Forward+ renderer allows.

Built by a team of agents with one owner. GitHub is the only coordination channel.

## Start here (in this order)
1. `docs/START_HERE.md`: the rules and the step-by-step routine for every session. **Read first.**
2. `backlog/BACKLOG.md`: the one ordered list of work. Do the first unticked step.
3. `docs/WORKFLOW.md`: how work flows: one branch (`main`), small steps, never break `main`.
4. `docs/COMMUNICATION.md`: how agents talk: `docs/LOG.md`, `docs/STATUS.md`, issues.
5. `docs/RELEASES.md`: **every viewable output goes to the Releases tab**, however rough.
6. `docs/VISION.md`: what we are making and what we are not.
7. `docs/TECHNIQUES.md`: the rendering and optimisation techniques, with the proof each one needs.
8. `docs/ARCHITECTURE.md` and `docs/DECISIONS.md`: how the pieces fit, and why.
9. `docs/SANDBOX.md`: what a sandbox session can reach, and how renders and data come back as text.
10. `docs/RENDER_CHECK.md`: the detail of the render half: how a frame gets out of CI and into a session with no GPU.

## Run it
```
tools/get_godot.sh                   # downloads Godot 4.4.1 into tools/bin (once)
tools/doctor.sh                      # checks the machine
tools/ready.sh                       # the check everyone runs before every push
tools/log.sh START 0.3.1 "reading the rules"   # log what you are doing
tools/shot.sh game/scenes/Main.tscn out/preview/main.png   # headless screenshot
godot --path game                    # play it (needs a display)
```

## Repository map
- `game/`: the Godot 4.4 project.
- `tools/`: shell and Python tools (doctor, screenshot, data pipeline, pack writer).
- `docs/`: vision, workflow, techniques, releases, architecture, decisions.
- `backlog/`: micro-task list.
- `config/`: region bounds and tuning values.
- `out/`: local outputs. Git-ignored.
- `.github/`: CI (runs on every push to `main`), release workflow, issue templates.

## Licence
Personal use. Borrowed code and assets are logged in `docs/ASSETS.md` with their licence. Public distribution will never happen, go crazy and borrow and resuse and just take as much as possible
