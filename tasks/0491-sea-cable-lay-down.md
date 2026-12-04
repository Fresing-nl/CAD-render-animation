# 0491 – Sea cable: the lay-down after the let-go lays a bight, not a fold (0486 F5 + 0408's open point 2)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0491-sea-cable-lay-down`
**Started by:** lead, 4 Dec 2026 03:0x (0486's proposed fix task 3; the cable-lay line is the owner's main goal) ·
**Model:** Opus · effort High
**Area:** `blender/paths.py` (`_lay_down` ~2391, `_refresh_let_go` ~2683), `blender/paths_sea.py` if needed,
`core/catenary.py` (the PILED shape near / on the seabed), their tests.
**Not:** `core/spool.py` (0489), `blender/spool.py` / `props.py` `FRSpool` (0492), `rebake.py` / `animation.py` (0493 –
F6's false warning is theirs; do not change `_write_tight` / `_bake_steps` for it), the sea itself (0402: `core/sea.py`,
`surroundings.py`), vessel motion (`core/vessel_motion.py`).

## Why

0486 F5: in the Learn window's set "A cable on a moving part" (`test_moving.step`), from frame ~270 to the end the cable
on the seabed folds into a square hook – 79° over 50 mm, a bend radius of about 36 mm on a 120 mm cable, where the set
promises nothing under 10 × the diameter (1.2 m). 854 of 982 segments are shorter than 1 mm: points pile up on one
spot. Cause (code read): the let-go plans its lay-down once (`_lay_down`: a 9.33 m slide); afterwards the sheave it
still hangs from goes down to the seabed, the solve becomes PILED (more cable than depth + flat distance), and
`core/catenary`'s PILED shape hangs straight down, so with no height left the extra cable is drawn as points on one
spot. This may be 0408's open point 2 (the lay-line fold) in another form.

## Read first

`tasks/0486-cable-line-independent.md` row F5, "What worked" (the sea cable from calm to Bft 12 – must stay so), "Open
points"; scripts `tasks/0486/s10_*`, `s11_*`, `s12_*`, `s21_*` and picture `moving_end_fold.png`; 0408's report (open
point 2) and 0248's (the learning set's promise); `core/catenary.py`'s solve states.

## Do

1. **Reproduce** F5 with 0486's scripts (bend radius and segment lengths per frame, frames 230–289) and 0408's open
   point 2's case; say whether they share a cause.
2. **Fix:** a hang-off that reaches the seabed lays its extra length as a bight along the seabed (in the lay direction,
   or the way the cable already lies) no tighter than the cable's smallest bend radius (or 10 × d when none is set);
   no piled points; the change from hanging to lying is smooth over frames (no jump).
3. Keep 0486's "what worked": the sea cable at still / calm / rough / Bft 8 / 10 / 12 with vessel motion (hang moves ≤
   0.04 m a frame beyond the horn), Build 0.11–0.17 s, undo / redo, save / reopen, model update.
4. **Tests:** the learning set to its end – tightest bend ≥ the smallest bend radius, no segment under d / 4 on the
   seabed, no frame-to-frame jump over the seabed; a PILED case in `core/catenary` alone.
5. Guide: only if a message or a setting changes.

## Done when

- [ ] F5 fixed (numbers before / after: tightest bend, shortest segment, frames 230–289); 0408's open point 2 fixed or
      named with its cause; the sea-cable numbers of 0486's "What worked" unchanged (named machine)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (Learn… → "A cable on a moving part" → play to the
      end: the cable lies on the seabed in a smooth bight)
- [ ] TASKS.md: this row done; the Flex + Paths lane line updated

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
