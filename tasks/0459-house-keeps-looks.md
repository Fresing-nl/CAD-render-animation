# 0459 – A House Planner house keeps its looks at a machine import

**Who:** worker · **Status:** open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:** `task/0459-house-keeps-looks`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 2: B4 rows 1, 23) · **Model:** Opus · effort Medium
**Area:** `blender/logic.py` (`sort_plan` ~118, `apply_rules` ~141), `blender/ui_top.py` (the What's next line), their tests; reads `house_import.parts` only.
**Not:** `house_import.py` (0423) – read it, do not edit; `ops_import.py` (0444, then 0340) – if `finish_import` ~55 needs a line, leave it for the report and say so.

## Why

Sanne imported the architect's House Planner house, then a crane: **every one of the house's 52 parts** lost its
look (plaster, brick, oak → "Covers & panels", "Unsorted", "Glass parts" …) and the house rendered as a white box. Every
import sorts every part in the project. Lost work the user did not cause – row 1 in `tasks/0455-ai-user-tests-b4.md` (picture
`tasks/0455/r1_house_white_after_second_import.jpg`).

## Do

Rows: `tasks/0455-ai-user-tests-b4.md` rows 1 and 23 (repeat case, cause, files in the row).

1. **Row 1:** sorting (after an import, "Sort parts into groups…", a rule set) leaves the house's parts out
   (`house_import.parts`); a house part keeps its House Planner material through any later import or model update.
2. **Row 23:** after a House Planner import, What's next gives house advice (camera, a machine next to it) – no
   "3 Looks > Sort parts into groups".
3. Test: the sample `.hpscene` + a STEP import keeps every house material (the row's 52-of-52 repeat as the test).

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

**Chat / date:** Claude Code on the web, 1 Dec 2026.

**What changed:**
- **Row 1: fixed.** `logic.sortable_parts(scene)` = every part but a House Planner house's (`house_import.TAG == "part"`).
  `sort_plan` (and so `apply_rules`, every import's first sorting, a model update, rule sets), `refresh_group_materials`
  (paint schemes, look upgrades) and `parts_in_group` use it: a house part is never put in a group and keeps the
  material House Planner gave it. `ops_import.py` and `house_import.py` untouched (no line needed there).
- **Row 23: fixed.** What's next (`ui_top.next_step`): with only a house in the project it says "5 Scene & Render >
  House from House Planner – pick a moment and a camera view, then Render image; a machine next to it: Import STEP…,
  the house keeps its own looks" and opens that panel. With a machine next to it the usual steps come back (sorting
  now touches only the machine).
- Guide: What's next paragraph + a "machine next to the house" bullet in House from House Planner. Function list:
  `panel.next` and `house.import` `changed=` the new version.
- No new PC-check line or tour stop: no new function; the pytest covers the case (a tour stop would need a STEP in the
  house set).

**Tested and measured** (4-core web machine, sample house of house-scene-format v1.0.2 + test crane):
- `tests/test_house_keeps_looks.py` (new, 2 tests): on today's `main` both fail – "52 of 52 house parts lost their
  look" (the row's exact count) and the Sort advice; on the branch both pass. The crane is still sorted, group counts
  = its parts only.
- Locally also `test_blender`, `test_fixes_0120`, `test_material_picker`, `test_queue_schemes`, `test_house_scene`,
  `test_rule_sets`: 172 passed.

**Runs:** 2 test runs: one `[full run]` (green, run 46773199468), one catch-up after the version claim that ran full because `main` brought core files (green, run 46827705874). No red run. The claim was held by 0397, 0470, 0342 and others for about 4 h before 0459 got 0.2.318.

**Owner's check:** In a new project: File > Import House Planner scene… (the example house), then 1 Import > Import
STEP… (any machine), then 3 Looks > Sort parts into groups. Switch the view to Rendered: the house keeps its plaster,
brick and wood; only the machine's parts are in the groups. Before the STEP import, What's next (left panel) points to
House from House Planner, not to Sort parts.

**Open points:** A project saved before this version whose house already lost its looks stays so – import the house
again (it replaces it, same ids). No subagents ran (small change; independent review skipped: no Windows code).
