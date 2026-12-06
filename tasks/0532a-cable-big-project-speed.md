# 0532a – Cable-lay L0: cables, reels and tracks fast in a big project

**Who:** worker · **Status:** done – 0.2.386 (6 Dec 2026) · **Branch:** `claude/blissful-hawking-p4vtgz`
**Started by:** lead, 5 Dec 2026 (study 0532 picked 23:53 – all ★ + notes; L0 goes ahead whatever was picked) · **Model:** Opus · effort Medium
**Area:** `fresing_render/blender/flex.py` (`read_steps` and its helpers `_curves` / `_back` / `_again`), `blender/joints.py`
(`_batch`, `cad_pose` only if needed), the `joints._batch(...)` calls in `blender/tracks.py` and `blender/spool.py`
(set-up of tracks and reels), and – **only after 0531 has merged** – those in `blender/paths.py` (`draw_cable` and the
cable set-up); tests `tests/test_read_places.py`, `tests/test_rebake_objects_gone.py`, a new `tests/test_cable_big_speed.py`;
the Heavy / Stress PC-check line if you add one (`pccheck/`, append only).
**Not:** the cable's own maths (`core/paths.py`, `core/catenary.py`, `paths_sea.py` – they are 0.03–0.12 s in every
project); F1–F3 and the lay-line test model (0532b); the tensioner grip (0532c); MBR / tension (0532d); anything the
user sees except speed. No new setting, no new stored field.

## Owner's picks (5 Dec 2026 23:53)

All seven picks ★ + eight notes – the table is at the top of `tasks/0532-study-one-continuous-cable.md`. None of them
changes this task: L0 speeds up every hose / cable / track / reel Build and set-up in a big project. The later tasks of
the line (carousel + loading arm, two tensioners, a quadrant, a first-end pull-in at a turbine – 0532b–h) all set up
more joints in the same project, so this one first.

## Today (lead's check on `main`, 5 Dec 23:5x – re-check before you rely on it)

Measured by the study (4-core web machine, bpy module, `tasks/0532/run_big.py` with `RUN_BIG_PROFILE=1`; results and
profiles in `tasks/0532/results/big_*`):

| Project | Parts | Draw route | 2 tracks | Build (251 frames) | A changed setting |
| --- | --- | --- | --- | --- | --- |
| lay line alone | 127 | 1.4 s | 0.4 s | 0.57 s | – |
| 0315's stress model + line | 11,719 | 10.0–12.0 s | 13.1–13.9 s | 25.4–25.7 s | 2.0–2.2 s |
| 0465's ship 25k + line | 25,090 | 19.9 s | 28.4 s | 100.5 s | 4.6 s |

Where the time goes (stress model):
- **Build 25.7 s:** 22.1 s is the pass through the frames (`flex.read_places` → `read_steps`, `blender/flex.py` ~l. 2309):
  8.4 s Blender's 252 frame changes (33 ms each – the same as one keyed empty alone in that project, so that part stays),
  **8.3 s for 11,838 `bpy.data.objects.get(name)`** in the helpers `_curves` (~l. 2346), `_back` (~l. 2354), `_again`
  (~l. 2362) – 0.7 ms each, a search of the whole file per object, and **5.3 s hiding and showing 11,838 objects**
  (`shy`, task 0159's rule: whatever no read place depends on stays hidden) – **hiding saved nothing there** (33 ms a frame
  either way). On the 25k ship it grows with the square of the part count (100.5 s).
  The names are kept on purpose (task 0192: a sea / weather / vessel change during the re-bake job deletes objects
  this pass hid – "StructRNA of type Object has been removed"; `tests/test_rebake_objects_gone.py`).
- **Set-up 28 s:** 16 s are 19 whole-scene updates (`joints._update`, ~l. 962, 0.85 s each), 11 s of them inside
  `joints._batch` (~l. 1195), which always takes the **whole-model** CAD pose (`_whole_cad_pose`, ~l. 1161, 10 calls).
  Task 0488 gave `joints.cad_pose(scene, objs=)` (~l. 1138) a per-chain pose and 0488a moved its other callers onto it
  (`blender/own_chain.py`: `cad_pose`, `parts_below`), but `_batch` and its callers in `paths.py` (`draw_cable` 11.8 s;
  `with joints._batch(scene)` ~l. 501, 588, 688, 703, 3813, 5020), `tracks.py` (`tracks.add` 13.6 s; ~l. 718, 849,
  1389, 1424) and `spool.py` (~l. 2408) do not use it.
- Other `_batch` callers (leave them on the whole pose unless the change is free): `demo.py`, `doublearm.py`,
  `sheet.py`, `paths_swivel.py`, `vessel_work.py`, `joints.py` ~l. 2063.

## Do

