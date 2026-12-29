# Techniques

Each technique has: what it does, why we want it, the phase it lands in, and the proof that it works. Anything marked **GPU-only** cannot be judged in the sandbox (no GPU); it is checked on the owner's machine.

## Lighting and atmosphere (Forward+)
| Technique | Why | Phase | Proof |
|---|---|---|---|
| SDFGI or VoxelGI (global illumination) | Light bounces off streets and walls; the city reads as one place | 9 | GPU-only visual review, before/after previews |
| Volumetric fog with the sun shafts | Haze over the Potomac and the Patapsco; light through trees | 9 | Preview + fog density config |
| Physically based sky and sun | Real sun angle for the date and latitude | 9 | Sun angle test; preview at 3 times of day |
| SSR and SSAO / SSIL | Reflections on wet roads and glass; contact shadows | 9 | GPU-only visual review |
| Shadow cascades tuned per tier | Crisp shadows near, cheap far | 14 | Bench CSV + preview |
| Reflection probes for key districts | Cheap, local reflections in Downtown and Inner Harbor | 9 | Preview |
| Filmic tone mapping, exposure and bloom | Consistent look, readable night scenes | 9 | Preview |

## Materials and detail
| Technique | Why | Phase | Proof |
|---|---|---|---|
| Procedural facade shader from pack data (floors, windows, brick palettes) | Detail without storing textures per building | 7 | Preview with 3 building types |
| Triplanar blended terrain (grass, dirt, rock, asphalt) | No stretched texturing on slopes | 5 | Preview |
| Roof colour from aerial colour sampling | Real roof tones from the data | 7 | Preview compared with the aerial sample |
| Texture arrays and mipmaps | Fewer draw breaks, stable distance | 14 | Bench CSV |
| Wind shader for trees and grass | Life in vegetation | 8 | Preview GIF |

## Geometry and streaming
| Technique | Why | Phase | Proof |
|---|---|---|---|
| Tile packs (1 km, 8×8 tiles of 128 m) | Stream the city in small, cacheable units | 2–4 | Round-trip and determinism tests |
| Keep-near streaming with hysteresis (load inside r, drop outside R) | No pop-in loops at the edge of the radius | 4 | Load/unload log and preview |
| Floating origin | No jitter far from zero | 4 | Test: position error at 75 km < 1 mm |
| Background mesh building on WorkerThreadPool | No stutter while driving | 4 | Frame time in bench CSV |
| Visibility ranges and LOD for buildings and trees | Fewer triangles far away | 8 | Bench CSV |
| Occlusion culling with OccluderInstance3D on large buildings | Skip what's behind them | 14 | Bench counters |
| MultiMesh instancing for trees, lamps, cars parked | One draw call for thousands | 8 | Draw-call counter |
| Hierarchical LOD for city blocks | Far city as a few meshes | 14 | Preview from high vantage |

## Performance and measurement
| Technique | Why | Phase | Proof |
|---|---|---|---|
| Frame budget per tier, written down | Decisions are measured, not guessed | 0 | `docs/PERFORMANCE.md` exists |
| Bench route that captures frame time, draw calls, triangles | Same test every time | 14 | `tools/bench.sh` CSV |
| Quality tiers with auto-tune | Each machine gets the best tier it holds | 14 | Report from the GPU machine |
| Sandbox regression baseline (software renderer) | Catches big slowdowns without a GPU | 14 | Baseline file |

## Upscaling and anti-aliasing
| Technique | Why | Phase | Proof |
|---|---|---|---|
| TAA plus FSR 2 upscaling on high tiers | Sharp image at lower internal resolution | 14 | GPU-only visual review |
| MSAA off, TAA as default | Consistent with the GI and fog used | 9 | Preview |

## Research spikes (answer before building)
- Terrain: Godot's own chunked mesh vs. the Terrain3D addon. Spike in phase 5, decision in DECISIONS.md.
- Compute-driven culling and instancing beyond Godot's built-ins. Only if bench shows we need it.
- Ray-traced effects: out of scope unless the renderer adds them.
