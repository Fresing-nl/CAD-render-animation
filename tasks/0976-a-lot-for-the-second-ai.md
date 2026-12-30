# 0976 – 0981 – A lot for the second AI: finished branches, parts nobody read twice, tests that notice, small faults

**Started by:** lead, 29 Dec 2026 (owner: "let's use the ChatGPT limit, so we need to start a lot of tasks for it").
The parts stand on their own: any number side by side; the ones marked **first** are needed soonest.
**One chat does several, one after the other,** in the order of its prompt. Finish one wholly first (its file pushed, or its branch with "READY FOR THE LEAD:" and its report), then `git fetch`, start the next from `main` as it is then, and carry nothing over but what stands in the repository. When a part is stuck, write why, push, go on to the next. Look first whether the part's file is on `main` already: then it is done.
**How:** `AGENTS.md`, `tasks/SECOND-AI.md`. Reviews (0976, 0977) write **only** their own `REVIEW-2nd.md` and change no code; builds (0978 – 0981) get a branch of their own. **Push early and add as you go,** so that nothing is lost when a limit stops you; a later chat goes on from what stands there.

| Task | What | Who · model |
| --- | --- | --- |
| 0976a – i | Large reviews: finished branches, before they land | second AI · GPT-6.3 Astra · a High, the rest Medium |
| 0977a – h | Large reviews: the parts of the app nobody read twice | second AI · GPT-6.3 Astra · b, c and d High, the rest Medium |
| 0978a – d | Tests that notice a wrong number (tests only) | **second AI builds** · GPT-6.3 Astra · a, b, d High, c Medium; the lead checks |
| 0979 | What the game trial found in the app's vehicles | **second AI builds** · GPT-6.3 Astra · Medium; the lead checks |
| 0980 | Ships without holes from afar, a beam that is a beam | **second AI builds** · GPT-6.3 Astra · Medium; the lead checks |
| 0981 | "Move selected to group" counts each part once | **second AI builds** · GPT-6.2 Sol · Medium; the lead checks |

---

# 0976 – Finished branches, before they land (findings only)

**File:** `tasks/0976/<part>/REVIEW-2nd.md`, pushed alone to `main`, `[skip ci]`.
**Why now:** these branches are built and wait for the owner's look. What is found today goes to their chats together with his OK, so each needs one full run and not two.
The branch of a task: its row in `TASKS.md` (`claude/…`); look at the branch, not at `main`. **How it looks is the owner's to judge:** no findings on taste.

| Part | Tasks | Look hardest at |
| --- | --- | --- |
| **a The digging film** (**first; needed by 2 January**) | 0920, 0925, 0879b, merged in this order onto `main` of today in a throw-away worktree, nothing pushed | what `main` got since `tasks/0942/a`: 0930b, 0948, 0963, 0964, 0965; Build twice, jump, save, close and open, stop and go on, queue against view; two cables in a bend; the depth line; the pit at the end; which conflicts come and how each is settled |
| **b Special trucks** | 0893c, 0893d, 0894c, d, e, f, g, h | see the list below |
| **c Trailers** | 0884d, e, f, g, h, i, j, k, l, n | the same; trailer behind every truck that may pull it; which trailer for my machine: weights and axle loads |
| **d Ships and boats** | 0890c, d, e1, e2 · 0892b, c, d, e, f | the same; does she float where she should: draught, weight, middle of weight, rolling; the shared ship files the four 0890 branches all change: what clashes |
| **e On rails** | 0904d, 0904f · 0905c1, c2, d1, d2 · 0906c · 0907a, b, c | the same; gauge, clearance, bends and changes of slope; points that move with a train on them |
| **f Machines** | 0889b, e · 0891b, c, e, f, g · 0908b, e | the same; an arm through its own machine; loads and reach that are said |
| **g Vans, cars, buses** | 0836e2, e3 · 0887b2, d, e, f, g, i · 0888c, d, e, f · 0903b, c | the same; doors in the bend of an articulated bus |
| **h Water, roads, real places** | 0629e · 0838c · 0847d, f · 0850a · 0862c · 0863c · 0864a · 0898b, c | film against view, jump against play, build twice; time a picture; a place from the map with nothing in it, with odd data, at the edge; what goes over the network |
| **i Lifting gear, workshops, wear** | 0639b, d · 0825b, c · 0858c · 0860c, d, h · 0897a, b · 0899a · 0900a · 0918 · 0921a | sizes and working loads against the standard they name; a chart that is an example and does not say so; a wear slider that changes a paint scheme or a saved look |

