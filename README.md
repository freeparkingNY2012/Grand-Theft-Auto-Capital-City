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

<!-- PROGRESS:START -->
## Progress

### Where we are
The team is building a 3D world of the Baltimore–Washington area from real public map data.
The game can now load map data around the player as they move, and it draws roads with lane markings.
The main open problem is speed: the game is not yet smooth enough on our test computer.

### What works now
- Real map data from OpenStreetMap, a free public map, loads around the player as they move.
- Map areas that were seen before are kept on the computer, so they load faster the next time.
- Roads are drawn with their width, their junctions, their lane markings, and their surface type.
- Kerbs, sidewalks, bridges and tunnels are drawn.
- Water from the map is drawn as flat shapes.
- The OpenStreetMap credit shows on screen.

### What we are working on
- Measuring how smooth the game runs on test computers. A faster test computer has been requested.

### What is not done yet
- The game does not yet run smoothly enough on our test computer.
- The OpenStreetMap credit is not yet on the pictures and files the game exports.
- Ready-made map packs, which will make loading faster later, are not done yet.
- Most buildings are still plain blocks.

### Pictures
This test render was made from the team's code on 2026-12-30.
It shows the city view with plain blocky buildings and the map credit in the bottom-left corner.
It is a test render, not the final look.

![Test render of the city view with blocky buildings and the OpenStreetMap credit](docs/media/progress/2026-12-30-main-test-render.png)

No other new picture is available yet.

### Last updated
2026-12-30 14:58 UTC
<!-- PROGRESS:END -->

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
