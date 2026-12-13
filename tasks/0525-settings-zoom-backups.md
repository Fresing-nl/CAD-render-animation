# 0525 – Settings: the zoom switch, and backups for a team

**Who:** worker · **Status:** waits – after **0481a** has merged (the Colours chain's `prefs.py` / `ui_settings.py`) and **0519** (zoom default) · **Branch:** `task/0525-settings-zoom-backups`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Sonnet · effort Medium
**Area:** `blender/prefs.py` (additive), `blender/ui_settings.py` (two rows), `blender/settings_store.py` if needed, `core/backups.py` + `blender/backups.py` + `blender/ops_backups.py` (interval, folder, labels); tests.
**Not:** what a backup contains.

## Owner's picks (4 Dec 2026 21:52)

P10 on ★ (the switch) · F6 both ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

A backup every 5 min while something changes, in a fixed folder; a crash 2.5 min after the last one lost that work without a word; the backup list shows only times and sizes (B9 P6).

## Lead's addition (7 Dec 2026 – task 0564)

**0564** (moving the 3D view) makes the wheel and the middle-mouse drag zoom / turn around the point under the pointer,
and double-click middle mouse + Home show the whole model. Settings > View therefore gets, beside "Zoom where the mouse
points": **"Turn and zoom around the point under the pointer"** (on by default; off = Blender's own pivot) – read
0564's report for the name of its on / off value and where it is kept (a small own file if Blender loses it at a
restart, CLAUDE.md section 8 / 0278). Home / double-click are not switches.

## Do

1. **Settings > View**: "Zoom where the mouse points" (Blender's own setting; 0519 set the default).
2. **Settings > Backups**: interval (1–30 min, default 5), folder (default as today; a share folder works – a missing share falls back to the local folder with one line), and **labels** on backups: "saved", "before Restore", "before model update", "automatic". After a crash the restore question says how old the newest backup is.
3. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] the zoom switch; interval + folder kept over restarts; labels in the backup list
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

**Chat / date:** Claude Code on the web, 9–10 Dec 2026, branch `claude/dazzling-rubin-ts78c4`.

**What changed:**
- Settings > General > **View** (new section, `ui_settings.draw_view`): "Zoom where the mouse points" (Blender's own
  `use_zoom_to_mouse`, 0519's default) and **"Turn and zoom around the point under the pointer"** (new preference
  `view_pointer`, default on, kept by `settings_store` in `fresing_settings.json`; `view_nav.free()` hands the view to
  Blender when it is off). Home / double-click are no switches.
- Settings > Backups: interval **1–30 min** (was 1–60; default 5), new **Backup folder** (`backup_folder`, a share:
  one folder per project place inside it, `core.custom_folder`; a folder that cannot be written falls back to the usual
  place with one line, and is tried again at every backup), new **Back up now** (`fresing.backup_now`).
- **Labels** in the file name (`name backup DATE TIME [label].blend`): saved, before Restore, before model update,
  before new looks, before app update; none = automatic. Shown in Restore a backup…. Old files read as automatic.
  A model update (`ops_import`, two places) makes a "before model update" backup first (never fails the update).
- The start question says how old the newest backup is ("(3 min old)").
- Function list (`help.backups`, `help.view_pointer` changed), guide (`#backups`, `#view-pointer`), tour stop
  `backups`, PC-check line `backups.makes_one` extended (labels, picked folder, fallback). No new line / stop.

**Names that did not match the brief:** there is no "Settings > View" tab – the View section sits in General.
0564's switch had no stored name; it is the new `view_pointer` preference.

**Tested and measured** (4-core web machine, no graphics card): `tests/test_backups_core.py` (3 new), `test_backups_blender.py`
(3 new: labels + picked folder + fallback, 1–30 range, view switch), real app `backups` 33/33 (4 new checks) and
`settings` 75/75, PC-check line passes, functions / tour versions / compat fields / settings store / view_nav tests
green (134). `[full run]` 48642456932 green (100 min wall, queue-bound).

**Open points / follow-up:** the picture `backups_window.png` still shows the old list without the label column
(`guide_screens.py` has no mode for it). A real network share was not tried (only an unwritable folder); the owner's check does.
Runs: 3 – the `[full run]` (green, run 48642456932); the catch-up on 0.2.463 (red: `test_tour_split` needed its dump written again after my tour stop moved to `tour_sets/faces.py`, and `test_lifting_path_app` drag timing, a known flaky limit also seen on 0578); the second catch-up green (run 48728028657). Released as 0.2.463.

### Owner's check (on your PC, after the update)

1. Fresing > Settings… > General: the **View** section has the two switches.
2. Settings > Backups: set **Backup folder** to a folder on your share, click **Back up now**.
3. In that folder a subfolder with the project's name appears, holding a file ending `[saved].blend`.
4. Fresing > Restore a backup…: each row says why it was made (automatic, saved …).
5. Disconnect the share, click Back up now again: the backup goes next to the project, with one line saying so.
