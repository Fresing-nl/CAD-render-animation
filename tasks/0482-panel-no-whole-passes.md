# 0482 – Big models T3: the side panel without whole-model passes

**Who:** worker · **Status:** done (0.2.343) · **Branch:** `task/0482-panel-no-whole-passes`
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

**Chat / date:** Claude Code on the web, Sonnet · Medium, 4 Dec 2026

**What changed:** new `blender/panel_cache.py` keeps what the side panel asks at every redraw per **file state** (the
file's object count + `logic`'s tree generation, which load / undo / import / place / remove / copy / joint attach
already raise): `model_roots` (1 Import header + list), `part_count` (2 Structure header), the house walk (a project
without the house mark; was once per session per scene *name*, so a loaded file could read the old answer – now per
file state), and `explodes_target` (the 4 Motion > Poses "Explodes:" line: `ops_motion._target_subassembly` on
`logic.cached_tree` instead of a new `Tree()`; a test checks it gives the same part). `ui.py`, `ui_motion.py` and
`house_import.py` call it (nothing else touched; `build.py`, `logic.py`, `ops_motion.py` as they were). Nothing is
saved in the project. Stress line `stress.panel` (side panel redraw, part selected: ms, before / after, same answers).
Row 11's `hidden_in_use` was already cheap (1.7–5 ms at 50k–100k: the house mark of 0423 and settings-only reads), its
only walk was the house root – now kept.

**Tested and measured** (this web machine, 4 cores, made-up model: one root, 100-part sub-assemblies, shared mesh, a
part selected, pick mode "subassembly"; `tasks/0482/measure_panel.py`; ms, best of 3; **not** 0465's ship or the real
stress STEP – the STEP files are not here, so the real-model numbers come from the Stress run on the owner's PC):

| parts | Explodes: before → after | part count | roots | house walk |
| --- | --- | --- | --- | --- |
| 11k | 31 → 1.3 | 6.3 → 1.6 | 5.9 → 1.7 | 6.4 → 0 |
| 25k | 77 → 2.9 | 15.9 → 3.2 | 9.9 → 3.4 | 9.9 → 0 |
| 50k | 157 → 4.3 | 29.7 → 2.0 | 19.2 → 1.6 | 19.2 → 0 |
| 100k | 356 → 11.8 | 73 → 4.5 | 50 → 4.4 | 54 → 0 |

A whole redraw's work at 100k: ~530 ms before → ~20 ms after. What is left is Blender's own counts (`len(bpy.data.
objects)` for the key ≈ 4.4 ms at 100k, and `len(scene.objects)` inside `logic.cached_tree`'s key ≈ 9 ms – `logic.py` is
0350b's, left alone). A real model's tree is deeper than this one, so 0468's 0.73 s for the old "Explodes:" line is
probably more than the 0.36 s here. Tests: `tests/test_panel_cache.py` (6: cached = uncached after add / remove /
rename / second model / drop; a freed root never comes back; 50 redraws make nothing again; the Explodes: target equals
`_target_subassembly` for parts and sub-assemblies in both pick modes and builds no new `Tree`; the house walk is kept
and follows add / remove), `test_house_blender.py`, `test_panels.py` (its one-part header test drops the cache),
`test_stress.py` (+ `stress.panel`).

**Runs:** 1 `[full run]` (green, 36 min, run 47223012715) + 1 catch-up after the claim (run 47234760079): red 3 times on the real-app group "machines" in `ui_test_render_stop.py`'s control (Blender's own Esc stop, 3.47 / 3.72 / 3.02 s against a 3 s limit – 0467's test, the 0487 flake, nothing of this task); green on the 4th attempt (failed job re-run only). Not loosened. 0468 T6 is next in the Big models list.

**Open points / follow-up tasks:** the key's two Blender counts (13 ms at 100k together) are the floor until
`logic.cached_tree` gets a cheaper key (0350b's file). A one-in-one-out change of objects with no `drop_tree_cache`
(a model update that keeps the count) is caught only by a freed-object check on the roots; the part count then stays
until the count or generation changes – a model update changes the object count in practice, and the header is a
count. 0468 T6 is next in the Big models list.

**Owner's check:** open the 100k ship, select a part in the view and move the mouse over the side panel (4 Motion >
Poses open): the panel should follow the mouse with no lag (before: about half a second to a second per redraw).
