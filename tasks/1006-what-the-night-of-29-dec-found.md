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

### 1006c – The digging film · 30 December 2026

**Point 1 can land alone.** Pick `711a40e67` for the opening, tests, guide and What's new. Its parent has exactly the tree of the revised 0925 (`ad7b57975`). Points 2 and 3 follow in `1e14f59da` and `09602ad72`. The branch also keeps the checkpoint pushed before reading the lead's answer.

**Repeated all three findings before changing the code.** I used the 1002b rack pickups, drive, depth slide and travelling opening, without camera cuts or captions. The automatic beach boundaries varied slightly. Cable run came from 0879b in a separate checkout only.

1. At frame 304 the tool was at (−28, 9.55) m. The 12 m opening still ran from (−9.50, 39.82) to (−21.50, 39.97) m. Now it runs from (−28, 20.50) to (−28, 8.50) m. The tool stays inside from frame 277 through 314, and 214 through 266 in the shorter rehearsal. Build checks the room at full opening, so an intentional opening or closing step is quiet. A 20 cm opening used to give no warning. Now it names frame 1. Another test starts at 41 and first misses at 43.
2. Both lifts at the 16 m turn blamed moves of 21.01 and 20.82 m. Only the height changed, by 45 mm. Both now name the bend at 16.0 m. Both lifts stay at 44 m. The tests distinguish a 5 m displacement, driving too early and a 44 cm height difference. A bend 2 m into the spare lane formerly missed by 2.83 m. The lift now leaves it on the ground and keeps room for sliding. The test checks the join and the handover.
3. At frame 123, Cable 2 against DIGGING ARM measured 20.48 mm with Check hoses on and disappeared with it off. This still works. The tooltip test failed on the old words. The tooltip and guide now distinguish the check against parts from Build's own cable checks.

**Geometry.** The old line lost a return just 25 cm beside the first leg. The new one checks the smoothed line against every picture and preserves sharp turns. The lowering swing test still passes. Two tests cover 200 seeded routes of 1–6 legs using clipped segments and Blender's evaluated opening. All 18,810 tool positions fit. The largest distance to the line was 9.99 mm. Both nearest-piece calculations also match the original sums exactly, including ties.

**0925.** I opened the same 10.2 m slot test film on the revised branch and here, with a 27.5 m opening and Ahead 4 m. All 426 pictures matched byte for byte for the evaluated vertices of the cut line, body and marks and the opening, dug and bench attributes. Live soil updates were held during comparison. The clips folder has the finished movies but no source project or camera script. A pixel comparison of the original shots remains unverified.

**Build.** Linux, Blender 5.2.3. Single rehearsal Builds took 142.35 → 135.38 s (44 m) and 115.58 → 91.32 s (16 m) with other work running. The test counts one read of the film including the new warning. With poses already recorded, these are the cut's main-thread CPU seconds on the same slot film with fixed parts added, middle of five alternating runs. Line points, stations, tops, lows and reached distances matched exactly every time.

| Parts | Revised 0925 | 1006c |
| ---: | ---: | ---: |
| 2,000 | 1.099 | 0.931 |
| 10,000 | 2.008 | 1.958 |
| 25,000 | 3.935 | 3.678 |

An earlier trial including a fresh Blender pass through all 426 frames each time gave 6.03 → 6.03, 26.43 → 29.23 and 73.41 → 69.90 CPU seconds. The 10,000-part result was slower. These timings varied under load. There is no extra pass. I make no general speed claim.

**Checks.** On the revised base, 89 passed. These were 28 cut, slot, water-drop and queue checks, 37 lift and digging checks and 24 guide checks. The browser test used local Chromium through Playwright after the command-line browser timed out. The guide built. The tooltip scan found none missing and 14 unrelated weak entries. Function list, test grouping, task list and change checks passed. Before updating 0925 the broader ground and lift runs passed 71 and 154 tests respectively. A separate 0925 speed check missed its limit once after its reference calculation got faster. Reusing the distance arrays in the digging calculation restored the margin without changing the sums.

**Model and effort.** Assigned GPT-6.3 Astra · High. High was appropriate for the geometry and for separating machine motion from cable error. This Codex session identifies itself as GPT-6 and exposes no more precise model or effort setting to verify.

