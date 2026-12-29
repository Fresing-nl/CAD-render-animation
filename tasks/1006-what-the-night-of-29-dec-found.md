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

### 1006e – Saves by content

`task/1006e-saves-by-content` from `30ae0d20a` plus 0983 `3f16879cb`. Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. I cannot verify the picker label or effort here. High is appropriate given the risk of losing a save. No subagents.

**Safety first, commit `482424ccb`.** Repeated 1002a 1. With equal size and time, both Save and Restore lost “them” from the backups, even with an edit in place. A wrong `.blend1` also passed the full-disk check. Now SHA-256 identifies the bytes, a retained copy is read back and the source checked again, and Restore removes a duplicate only if the two actual copies match. A server setting only the date later makes no extra backup. Updated the backup section of `docs/guide/020-start-here.md` to explain this.

**0997a.** Repeated the second Blender write. One immediate backup in the same event loop turn may now copy the checked save through the usual temporary file and verify its checksum. A changed disk file, an edit, undo, open, failure, uncertainty or a later turn means a fresh write. Restore always writes the live work. A script can change scene or object properties without setting Blender's dirty flag. Tests caught both cases, so the shortcut also compares those values and the texts.

The review's switch to a small project and back caused one recount per save. Staying in the same project already sometimes reused the list. Dropping the panel tree three times made three unnecessary recounts. With no tree a re-parent could **miss** a recount and leave a part on the wrong model. The saved rows now depend on scene membership, CAD parents, kinds, names, IDs, statistics and workshop data. Undo, redo and open clear them. We still read the inputs on each save because custom properties can change silently. Unchanged inputs skip counting, sorting and writing. The three moves now give zero recounts.

**Milliseconds, median of five for each column.** Same Linux AMD EPYC 9V74, four CPUs, local disk, Blender 5.2.3 bpy with Fresing registered. Before = `477aa7851`. One root, 100 parts per assembly, shared cube, names, IDs, kinds and group as in 0997a. Move one part, update, `save_as_mainfile`, `backups.write_copy`. First three rows switch through the one-part file before each pair. Last three repeat without reopening. All 30 new copies equalled the saved bytes.

| Parts | Reopen | Save before → after | Backup before → after | Pair before → after |
|---:|:---:|---:|---:|---:|
| 2,000 | yes | 55.9 → 37.1 | 37.3 → 3.6 | 110.2 → 40.6 |
| 10,000 | yes | 189.8 → 222.4 | 301.9 → 20.8 | 518.7 → 243.2 |
| 25,000 | yes | 514.9 → 517.6 | 367.4 → 51.2 | 882.3 → 564.1 |
| 2,000 | no | 32.1 → 35.9 | 37.4 → 3.9 | 69.3 → 39.6 |
| 10,000 | no | 156.2 → 164.4 | 179.5 → 18.1 | 340.5 → 182.4 |
| 25,000 | no | 327.1 → 414.8 | 311.6 → 45.7 | 666.3 → 461.0 |

**Limits.** The pair improved at all sizes. Save alone often took longer with the extra reads and checks. No Windows share measured. A writer racing the final filesystem replacement cannot be excluded by a checksum. The shortcut is for an adjacent backup only. Arbitrary external scripts that bypass Blender's update notifications outside the checked properties were not proven safe.

**Checks.** `FRESING_SAVE_ORDERS=300 ~/venv/bin/python -m pytest -q tests/test_save_orders_1006e.py`. Each seed shuffles ten steps including real Save, Save As, backup, Restore and Undo. A second save uses Blender's copy operation without notifying the window and resets the time. Linux file-size limits simulate a full disk. A stop interrupts either side of Restore's replacement and reopens from disk. Each step checks every saved scene mark, indexing file reads by content. Eight Blender history slots cover the ordinary overwrites in each order. The test uses the block check in place of launching 300 helper processes. Separate 0983 tests exercise the helper and two processes.

The work tests count Blender writes and listing rebuilds. An independent per-part count checks exact rows after 45 changes across two scenes. The guide built and the new paragraph was read back. Local checks of functions, counts, groups, compatibility, task list and next-version entries returned no problems.

Final local runs passed 492 tests (including all 300 orders) and eight model-list and workshop tests. One `[full run]` requested with this push. The lead reads the result and decides on the train.