**For everything one puts together (b – g):** every choice alone, and 100 random ones, at every level of detail: builds, no empty or torn part, nothing through something else, wheels on the ground, doors and arms that move about the right hinge and not into the body · sizes and weights against what the page says and what the law allows on the road · saved, opened, copied, saved as mine, changed again: nothing lost · triangles and time against the limits of its brief · **a name, logo or number of a real maker anywhere** · the task's own "Done when", line by line.

**Done when (each part):** in short, at most 10 lines · **findings sorted by task,** so that each can be given to its chat; proof with each, worst first · what two of the branches do to each other · what was not looked at.

# 0977 – The parts of the app nobody read twice (findings only)

**File:** `tasks/0977/<part>/REVIEW-2nd.md`, pushed alone to `main`, `[skip ci]`. On `main` of today. Not again: what stands in `tasks/0933`, `0942`, `0950`, `0954`, `0959`, `0970`, `0975`.

| Part | What | Look hardest at |
| --- | --- | --- |
| **a The way through, once more** (**first; needed by 2 January**) | What `tasks/0950/a` did, on today's `main`, by today's guide: from an empty project to a digging film of 20 s, 3 stills, a 1 : 100 print and an updated model | is each finding of 0950a really mended when one uses it, not only in its test · everything new since: Lift a cable over, the sea, soil that is carried, look into the ground · the list of steps with their times, new: it becomes his check list for 4 January. Plain test files only, by the rule in `tasks/0949-examples-are-plain-things.md`; add no model and no picture |
| **b Work that can be lost** (**first**) | `importer/`, `blender/reimport.py`, model update, `core/backups.py`, save, autosave, undo, `compat*.py`, Add model from project, one project open twice | 200 random orders of import, edit, joint, undo, save, close, open, update with parts renamed, gone, moved, doubled: what the user made is there, or he was told. Large STEP files with odd names, accents, 0 parts, broken shapes, inches |
| **c Joints and motions** | `core/joint*.py`, `auto_joints.py`, `find_joints.py`, `cylinders.py`, `linkages.py`, `swashplate.py`, `lead_motions.py`, `sequence.py`, `free_way*.py` and their parts in `blender/` | hand sums against the app: stroke, angle, ratio, speed, length of a cylinder at both ends; limits kept in the film; a joint on a joint on a joint, scaled, turned, mirrored; a loop that cannot close and does not say so |
| **d Milling** | `core/gcode.py`, `toolpath.py`, `toolchange.py`, `machining.py`, `travel_check.py`, `cnc_run.py`, `chips.py` | the program that comes out, line by line: units, planes, arcs, tool lengths, rapid moves through the part; the stock left against a sum; the travel check that says yes when an axis does not reach |
| **e What one hands out** | the 3D page (`web3d*`), PDF, DXF, CSV, parts list, instructions, labels, mesh export, email clip | the same numbers and names as in the app; accents, very long names, 0 and 10,000 rows; the page in Chromium and Firefox, on a small screen, without a network; **what private things a file carries:** paths, user names, hidden parts, part names the user hid |
| **f The picture** | looks, light, camera, exposure, sky, shot rules, labels and captions, `queue`, video, `render_time.py`, `estimate.py` | the queue's picture against the view, every option once; what a render silently leaves out; colour of a RAL number in the picture; times that are promised; a queue of 20 films with one bad one in it |
| **g Places** | `workshop*`, `maker_*`, `roads.py`, `road_*`, `terrain.py`, `scatter*`, `place*.py`, `real_*.py` | a hall, yard or road changed after things were put in it; saved, used in another project; 20 random ones on slopes and beside water; metres and feet; time and memory at 1, 20, 100 buildings (as input for 0820c) |
| **h The lessons** | the test tour, all three ways of learning, the practice paths, `docs/guide/020`, `030`, `140`, `150` | every stop and every lesson once from start to end, as a beginner who presses only what the text names: a step that cannot be done, a check that says "done" too early or never, a button with another name, what is left behind in the project afterwards |

