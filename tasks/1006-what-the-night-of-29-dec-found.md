# 1006 – What the readings of the night of 29 December found, mended

**Started by:** lead, 29 Dec 2026, 23:5x, from `tasks/0997/a` – `f` (speed on large models), `tasks/1002/a` – `c` (read before it lands). Steps, files and lines stand **there** and are not copied; the numbers below are the findings' numbers there.
**Holds for all builds:** read `tasks/SECOND-AI.md`, your section, and in the reviews only what it names. **Repeat each finding first;** one that does not happen goes in the report with what you saw. A test that fails before for each. Look once in the same function for its brothers. Only the files of your section; another one really needed: say which and why, change it when no running task has it (`TASKS.md`), and go on.
**"Starts from <branch>":** those branches are green and wait for the merge train. Branch from `main`, merge them in first (when they are on `main` by then: nothing to merge). Never push to them.
**Speed work:** before and after on one machine, the middle of five, at 2,000, 10,000 and 25,000 parts, with the scenes of the review. **Same result as before to the last decimal, proven by a test that compares, not by looking.** A speed test counts work (`tests/steady.py`), it does not trust the clock.
No new look, so no OK of the owner: `changes/<task>.md`, one `[full run]`, report at the end of this file under your number, "READY FOR THE LEAD: <number>". GitHub is short of machines: push `[full run]` once, at the end, and end your turn; the lead reads the run.

| Task | What | Who · model | Starts from |
| --- | --- | --- | --- |
| 1006a | New shapes beside old ones: bodies and wheels | second AI · GPT-6.3 Astra · Medium | 0893d, 0888d |
| 1006b | Four small ones in roads and trains | second AI · GPT-6.3 Astra · Medium | 0629e, 0905d1 |
| 1006c | **The digging film: the opening goes round the corner, the app says the right reason** (needed by 2 January) | second AI · GPT-6.3 Astra · High | 0925 |
| 1006d | **A print file with no flat triangle** (needed by 2 January) | second AI · GPT-6.3 Astra · Medium | `main` |
| 1006e | Nobody's save is thrown away, and saving is quicker | second AI · GPT-6.3 Astra · High | 0983 |
| 1006f | Panels, search and clicks on a large model | second AI · GPT-6.3 Astra · High | `main` |
| 1006g | **Build on a large model** (takes 0955 in) | second AI · GPT-6.3 Astra · High | 0879b |
| 1006h | A picture with live ground, rain or water costs less | second AI · GPT-6.3 Astra · High | 0879b |
| 1006i | A yard taken away leaves nothing behind | second AI · GPT-6.3 Astra · High | `main` |
| 1006j | STL and 3D page of a large model | second AI · GPT-6.3 Astra · Medium | 0987a |
| 1006k | Fixed parts as one piece while rendering: prototype and proof (findings only) | second AI · GPT-6.3 Astra · High | `main` |

Branches: 0893d `claude/keen-gauss-cwfjim` · 0888d `claude/affectionate-franklin-0agikk` · 0629e `claude/zealous-lovelace-6tem3w` · 0905d1 `claude/hopeful-edison-hgd7n3` · 0925 `claude/eager-edison-kjqjri` · 0983 `claude/pensive-bohr-htymfd` · 0879b `claude/modest-edison-yx9632` · 0987a `task/0987a-what-one-hands-out`.
**Went to tasks that have the files:** 1002c **1**, **3** → 0986 · 1002b **4** → 0879b · 1002a **2** → 0990a (mended there at 22:19) · 0997d's import and update → 1000g · 0997e's lift sheet → after 0999a · 0997e's encoding after the last picture → after 0987b.

# 1006a – New shapes beside old ones

**Branch:** `task/1006a-new-beside-old` · **Files:** `core/vehicles/bodies/` curtain, beverage, livestock (their version only); `core/vehicles/spec.py`, `modular.py`; `blender/vehicle_pieces.py`; `tests/test_body_detail.py`, `test_truck_pieces.py`, a new test. **Not:** `ops_vehicles.py`, `vehicle_trains.py` (0986).
1002c **2** and **7**: a project of an older version hands its old shape to a new vehicle, so its width is not the one that is said, and its wheels stand 28 mm in the air. New ones get the new shape, old ones keep theirs until the user presses "Newest shape", which then offers it.
**And that it cannot come back:** a test keeps a checksum of the finished shape of every design at each distance next to its version. Another shape with the same version is red and says in one line which number to raise. Shared pieces (wheels, kit) count for every design that uses them. It runs in under two minutes; say how the list is made again.
**Done when** also: a project saved with 0.2.727, one of each of the 29 kinds added again: the new ones equal those of an empty project, point for point.

