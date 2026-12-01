# 0423 – Left panel stays still; Client view play button; in-use line; no house walk per draw

**Who:** worker · **Status:** open – can start · **Branch:** `task/0423-left-panel-still`
**Started by:** lead, 30 Nov 2026 (hunt 10 F5 + 0415 V3) · **Model:** Sonnet · effort Medium
**Area:** Left panel – `blender/ui_left.py` (`FRESING_PT_left_quick.draw` ~410, `play_button` ~339, `client_play`), `blender/lead_motions.py` (`BUILT_OFF` ~169, `took_off` ~194, `rebuild` ~255), `blender/house_import.py` (`has_house`), `blender/workspaces.py` **only after 0350a has merged** and only if the top card's call sits there, their tests, the guide's left-panel picture.
**Not:** `animation.py` (0422), `lock.py` (0421 – Space), `project_lock.py` (0419), `ui.py` (0359).

## Do

Hunt 10 rows **14**, 19, row 25's `BUILT_OFF` words, 0419's in-use line (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)); 0415's **V3**
(`tasks/0415-stress-view-speed.md`).

1. **Row 14 (0380 row 20, still open):** the message row has a fixed height (2 lines, the rest in its tooltip); the
   "… hidden" row is always drawn; Workspace and the Learning hub never move when a message comes or goes.
2. **Row 19:** the Client view play button reads whole words (not "Back to sta…"); `fr_lead_rebuild` is cleared when
   the animation is built again (seen from `lead_motions`), so a saved file does not keep a stale flag.
3. **In use (0419):** "In use by <name>" on the message row in every workspace – call 0419's function if it has merged,
   else read `project_lock.other_user()` (do not edit `project_lock.py`); a stale message saved with the file is not
   shown as current.
4. **Row 25:** the `BUILT_OFF` text in plain words.
5. **V3:** the top card's `house_import.has_house` from a mark set at the house import and cleared when the house goes,
   instead of walking all objects at every draw – before / after on the stress model (0415: 15–19 ms per redraw).
6. Tests: the panel's draw with a long and a short message gives the same rows; the flag after a rebuild.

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

**Merged by 0464 in 0.2.306 (batch 3).**

**Chat / date:** Claude Code web, Sonnet, 30 Nov 2026

**What changed:** (1) Row 14: the message row in the left panel is always 2 lines high (longer text ends in "…", whole in the tooltip of the button beside it); the "… hidden, in use" row under Workspace is always drawn. (2) Row 19: the Client view's button reads "Back to start"; a stale `fr_lead_rebuild` is dropped when the animation is built again (`lead_motions.set_aside` / `took_off`). (3) "In use by …" on the message row in every workspace (reads `project_lock.warning()`, 0419 had not merged); a message saved with the file is not shown as current (`ui_left._LOADED`, a load_post handler). (4) Row 25: `BUILT_OFF` in plain words. (5) V3: `house_import.has_house` reads the scene mark `fr_house_root` (set at import, cleared by `remove`; a project without it is walked once per session) – listed as derived in `fields.json`. Guide: message row paragraph + the BUILT_OFF quote.

**Tested and measured:** `test_lead_motions.py` (3 new), `test_house_blender.py` (1 new), `test_left_folds.py`, allow-list test locally; GitHub full run 46437517340 green. Runs needed: 3 – the first red on the allow-list limit (154: my new `fresing.left_message` info button; I did not raise the limit – it stays off the allow-list, a greyed button still shows its tooltip), the second red because 0416a's `fields.json` needed `fr_house_root` (found after merging main), the third green. No before/after timing of `has_house` (no stress model on this machine; 0415 measured 15–19 ms per redraw).

**Open points / follow-up tasks:** the left-panel guide picture was not regenerated; no tour stop / PC-check line / `changed=` stamp added. **Owner's check:** in the Client view, move a lead motion on a built animation: the button where Play stood must read "Back to start" whole (not cut off); with a long message the panel below it must not move.
