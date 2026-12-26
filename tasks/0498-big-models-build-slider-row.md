# 0498 – Big models T6: Build, the lead slider and a Structure row click touch only the parts they affect (0468 T6)

**Who:** worker · **Status:** running · **Branch:** `claude/amazing-thompson-1rcbq5`
**Started by:** lead, 4 Dec 2026 15:4x (0468's T6; Big models lane after T2 0488) · **Model:** Opus · effort Medium
**Area:** `blender/animation.py` (`clear_keys` ~1106 and Build's save / restore of visibility, `_shared_visibility`
~302), `blender/lead_motions.py` (`apply` ~142, `follow` ~207, `_moved` ~288, `status` ~296), `blender/tree.py`
(`row_objects` ~134, `select_objects` ~227, `on_index_changed` ~248), new test file(s), `pccheck/stress.py`
additively (one line per action, if it has a place).
**Not:** `joints.py`, `handlers.py`, `logic.py` (0488a – call `logic.cached_tree` and `joints.cad_pose` as they are),
`cylinders.py`, `copy.py`, `place.py`, `linkages.py` (0488a), `rebake.py`, `spool.py` (0492, then 0501), `tour.py`
(0499), `ui.py` / `ui_motion.py` (free since 0482 merged – only a moved line, additively).

## Why

0468 measured on the invented test ship (25k / 50k / 100k parts): **a joint step + Build animation (76 frames) 2.8 /
5.7 / 12.1 s** – Build's clear / save of visibility walks every object (`clear_keys` loops `scene.objects`); **a lead
motion – new, the joint as a row, slider to 50 % – 0.17 / 0.31 / 0.62 s**; **a click on a Structure row 0.13 / 0.25 /
0.53 s**. All three grow with the whole model and were not profiled (0468 open point). The owner's rule (1 Dec): an
action touches only the parts it affects or that are near. T2 (0488, 0.2.350) made a joint pose only its own chain; T3
(0482, 0.2.343) took the whole-model passes out of the side panel. This task does the same for Build, the slider and
the row click – the everyday steps of animating a big machine.

## Read first

`tasks/0468-study-big-model-actions.md` (the everyday-actions table, ranked fix 7, T6, open points);
`tasks/0488-joint-own-chain.md` (how `cad_pose(scene, objs=…)` + `chain_reason` limit the work, its tests and
numbers); `tasks/0482-panel-no-whole-passes.md` (`logic.cached_tree`, the part count, `panel_cache.py`); 0465's
generator `tasks/0465/ship_scene.py` on branch `claude/study-whole-ship-cad-hwl39x` and 0468's driver
`tasks/0468/everyday.py` on `task/0468-study-big-model-actions` (use them from a `git worktree`; never merge them).

## Do

1. **Profile first** (25k and 100k ship, the real app as 0468 did; `cProfile` + wall time): (a) a joint step + Build
   animation; (b) a lead motion: new, the joint as a row, slider to 50 %; (c) a click on a Structure row; (d) Stop
   animation (`clear_keys(forget=True)`). Put the top 10 lines per action in the report **before** changing code.
2. **Build:** clear / save / restore visibility and keys only on the objects Build tagged (a list of the tagged objects
   kept with the Build, or the animation's rows and their chains) – never a pass over every scene object; the
   orphan-action sweep stays cheap. An old project without that list falls back to today's pass once (CLAUDE.md 6: an
   additive field with a default; an old project opens and looks the same).
3. **Lead slider:** moving the slider updates only the joints in its rows; the "moved by" status comes from those
   joints, not from all parts; no whole-model `cad_pose`.
4. **Structure row click:** `row_objects` from the cached tree (0482), selection only on the row's parts. Blender's own
   deselect-all may be the floor – measure it and say what is left.
5. Every shortcut keyed so it cannot go stale (the tree's generation / object count, as 0482); a test per action
   proving the work does not grow with the parts it does not touch (count the objects visited, as 0488's tests do);
   the existing animation tests (edited keys kept – 0380, 0493's key prints) stay green.
6. Before / after at 25k and 100k in the report; a PC-check Stress line for Build if `pccheck/stress.py` has a place
   for it.

## Done when

- [ ] profiles in the report; Build, the slider and the row click limited; before / after at 25k and 100k
- [ ] an old project with a Build opens the same, and Stop animation still clears everything (test)
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (the 100k test ship: Build of one joint
      step, the slider, a Structure row click – times on his PC)
- [ ] TASKS.md: this row done; the Big models lane line says what is next

**Running beside it now (lead 4 Dec 15:4x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.354): **0490** `blender/lifting.py`, `lifting_path.py`, `lifting_rig.py`, `ops_lifting.py`,
  `ops_lifting_rig.py`, `ops_lifting_make.py`, `ui_lifting.py`, `ui_lifting_make.py`, `props.py` (its box text),
  `tools/ui_test_lifting.py`
- green, the claim queue in this order: **0385** `.github/workflows/assets-release.yml`, `tests/test_site.py`,
  `docs/ASSETS-RELEASE.md` · **0492** `blender/spool.py`, `props.py` (`FRSpool` only) · **0497** `blender/lock.py`,
  `ops_tour.py` (the tester entry's label), `ui_topbar.py`, `ui_tour.py` (the stops panel's `poll`)
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py` (the sea part), `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py`
  (the sea rows), `ui_vessel_motion.py`, `blender/locations.py`, `form_window.py`, `tools/sea_types_pictures.py`,
  `ui_test_sea.py`, `tools/ci_real_app.py`
- running (started 4 Dec afternoon): **0487** `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`,
  `tools/ui_test_render_stop.py`, `tools/ci_times.json`, `tools/ci_groups.py` (`PYTEST_GROUPS`); `decals.py` /
  `reimport.py` only for a real fault
- briefed, waiting: **0360** (after 0287) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json`
- this wave (lead 4 Dec 15:4x): **0498** `blender/animation.py`, `lead_motions.py`, `tree.py` · **0488a**
  `blender/cylinders.py`, `ops_cylinders.py`, `linkages.py`, `ops_linkages.py`, `place.py`, `copy.py`,
  `lifting_rig_out.py`, `setup_crane.py`, `ops_setup_crane.py`, `joints.py` (`remove`, `set_base` only), `handlers.py`,
  `logic.py` (`cached_tree`'s key only) · **0499** `blender/tour.py`, `hub_progress.py`, `ops_tour.py` (after 0497),
  `ops_toolbox.py`, `tools/tour_versions.py` · **0500** (after 0490) `blender/lifting_zones.py`, `lifting_plan.py`,
  `core/lifting_zones.py`, `ops_lifting_make.py` (the chart CSV window only) · **0501** (after 0492) `blender/spool.py`,
  `ui_spool.py`, `paths.py` (`_lay_down` only)
- after the owner's picks (briefs tonight, not yet on `main`): 0477a, 0476's builds (a row click – `tree.py` after
  0498), 0478 / G2, 0480's and 0481's builds, 0286's builds.
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `pccheck/stress.py`, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge
  time. `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 4 Dec 2026, branch `claude/amazing-thompson-1rcbq5`.

**What changed:**
- **Build keeps a record** of what it tagged (`animation.BUILT` on the scene: the keyed objects and cameras, their
  start places and visibility, their uids, the faded ones). **Stop** and **Build again** clear, put back and un-fade
  only those objects; the old whole-model pass (`free_moves`, `capture_pose`, `apply_free_moves`,
  `apply_visibility_data`, `fade.after_clear` over every object) runs only when the start shot has a pose or
  visibility, or when there is no record / it may be stale (an old project, an object added or removed, a key made
  outside Build: `_note` marks the record unsure). Its final `view_layer.update()` is skipped when Build follows at
  once (Build sets frame 1 itself). Built curves, graph helpers and `graph_cameras` use the record too.
- `free_moves`, the part tree and `by_uid` are read lazily in `_bake` (only when a step needs them).
- **Lead slider** (`FRLeadMotion.position`) and the **Structure row index** (`tree_index`) are `get=` / `set=`
  properties instead of `update=`: Blender re-evaluated the whole scene at every set of an `update=` property
  (measured with an empty callback: ~150 ms at 25k, ~0.7 s at 100k). Same values, same clamp, same callbacks.
- **Row click** uses `logic.cached_tree` (`tree.row_of`, `row_objects`).
- New Stress line `stress.build_again` (Build again + Stop, with the old way timed next to it); 15 tests in
  `tests/test_build_tagged_only.py` (Stop puts everything back, light = old way, old project without the record,
  record kept through save / open, a renamed part, keys edited by hand, a Build reads no whole model – counted,
  clear looks only at the tagged objects whatever the number of other parts, slider and row get / set).
- CLAUDE.md section 8: the `update=` / relations / selection floors.

**Tested and measured** (web machine, 4 cores, bpy module; 0468's invented ships: 24,913 and 101,782 objects; one
JOINT step + a HIDE step, 76 frames):

| | 25k before | 25k after | 100k before | 100k after |
| --- | --- | --- | --- | --- |
| Build | 3.6 s | 2.4 s | 14.4 s | 10.6 s |
| Build again | 5.9 s | 4.1 s | 24.4 s | 16.3 s |
| Stop animation | 2.8 s | 2.1 s | 12.8 s | 8.4 s |
| Lead slider, one step | 248 ms | 92 ms | 994 ms | 313 ms |
| Structure row click (10 parts) | 0.35 s | 0.27 s | 1.59 s | 1.12 s |

Profile before, 100k (line timings, Build again = Stop + Build): `scene.frame_set(1)` 7.2 s and Stop's
`view_layer.update()` 8.0 s (Blender's relation rebuild after actions were removed / assigned – the floor: any
relations change costs ~1.7 s at 25k, ~7–8 s at 100k); `joints.free_moves` 1.4 s per call (×2 in Build,
`capture_pose` again); `apply_free_moves` 1.5 s; `apply_visibility_data` 1.5 s; `logic.Tree` 0.57 s; `by_uid` 0.29 s;
helper passes over every object: `vessel_work.after_clear` 0.44, `people.after_clear` 0.36, `fade.after_clear` 0.21,
`_hide_graph_helpers` 0.22, `tc_person` 0.14 + 0.32, `gcode` 0.15 + 0.24, `sequence.end_preview` 0.14 s.
Lead slider: ~0.7 s of the 1.0 s was the scene re-evaluation of the `update=` property; the rest the joints' own
update. Row click: Blender's selection floor 0.17 s at 25k, ~0.85 s at 100k (plain Blender, any selection change);
our Python is 16 ms of the 1.1 s; the first click after a joint edit 0.55 s more (the tree is walked again – 0488a).
Tests: the new file and the touched areas' files locally (anim edits, keeps edits, user keys, same step twice, lead
motions, fade, sequence, fixes 0120, motion fixes, blender, phase2, people, vessel work, weather, tc_person, tree
cache, panel cache, tree maps, build speed, compat fields, stress – all green).

**Runs:** 5 full runs. 1: red – `test_weather_independent` found the new scene key `fr_anim_clean` on a scene never
built (fixed: the key only after a Build). 2: green (`[full run]`). Then the claim (waited ~3 h behind 0497, 0487,
0402, 0499, 0480a); 3: green after merging main as 0.2.362 – but main moved by task files, my push to main was refused
and my command freed the claim in the same line (my mistake), so 0360 took 0.2.362; renumbered to 0.2.364. 4: red –
`test_toolbox_forward` failed after `test_toolbox_blender` in one pytest group (a house result left on show; it failed
on `main` too – fixed in the test's helper). 5: green; main fast-forwarded (a docs run on main, release 0.2.364
published and offered).

**Open points / follow-up tasks:**
- **0476b** plans `update=` on ~30 list index lines: each such set re-evaluates the whole scene (~0.7 s at 100k) –
  use `get=` / `set=` as `tree_index` does now.
- The helper modules still pass over every object at Build / Stop (~2 s at 100k in Build, ~1.2 s in Stop):
  `people.items` / `after_clear`, `vessel_work.after_clear` (`stored_layout`, `thrusters`, `pose`), `tc_person`
  (`_hide_unused`, `operator()`), `gcode.prepare` / `after_clear` (air, coolant), `sequence.end_preview`,
  `people.keep_moved`, `_hide_graph_helpers` when there is no record. Outside this task's files: a follow-up (each
  module keeps its own short list).
- What is left is Blender's: the relation rebuild after Build / Stop (~7–8 s at 100k) and the selection floor.
- The first row click after a joint edit walks the tree again (0488a keeps it through a joint).
- A part moved by hand while an animation is built is put back by the light Stop like the old way did only for parts
  Build keyed; the old way also reset other parts' hand moves (a start shot with a pose still does).

**Owner's check:** open the 100k test ship (or your biggest model), build one joint step, press Stop, build again,
drag a lead slider, click a row in 2 Structure: Build again and Stop should be about a third faster than in the
version before, a slider step about three times faster; send the times.
