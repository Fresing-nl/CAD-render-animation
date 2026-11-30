# 0437 – Toolbox re-pin v0.1.1 → v0.2 (with House Planner's move)

**Who:** worker · **Status:** running (30 Nov) · **Branch:** `claude/cad-render-task-0437-eb6m5a`
**Started by:** lead, 30 Nov 2026 (ToolBox lead 30 Nov 01:46: `v0.2` tagged; 0418's change list) · **Model:** Opus · effort Medium (+ the independent Windows review of CLAUDE.md section 6)
**Area:** Toolbox – `core/tbf/` (`names.py`, `detect.py`, `types.json`, `VERSION`), `core/toolbox.py` (`ensure_folder`, `read_tool`, `all_types`, `send`, `Inbox`: `start`, `look`, `reply`, `clean`, `_new_jobs`, `_adopt`, `_others`, `_write`, `_flush`, `uninstall`, `_remove_tree`), `blender/toolbox_inbox.py`, `blender/ui_house.py`, new `tests/data/toolbox/tbf-v0.2/` (the pinned copy, as 0245 made `tbf-v0.1.1/`), `tests/test_toolbox*.py` **after 0413 has merged** (it holds them), `installer/Install-FresingRender.ps1` (~425) and both `Uninstall-FresingRender.ps1` (`installer/`, `fresing_render/installer_files/`) **after 0358 has merged** (it holds `installer/`).
**Not:** `lock.py` (0421), `core/house_scene.py` / `house_hash.py` (0413's), the format repository itself.

## Do

The ToolBox lead tagged **`smholte/toolbox-format` `v0.2` = commit `7aa705c`** (30 Nov; its files are exactly the
reviewed `2d75031`). **The change list is 0418's** (`tasks/0418-review-tbf-0.2-round-3.md`, sections "Per point" and
"Changes for the move task" – do all 9 points). In short:

1. Copy 0.2's `tbf/names.py`, `tbf/detect.py`, `types.json` into `core/tbf/`, `VERSION` "0.2"; pin the tag as 0245 did
   (`tests/data/toolbox/tbf-v0.2/` with `PINNED.md` naming `7aa705c`). A 0.2 tool reads no 0.1 file: a 0.1 job left in
   the inbox ends `bad-job` "another version".
2. `ensure_folder` → `ok / made / moved / newer`; on `"newer"` no inbox is watched and one line shows (status bar, House
   panel even with no job, installer): "The other Toolbox tools are newer than this Fresing Render – update Fresing
   Render to take houses from House Planner again."
3. Read errors (`OSError`) are "try again", never a verdict: a held `.hpscene` is not `wrong-type`; a held manifest at
   reply time leaves the job `working` ("Sending the bake back…"), the `.hpbake` moved out of the temp folder first, sent
   again from `look()`; only a `ValueError` keeps it in Documents.
4. Left jobs: `unfinished()` + `take_up()` at start and once a minute instead of `_adopt` / `_others`; `mine` = not in the
   Client view; `_new_jobs` claims nothing while the Client view lock is on (read the lock's state; **do not edit
   `lock.py`** – 0421 holds it); the House panel says "Leave the Client view to bake the house waiting".
5. Held jobs: status rewritten every 2 minutes (also `waiting`), read before every write, never over a final one.
6. P20 `bad-job` at once (drop `SHORT_WAIT`); P21 `cancel.json` before taking → `cancelled`; P5 + NFC in `take` /
   `send`; `safe_name` avoids device names.
7. Deletes: `job_age` rules (P25); `job.json` first in `Inbox.clean`, `uninstall()` and the Windows uninstallers
   (independent review: Windows code) – after 0358.
8. Stop `remove_alive` (both calls); drop the tests that expect the delete; keep W3's kept-write behaviour.
9. Tests as 0418's point 9; the PC check's `house.toolbox` and the tour stop "house" still pass.

**Order:** points 1–6 and 8 first (no shared file); the test files once 0413 has merged; the installer and uninstaller
lines once 0358 has merged – update your branch to `main` before each.
**House Planner moves together** (its task 0052): a 0.2 tool reads no 0.1 file. Report: an **Owner's check** that says
to update House Planner and Fresing Render on the same day, then send one house and get the bake back.

## Done when

- [ ] Every point done, or a report line saying why not
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line (what he looks at on his PC)

**Running beside it (30 Nov 01:xx – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`,
`web/fr_tools.js`) – holds the version claim · **0381a** hide_viewport (`handlers.py`, `joints.py`, `logic.py`,
`states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`, `lifting_path.py`, `lifting_zones.py`,
`welds.py`, `weld_cad.py`, `pccheck/stress.py`) · **0399** follow-ups (`setup_crane.py`, `ops_motion.py`, `__init__.py`
line, the test-mill STEPs) · **0359** assets P6 (`assets.py`, `assets_looks.py`, `ops_assets.py`, `ui_assets.py`,
`form_window.py`, `ui.py`, `ui_topbar.py`, `core/assets_use.py`) · **0358** assets P4 (`installer/`,
`tools/build_release.py`, `tools/release_tools.py`, workflows, new `assets_install` files, `ui_settings.py` Assets tab) ·
**0408** cable-lay sea side (`paths_sea.py`, `core/catenary.py`, `core/paths.py`, `paths.py`) → **0409** drum side ·
**0410** picker names (`ui_material_picker.py`, `core/material_labels.py`) · **0412** Lifting L7 (`lifting_plan*.py`,
`ops_lifting*.py`, `ui_lifting.py`, `core/dxf.py`, `core/pdf.py`, `core/lifting_drawing.py`, `core/lifting_sheet.py`) ·
**0350a** old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`,
`waycover.py`, `ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0413** house v1.0.2
(`core/house_scene.py`, `core/house_hash.py`, `core/house_snow.py`, the example house) · **0417** Blender study (no code).
**This wave (30 Nov):** 0416a checked format list (`core/compat.py`, `blender/compat.py`, new `core/compat_fields.py`,
`tools/compat_fields.py`) · 0419 save over a colleague (`project_name.py`, `project_lock.py`) · 0420 Learn copy
(`learning.py`, `ops_learning.py`, `core/assets_small.py`) · 0421 Client view lock 3 (`lock.py`, `context_menu.py`;
`measure.py` after 0381a) · 0422 animation edits 2 (`animation.py`, `ui_motion.py`, `ops_motion.py`; after 0399) ·
0423 left panel (`ui_left.py`, `lead_motions.py`, `house_import.py`; `workspaces.py` after 0350a) · 0424 lifting
clearance (`lifting_zones.py`, `core/lifting_zones.py`, `core/lifting_path.py`, `lifting.py`; after 0381a + 0412) ·
0425 built-in models clean (`lifting_model/`, `data/lifting/`, `tools/make_lifting_cranes.py`, `tools/make_test_loads.py`,
`clash.py`, `ui_clash.py`) · 0426 small points (`ops_export_mesh.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`,
`welcome.py`, `ops_demo.py`) · 0427 coolant change (`liquid.py`, `ops_liquid.py`, `longjob.py`) · 0428 model-update
names (`reimport.py`) · 0429 workspaces small (`quiet.py`, `ops_workspace.py`, `core/functions.py` workspace lists) ·
0430 3D page clicks (`web3d.py`, `web/fr_page.js`, `ui_web3d.py`; after 0382) · 0431 children walks (`linkages.py`,
`section.py`, `fade.py`, `sequence.py`, `remove.py`, `joint_show.py`, `house_bake.py`, `doublearm.py`, `coolant.py`,
new `tree_maps.py`) · 0432 grille (`finishes.py`, `core/finishes.py`) · 0433 spindle run-up (`core/gcode.py`,
`ui_gcode.py`; `gcode.py` after 0350a) · 0434 learning-set framing (`tour.py` sets; after 0413) · 0435 PC check orbit
(`pccheck/stress.py`, new `pccheck/orbit_child.py`; after 0381a) · 0436 AI user tests study (no code). **On Monday
30 Nov 0340** (import + looks: `importer/`, `build.py`, `core/part_types.py`, `core/cad_materials.py`, `ops_import.py`,
new `import_settings.py` / `core/import_options.py`; `reimport.py` additively, after 0428) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2). **When 0416a has merged:** a new saved field needs its line in
`tests/data/compat/fields.json` (`python3 tools/compat_fields.py --record`, then mark it) – before your claim.

---

## Report (filled in by the chat that did the task)

**Merged by 0464 in 0.2.303 (batch 1).**

**Chat / date:** worker session (Claude Code on the web), 30 Nov 2026. One independent reviewer subagent (Windows code,
read only); no writer subagents.

**What changed** (0418's 9 points):
1. `tests/data/toolbox/tbf-v0.2/` = tag `v0.2`, commit `7aa705c` (37 files, `PINNED.md` with SHA-256; `tbf-v0.1.1/` removed);
   `core/tbf/names.py`, `detect.py`, `types.json` copied (detect.py: the one marked line). A 0.1 job ends `bad-job`
   "written by an older tool (toolbox format 0.1) … Update the tool that sent it" (test).
2. `ensure_folder` → `ok / made / moved / newer`; `install()` raises `NewerFolder` on "newer" (nothing written). The inbox
   then watches nothing, asks again once a minute; the line "The other Toolbox tools are newer than this Fresing Render –
   update Fresing Render to take houses from House Planner again." in the status bar (once), the House panel (even with
   no job; header "update") and the installer.
3. `read_tool` / `all_types` / `send` / `take` / `detect` pass `OSError` on (try again). A held `.hpscene` is no longer
   `wrong-type`. A held manifest at reply time: the `.hpbake` is copied to `Documents\Fresing Render\House bakes\Waiting
   to be sent\<job>` before the temp folder goes, the job stays `working` "Sending the bake back to House Planner …",
   every look sends again (once), the panel's last line follows. Only a `ValueError` keeps it in Documents – and a reply
   still held after 30 min (`REPLY_GIVE_UP`, my addition so a job never stays `working` for ever).
4. `_adopt` / `_others` / `_watch_others` gone: `unfinished()` + `take_up()` (the reference's `.taking-up` lock, re-read,
   stale lock after 60 s) at the first look and once a minute; a left `working` ends `failed` "closed while it worked"
   (`cancelled` with a cancel.json), a left `waiting` is asked again. `mine` = not in the Client view; `look(busy,
   hold=lock.ON[0])` (lock.py only read): no claim, no take-up; the House panel says "Leave the Client view to bake the
   house waiting", the status bar once per job.
5. Held jobs (waiting, working, sending) rewritten every 2 min; every status write reads the status first and never
   writes over a final one (`_put`, also for the kept writes of W3); `one_line` cleans control characters and lone
   surrogates as the reference does.
6. P20 `bad-job` at once (`SHORT_WAIT`, `NotReady` gone); P21 `cancel.json` before taking → `cancelled`; NFC + "same in
   capitals" in `take` and `send`; the bake's file name avoids device names (`toolbox_inbox.bake_name`, so
   `house_import.py` – 0423's – is not touched).
7. `job_age` (P25: never the folder's date); `delete_job` = job.json first, nothing else when it cannot go – in
   `Inbox.clean`, `uninstall()` and both `Uninstall-FresingRender.ps1` (each inbox job's job.json, then the folder).
8. `remove_alive` and the `atexit` hook gone; the tests that expected the delete replaced by "alive.json stays".
9. New `tests/test_toolbox_v02.py` (35 tests, one per point); `test_toolbox.py`, `test_toolbox_independent.py`,
   `test_toolbox_pinned.py`, `test_toolbox_blender.py` moved to 0.2 (only what 0.2 changes on purpose; the checker
   filter for a final job's deleted files dropped – P30); `tools/ci_toolbox_windows.py` (short file = bad-job at once),
   `tools/ui_test_toolbox.py` (cancel.json 0.2), `tools/ci_windows_install.ps1` (uninstall with a job in the inbox).
   Guide "A house from House Planner by itself": sending later, update both on the same day, the Client view, two
   windows. THIRD-PARTY-NOTICES (both copies) name v0.2.

**Tested and measured** (4-core web machine, Linux, Blender 5.2.3 as a Python module): the five toolbox test files
202 passed (~45 s); PC check line `house.toolbox` OK (sent back, 470 KB, 27 s); `tests/test_tour.py -k house` 2 passed
(5 min); `test_installed_apps`, `test_uninstall_shortcut`, `test_about`, `test_user_guide`, `test_functions` green.
Not run here: Windows (the uninstaller and `ci_toolbox_windows.py` run on GitHub's Windows job).

**Independent review (Windows code):** no blocker. Fixed from it: `uninstall()` gave up the order when the inbox could not
be listed (now: nothing removed, False); `delete_job` unlinks job.json without a `stat` first; one test assert proved
nothing; the Windows CI uninstalled an empty inbox. Left as notes: a `job.json` held during the Windows uninstall is not
tested on the runner; `_remove_tree` is recursive (a folder nested hundreds deep stops one clean-up, no crash); a
`.taking-up` that is a folder is never stale (as the reference).

**Open points / follow-up tasks:** the 0.1 wish "comes back in N min" after a restart (a job waits up to 5 min before a
new start takes it up) – for 0.3, as 0418 said.

**Runs:** a lane run (cancelled by the next push while still queued), one `[full run]` green (run 46336225744, 30 jobs, 6.1 h
wall time in a busy queue). Merge pending: the version claim is held by 0416a (since 08:39; its catch-up run was cancelled
at 10:21 and its branch has not moved since). `main` merges into this branch without conflicts (checked 30 Nov 09:0x).
**Shared with 0413 / 0358:** neither had merged by then. Mine touches only 0413's two test lines that name the house
sample's folder (`tests/test_toolbox.py`, `test_toolbox_blender.py`: `hsf-v1.0.1`), and none of 0358's lines in the
installer and uninstaller. Whoever merges second keeps both.

**Owner's check:** update House Planner and Fresing Render **on the same day**. Then in House Planner send one house to
Fresing Render; in Fresing Render 5 Scene & Render > House from House Planner shows it with Bake now; press it; when
the panel says "Sent back to House Planner", House Planner shows the baked light. (If only Fresing Render is updated,
House Planner's house is refused "written by an older tool"; if only House Planner, the panel says to update Fresing
Render.)
