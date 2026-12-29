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

**Branch:** `task/0979-vehicle-faults`. **Files:** `core/vehicles/machine_parts/places.py`, `cab_kit.py`, `cab_parts/`, `parts.py`, `trailer_frame.py`, of `blender/vehicles.py` only `turned` and its callers; tests. 0974 changes `blender/vehicles.py` at another place: when it is on `main` first, merge.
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
