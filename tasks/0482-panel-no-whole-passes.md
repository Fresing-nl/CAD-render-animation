# 0482 – Big models T3: the side panel without whole-model passes

**Who:** worker · **Status:** open – can start · **Branch:** `task/0482-panel-no-whole-passes`
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "T3 now"; 0468's ranked fix 3, rows 9–11) · **Model:** Sonnet ·
effort Medium (as 0468 proposed; one step up if the tree-generation key gets tricky)
**Area:** `blender/ui.py` (the 1 Import header ~253 / ~285 `build.model_roots` and the 2 Structure header's part count
only), `blender/ui_motion.py` (the 4 Motion > Poses "Explodes:" line ~745 only), `blender/ui_top.py` (~53
`hidden_in_use`), `blender/workspaces.py` (`hidden_in_use` ~411), `blender/house_import.py` (`root` / `has_house`), new
`blender/panel_cache.py`, their tests; one PC-check Stress line.
**Not:** `build.py` (0345, then 0350b – call `model_roots` as it is, cache its answer in `panel_cache.py`), `logic.py` and
`handlers.py` (0350b – use `logic.cached_tree` as it is), `ops_motion.py`, the sea rows of `ui.py` (0402), `hover.py`
(T4, merged), the exploded views (0480's study – its build comes later).

## Why

Owner 1 Dec: on big models an action touches only the parts it affects or that are close by (0468). 0468 measured that
**every side-panel redraw** walks the whole model: a fresh part tree for the "Explodes:" line (row 9: 0.73 s at 100k),
a count of every part for the 2 Structure header (row 10: 0.24 s), and passes over every scene object for the model
roots and the house root (row 11: 0.13 s each). Together ~0.6–1.2 s per redraw on the 100k ship – the panel redraws
while you hover. Target: ~0 at 100k.

## Read first

`tasks/0468-study-big-model-actions.md` rows 9–11 (~163) and "Ranked fix list" row 3; T1's and T4's reports
(`tasks/0469-*.md`, `tasks/0475-*.md`) for how they keyed their caches; `logic.cached_tree` / `drop_tree_cache` (~338).

## Do

1. **Measure first** on today's `main` (0469, 0474, 0475 changed things since 0468): one side-panel redraw with a part
   selected and the panels open, on the stress model and on 0465's ship (`tasks/0465/ship_scene.py` on branch
   `claude/study-whole-ship-cad-hwl39x`, 25k or 100k). Profile per row; a row already gone → say so and skip it.
2. **Row 9:** the "Explodes:" line uses `logic.cached_tree(scene)` (the click handler's tree) instead of a new `Tree()`.
3. **Row 10:** the part count is kept with the tree (keyed on the tree's generation / the scene's object count) in
   `panel_cache.py`; a change of parts gives a new count at the next redraw, never a stale one.
4. **Row 11:** model roots, `hidden_in_use` and the house root kept per file state (key: file load, object add / remove,
   undo) in `panel_cache.py`; dropped on load / undo / import / model update.
5. **Tests:** each cached value equals the uncached one after add / remove / rename / undo / model update / load; a
   redraw on a 25k scene makes no whole-scene pass (count `bpy.data.objects` iterations or time it).
6. **PC check:** a Stress line "side panel redraw, part selected: ms" (additively in `pccheck/`).

## Done when

- [ ] Rows 9–11 fixed or reported as already gone; before / after numbers per row (stress + ship), named machine
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (the 100k ship: hover over the side panel with a part
      selected – no lag)
- [ ] TASKS.md: this row done; 0468 T6 named as next in the Big models list (after T2)

**Running beside it now (lead 3 Dec 23:4x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.340): **0467** `blender/ops_render_view.py`, `render_view_settings.py`, `form_window.py`,
  `ops_main.py`, `tour.py`, `core/view_render.py`, `tools/ci_real_app.py`, `ui_test_render_stop.py`,
  `ui_test_render_view_window.py`
- green, claims next: **0345** `blender/build.py`, `reimport.py`, `decals.py`, `lifting.py`, `lifting_rig.py`,
  `place.py`, `weld_cad.py`, `tools/update_timing.py` · then **0385** `.github/workflows/assets-release.yml`
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py`, `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py` (the sea rows),
  `ui_vessel_motion.py`, `blender/locations.py`, `tools/sea_types_pictures.py`, `ui_test_sea.py`
- running: **0479** new `core/lifting_gear.py`, `lifting_hang.py`, `lifting_hoist.py`, `lifting_library.py`,
  `lifting_set.py`, `lifting_shapes.py`, `lifting_snap.py` · studies **0480**, **0481** (findings only, no shared file)
- briefed, waiting: **0360** (after 0287 and 0350b) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json`
- this wave: **0350b** `blender/build.py` (after 0345), `logic.py`, `materials.py` (the LOOK_VERSION < 4 branch only),
  `rule_sets.py`, `handlers.py` (`_upgrade_steps`), `gcode.py` (`upgrade_runup`) · **0482** `blender/ui.py` (the 1 Import
  and 2 Structure headers only), `ui_motion.py` (the "Explodes:" line only), `ui_top.py`, `workspaces.py`,
  `house_import.py`, new `blender/panel_cache.py` · **0362** `blender/props_scale.py`, `people.py`, `person_rig.py`,
  `surroundings.py` (after 0402 has merged; its props / materials parts only) · **0304** `blender/lessons/`,
  `lesson.py`, `ui_tour.py`, `hub_progress.py`, `tour.py` (after 0467 has merged; additively) · **0487** (after 0385)
  `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py` (after 0467) ·
  **0483–0486** findings only, no shared file
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