**Done when (each part):** in short, at most 10 lines · findings with proof, worst first · fix rows (title, files, size) · what was not looked at.

# 0978 – Tests that notice a wrong number (the second AI builds; tests only)

**Branch:** `task/0978a-notice-lifting` (b, c, d likewise). **Files:** only new `tests/test_notice_<area>*.py` and this file's report. **No app code.**
**Goal:** when somebody breaks a sum, a test goes red. Today nobody knows whether it does.

1. Make at least **200 small breaks** in the area's sums, one at a time, in a throw-away copy: a sign turned, × for ÷, a factor 1.0 → 1.1, < for ≤, max for min, metres for millimetres, a term left out, a warning not given. Run the tests that belong to that file.
2. **A break that no test sees** is the finding. For each one that could show the user a wrong number, a missing warning or lose a file: a test with a value worked out by hand (the sum stands in the test), not copied from the app's answer.
3. A break that changes nothing anybody can see: say so in the report and leave it.
4. **A test that fails on today's `main` is a fault in the app:** not mended here; it goes in the report as a finding with its steps, and the test waits there too.

| Part | Area |
| --- | --- |
| **a Lifting** (first) | `core/lifting*.py`, `sling_standard.py`, `crane_lift.py`, `heave` and swing sums (`swing.py`, `lifting_sea.py`, `lifting_ship.py`), `offshore_units.py` |
| **b Cable, ground, tracks** | `core/paths.py`, `catenary.py`, `cable_lift.py`, `lift_over.py`, `cable_run.py`, `ground_*.py`, `soil*.py`, `land_lay.py`, `track*.py`, `flex*.py` |
| **c Joints, drive, vehicles** | `core/joint_*.py`, `cylinders.py`, `linkages.py`, `swashplate.py`, `lead_motions.py`, `drive*.py`, `heavy_*.py`, `vehicle_*.py`, `spool.py` |
| **d Files** | `core/backups.py`, `updates.py`, `update_helper.py`, `assets_install.py`, `print_files.py`, `file_marks.py`, `queue_store.py`, `server/`: here a break is also a deletion, a check left out, an error swallowed |

**Done when (each part):** the table of breaks: how many, how many were seen before and after · all new tests of a part together under 60 s on 4 cores, no file over 30 s · one green `[full run]`, no `changes/` file (nothing the user sees) · "READY FOR THE LEAD:".

# 0979 – What the game trial found in the app's vehicles (the second AI builds)

**Branch:** `task/0979-vehicle-faults`. **Files:** `core/vehicles/machine_parts/places.py`, `cab_kit.py`, `cab_parts/`, `parts.py`, `trailer_frame.py`, of `blender/vehicles.py` only `turned` and its callers; tests · **wider since 29 Dec, 19:2x** (your stop was right): `core/vehicles/chassis/wheel.py`, `van_kit.py`, `van_body.py`, `truck_kit.py` and `assembly.py`, each only for the point below; another file needed the same way: say so in the report and go on. 0974 changes `blender/vehicles.py` at another place: when it is on `main` first, merge.
The vehicles were driven in a game engine, which draws and turns them by the same numbers. Repeat each first; one that does not happen goes in the report.

1. **The forklift's cab doors open into the cab** (`places.py`, `-s * 75.0`).
2. **The steering wheels of the trucks and the van lean the wrong way:** the rim faces away from the driver.
3. **Two pairs of doors with one name:** a crew cab and a swap body both call theirs `door_rl`, `door_rr`, so the body's doors turn about the cab's hinge. Each door has its own hinge; vehicles saved earlier keep how far their doors stood open.
4. **The mixer's drum, rollers and chute** turn about an upright or level axis though theirs leans (`parts._swung`, `vehicles.turned`).
5. **The rim of the light truck wheel faces inwards:** one looks through it where only fronts are drawn (3D page).

**Done when:** a test for every kind of vehicle and every design: no moving part, opened in ten steps, goes into the body it hangs on by more than 5 mm; every closed surface faces outwards; no name twice · pictures before and after of the five in `tasks/0979/` · `changes/0979.md` · one green `[full run]` · "READY FOR THE LEAD:".

# 0980 – Ships without holes from afar, a beam that is a beam (the second AI builds)

