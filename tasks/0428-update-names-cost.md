# 0428 – Model update: keep the names without the cost

**Who:** worker · **Status:** done (0.2.297) · **Branch:** `claude/gallant-noether-gyj12u`
**Started by:** lead, 30 Nov 2026 (hunt 10 F10) · **Model:** Opus · effort Medium
**Area:** Import (model update) – `blender/reimport.py` (`_take_names` ~977, the "remove old" lap ~1129), its tests.
**Not:** `build.py`, `importer/` (0340); the model-update rework itself (0345, later).

## Do

Hunt 10 row **10** (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)): on the stress model (0.9 % changed) "remove old" went from 11.9 s (0380) to 37 s;
0390's `_take_names` renames one object at a time – 11,000 renames 7.9 s, growing with the square of the count.

1. **Measure first** on the stress model (`tools/ci_stress.py`): `_take_names` alone and the "remove old" lap; how much
   of the 25 s gap is the renames and how much the machine's load.
2. **Fix:** keep 0390's names (its tests stay green) at a cost of a second or two – rename only where a name differs,
   in an order Blender does not re-sort on, or give new objects the right name when they are built. Say which.
3. **A timing test** (module, bare objects) that fails when the cost grows with the square (e.g. 2,000 vs 8,000 names).
4. **0340 starts today** and adds its settings to `reimport.py` (additively): merge before 0340 reaches that file; if
   it has pushed `reimport.py` changes, update your branch first and tell the owner in one line.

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

**Chat / date:** Claude Code on the web, 30 Nov 2026, branch `claude/gallant-noether-gyj12u`

**What changed:**
- `reimport._take_names`: one set of the names taken (made once) instead of `bpy.data.objects.get(name)` per name –
  that call walks the object list, so it grew with the square –, and `ob.rename(name, mode="NEVER")` instead of
  `ob.name = name` (measured ~40 % cheaper). Same rules as 0390: a name another object holds is not taken, a name freed
  by an earlier rename in the same pass may be taken. Picked option: "rename only where the name differs, cheap
  checks"; naming the objects right at build is in `build.py` (0340's area, not this task).
- Nothing visible changed (only faster): no tooltip, guide, `changed=` stamp, tour stop or PC-check line.

**Tested and measured** (web machine, 4 cores):
- Module script, bare objects: 2,000 / 8,000 / 16,000 names – `objects.get` alone 0.18 / 2.85 / 14.4 s, the renames
  alone 0.06 / 0.52 / 1.98 s (`ob.name =`), 0.05 / 0.35 / 1.08 s (`ob.rename`).
- **Stress model** (`tools/ci_stress.py`, lines model, import, build, save, update; 11,228 parts, 0.9 % changed), with a
  temporary timer split of "remove old":

  | | old (0390) | now |
  | --- | --- | --- |
  | removing the old objects (`batch_remove`) | 10.3 s | 10.2 s |
  | **the renames** | **16.7 s** | **3.0 s** |
  | view layer update | 0.8 s | 0.8 s |
  | **"remove old" lap** | **28.0 s** | **14.2 s** |
  | model update | 103 s | 90 s |

  So of hunt 10's 25 s gap (11.9 → 37 s) the renames were ~17 s; the rest (37 vs 28 s here) is the machine's load.
  0380's 11.9 s was almost all `batch_remove`, which is unchanged.
- The 3.0 s left is Blender's own: real Blender walks its sorted object list from the end at each rename (2,000 names
  that sort at the list's end: 0.04 s, at its start: 0.50 s, among 11,000 objects), so it still grows with the square
  (bare objects in real Blender: 2,750 names 0.11 s, 11,000 2.9 s; repeated base names cost ~1.7× more). The owner's PC
  is expected to be faster (not measured).
- New tests in `tests/test_model_update_names.py`: `test_take_names_keeps_a_name_another_object_holds`,
  `test_take_names_costs_what_blender_s_own_renames_cost` (8,000 names ≤ 2 × Blender's bare renames + 0.1 s; the old
  code fails it: 5.2 s vs 0.6 s). Locally green: `test_model_update_names.py` (8), `test_model_update.py` (15).
- Subagents: none (one function).
- GitHub: 2 runs – the `[full run]` (46330963234, green; ~4.5 h, mostly queued behind ~17 other runs) and the catch-up
  after the claim (46367860267, green, 38.6 min), then a docs run for the merge of the lead's task files.

**Open points / follow-up tasks:**
- The last 3 s (and `batch_remove`'s 10 s) are Blender's work per object. Giving the new objects their final names
  when they are built (build the new revision after the old objects give up their names, or build with the names in
  `build.py`) would save the 3 s – `build.py` / 0340's area, a later task if wanted.

**Owner's check:** after the update, run the PC check (stress) once (Start menu > PC check (stress)): the line "Stress
model: model update with about 1 % changed" should show "update: remove old" clearly lower than before (here 28 → 14 s).
