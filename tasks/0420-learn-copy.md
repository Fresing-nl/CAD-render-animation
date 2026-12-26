# 0420 – Learn: Open a copy gives a new project; Fresing projects first

**Who:** worker · **Status:** open – can start · **Branch:** `task/0420-learn-copy`
**Started by:** lead, 30 Nov 2026 (hunt 10 F2) · **Model:** Sonnet · effort Medium
**Area:** Learning – `blender/learning.py` (`project_copy` ~173), `blender/ops_learning.py` (`draw_lessons` ~380–433), `core/assets_small.py` (`copy_name` ~90), their tests, the guide's Learn section.
**Not:** `assets.py`, `assets_looks.py`, `ops_assets.py`, `ui_assets.py` (0359), the `assets.py` hook (0358), `tour.py`.

## Do

Hunt 10 rows **2** and 12 (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)).

1. **Row 2 – Open a copy never writes over saved work:** a second "Open a copy" of a Fresing project overwrote the copy
   the user saved (in a hidden settings folder). Make the copy an untitled project (Ctrl+S asks where, Documents\Fresing
   Render first) or a new numbered file in a folder the user can find – pick the clearer one, say why in the report.
2. **Row 12 – Fresing projects in sight:** in Fresing > Learn… (776 × 581) the "Fresing projects" list comes right under
   the lessons, the long sample list folds, titles are not cut. Titles with test words ("Coolant liquid – six checks")
   that live in `tour.py`: list them in the report for **0434** (do not edit `tour.py`).
3. Tests: Open a copy twice keeps the first saved copy; the list order; the pack-less case (no pack: as today).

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

**What changed:**
- Row 2: **Open a copy** now writes a NEW file in `Documents\Fresing Render\Learning projects` (`learning.project_copy`;
  `assets_small.numbered_name` adds "(2)", "(3)" … when the name is taken). Chosen over an untitled project because Blender
  cannot clear a loaded file's path from a script, and a numbered file in Documents is easy to find and cannot lose work.
  Tooltip and guide say so.
- Row 12: in the Learn window the **Fresing projects** list now comes right under the lessons; the long "More sample
  projects" list is a folded panel (closed at start). Titles in that list are clipped as before (44 characters).
- **For 0434 – titles with test words / cut titles** (from `tour.SETS`): "Coolant liquid – six checks" (liquid_lab),
  "Coolant liquid - 4th axis", "Coolant liquid - trunnion", "Import again and Up axis", "Round a frame, back to CAD",
  "A hose avoids a block, a route shaped by hand" (45), "Hoses, a chain and a cable drawn by clicking" (44),
  "Set up a crane – the KB-20 from its bare STEP" (45, cut at 44), "Lifting plan – crane, load, hook and rigging" (44),
  "Lifting plan – a crane made from numbers", "Tensioner tracks and a belt", "Served cable look". `tour.py` not edited.

**Tested and measured** (4-core web machine, test pack): `tests/test_assets_small.py` (25 + new: second copy keeps the
first saved copy, `numbered_name`, list order), `test_user_guide`, `test_functions`, tooltip report. Not looked at in a
picture of the real window (no graphics card).

**Open points / follow-up tasks:** `functions.py` `changed=` stamp for `learn.fresing_projects` is set with the version
at the catch-up. Owner's check: Fresing > Learn… – "Fresing projects" is right under the lessons, the sample list is
folded; press Open a copy, change something, Ctrl+S, open the copy again from Learn: a second file "… (2)" opens and
your saved one is still in Documents\Fresing Render\Learning projects.