**Branch:** `task/0980-ships-light-whole`. **Files:** `core/boats/fit.py`, the ships' level "Light"; tests. From 0969's report (`tasks/0960-…`).
(a) At Light the car carrier's hull has large holes: drawn with about 8,100 triangles, thinned to 2,550. (b) `fit._box_beam` draws an upright beam as a flat sheet: the folding crane's column and jib at Normal and Close-up.
Look through every ship and boat on `main` for both. A hull has no hole at any level, seen from any side; the limits on triangles stay, so thin where it is flat.
**Done when:** a test over every ship, boat and level (closed hull; a beam as thick as it says) · pictures before and after, also of ships that only change a little, in `tasks/0980/` · `changes/0980.md` · one green `[full run]` · "READY FOR THE LEAD:".

# 0981 – "Move selected to group" counts each part once (the second AI builds)

**Branch:** `task/0981-group-counts-once`. **Files:** `blender/ops_panels.py` (lines 252 and 372, `finder.put_in_group`), tests. From 0951's report: it said eight parts for four, because a sub-assembly and its parts are both in the list. `ops_main._selected_group_parts` does it right. Look through the other buttons that say "N parts" for the same fault and mend those in `ops_panels.py`; the rest go in the report.
**Done when:** a test with nested, hidden and copied parts, each number against a count by hand · `changes/0981.md` · one green `[full run]` · "READY FOR THE LEAD:".

---

## Reports

### 0979 – Five faults fixed, clearance findings for the lead

Resumed on the wider brief and merged main through e03e47e09 (0974 included).
All five tests in `tests/test_vehicle_faults.py` failed before and pass after.
[Before and after](0979/compare.png) shows projections of the generated meshes.
Grey shows the rest position. The crew cab row uses the joined model, the mixer row the Blender turn, and the wheel row culls back faces.

- Forklift doors turned inwards. Both now turn out about the rear edge, including the open choice.
- Truck and van rims leaned away from the seat. The tilt and steering axes now agree. The two early designs in `designs/truck_draft.py` and `designs/van_draft.py` build their own wheels and needed the same change.
- With a crew cab and swap body the joined rear cab hinge was at x = −9.285 m instead of −0.5 m. The scene keeps the first pivot, so the centre seal could travel with the cab. `bodies/swap.py` now gives the trailer kit's complete leaves their existing truck keys at source. Saved door choices and the truck's 262° travel stay the same. No change to assembly or file format.
- A quarter turn of the mixer drum translated all coordinates 90 m in the core. Blender used the vertical axis for a tuple. Both now use the given direction. In `bodies/_special.py` the local chute hinge also had to travel with its parts.
- All Light rim triangles faced in. The profile now runs the other way. `kit.py` also orients closed profiles, including brake discs and beacons, and cab simplification handles inverted four-face remnants. `machine_parts/bodies.py` retains the forklift wheel cutouts at Light, removing a 341 mm overlap. `bake.py` invalidates the old geometry cache.

**Open part of the brief.** The 5 mm rule is not met across the catalogue. [Measurements](0979/contacts.md) list 30 Light and 43 Near designs. This includes solid representations of sleeves and pins as well as contacts such as the regional bus door against its mirror. Reworking bus, trailer and machine mechanisms goes beyond the five fixes. Please separate the joints that should overlap from the shapes needing changes before accepting the clearance requirement.

The automated sweep uses all 146 designs at seed 3, Light, ten steps per moving hinge or slide. It checks for duplicate hinge definitions before joining and signed volume on closed parts. Each child is measured against its immediate parent in their common frame. It samples vertices, so it cannot exclude edge-only crossings or an inverted island inside a larger joined mesh. The 30 remaining Light cases matched main at e03e47e09. These are explicit expected failures after checking for new or deeper contacts. Run with `--runxfail` for the strict result. I also ran a separate Near diagnostic over the same list. No negative total volumes remained on closed parts in either sweep.

Codex (GPT-6, exact variant and effort unavailable). The five fixes fit Medium. I would use High for the clearance work.

Precheck passed. Local tests of the five faults, mixer, bodies, chassis and cabs passed (158). The sweep with the five faults gave 121 passes and 30 expected failures. The first full run 52589574658 found one more issue. The town crew cab's simplified arch flare cut into the tyre by 4.54 mm at −30°, above the 4 mm limit. I tightened the simplification tolerance on that cab family only. The 21 town and site checks passed after narrowing the change. The recorded Near contact depths are unchanged.