### 1006j – STL and 3D page of a large model

Built on `main` plus 0987a. Kept both reports at the merge conflict in the 0982 task file. Reproduced both findings before changing code. The regression tests first counted eight temporary meshes for eight assemblies and three bounds calls for a page with two cameras. Now both counts are one on an unchanged model.

- Single STL above 1,000 parts keeps assembly order and reuses one mesh. Each batch stops at 32,000 vertices plus triangles, finishing the current part. Blender still writes the normals. Check the counts and lengths, join the binary records and replace the destination only on success. A large individual part must still fit. Disk needs room for the new file and a batch alongside any old file. The operator also collected shown parts twice. It now uses the checked list.
- Plain static pages reuse the centre only for the same parts, frame and unchanged scene. A picked sharp spot keeps its own target. `cameras.focus_distance` takes no centre, so the page uses the same projection and behind-camera rule locally. Animation, surroundings and changes during export keep the original camera calculation. This includes some first exports and releases of temporary evaluated meshes.

Linux AMD EPYC 9V74, four CPU quota, 16 GiB, bpy 5.2.3. Review 0997e's shared 70 mm cube grid, 100 parts per assembly, three heights, ISO camera. Median wall seconds of five, before → after. Page times alternate old and new after warming each once. Peak process RSS in MiB from separate fresh processes per size and export, five runs each, including setup. Machine load varied.

| Export | 2,000 | 10,000 | 25,000 |
| --- | ---: | ---: | ---: |
| STL seconds | 0.539 → 0.444 | 3.677 → 2.418 | 13.257 → 7.528 |
| STL peak MiB | 527.3 → 502.3 | 761.5 → 756.8 | 1230.1 → 1225.7 |
| 3D page seconds | 0.533 → 0.502 | 1.444 → 1.504 | 3.268 → 2.856 |
| 3D page peak MiB | 735.4 → 732.5 | 986.9 → 990.4 | 1465.1 → 1466.8 |

Page wall time rose about 0.06 s at 10,000 despite halving the bounds calls. Times above are with no other test running for the page pairs. With tests alongside, 2,000 and 10,000 took 1.216 → 1.281 and 2.095 → 2.540 s. Peak page memory varied by up to 4 MiB. No claim for 100,000 or out-of-memory conditions.

Compared STL, GLB and HTML byte for byte at all three sizes. Checked 12 triangles per cube and no GLB problems. Tests also compare hidden, shared, mirrored, rotated and modified parts, separate files, sharp spots, a camera facing away and a house excluded from the camera bounds. Cancel and truncated output keep the prior file. Export offers mm and m. Tested with measurements set to inches and a test-only 1000/25.4 file scale. No controls or steps changed.

Local mesh, page, faces, film and regression tests gave 49 passes and one browser skip. Final regression file alone gave 10 passes including the added modifier case. Extra Chromium check over loopback with software rendering was inconsistent. At 250 ms the camera could still be at the start. With 2.5 s waits one run missed frame 110 by 0.087° against 0.05°. The original and new film GLB and HTML matched the failing run byte for byte. Replaying both against the fixture passed position, angle and field of view at frames 13, 75 and 110 with identical results (0.00030° at 110). No browser or tolerance change committed.

Assigned GPT-6.3 Astra · Medium. The scope fit Medium. The session identifies itself as GPT-6 Codex without a verifiable picker label or effort. One full run requested on `task/1006j-quick-hand-out` for the lead to read.

### 1006d – A print file with no flat triangle

