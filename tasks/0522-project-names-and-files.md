# 0522 – Projects: names from the file, open read-only, newer projects, CSV for a Dutch Excel

**Who:** worker · **Status:** open – can start; the Structure tree's root name (`tree.py`) only after **0498** has merged · **Branch:** `task/0522-project-names-and-files`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** the import naming (`blender/ops_import.py`, `importer/` only where the root name is set, `blender/reimport.py` for the "updated" date), `blender/project_name.py` + `core/project_name.py`, the Imported models list (grep), `blender/project_lock.py` (Open read-only), `blender/compat.py` (newer project = B9 F3), every CSV writer (`blender/ops_welds.py`, `blender/weld_symbols.py`, `core/weld_symbols.py`, the lifting chart CSV only after **0533** – or leave it to 0533 with the helper), a new `core/csv_out.py` (Windows' list separator); tests.
**Not:** Copy / Paste and placing (0523); backups (0525).

## Owner's picks (4 Dec 2026 21:52)

F1 file ★ · F4 readonly ★ · F5 refuse ★ (= B9 F3) · F8 windows ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

The model and the project are named after the STEP's root, not the file ("TEST.CRANE" twice in the tree, TEST.CRANE.001 in Import); after an update nothing says "rev B" (B3 pick 4 + row 11). A project someone has open: the message says who and where; you can only cancel (B9 P4). A newer version's project opens look-only, but Save As makes a copy still marked newer that can be saved over (B9 P5). The weld list's CSV writes commas; a Dutch Excel expects semicolons (B3 pick 7).

## Do

1. **Names from the file** (F1): a new import's model and (new) project are named after the file stem (`crane_revB`), the STEP root stays in the part tree below; Imported models shows "from crane_revB.step · updated 4 Dec" (date of the last model update); a Rename… beside it. Old projects keep their names.
2. **Open read-only** (F4): a button in the "someone has it open" message; the project opens look-only (as a newer project does), the title says "read-only – open by Jan on PC-7".
3. **Newer project** (F5): Save As is refused too, with "Made by version 0.2.4xx – Update now" (the update button); the read-only state survives any copy.
4. **CSV** (F8): one helper that reads Windows' list separator (`GetLocaleInfoEx` LOCALE_SLIST; Linux ","), used by every CSV the app writes; decimal sign to match ("," with ";").
5. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] a new import named after the file with its revision line; read-only open of a locked project; Save As of a newer project refused; a weld CSV with ";" on a Dutch Windows (mocked locale test + the Windows CI job)
- [ ] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [ ] TASKS.md: this row done; the Status lines of the tasks that waited for this one

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 4 Dec 2026 (branch `claude/zealous-sagan-kfx78k`).

**What changed:**
- **F1 names from the file.** A new import (Import STEP… / Import mesh…) stores the file's stem on the model root as
  `fr_model_name` (`project_name.name_new`); the root object and `fr_name` keep the STEP root ("TEST.CRANE"), so the
  parts, tests and tour code are unchanged. 1 Import's model box: the name (`project_name.labels` – a second import of
  one file is "crane_revB (2)"), **Rename…** (`fresing.model_rename`, a small dialog, in `form_window.POPUPS`), and the
  line "from crane_revB.step · imported 3 Dec" / "· updated 4 Dec" (`fr_updated`, set by `reimport.update_model`, which
  also carries the name to a new root). The header's state and a new project's first-save proposal use the name. Older
  projects (no `fr_model_name`) show their CAD name as before. Two new saved keys marked in `fields.json`
  (`fr_model_name` choice, `fr_updated` derived).
- **F4 Open read-only** (`project_lock`): opening a project a colleague has open shows a window "jan on PC-7 since
  10:12 has this project open" with **Open read-only**; the same button is in 1 Import's red "In use by" box and, as a
  lock icon in the info button's place, in the left panel's message row (nothing moves). Read-only (in memory, for that
  file only): `compat.blocked()` returns "Read-only – open by jan on PC-7 since 10:12. Saving is off: Save As… makes your
  own copy to work on" → Save, backups, queue, model update off; `_guard` refuses Blender's own save of that file even
  after the colleague closed it; the window never takes the lock. Save As to another file or opening another project
  ends it. Blender has no API for the window title: the "title" is the left panel's message line and 1 Import's box.
