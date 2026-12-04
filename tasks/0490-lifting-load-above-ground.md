# 0490 – Lifting L-F1: the hung load stays above the ground, messages next to the button (B7 rows 1–4, 7, 8, 10–12, 20)

**Who:** worker · **Status:** open – can start (0479 G1 merged 0.2.342) · **Branch:** `task/0490-lifting-load-above-ground`
**Started by:** lead, 4 Dec 2026 03:0x (0483 = AI user tests B7, fix group L-F1; worst row: the tester "would not sign"
the plan) · **Model:** Opus · effort Medium (the rigging height and the ground / surface test)
**Area:** `blender/lifting.py` (`above_load` ~1168), `blender/lifting_rig.py` (`hang` ~378, `set_down` ~416),
`blender/lifting_path.py` (the set-down marker), `blender/lifting_zones.py` (only a red row on the plan sheet for a load
under the ground / set down in the air – the sheet's other words are L-F2's, after this task), `ops_lifting.py`,
`ops_lifting_rig.py`, `ops_lifting_make.py`, `ui_lifting.py`, `ui_lifting_make.py`, `props.py` (`data_box`'s
description only, additively), `core/lifting_hang.py` only if needed; tests; one PC-check line.
**Not:** the other `core/lifting_*.py` files (0479's, merged – read them), `lifting_plan.py` (L-F2), `tour.py` (0304),
G2's gear window / node canvas (briefed later, after 0478's picks).

## Why

B7 (0483): **"Above the load" and then "Hang on the hook" left the pump skid hanging ~0.3 m in the ground** – the view,
the render and the PDF's side view all show it, with no warning; once hung, Above the load measures from the hanging
load, so the hook only goes up; **Set down** left a 12 t container floating 27 m up. Cause (code read): `above_load` =
the load's CoG xy, `load_top + clearance` – no rigging height, measured where the load is now; `hang` / `set_down` have
no ground check. Next: Hang with too-short legs does nothing without a visible word (the message is drawn at the top of
8 Lifting plan, out of sight), and the panel grows under the mouse, so a click landed on Propose again and wiped the
tester's check.

## Read first

`tasks/0483-ai-user-tests-b7.md` section 2 rows 1, 2, 3, 4, 7, 8, 10, 11, 12, 20 (each has the repeat case, cause and
file) and pictures `tasks/0483/r1_*`; section 3 "What worked" (capacities, leg forces, shackle %, ground pressure – must
stay right); 0479's report (the set as a graph, `lifting_hang`); 0424's report (the tour lift).

## Do

1. **Row 1:** Above the load = the load's **resting** top + the rigging's height (legs, shackles, master link) +
   clearance, measured from where the load rests, not from where it hangs. `hang` and `set_down` check the load's
   lowest point against the ground and the surfaces under it: refuse in plain words, or warn in the panel and as a red
   row on the plan sheet. Set down puts the load on the surface under it (or says why not).
2. **Row 2:** Hang with legs too short for the lift points' spread says so next to the button; Hang before the hook is
   over the load does not jump the load to the hook – it says "move the hook over the load first" (or does that move,
   your choice – say which).
3. **Row 3:** every Lifting message shows next to the button that caused it (on a row that is always there, so the
   panel stays still); Propose again asks before it throws away a check's results; "How it works" lists Hook before
   Rigging.
4. **Row 4:** a drawn marker where the load goes down (set-down point).
5. **Words – rows 7, 8, 10, 11, 12, 20:** the SAMPLE line names the crane it is about; "Chain 4-leg, 5.3 t per leg";
   Make a crane's name follows Start from, a new crane is reeved, tooltips name the selected crane; no cut-off texts and
   one rounding for crane use; the `data_box` tooltip says "in the finished video"; Estimate with Contingency 1.00 gets
   a hint.
