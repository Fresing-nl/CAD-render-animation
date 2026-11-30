# 0416a – The checked format list: every saved field listed, enum numbers and defaults frozen

**Who:** worker · **Status:** open – can start · **Branch:** `task/0416a-compat-fields`
**Started by:** lead, 30 Nov 2026 (0416's baseline-day checklist (d) step 2; `tasks/0416-baseline-readiness.md`) · **Model:** Opus · effort Medium
**Area:** Compatibility – `core/compat.py` or a new `core/compat_fields.py` (pure), `blender/compat.py` (the summary), new `tools/compat_fields.py` (`--record`), new `tests/test_compat_fields.py`, new `tests/data/compat/fields.json`, `tools/ci_precheck.py` (one line only if the list must be checked there), CLAUDE.md section 6 (one rule line).
**Not:** `FORMAT` / `BASELINE_FORMAT` and the plain line for pre-baseline projects (baseline day); no chain step; no new saved field.

## Do

1. **The list** `tests/data/compat/fields.json`: every field of every property group the app registers and every
   `fr_` custom key written in code (objects, scenes, materials, node groups, images, worlds, meshes, collections), each
   marked **choice / derived / stamp** with the file that writes it. Find them as 0416 did (its report, section "How
   every saved field was found"). A test fails for a field or key without a line ("add `<name>` to
   tests/data/compat/fields.json as choice / derived / stamp – `python3 tools/compat_fields.py --record`") and for a line
   whose field is gone.
2. **Frozen:** the name → number of every stored enum item and every field default in the same file; a changed number
   or default fails with a message that says: before the baseline re-record it; from the baseline on only with a chain
   step (CLAUDE.md 6).
3. 0416 (d) 2 (iii): `NOT_CHOICES` gets `FRClash.in_model` and `FRLifting.path_result`.
4. 0416 (d) 2 (iv): the summary also reads mesh `fr_face_*` custom properties, text blocks (G-code copies) and `fr_asset`
   on node groups / images / worlds.
5. 0416 (d) 2 (v): the stamp `fr_saved_by` becomes `fr_app_version` – write the new name, read both (test with a
   project of `tests/data/compat/`).
6. CLAUDE.md section 6: one line – "A new saved field: `python3 tools/compat_fields.py --record`, then mark it in
   `tests/data/compat/fields.json`."
7. Report: one **paste line for running sessions** (the lead sends it after your merge): "0416a merged: if your branch
   adds a saved field or `fr_` key, run `python3 tools/compat_fields.py --record` and mark it before your claim".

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
