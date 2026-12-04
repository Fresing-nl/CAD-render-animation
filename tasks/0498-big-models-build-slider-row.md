# 0498 – Big models T6: Build, the lead slider and a Structure row click touch only the parts they affect (0468 T6)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0498-big-models-build-slider-row`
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