- Repeated 1002b #5 with the Draft box and slide from 0879b (8ac139fb6) in a scratch copy, then ran the print job on main and this branch. At 1 ∶ 100 each format had 17 flat triangles by colour group (including STL 1756) and nine by sub-assembly. At 1 ∶ 150 by colour group both had zero.
- Two flat neighbours could swap an edge back and forth for all 20 rounds. Now only a neighbour with area gives up the long edge. Both new triangles must have area before the next pair is tried. The checks use the corners in the finished files, count each edge once each way and check shells separately. A failed piece is named. Two touching or overlapping plate objects stop Make with both names.
- Two more cases found by the print tests. Four decimal places joined the edges of a belt, so 3MF retries with seven when rounded corners leave bad edges. Two blocks touched even though the bed calls for 3 mm between them. The extra file `core/print_pieces.py` is needed because only packing knows the bed limits and the areas to keep free. It now reserves the gap around each footprint, even with the centre free. On the 2 mm grid that allows 4 mm and can cost another bed. The guide addition in `060-import.md` explains the warning.
- The new tests failed before the fixes. For the independent test install trimesh, lxml and networkx alongside the test dependencies and run `python -m pytest tests/test_print_files.py`. It skips that one test without them. Locally trimesh 5.2.6 read 300 seeded models (flat fans, convex hulls and bored hulls) at 1 ∶ 10, 25, 50, 100 and 150 in both formats. All 3,000 closed, consistent winding, every triangle above zero area and volume within 0.1% of the source. No reader repair, only joining STL corners.
- Box after the fix, including the gap tests, independently read as above. All 50 objects closed, none flat, largest volume difference 0.00077% or less. One bed per job, one slide, 48.50 / 32.33 mm travel at 1 ∶ 100 / 150, 0.20 mm clearance. No physical print.
- Same four-core Linux worker. Median of five alternating writes, reads and checks of all STLs, plate and gap test, same source solids packed by each version. Sizes in bytes for those files. Excludes making the solids and PDF. Other tests shared the worker so times are indicative.

| Box | Pieces | Flat per format before → after | Seconds before → after | Bytes before → after |
| --- | ---: | ---: | ---: | ---: |
| Colour group 1 ∶ 100 | 11 | 17 → 0 | 3.504 → 1.681 | 3,313,196 → 3,313,133 |
| Colour group 1 ∶ 150 | 7 | 0 → 0 | 0.825 → 0.646 | 1,672,090 → 1,672,086 |
| Sub-assembly 1 ∶ 100 | 4 | 9 → 0 | 3.543 → 1.138 | 3,446,493 → 3,446,327 |

- 108 print tests passed locally. Guide built, 23 guide tests passed directly. The browser test timed out because Chromium blocks file URLs here. Its unchanged checks passed with Playwright loading the generated HTML into Chromium in memory. Opening the guide from disk remains for CI.
- Codex GPT-6. The brief names GPT-6.3 Astra · Medium. The exact picker label and effort are unavailable here. The allocation was enough. No subagents. One full run requested for the lead to read.

### 1006b – Lanes, cabs and bogies

Built on `task/1006b-lanes-cabs-bogies` from main with 0629e (31b4e1a5) and 0905d1 (afdca9fc). No queue or merge to main.

- **1002c 4.** On the 400 m motorway, seed 5, gap 30 m, both traffic sides, all 21 lorries and all 19 trailers stood at ±4.4 m. Now all 21 lorries and 20 trailers stand at ±8 m. The draw depends on the lane. Only `vehicle_sets.lanes` interpreted the number for placement. It now asks `roads.outer_lane`. Checked every road kind, both traffic sides and ordinary roads with four and six lanes.
- **1002c 5 and saved trains.** The hood, three-axle shunter and middle cab all accepted the upright cab. The second `needs` hid the check. Bend width is now `required_width`. Choosing the cab or adding that locomotive fails with “This cab needs a locomotive with one long box”. A saved three-car row gave no warning before. It opens with the same choices and names vehicle 2 in the faults list. No change to the saved format. A source test catches repeated methods in any app `Layout`.
- **1002c 6.** In Blender 5.2.3 the Far coach went from 144 vertices, lowest +1.090 m, to 432, lowest −0.024 m (wheel flange). Both sides of both bogies are present. Far reads Near, so the bogie now supplies its side frames there. The electric bogie had the same problem. Far wheelsets have two eight-sided faces. The whole stays within 300 triangles.
- **All 83 designs.** Before the fixes, the Far low point differed by over 30 mm on 82 designs. The top differed on 15 at Far and 11 at Light. Tests compare bottom, top and total height with Near at every distance, using the assembled Far geometry without textures. The extra shape files are `trains_plain/wagons.py` for stakes, tank tops, hatches and coal, `trains/roof_air.py` for lifting eyes and `trains/end_gangway.py` for the low cable of the suspended tram section. The shared distance rules in `train_frame.py` leave 0905c1's locomotive files alone. Only `bogie` changed in `gear_coach.py`. Shape revisions keep older cached pieces separate. Updated the tested limits and bend call in `tasks/0905/TRAIN-API.md`, the road guide and What's new.
- **Local checks.** Linux, Blender 5.2.3. 393 passed across train frame, examples, looks, noses, texts, the new regressions, many vehicles and three road lane checks. Two more Blender road placement tests passed. Guide built, 23 guide checks passed directly. Chromium blocked the file URL, so the remaining browser check passed with the same page and assertions via Playwright on loopback. Windows and GPU rendering untested here. One GitHub `[full run]` for the lead to read.
- **Model.** Codex (GPT-6). The requested setting was GPT-6.3 Astra · Medium. The exact picker label and effort were unavailable to verify. Medium seems appropriate for the logic fixes. Checking every train exposed more shape work than the coach example suggested.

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