# 1006b – Four small ones in roads and trains

**Branch:** `task/1006b-lanes-cabs-bogies` · **Files:** `blender/vehicle_sets.py`, `core/roads.py` (only what says which lane is outside); `core/vehicles/train_space.py`, `consist.py`, `train_frame.py`, `trains/gear_coach.py`; tests. 0905d2 (running) also changes `gear_coach.py`: keep to the function named.
1. 1002c **4** (the lead read the lines: right): lorries stand in the fast lane of a motorway while the app says it stays empty. One function says which lane is outside, for every kind of road, right- and left-hand traffic; look for other readers of the lane's number.
2. 1002c **5** (right: two functions `needs` in one class, the second hides the first): a cab that does not fit is refused again, with the sentence of before; the bend's width gets a name of its own. A test that no `Layout` class hides a function of its own by a second one with the same name.
3. 1002c **6**: a coach at Far keeps its bogies. Every train on `main`, every distance: the lowest point over the rail and the height of the whole against Near, within 30 mm.
4. Trains already saved with a cab that does not fit open, and say it in the list.

# 1006c – The digging film

**Branch:** `task/1006c-opening-round-the-corner` · **Files:** `core/ground_cut.py`, `blender/ground_cut.py`; `core/lift_over.py`, `blender/cable_lift.py`; `blender/ui_clash.py`, of `blender/props.py` only the one tooltip; guide `090-motion/060-cables.md`, `088-look-into-the-ground.md`, `110-animation/140-clash.md`; tests. **Not:** `cable_run.py`, `soil*.py`, `paths_ground.py` (0879b).
From 1002b; the owner makes such a film from 4 January.
1. **3 first:** the opening follows the tool over **every** leg, also past a turn on the spot and back beside its own way; a tool that swings back while it is lowered is still no new way (that is why the rule is there: keep its test). The tool is always inside the travelling opening; when it cannot be, Build says from which picture.
2. **2:** when a cable's lift does not fit, the message says which of the three it is: the machine starts somewhere else · the way bends too soon after the pickup (from which metre) · the height differs (by how much), with one thing to do for each. Never "stands 21 m away" for a bend. Where the lift can be kept with a bend behind it, it is kept.
3. **1:** "Check hoses" says that it covers cables on the ground too, in the tooltip and in the guide; what Build checks by itself is said beside it.
**Done when** also: 200 random ways with 1 – 6 legs, turns on the spot, ways beside each other: the tool in the opening at every picture, counted from the geometry · the clip film of 0925 the same as before, picture for picture · Build no slower.

# 1006d – A print file with no flat triangle

**Branch:** `task/1006d-print-no-flat-triangles` · **Files:** `core/print_files.py` and its tests; `core/print_text.py` or the like only for one sentence. **Not:** `print_model.py`, `print_set.py` (0990a, then 1000j).
1002b **5**: three corners on one line pass as sound; at 1 : 100 there were 17 in each format. After writing, **both** formats are read back and every triangle's area is looked at. A flat one is taken out **without leaving a hole** (its long edge is shared again), never just dropped. What cannot be mended is named with its piece, before the user prints.
Look at the rest of what a slicer complains about, in the file as written, not as meant: edges that belong to one or three triangles, triangles turned inside out, shells inside shells, two pieces that touch along a line, corners that become one by rounding to what the format stores.
**Done when** also: 300 random models at five scales, every piece read by a second reader that is not ours (`trimesh`, `lib3mf` or a slicer without a window when one can be fetched): closed, no flat triangle, the volume within 0.1 % · the example of 1002b at 1 : 100 and 1 : 150 · time and size before and after.

# 1006e – Nobody's save is thrown away, and saving is quicker

