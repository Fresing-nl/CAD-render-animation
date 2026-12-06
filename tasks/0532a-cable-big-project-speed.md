# 0532a – Cable-lay L0: cables, reels and tracks fast in a big project

**Who:** worker · **Status:** open – can start (waits for nothing; `paths.py` callers only after 0531 has merged, see Do 3) · **Branch:** `task/0532a-cable-big-project-speed`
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

- [ ] Build of the lay line beside the stress model and the 25k ship measured before / after; the places read
      identical (0.001 mm); 0159's demo pass not slower; 0192's deleted-object case green
- [ ] `_batch` per chain for tracks, reels (and cables, if 0531 has merged); whole-scene updates per set-up counted
      before / after; every existing joints / tracks / spool / paths test green
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
      (on his PC: the 100k ship + a cable line – Build time; a model update after it still keeps the cable)
- [ ] TASKS.md: this row done; the Cable-lay lane line updated (0532b can start once 0531 has merged)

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

**Chat / date:**

**What changed:**

**Tested and measured:**

**Owner's check:**

**Open points / follow-up tasks:**
