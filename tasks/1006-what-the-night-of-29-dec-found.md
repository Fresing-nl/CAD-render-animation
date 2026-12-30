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

### 1006i

**Cause.** Repeated 0997f on f6eac6630. The first 25k terrain went from 0.531 s to 1.455 s after taking away the yard. Same RGB, 42 extra IDs (30 materials, 4 images, 2 node groups, 2 collections, 2 objects, a mesh and a light). Removing the workshop left 39. In disposable copies I split off the lamps, then took out the materials, groups, remaining objects and pictures in batches. The extra time survived. An empty collection alone was cheap. Splitting the workshop hooks isolated `maker_doors.finish`, even with **no doors and no new IDs**.

The review grid has a model root but starts with an empty Structure list. The door hook called `tree.count_models`, which built 25,251 rows. In a separate 25k control the scalar model count alone cost 0.736 s per picture, the hook alone 1.046 s, clearing **only those rows** 0.670 s. All three rendered the same pixels. The fix skips that count when there are no doors to finish. Making a door and removing the last one still count. Normal imports can already have those rows. This change leaves an existing list alone.

**What goes with the yard.** A slab no longer reserves the hall's spare looks and wear map. An empty site needs no lamp rig. The last yard can give up the workshop created for it. A prior workshop, plan, paint or another yard stays. On removal or a change of surface the mixer sheds only stamp slots no longer present in the terrain shares, including concrete aprons. The ground refresh now sees the cleared workshop footprint.

I checked the task list for the additional files. `maker_cleanup.py` records session IDs and fingerprints at creation, checks for edits and releases unused dependencies in order. `maker_looks.py` and `floor_looks.py` know which looks and wear map they created. `ground_looks.py` owns the mixer, looks and pictures, `shore_sand.py` the empty shore groups, and `maker_scatter.py` the plant sources, looks and groups. Workshop removal also protects copies, other links and the off-scene light. No file format change or general orphan purge. Unknown resources (including those from a previous session), edited or shared resources and fake users are kept. Ownership history is bounded to 4,096 entries with at most 32 states each, so evicted entries are also kept.

**Yard measurements.** Linux AMD EPYC 9V74, four CPUs, bpy 5.2.3 LTS. Run `tests/bench_1006i.py` as in its header for each size. Fresh processes, 0997f grid, terrain and wide camera, Cycles CPU 96 × 54, one sample, persistent data. Warm frame 14, median seconds of frames 15–19 including the queue's PNG write. The check compares all decoded RGB bytes with the old checkout for each phase and with the initial terrain after removal. It compares all ID identities on every cycle.

| Parts | Base before / with / after | Fixed before / with / after 1 / after 20 | IDs before and after each removal | Blender memory before → after 20 | RSS MiB before / after 1 / after 20 |
|---|---|---|---|---|---|
| 2,000 | 0.0697 / 0.1200 / 0.1144 | 0.0648 / 0.0867 / 0.0787 / 0.0733 | 2,136 | 195.8 → 196.1 MiB | 698 / 756 / 746 |
| 10,000 | 0.2224 / 0.3990 / 0.4193 | 0.2282 / 0.2544 / 0.2510 / 0.2860 | 10,216 | 499.2 → 499.2 MiB | 1,113 / 1,195 / 1,186 |
| 25,000 | 0.5096 / 1.1256 / 1.1476 | 0.5449 / 0.5915 / 0.6172 / 0.6165 | 25,366 | 1.04 → 1.04 GiB | 1,908 / 2,036 / 2,039 |

All comparisons passed. New Structure rows went from 2,021 / 10,101 / 25,251 to zero. At 25k the base still held 1.17 GiB of Blender memory after removal. **Limit of the measurement.** Time and resident memory do not return exactly to the cold readings. The largest RSS increase happened on the first cycle. I repeated the 25k check after the workspace resumed, with one full draw, render and remove as warm-up. Over the next 20 cycles the median went from 0.5171 to 0.5028 s, Blender stayed at 1.04 GiB and RSS went from 2,040 to 2,052 MiB. I cannot assign all process memory to individual Blender IDs. The tests enforce work, identity and picture equality independently of those readings.

**Other extras.** Independent runs on the same machine, one extra per scene. Each cell gives seconds per picture before / with / after. These survey runs overlapped other local work, so small speed differences are inconclusive. Rows without a build label are the unchanged paths surveyed on the base. Counts omit the two Open ground objects and meshes rebuilt in place of their predecessors when switching backgrounds.