[Full run 52599075467](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52599075467) on f252ea5 passed the vehicle checks including suite 70. One unrelated timing test failed in [Linux suite 76](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52599075467/job/162762626271). `test_auto_joints.py::test_stress_model_steady` took 11.15 scaled seconds against 10.0. Locally it passed on 11,228 parts at 3.20 scaled seconds and +119 MB. GitHub refused the failed-job rerun (HTTP 403). Please rerun the failed jobs on that run. No timing limits changed. The 5 mm findings above still need the lead's decision.

#### After train run 52656725927

Merged main through 421334144. Reproduced the 0891b forklift failure at the first of ten steps. The nearest point went from 533 to 429 mm from the centre. With the corrected sign it goes to 541 mm. Both rear-hinged doors now swing out 75°, and the open choice turns the driver's door +72°. Raised the closed cab module's shape version for cached models.

On the 3.5 t cab the handle is at the front and both hinge blocks are at the rear. The pane seals travel with the glass. The perimeter rubber stays around the fixed opening. The drawing's hinge pins are staggered, so the single upright pivot at x = −1.395 m remains an approximation.

The second door in `places.py` is correct. Its hinge is in front, so −75° swings the left door out. The detailed 17 m telehandler has a rear hinge that leans with the wall, so +95° is correct. The test discovers door-equipped places through the machine registry and checks both the ten-step swing and the open choice across seven kinds and 21 sizes in total. The separate 17 m drawing gets its own ten-step check.

Precheck passed. Locally 27 vehicle fault checks and the 0891b open-door case passed. The Light sweep gave 116 passes and the same 30 expected failures listed above. The clearance question remains open. Codex (GPT-6, exact variant and effort unavailable). Medium fits this follow-up.

One [full run 52667261755](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52667261755) after the return, green on 57405cd78. READY FOR THE LEAD: 0979 on `task/0979-vehicle-faults`.

#### After train 0.2.738

Merged main through 49d75141f. Repeated the failure in `diesel_fast` with 4.005 m at Close and 3.95827 m at Near, a difference of 46.7 mm. The locomotive uses the aerial in `trains/cab_box.py`. The passenger cab drawing in `trains/cab_rail.py` also lost height on some builds.

`trains/_look.within` uses `coarse.ladder` to remove points in stages. It could fold the top onto the slope. Capped profiles now carry their axis through moves and mirrors. The train and vehicle kit thinners can remove points around each end ring but cannot move them onto another ring. The original outward winding, 30 mm limit and triangle budgets stay in place.

[Heights before and after](0979/heights.md) for 13 train cab builds and 62 individual profiles. The diesel aerial now reaches 3.977 m at both Near and Light, up from 3.950 m. Under fixed thinning targets, 16 profiles lost height at Near and 22 at Light before the fix. All kept their height afterward.

Local checks passed. 275 in `test_train_frame.py` and `test_trains*.py`, 18 in `test_train_looks.py`, 149 in the two 0979 files with the same 30 expected clearance failures, and precheck. All six new axis and level cases failed with end protection disabled. Codex (GPT-6, exact variant and effort unavailable). Medium fit this follow-up.

[Run 52805799656](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52805799656) passed the train tests but my axis lookup rejected the concrete pump’s `-y` in five truck tests. Reproduced locally, then made the axis follow the same branches as the mesh and added Near and Light coverage for `-y`. No change to how the pump places its fittings. After the fix, all 151 truck frame tests passed, plus 133 in the special truck bodies, vehicle faults and diesel train case together.

[Corrected run 52814158542](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52814158542) on cb4cac560 passed the pytest suites, including both truck suites, but the overall verdict is red. [Linux 44](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52814158542/job/163485156233) passed its pytest verdict and timed out at 19 minutes during the packaged self-test. [Windows update](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52814158542/job/163486631703) failed at stop d with `(77, False)`, the missing lock also reported in task 1003. GitHub refused both the failed-jobs rerun and individual job reruns (HTTP 403). Please rerun failed jobs on this run before queueing. No installer or CI changes.

