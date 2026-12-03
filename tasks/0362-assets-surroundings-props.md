# 0362 – Assets pack P9: surroundings, props and people plug-in (+ the Person prop's place and size)

**Who:** worker · **Status:** running (branch `claude/laughing-curie-f3o8hn`) – starts with `props_scale.py`, `people.py`, `person_rig.py`; **`surroundings.py`
only after 0402 has merged** (update your branch to `main` first) · **Branch:** `task/0362-assets-surroundings-props`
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

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
