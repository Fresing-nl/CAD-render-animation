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

### 1006g

| Scene | Before, first / again | After, first / again | Who asks Blender to evaluate the scene |
| --- | ---: | ---: | --- |
| 10 joints | 2 / 2 | 2 / 2 | `animation._bake` updates the view layer for handlers and shows frame 1. |
| 100 joints | 2 / 2 | 2 / 2 | Same two calls in `_bake`. |
| 500 joints | 2 / 2 | 2 / 2 | Same two calls in `_bake`. |
| One slide | 2 / 2 | 2 / 2 | Same two calls in `_bake`. |
| Slide and drag chain | 10 / 10 | 9 / 1 | `_bake` asked for an early update, `flex.read_steps` read seven frames and restored one, then `_bake` showed frame 1. The early update goes away. An unchanged repeat only shows frame 1. |
| Slide and hose | 10 / 10 | 9 / 1 | Same as the chain. |
| Slide and cable over two rollers | 10 / 11 | 9 / 1 | Same read via `paths`. On a repeat `paths_rollers.after_clear` also called `joints._update` to restore the couplings. An unchanged pose can wait for frame 1. |

Counts from `depsgraph_update_pre` and `frame_change_pre`, recording callers. They count requests. Blender can reuse work within one, especially when an action stays attached. The counts held at all three sizes. A changed path still gets its own samples.

**0997c, seconds per Build, before → after.** Linux, AMD EPYC 9V74, Blender 5.2.3 bpy. The two processes each had one CPU on the same host and waited for each other before each timed Build. Median of five, one first Build and four repeats after the five joint moves. Each case had its own scene of linked cubes, 100 parts per assembly. The rotations ran together for one second through one radian. The slide moved 80 mm in 0.24 s at 25 fps. The hose and chain joined faces 1 m apart in X and Z. The cable used `carried` from test 0835d with the remaining parts added separately. Scene creation was outside the timer.

| Scene | 2,000 | 10,000 | 25,000 | Speedup at 25,000 |
| --- | ---: | ---: | ---: | ---: |
| 10 joints | 0.1450 → 0.0505 | 0.9309 → 0.2865 | 2.2454 → 0.6623 | 3.39× |
| 100 joints | 0.2087 → 0.0791 | 0.9701 → 0.2932 | 2.5952 → 0.7492 | 3.46× |
| 500 joints | 0.6171 → 0.2176 | 1.6080 → 0.4379 | 3.8978 → 0.8640 | 4.51× |
| Slide | 0.1386 → 0.0432 | 0.8482 → 0.2643 | 2.2550 → 0.7571 | 2.98× |
| Drag chain | 0.3703 → 0.0553 | 2.4558 → 0.2956 | 11.5399 → 2.8558 | 4.04× |
| Hose | 0.3888 → 0.0654 | 2.5721 → 0.3126 | 8.0472 → 0.9733 | 8.27× |
| Cable | 0.6271 → 0.1578 | 3.9319 → 0.9218 | 10.6653 → 2.5030 | 4.26× |

The slow work reproduced. Absolute times differed from the review and varied with other jobs on this host. Four cases reached the quarter-time aim. The slide and 10 and 100 joints still pay for checking the scene, updating the view layer for handlers including clash, and showing frame 1. The largest savings are on a repeat. For example, the first 25,000-part cable Build still took 5.714 s. All 21 pairs of final Build snapshots matched. This timing pass compared `862e5b55f` (main with 0879b) with the checkpoint code before bringing in 0925.

**What changed**

- Clear saves hand edits first and refills a joint's own single ordinary Build curve in place. Shared actions, a user's own action, other channels and modified curves take the old route. Unchanged curves skip the search for their joint and edit window. A skipped step or interrupted Build drops unused actions.
- A short joint film can reuse the last read for simple parent chains with the same transforms, drivers and exact key data. It keeps numbers only. More complicated dependencies get a fresh read. Water, wet parts and the ground cut can share places within a Build while the motion still matches.
- **0955 is included.** The repeat skips the boxes and lowest-point calculation. It still checks membership, visibility, exclusion, world height transforms, ground and actual mesh coordinates, once per shared mesh. This catches edits without relying on an undo-unsafe handler. Disabled parts, modifiers, a keyed pose or more than one million distinct mesh vertices fall back to measuring. The record in the file is unchanged.
- Stationary parts stay in place. Hiding them would change the dependency graph twice. For short reads the few moving objects are sampled without changing visibility when safe. Longer reads batch the existing visibility switches. The same cleanup restores visibility, muted keys, frame and subframe on finish, exception or generator close. The speed changes added no handlers, saved properties or controls.

