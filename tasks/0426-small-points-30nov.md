# 0426 – Small points: export mesh names, hoses / chains, black cable bands, splash, Make it

**Who:** worker · **Status:** open – can start · **Branch:** `task/0426-small-points-30nov`
**Started by:** lead, 30 Nov 2026 (hunt 10 F8, F12, rows 24–25 parts; 0414 G6) · **Model:** Sonnet · effort Medium
**Area:** several, one spot each – `blender/ops_export_mesh.py` (`_copy` ~163, `steps` ~323), `blender/kinds.py` (`has_band` ~299), `blender/ui_flex.py` (~93, `cad_links_text` ~103), `blender/cable_looks.py` (`served_props`), `blender/welcome.py` (`SPLASH_WIDTH`), `blender/ops_demo.py` (`execute` ~197), their tests.
**Not:** `build.py` (0340 / 0345), `ui_web3d.py` (0430), `paths*.py`, `spool.py` (0408 / 0409), `ui_material_picker.py` (0410).

## Do

Hunt 10 F8 + F12 + parts of rows 24 / 25 (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)); 0414 **G6** (`tasks/0414-open-points-recheck.md` (section "The 22 points"), point 12).

1. **Row 7 (F8):** File > Export mesh… OBJ / glTF keep the CAD names and material names ("BASE", not "BASE.001";
   "ISO 4762 M24 x 60 - 12.9", not "…- 12.004"; "paint_satin", not ".001") – rename after writing, or give the originals
   a temporary name while exporting. STL is right already. (The import's own copy names are **0345**'s.)
2. **Row 21 (F12):** a CAD part named like a hydraulic hose ("HYDRAULIC HOSE ARM") starts as Kind Hydraulic, so the ID
   band row shows; a drag chain's size is written width × height everywhere ("60 x 20 mm" and the nearest standard size
   in the same order).
3. **G6:** pure-black marker bands on a served cable stay black (at least 1e-6 per channel) + a test.
4. **Row 25:** the splash What's new box keeps "11 changed" on one line. **Row 24:** Help > Make demo project…, Cancel,
   then Make it at once waits for the stop and builds, instead of "still stopping …".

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
- **Export mesh (F8):** OBJ / glTF keep the CAD names ("BASE", not "BASE.001"; materials of one look = one material, a
  look shared by two colours of the same name keeps its ".001" because the file needs two names). The export's temporary
  objects, meshes and materials carry an invisible marker that is taken out of the OBJ / MTL / GLB after writing.
- **Hoses (F12):** a CAD hose named like a hydraulic hose still starts "as in the CAD file" (setting the kind would snap
  its measured Ø and stiffness to a standard size – 5 existing tests showed it), but the panel now says in a grey line
  "Pick Kind: Hydraulic hose to get the ID band." in the place where the band row appears. The drag chain's nearest
  standard size is written width x height ("Chain 50 x 25", guide too), as the read size is.
- **G6:** a pure-black yarn / band colour of a served cable is stored as 1e-6 per channel, so it stays black (the nodes and
  the page read (0, 0, 0) as "the library's").
- **Row 25:** the splash What's new summary keeps each number with its word ("11 changed" on one line).
- **Row 24:** Make it right after Cancel waits for the stop (up to 10 s) and builds, instead of "still stopping …".

**Tested and measured** (4-core web machine, real bpy): `test_export_mesh.py` (new: names in OBJ + GLB), `test_cable_looks.py`
(black band), `test_flex_followups_0376.py` (hint, chain label), `test_start.py` (splash line), `test_demo_cancel.py`
(wait for the stop): all green locally. GitHub: one `[full run]`, green on the 2nd attempt of one job – the known flake
`test_update_reuse[weldment]` (decal polygons 4 vs 2; also in 0295 and 0357; passes locally) failed once and passed on re-run.

**Open points / follow-up tasks:** "Kind from the name" as a real start kind would need the CAD diameter kept when a kind
is set (a kind that does not snap the size) – the lead may want a task for it. The row 24 "Switch to theirs" in a newer
project and the second "Welded frames" group are not in this task's files (`ops_workspace.py`, rules): not done.
`test_update_reuse[weldment]` flake: still open.

**Owner's check:** 1) File > Export mesh…, OBJ, Whole model on the test crane: open the .obj in a text editor – the "o"
lines read BASE, BOOM … without ".001". 2) Hoses: add the CAD hose "HYDRAULIC HOSE ARM": a grey line says to pick Kind
Hydraulic hose; pick it and the ID band row shows. 3) Help > Make demo project…, Make it, Cancel, Make it at once: it
waits a moment and builds.
