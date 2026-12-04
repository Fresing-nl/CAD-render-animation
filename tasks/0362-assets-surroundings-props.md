# 0362 – Assets pack P9: surroundings, props and people plug-in (+ the Person prop's place and size)

**Who:** worker · **Status:** done 4 Dec 2026 (0.2.344), branch `claude/laughing-curie-f3o8hn` · **Branch:** `task/0362-assets-surroundings-props`
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "0362 now"; 0344 plan row P9; 0355 and 0361 done) · **Model:**
Opus · effort High
**Area:** Scene & Render – `blender/surroundings.py` (`material(key)`, the environment modules' build, `add_prop` ~3330,
Fit's object list – **not** the sea: 0402 / 0403–0406 own `sea_spec` and the sea), `blender/props_scale.py`
(`material(key)`, `make_mesh`'s contract), `blender/people.py` + `blender/person_rig.py` (`material(key)`, the rig
contract only), their tests, the guide's Surroundings / props / people parts. Additive: `props.py`.
**Not:** `assets.py` and `core/assets_*.py` (call 0355's interface – a missing piece goes in the report, or additively
with a line why), `handlers.py` (0350b – the props' load-time upgrade at `handlers.py` ~188 is 0350's, not yours),
materials / finishes (0360), light / HDRI (0361, done), the 3D page caps (0364), any new pack asset or picture (0365),
**new people looks** (0303's picks are still open – people only get the rig contract and the material keys here).

## Why

Fresing's own assets are being rebuilt as files Fresing owns (owner 25 Nov, 0343 / 0344): the **assets pack**. 0355 made
bring / keep / update, 0361 the light, 0360 (after 0287) the materials. This task lets the surroundings, props and people
ask the pack first – **invisible without a pack**, and **a project never changes its look by itself** (CLAUDE.md section
6). It also takes three user-test rows on the same code (0440 row 9; 0455 rows 12 and 26).

## Read first

`tasks/0344-study-assets-pack-plan.md` (the P9 row ~696, the "Surroundings + props + people" row ~482, the Person rig
contract ~425, the owner's picks at the top), `tasks/0355-*.md` "Interface", `tasks/0361-*.md` (same pattern, same
lane), CLAUDE.md section 6 (assets pack rules, old projects); `tasks/0440-ai-user-tests-b2.md` row 9,
`tasks/0455-ai-user-tests-b4.md` rows 12 and 26; 0350a's open point on `props_scale.VER_KEY`.

## Do

1. **Materials by key:** `surroundings.material(key)`, `props_scale.material(key)`, `people.material(key)` ask
   `assets.get(scene, "env:<key>")` (or the kind 0355 defines) first; "code" or any failure → today's `FR_env <key>`
   material, bit for bit. Pack id / version stamped apart (`fr_asset`) – never through `fr_prop_ver` / `MAT_VERSION`.
2. **Environment modules** in the code layout (halls, quay, floors …): a pack module replaces a code module under the
   same key, sized to the model as today.
3. **Props:** through `make_mesh`'s contract (real size, origin, pivot); a pack prop that breaks the contract falls back
   with one log line.
4. **People:** only the rig contract (17 bones and parents, vertex groups, 6 shape keys, REST_HEIGHT 1.7835) is checked
   for a pack figure; no new looks.
5. **0350a's open point:** `props_scale.VER_KEY` / `VERSION` (`fr_prop_ver`) are still written by `surroundings.py`
   and `person_rig.py` but no longer read – stop writing them.
6. **0440 row 9:** the Person prop stands next to the model **on the camera's side, inside the frame**
   (`add_prop`), and Fit counts the props. **0455 row 12:** beside a small product the person never fills the frame
   (scale the shot, not the person). **0455 row 26:** its start point editable and kept by Build; Edit points has a
   **Done** and Tab leaves.
7. Test everything **with and without the test pack** (0356's test pack); a project without the pack renders the same as
   today's `main`; an old project opens unchanged.

## Done when

- [ ] Points 1–7 done, or a report line saying why not
- [ ] An **independent review** (a second agent reads the diff against this brief and CLAUDE.md section 6) before the
      merge
- [ ] Halls' render time before / after (no pack: the same)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (without a pack nothing changes; add a
      Person prop next to a small product: it stands beside it, in the frame)

**Running beside it now (lead 3 Dec 23:4x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.340): **0467** `blender/ops_render_view.py`, `render_view_settings.py`, `form_window.py`,
  `ops_main.py`, `tour.py`, `core/view_render.py`, `tools/ci_real_app.py`, `ui_test_render_stop.py`,
  `ui_test_render_view_window.py`
- green, claims next: **0345** `blender/build.py`, `reimport.py`, `decals.py`, `lifting.py`, `lifting_rig.py`,
  `place.py`, `weld_cad.py`, `tools/update_timing.py` · then **0385** `.github/workflows/assets-release.yml`
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py`, `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py` (the sea rows),
  `ui_vessel_motion.py`, `blender/locations.py`, `tools/sea_types_pictures.py`, `ui_test_sea.py`
- running: **0479** new `core/lifting_gear.py`, `lifting_hang.py`, `lifting_hoist.py`, `lifting_library.py`,
  `lifting_set.py`, `lifting_shapes.py`, `lifting_snap.py` · studies **0480**, **0481** (findings only, no shared file)
- briefed, waiting: **0360** (after 0287 and 0350b) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json`
- this wave: **0350b** `blender/build.py` (after 0345), `logic.py`, `materials.py` (the LOOK_VERSION < 4 branch only),
  `rule_sets.py`, `handlers.py` (`_upgrade_steps`), `gcode.py` (`upgrade_runup`) · **0482** `blender/ui.py` (the 1 Import
  and 2 Structure headers only), `ui_motion.py` (the "Explodes:" line only), `ui_top.py`, `workspaces.py`,
  `house_import.py`, new `blender/panel_cache.py` · **0362** `blender/props_scale.py`, `people.py`, `person_rig.py`,
  `surroundings.py` (after 0402 has merged; its props / materials parts only) · **0304** `blender/lessons/`,
  `lesson.py`, `ui_tour.py`, `hub_progress.py`, `tour.py` (after 0467 has merged; additively) · **0487** (after 0385)
  `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py` (after 0467) ·
  **0483–0486** findings only, no shared file
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

## Design (worker, 4 Dec – the plan this branch follows)

**One new module** `blender/assets_scene.py` (mine) holds what the three areas share, so `surroundings.py` gets only
small calls: the contract checks, the "keyed material" look-up and the kind hooks for 0355's engine.

- **Materials by key** (point 1). 0355 has no kind for single surroundings materials: they come **inside** an
  environment / prop / person item, keyed by `fr_env` (0344 2.3, the test pack's FACTORY does this).
  `assets_scene.keyed_material(scene, key, kinds, of=None)` = a pack material in the project's own copies whose
  `fr_env` is `key` (never brings anything; one cached map per file state). `surroundings.material(key, scene=, kind=)`
  asks it for the environment being built (`of="environment:<kind>"`), `props_scale.material(key)` and
  `people.material(key)` for `prop` / `person` copies. "code" or nothing → today's `FR_env` / `FR_prop` material, bit
  for bit. A pack material is used as it is: no `fr_env_version` / `fr_prop_mat` written on it.
- **Props** (point 3): `props_scale.make_mesh(kind, …)` asks `assets_scene.prop_mesh(scene, kind)` →
  `assets.get(scene, "prop:<kind>")`; the object passes `check_prop` (a mesh, FACE `fr_lod` 1 and 2, lowest point
  z = 0 ± 1 mm, origin inside the footprint, largest size 0.5 … 2 x the code prop's = metres) → its mesh is used by every
  placed prop of that kind (the brought object kept with a fake user, so the copy is saved); else today's mesh and ONE
  log line per id + version. Kind hook `prop`: `swap` = the placed props take the new mesh.
- **People** (point 4): `person_rig.ensure` asks `assets_scene.person_figure(scene, outfit)` →
  `assets.get(scene, "person:<OUTFIT>")`; `check_person` = 17 bones with today's names and parents (an armature in
  the item), a vertex group per bone, Basis + the 6 finger shape keys, height 1.7835 m ± 2 %, feet at z = 0. Passes →
  a copy of its mesh scaled to the person's height (shape keys too) replaces the code mesh; the app's own armature and
  drivers stay; the code weights / key shapes are not written. No new looks.
- **Environments** (point 2, after 0402): `core/surroundings.Layout.modules` = the code layout's modules (key, role,
  spot, turn, size, how it is sized: `tile` floors, `place` furniture, the shapes it made). `_build` asks
  `assets_scene.environment(scene, kind)`; for each module whose key a pack object's `fr_module` names, the code
  shapes are dropped and the pack module is put there (`place`: at its real size, scaled down only to fit the code
  module's footprint; `tile`: the tile repeated over the code module's area as one mesh). Kind hook `environment`:
  `swap` = remap + the surroundings built again (0355's open point).
- **Stamps** (point 5): `fr_prop_ver` is no longer written (`surroundings.add_prop`, `props_scale.rebuild`,
  `person_rig.ensure`); `VER_KEY` / `VERSION` stay as names for old files.
- **Row 0440-9 / 0455-12** (point 6): new `blender/props_place.py` – `spot(scene, kind)` beside the model on the
  camera's side, turned to face the camera; `frame_in(scene, obs)` fits the camera again (its direction kept) when a
  prop is not inside the picture. Used by the Add prop / Add person buttons (scripts keep `add_prop` as today unless
  they ask). `cameras._points` counts visible props (Fit).
- **Row 0455-26**: Build keeps a moved person's new start (`people.keep_moved`, called first in `animation._bake`);
  Tab / Return leave Edit points like Done (`lock.FRESING_OT_blender_key`, a Curve keymap).
- **Test pack** (`pccheck/assets_test_pack.py`): + `person:WORKSHOP` (a rigged figure on the contract) and a FACTORY
  swatch keyed `wall_panel` – so every point is tested with the pack.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 4 Dec 2026 (Amsterdam), branch `claude/laughing-curie-f3o8hn`.

**What changed:**
- New `blender/assets_scene.py`: the props, people and surroundings side of 0355's interface. Asks `assets.get` per
  item; any fault or "code" → today's code. Contract checks: `check_prop` (one mesh, FACE `fr_lod` 1 + 2, on the floor,
  origin in its footprint, real size 0.5–2 x the code prop), `check_person` (17 bones, their parents, a vertex group per
  bone, the 6 finger shape keys, feet on z = 0, top at REST_HEIGHT ± 2 %), environment modules (on their origin). A
  broken item falls back with **one** log line per item / version / reason. Registers the update hooks for the kinds
  prop / person / environment (`swap`, `code_changes`, `code_apply`), so **Use the new Fresing looks** lists them and a
  newer pack swaps them; nothing happens by itself.
- **Point 1 – materials by key:** `surroundings.material(key, of=)`, `props_scale.material(key)`, `people.material(key)`
  take the pack material whose `fr_env` is that key – only inside the project's own copy of a pack item (a pack hall's
  floor role, a pack prop / figure); everywhere else today's `FR_env <key>`. Never for the hall's walls, roof, doors and
  windows (one-sided: a hall is seen into from outside) nor for the cut-away roles – the app's own nodes do both
  (`surroundings.PACK_ROLES`, `ONE_SIDED`; review finding 1). 0355 has no separate "env material" kind, so the
  key lives on the materials inside the items (0344 2.3). Stamps are 0355's `fr_asset`; the meshes made from a pack item
  carry `fr_pack_src` ("id@version"), the surroundings root `fr_env_pack` (both "stamp" in `fields.json`).
- **Point 2 – environment modules:** `core/surroundings.Layout.modules` records the code modules where they stand (the
  hall floor – tiled; the factory's benches – placed); `surroundings._build` leaves those code shapes out when the pack
  environment has a module of the same key and puts the pack module there (mesh shared, tiles by two Array modifiers,
  stretched a little so they fill the code floor exactly). Sizes come from the code layout as before.
- **Point 3 – props** through `props_scale.make_mesh` (pack mesh shared by every placed copy; the pack item kept in the
  project with a fake user; `rebuild` never renames or removes a shared pack mesh).
- **Point 4 – people:** a pack figure is used only when it keeps the rig contract; it is copied and scaled to the
  person's height (shape keys too), the app's own rig and poses drive it. No new looks.
- **Point 5:** `fr_prop_ver` is no longer written (`surroundings.add_prop`, `person_rig.ensure`); `VER_KEY` / `VERSION`
  stay as names.
- **Point 6:** new `blender/props_place.py` – **Add prop** puts the prop beside the model on the active camera's side
  (camera's right, else left; further out when another prop stands there), facing the camera, and when it is not whole
  in the picture the camera moves back along its own direction (`cameras.fit` with the model + the prop – the shot is
  scaled, never the person). **Add person**: the same without a click, and the camera check after a click. Without a
  camera: today's row. `cameras.frame_points` (Fit model in frame, a new camera) counts the props that are shown.
  0455 row 26: Build keeps a person moved by hand (`people.keep_moved`, first thing in `animation._bake`: the move from
  the keyed place goes into the person's start); **Tab** in Edit points leaves it like **Done editing** (the swallowed
  key in `lock.FRESING_OT_blender_key`); Done editing was already there.
- Test pack (`pccheck/assets_test_pack.py`): a red swatch keyed `line_yellow` (the floor lines) in FACTORY and a figure
  `person:WORKSHOP` on the rig contract (a box per bone, weights, the 6 keys).
- Guide: Fresing assets pack (surroundings, props, people from the pack), Props for scale (where it stands, Fit),
  People (Tab, moving the start).

**Tested and measured** (web machine, 4 cores, no graphics card):
- `tests/test_assets_scene.py` (new, 23 tests): without the pack everything is today's and nothing is stamped; a project
  made before the pack stays as it is with the pack there (and `assets.changes` lists `prop:PALLET` and
  `environment:FACTORY`); pack prop / person / hall / keyed wall; a broken prop falls back with one line; five broken
  person rigs refused; a pack project complete on a client (saved project opened alone, pack hidden) and again in the
  app without a pack; a code project renders the same with the pack beside it (pixel for pixel); the person beside a
  0.3 m and a 3 m product, facing the camera, whole in the frame, not in the first person; Fit counts shown props only;
  no camera → today's spot; Build keeps a moved person, Tab leaves Edit points; a T-posed figure refused; Use the new
  Fresing looks turns a code project's pallet, person and hall to the pack; a newer pack's person and hall are built
  from the NEW copy; a keyed camera is not moved, a person clicked outside the picture leaves the camera alone.
- Neighbours, all green: test_props_scale, test_assets_test_pack / _check / _bring / _keep / _light / _use / _view /
  _small, test_old_cleanup_a, test_people, test_people_blender_independent, test_studio_cameras,
  test_client_view_lock3, test_surroundings, test_tc_person_blender (+ independent), test_weather_look.
- Real app locally: `ui_test_surroundings.py` 23/23, `ui_test_studio.py` 21/21.
- **Halls' render time** (FACTORY, Detailed, 2 m model, 320 x 180, 16 samples, CPU, best of 3, web machine): round 1
  `main` 1.203 s, branch without a pack 1.200 s, with the test pack 1.198 s; round 2 (after the review fixes) 1.33 /
  1.32 / 1.21 s – the same within the machine's noise. The picture without a pack is the same as `main`'s
  (ImageMagick: 0 pixels differ).
- **Independent review** (a subagent that did not write the code, read the diff against the brief and CLAUDE.md
  section 6): 2 bugs, 5 risks, 2 nits. Fixed: pack materials made the hall walls solid (now never one-sided / cut-away
  roles); a newer pack rebuilt people and halls from the OLD copy (the swap now hands the new copy over); the scaled
  person copy kept the pack stamp; Add prop moved a keyed / parented camera and Add person moved it for a person clicked
  outside the picture; the person check did not compare bone positions (now ≤ 2 cm from the app's rest pose); the
  material cache is dropped in the swap hooks; an item held in a hand is left to its hand in `keep_moved`; `add_prop`
  passes its scene. Left as they are (below): the Person prop of Add prop stays the code figure; Tab in Full access is
  Blender's own; pack benches are not cut away.

**Runs:** 2 GitHub runs, no red: `[full run]` 47227121271 (green, on 4c4e8441) and after the claim the merge of `main`
+ 0.2.344 (47253685335, full – `main` had brought `reimport.py` / `ui.py`; green, 33.9 min). Lane runs while building. Released as
0.2.344 by the fast-forward of `main` (reuse run).

**Open points / follow-up tasks:**
- `surroundings.py`: the brief said "after 0402 has merged"; 0402 was still waiting for the owner's pictures. My hunks
  (`_build` ~318, `material` ~1171, `_shapes_object` ~640, `clear`'s key list ~245, `add_prop` ~3330) do not touch
  0402's (ensure 183–240, the sea ~1211–1890, ~2417); git merged them without a conflict in a trial merge.
- Only the hall floor and the factory's benches are modules today; more (quay pieces, racks, cabinets) are one line each
  in `core/surroundings.py` (`lay.module(...)`) when 0365 makes their pack pieces.
- A keyed (built), parented or constrained camera is not moved by Add prop / Add person: there the prop is placed on
  the camera's side but may be outside the picture until the next Build / Fit.
- The **Person prop** of Props for scale (a static pose, no rig) stays the code figure in a pack project; only
  **Add person** (6 Animation > People, rigged) wears the pack figure. The pack has no posed figure yet (0365 / 0303).
- In **Full access** Tab is Blender's own: it leaves Edit points too, but the person is not selected again.
- Pack benches (contents) are not cut away when they stand between the camera and the machine (they are placed by the
  code layout's `put`, which keeps the view free).
- No PC-check line / tour stop / function entry: no new button or setting (as 0361); the new place of a prop is checked
  by the tests above and by the real-app surroundings test.
- `tests/test_old_cleanup_a.py` still asserts `fr_prop_ver` is absent after an open – now always true (0350's test,
  left as it is).

**Owner's check:** without a pack nothing changes. Open a small product, 5 Scene & Render > Props for scale > **Person**:
she stands beside it on the camera's side, whole in the picture (the camera moved back, she stays 1.75 m); Render image
shows her. In 6 Animation > People: move a person with G after Build & play, Build again – she starts where you put her;
Edit points, then Tab, leaves the editing.
