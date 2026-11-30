# 0425 – Built-in cranes and loads without overlaps; model overlaps grouped

**Who:** worker · **Status:** done 30 Nov – 0.2.301 · **Branch:** `claude/inspiring-franklin-16417y` (web session branch)
**Started by:** lead, 30 Nov 2026 (hunt 10 F7) · **Model:** Opus · effort Medium
**Area:** Clash + lifting models – `lifting_model/mobile.py`, `lifting_model/common.py` (and the other crane makers if they overlap too), `data/lifting/*` made again with `tools/make_lifting_cranes.py`, `tools/make_test_loads.py` + `data/test_loads.step`, `blender/clash.py` (model rows ~1909), `blender/ui_clash.py` (~143), their tests, `tools/tour_versions.py --record` if a tour set's model changed.

## Do

Hunt 10 row **6** (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)).

1. **Clean models:** "Check overlaps in the model itself" finds 0 rows in every built-in crane (AT-40's chassis × cab
   380 mm, bonnet / cab × tyre, hook block × hook, the 1 mm lugs …) and in `test_loads` (container shell × corner
   castings, IBC cage × eyes). A test runs the check on each built-in model.
2. **Grouped rows:** model overlaps grouped by name pair ("HEB 300 × DECK PLATE: 28 pairs"), deepest first, folded;
   the stress small model's 394 rows become a list a user can read.
3. **Time:** the tick makes the check 18.6 → 59.7 s on stress small – measure where it goes; fix it if simple, else a
   report row.
4. **0412 (Lifting L7) reads the cranes:** update your branch to `main` before merging; if 0412 merged first, its
   drawing tests must stay green with the new meshes.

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

**Chat / date:** Claude Code on the web (worker), 30 Nov 2026. Branch `claude/inspiring-franklin-16417y` (the web
session's branch, not `task/0425-…`).

**What changed:**

1. **Clean models** – every built-in crane and the test loads have 0 overlaps in the model itself.
   - `lifting_model/mobile.py` (AT): cab and bonnet stand on the chassis (were 380 mm in it, 367 mm in the tyres,
     150 mm in the rims); the outrigger boxes cut out of the deck's underside (58 mm); lugs, winch stands, luff-cylinder
     lugs and the boom head no longer 1 mm into the frame / last section; the winch stands stop where the boom pivot
     lugs begin (30 mm); the last boom section cut round the head and the head sheave (11–26 mm).
   - `common.py`: the hook block's trunnion starts 2 mm above the hook's bowl (63–195 mm, every crane); a lattice's
     diagonals end with their whole end clear of the chord (19–35 mm, 137–200 rows per crawler); new `largest()`.
   - `crawler.py` (CC): chords run from the foot's face to the head's cap (75–140 mm), track frames have bores for the
     shafts and slots wide enough for the hubs (46–216 mm), the cab platform beside the frame and under the cab
     (101 mm), the machinery house cut round the gantry (235–1,179 mm), the boom foot no wider than the gap between its
     lugs (up to 100 mm), the boom head bored for the jib foot pin (214–276 mm), the jib strut cut round the head
     (78 mm), the jib foot's hubs end on its plates (a face left inside the plate was drawn across the pin's bore: a
     138 mm false row on CC-1600), the 1 mm seats gone.
   - `knuckle.py` (KB): cab on the chassis (330 mm), clear of the tyres (259 mm) and ending 20 mm before the crane base
     (250–264 mm, column 120 mm); the crane base on the chassis (1 mm); the boom tip and the last extension cut round the
     tip sheave (30–92 mm).
   - `tools/make_test_loads.py`: the container's corner castings sit in notches of the shell (25 mm × 8), the IBC's
     lifting eyes against the corner posts (5–10 mm). `data/test_loads.step` (both copies) and all 12
     `data/lifting/<class>` files made again (`--check` green; the centres of gravity moved a few mm, one chart value
     of AT-40 7.23 → 7.22 t).
   - **New `tools/model_overlaps.py`**: the same kind of overlap found from the shapes with OpenCascade, every class in
     ~20 s (cylinders / pendants, track links × shoes and the hook block are moving pairs, left out).
     `tests/test_builtin_models_clean.py`: all 12 classes + the loads by shapes, the checker on a made-up case, and the
     app's own check (tick on) on the AT-40 and the test loads.
