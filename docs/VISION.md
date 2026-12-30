# Vision

## The game
A personal open-world game set in the real Baltimore–Washington corridor. You drive, walk and look around a region that is where it really is: real roads, real rivers, real buildings where the data has them, real landmarks. The place is the point.

## Pillars
1. **The real place.** Anything the public data says is shown where it is. Anything it does not say is filled procedurally, and the data records which is which (`src` tag per field).
2. **Looks that hold up.** Lighting, reflections, atmosphere and detail are pushed on Forward+ (see TECHNIQUES.md). Good looks come from light and materials, not from object counts.
3. **Fast enough to live in.** The world is streamed live from public data as the player moves (D-057, see `docs/tech/LIVE_STREAMING.md`), with a local cache. Pre-built packs come later as a speed-up. The frame budget is measured, not assumed.
4. **Every step is visible.** Every milestone produces something you can look at, and it is published as a release.

## Setting
The box is fixed in `config/region.yaml`:
- West −77.3932590 (Reston, VA), east −76.5296757 (Baltimore City, MD), north 39.4210052 (Towson, MD), south 38.7851837 (Alexandria, VA).
- About 74.6 km by 70.3 km. Projection UTM 18N (EPSG:32618).

## Technique reference
The world-building method is modelled on how the BikeNYC project turns open data into a streamed city: sources become cleaned records, records are fused into tile packs, and the game streams packs near the player and builds geometry at runtime. We copy that method only. Our runtime, renderer and look are our own, in Godot.

## Non-goals (for now)
- Browser builds, WebGPU, or Three.js. The engine is Godot 4.
- Full pedestrian simulation.
- Multiplayer.
- Hurricane or flood simulation.
- Public distribution.

## Quality bar
There is no bar for releases. Anything viewable is released (see RELEASES.md). There is a bar for the main line: a change lands only when its validation passes and its evidence is attached.
