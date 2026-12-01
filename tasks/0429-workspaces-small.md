# 0429 – Workspaces and quiet window small points (Back, Animator's functions, newer project)

**Who:** worker · **Status:** running · **Branch:** `task/0429-workspaces-small`
**Started by:** lead, 30 Nov 2026 (hunt 10 F11) · **Model:** Sonnet · effort Medium
**Area:** Workspaces – `blender/quiet.py` (`KEEP` ~983 / ~1012, `render_info` ~501, the File menu), `blender/ops_workspace.py` (the pick, ~153), `core/functions.py` (`TASK_WORKSPACES` ~118–135 only), `blender/workspaces.py` **only after 0350a has merged** and only if `take_in` must change, their tests, the guide's workspace table.
**Not:** `ui_left.py` (0423), `lock.py` (0421).

## Do

Hunt 10 rows **17**, **23**, parts of 24 and 25 (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)).
**Owner's pick 30 Nov (row 23):** Animator and Video producer get the Vessel at work step (`animation.vessel_step`), the
3D page and Film (`web.export`, `web.film`) and the weather extras as functions (night lights, lightning, mist, hail,
heat).

1. **Row 17:** Fresing > Back to the Fresing window returns to the workspace the user left for Full access (store it
   when the Workspace list switches), as its tooltip promises.
2. **Row 23:** as picked; the guide's workspace table and the function list follow.
3. **Row 24:** a newer project (look-only) does not offer "Switch to theirs: …" in the Workspace list; Render this view's
   "Frame:1 | Time … | Mem" line never stays over the finished picture (tick it from the render-done handler – it was
   seen twice, cause suspected: confirm first).
4. **Row 25:** File > New project's tooltip in the user's words (not "Open the default file.").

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

**Chat / date:** Claude Code on the web (Sonnet), 30 Nov 2026

**What changed:**
- Row 23 (owner's pick): Animator and Video producer now show `animation.vessel_step`, `web.export`, `web.film`, `scene.night`, `scene.lightning`, `scene.sea_mist`, `scene.hail`, `scene.heat` (`core/functions.py` `TASK_WORKSPACES`); the guide's workspace table follows.
- Row 17: the Workspace list's pick of Full access stores the workspace left (`ops_workspace._keep_left`), so Fresing > Back to the Fresing window returns to it. The Client view is not remembered (Back would lock the project again): Back goes to the default, as before.
- Row 24: no "Switch to theirs" in the list while the project is look-only (`workspaces._look_only`). The render text "Frame / Time / Mem": a persistent render_complete / render_cancel handler in `quiet.py` ticks it off (and the tick waits while the render job ends). Cause NOT confirmed (no graphics card here; the suspicion – the image-editor header redraws only at the next mouse move – fits the code).
- Row 25: NOT done. File > New project's tooltip is Blender's own text of `wm.read_homefile`; changing it needs a wrapper operator that touches the splash, Ctrl+N and the lock list. Own small task if wanted.

**Tested and measured** (4-core web machine, no graphics card): `tests/test_workspaces_essentials.py`, `test_workspaces_small_points.py` (two new tests: lists, Back after the list's Full access), `test_workspaces.py`, `test_quiet*.py`, `test_functions.py`, `test_user_guide.py` pass; real-app `ui_test_quiet.py` 148/148. Runs: 1st full run red (the Animator test still expected no `web.export`; Back went to the Client view and re-locked it – `ui_test_quiet.py`), 2nd full run green.

**Open points / follow-up tasks:** row 25 tooltip; the render-text fix has no test (needs a real render). **Owner's check:** on your PC – Workspace > Full access, then Fresing > Back to the Fresing window lands in the workspace you left; Animator and Video producer show the Vessel at work step, Make > 3D page > Film and the weather extras; Render this view in Sales: no "Frame:1 | Time … | Mem" text stays over the picture.