| Extra | 2,000 | 10,000 | 25,000 | Left after removal |
|---|---|---|---|---|
| Detailed factory hall | 0.040 / 0.048 / 0.043 | 0.175 / 0.223 / 0.215 | 0.731 / 1.089 / 0.769 | 16 materials, Studio image |
| Three roads | 0.118 / 0.117 / 0.134 | 0.237 / 0.264 / 0.314 | 1.072 / 1.181 / 1.134 | 3 materials, 2 groups, 3 images, roads collection |
| Terrain, base | 0.041 / 0.123 / 0.052 | 0.211 / 0.332 / 0.244 | 1.854 / 0.976 / 1.006 | 8 groups, 13 images |
| Terrain, fixed | 0.041 / 0.105 / 0.058 | 0.334 / 0.604 / 0.376 | 1.409 / 1.579 / 1.686 | None |
| Plants, base | 0.070 / 0.104 / 0.080 | 0.338 / 0.296 / 0.274 | 1.621 / 1.715 / 1.877 | 14 materials, 2 groups, 2 collections |
| Plants, fixed | 0.113 / 0.214 / 0.157 | 0.414 / 0.811 / 0.813 | 0.884 / 1.184 / 1.298 | None |
| Detailed sea | 0.040 / 0.121 / 0.045 | 0.184 / 0.421 / 0.259 | 0.907 / 1.123 / 0.998 | 3 materials, 3 groups |
| One town truck | 0.039 / 0.164 / 0.050 | 0.190 / 0.342 / 0.222 | 0.844 / 2.312 / 1.504 | 76 materials, 18 groups, 2 images, 2 collections |
| CAD cable | 0.052 / 0.053 / 0.078 | 0.201 / 0.252 / 0.329 | 0.769 / 1.161 / 1.232 | Power cables and Unsorted materials |
| Bottom track | 0.044 / 0.051 / 0.043 | 0.215 / 0.245 / 0.317 | 0.734 / 1.257 / 1.251 | Flex parts collection |
| Live soil | 0.088 / 4.315 / 0.096 | 0.424 / 4.809 / 0.489 | 0.900 / 4.160 / 0.932 | Pool of 74 objects, 72 images, 10 meshes, 8 groups, 4 materials, 1 collection, plus 6 rebaked action IDs |
| Full rain | 0.035 / 0.357 / 0.043 | 0.246 / 0.902 / 0.235 | 0.654 / 1.823 / 1.161 | None |

Same views and setup functions as 0997f, first truck position, terrain before the roads and plants. For soil I unticked the parts, refreshed, rebaked and prepared. For tracks and cable I imported `test_tracks.step`, used the bottom drive, support roller, idler and link, or read CABLE with `paths.read_cad`. The track made no visible difference in this wide view. Terrain and plant RGB checksums agreed across builds. **Cable control** differed after removal at all sizes. On base at 2k, Unsorted had 2,000 users on the originally bare grid. Clearing only that shared mesh's new material slot in a disposable scene restored the starting RGB checksum. The imported meshes retained their materials. I left these other subsystems and their caches alone. The table counts new IDs, which can include replacements and resources still in use.

**Local checks.** Seven cases failed against the original code, covering the count with and without an existing list, 20 cycles, the workshop rig, plants, paint and terrain sharing. I also saw the shared-object, shared-collection and pre-existing empty workshop tests fail before their guards. The final regression suite has 13 passing cases. It includes the actual Blender remove operator with undo, redo and a second removal after undo, exact height and share arrays, unchanged IDs, decoded pictures and zero calls to count models on the yard path.

- The broad maker run had 233 passes, two standalone Blender skips and nine site failures from an extra reference to aprons in the move function. I removed that reference. The rerun covering all site tests, removal, shore sand and hall floors passed 73. The last run covering removal, 0700, workshop and ground looks passed 81. These sets overlap. Undo ran with bpy 5.2.3. I had no matching standalone executable for the road and surroundings checks.
- Built the guide and checked the new wording. All 34 guide and source checks passed across runs. For the browser check Chromium's virtual clock timed out even on an empty page. I used the same test and assertions with headless Chromium driven by Playwright, waiting for the page's result on a real clock.
- Separate manual checks removing a hall and yard in either order, changing the paving, and removing terrain or plants restored the starting counts by ID type and name.

**Handoff.** TASKS assigned GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex and does not expose the exact picker variant or effort. High was appropriate given the risk of deleting shared work. No subagents. One `[full run]` requested on `task/1006i-nothing-stays-behind` for the lead to read.

#### 30 December, afternoon follow-up to run 52744165648

Reproduced both failures on ea9df9749. The colour inventory flagged the generated image pixels read by `maker_cleanup.py`. I added its entry in `tools/colour_inventory.py`. That read checks a texture for edits and draws nothing in the interface.

The same clicks left 79 objects in Client view and 78 with full access. I isolated the extra object, the workshop's off-scene lamp. Only the Client view mark, selection lock and transform locks changed. Cleanup mistook the temporary locks for an edit. A read-only helper in `lock.py` now supplies the original settings for the fingerprint. The lamp stays locked throughout the comparison. The new lamp test failed before the fix. Its other cases protect a user's selection lock, a single rotation lock and a custom property.

Both named tests now pass. The independent workspace and Client view lock suites passed all 71 cases, and colour inventory and 1006i passed all 20. The strict colour scan passed. A separate bpy probe tried all 1,024 lock combinations on both existing and new objects. All 2,048 reads matched the settings before locking, left the live lock intact and agreed with the subsequent unlock. One further `[full run]` requested for the lead.
