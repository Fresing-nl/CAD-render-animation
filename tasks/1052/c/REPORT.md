# 1052c · The graphics card, the view at rest and memory

**The last sphere really did leave the processor on 1,024 samples without noise removal.** The app button set 64 and enabled noise removal. Both now follow the Graphics choice. A separate spike came from eight programs building one Full truck. Limiting that work to one helper cut its measured peak by 82%. The first build can take longer.

The under-2% target for the whole program and halving the whole town's memory remain open. This machine has no physical graphics card. These figures cannot establish what happens on the owner's RTX 3090.

## What changed and how to see it

1. Open a project, import a test model or start fresh. Choose **Settings > General > Graphics**. Use **Live preview**, the last sphere or **Z > Rendered**. Check the named device above the view and Cycles' own sample count and **Rendering Done** in the view. Text returns to its former setting on leaving. If all overlays are off, turn them on to see the count.
2. Select **Processor** on a PC with a card. **Use graphics card** changes that PC's selection to Automatic and enables the card for the project. Client view hides the repair. This deliberate edit can mark a project changed. Opening an older file did not. The label reports the Cycles selection. A silent driver fallback cannot be detected through that selection.
3. For an out-of-memory error, switch to **Solid** and reduce detail before trying again. The left panel uses its existing message area for advice when no project notice needs it.
4. Run **PC check > Full > The view at rest and in motion**. The public village with the test crane is saved to a scratch copy. A second Blender window turns 360° in Solid, switches to rendered view, waits for a quiet interval and measures 60 seconds. Look for zero updates and under 2% of one core. If it never settled in 90 seconds the report says so. Processor time and resident RAM belong to the child. NVIDIA load and VRAM are whole-card snapshots just after motion and at rest. Other cards can show unavailable. The fixed eight-sample, 320 × 180 Cycles picture includes setup. Blender exposes no live sample counter to Python, so the rate and the viewport progress are separate measurements.

The app sets up the visible scenes at startup and on load. Notifications and a header check catch changes of view, workspace, scene and Graphics. Writes happen outside drawing and skip unchanged values. There is no repeating preview timer. The existing sphere still writes Blender's own shading property. Only the app button also rebuilds the world. The change leaves output samples and size alone. The extra integration points are the Graphics operator, Live preview message row, film review timer, Full detail choice and helper pool, plus PC check. No saved field, popup, version or release file was added.

## Evidence and limits

Linux, AMD EPYC 9V74, four cores of CPU quota, 16 GiB RAM. Blender 5.2.3 LTS as a Python module for geometry, device discovery, project and Cycles measurements. For windows, Blender 4.3.2 under Xvfb with Mesa llvmpipe and a compatibility shim removing an unsupported string-property flag. The standalone 5.2.3 download was blocked. Some tests shared the CPU. All inputs are public app examples.

| Check | Before | After |
| --- | --- | --- |
| Last sphere in Blender with no card | CPU, 1,024, denoise off | CPU, 64, denoise on |
| Sphere regression with a simulated card | CPU, 1,024, off, test failed | GPU, 64, on, test passes |
| First device setup, three fresh processes, ms | 21.30 / 13.02 / 8.37 | 11.54 / 10.41 / 4.91 |
| Warm setup, median of three 100-call means, ms | 0.057 | 0.036 |
| Factory cube after settling, rendered / Solid, % of a core | 6.28 / 4.70 | 4.33 / 3.98 |
| Factory cube Solid turn, 36 steps, seconds | 7.99 | 7.03 |

The device measurement times just discovery and selection. A new project previously did not have to do this work on entry. The first call now runs once the window exists. The live list is cached and excludes old disconnected cards. There was no measured increase in the discovery operation. Cold driver startup on Windows still needs measurement.

**Independent check.** The entry tester tried the app button, sphere, Z, custom shortcut, another window, Modeling workspace, Client view and reopening. The first pass caught a missed shortcut and a stale choice after changing Graphics. After the fixes all paths got 64 and denoising. The custom key and new view worked even after deliberately spoiling the values. Reopening kept 147 output samples and 73% size, only Original in Undo and no unsaved flag. Blender restored Solid on reopen, so the tester checked the restored settings and then entered rendered view. The tester also switched CPU → Automatic, used the repair and checked both the header and Cycles with a simulated card. One early 4.3 window crashed when quitting mid-render. Switching to Solid first allowed clean exits.

![Processor and repaired selection with a simulated card](repair.jpg)

## Truck first

The square long-distance truck uses seed 3. The 22 t excavator has Automatic only. MB below are decimal. Mesh figures sum unique attribute buffers and face offsets, excluding object overhead. Near on Full uses evaluated geometry instances. Changing the view level leaves the library resident. The first placement is the RSS change from just before adding it. The second placement shares all meshes. Image counts are loaded pixel channels in millions, about that many MB for byte images or four times as much for floats.

