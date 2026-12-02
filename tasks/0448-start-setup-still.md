# 0448 – First start and Set-up window: what you pick is what you get; things stay still

**Who:** worker · **Status:** done – merged in 0.2.319 (2 Dec) · **Branch:** `task/0448-start-setup-still`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 1: B1 F4 (row 6, pilot 9), B2 row 19, B3 rows 3, 4, 6, 17, 18; B2 row 25 (two backup questions); + wave 2: B4 rows 2, 22) · **Model:** Opus · effort Medium
**Area:** `blender/first_setup.py` (`apply_work` ~168, step 2 layout, the folder step ~571), `blender/locations.py`, `core/locations.py` (**after 0358 has merged** – update your branch to `main` first), `blender/ui_setup.py`, `blender/ops_setup.py` (`FRESING_OT_setup_close`), `blender/panels.py` (the side panel's scroll), `blender/backups.py` (the start's backup questions), their tests; `core/backups.py`, `blender/ops_backups.py`.
**Not:** `workspaces.py` (0350a / 0429 / 0423) – **call** its function to switch the open project, do not edit it; `ui_left.py` (0423), `ops_workspace.py` / `quiet.py` (0429), `lesson.py` (0446).

## Why

All three newcomers and two engineers ticked kinds of work in the first-start set-up ("New projects start in: All
functions") and stayed in Essentials. An engineer's own STEP folder added in the set-up was not where Import STEP…
opened. The CNC Set-up window has a Close operator that no button draws, so on a screen without title bars there was no
way out. The set-up's Next and the side panel moved under the mouse.

## Do

Rows: `tasks/0439-ai-user-tests-b1.md` row 6 (+ pilot 9); `tasks/0440-ai-user-tests-b2.md` row 19; `tasks/0441-ai-user-tests-b3.md` rows 3, 4, 6, 17, 18; `tasks/0440-ai-user-tests-b2.md` row 25's "two backup questions at one start".

1. **Workspace (B1 row 6, B3 row 6):** when the open project is the untouched start project, it switches to the chosen
   workspace at once (call `workspaces.py`'s own function); otherwise the set-up says "from your next new project".
2. **STEP folder first (B3 row 4):** a folder added in the set-up goes first (above the ready-made, empty Library
   folder), so Import STEP… opens there.
3. **Set-up window (B3 row 3):** draw "Close the Set-up window" next to Done; Done closes it when every step is done
   (and says what is still open otherwise). Its menus: if the window can sit over the main window's top bar, place it
   below it.
4. **Things stay still (B2 row 19, B3 rows 17 + 18, pilot row 8):** the set-up's Next keeps its place between steps and
   when a box is ticked (reserve the line); after a material choice or Check for clashes the side panel keeps its scroll
   (`panels.py`) so the next click hits what the user aimed at. A test per case (button / panel position before and
   after).
5. **One backup question (B2 row 25):** at one start, "work that was never saved" and "A newer backup" become one
   question with both choices.

**Wave 2 (lead 30 Nov 13:xx) – rows from the AI user tests B4–B6** (repeat case, cause and files in each row):

6. **`tasks/0455-ai-user-tests-b4.md` row 2 (lost work):** after an unclean end (the app killed), the start offers the newest backup of the project
   that was open: the backup state remembers the last open project (`backups.offer` ~476 offers only the unsaved folder
   when no project is open; `core/backups.py` `folders` ~165), "Open it with its backup". Test with a real kill.
7. **`tasks/0455-ai-user-tests-b4.md` row 22:** Full access after a second import: the side panel's sections stay in order 1–8 (`panels.py`).

## Done when

- [ ] Every point done, or a report line saying why not (rows from the reports: say "row N: fixed / not a fault /
      left, because …")
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [ ] A test per fixed row that fails on today's `main` and passes on your branch (name it in the report)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line (what he looks at on his PC)
- [ ] Owner's check names: the Set-up window's title-bar X on Windows, and whether File / Fresing menus open over it (B3's "owner's PC" list)

**Running beside it now (1 Dec 22:xx – one owner per file; replaces the older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
**The repository moved to `Fresing-nl` on 1 Dec. Until 0384 has merged, `tools/ci_status.py` on `main` still calls
`smholte/cad-render-animation`, which a web session's proxy refuses (claim, run status, logs).** Do your local work
first; **before your first `tools/ci_status.py` call, merge `origin/main` into your branch once
`git show origin/main:tools/ci_status.py | grep -c Fresing-nl` prints more than 0** (if it prints 0, keep working
locally and check again later). 0384 changes only address lines (in `learning.py` and `ui.py` among your files) – a
conflict there: take 0384's line.
**0384** org move steps 10–11, merges first (address lines: CLAUDE.md, docs, `core/repo.py`, `about.py`, `updates.py`,
`outputs.py`, `installed_apps.py`, `core/house_*.py`, `core/toolbox.py`, `core/tbf/`, `learning.py`, `ui.py`, the
installer, `tools/ci_*.py`, `tools/build_site.py`, `tools/assets_check.py`, `site/`) · **0342** import options
(`importer/runner.py`, `step_reader.py`, `step_meta.py`, `build.py`, `import_settings.py`, `core/import_options.py`,
`reimport.py`, `settings_store.py`, `ui_settings.py`) · **0397** Sea S0 (`surroundings.py` hull foam, `core/sea.py`) ·
**0409** drum side (`spool.py`, `core/spool.py`, `paths.py`, `core/paths.py`) · **0422** animation edits
(`animation.py`, `ui_motion.py`, `ops_motion.py`) · **0424** lifting (`lifting.py`, `lifting_zones.py`,
`core/lifting_zones.py`, `core/lifting_path.py`) · **0434** learning sets (`tour.py` sets, `tools/tour_versions.py`) ·
**0435** PC check orbit (`pccheck/stress.py`, `pccheck/orbit_child.py`) · **0445** queue (`queue.py`,
`ops_queue_schemes.py`, the queue rows of `ui.py`) · **0446** lessons (`lesson.py`, `highlight.py`, `lessons/`) ·
**0447** Learning hub (`learning.py`, `ops_learning.py`, `ui_tour.py`, `ops_tour.py`, `hub_progress.py`) · **0448**
start + set-up (`first_setup.py`, `locations.py`, `core/locations.py`, `ui_setup.py`, `ops_setup.py`, `panels.py`,
`backups.py`, `core/backups.py`, `ops_backups.py`) · **0449** Client view (`lock.py`, `ui_left.py`, `quiet.py`,
`ops_workspace.py`) · **0451** product video (`product_video.py`, `ops_product_video.py`) · **0452** pictures
(`cameras.py`, `states.py`, `weather.py`, `ops_scene.py`, `ui_weather.py`) · **0453** engineer points (`ops_tracks.py`,
`tracks.py`, `weld_symbols.py`, `core/workspaces.py`, `ui_waycover.py`, `ops_waycover.py`, `place.py`) · **0454** sales
points (`ui_web3d.py`, `web/fr_page.js`, `demo_park.py`, `ops_demo.py`, `usage.py`, `ui_usage.py`,
`core/web3d_env.py`) · **0459** house looks (`logic.py`, `ui_top.py`) · **0461** G43 (`gcode.py`, `core/gcode.py`,
`core/toolchange.py`) · **0462** CNC Check (`ops_doublearm.py`, `rotary.py`, `ui_gcode.py`, `ui_machining.py`,
`ops_toolpath.py`) · **0463** Save as (`project_name.py`) · **0469** what a joint moves (`joint_show.py`;
`pccheck/stress.py` after 0435).
**Shared, additive only:** `props.py` (0342, 0422, 0451's index names), `pccheck/checks.py` (0435, 0461),
`core/functions.py`, `ui_topbar.py` (0447), the guide, the function list, CHANGELOG. **Waiting, not started:** 0460
(after 0422), 0450 (after 0434), 0468's T2–T6, 0467, 0287, 0360, 0370 – do not touch their planned files beyond your
Area.

**Running beside it (30 Nov 10:xx – check `git branch -r` and `tasks/MERGING.md` first; a task below that has
merged frees its files):** **0416a** checked format list – holds the claim for 0.2.298 (`core/compat.py`,
`blender/compat.py`, `core/compat_fields.py`, `tools/compat_fields.py`, `__init__.py` line) · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting*.py`,
`welds.py`, `weld_cad.py`, `decals.py`, `pccheck/stress.py`) · **0350a** old-project cleanup (`gcode.py`,
`toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`, `props.py`) ·
**0358** assets P4 (`core/locations.py`, `about.py`, `assets_install.py`, `ui_assets.py`, `ui_settings.py`, installer,
`tools/ci_*.py`, `tools/build_release.py`) · **0359** assets P6 (`assets.py`, `assets_looks.py`, `ops_assets.py`,
`form_window.py`, `ui.py`, `ui_topbar.py`, `core/assets_use.py`) · **0399** (`ops_motion.py`, `setup_crane.py`, test-mill
STEPs) · **0408** (`paths_sea.py`, `core/catenary.py`, `core/paths.py`) · **0410** (`ui_material_picker.py`,
`core/material_labels.py`) · **0412** (`lifting_plan.py`, `ops_lifting*.py`, `ui_lifting.py`, `core/places.py`,
`core/dxf.py`, `core/pdf.py`, `core/lifting_*.py`) · **0413** (`core/house_*.py`, the example house) · **0419**
(`project_lock.py`, `project_name.py`) · **0420** (`learning.py`, `ops_learning.py`, `core/assets_small.py`) · **0421**
(`lock.py`, `context_menu.py`, `keys.py`, `measure.py`, `ops_measure.py`) · **0423** (`ui_left.py`, `ui_top.py`,
`lead_motions.py`, `house_import.py`, `lock.py`) · **0425** (`clash.py`, `ui_clash.py`, `core/clash.py`, `data/lifting/`)
· **0426** (`ops_demo.py`, `ops_export_mesh.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`, `welcome.py`) · **0427**
(`liquid.py`, `ops_liquid.py`, `longjob.py`) · **0429** (`quiet.py`, `ops_workspace.py`) · **0430** (`web3d.py`,
`lightbake.py`, `ui_locations.py`, `web/fr_page.js`) · **0431** (`animation.py`, `coolant.py`, `doublearm.py`,
`fade.py`, `house_bake.py`, `joint_show.py`, `linkages.py`, `remove.py`, `section.py`, `sequence.py`, `tree_maps.py`) ·
**0432** (`finishes.py`, `core/finishes.py`) · **0433** (`gcode.py`, `ui_gcode.py`, `core/gcode.py`, `liquid.py`) ·
**0437** (`toolbox_inbox.py`, `ui_house.py`, `core/tbf/`, `core/toolbox.py`, installer) · **0438** (`tools/ci_status.py`)
· **0442** (`materials.py`, `marine_looks.py`, `toolmarks.py`, `weather_look.py`) · **0340** from today (`importer/`,
`build.py`, `core/part_types.py`, `core/cad_materials.py`, `ops_import.py`, `reimport.py`, new import-settings files).
Waiting, briefed: 0422 (`animation.py`, `ui_motion.py`, `ops_motion.py`), 0424, 0434 (`tour.py` sets), 0435.
**This wave (0444–0454) – one owner per file:** 0444 render (`ops_main.py`, `ops_render_view.py`, `render.py`,
`files.py`, `ops_make.py`, `ops_decals.py`) · 0445 queue (`queue.py`, `ops_queue_schemes.py`; the queue rows of `ui.py`
after 0359) · 0446 lessons (`lesson.py`, `highlight.py`, `lessons/`) · 0447 Learning hub (`learning.py`,
`ops_learning.py`, `ui_tour.py`, `ops_tour.py`) · 0448 start and set-up (`first_setup.py`, `locations.py`,
`core/locations.py` after 0358, `ui_setup.py`, `ops_setup.py`, `panels.py`, `backups.py`) · 0449 Client view 4
(`lock.py`, `ui_left.py`, `quiet.py`, `ops_workspace.py`) · 0450 crane learning set (`tour.py` crane set) · 0451 product
video (`product_video.py`, `ops_product_video.py`, `props.py` index names) · 0452 Scene & Render (`cameras.py`,
`states.py`, `weather.py`) · 0453 engineer small points (`ops_tracks.py`, `tracks.py`, `weld_symbols.py`,
`core/workspaces.py`, `ui_waycover.py`, `ops_waycover.py` after 0350a) · 0454 sales small points (`ui_web3d.py`,
`web/fr_page.js`, `demo_park.py`, `ops_demo.py`, `usage.py`, `ui_usage.py`).
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2). **0416a merges first:** a new saved field needs its line in
`tests/data/compat/fields.json` (`python3 tools/compat_fields.py --record`, then mark it) – before your claim.
**When 0438 has merged:** a claim with no push for 45 min and no run going is taken over by the next `--claim` – keep
pushing while you hold it.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 2 Dec 2026 (one worker session, no subagents – medium-size changes in
files of this task's area; the independent review was skipped: no Windows-only code, see Open points).

**What changed** (row by row):
- **0439 row 6 / 0441 row 6 / pilot 9 – fixed.** The ticks of step 2 also switch the open project when it is the
  untouched start project (never saved, no model, not a tour / demo project, no family ticked by hand, not locked):
  `first_setup.untouched` / `follow_open_project` call `workspaces.switch` (not edited). A line under "New projects
  start in" always says what happens to the open project ("This project (still empty) uses it already" / "This
  project keeps X; it is for your next new project").
- **0440 row 19 / 0441 row 18 – fixed.** Every step's body is one fixed height (`BODY_UNITS` = 23 UI units, the
  company step's "Different from standard" list cut to 4 rows so it fits): Back / Next stand at the same pixel on all
  six steps and when a box is ticked (measured in the real app: (432, 16) on every step).
- **0441 row 4 – fixed.** A folder the user adds (`locations.add_mine`, the set-up's and Settings' Add) goes above the
  ready-made folders that are still empty (`core/locations._add_mine(first=True)`); a filled ready-made folder stays
  first. The set-up says so under the list.
- **0441 row 3 – fixed (the part that can be done here).** "Close the Set-up window" is drawn under Back / Next on
  every step; Done closes the window when every step is done, else says what is open and that Close closes it all the
  same. Its first place on Windows is already under the main view's top edge (task 0328 row 12, `first_place_of`):
  whether File / Fresing menus open over it is the owner's check.
- **0441 row 17 / pilot row 8 – fixed for the material choice.** Reproduced in the real app: a material that makes the
  project differ from its rule set added a box of 3–4 lines ("Changed in this project … Save as new rule set …
  Standard itself cannot be changed") above the groups – everything under it moved ~70 px. Now one row that is always
  there ("No changes in this project" / red "Changed in this project" + Save changes / Save as new… / Save to
  library…); the longer text is in Manage rule sets (`ui.draw_rule_set`, a small spot of the shared `ui.py`). Check
  for clashes: no move seen on the test crane (its panel is in 6 Animation, folded); left as is.
- **0455 row 22 – fixed.** Cause (reproduced): Blender renumbers only the panels it shows; a section hidden by the
  workspace (Essentials → Sales hides 1, 2, 8) came back BELOW the others in Full access. `panels._after_draw` (a draw
  handler of the side panel) reads Blender 5.2's panel order (name at byte 32, ofsy 108, sortorder 140 – each panel
  checked by its name first, only panels laid out in that same draw, only on 5.2) and hands the sort numbers out again
  in the app's order, then leaves the last section out for one draw so Blender lays the panel out again. Registering
  the classes again does NOT help (Blender keeps its panels by name – tried).
- **0440 row 25 (two backup questions) + 0455 row 2 (lost work after a kill) – fixed.** The backup state file
  (`fresing_backups.json`) now holds the session: the project open last, the app's process and whether it ended
  cleanly (Python's exit at Quit / X / an update). At the next start after a sudden stop, ONE question offers "the
  project with its backup" and, when there is any, "the work that was never saved" (a choice); Open of the project
  keeps its saved file as a backup first and opens it with the backup. A backup asked about once is not asked about
  again in that session, and the one not chosen (or both after Cancel) is marked dealt with. Not offered while
  another app window of the same session still runs (`project_lock._window_alive`) or someone else has it open.

**Tests that fail on today's `main` and pass here:** `tests/test_first_setup.py::test_the_open_empty_project_follows_
the_ticks_a_project_with_a_model_does_not`; `tests/test_locations.py::test_a_folder_the_user_adds_goes_above_the_empty_
ready_made_one`; `tests/test_setup_window.py::test_close_is_on_every_step_and_done_closes_only_when_all_is_done`;
`tests/test_panel_order.py` (4 tests: the order put right on panel stand-ins, a wrong name left alone, sub-panels, the
rule-set rows' count); `tests/test_backups_core.py::test_the_session_is_remembered_and_a_sudden_stop_offers_the_
projects_backup`; `tests/test_backups_blender.py::test_after_a_sudden_stop_one_question_offers_the_project_with_its_
backup`, `::test_a_backup_already_asked_about_is_not_asked_again`. Real app: `ui_test_first_setup.py` (+3: the open
project follows, Next still after a tick, Next / Close at one place on every step), `ui_test_backups.py` (+4: a second
app with the project open is **killed with SIGKILL**, the next app started asks about that project's backup),
`ui_test_workspaces2.py` (+3: Essentials → Sales → import → Full access shows 1 … 8 – fails with the fix switched off,
measured).

**Tested and measured** (4-core web machine, Linux, test crane): locally `test_first_setup`, `test_setup_window`,
`test_locations*`, `test_backups_*`, `test_panel_order`, `test_rule_sets*`, `test_workspaces`, `test_highlight`,
`test_left_folds`, `test_panel_title_rows`, `test_user_guide`, `test_functions`, `test_material_picker` – all green;
real app `firstsetup` 46/46, `setup` 48/48, `backups` 29/29, `workspaces2` 22/22, `rulesets` 19/19, `panel` 39/39.
Guide pictures of the six set-up steps replaced (taller now: Back / Next sit at the bottom of the fixed page).

**Runs:** 2 runs, both green. The `[full run]` 46780306364 (262 min from start to end: most jobs waited for runners
behind the morning's other tasks; 412 job-minutes). The claim then waited ~2 h (0434, 0422, 0342, 0446, 0459 took it
first). After merging `main`, the catch-up became a full run because `tools/ci_real_app.py` had a conflict (both sides
raised MIN_CHECKS counts; settled by keeping both) – run 46832960816, 30 min. A task-list-only merge of `main` after
it, then the fast-forward. Version 0.2.319.

**Owner's check:**
1. Fresing > Set up again… > step 2: tick two kinds – the open (empty) project shows All functions at once; Back /
   Next do not move when you tick or go on.
2. CNC mill: Set-up window… – "Close the Set-up window" under Back / Next closes it. On your PC: does the window open
   under the main window's top bar, and do the File / Fresing menus open over it? Its own title-bar X closes it too.
3. 3 Looks: pick a material for a group – the groups list does not move (the row under Rule set turns red instead).
4. Workspace Sales with a model, then Full access: sections 1 … 8 in order.
5. Open a saved project, change something, wait 5 min (a backup), end Blender in Task Manager, start again: one
   question "Work that was not saved" offers the project with its backup.

**Open points:**
- 0441 row 17's "after Check for clashes" not seen on the test crane; if it still moves on your PC, a row of the clash
  panel (`ui_clash.py`, not this task's file) appears or goes.
- The panel order fix reads Blender's own panel memory (like task 0367's Transform panel): only on Blender 5.2, each
  panel checked by name; a Blender update needs the three offsets checked (`panels.P_NAME / P_OFSY / P_SORT`,
  `tests/test_panel_order.py`).
- `fresing.setup_close` is not in the Client view's allowed list (`lock.py`, 0449's file): set-ups are locked there.