### 0981 – Move selected to group counts each part once

- **Fix.** “Move selected to group…” uses the same selection walk as “Put selected in.” With a cover subassembly, its plate and three screws (one hidden and one linked copy), the old code reported seven for four. It now reports four in either selection order. “Put ticked in group” reports three for the three matching screws. The test checks which objects actually changed group, and the guide and What's new describe the count.
- **Other counts.** The two search buttons start from a list with one entry per placed part. I found a separate visibility issue: “Select ticked” (`ops_panels.py`) and a group's “Select its parts” (`ops_main.py`) can include hidden parts in the reported count even when the view skips them.
- **Checks.** 93 panel, group and guide tests passed locally across the initial run and a retry with the pinned MiniSearch fixture. The guide built. The headless Chromium guide test timed out after Chromium started outside the command sandbox.
- **Build.** Codex (GPT-6, one worker). The session did not expose its effort setting. The existing helper fit the task. This Cloud environment allows Git over HTTPS for the checkout and does not expose the Actions verdict.

### 0978d – Files · `task/0978d-notice-files`

**One fault on main.** After 121 occupied names, `core/backups.py:95–108` returns the last occupied path.
`blender/backups.py:713–715` copies the saved project to that path before restoring, so an earlier backup can be overwritten.
The check below failed on the unchanged code. It stays here for the fix.

```python
from datetime import datetime, timedelta
from pathlib import Path
from fresing_render.core import backups


def test_free_name_after_many_collisions(tmp_path):
    start = datetime(2026, 1, 1)

    def name(at, seconds):
        return tmp_path / backups.backup_name("Plate", at, seconds, backups.BEFORE_RESTORE)

    name(start, False).touch()
    for i in range(120):
        name(start + timedelta(seconds=i), True).touch()
    chosen = backups.free_name(str(tmp_path), "Plate", start, backups.BEFORE_RESTORE)
    assert not Path(chosen).exists()  # got the existing 00-01-59 [before Restore].blend
```

**Tests only.** The 50 new cases caught 124 breaks missed by the existing cases, including deleting a late edit to an
old pack, counting a repeated part only once for disk space and accepting a piece 0.03 mm outside the print bed.

In throwaway copies of `c39464ec6`, one change at a time, I ran the relevant existing pytest cases
and separately replayed each change with the new tests. The counts apply to those cases. A failure in either set
counts once in “after”. Changes included omitted writes, deletes and checks, swallowed errors, flipped comparisons,
wrong units, offsets, times and counts.

| File | Breaks | Seen before | Seen after |
| --- | ---: | ---: | ---: |
| backups.py | 66 | 46 | 66 |
| updates.py | 28 | 25 | 28 |
| update_helper.py | 20 | 14 | 20 |
| assets_install.py | 20 | 9 | 20 |
| print_files.py | 35 | 11 | 35 |
| file_marks.py | 25 | 9 | 25 |
| queue_store.py | 42 | 25 | 42 |
| server/parts.py | 24 | 12 | 23 |
| server/store.py | 19 | 3 | 19 |
| **Total** | **279** | **154** | **278** |

**One left alone.** Changing the compression threshold in `server/parts.py:109` from 97% to 9.7% changed only
the transfer size. For `bytes(range(256)) * 2` it sent 513 bytes instead of 283. Both gave the same 512 bytes back.

**Checks.** All 50 new cases passed together in 3.03 s on four Linux cores (`pytest -n 4 --dist loadfile`).
The slowest file alone took 0.33 s. The local area runs passed 595 cases including the 50, with one Windows-only skip.
The local precheck passed with the version compared to main only.

**Open on GitHub.** One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52574705856)
on `0235bd575`, 176 jobs passed. [Linux test suite 12](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52574705856/job/162676357918)
and the verdict failed. The only reported test failure was `test_library_keep.py::test_mine_has_the_two_folders`
(line 342). It got an empty list for Environments, the same intermittent failure recorded in tasks 0831 and 0917.
The library and new file-mark tests passed together locally (43 cases). GitHub refused the retry with HTTP 403.
Use **Re-run failed jobs** on that run. A green result is still outstanding.

**Model and effort.** The brief assigned GPT-6.3 Astra · High. Codex reports GPT-6 here without the exact variant
or effort setting. High was appropriate for distinguishing lost work from harmless changes. No subagents.