**Branch:** `task/1006e-saves-by-content` · **Files:** `blender/backups.py`, `core/backups.py`, `blender/models_listing.py`, `handlers.py` and `copy.py` only where they ask for the listing; tests. **It holds the owner's work:** the rule of 0983 stands above every gain in time.
1. 1002a **1, first, in a commit of its own:** a colleague's save with the same size and the same time is another file. Before either version is given up they are compared by content (a checksum; the file is read anyway). Restore and Save both. A file server that changes the time a moment later must still not make a copy at every save: that test stays.
2. 0997a: the backup beside a save writes the whole project a second time (25,000 parts: 545 ms, with backup 840). When the file just saved is certainly this state, copy it and read the copy back; unsaved changes never go that way.
3. 0997a: the list of models is counted anew at every save (250 of 545 ms). Kept as long as nothing changed it: parent, import, name, delete, undo, open. When in doubt it is counted.
**Done when** also: 300 random orders of save, save as, back up, restore, undo, a second person's save in between, a full disk, a stop in the middle: after each step every version somebody saved is still on the disk · times before and after.

# 1006f – Panels, search and clicks on a large model

**Branch:** `task/1006f-quick-panels` · **Files:** `blender/tree.py`, `ui.py` (the tree's list only), `ui_web3d.py`, `web3d_env.py`, `web3d_around.py`, `ui_paths.py`, `paths.py` (the count of cables only), `hover.py`, `pick.py`, `logic.py` (the scheme only); tests.
From 0997b and d, in this order:
1. **Typing one letter in "Find in the tree": 7.2 s** at 25,000 parts, 116 s at 100,000. Parents read once, one answer for count and list: the trial needed 54 ms.
2. **Cables panel:** every five seconds all names are walked through, with no cable in the project (0.2 s; 2.2 s at 100,000). The count stays until something changes it.
3. **3D page panel**, 1.7 s at its first opening: no sky picture is loaded for a line of text; the estimate comes a moment later, the panel does not wait for it.
4. **Open all in the tree** (96 → 17 ms in the trial), rebuilding the tree, the first click (0.95 s) and choosing the whole machine (0.7 s): what is there is used again.
5. **A paint scheme** is put on once, not twice.
**Done when** also: search, list and clicks give the same rows and parts as before for 200 random trees and words · no first draw of any panel over 200 ms at 25,000 parts, or the report names it with the reason · the panels stand still (no row moves while a number is still coming).

# 1006g – Build on a large model

**Branch:** `task/1006g-build-many-parts` · **Files:** `blender/animation.py`, `machine_floor.py`, `flex.py` (`read_steps` only), `paths_rollers.py`, `joints.py` (clearing keys only), `paths.py` (the call to `read_steps`); tests. Takes in **0955** (`tasks/0951-…md`), whose row is closed with this one. **Not:** `cable_run.py`, `soil*.py`.
0997c: at 25,000 parts Build needs 3.9 s for ten joints, 6.4 s for a single slide, 13 s for one hose or drag chain, **20.5 s for one cable over two rollers**; the digging film of 1002b 374 s at 10,000 parts. Most of it is Blender working out all parts, again and again, for the few that move.
1. Say first, for each of the seven cases, how often the whole scene is worked out and who asks for it. That table is the start of the report.
2. Then the least number of times: read several things at one time point in one go; ask only what moves; clear keys without an update between; the machine's lowest point once (0955).
3. What stands still can be left out of the working-out while Build reads the frames, when Blender lets one do that without the user seeing it, and it is certainly put back: also after an error, Esc or a stop. Undo, handlers, notes of `docs/dev/blender.md` first. If it cannot be made safe: say so and leave it.
**Aim, on the same machine at 25,000 parts:** each of the seven at a quarter of the time or less. **Done when** also: every key, driver and curve of the tour's examples and of 100 random set-ups the same as before, number by number · the digging film of 1002b at 3,000 and 10,000 parts, before and after.

# 1006h – A picture with live ground, rain or water costs less

**Branch:** `task/1006h-ground-per-picture` · **Files:** `blender/soil.py`, `soil_draw.py`, `weather_fx.py`, `xview_trails.py`, `underwater.py`; tests. 1000i changes `soil_air.py`: not here.
0997f: live ground adds 2.4 s to every picture at 25,000 parts, nearly all of it Cycles taking in ground that did not change.
1. **Ground:** only the tiles that changed since the last picture are given to Blender again; the others stay the same data-block, untouched. The simulation's fineness and the picture stay exactly as they are. Think of a film rendered from the middle, a step back in time, undo, the stop and going on of the queue: a tile that is wrong by one picture is worse than any time won.
2. **Trails, water:** nothing is searched when there is nothing (0.1 s and 0.04 s a picture).
3. **Rain:** in the preview fewer drops, said beside the choice; final pictures as today.
**Done when** also: 60 pictures of the live-ground example and of the digging example the same as before, point for point, in order, backwards and with a stop · seconds a picture before and after at three sizes · memory after 300 pictures.

# 1006i – A yard taken away leaves nothing behind

**Branch:** `task/1006i-nothing-stays-behind` · **Files:** `blender/maker_site.py`, `maker_workshop.py`, and where the cause is found; tests.
0997f: after a yard is drawn and removed, every further picture takes nearly twice as long (0.66 → 1.19 s) with the same objects and the same picture. Thirty materials, a lamp in a collection, two node groups stay; taking away the materials alone changed nothing. **Find the cause, do not guess:** halve what is different between the two projects until one thing is left.
Then: what the maker made for something goes with it, when nothing else uses it and the user did not touch it. The same look at the other things one can put in and take out again: hall, road, terrain, plants, sea, vehicles, cables, tracks, soil, weather. A table: what stays behind of each, seconds a picture before, with, after.
**Done when** also: put in and taken out 20 times: time, memory and number of data-blocks as at the start; Undo brings all of it back.

# 1006j – STL and 3D page of a large model

**Branch:** `task/1006j-quick-hand-out` · **Files:** `blender/ops_export_mesh.py`, `web3d.py`; tests. `cameras.py` belongs to 1000c now: call it with what it already takes, or say what is missing.
0997e: STL of 25,000 parts 7.7 s → 4.1 s in a trial, 65 s at 100,000, where taking the temporary meshes away again costs most. The page asks for the size of the whole model twice. **Files byte for byte as before**, also with hidden parts, copies, mirrored ones, "one file a part", inches. Memory: how much at the highest point, before and after; a model that does not fit is not made worse.

# 1006k – Fixed parts as one piece while rendering (findings and a prototype, never merged)

**Branch:** `prep/1006k-one-piece` · **On `main`:** only `tasks/1006/k/DESIGN.md` and `BRIEF-DRAFT.md`, `[skip ci]`. **No `[full run]`.** Rules: `CLAUDE.md`, "Prep sessions".
**The largest gain anybody has measured here:** five of the six speed readings joined parts that never move into pieces of a hundred, in a trial: the first picture after 8 s instead of 21, the time between two pictures 1.1 s instead of 6.1, a cable's Build 1.9 s instead of 20.5. For whole ships (up to 100,000 parts) that decides whether a film can be made in a night. In the user's project nothing may change: it happens only in the copy that is rendered.
1. **Which parts may be joined?** Not one that moves, hides, fades, changes its look, is exploded, cut, labelled, held out of a mask, has a modifier or shape keys, is copied hundreds of times (then sharing is cheaper), or that a step, camera, driver, constraint, simulation or clash asks for by name. Write the rule so that a part one is not sure about stays alone.
2. **The picture stays the same.** Find why the checksums of the trials differed: order of the parts, noise pattern, round edges between parts, random colour per part, object coordinates in materials, shadow edges, denoiser. For each: can it be kept, and how.
3. **Prototype** on the render copy; then twelve projects of the tour (all kinds of steps, vehicles, sea, ground) with and without: largest difference of a point, time to the first picture, time a picture, memory, at 2,000, 10,000, 25,000 and 100,000 parts. **On the owner's graphics card it will be different:** say what of the gain is Blender's working-out (stays) and what is the processor's rendering (does not carry over).
4. The other way beside it, with one trial each: instances in one geometry-nodes object; a collection as an instance.
5. **Findings, worst first; go or no go; the brief for the build cut in pieces**, with the questions the owner has to answer in one line each.

---

## Reports

### 1006h – Live ground, rain and water

Branch `task/1006h-ground-per-picture`, from main `b6ede0efb` with 0879b `8ac139fb6` merged first. Kept the landed 0920 fixes and both the cable lift's length override and the cable run's end calculation. After the requested checkpoint push `d35cd9a5e`, checked the 30 December answers and fetched both dependencies. 0879b was still at that tip. Merged 0925 `ad7b57975` in `643cc952e` and regenerated the shared lists. 1006h leaves the dust code alone. The change to `core/soil_air.py` comes from 0925.

**The large cost was dust.** I reproduced the delay. Hiding all the ground tiles still took 3.58 s against 3.63 s with them. On the example without the extra cubes, Cycles' render progress spent 3.72 s of a 3.85 s frame at “Evaluating density for FR live ground dust”. Even repeating frame 16 took over 4 s. With dust and crumbs out for diagnosis and tiles back, 0.08 s. 1006h keeps the original volume, light, simulation and detail. The timings below include normal machine variation. The tile change alone cannot account for the difference at 25k.

**Median seconds per picture** on one Linux AMD EPYC 9V74, four CPU quota, bpy 5.2.3. As in 0997f, a fresh process per case, shared cubes in groups of 100, Cycles CPU with persistent data, 96 × 54, one sample, no denoising. Frame 14 warmed the scene. Frames 15–19 include the queue's PNG check and rename. The timed comparison includes 0879b and predates the 0925 merge.

| Scene | 2,000 before → after | 10,000 | 25,000 |
| --- | ---: | ---: | ---: |
| Live ground, 2 s at 25 fps | 2.535 → 2.515 | 2.754 → 2.768 | 3.603 → 3.060 |
| Rain at 1, Preview | 0.400 → 0.177 | 0.848 → 0.452 | 1.232 → 0.765 |
| Detailed sea | 0.100 → 0.095 | 0.351 → 0.361 | 0.696 → 0.615 |

- All 42 decoded RGB comparisons matched for ground and sea (14–20 at each size). At 25k on the sea, four water updates took 0.017 → 0.001 s and two trail cleanups 0.020 → under 0.001 s. The idle handlers cost less here than in the review.
- Four tests failed first. Restoring equal arrays wrote 42 tiles, an empty trail render walked six lists, a dry scene searched for the sea, and Preview kept all 69,478 visible drops. The tests count work. A tile is checked against its own current float image, all three bands, with one 80,688-byte buffer per pool. New occupants are always written. Empty trail renders skip both walks. A partial build still cleans up. A camera over water uses the scene's own surroundings and can reuse only the exact last wave query.
- Preview uses the same seeds and a quarter of the amount for drops and both kinds of splash. No change to the weather keys, wetness, viewport or snow. Extra files needed were `render.py` for the job's actual quality, `ui_weather.py` for the note by Rain, and the weather guide. The installed Python module is 5.2.3. The standalone app is 4.3.2 and Blender's download returned HTTP 403, so the existing guide picture lacks the new line.
- Final rain also matched the original seven decoded RGB frames at 2k. Switching Preview → EEVEE initially retained the lighter rain when the same setup was reused. A regression test covers this and a weather rebuild. The underwater suite caught cleanup between removing the old sea and placing the new one. The update now waits for the sea to return, and all 20 water tests passed.
- Compared 60 frames each of the trencher and digging chain (dry, 6 m, 4 s, no cables, starting 20 frames in). The reference sends every candidate. Each run checked every bit of every tile image, evaluated local vertex and tile position, forwards, backwards and with a stop and re-prepare halfway. The tiny Blender scale toggle that refreshes a changed image is deliberately skipped on equal data. In normal forward playback this avoided 7 of 1,475 and 6 of 569 candidate writes respectively.
- **300 pictures** in the queue, live ground with 2,000 parts, 12 s at 25 fps. Linux resident memory in MiB was 696 prepared, 901 at frame 1, 936 at 100, 978 at 200, 994 at 300. Active tiles grew from 24 to 57. All samples held 64 tile objects, 74 images and 31 meshes. This includes Cycles caches.
- The guide built. The Chromium command-line dump stalled, so I ran the same browser assertions with Playwright reading Chromium's DOM after eight seconds. They passed. Two crane sets gave different key counts from the stored record when regenerated here. Unmodified main and the merged tree generated the same counts, so I kept the incoming 0925 record with the main updates.
- Local tests before the merge covered 144 area tests (143 passed first time, then the whole underwater file passed after the fix), 9 new tests and 25 guide and render checks including the browser rerun. After merging 0925 all 56 tests in the focused run passed (`test_ground_per_picture`, `test_soil_look`, `test_ground_cut_slot` and the animation frame settings check).
- After merging 0925 I compared the merged tree with a copy that had only the 1006h patch reversed. All 21 decoded RGB frames matched at 2k (14–20, live ground, detailed sea and Final rain). The merged precheck passed at 0.2.729. The cable run's new tour stamp is for landing.
- Codex, GPT-6. The row asks for GPT-6.3 Astra · High. The exact picker label and effort are unavailable here. High fits the risk of stale pictures during jumps and rebuilds. One full run requested on the branch for the lead to read.
