# 0454 – Sales small points: 3D page words, phone sheets, demo, My usage

**Who:** worker · **Status:** open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:** `task/0454-sales-small-points`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 1: B2 G5, G6, G7; + wave 2: B6 rows 4, 6) · **Model:** Sonnet · effort Medium
**Area:** `blender/ui_web3d.py` (~65), `web/fr_page.js` (the phone sheets), `blender/demo_park.py` (the stage that saves "Park at night"), `blender/ops_demo.py` (`demo_make` / `demo_open`), `blender/usage.py`, `blender/ui_usage.py`, their tests; `core/web3d_env.py` (after 0430, only if point 7 finds a fault).
**Not:** `web3d.py` (0430), `workspaces.py` (0350a / 0429 / 0423).

## Why

The rest of the sales helper's rows: a grey Film tick with no hint what to do, phone sheets covering half the crane, a
saved scene called "Park at night" that renders daylight, "Demo project" that offers to make the demo again instead of
opening it, and two My-usage rows that looked wrong (both seen once – repeat first).

## Do

Rows: `tasks/0440-ai-user-tests-b2.md` rows 12, 15, 18, 21, 22, 23.

1. **Row 15:** the grey Film tick says what to do: "pick an animation whose camera moves (6 Animation), then Build &
   play first".
2. **Row 23:** on a phone the Motions / Saved views sheets are at most ~40 % high, or the model is framed above them.
3. **Row 12:** the demo saves the night weather into "Park at night" (or names the scene after its camera only). A
   changed demo `@stage`: say so in the report – the lead asks the owner to run the private kit's workflow.
4. **Row 18:** "Demo project" opens the demo of this version when it is there; Make is offered beside it.
5. **Rows 21, 22 (seen once – repeat first):** favourites bar in every workspace; F12 / Make-window renders counted
   under "Render & export". If they do not repeat, write "not repeated" and change nothing.

**Wave 2 (lead 30 Nov 13:xx) – rows from the AI user tests B4–B6** (repeat case, cause and files in each row):

6. **`tasks/0457-ai-user-tests-b6.md` row 6:** the 3D page window's "Build & play first" builds (run it in the main window, as `form_window` does
   for its OK) or says why not.
7. **`tasks/0457-ai-user-tests-b6.md` row 4:** first a repeat: the PC-check line `web3d.under` on the "Sea cable from vessel" project. Only if the
   page lacks the cable and seabed here too, fix it in `core/web3d_env.py` (0430's until it merges – this task waits
   for 0430 anyway); otherwise an "Owner's check" line (his graphics card).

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

**Chat / date:** Claude Code on the web, Sonnet, 2–3 Dec 2026.

**What changed (0.2.329):**
- Row 15: the grey Film line says what to do. Row 6: new `fresing.web3d_build` (runs the build in the main window, or says "make an animation first"); the window's button uses it (why the old one did nothing was not traced).
- Row 23: phone sheets (Motions, Saved views) at most 40 % high – in `web/fr_player.js` (the brief said `fr_page.js`).
- Row 12: `demo_park.py` stage `shot_night` now saves "Park at night" with the night weather (day weather put back after). **A changed demo `@stage`: the lead asks the owner to run the private kit's workflow.**
- Row 18: new `fresing.demo_project` (opens the demo of this version if made, else the Make window); start screen shows it with "Make again" beside it; the function `help.demo` and its clicks use it.
- Row 22: repeated – real fault: Render picture / Render this view counted under "Scene & surroundings"; now "Render & export" (`STAGE_OF_FUNCTION`). "Time saved without a number" left (renders have no manual estimate).
- Row 21: **not repeated** – a pinned favourite stays in every workspace that shows it (Sales too); nothing changed.
- Row 4 (B6): repeated with the PC-check line `web3d.under` on the sea-cable test model: it passes (page has seabed, box, soil). `core/web3d_env.py` unchanged; the owner's own "Sea cable from vessel" project could not be tried here.
- Guide (Film, phone, demo, Park at night), CHANGELOG, `help.demo` stamp.

**Tested and measured** (4-core web machine, no graphics card): new tests – `test_web3d_panel.py` (Film line, build button, phone CSS), `test_usage_blender.py` (render stage – fails on old `main`; favourites in workspaces), `test_demo_project.py` (Demo project opens), `test_demo_project_park.py` (night scene; demo made here in 66 s). PC check `web3d.under` OK. Full suites on GitHub green.

**Runs:** 2 – the `[full run]` (green after a long queue) and the catch-up; main fast-forwarded once more after a task-list-only merge.

**Owner's check:** (1) on your PC: Saved scenes > "Park at night" > Use > Render image – dark with lights (needs the private kit rebuilt); (2) open a project, Make > 3D page > Build & play first – it builds; (3) the sea-cable project: Make > 3D page > As in the project > Export – the page shows cable and seabed (graphics card); (4) start screen > Demo project opens the made demo; (5) a phone: Motions sheet leaves the model visible.

**Open points:** row 21 not repeated; row 22's "Time saved" number; row 4 only on the test model.