### 0980 – task/0980-ships-light-whole

Before, the visible plating had unmatched edges on 8 of 25 Light hulls at 1.5 times the module budget and 23 of 25 Far hulls.
The Light car carrier alone had 96 unmatched edges. Paint boundaries now share the same points and the hull is simplified as one.
Light leaves off the carrier's small signs, names and draught marks. Far simplifies dense catamaran solids further to leave room for the house.
The displacement model stays separate. Changed the boat mesh cache key so old shapes are rebuilt.
Beam sections now lie across their centre line, including on the folding jib.
[Light and crane comparison](0980/compare.png) · [Far comparison](0980/far.png). These are projections of the actual triangles with flat colours, with fittings omitted on the hulls.

The new tests failed before on four beam directions, the Light carrier and the Far work boat.
All 25 default designs passed the visible edge check at four levels. The check pairs directed edges across materials.
It does not prove that every possible custom combination is free of self-intersections.
Codex (GPT-6, exact variant and effort unavailable). The scope was manageable.
Local precheck passed. 141 focused tests passed including crane movement, loaded ships and triangle budgets. One full run requested.
GitHub full run [52574747126](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52574747126) passed on ca70aca. READY FOR THE LEAD: task/0980-ships-light-whole.

### 0978a – Lifting · task/0978a-notice-lifting

On `61f97f6c1`, 26 new tests in `tests/test_notice_lifting.py` took 0.35 s in pytest (0.57 s wall, Linux, four CPUs). No app changes. 787 area tests passed together. One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52573840297) passed on `bfebd3076` (18.5 min).

| Core file | Breaks | Seen before | Seen after |
| --- | ---: | ---: | ---: |
| lifting | 118 | 108 | 118 |
| lifting_hoist | 21 | 17 | 21 |
| lifting_reeve | 14 | 9 | 14 |
| sling_standard | 15 | 11 | 15 |
| crane_lift | 9 | 1 | 9 |
| lifting_ship | 44 | 41 | 44 |
| lifting_sea | 3 | 2 | 3 |
| swing | 33 | 24 | 33 |
| offshore_units | 5 | 5 | 5 |
| **Total** | **262** | **218** | **262** |

Each change went into one module at import in a separate pytest process in a throw-away copy. I counted a failure only against a passing baseline. I tried the 63 first misses against the new tests and credited 19 to existing tests found in related files. The counts cover the selected tests, not every test in the app.

The 44 gaps included reporting the lesser rope angle or use, missing a leg over 60°, understating line tension off the hinge, omitting a warning about similar sling colours, moving a trolley box the wrong way and missing a hook 10 mm inside the clearance. The tests also check swing direction, damping, the rope lengths in a resonance warning and a winch changing from its acceleration limit to its speed limit. The rope normalisation change gave only a tiny numerical drift in the short example. No remaining miss or failing hand case on main.

Existing pytest files by stem (omit `test_`) were lifting and lifting_independent, lifting_hoist and its independent tests, lifting_reeve, sling_standard and sling_tables_0833c, offshore_units, swing_core, the two travel tests in workshop_stands, the acceleration warning in lifting_sea and the hand and motion cases in lifting_ship and lifting_ship_independent. Follow-up checks used side_pull_0833b, lifting_reeve, lifting_falls_0833e and the ship tests. Four unrelated guide checks lacked the guide in the scratch copy and passed in the full checkout.

The brief assigns GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex without a verifiable picker label or effort. High was appropriate for separating physical limits from rounding effects.

### 0978b – Cable, ground and tracks · task/0978b-notice-cable

On `4a4e78989`, 22 new tests in `tests/test_notice_cable.py` took 0.93 s in pytest (1.14 s wall, Linux, four CPUs). No app changes. All 756 area tests passed together. One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52579289373) passed on `6f3cd08db` (18.3 min).