1. **Build's pass (`flex.read_steps`):** one name → object map built once per pass (the pattern of `tree_maps`)
   instead of `bpy.data.objects.get(name)` per object in `_curves` / `_back` / `_again`; keep 0192's guarantee (an
   object deleted meanwhile is skipped, never touched – `test_rebake_objects_gone.py` stays green, add a case for the
   map). **Hide only when it pays:** find a rule (for example: hide objects that cost Blender work per frame – modifiers,
   Geometry Nodes, drivers, constraints, keys – and leave plain static meshes alone) and check it against both cases:
   0159's demo pass (hiding took it from 54 to ~20 s – must not get slower) and the stress model (hiding saved nothing).
   The places read must stay exactly the same (`test_read_places.py`; compare the 251 frames before / after to 0.001 mm).
2. **`joints._batch` per chain:** let `_batch` take the objects an edit touches (`_batch(scene, objs=None)`; None = as
   today) and use 0488's per-chain `cad_pose(objs=)`, falling back to the whole pose whenever `chain_reason` says so.
   Inside a chain pose every place the set-up reads must be the same as in the whole pose (`world_of`, the new joint
   empties' places) – test it on the lay line and on a part whose chain has a mechanism link. Count the whole-scene
   updates per set-up step before / after (target: from 19 to a few).
3. **Callers:** pass the objects in `tracks.py` (track set-up: its wheels, carrier, links) and `spool.py` (the drum and
   its follower joints). `paths.py` (the cable's contacts, its ends' parts) **only after 0531 has merged** (it changes
   `paths.py` now; check `git log origin/main` / `tasks/MERGING.md`) – if it has not merged when the rest is done, leave
   `paths.py` out and write it in the report; 0532b does it then. `tracks.py` / `spool.py`: task 0536a changes only their
   `_mm()` lines (one-line formatter changes) – whoever merges later merges `main` first.
4. **Measure** before and after with `tasks/0532/run_big.py` (`RUN_BIG_PROFILE=1`) on the stress model
   (`tools/make_test_stress.py`) and the 25k ship (`tasks/0465/ship_scene.py --size 25k` from the 0465 branch
   `claude/study-whole-ship-cad-hwl39x`, not committed): draw route, 2 tracks, Build, a changed setting, playing. Aim:
   Build beside the stress model ≤ 10 s (the study's estimate ~9 s), the set-up steps at least halved, the small lay line
   no slower. Report the numbers as measured, where.
5. A Heavy / Stress PC-check line "cable-lay line beside a big model: Build s" if it fits the existing Stress check
   (append only; `tools/ci_check_pccheck.py` `MIN_LINES_FULL` +1).

## Done when

- [x] Build of the lay line beside the stress model and the 25k ship measured before / after; the places read
      identical (0.001 mm); 0159's demo pass not slower; 0192's deleted-object case green
- [x] `_batch` per chain for tracks, reels (and cables, if 0531 has merged); whole-scene updates per set-up counted
      before / after; every existing joints / tracks / spool / paths test green
- [x] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
      (on his PC: the 100k ship + a cable line – Build time; a model update after it still keeps the cable)
- [x] TASKS.md: this row done; the Cable-lay lane line updated (0532b can start once 0531 has merged)

**Running beside it now (lead 5 Dec 23:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.378): **0502** `joint_show.py`, `prefs.py`, `ui_settings.py`, `core/joint_arrows.py`
- **0531** (full run, 23:40): `paths.py`, `paths_sea.py`, `kinds.py`, `props.py`, `ui_paths.py`, `ops_paths_sea.py`,
  `core/catenary.py`, `core/sea_types.py`, `ui_sea.py` – **`paths.py` waits for it**
- **0536a** (from 23:11): new `core/units.py`; one-line `_mm()` changes in `flex.py` (~l. 1896 + its import line),
  `spool.py`, `tracks.py`, `paths.py` and others – different lines from yours
- **0527** (full run): its brief names `joints.py`, but its branch (23:00) does not change it – re-check
- green / finishing: **0523**, **0515**, **0514**, **0528**, **0480c**, **0526**, **0507** – none in your files (23:5x)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, branch `claude/blissful-hawking-p4vtgz`, 6 Dec 2026.

**What changed:**
- **Build's pass (`flex.read_steps`)** hides only what Blender works out again at a frame change: objects with keys,
  drivers (on the object, its data or shape keys), constraints or modifiers, and everything riding on one
  (`flex._frame_work`). Plain parts standing still are no longer hidden and shown again. The put-back (`_back` /
  `_again`) uses ONE name → object map made at that moment (`flex._objects_by_name`) instead of
  `bpy.data.objects.get` per object; an object deleted meanwhile is not in the map and is skipped (0192), one made
  again under the same name is left alone.
- **`joints._batch(scene, objs=)`**: when the chains of the touched parts stand in their CAD pose (0488's
  `chain_reason`, no animation keys, Blender's places up to date), nothing is posed and the batch ends with ONE scene
  update (before: the whole model into its CAD pose and back, two updates plus what that sets). Every part met later
  in the batch (`create`, `world_of`, `_place`, a nested `cad_pose`) is checked the same way when first met; one whose
  chain is not in its CAD pose turns the batch into the whole-model pose there (an update first, as between two
  separate edits). Inside, `world_of` gives Blender's own place (`logic.world`, right also for a part disabled in
  viewports). `objs=None` = as before; `BATCH_STATS` says what each batch did.
- **Callers:** `tracks.py` – the wheels' joints (`_setup`), the speed joint, the test set-ups, and the wheels'
  couplings in one batch (`couple`: one update for all wheels instead of one per wheel); `spool.py` – the test set-up.
  **`paths.py` left out:** 0531 had not merged (it changes `paths.py`); 0532b passes the objects there (`draw_cable`
  still does 7 whole-scene updates – ~10 s of its 19.5 s beside the 25k ship).
- Tests: `tests/test_joint_batch_chain.py` (new: a stack of joints + a coupling in one chain batch = the forced whole
  way, one update; a part met later on a moved chain turns the batch whole at the right moment; a mechanism link takes
  the whole pose; the tracks and spool test set-ups the same both ways), `tests/test_read_places.py` (a still part is
  never hidden, a rider of a keyed object is; places the same to the bit), `tests/test_rebake_objects_gone.py` (the
  stand-in moves with the clock as the sea does; new: a still object is left shown and one made again under a deleted
  one's name is left alone; the frame-work rule).

**Tested and measured** (4-core web machine, bpy module, `tasks/0532/run_big.py` with the study's lay line, before =
`main` at 6ffb945, after = this branch; updates counted by wrapping `joints._update`):

| Project | Build (251 frames) | 2 tracks (set-up) | whole-scene updates in the set-up | draw route |
| --- | --- | --- | --- | --- |
| lay line beside test_crane_a (185 parts) | 0.59 / 0.47 → 0.58 / 0.62 s | 0.39 / 0.35 → 0.28 / 0.28 s | 20 → 12 | 1.1 → 1.1 s |
| beside 0315's stress model (11,719 objects) | 22.2 → 11.7 s (10.1 s in a second run on the saved project) | 12.9 → 4.6 s | 20 → 12 (tracks 12 → 4) | 10.3 → 9.6–11.0 s |
| beside 0465's 25k ship (25,090 parts) | 86.3 → 36.4 s | 29.5 → 8.7 s | 20 → 12 (tracks 12 → 4) | 25.2 → 19.5 s |

- What is left of Build beside the stress model: 8.0 s is the 252 frame changes (31 ms each, ~90 objects updated a
  frame – Blender's own cost of a frame in that project; hiding more does not lower it) and 2.5 s Build's own work in
  `animation._bake` (not this task's file). Aim ≤ 10 s: 10.1–11.7 s, so just above.
- **The places read are identical** (bit for bit, max difference 0.0) with the old hiding rule and the new one: the
  stress lay line (6 objects × 251 frames) and the demo "Vessel in a wind park" (8 objects × 1,489 frames).
- **0159's demo pass not slower:** the made demo (small), its Build's pass 6.3 / 6.7 s with the old rule, 6.8 / 6.6 s
  with the new (noise; Build 9.4–9.8 s both).
- Local tests (all green): joints (`test_joint_batch*`, `test_joint_own_chain`, `test_joint_drag`,
  `test_stacked_joints`, `test_joint_table`, `test_joint_show_lookups`), tracks (`test_tracks*`), spool
  (`test_spool`, `test_spool_model`), `test_read_places`, `test_rebake_objects_gone`, `test_cable_speed`,
  `test_model_update_cables`, `test_update_keeps_objects`, `test_camera_rebake_steps`, `test_cable_renames`,
  `test_paths_swivel` – 213 tests.
- No PC-check line: the Stress project is shared by the later Stress lines (clash check, save, model update), and a
  second model in it would change what they measure; a line of its own needs the lay-line test model that 0532b makes
  (`tools/make_test_lay.py`) – add "cable-lay line beside a big model: Build s" there.
- Runs: a lane run (47583945362, green, 41 min) and one `[full run]` (47587667793, green, 85 min – most of it waiting for
  runners), then after the claim (0.2.386) a full run (47622506886, green, 38 min – `main` had brought shared core
  files, so no catch-up) and the docs run on `main` (47627221230) that published 0.2.386. No red run. Most of the time
  went waiting for the version claim (~4 h behind 0523, 0480c, 0531, 0514, 0536a, 0527).

**Owner's check:** on your PC, import the 100k ship (or your biggest model) and a cable line beside it (tracks on a
cable), Build: note the Build time; then a model update of the cable line – the cable, its tracks and their joints
must still be there and run as before.

**Open points / follow-up tasks:**
- 0532b: pass the touched objects to the `joints._batch` calls in `paths.py` (`draw_cable` and the cable set-up, ~l.
  501, 588, 688, 703, 3813, 5020) – 7 whole-scene updates per drawn cable today; and the Stress line with the lay line.
- Other `_batch` callers (`demo.py`, `doublearm.py`, `sheet.py`, `paths_swivel.py`, `vessel_work.py`,
  `joints.rebuild_from_specs`) stay on the whole pose (as the brief says).
- Build's own 2.5 s in `animation._bake` beside the stress model (animation lane).
