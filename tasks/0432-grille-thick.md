# 0432 – Grille and perforated looks on thick parts

**Who:** worker · **Status:** done (0.2.302) · **Branch:** `claude/elegant-mayer-qtpef6`
**Started by:** lead, 30 Nov 2026 (0414 G4) · **Model:** Opus · effort Medium
**Area:** Looks (finishes) – `blender/finishes.py`, `core/finishes.py`, their tests, the guide's finish picture if it changes.
**Not:** `ui_material_picker.py` (0410), `materials.py`, `build.py`, `core/part_types.py` (0340).

## Do

0414 **G4**: point **15** (`tasks/0414-open-points-recheck.md` (section "The 22 points"); picture `tasks/img/0414_grille_thick.jpg`, script `tasks/0414/p15_grille.py`).

1. On a thick part (a vent or speaker grille drawn as a solid plate) the grille / perforated look shows no moiré of
   front and back holes, and the sides are not perforated.
2. A 1 mm plate looks as today; render time not higher (measure).
3. A picture test from `p15_grille.py`: a 1 mm and a 20 mm plate.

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

**Chat / date:** Claude Code on the web, branch `claude/elegant-mayer-qtpef6`, 30 Nov 2026. No subagents.

**What changed:**
- `core/finishes.py`: `sheet_faces(thickness, area)` – per face the part's thickness straight through it; a face more
  than 1.25 x as thick as the area-weighted 10 % quantile is an **edge** (-1: no holes). `needs_faces` is now also true
  for the see-through finishes (grille, perforated, expanded), so `materials.assign` writes their face data.
  `THICK_HOLES` = 1.5.
- `blender/finishes.py`: `through(me)` – a ray from each face's middle inwards (BVH round the mesh's centre); the
  result goes into a new FACE attribute `fr_sht` with the other face data (`FX_NAMES`; meshes with older face data
  get it written once). `_sheet()` in grille / perforated / expanded: edge faces solid and without bump; on a sheet
  thicker than 1.5 hole sizes (expanded: 1.5 x SWD) the **back faces** – and edge faces seen from inside – are clear.
  A mesh without the attribute reads 0 = the old look.
- Point 1: no moiré on the 20 mm plate, its sides solid. Point 2: the 1 mm plate keeps its back face's holes (its
  thickness is below 1.5 hole sizes); only its 1 mm sides lost their holes (≈1 % of the plate's pixels differ).
  Point 3: `tests/test_finishes_thick.py` (the p15 scene at 16 samples: even grid, no red on the side, thin plate as
  before; all three fail on the old code). `tests/test_finishes.py`: `sheet_faces` cases + the test model's grille
  disc and perforated plate.
- PC check `looks.finishes` also checks the grille disc's faces vs its round side. Guide: "Good to know" under
  Finishes. Picture: `tasks/img/0432_grille_before_after.jpg` (left before, right after).

**Tested and measured** (4-core web machine, Blender 5.2.3 as a module):
- p15 scene (720 x 400, 32 samples, Cycles CPU): render 3.77 / 5.26 s before, 3.72 / 3.92 / 3.53 s after – not
  higher. Red seen through the middle of the 20 mm plate 31 % → 33 % (even), 1 mm plate 39 % → 39 %.
- Moiré measure (light through blocks of ~2 x 2 holes, spread / mean): 0.14 before, 0.05 after.
- `through()`: ~6 µs a face (1,860 faces 11 ms, 19,800 121 ms, 99,000 0.6 s), once per mesh when it gets a
  finish with face data (it now also runs for knurl / spun / carbon parts).
- Local: `test_finishes.py`, `test_finishes_thick.py`, `test_finishes_independent.py`, `test_rust_carbon*.py` green;
  PC-check line `looks.finishes` OK (10 s).

**Open points / follow-up tasks:**
- A real thick grille seen at 40° would let little light through (hole walls); the look shows the face's open share.
- Materials built before this version keep their old nodes until the material is built again (pre-baseline rule).
- The 0.8 mm chamfer of the test plate counts as sheet (its thickness 3.5 mm < 1.25 x 3 mm): holes there, harmless.
- `core/assets_pack.py` `FINISH_ATTRIBUTES` does not list `fr_sht` (Assets lane, not touched): a pack look with a
  grille gets the attribute from the app's own face data, but the lane may want to add it there.

**Version:** 0.2.302. **Runs:** 3 – one `[full run]` (46328766262, green); the run after the claim (46462509723, merge
of `main` + version, ran full): red once in `test_update_reuse.py::test_fast_update_is_the_full_update[weldment]`
(decal faces 4 vs 2 – the same failure, same numbers, came on 0425's branch run 46331805076 without this change; passes
4/4 locally), green after a re-run of that one job; then a documents run for a second merge of `main` (task files
only). **Open point for the lead:** that weldment decal test fails now and then on GitHub (2 of today's runs) – worth a
small follow-up in the decals / update lane. The claim waited ~5 h behind
0382, 0428, 0416a, 0419, 0421 and 0425.

**Owner's check:** after Update now, open Help > Make test tour project, set "finishes", stop "Finishes": the round
grille disc and the perforated plate show holes only on their faces, their edges are solid metal. On a thick plate of
your own with Grille or Perforated, the holes look straight through – no second pattern of holes behind them.

