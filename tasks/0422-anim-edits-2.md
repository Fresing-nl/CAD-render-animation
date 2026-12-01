# 0422 – Animation keeps edits, round 2: joint rename, changed key counts, end frame, Forget

**Who:** worker · **Status:** open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:** `task/0422-anim-edits-2`
**Started by:** lead, 30 Nov 2026 (hunt 10 F4; + wave 2: B4 rows 7, 13, 14; B5 rows 4, 6; B6 rows 9, 11) · **Model:** Opus · effort High
**Area:** Motion (animation) – `blender/animation.py` (`_built_curves` ~458, `_stash` ~593, `_keep_edits` ~627, `_merge_keys` ~403, the message ~690, `bake` ~1596), `blender/ui_motion.py` (~1258–1265), `blender/ops_motion.py` (`anim_graph` ~1213, `_graph_area` ~1240, `anim_clear` ~1257, anim_build's message), their tests, the guide; `blender/props.py` (additive: the `update=` of `FRAnimBlock`'s timing).
**Not:** `joints.py` (0381a, then 0350a) – row 4 is fixed inside `animation.py`; `lead_motions.py` (0423).

## Do

Hunt 10 rows **4**, 15, 16, 18, 11 and row 25's "Build replaced …" message (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)).

1. **Row 4:** renaming a joint keeps the hand edit – key stored edits and prints by the **joint's id**, not the helper's
   name "Joint X (motion)". Edits stored under the old key in a saved project are read once (cheap) or dropped with the
   plain line – pre-baseline rule (CLAUDE.md 6).
2. **Row 15:** `_merge_keys` matches keys by frame when the counts differ (added / deleted / first key edited), keeps
   the ones the steps still give alike, and gives the true reason ("a lead motion moved the joint's start").
3. **Row 16:** a key kept beyond the end stretches `frame_end` to it (as G-code keys do), or one line says so.
4. **Row 18:** a "Forget" button on the hint row "Your own keys … come back at the next Build & play"; X's tooltip
   names only its own animation; the "Built · Space plays it again" line is right after an edit.
5. **Row 11:** Edit keys in the Graph Editor opens it at a size you can work with (maximised, or the strip tall while it
   is a Graph Editor); Back / Esc returns.
6. **Row 25:** "Build replaced your own change …" also in the message row, not only the status bar.
7. Tests: hunt 10's hC cases (module) for rows 4, 15, 16; the panel row for 18.
8. **0441 row 15 (lead, 30 Nov):** `ui_motion.py` ~462 / ~562 – the Cylinders' how-to says "Shift+click for several", the Mechanisms' "Ctrl+click": one way, **Shift** (as in the view).

**Wave 2 (lead 30 Nov 13:xx) – rows from the AI user tests B4–B6** (repeat case, cause and files in each row):

9. **`tasks/0455-ai-user-tests-b4.md` row 7:** a step's Duration change keeps a hand-moved key (matched by its time within the step and moved
   with it) or the message row says before Build that it goes – goes with point 2.
10. **`tasks/0455-ai-user-tests-b4.md` row 13:** while an animation is built, the joint's value field (4 Motion > Joints, `_value_row` ~33) is
    greyed with "Keys come from the steps"; its tooltip names the joint, never "fr_value". (Keying a joint by hand is
    an owner's pick, not here.)
11. **`tasks/0455-ai-user-tests-b4.md` row 14:** Edit keys in the Graph Editor shows the keys at once (filters set: the motion helpers shown, Only
    Show Selected off) and opens for a camera-only animation too – goes with point 5.
12. **`tasks/0456-ai-user-tests-b5.md` row 4:** a change to a step's start / duration / easing marks the built animation out of date (an additive
    `update=` on `FRAnimBlock` in `props.py` ~1385, as the G-code step's `step_changed` does): the Built line says
    "changed – Build & play", the Time test's old result goes, the clash check says it checks the animation built
    before the change.
13. **`tasks/0456-ai-user-tests-b5.md` row 6:** = point 3 (a kept key past the end) – add B5's case to its test.
14. **`tasks/0457-ai-user-tests-b6.md` row 11:** the Camera step's warning line under "Use selected" keeps its place (empty when there is nothing
    to say), so the rows below do not move (`_draw_camera_step`); the same in Move / turn.
15. **`tasks/0457-ai-user-tests-b6.md` row 9:** a click in the Joint drop-down that leaves the field empty – **only after the owner's PC check says
    it happens there too** (it may be the test driver); otherwise a report line.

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
