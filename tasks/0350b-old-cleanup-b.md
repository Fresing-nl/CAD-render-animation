# 0350b – Old-project cleanup, round b: Import + Looks (and the spindle run-up step)

**Who:** worker · **Status:** running (branch `claude/friendly-goodall-shhp05`); **`build.py` only after 0345 has merged** (update your branch to `main`
first) · **Branch:** `task/0350b-old-cleanup-b`
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "brief it now" – a must before the baseline; rows from 0416 (c)
and 0350a's open points) · **Model:** Opus · effort Medium (removal touches load paths – read before cutting)
**Area:** the load-time upgrade code of the Import and Looks lanes only: `blender/build.py` (`ensure_bases` ~82,
`repair_uids` ~653), `blender/logic.py` (`upgrade_looks` ~225), `blender/materials.py` (only the `LOOK_VERSION` < 4
branch – the stamp stays for current looks), `blender/rule_sets.py` (`on_load` ~283: its < 0.2.13 / < 0.2.8 branches),
`blender/gcode.py` (`upgrade_runup` ~531 / `fr_runup_v`, task 0433), the matching rows of `handlers.py` `_upgrade_steps`
(~149: "spindle run-up", "matrices", "part IDs", "looks", "rule set"), the tests that build or open such old projects.
**Not:** any other load step ("paint faces" stays – it is 0340's current import, say in the report what it does), the
compat kit (`core/compat.py`, `blender/compat.py`), Sea / Lifting / Flex rows (0350c–e), new saved data.

## Why

Full backward compatibility starts at the **baseline** (CLAUDE.md section 6; 0416). Before it an older project only
has to open without a crash or say "re-import"; code that upgrades pre-baseline projects (kind (c) in 0352's list) is
removed lane by lane so the baseline starts clean. 0350a did five lanes (0.2.310). This is round b – **a must before
the baseline** (0416 (b)). It must also land **before 0360** opens `materials.py` again.

## Read first

`tasks/0416-baseline-readiness.md` "(c) The 0350 rounds" (the 0350b row: functions, old ranges, the tests to rewrite or
drop), `tasks/0352-compatibility-kit.md` list (i), `tasks/0350a-old-cleanup-a.md` (how round a did it, its "Open
points"), CLAUDE.md section 6 ("Old projects – the baseline", "Keep saved data small").

## Do

1. **Per row:** confirm by reading the code that it is kind (c) (upgrades a pre-baseline project only); remove it and its
   `_upgrade_steps` row. A function also used outside load (e.g. `ensure_bases` – 0468 T2 plans to call it once per
   joint): keep the function, remove only the load-time call and the old-version branch. A row that turns out not to be
   (c): keep it and say why.
2. **`gcode.upgrade_runup`** (0350a open point: 0433 added a load-time upgrade before the baseline): remove the
   load-time step; a project without the run-up value reads it as 0 s (no upgrade, a default).
3. **Old-project tests** (`test_same_step_twice.py`, `test_looks_fixes.py`, `test_materials_look.py`,
   `test_material_picker*.py`, `test_finishes_independent.py`, `test_machining_fixes.py`, the run-up test): drop only
   their old-project cases; add one test that an old project (from `tests/data/compat/`'s maker or a hand-made pre-0.2.44
   file) **opens without an error** and looks like a new import would.
4. **Load time:** measure `_on_load` before / after on the demo and the stress scene (as 0350a, best of 3).
5. CHANGELOG draft line in plain words: what an old project loses (nothing that is not rebuilt).

## Done when

- [ ] Every row removed or kept with a reason; no new load-time message
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with the load-time numbers and an **"Owner's check"** line (open an older project of
      his: it opens; nothing he sees changed)
- [ ] TASKS.md: this row done, the 0350 row's next round (0350c, Sea – after 0402) named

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