Final local runs passed 492 tests (including all 300 orders) and eight model-list and workshop tests. The first full run (52635747668) failed on 0983's midnight test and 1003's joint stress test.

#### 30 December, Midday – 500 MB on a network drive

Merged `origin/main` at `71fee7588` into `task/1006e-saves-by-content` (`097d94055`). Both fixes are in. No change to the 1006e code.

**Allow about 4.5 seconds per uncached checksum at 110 MB/s.** Opening adds one. A new Save As adds two. Saving over an existing project also checks the old file before it is replaced. I traced the calls during a real open and saves in Blender 5.2.3. The two checksums of the new file surround 0983's existing block check so that a sync during validation is detected.

| Action | Extra checksum reads | If every read crosses the network at 110 MB/s | If all reads hit the local cache |
| --- | ---: | ---: | ---: |
| Open | 1 | 4.55 s | 0.33 s |
| Save As to a new name | 2 | 9.09 s | 0.65 s |
| Save over an unchanged file of the same size | 3 | 13.64 s | 0.98 s |

These are estimates for the checksums alone. Blender's own open or write, the existing block check (another 4.55 s if uncached) and any extra copies are separate. No network share was mounted. I used an uncompressed 499,995,035-byte project with a generated packed sound on the same Linux machine. Median of five SHA-256 passes was 0.327 s cached and 4.546 s with sequential reads paced to 110 decimal MB/s, a simulated gigabit share. The digests matched. A real share's speed and caching determine the wait. For another speed, divide 500 by the sustained MB/s for each uncached pass.

**First improvement to try.** Feed SHA-256 the raw file bytes as the block checker reads them, before decompression, including the tail. Compare with a fresh checksum afterwards. That saves one read per save while retaining the check for a concurrent replacement. Test a replacement during the read and compressed files first. For a slow share, measure whether its client can reuse cached reads under a valid file lease. Keep the full content check when uncertain. Size and time alone miss the original fault.

**After the merge.** 184 backup and save tests passed, including the midnight burst and autosave wording. Repeated all 300 random orders and eight model-list and workshop tests successfully. The unmodified joint stress test passed on 11,228 parts with 27,010 pairs, 615 gap checks and 119 MB extra memory. Its first local attempt stopped at the sandbox's read-only `/proc/self/clear_refs`, so I repeated it outside the sandbox. The local function, count, grouping, compatibility, task list and version checks passed. One new full run requested for the merged branch. The lead reads the result.

### 1006f – Quick panels · 1 January 2027

A search reads the parent column once. The count and list share that answer for the draw. Open all uses the current row.
A refresh keeps unchanged rows and builds the lookup as it goes. After opening a file, idle time prepares the lookup and
the members of large top levels. A click still checks which parts can be selected. No parts were joined.

The cable count follows model, group, exclusion and cable or hose edits. The licence hint checks the project's own photo.
The export and bake estimates use a timer with space reserved in the panel. Export itself uses the same calculation as before.
A scheme makes one full material pass, including face groups and merged parts, and still tells the cut faces.

**Measurements** in ms, before → after, middle of five. Linux, AMD EPYC 9V74, four CPU quota, Blender 5.2.3 Python module,
80fe38534 and this branch. 0997b's shared cube, one root, 100 uniquely named parts per assembly. All functions, folds open,
115 panel callbacks including headers with a test layout. Clicks include the view layer update except where marked.
For the scheme, 0997d's 100 different boxes repeated at 100 mm pitch in five groups, built directly in Blender,
all colours changed to 1940CC. Machine load varied, particularly during local checks. Small differences are inconclusive.

