# 0433 – Spindle run-up in the cycle time

**Who:** worker · **Status:** open – can start · **Branch:** `task/0433-spindle-runup`
**Started by:** lead, 30 Nov 2026 (0414 G5) · **Model:** Sonnet · effort Medium
**Area:** Machining (G-code) – `core/gcode.py`, `blender/ui_gcode.py`, `blender/props.py` (one setting, additively), the guide's cycle-time section; `blender/gcode.py` **only after 0350a has merged**, and only if the bake needs it.
**Not:** `liquid.py` (0427), `toolchange.py` (0350a).

## Do

0414 **G5**: point **10** (`tasks/0414-open-points-recheck.md` (section "The 22 points")): every M3 / M4 / speed change takes 0 s, so a program with 10 tool changes runs
10–50 s faster in the app than on the machine.

1. A **spindle run-up time** setting (s, per machine) used for M3 / M4 / S changes in the cycle time.
2. The animation: a project never changes by itself (CLAUDE.md 6) – new projects use the run-up, a project saved
   before keeps 0 s until the user sets it. Say in the report how you did it.
3. Tests: cycle time with and without run-up; an old project's timing unchanged.
4. If 0416a has merged: the new field in `tests/data/compat/fields.json` as a choice.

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

**Chat / date:** Claude Code on the web (Sonnet), 30 Nov 2026

**What changed:** New setting **Spindle run-up (s)** (4 Motion > CNC machine > Machine, under "Speed up and slow down"; 3 s
for a new project). Every M3 / M4 / S change now takes that long in the cycle time and in the video (the axes stand still
meanwhile; M5 takes no time). `core/gcode.py`: `read(runup=)` gives the SPINDLE move its duration, `plan_accel` stops
the axes for it. `props.py` (`spindle_runup`), `ui_gcode.py` (one row), `blender/gcode.py` (`runup_of`, `read_program`
passes it and keys the cache on it), the guide's CNC chapter, `core/functions.py` `changed=` stamp.
**Old projects (point 2):** like 0103's acceleration switch, one small load step (`gcode.upgrade_runup`, handler
"spindle run-up"): a file without the mark `fr_runup_v` that already has a CNC machine gets 0 s; every save stamps the mark
(`gcode.stamp_runup` in `_before_save`), so a project made with this version keeps its 3 s. Note for 0350a: it removes
`upgrade_accel`; this one is separate and stays until the baseline.
**Test set-ups:** the liquid test models (`liquid.set_up_test_model`, `set_up_test_rotary`) set the run-up to 0 – their
numbers were fitted without it (FIT shrinks the cut when 3 s go to the spindle); `tests/test_gcode.py` `set_up` too.

**Tested and measured** (4-core web machine, test mill): `tests/test_gcode_accel.py` (4 new: run-up adds N x 3 s, 0 changes
nothing, the axes stop for it, the schedule in real time), `tests/test_gcode.py` (1 new: cycle time +6 s for a start and
a change; an old file gets 0 s, a new one keeps 3 s). Local: gcode, doublearm, toolchange, coolant-liquid tests green.
Runs: 3 full runs – the first found 2 faults of mine (a project made this version lost its 3 s after save + open; the
liquid test models), the second 1 more (the rotary liquid model); the third is green. An expectation, not measured on a
machine: real spindles take 1–5 s, so 3 s is a guess – the owner sets his own.

**Open points / follow-up tasks:** 4 (`fields.json`): 0416a had not merged – add the field `spindle_runup` when it has.
No tour stop / PC-check line: the existing acceleration stop and line do not cover a spindle; a program-length check
is in the pytest above. **Owner's check:** open a project with a G-code step, 4 Motion > CNC machine > Machine: set
Spindle run-up to 0 and to 3 s – the step's time in 6 Animation grows by 3 s per tool change.