| Core file | Breaks | Seen before | Seen after |
| --- | ---: | ---: | ---: |
| paths | 25 | 23 | 24 |
| catenary | 29 | 29 | 29 |
| cable_lift | 24 | 19 | 24 |
| lift_over | 18 | 16 | 18 |
| cable_run | 14 | 10 | 13 |
| ground_cable | 6 | 3 | 6 |
| ground_cut | 14 | 11 | 13 |
| ground_catch | 7 | 4 | 7 |
| soil | 16 | 13 | 16 |
| land_lay | 16 | 15 | 16 |
| track_chain | 15 | 11 | 14 |
| track_ride | 19 | 14 | 19 |
| tracks | 18 | 17 | 17 |
| flex | 11 | 11 | 11 |
| flex_chain | 20 | 20 | 20 |
| flex_fit | 8 | 8 | 8 |
| **Total** | **260** | **224** | **255** |

In a disposable copy I recorded which tests reached each line, then changed one operation per fresh pytest process at import. I tried the quicker tests first and checked misses against more cases. These counts apply to the selected tests. The main files were the matching pytest modules, including paths_core, tracks_core, flex_core, flex_chain_core, catenary_bight, catenary_current and cable_lift_independent. The air and water checks also used sea_end_0693. I repeated the path and track setup with the test model makers present.

The new checks catch 31 more changes. Examples include a free path accepted through overlapping wheels, a lift under 3 s without its warning, a turn limited by the middle of a guide, a missed cut between pictures, a soil sample half a cell out and unequal tracks bearing the wrong shares. Multiplying loop length by the sample count instead of dividing (track_chain:162) exhausted memory in a solver run. I did not count that as a test failure. The existing scale test passed on its own. The new check catches the impossible run length before the solver. No failing hand case on main.

Five changes left no visible difference in the cases checked.

- paths:281 – the tangent already has unit length by Pythagoras, up to rounding.
- cable_run:320 – the product and quotient have the same sign for a nonzero divisor. At zero the two squared-distance branches agree, though division can emit a NumPy warning.
- ground_cut:129 – only the sign of a dot product is used. Both scales are positive.
- track_chain:142 – multiplying or dividing by the winding sign (±1) is identical.
- tracks:436 – adding the plane origin instead of subtracting it changes only the component normal to the plane. Both projected coordinates are unchanged up to rounding.

The brief assigns GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex without a verifiable picker label or effort. High was appropriate for the geometry and the five surviving changes.

### 0978c – task/0978c-notice-joints

At 1bd4c99de, 334 individual changes in disposable copies, one per pytest process.
Sampled nine modules. Swapped arithmetic operators, signs, min/max and comparison endpoints,
removed units, terms and warnings and changed an easing factor. Ran the listed test file with
`-x` first, then `test_notice_joints.py` for all 108 misses. Counts are cumulative.

| Source | Original test (test_…py) | Breaks | Seen before | Seen after |
| --- | --- | ---: | ---: | ---: |
| joint_ways | free_way | 27 | 13 | 24 |
| cylinders | cylinders_core | 83 | 67 | 81 |
| linkages | linkages_core | 29 | 25 | 29 |
| swashplate | swashplate_core | 42 | 24 | 42 |
| lead_motions | lead_motions_core | 46 | 42 | 43 |
| drive_curve | drive_curve | 19 | 9 | 18 |
| heavy_drive | heavy_drive | 48 | 13 | 47 |
| vehicle_tyres | vehicle_tyres | 17 | 15 | 16 |
| spool | spool_core | 23 | 18 | 23 |
| **Total** | | **334** | **226** | **323** |

The 97 newly detected changes include reversing wheel travel, losing a full layer of rope,
taking a pin to the wrong plane and allowing a transporter to turn about its own centre without warning.
No new case failed on unchanged main. 23 new tests in one file passed in 1.73 s on four Linux cores.

Eleven changes give the same visible result for valid inputs.
In joint_ways, multiplying or dividing by ±1 agrees, zero has its own sign case,
and equal-length shoes cannot meet the guide ratio. Both cylinder sign checks follow zero rejection.
Three stage overlap changes only extend the outer windows beyond the 0–100 clamp.
A closed path of one point is rejected either way. The transporter axle offset multiplied
or divided by ones is unchanged. For one tyre the infinite gap still leaves the same bulge cap.

Codex (GPT-6, exact variant and effort unavailable). The scope was manageable.
Together with the nine original files, 205 tests passed in 16.46 s. One full run requested.
GitHub full run [52583536116](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52583536116) passed on c4fc2bf. READY FOR THE LEAD: task/0978c-notice-joints.