2. **Grouped rows** – `core/clash.py` `group_name` / `model_groups` / `grouped_model_rows`: the model rows grouped by
   their two part names without copy numbers, frame-member lengths and item codes ("HEB 300 - 8072 (043)" → "HEB 300"),
   the group with the deepest pair first. Stored grouped (`FRClashRow.pairs`: the group's size on its first row, 0 on
   the others; a cap of 200 keeps every group's first row). The list "In the model itself" shows one row per group
   ("PL15 GUSSET × HANDRAIL SECTION: 4 pairs", deepest depth on the right); clicking it shows the deepest pair and the
   box says the group's range; **Every pair** (new `FRClash.model_every`) lists each pair. Guide: "In the model itself"
   got the grouping. Stress small: 394 rows → 68 groups.
3. **Time** – measured on stress small (this 4-core web machine, Blender as a module): the model rows took 37–45 s, of
   which the close look (`fine`) was 29 s for 394 pairs (~75 ms each). Now the coarse look measures every pair fully
   and only the 40 deepest get the close look (`MODEL_FINE`); the rest keep the coarse depth (never deeper than the
   truth; for 50 % of the pairs it is the same, the most lost was 80 mm on one big pair). The check with the tick:
   **55–65 s → 34.5 s** (17.3 s without it; the hunt's 18.6 → 59.7 s was another machine).
4. **0412**: not merged when this branch was built – see the merge note below.

**Tested and measured** (4-core web machine, Linux, Blender 5.2.3 as a module):
- The app's check with the tick, every class through its pose tour (`tests/lifting_rig.py`): before AT 16–17 rows, CC
  218–462 (CC-1600 with 1 false row after the first fixes), KB not run; after **0 model rows and 0 clashes in all 12**.
- `tools/model_overlaps.py`: 0 overlaps in all 12 classes and the loads (before: KB 10–13, CC 19–24 after the app's
  rows were fixed – the shape check found the hidden ones: hub × track frame, foot × lugs, jib pin × head).
- Local tests: `test_builtin_models_clean.py`, `test_clash_small_points.py`, `test_make_test_loads.py` and the lifting
  files listed in the commit; GitHub runs the rest.

**GitHub runs:** `[full run]` 1 red (my new test file registered the add-on without letting it go – group 1; the three
lifting tour sets' fingerprints not recorded – group 6; group 9 the known flake `test_update_reuse[weldment]`, tasks
0295 / 0357), `[full run]` 2 green (265 min wall time while ~10 tasks shared the runners); the claim waited behind 0419 and 0421
(~2.5 h). The merge + version push ran **full, not catch-up**: the precheck counts neither a function's `changed=`
stamp in `core/functions.py` nor new lines in `tests/data/compat/fields.json` as catch-up changes (for the lead: both
are required by the rules, so every task that changes a visible function or adds a saved field gets a second full
run). A by-hand run of the same commit replaced the push run and went green; main took the one documents-only merge
after it (docs run).

**Subagents:** none (the shape checker replaced most of the slow app checks; no Windows code).

**Owner's check:** open the Lifting learning set (or any built-in crane), 6 Animation > Clash check, tick **Overlaps in
the model itself**, Check for clashes: the fold "In the model itself" stays empty for the crane and the loads. On a model
of your own with many overlaps: one row per pair of part names ("…: 12 pairs"), **Every pair** lists them all.

**Open points / follow-up tasks:**
- The hook block of a crawler is drawn inside the boom's lattice / head at the CAD pose (CC-100 … 1600: 50–330 mm);
  it hangs on the hoist and the poses lower it, so the app's check does not list it. Moving it means a new `d0` in
  `classes.py` (the hook's kinematics and charts): left for the Lifting models lane.
- `FRClashRow.pairs` / `FRClash.model_every` are new saved fields (0416a's field list, if merged before the claim).
- No guide picture changed (the panel's picture does not show the model fold); no new tour stop (no stop shows the
  model rows; the PC check's `animation.clash_model` still passes on its 1 row).