| Empty project | All meshes / faces | Far MB | Light MB | Near MB | All mesh MB | Image channels M | First MB | Second MB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Truck Full | 83 / 710,229 | 0.064 | 1.221 | 74.099 | 81.664 | 2.06 | 274.0 | 0.1 |
| Truck Automatic | 36 / 53,253 | 0.064 | 1.220 | 6.198 | 7.500 | 2.06 | 97.3 | 1.4 |
| Excavator | 74 / 50,265 | 0.033 | 0.217 | 5.444 | 5.704 | 2.74 | 76.7 | 0.9 |

A second run of the Full truck in an empty project added 277 MB. The placement alone met the 500 MB aim here. The first Cycles session can put the combined increase above it. For the next model work, 656,710 faces in 46 unique close-up meshes account for most of Full. Light draws 7,319 and Far 266.

| Measurement in MB | Truck Full | Truck Automatic | Excavator |
| --- | ---: | ---: | ---: |
| Empty project, RSS at Far / Light / Near | 836.5 / 836.6 / 836.7 | 634.5 / 634.5 / 634.6 | 617.6 / 617.6 / 617.6 |
| Empty project, first Cycles session added | 388.9 | 258.4 | 248.8 |
| Reopened village and cars before placement, after initial snapshot | 3,062.8 | 3,040.0 | 3,064.9 |
| First placement added | 298.0 | 115.2 | 152.0 |
| Second placement added | 24.2 | 20.6 | 32.1 |
| Village with two, RSS at each of Far / Light / Near | 3,385.0 | 3,205.7 | 3,263.7 |
| Village with two, Cycles added | 3,558.7 | 3,605.5 | 3,492.4 |
| Total after Cycles | 7,039.4 | 6,837.8 | 6,727.1 |

The Cycles proxy was a two-sample 400 × 232 CPU render with noise removal and persistent data. It includes the cost of the whole scene and first render setup. It does not isolate a live viewport or GPU copy. The town camera in these memory runs was next to a roof. The overview below checks the actual layout separately.

| Cold build of 33 jobs, helper processes only | Before | After |
| --- | ---: | ---: |
| Helpers, configured maximum eight | 8 | 1 |
| Peak summed RSS, MiB | 2,223 | 396 |
| Three seconds after completion, MiB | 2,162 | 0 |
| Seconds under varying load | 140.5 | 218.4 |

Sampled every 0.4 seconds with fresh shape folders. Linux Python helpers here, Blender helpers in the installed app. Shared pages count once per process. The previous pool stayed up for 30 seconds. Full builds now close the pool even on cancellation or error and replace an oversized pool. Automatic builds still reuse helpers. The disk shapes are reusable. A regression with an existing pool of eight failed before the change.

## One square kilometre and the cars

![Public village from above with linked test cars](village.jpg)

The local test map at 1,000 m has 321 buildings, 1,236 trees, 4,887 bushes and a 1,025 × 1,025 ground grid. Import the public test car, then paste 108 linked copies at six-metre intervals along a straight line. The line intentionally crosses buildings. This measures the cost of copies, without road following.

| Stage | Process MB | Observation |
| --- | ---: | --- |
| Empty | 471.1 | Blender and app |
| Village made | 4,048.5 | 3,255 objects, 3,254 meshes, 6.22 million faces |
| After first car and automatic level pad | 5,035.6 | Includes ground work and allocations from saving |
| 108 copies | 5,044.2 | 3,672 more objects, zero extra meshes, 8.6 MB added |
| Saved | 5,228.8 | About 4.94 million loaded image channels |
| Reopened for overview | 3,087.2 | Fresh process, same project |
| Overview with Cycles | 6,661.3 | 720 × 405, three samples, denoising |
| Released persistent render data | 4,796.5 | 1,865 MB returned |

Mesh attributes in the village alone totalled 1,013 MB. The five largest were positions 178.3 MB, edge pairs 138.2 MB, barrier tint 118.5 MB, UVs 90.0 MB and corner vertex references 84.3 MB, tied with corner edge references. Garden pieces were the largest meshes. The live terrain arrays totalled 75.6 MB. Buffers, caches, evaluated geometry and allocator reuse overlap with RSS. The drop after reopening cannot all be charged to app caches.

**Undo** in a real window on the village geometry with 100 cranes added 5.7 MB for the opening snapshot. Three moves added 17.12, 0.17 and 0.36 MB across the Undo pushes. Undo succeeded. In the 5.2 module the observed RSS differences across the placement pushes were 0 / 20 / 16 MB in the empty project and 0 / 29.9 / 14.7 MB in the village for Full / Automatic / excavator. Module Undo lacks normal window history. Zero RSS growth does not mean Undo is free.

