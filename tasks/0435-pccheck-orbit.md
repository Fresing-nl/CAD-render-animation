# 0435 – PC check: "Stress model: turning the 3D view"

**Who:** worker · **Status:** running (1 Dec) · **Branch:** `claude/relaxed-bell-43d4pz`
**Started by:** lead, 30 Nov 2026 (0415 V1) · **Model:** Opus · effort Medium
**Area:** PC check – `pccheck/stress.py`, new `pccheck/orbit_child.py`, `pccheck/checks.py` (`MIN_LINES_*`, additively), their tests, the guide's PC-check table.

## Do

0415 **V1** (`tasks/0415-stress-view-speed.md`, section "PC-check line for the owner" – the spec; prototypes on
branch `task/0415-study-view-speed`, `tasks/0415/`).

1. **`stress.orbit`** as specified: the imported project saved, a second Blender **with a window** (`--app-template
   fresing_render`, `FRESING_NO_WELCOME=1`, `FRESING_NO_USAGE=1`, 1920 × 1080) runs `orbit_child.py`; 3 warm-up
   pictures, 60 pictures turned 3° each with a pixel read-back (never `DRAW_SWAP`), 20 with overlays off; metrics
   "turning" pictures/s, ms per picture, first picture s, objects, triangles, renderer, backend; limit ~15 pictures/s;
   `gpu_optional` (GitHub: 10 pictures, no mark); a hung child closed after 3 min.
2. **`stress.solid`** relabelled "F12 pictures/s (Workbench render)" with `what` / `shows` saying it times renders.
3. Windows-only paths (starting the child on Windows) get the independent review of CLAUDE.md section 6.
4. Owner's check: PC check > Stress on his PC – the new line's number (0415 expects ~25–50 pictures/s).

## Done when

- [ ] Every point done, or a report line saying why not
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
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

**Chat / date:** Claude Code on the web (Opus, effort Medium), 1–2 Dec 2026. Branch `claude/relaxed-bell-43d4pz` (the
session's own branch name instead of `task/0435-…`).

**What changed:**
- **`stress.orbit` "Stress model: turning the 3D view"** (`pccheck/stress.py`, new `pccheck/orbit_child.py`), as 0415's
  spec: the imported Normal project saved as a copy in the work folder, the app started once more **with a window**
  (same program – Blender or "Fresing Render.exe" –, `-p 0 0 1920 1080 --app-template fresing_render`,
  `FRESING_NO_WELCOME=1`, `FRESING_NO_USAGE=1`); the child waits for its first drawn 3D view + 2 s, Solid view, View all,
  3 warm-up pictures, **60 pictures turned 3° each** (`wm.redraw_timer` DRAW + one pixel read back in a POST_PIXEL
  handler, never DRAW_SWAP), 20 with overlays off, a still redraw; answer JSON (written as `.part` + rename with
  retries), then it quits; the PC check closes a child that has not answered after 3 min, and Cancel closes it too.
  Numbers: turning pictures/s, per picture ms, slowest 10 %, overlays off, still redraw, first picture s, start to
  answer, view size, objects, triangles, renderer, backend. **Slow below 15 pictures/s** – a new metric "slow below"
  that `core.compare` judges (`core.rate_too_low`, additive); without a graphics card 10 pictures and no mark.
  `core.metric_text` now also prints short text numbers (renderer, backend) in the text block.
- **`stress.solid`** renamed "Stress model: Solid view as F12 renders", its metric "F12 pictures/s (Workbench render)",
  `what` / `shows` / result text say it times renders, not the 3D view.
- Guide (PC check > Stress): the second window that opens and closes by itself, how the turning line is judged, the
  Solid line is F12 renders. No new button, so no tooltip / tour stop / Full PC-check line; `help.pc_check` `changed=`.
  Stress lines are not counted by `MIN_LINES_*` (`ci_stress.stress_line_count` reads them from the source).
- Tests (`tests/test_stress.py`, +7): line order and texts, the command line and environment, a child that answers,
  a hung child closed (process gone), a child that stops without answering, the numbers and the slow mark, a real
  windowed Blender turning a 60-cube scene (runs where Blender 5.2.3 + xvfb are, skipped elsewhere).

**Independent review (Windows, section 6):** a subagent that did not write the code read it for Windows. One real
fault, fixed: a refused rename of the answer (a virus scan holding the new file) ended the child's timer before it
scheduled its quit, so the window would stay 3 min and the line would say "no answer". Checked fine: CREATE_NO_WINDOW
(hides only a console, the Blender window shows), a window from a background parent, paths with spaces / accents,
`proc.kill` reaches the real program, no "save changes?" on `quit_blender` from a script, the project lock and backups.
Accepted, not changed: on a 1080p screen Windows fits the window into the work area (the view size is in the numbers);
the child uses the same settings folder as the app, so its quit replaces Blender's `quit.blend` (Recover Last Session).

**Tested and measured** (4-core web machine, no graphics card, llvmpipe software drawing – compare forms, not PCs):
- `tests/test_stress.py` 21 passed (incl. the real windowed child: 60 cubes, 10 + 10 pictures).
- Whole Stress mode in the real app, small model (`tools/ci_stress.py --small`): **18 OK, 0 failed** in 159 s;
  `stress.orbit` 13.3 s – 3.71 pictures/s (270 ms each), overlays off 4.26, first picture 1.06 s, 1,644 objects, 0.76 M
  triangles, OPENGL; `stress.solid` 28.0 s, 0.5 F12 renders/s. The child shows up as a "helper program" in the line's
  memory numbers (+1.1 GB): expected, it is a second Blender.
- 400 spheres (0.38 M triangles) by hand: 4.45 pictures/s, child 10 s, start to answer 16 s.
- The full model was not run here (about an hour on this machine; 0415 measured 0.77–0.79 s per turned picture here).

**Version:** 0.2.320 (2 Dec 2026).

**GitHub runs:** 3 – lane runs while building, one `[full run]` green (run 46775394570, 279 min end to end: the queue was full), then after the claim (waited ~3.5 h behind tasks 0434, 0422, 0342, 0446, 0448) the merge of `main` + version: a hand-settled conflict in `tests/test_stress.py` (main's new `stress.sea` next to `stress.orbit`) made it run full – green (run 46838002443, 34 min). No red run.

**Owner's check:** on your PC, **Fresing > Tools and checks > PC check… > Stress > Start**. After the import a second
Fresing Render window opens, turns the model by itself for a few seconds and closes – leave it alone. In the text block,
the line **stress.orbit** gives **turning … pictures/s** (0415 expects about 25–50; below 15 it is marked slow) and
**renderer** should name the RTX 3090. Send the text block to the lead.

**Open points / follow-up tasks:**
- 0341 and 0381b can now measure `stress.orbit` before / after (their briefs ask for it); 0469 may add its Stress line.
