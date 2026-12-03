# 0487 – CI flakes: the weldment / decals fast update, the render-stop timing, the material picker's "Mine" picture

**Who:** worker · **Status:** waits – **after 0385 has merged** (same Quality & delivery lane) and **after 0345 has
merged** (it changes `decals.py` and the model update the first flake tests); then can start · **Branch:**
`task/0487-ci-flakes`
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "the CI flakes task now"; three flakes seen in a dozen tasks' runs) · **Model:** Opus · effort Medium
**Area:** `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py` (after 0467
has merged); app code only if a flake is a real fault: `blender/decals.py` / `reimport.py` (after 0345),
`blender/ui_material_picker.py` / `material_pictures.py` (only after 0287 **and** 0360 have merged – else report it).
**Not:** `tools/ci_*.py` beyond the one timing value in point 2's control; any other test.

## Why

Every flake costs a re-run of failed jobs and, on the merge path, holds the version claim while other tasks wait. Three
keep coming back:
1. `test_update_reuse.py::test_fast_update_is_the_full_update[weldment]` – decal count / polygons **4 vs 2**, passes
   alone locally (0451 run 47149234902; also 0295, 0357, 0371, 0413, 0425, 0426, 0432, 0445, 0464's trains, 0470).
   Its twin `[decals]` once (0367).
2. The real-app control `renderstop` (task 0444): Blender's own render must stop within 3 s of a real Esc – **3.31 s,
   3.86 s, 0.3–0.5 s over** on busy runners (0401, 0409, 0447, 0461, 0464).
3. `ui_test_material_picker.py` "it is listed under Mine with its picture" – picture empty right after the background
   render (0451 run 46901635384).

## Do

1. **Flake 1 – find the cause, don't loosen the test.** Run the case many times (`pytest -x --count` or a loop, with
   and without the other tests of its group, in GitHub's group order – `tools/ci_times.json`). 4 vs 2 is likely an
   order or a leftover (a decal object or mesh from an earlier test, a name `.001`, an unordered set). Fix the cause in
   the test's set-up, or – if the fast update really keeps two extra decals – in the app (after 0345), with a test that
   fails on the old code.
2. **Flake 2:** measure what the 3 s holds on a busy runner (the time from the X event to the stop, split into the
   event's arrival and Blender's own render stop). If the app is fine and only the runner is slow, measure against the
   runner (e.g. a calibration step's time) or move the bound to what a user feels (owner: "a picture can be stopped"),
   with the reason in the test. Never a bare bigger number.
3. **Flake 3:** wait for the picture by the picker's own "ready" signal (or a bounded poll), not a fixed sleep; if the
   picker shows an empty picture to a user too, that is an app fault – report it (0287 / 0360 own that file now).
4. Prove it: each fixed case passes **50 times in a row** locally and in one GitHub `[full run]` (name the run).

## Done when

- [ ] Each flake: cause named; fixed in the test or the app, or reported with numbers if the fix belongs to a busy file
- [ ] 50 × green locally per case; **one `[full run]`** green; version claim (`--no-version` if only tests and tools
      changed); merged (CLAUDE.md section 2); report with the runs
- [ ] TASKS.md: this row done; the "moving the user-test driver to `tools/`" task named as next in the lane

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