**What remains.** Copies already share geometry. Limiting and releasing the Full build helpers addresses a real transient peak. The large town buffers and the retained Cycles scene still dominate. On a static saved-scene control without the app's regeneration handlers, compact BVH gave identical pixels at 2,033 versus 2,036 MB. I left it off. I did not alter the other map worker's geometry, thin gardens, lower texture quality or disable Undo. The owner's 20 → 26 GB jump was not reproduced here.

## At rest and turning

Each rendered window settled before the 60-second reading. I counted POST_PIXEL draws and depsgraph updates and profiled entry into Cycles view_update as a proxy for restarts. The app time is main-thread CPU spent inside top-level app callbacks including profiling overhead. Other threads and time waiting for drawing are outside that measurement. No repeating timer was added to watch for completion.

| Scene | Redraws / updates / Cycles updates | Timer calls | Total CPU % before → after | App CPU % before → after |
| --- | ---: | ---: | ---: | ---: |
| Empty | 0 / 0 / 0 | 235 | 4.77 → 4.31 | 1.42 → 0.54 |
| Public test crane | 0 / 0 / 0 | 233 | 5.35 → 9.03 | 2.40 → 2.81 |
| Village | 0 / 0 / 0 | 233 | 7.19 → 6.42 | 2.18 → 1.50 |
| Village and 100 linked cranes | 0 / 0 / 0 | 236 | 8.12 → 3.61 | 2.23 → 0.47 |
| Same with maker, sea and wind 4 | 0 / 0 / 0 | 386 | — → 7.80 | — → 1.93 |

Before and after here surround the film timer change, with the 64-sample fix already in place. The timer now avoids resolving shared workspace folders for scenes without a review key. A separate 20-second trace had spent 243 ms in that timer. The crane result worsened in this pair. There is no consistent whole-process speedup to claim. Bare Blender alone measured 2.66% on the empty control.

In the last run there were 117–120 film callbacks, 59–60 settings checks, 30 inbox checks, 12 queue checks, six location checks, six backup checks, two usage callbacks and zero or one project heartbeat. The maker added 120 side-panel checks and 30 window checks. A backup attempt outside the idle interval could not write to this sandbox's home directory. Normal background services still run. The counters saw no animation updates at rest.

| Solid 360° turn, 12 draws | Before s | After s | After app thread ms | Remaining wall s |
| --- | ---: | ---: | ---: | ---: |
| Empty | 1.18 | 1.22 | 41 | 1.18 |
| Crane | 3.27 | 1.69 | 47 | 1.65 |
| Village | 3.91 | 1.81 | 73 | 1.74 |
| With 100 cranes | 4.09 | 3.24 | 39 | 3.20 |
| Maker, sea and wind | — | 2.24 | 127 | 2.11 |

The remainder includes Blender, software graphics, scheduling and waits. It is not a pure Blender CPU measurement. A first maker trial lost the view reference during window creation. I discarded it and measured again with both windows confirmed. Blender 4.3 reported a shader stack limit for moving water, so this does not verify the water appearance. The window series used the exported public meshes and terrain heights because 4.3 cannot open the 5.2 file directly. It includes 3,186 village objects, rising to 5,286 with cranes. Procedural gardens, foliage and road modifiers were not all reproduced. The memory tables used the complete generated 5.2 village.

## Verification and handoff

The requested model and effort were **GPT-6.3 Astra · High**. The session identifies itself as GPT-6 Codex and does not expose a verifiable picker label. High effort was appropriate for the window and memory tests. The independent entry tester worked in scratch only. I handled implementation and benchmarks. No competing map or menu file was edited.

- 129 tests passed covering preview, GPU selection, helpers, Client view and PC check. A further 33 selected tests passed including the new output, overlay, unavailable-driver and film checks.
- Guide, layout, film and crane run had 69 passes and one timing failure under load. All eight lifting-ground tests then passed separately with the original 15 ms limit, measuring 6.41 ms for the ground calculation instead of 34.91. Both app and guide search ranked the new question first.
- PC check built and rendered its public village in the 5.2 module at 0.65 samples/s. The module cannot open the child window. That case now reports a skip. The child ran separately in 4.3 on the factory cube, reporting 4.5 pictures/s, 4.92% of one core at rest, zero updates and redraws, 1,506 MiB resident and card counters unavailable. A complete run in the installed application on the RTX remains outstanding.
- Started from 1041f at `3272e3df3` while it was off main. Refreshed main into this branch through `4d2e0f3ec`. No queue or merge into main.
