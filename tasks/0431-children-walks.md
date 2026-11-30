# 0431 – No per-part children / collection walks on big models

**Who:** worker · **Status:** running · **Branch:** `claude/nice-shannon-412rl0`
**Started by:** lead, 30 Nov 2026 (0414 G3) · **Model:** Opus · effort Medium
**Area:** Structure and several small users – new `blender/tree_maps.py` (one parent → children and one object → collections map per operation), `blender/linkages.py`, `section.py`, `fade.py`, `sequence.py`, `remove.py`, `joint_show.py`, `house_bake.py`, `doublearm.py`, `coolant.py`, their tests.
**Not:** `weld_cad.py`, `logic.py`, `lifting.py` (0381a, then 0424), `build.py` (0340), `liquid.py` (0427).

## Do

0414 **G3**: point **21** and 0372's rows (`tasks/0414-open-points-recheck.md` (section "The 22 points"); check script `tasks/0414/p21_children.py`). `ob.children` and
`users_collection` make Blender search all objects each call: ~2.5 ms per part on an 11,000-part model.

1. `tree_maps.py`: build the map once per operation (not cached across edits); one helper each for children and
   collections.
2. Replace the per-part calls, in this order, each with before / after on the stress model: `linkages.py` (model update),
   `section.py` (before every render), `fade.py` (X-ray on many parts), then `sequence.py`, `remove.py`,
   `joint_show.py`, `house_bake.py`, `doublearm.py`, `coolant.py`.
3. A test that times one operation on ~10,000 bare objects and fails when it grows with the square.
4. Report: the remaining calls in files other tasks hold (`weld_cad.py`, `logic.py`, `lifting.py` → 0381a / 0424,
   `build.py` → after 0340) with line numbers.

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

**Chat / date:** Claude Code on the web, 30 Nov 2026 (branch `claude/nice-shannon-412rl0`).

**What changed:**
- New `blender/tree_maps.py`: `Maps()` = one parent → children map and one object → collections map, each made at its
  first use in one pass over the file (`children`, `children_recursive` depth first, `collections` incl. a scene's own
  collection; `forget()`); `with tree_maps.operation():` lets deep helpers ask the operation's maps
  (`tree_maps.children(ob)` …), outside one they ask Blender as before. Never kept across operations.
- Replaced, in the brief's order: `linkages._parts` (one map per `_geometry`), `section.sync` (the decals of every cut
  part; **also** `scene.objects.get(name)` twice per part – a second per-part search, 0.57 ms each – now a name map
  made in the loop that already walks the scene), `fade.decals_of` / `prepare` (`maps=`; `apply_look`,
  `remove_look`, and a Fade step in `animation.py` – one map per Fade block, a 3-line change), `sequence.bake_step`
  (in an operation; `_WorldAt.__exit__`'s `scene.objects.get` per moved part → one name map), `remove._out_of_scene`
  (one collections map; also `set(goners)` was built once per object of the file in Remove's decal search),
  `joint_show.joint_parts` / `_meshes`, `house_bake` (one map per moment), `doublearm._pot_root` (one map per Find
  pockets), `coolant._in_scene` (asks the coolant's own collection, no map).
- `tests/test_tree_maps.py` (+13): same answers as Blender on a nested tree / collections; one pass per operation;
  `forget`; the decals of 600 parts from one map; **one operation on 2,500 and 10,000 bare objects** must not grow
  with the square (≤ 9 x for 4 x the parts, < 2 s); per file, a count of `.children` / `children_recursive` /
  `users_collection` left (only the one-off calls named in `ALLOWED`).
- CLAUDE.md: `tree_maps.py` in the layout, one "learned" line.

**Tested and measured** – 4-core web machine, Blender 5.2.3 as a Python module, the stress model (`stress_scene.py`,
11,228 placed / 1,995 unique parts, 11,542 objects, draft import), old = `main` at 0ee2d3a, new = this branch:

| operation | old | new |
| --- | --- | --- |
| mechanism parts with the whole model as base (`linkages._parts`; twice per mechanism with the flip, at every model update) | 23.2 s | **0.03 s** |
| a cut on the whole model, `section.sync` (also before every still / queue render) | 34.2 s | **0.23 s** |
| X-ray on every part (`fade.apply_look`) | 22.7 s | **0.47 s** |
| X-ray off every part (`fade.remove_look`) | 21.6 s | **0.10 s** |
| joint panel: `_meshes` of 250 members (each redraw with a joint selected) | 0.84 s | **0.06 s** |
| Remove 5,000 parts: taking them out of their collections | 4.0 s | **0.02 s** |
| coolant: is it in the scene (every frame) | 0.59 ms | **< 0.01 ms** |

Not measured on the stress model (it has no fades in an animation, no ATC, no house): a Fade step / an Assembly
sequence step use the same `decals_of` as X-ray (per part 2.5 ms → a dict lookup); House bake 2.5 ms per house object
per moment → one 6 ms map per moment; Find pockets one `children_recursive` per ancestor per pot → one map.
The timing test: with the old per-part calls 1,000 → 4,000 objects took 0.41 → 7.2 s (17.5 x: it fails); new
2,500 → 10,000: 3 → 15 ms. Locally: `test_tree_maps`, `test_section`, `test_fade`, `test_linkages`,
`test_remove_independent`, `test_sequence` (127 pass), `test_cylinder_parts`, `test_doublearm`, `test_coolant`,
`test_house_blender`, `test_house_independent` (185 pass). Independent review: skipped (no Windows code, same answers
checked against Blender's own calls). GitHub runs: see below.

**Owner's check:** on a big model (thousands of parts) – put a cut through the whole model and render a still; tick
X-ray on all parts (3 Looks) and off again; select a joint in 4 Motion. Each should answer in about a second, not
half a minute.

**Open points / follow-up tasks** – the calls left in files other tasks hold (`main` 451e015d):
- `lifting.py:542` `root.children_recursive` (once per crane removed – fine) and **`lifting.py:558`**
  `o.users_collection` per object of the crane in `remove` (0372 row 8: 0.5–5 s once) → **0424** (or 0381a); use
  `tree_maps.Maps().collections`.
- `lifting.py:955` `load.carrier.users_collection` – once per load, fine.
- `logic.py`: no per-part call on `main` (`Tree` has its own map); **0381a's** `logic.set_visible_flags`
  (`ob.children` per part whose `hide_viewport` changes, 0414 point 21's 12th row, 9.7 s for 5,000 parts) is on
  0381a's branch → **G2**: `tree_maps.Maps().children`.
- `weld_cad.py:79` `children_map` (task 0372) does the same as `tree_maps.Maps.children`; could use it later
  (0381a holds the file) – no speed left there.
- `build.py`: no per-object call (only `scene.collection.children.link`) → nothing for after 0340.
- One-off calls kept in this task's files: `linkages.py:552`, `section.py:779 / 835` (the root's collection, once),
  `remove.py:367` (once per model), `coolant.py:655` (the head, once per Build).
- Seen, not done (not this task's point): `fade.apply_look` / `section.sync` call a bare `ob.update_tag()` per part
  (0326's lesson: `refresh={"OBJECT", "DATA"}` is far cheaper on a big model) – of the 0.47 s left, most is Blender.

**Runs:** 1 full run, green (46330094108, 349 min from start to end while GitHub was busy; 374 job-minutes). Not merged yet: the
version claim was held by 0382 (since 30 Nov 00:26, its branch idle) – waiting for the owner.