**1002b digging film, with 0925.** I rebuilt the timing recipe from the 472-part project. The run is 201 m, pad margin 23 m, slope 10 m, auto sections at 0, 52 and 178 m, wet sand, 17 water parts, two lifts, three cuts, a 12 m opening and 314 frames at 24 fps. I added linked copies of the 170-vertex rack part under a separate fixed root. Render-only labels and captions were omitted. Unlike the published timing run, both lifts ran here and warned about speed and bends. I did not force them to be skipped.

| Parts | Before | After | Frame samples plus restores in the reader |
| --- | ---: | ---: | ---: |
| 3,000 | 109.81 s | 104.30 s | 1,256 + 4 → 942 + 3 |
| 10,000 | 272.72 s | 246.43 s | 1,256 + 4 → 942 + 3 |

One Build at each size as in 1002b, paired on the same host, one CPU apiece with other checks running. The ground cables, wet machine and ground cut still needed passes of their own. Moving water used the last pass. All four callers' matrix arrays matched byte for byte at both sizes. The Build snapshots and returned results including warnings matched as well.

**How I checked**

- The 30 December answer asked for both prerequisite tips. 0879b was already at `8ac139fb6`. I merged 0925 at `ad7b57975` and checked both again. For the comparisons after this merge I made a separate copy of the merged source and reversed only the four 1006g Python file changes there.
- `tests/test_build_many_parts.py` counts actions, scene requests, height measurements, visibility writes and frame reads. The nine original regression cases all failed before the change. The additional interrupted Build test checks recovery. The focused run passed 98 tests including edited and hand keys, tagged Clear, rollers, heights, frame reading and deleted objects. Local CI precheck passed.
- The script in that test also runs on both revisions with the same saved examples. With `PYTHONPATH=.`, use `python tests/test_build_many_parts.py <tour-folder> <fresh-output> all` for files made by `tour.build_all` with version `9.9.9`. Repeat with `random` in place of `all`. Run `python tests/test_build_many_parts.py compare <before> <after>` on each pair. The comparison uses unrounded key coordinates, handles, interpolation and easing, driver expressions, variables and targets, shape mesh coordinates, frame count and floor records. All 130 films in 96 tour sets and the other 50 sets without films matched byte for byte. Seed 1006 gave 100 set-ups, each built twice and built again after a timing change. All 300 snapshots matched byte for byte.
- **One local reference test is red on both versions.** In `test_step_kinds_0585g.py`, seven passed and the stored dump comparison failed. The crane barrel has 48 keys here against 46 stored. The shared-list tool flagged seven barrel channels and four workshop hoist channels. I made the complete 16-set dump again without 1006g. Its decoded contents matched the new dump exactly. I kept 0925's reference file. The lead should check that test in the full run.
- 0955 closes with 1006g. The model available here identifies itself as GPT-6 Codex. The task lists GPT-6.3 Astra · High. I cannot verify the picker name or effort from the session. High was appropriate for the risk of a wrong pose passing unnoticed.

#### 30 December – the clash check after a repeat Build

**Run 52667764339.** On `5066eeeef` the PC check still found a clash when the arm stopped halfway. Going the other way was worse. After a clean check at half travel, extending the arm all the way let a clash through. Changing the angle by a factor of 0.999 after Render anyway started a second render without asking. The saved-project test also kept the old result. A check finishing late could still save its answer for the previous motion, even with no saved rows.

**Cause and fix.** Rewriting a joint curve in place keeps its Blender action number. With the film name, frame range and action numbers unchanged, both the render check and the timer that clears old markers missed the change. Every Build, including one stopped partway, now tells `blender/clash.py` to forget the cached fingerprint. The next reader checks the actual keys and shapes. For a saved result, the existing timer removes outdated rows and markers. Building the same motion again still keeps a valid answer. This needed `clash.py` because it owns both the cache and the timer. No running task had that file.

Undo also restored the old angle with the new fingerprint in memory. Undo and redo now drop the cached comparison in Python without reading or writing Blender objects in those handlers. I checked other users of action numbers and the work done on Clear and Build. Milling, air and coolant already reset their state. Soil and moving water have their own refresh calls. Hoses and paths check the motion they read. I found no other kept answer that needed new action numbers.

**Checks with bpy 5.2.3.** All 54 distinct tests in `test_build_many_parts.py`, `test_film_check_0852h.py` and `test_clash.py` passed, including three new regressions. The local CI precheck passed. The PC check now reports one 6.0 mm clash at full travel and none halfway. A separate headless run followed Look, the 0.999 edit, a new check, marker cleanup, cancellation, retry and Render anyway. The test counted render starts. There were none before acceptance and the next click reused the accepted answer. The desktop event test `ui_test_film_check` remains for CI. Only Blender 4.3.2 was installed as a desktop app and the 5.2.3 download was blocked. Five Builds of each of the seven 2,000-part cases kept the scene evaluation counts at the top of this report.

**For the lead.** Queue 1006g after 0879b, which waits for 0925. Both prerequisite commits listed above are already in this branch.