6. **Tests:** above_load / hang / set_down on the lifting sample, the 20 ft container and a load on a raised surface
   (load's lowest point ≥ the surface; refused / warned below); the messages land in the panel row. **A PC-check line**
   (additively in `pccheck/`): "Lifting sample: the hung load is above the ground".
7. Guide: the Lifting chapter's Above the load / Hang / Set down lines, the PC-check line, the function list's
   `changed=`.

## Done when

- [ ] Rows 1–4, 7, 8, 10–12, 20 fixed or reported with the reason; capacities and forces unchanged (0483 section 3)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (the lifting sample: Above the load → Hang on the
      hook → the skid hangs above the ground in the view and in the plan PDF's side view)
- [ ] TASKS.md: this row done; L-F2 (plan sheet words: 0483 rows 6, 9 – `lifting_zones.py`, `lifting_plan.py`,
      `core/lifting_zones.py`) named as next in the Lifting lane

**Running beside it now (lead 4 Dec 03:0x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.343): **0482** `blender/ui.py` (the 1 Import and 2 Structure headers), `ui_motion.py` (the
  "Explodes:" line), `house_import.py`, new `blender/panel_cache.py`, `pccheck/stress.py`
- green, the claim queue in this order: **0385** `.github/workflows/assets-release.yml` · **0350b** `blender/build.py`,
  `logic.py`, `materials.py`, `rule_sets.py`, `handlers.py`, `gcode.py` · **0362** `blender/animation.py` (2 lines),
  `assets_scene.py`, `cameras.py`, `lock.py`, `ops_people.py`, `ops_surroundings.py`, `people.py`, `person_rig.py`,
  `props_place.py`, `props_scale.py`, `surroundings.py`, `core/surroundings.py`, `pccheck/assets_test_pack.py` ·
  **0304** `blender/lesson.py`, `lessons/`, `ops_learning.py`, `tour.py`, `ui_lesson.py`, `ui_tour.py`,
  `hub_progress.py`, `tools/ci_real_app.py`, `tools/ui_test_lesson_basics.py`
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py` (the sea part), `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py`
  (the sea rows), `ui_vessel_motion.py`, `blender/locations.py`, `form_window.py`, `tools/sea_types_pictures.py`,
  `ui_test_sea.py`
- briefed, waiting: **0360** (after 0287 and 0350b) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json` · **0487** (after 0385) `tests/test_update_reuse.py`, `decals.py`,
  `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py`
- this wave (lead 4 Dec): **0488** `blender/joints.py` (+ `build.py` `ensure_bases` and `logic.py`'s tree cache –
  both after 0350b has merged) · **0489** `core/spool.py` · **0490** `blender/lifting.py`, `lifting_rig.py`,
  `lifting_path.py`, `lifting_zones.py` (the plan sheet's red row only), `ops_lifting.py`, `ops_lifting_rig.py`,
  `ops_lifting_make.py`, `ui_lifting.py`, `ui_lifting_make.py`, `core/lifting_hang.py` (only if needed) · **0491**
  `blender/paths.py`, `paths_sea.py`, `core/catenary.py` · **0492** `blender/spool.py`, `ui_spool.py`, `props.py`
  (`FRSpool` only) · **0493** `blender/rebake.py`, `animation.py` (after 0362 has merged) · **0494**
  `blender/project_lock.py`, `project_name.py` · **0495** `blender/cylinders.py`, `ops_cylinders.py`, `ui_motion.py`
  (the Cylinders sub-panel only; after 0482 has merged) · **0496** `blender/updates.py`, `ui_settings.py`,
  `ops_locations.py`, `first_setup.py`, `welcome.py` · **0497** `blender/lock.py` (after 0362 has merged),
  `context_menu.py`, `ui_topbar.py`, `ops_tour.py` (the tester entry's label only), `ui_tour.py` (the stops panel's
  `poll` only; after 0304 has merged)
- findings only, no shared file: studies **0480**, **0481** (done, pages wait for the owner's picks); **0483–0486**
  done. Lifting G2 (0458) is briefed after 0478's picks and after 0490.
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
