# 0494 – Shared projects: plain messages when a project is in use (B9 rows 3, 4, 28)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0494-share-messages`
**Started by:** lead, 4 Dec 2026 03:0x (0485 = AI user tests B9, fix group F2) · **Model:** Sonnet · effort Medium
**Area:** `blender/project_lock.py` (`_say` ~202, `_guard` ~238, its save handlers), `blender/project_name.py`
(the Save As folder field), their tests.
**Not:** `blender/compat.py` (B9 F3 – the newer-project copy waits for the owner's pick P5), `backups.py`,
`handlers.py` (0350b).

## Why

B9 (0485): on a shared folder the in-use lock held every time and Eva's file was never overwritten – but the words are
the problem. Saving over a file someone has open shows the app's note **and** Blender's raw "Cannot open file …
`.blend@` for writing: Is a directory" plus a second window (row 3: `_guard` makes an empty folder `<file>@` so
Blender's write fails); the red "In use by you … not saved: use Save As…" line stays after a later good save (row 4:
`_say` sets `last_message`, nothing clears it); Save As's folder button showed the old folder until a second try
(row 28, suspected redraw).

## Read first

`tasks/0485-ai-user-tests-b9.md` section 2 rows 3, 4, 28 and pictures `tasks/0485/i2_save_over_is_a_directory.png`,
`i2_stale_not_saved_line.png`; section 3 (the lock and the backup offer work – must stay so); 0053's and 0394's reports
(the lock, `.inuse` at quit).

## Do

1. **Row 3:** refuse the save before Blender writes (in `save_pre`), or swallow Blender's report when `_guard` caused
   it – only the app's "Not saved: someone has this project open …" shows, no second window. The other PC's file stays
   untouched (test it as 0485 did: two app homes, one share folder).
2. **Row 4:** a good save while the lock is ours clears the red line (or says "Saved").
3. **Row 28:** the Save As folder field shows the folder just chosen (redraw the field).
4. **Tests:** two "PCs" on one folder – save over, Save As same name, the other quits then Ctrl+S; the lock never lets
   a file be overwritten.
5. Guide: the share / "in use" lines if a message changes.

## Done when

- [ ] Rows 3, 4, 28 fixed; the lock still holds every time (test)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (two PCs on one share: open the same project, Save
      As the same name on the second – one plain message, no "Is a directory")
- [ ] TASKS.md: this row done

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
