# 0497 – Keys and Client view leftovers: Alt+H, text keys in fields, rows that stay put, the tester's own entry (B8 row 9, B9 rows 6, 13, 16, 19, 25, 26)

**Who:** worker · **Status:** open – can start; **`lock.py` only after 0362 has merged, `ui_tour.py` only after 0304
has merged** (update your branch to `main` first) · **Branch:** `task/0497-keys-client-view`
**Started by:** lead, 4 Dec 2026 03:0x (0484 = B8 fix group F4; 0485 = B9 fix groups F4 and F8) · **Model:** Sonnet ·
effort Medium
**Area:** `blender/lock.py` (`BLENDER_KEYS` ~520, `APP_KEYS` ~564, `CLIENT_APP_KEYS` ~588 – after 0362),
`blender/context_menu.py` (`FRESING_OT_ctx_hide`), `blender/ui_topbar.py` (Unlock… ~58, the Help / Fresing menu
entries ~70), `blender/ops_tour.py` (`FRESING_OT_tour_open` ~218: its label only), `blender/ui_tour.py` (the "Learning
hub stops" panel's `poll` ~49 only – after 0304), their tests.
**Not:** `logic.py` (0350b – call `set_hidden` as it is), `tour.py` (0304, then B8's F1 – the stop texts 125 etc. are
that task's), `queue.py` (row 26's folders wait for the owner's pick P8), `hub_progress.py` (0304, then B8 F2).

## Why

B8 (0484) row 9: right-click the boom › Hide, then Alt+H – the boom stays hidden (the app's Hide is not Blender's eye;
Blender's Alt+H clears only the eye). B9 (0485): the **Learning hub stops panel still shows in the Client view** (row 6
– 0440 row 3 still happens on 0.2.340); Help's tester entry and the learner's are both "Open the Learning hub" (row 13);
letters typed outside a text field went to the 3D view as keys – the panel vanished, Measure started (row 16); Unlock…
appears only in the Client view, so the Fresing menu's rows move and a click hit the row below (row 19); Ctrl+A in the
Import STEP window's path field was taken as a Blender key and the path jumped (row 25); Space plays the timeline in the
Client view (row 26).

## Read first

`tasks/0484-ai-user-tests-b8.md` row 9 (cause: `context_menu.FRESING_OT_ctx_hide` → `logic.set_hidden`, `lock.py`
~588); `tasks/0485-ai-user-tests-b9.md` rows 6, 13, 16, 19, 25, 26 and picture `client_view_hub_stops.jpg`; 0421's and
0449's reports (the Client view's keys and menus).

## Do

1. **B8 row 9:** outside Full access Alt+H = the app's Show all (as `CLIENT_APP_KEYS` does in the Client view).
2. **B9 row 6:** the stops panel's `poll` (today only `tour.is_tour`) also asks the Client view check the other panels
   use (`lock.scene_locked(context)` ~105 or its kin) – no learning panel in the Client view (after 0304).
3. **B9 row 13:** the tester entry gets its own name ("Open the test tour (tester)"); the learner's stays.
4. **B9 row 16:** outside Full access, plain letters in the 3D view do nothing harmful (the key lists); the app's own
   keys stay.
5. **B9 row 19:** Unlock… at the end of the Fresing menu (or greyed outside the Client view) – the rows never move.
6. **B9 row 25:** the key lock passes keys while a text field is being edited (Ctrl+A, Ctrl+C / V, Home / End in a
   path field).
7. **B9 row 26:** Space does not play the timeline in the Client view (the Turntable text's pointer to "6 Animation" –
   reword it if it is in your files; else name it in the report).
8. **Tests:** each key in each mode (Essentials, Full access, Client view); the menus' row order in both modes; a text
   field with Ctrl+A in the Import window.
9. Guide: the Keys and Client view lines; Help's tester entry.

## Done when

- [ ] B8 row 9 and B9 rows 6, 13, 16, 19, 25, 26 fixed (or named with the reason)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (right-click a part › Hide, then Alt+H – it comes
      back; the Client view of a hub project shows no stops panel)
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

**Chat / date:** Claude Code on the web, Sonnet · Medium, 4 Dec 2026

**What changed:**
- **B8 row 9:** Alt+H outside Full access (and outside the Client view, which has its own) is the app's Show all
  (`fresing.show_all_key` → `ctx_show_all`), so a part hidden with the right-click Hide comes back. Full access: Blender's.
- **B9 row 6:** the "Learning hub stops" panel's `poll` also asks `lock.ON` + `lock.scene_locked` – no stops panel in the Client view.
- **Row 13:** Help's tester entry (`fresing.tour_open`) is now "Open the test tour (tester)"; the learner's stays "Open the Learning hub".
- **Row 16:** T and N (left / side panel) moved to `BLENDER_KEYS`: swallowed in every workspace but Full access (before: only the Client view). The app's keys (M, G, R, F12 …) stay.
- **Row 19:** Unlock… is the last row of the Fresing menu in every mode (greyed outside the Client view by its poll) – no row moves.
- **Row 25:** `lock.typing_place(context)`: over a file browser (the Import window's path field), a text editor or one of the app's own windows (`ops_setup.PAGE_MARKS`) the key lock's polls (`blender_key`, `client_locked`, `space_key`) are False, so Ctrl+A, Ctrl+C / V, Home / End reach the field.
- **Row 26:** Space in the Client view never plays: with a lead motion set aside it does Back to start and plays (as before); a running animation is paused; otherwise it says "Press Play in the left panel…". The Turntable text's "6 Animation" pointer (`ops_scene.py` / `ui.py`) is not in my files – named here for a later wording task. The Renders folder part of row 26 waits for P8 (`queue.py`).
- Guide: Keys and Client view lines, the Fresing menu's Unlock… row and Help's tester entry.

**Tested and measured** (4-core web machine): `tests/test_keys_0497.py` (new, 9 tests: each key in Essentials / All functions / Full access / Client view, the menu's rows in both modes, typing places, Space, the stops panel poll, the labels); `test_client_view_lock3.py`, `test_keys_right_click.py` (two expectations changed: T / N now swallowed, Space's poll) and neighbours: 176 passed with `test_tour.py` and `test_user_guide.py`; real-app `keys` 32/32, `clientkeys` 18/18, `lock` 20/20.

**Runs:** first `[full run]` red – my `typing_place` counted Blender's Info area as a text place, so Ctrl+Space over it was no longer swallowed (`ui_test_lock.py`, 13/23); fixed (only FILE_BROWSER and TEXT_EDITOR), two more full runs: the second red on `test_workspaces_independent` (the allow-list test: `show_all_key` is no allow-list entry, `space_key`'s poll is now Client-view-only), the third (commit 330f99d) green after a re-run of suite 2 that hit the 40-min limit on a slow runner. **Not merged yet:** the version claim was held by other tasks (0495, 0304, 0488, 0490, 0489, 0491, 0492) for ~6 h; 0362 and 0304 are merged, so `main` still has to be merged once and the version raised after the claim.

**Open points / follow-up tasks:** Turntable text pointer to "6 Animation" in the Client view (ops_scene / ui); row 26's folders → P8. No real-app test of a key pressed over a file browser's path field (the poll is tested with stand-in contexts) – the owner's check below covers it.

**Owner's check:** right-click a part › Hide, then Alt+H – it comes back; the Client view of a hub project shows no stops panel; File > Import STEP…, click in the path field, Ctrl+A selects the text (no "That is a Blender key" message); the Fresing menu's last row is Unlock… in every workspace.