- **F5 newer project:** `fresing.save_as` and `save_as_browse` refuse ("Made by version 0.2.410 – Update now. Save As
  is off …") with a small window and an **Update now** button (`fresing.update_check`); the look-only note reworded
  ("Made by version X, newer than this one … Saving is off – Save As too …"). Blender's own Save Copy keeps the newer
  stamp as before.
- **F8 CSV:** new `core/csv_out.py` – `GetLocaleInfoEx(LOCALE_SLIST)` and `LOCALE_SDECIMAL` on Windows (cached; ","
  elsewhere; `FRESING_CSV_SEPARATOR` overrides), decimal sign = the user's own unless it equals the separator, else ","
  with ";". Used by the weld list's CSV and the PC check's stress table (the only CSV writers; the lifting chart CSV is
  a reader and already takes ";" and ",").
- Guide (1 Import model name, Open read-only, newer projects, weld list CSV), function entries `import.model_name`,
  `help.open_read_only` (+ `changed=` on `help.newer_project`, `looks.weld_list`), PC-check lines `files.model_name`,
  `project.read_only` (+ Save As in `project.newer`, separator in `looks.weld_symbols` – on Windows it reads the real
  setting), tour stop `model_name` in the "import" set (the second crane renamed "Crane rev B"), real-app test
  `ui_test_projectlock.py` mode "ro" (23 checks, was 19).

**Tested and measured** (4-core web machine, test crane): `tests/test_csv_out.py` (11), `tests/test_project_files.py`
(12), `test_compat.py`, `test_save_in_use.py`, `test_compat_blender.py`, `test_project_name*.py`, `test_form_window.py`,
`test_compat_review.py`, `test_weld_symbols_*`, `test_stress.py`, `test_functions.py`, `test_tour_versions.py`,
`test_user_guide.py`, `test_tour.py` (whole module: all green apart from the new stop's first try, fixed), real app
`--only projectlock` 23/23 (1.2 min). The Windows separator code had an independent review (a helper agent): no crash
risk; its two findings (read the decimal symbol too, NumPy floats) are fixed and tested.

**Open points / follow-up tasks:**
- **The Structure tree's top row** still shows the CAD name: `tree.py` belongs to 0498, which gave its claim back
  without merging. One line (`walk(root, 0, -1, project_name.label(root, scene))`) for 0498 or the next task in that lane.
- `tests/test_tour.py -k import_again` alone fails ("the copies have 20 and 18 parts") – the same on unchanged `main`;
  it passes in the whole module. Pre-existing, order-dependent.
- 0533's `core/lifting_library.list_separator` reads Windows' separator itself: it can call `core/csv_out.separator()` now (Lifting lane).
- Pictures of 1 Import in the guide not retaken (the model box gained a line and Rename…).
- `tests/test_workspaces_independent.py::test_zz_switching_the_extension_off_leaves_blender_as_it_was` fails on the web
  machine when run with `test_workspaces_match_job.py` – the same on unchanged `main`; green on GitHub.

**Runs:** 3 full runs + the merge run (full: conflicts in `ci_real_app.py`, `ci_check_pccheck.py`, `lock.py`, `tour.py` settled by hand), green; released as **0.2.373** (docs run on `main`, release published and offered). Run 1 red: an old test read the newer-project note's old words; the Client view
showed 1 Import because `help.open_read_only` was listed there (moved to the left panel's top); a toolbox test read a
result line another test file left (pre-existing, exposed by the new grouping – the test now forgets it). Run 2 red:
the new PC-check lines were stamped with a version newer than the branch's (stamps now set at the claim). Run 3 green.
Subagent: one independent review of `core/csv_out.py` (Windows code).

**Owner's check** (your PC, after the update):
1. Import a STEP file: 1 Import's model box shows its file name and "from <file>.step · imported <today>"; click
   **Rename…**, type a name, OK – the box shows it.
2. Open a project on a second PC (or a second Fresing Render) while it is open here: a window says who has it open;
   click **Open read-only** – the left panel says "Read-only – open by …" and Save is refused.
3. Make a weld list and click CSV: the file opens in Excel by double-click in columns (";" on a Dutch Windows).