| Action | 2,000 | 10,000 | 25,000 |
| --- | ---: | ---: | ---: |
| Find P | 65.9 → 4.67 | 1,559.2 → 28.8 | 8,679.8 → 54.7 |
| Find P000111 | 2.88 → 7.35 | 16.6 → 25.2 | 38.5 → 52.5 |
| Open all | 2.66 → 1.75 | 23.7 → 7.62 | 114.8 → 14.5 |
| Rebuild, cold | 125.3 → 40.2 | 346.6 → 219.6 | 709.9 → 480.1 |
| Rebuild, same rows | 49.6 → 21.5 | 243.0 → 134.7 | 568.3 → 248.8 |
| Structure, first draw | 7.43 → 5.49 | 46.0 → 32.2 | 93.8 → 77.7 |
| Cables, first draw | 3.00 → 12.2 | 65.9 → 63.5 | 168.0 → 135.2 |
| Cable count after idle | 16.2 → 0.05 | 73.9 → 0.32 | 167.8 → 0.64 |
| Web 3D model, first draw | 1,981.3 → 6.37 | 2,442.8 → 8.99 | 1,866.3 → 28.2 |
| First click, both maps dropped | 93.6 → 68.4 | 342.5 → 294.3 | 799.4 → 588.7 |
| Adjacent click | 44.3 → 56.3 | 305.9 → 253.4 | 573.1 → 462.3 |
| Whole machine from one part | 64.2 → 65.9 | 283.2 → 255.9 | 874.2 → 568.4 |
| First click after idle | 58.4 → 37.0 | 362.8 → 242.5 | 585.0 → 426.8 |
| Same click before view update | 5.87 → 0.40 | 34.3 → 2.58 | 80.0 → 4.84 |
| Whole machine after idle | 59.9 → 57.7 | 250.3 → 276.7 | 832.8 → 476.8 |
| Same selection before view update | 9.25 → 6.90 | 58.3 → 38.9 | 122.6 → 67.1 |
| Apply scheme | 75.6 → 47.0 | 286.0 → 199.5 | 703.5 → 612.5 |

All first-draw medians at 25,000 were under 200 ms. Cables was slowest. Its first cold scan still has to read every
part's name and group and took 219 ms once. The old five-second expiry sometimes reused a previous file's count,
especially at 2,000. The new count starts fresh on load. The rare search now pays for all parents too, even for one hit.
The panel uses one search instead of two. Clicks still spend most of their time updating Blender's view.
The timer itself took 60 / 258 / 531 ms on the main thread after drawing. The work moved out of the first draw.
Other local tests overlapped part of the baseline. A separate five-run baseline at 25,000 gave 7,350 ms for P,
1,818 ms for Web 3D and 463 ms for the whole machine, so the end-to-end selection gain is uncertain.

**Checks.** All five delays reproduced. Before the changes seven checks failed, including 120 assignments to 60 parts.
The new tests count work with `steady.steps` and direct call counts. Both versions matched the same independent
reference on 200 seeded trees and words, including identical siblings, row order and counts, search flags and selections.
The reference first used Blender's child order for ties. It now uses scene order followed by the original stable name
and UID sort. The large runs also compared rows, masks, cable counts, export times, groups and material names byte for byte.
The timer test covers stale estimates and the height of both lines. 200 distinct local checks passed across overlapping
runs, including the corrected test. Guide built. Local precheck passed against main (GitHub release lookup unavailable).

**Limits.** One early repeated-load benchmark exited with a segmentation fault on the fourth open. No trace was available
for that attempt. It did not recur with fault tracing. The test layout measures callbacks, excluding native painting
and real window input. The desktop here was Blender 4.3.2 and the 5.2.3 checksum download returned HTTP 403.
Windows, GPU and native window checks remain for the full run and the owner's PC.

Codex GPT-6. The picker variant and effort are unavailable here. The brief's GPT-6.3 Astra · High was appropriate for
the cache and selection checks. No subagents. One full run requested for the lead to read. No queue or merge.
