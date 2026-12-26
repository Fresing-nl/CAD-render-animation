# 0462 – CNC: Check keeps the built animation; panel words

**Who:** worker · **Status:** open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:** `task/0462-cnc-check-words`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 2: B5 rows 3, 9, 13, 14) · **Model:** Sonnet · effort Medium
**Area:** `blender/ops_doublearm.py` (`invoke` ~218), `blender/rotary.py` (`start_check` ~546), `blender/ui_gcode.py` (Details, Coolant lines), `blender/ui_machining.py`, `blender/ops_toolpath.py`, their tests.
**Not:** `gcode.py` (0461), `animation.py` (0422), `ui_left.py` (0423 / 0449) – if the left panel's "74.7 s, 1868 frames" line needs a change, leave it for the report.

## Why

Check on the double-arm changer and on the rotary axes quietly takes off the built animation (on purpose since
bug hunt 0068 row 11) and nothing builds it again: 4 Motion then says "No animation built", the machine stands still,
while the left panel still shows the old length (`tasks/0456-ai-user-tests-b5.md` row 3, 3 of 3). Plus three small CNC panel points.

## Do

Rows: `tasks/0456-ai-user-tests-b5.md` rows 3, 9, 13, 14.

1. **Row 3:** after Check has played, the built animation comes back (build again, or keep the keys aside and put them
   back); if that is not possible, Check says first "Check takes off the built animation – Build & play again" and
   offers it.
2. **Row 9:** the Program Details lines and the Coolant lines wrap (`ui.wrap` / `hint`), no "…".
3. **Row 13:** a toolpath with Flood (M8) while the machine's Coolant is off says where to turn it on; "Show its step"
   opens 6 Animation at that step; one move count in the step and the panel.
4. **Row 14:** next to "Air: on 1 time": "M7 = mist (air with drops)".

## Done when

- [ ] Every point done, or a report line saying why not (rows from the reports: say "row N: fixed / not a fault /
      left, because …")
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [ ] A test per fixed row that fails on today's `main` and passes on your branch (name it in the report)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line (what he looks at on his PC)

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

**Running beside it (30 Nov 13:xx – check `git branch -r` and `tasks/MERGING.md` first; a task below that has
merged frees its files):** **0419** holds the claim for 0.2.299 (`project_name.py`, `project_lock.py`) · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting*.py`,
`welds.py`, `weld_cad.py`, `decals.py`, `pccheck/stress.py`) · **0350a** old-project cleanup (`gcode.py`,
`toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`, `props.py`) ·
**0358** assets P4 (`core/locations.py`, `about.py`, `assets_install.py`, `ui_assets.py`, `ui_settings.py`, installer,
`tools/ci_*.py`, `tools/build_release.py`) · **0359** assets P6 (`assets.py`, `assets_looks.py`, `ops_assets.py`,
`form_window.py`, `ui.py`, `ui_topbar.py`, `core/assets_use.py`) · **0399** (`ops_motion.py`, `setup_crane.py`, test-mill
STEPs) · **0408** (`paths_sea.py`, `core/catenary.py`, `core/paths.py`) · **0410** (`ui_material_picker.py`,
`core/material_labels.py`) · **0412** (`lifting_plan.py`, `ops_lifting*.py`, `ui_lifting.py`, `core/places.py`,
`core/dxf.py`, `core/pdf.py`, `core/lifting_*.py`) · **0413** (`core/house_*.py`, the example house) · **0420** (`learning.py`, `ops_learning.py`, `core/assets_small.py`) · **0421**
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
`web/fr_page.js`, `demo_park.py`, `ops_demo.py`, `usage.py`, `ui_usage.py`)
**Wave 2 fix tasks (0459–0463, from B4–B6):** 0459 house looks (`logic.py` after 0381a, `ui_top.py` after 0423) · 0460 lead-motion step (`lead_motions.py` after 0423, `ui_motion.py` after 0422) · 0461 G43 (`gcode.py`, `core/gcode.py`, `core/toolchange.py` after 0433 + 0350a) · 0462 CNC Check + words (`ops_doublearm.py`, `rotary.py`, `ui_gcode.py` after 0433, `ui_machining.py`, `ops_toolpath.py`) · 0463 Save as (`project_name.py` after 0419). The wave-2 rows of 0422, 0445–0448, 0450, 0452–0454 stay in those tasks' files.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2). **0416a has merged:** a new saved field needs its line in `tests/data/compat/fields.json`
(`python3 tools/compat_fields.py --record`, then mark it) – before your claim.
**When 0438 has merged:** a claim with no push for 45 min and no run going is taken over by the next `--claim` – keep
pushing while you hold it.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, Sonnet, 2–3 Dec 2026. Released as 0.2.334.

**What changed:**
- Row 3: the tool-changer Check (double arm) and the rotary Check no longer leave the animation removed: the built animation is built again after the Check has played (also after Esc), with one line saying so.
- Row 9: the Program details window and the Coolant lines wrap (`wrap` / `hint`) instead of cutting off.
- Row 13: with Flood or Mist chosen and Coolant off, the toolpath panel says where to switch it on (`where('cnc_coolant')`); "Show its step" opens 6 Animation; the result line uses the step's own move count.
- Row 14: "M7 = mist (air with drops)" under the Air line when the code is M7.
- Guide: one sentence about Check. Function list: `changed="0.2.334"` on double arm, 4th / 5th axis, air, coolant, toolpath. No new tooltip, tour stop or PC-check line (no new buttons).
- Left alone as briefed: the left panel's "74.7 s, 1868 frames" line.

**Tested and measured** (name the machine and the model): 4-core web machine, test models of the doublearm / rotary / toolpath tests: tests/test_machining_fixes.py has tests for rows 3 and 13 (they pass on the branch; I did not run them on old main, so "fails before" is not checked); rows 9 and 14 are layout lines, not tested. 56 tests of the areas passed locally. GitHub: full runs green on both commits.

**Runs:** 3 full runs. The first [full run] had one job cancelled (suite 10) and one real-app timing flake (render stop, 3.66 s vs 3 s limit, not my code); the lead asked for a new [full run] after merging main, which was green; the version commit then ran full (not catch-up: main had brought core files) and was green. Version claim 0.2.334 after waiting ~1 h behind task 0453.

**Owner's check:**
1. In the app open the CNC test mill project, go to 4 Motion > CNC machine and click Build & play so the animation is built.
2. Click Check under Tool changes (double arm) and let it play. You should see the animation still built afterwards, with the line "Check took off the built animation; '<name>' is built again."
3. Choose Flood in 4 Motion > Milling > Make a toolpath with Coolant off: a grey line says where to switch Coolant on. Open Program details: lines wrap, nothing ends in "…".

**Open points:** none for this task; rows 9 and 14 have no automatic test.
