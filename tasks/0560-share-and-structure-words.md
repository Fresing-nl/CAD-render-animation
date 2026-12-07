# 0560 – Project files and Structure: read-only goes with Save as, the app's own row menu, the save question goes on

**Who:** worker · **Status:** open – can start (brief 7 Dec 15:xx) · **Branch:** `task/0560-share-structure-words`
**Started by:** lead, 7 Dec 2026 (AI user tests 0550 **F8** = rows 15, 27 + D's small rows) · **Model:** Sonnet · effort Medium
**Area:** `fresing_render/blender/project_lock.py`, `ui_left.py` (the read-only strip and the greyed tabs' line only –
0559 later changes the job line in the same file), `ui.py` (the 2 Structure row menu and the root row's name only –
0508 also changes `ui.py`: other panels, whoever merges second merges `main`), `ops_main.py` (the "Save changes before
closing?" path), tests.
**Not:** the material search (0508's picker – D's "carbon finds Polycarbonate and Glass" goes to 0508's follow-up; write
it in your report's open points), `lock.py`, `logic.py` / `tree.py` (0556).

## Why

0550's designer (Femke / Eva's file) and sales helper:
- **row 15:** opened Eva's file read-only, **Save as a new project** → the red "Read-only – open by you, in another
  Fresing Render…" strip stays.
- **row 27:** right-click on a Structure row shows Blender's items (Copy Data Path, Copy as New Driver, Reset to Default
  Value); the root row says "TEST.CRANE" where Import said "Crane A".
- D's small rows: a new empty project greys tabs 2–8 without a word; "Save changes before closing?" > Save saved but did
  not go on to the new project (and named the file "Untitled.blend").

## The work

1. Save as / Save as a new project clears the read-only state (the lock file follows the new path; the old file's lock
   is let go); a test.
2. The Structure row's right-click menu: the app's own items only (Blender's property items hidden – the `WM_MT_button_context`
   way the app already uses elsewhere, if it does; say how) – outside Full access; the root row shows the model's name as
   Import named it.
3. A new empty project: one line where tabs 2–8 are greyed ("Import a model first – 1 Import"); a test.
4. "Save changes before closing?" > Save: saves (asks for a name if the project has none – never "Untitled.blend") and
   then goes on to what the user asked for (the new project / open / quit); a test for each.
5. Guide lines where the behaviour is described.

## Done when

- [ ] tests fail before / pass after
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
- [ ] TASKS.md: this row done

**Running beside it now (lead 7 Dec 15:xx – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green, waiting for the claim: **0476a** show a row's parts (new `part_show` files; `joint_show.py`, `lock.py`,
  `prefs.py`, `ui_settings.py`, `pccheck/heavy.py`, `pccheck/stress.py`)
- running: **0508** asset picker – retaking its pictures (`libraries.py`, `core/libraries.py`, `material_picker.py`,
  `ops_material_picker.py`, `ui_material_picker.py`, new `asset_*` / `ops_asset_picker.py` / `ui_asset_picker.py`,
  `props_place.py`, `lock.py`, `ui.py`, `ui_settings.py`, `tour.py`, `lessons/mill.py`) · **0551e** camera-view labels +
  e-mail clip (`finish_view.py`, `callouts.py`, `email_clip.py`, `estimate.py`, `ops_video.py`, `video.py`, `lock.py`) ·
  **0546** the Lifting gear window (new `gear_window.py`, `ops_gear.py`, `ui_gear.py`)
- this wave (briefed 7 Dec 15:xx): **0551a** queue safety (`core/queue_store.py`, `queue.py`, `ops_queue_pc.py`, lines in
  `lock.py`) · **0551c** Add model from project + Place (`copy.py`, `ops_copy.py`, `ops_from_project.py`,
  `project_name.py`, `place.py`, `ops_place.py`, `ui_place.py`) · **0551d** Build record + hand keys + camera curve
  (`core/hand_keys.py`, `animation.py`, `camera_path.py`, `ops_camera_path.py`, `rebake.py`, `ops_scene.py`,
  `ops_motion.py` – the Build question only) · **0480g** exploded slider in the Client view + web page
  (`ui_lead_motions.py`, `web3d.py` – the motion clips, `fr_page.js`, `fr_player.js`, `xviews.py` `_mm_set` /
  `ui_xviews.py` / `props.py` `exploded_views_index` – the lock, a line in `lock.py`) · **0554** sea speed + Hs / Tp
  up front (`surroundings.py`, `sea_settings.py`, `ui_sea.py`, `core/sea_types.py`) · **0555** Build / Stop hooks
  (`people.py`, `vessel_work.py`, `tc_person.py`, `gcode.py` `prepare`, `air.py`, `coolant.py`) · **0556** part tree kept on
  a click (`handlers.py`, `logic.py`, `tree.py`) · **0557** text size kept (`view_start.py`, `first_setup.py`, one row in
  `ui_settings.py`) · **0558** animator round (`ops_motion.py` Show its keys, `joints.py`, `ui_motion.py`, `gcode.py`
  Build result line) · **0560** share + Structure words (`project_lock.py`, `ui_left.py` the read-only strip, `ui.py`
  the Structure row menu, `ops_main.py` the save question) · **0364** pack caps in the 3D page (`web3d_env.py`
  `sky_block`, `web3d.py` `Baker`, `ui_web3d.py`)
- briefed, waiting: **0551b** (after 0480g) → **0480e** → **0480h** → **0480j** (Exploded views lane, one after
  another) · **0405** (after 0554, Sea lane) · **0559** Video box (after 0551e)
- shared append files (`core/functions.py`, `core/places.py`, `pccheck/checks.py`, `pccheck/heavy.py`,
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL` / `MIN_LINES_HEAVY`, `tools/ci_real_app.py`, `__init__.py` module lines,
  `props.py` additions, `blender/tour.py` new stops, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`,
  `lock.ALLOWED`): add only; whoever merges second merges `main` and settles the counts by hand.

## Report

**What changed**
1. Save As from a read-only project clears the read-only state, the "Read-only" / "In use by" message and the strip at once (`project_lock._after_save`); the old file is untouched. Test: `test_project_files.py` (two tests). The old test already passed for the strip itself – only the kept state was stale, so the real-PC strip should be checked by the owner.
2. Structure root row shows the model's name as Import named it (`ui.py`, test with a stand-in layout). **Not done: Blender's own items (Copy Data Path, Copy as New Driver, Reset to Default) in the row's right-click menu.** They are drawn by Blender's C code for the list row's property button, not by `UI_MT_button_context_menu` / `WM_MT_button_context` (Python draws only add-on entries), so an add-on cannot hide them. The app does not hide them elsewhere. Open point for a follow-up (idea: a list row without a property button, needs a try on the owner's PC).
3. New empty project: line "Import a model first – 1 Import. Then tabs 2–8 light up." under the tab row (`ui_top.py`), test.
4. `fresing.close_ask` (New project / Open / Quit) asks "Save changes before closing?": Save saves (a never-saved project opens the save browser with the model's proposal, never "Untitled.blend") and goes on when the file is written; Don't save (`fresing.close_go`) goes on; Cancel stays. Wired into File > New project, File > Quit and the splash's New project. File > Open / Open Recent still go through Blender's own question (open point). Tests for NEW, QUIT, OPEN, Don't save, and the never-saved project.
5. Guide lines in `docs/USER-GUIDE.md`.

**Tested:** `tests/test_project_files.py` (19), `test_quiet*.py`, `test_form_window.py`, `test_export_mesh.py`, precheck: green locally. GitHub: lane run green; one `[full run]` green (run 47847000022, 163 min – jobs queued behind other tasks). Real-app: nothing clicked by hand.
**Runs:** 1 lane + 1 full so far.
**Open points:** the row menu's Blender items (above); File > Open's second question; D's "carbon finds Polycarbonate and Glass" → 0508's follow-up.
**Owner's check:** open a colleague's project read-only, Save As to a new name – the red strip goes. New empty project: the line under the tabs. Change something, File > New project > Save: it saves and the new project opens. Right-click a Structure row: Blender's items are still there (not fixed).
