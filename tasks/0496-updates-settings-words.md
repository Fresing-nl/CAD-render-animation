# 0496 – Updates, settings and first start: one question at a time, whole texts (B7 rows 16–19)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0496-updates-settings-words`
**Started by:** lead, 4 Dec 2026 03:0x (0483 = AI user tests B7, fix group U-F5) · **Model:** Sonnet · effort Medium
**Area:** `blender/updates.py` (the Check now tooltip), `blender/ui_settings.py`, `blender/ops_locations.py`,
`blender/first_setup.py`, `blender/welcome.py` (the order of the start-up boxes), their tests.
**Not:** `blender/locations.py` / `core/locations.py` (0402), `form_window.py` (0402 – the windows' Esc / scroll is B8
F3's, later), `backups.py` / `ops_backups.py` (call them as they are), `tour.py` / `hub_progress.py` (0304), the asset
listing line itself (Blender's own; the owner checks it on a company PC first).

## Why

B7 (0483, Ria – the company IT person): Updates and Assets said "online access is off" with no switch, and the Check now
tooltip was cut off "…in Full…" (row 16); after an update's restart three boxes came at once – splash, "Work that was
never saved … Open the backup / Cancel", the red asset line – and with "Make the tour" the hub's progress box sat over
the backup question; the "Updated to 0.2.340" fold pushed the left panel down (row 17); set-up step 4 "Where renders go"
offers only the two built-ins, "Save as a set-up file…" gave no "Saved to …", the Settings window is narrow and cuts
paths (row 18); ticking Lifting plans in step 2 said "the Learning hub opens on its chapter Motion" (row 19).

## Read first

`tasks/0483-ai-user-tests-b7.md` section 2 rows 16, 17, 18, 19 and section 4 (missing features – the owner's picks
P1–P9 decide those, not this task; P8 = a button for online access: words only here); 0448's report (first start + Set-up
window), 0236's.

## Do

1. **Row 16:** the Check now tooltip whole; "online access is off" says where to switch it on in words (Full access ›
   Preferences › System › Network) – a button waits for the owner's P8.
2. **Row 17:** after an update's restart the start-up boxes come one at a time (backup question first, then What's new;
   the hub's progress box never over a question); the "Updated to …" fold starts folded or sits where it does not push
   the panel down.
3. **Row 18:** step 4 gets "Choose a folder…"; "Save as a set-up file…" says "Saved to …"; the Settings window's paths
   whole as tooltips (a wider window only if it still fits a 1920 × 1080 screen).
4. **Row 19:** each family in step 2 names its own chapter (Lifting plans → the Lifting chapter).
5. **Tests:** the start-up order after a fake update with a backup waiting; the set-up file message; the family →
   chapter map.
6. Guide: Settings › Updates, the Set-up window's steps 2 and 4.

## Done when

- [ ] Rows 16 (words), 17, 18, 19 fixed
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (the next update on your PC: one question at a time
      after the restart)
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

**Chat / date:** Claude Code on the web, Sonnet, 4 Dec 2026 (branch `claude/cad-render-animation-0496-w3qev9`).

**What changed:**
- Row 16: the Check now tooltip is whole and names where the switch is; "online access is off" (the message, the
  Updates box in Settings) says Full access (Fresing > Show all of Blender) > Edit > Preferences > System > Network >
  Allow Online Access. No button (the owner's P8).
- Row 17: the backup question no longer waits for the welcome / What's new (`backups._welcome_open` is False) – and the
  welcome / What's new window now waits for the question (`backups.question_open`, up to 20 s after it is shown;
  `welcome._question_first`). The "What's new" fold of the "Updated to …" box starts folded.
- Row 18: step 4 has **Choose a folder…** (`loc_place_add` with `make_default`: the folder becomes the default export
  place); "Save as a set-up file…" reports "… Saved to <path>" (`ops_locations.saved_text`); the Show-in-folder buttons
  of Settings > Locations / Exports carry the whole path in their tooltip. The Settings window was not widened.
- Row 19: step 2's hint names the family's own chapter: `core/first_setup.chapter_words` ("Motion (the Lifting stops)").
- Guide: Settings > Updates and the set-up's steps 2 and 4.

**Tested and measured** (name the machine and the model): web machine, 4 cores: `tests/test_words_0496.py` (new, 4
tests), `test_updates_blender.py`, `test_first_setup.py`, `test_backups_blender.py`, `test_locations_blender.py`,
`test_start.py`, `test_user_guide.py` green. Not tested: the real popup order on a PC (no windows here).

**Runs:** one `[full run]` green (run 47250319224), then one run after the merge of main (full, green), version 0.2.346.

**Open points / follow-up tasks:** the hub's progress box (hub_progress.py, 0304's file) can still sit over the backup
question – it was not touched; the Blender splash still draws its own What's new line while the backup question shows.
The hub has four chapters only (no Lifting chapter), so Lifting plans names "Motion (the Lifting stops)". The red asset
line is Blender's own.

**Owner's check:** after the next update on your PC, press Update now: after the restart the question "Work that was
never saved…" (if any) comes first; What's new opens only after you answer it, and the "What's new" fold in the left
panel starts folded.
