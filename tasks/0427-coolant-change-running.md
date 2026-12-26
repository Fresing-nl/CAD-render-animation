# 0427 – Coolant: a Flow or Detail change during the work-out restarts it

**Who:** worker · **Status:** running · **Branch:** `task/0427-coolant-change-running`
**Started by:** lead, 30 Nov 2026 (hunt 10 F9) · **Model:** Sonnet · effort Medium
**Area:** Machining (coolant) – `blender/liquid.py` (`settings_changed` ~1371, `_start_timer` ~1095), `blender/ops_liquid.py` (modal ~100), `blender/longjob.py` (`undo_note` ~20), their tests.
**Not:** `core/gcode.py`, `ui_gcode.py` (0433), `coolant.py` (0431).

## Do

Hunt 10 row **9** and row 25's undo note (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)).

1. A Flow or Detail change while the coolant liquid is being worked out cancels it and starts again at once (or right
   after the running step) – never "worked out in 59 s" for a result that is then dropped; the status line stays true.
2. The Ctrl+Z note "press Cancel (or Esc) first" says what really stops it now (Esc no longer does).
3. Tests: hunt 10's hC case (tour set "liquid", Draft, Build & play, change Flow); the message.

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

**Merged by 0464 in 0.2.304 (batch 2).**

**Chat / date:** Claude Code on the web, Sonnet · Medium, 30 Nov 2026

**What changed:** A Flow or Detail change (any liquid setting) while the liquid is being worked out now stops that work-out
and starts a new one at once with the new setting (`liquid.settings_changed` sets `restart` + `cancel`; the modal in
`ops_liquid.py` stops without the "not worked out (stopped)" warning, no "declined" mark, and asks `liquid.request`).
A change during the very last step is caught too (no "worked out in N s" for a dropped result). The Ctrl+Z note for the
liquid now says "press Cancel first" (`longjob.undo_note(esc=False)`); the other long jobs keep "Cancel (or Esc)".

**Tested and measured** (4-core web machine): `tests/test_liquid_esc_flow.py` (2 new tests: the restart, the note) and
`tests/test_fixes_0120.py` green locally; one `[full run]` green on GitHub (run 46327982574; it took 390 min start to end,
queued behind other tasks). The real tour-set "liquid" Build & play + Flow change (hC) was not run by hand; the modal path
is tested with the operator's own `modal`.

**Open points / follow-up tasks:** none. **Owner's check:** tour set "liquid", Draft, Build & play, and while the
coolant works out change Flow: the status must say it is working again from 0 %, never "worked out" for the old setting.
