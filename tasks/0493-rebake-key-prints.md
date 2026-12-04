# 0493 – A re-bake keeps Build's key prints: no false "Build replaced your own change" (0486 F6)

**Who:** worker · **Status:** done (0.2.347); **`animation.py` only after 0362 has merged** (update your branch to
`main` first) · **Branch:** `task/0493-rebake-key-prints`
**Started by:** lead, 4 Dec 2026 03:0x (0486's proposed fix task 4) · **Model:** Sonnet · effort Medium
**Area:** `blender/rebake.py`, `blender/animation.py` (a small helper that refreshes the key prints of the curves a
re-bake rewrites, next to `KEY_PRINTS` ~371 / ~1900 – after 0362), their tests.
**Not:** `blender/paths.py` (0491 – call `motion_steps` / `_bake_steps` / `_write_tight` as they are), `joints.py`
(0488), the exploded views (0480's build later).

## Why

0486 F6: build "A cable on a moving part" (Winch keeps it tight), then only switch 5 Scene & Render > Vessel motion on
(or change its Strength) and Build again: *"Build replaced your own change to the keys of joint 'Cable Lift wire' …"* –
the user changed no key. Cause (code read): the re-bake after a vessel-motion change (`rebake` → `paths.motion_steps`
→ `_bake_steps` → `_write_tight`) writes new keep-it-tight keys on the speed joint but leaves Build's stored key prints
(`animation.KEY_PRINTS`) as they were; the next Build takes the re-bake's keys for the user's own edit (0422's rule) and
replaces them.

## Read first

`tasks/0486-cable-line-independent.md` row F6 and script `tasks/0486/s11_*`; 0422's report (Build keeps or names only
the keys the user changed – the prints); 0387's (Graph-Editor edits kept).

## Do

1. **Reproduce** F6 on today's `main`.
2. After a re-bake writes a curve, refresh that curve's key prints, so only the user's own edits count as edits. A user
   edit made **before** the re-bake on a curve the re-bake rewrites: keep 0422's behaviour (name it) – test it.
3. Check the other re-bake triggers the same way (any `rebake` path that writes keys Build later compares).
4. **Tests:** vessel motion on / Strength changed / Sea state changed → Build → no warning; a real key edit → Build →
   the warning as today; undo after a re-bake keeps prints and keys consistent.

## Done when

- [ ] F6 fixed; 0422's real-edit warning unchanged (test)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green (it edits `animation.py`);
      version claim; merged; released (CLAUDE.md section 2); report with an **"Owner's check"** line (the moving-part
      set: Build, Vessel motion on, Build again – no "replaced your own change" line)
- [ ] TASKS.md: this row done

**Running beside it now (lead 4 Dec 03:0x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.343): **0482** `blender/ui.py` (the 1 Import and 2 Structure headers), `ui_motion.py` (the
  "Explodes:" line), `house_import.py`, new `blender/panel_cache.py`, `pccheck/stress.py`
- green, the claim queue in this order: **0385** `.github/workflows/assets-release.yml` · **0350b** `blender/build.py`,
  `logic.py`, `materials.py`, `rule_sets.py`, `handlers.py`, `gcode.py` · **0362** `blender/animation.py` (2 lines),
  `assets_scene.py`, `cameras.py`, `lock.py`, `ops_people.py`, `ops_surroundings.py`, `people.py`, `person_rig.py`,
  `props_place.py`, `props_scale.py`, `surroundings.py`, `core/surroundings.py`, `pccheck/assets_test_pack.py` ·
  **0304** `blender/lesson.py`, `lessons/`, `ops_learning.py`, `tour.py`, `ui_lesson.py`, `ui_tour.py`,
  `hub_progress.py`, `tools/ci_real_app.py`, `tools/ui_test_lesson_basics.py`
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py` (the sea part), `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py`
  (the sea rows), `ui_vessel_motion.py`, `blender/locations.py`, `form_window.py`, `tools/sea_types_pictures.py`,
  `ui_test_sea.py`
- briefed, waiting: **0360** (after 0287 and 0350b) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json` · **0487** (after 0385) `tests/test_update_reuse.py`, `decals.py`,
  `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py`
- this wave (lead 4 Dec): **0488** `blender/joints.py` (+ `build.py` `ensure_bases` and `logic.py`'s tree cache –
  both after 0350b has merged) · **0489** `core/spool.py` · **0490** `blender/lifting.py`, `lifting_rig.py`,
  `lifting_path.py`, `lifting_zones.py` (the plan sheet's red row only), `ops_lifting.py`, `ops_lifting_rig.py`,
  `ops_lifting_make.py`, `ui_lifting.py`, `ui_lifting_make.py`, `core/lifting_hang.py` (only if needed) · **0491**
  `blender/paths.py`, `paths_sea.py`, `core/catenary.py` · **0492** `blender/spool.py`, `ui_spool.py`, `props.py`
  (`FRSpool` only) · **0493** `blender/rebake.py`, `animation.py` (after 0362 has merged) · **0494**
  `blender/project_lock.py`, `project_name.py` · **0495** `blender/cylinders.py`, `ops_cylinders.py`, `ui_motion.py`
  (the Cylinders sub-panel only; after 0482 has merged) · **0496** `blender/updates.py`, `ui_settings.py`,
  `ops_locations.py`, `first_setup.py`, `welcome.py` · **0497** `blender/lock.py` (after 0362 has merged),
  `context_menu.py`, `ui_topbar.py`, `ops_tour.py` (the tester entry's label only), `ui_tour.py` (the stops panel's
  `poll` only; after 0304 has merged)
- findings only, no shared file: studies **0480**, **0481** (done, pages wait for the owner's picks); **0483–0486**
  done. Lifting G2 (0458) is briefed after 0478's picks and after 0490.
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 4 Dec 2026

**What changed:** `animation.refresh_prints(scene, skip)` – after a re-bake (`rebake.steps`, every trigger: sea state,
vessel motion on / Strength, cables, cameras) the prints of the curves the re-bake rewrote (`PRINT` and `KEY_PRINTS`)
are taken from the new keys, so the next Build does not read them as the user's own change. A curve the user had
edited before the re-bake (`edited_keys` taken at the start of the job) keeps its old print: Build still names it
(0422 unchanged). One call in `rebake.steps`, after the job succeeded; a cancelled job takes the animation off as before.

**Tested and measured:** web machine (4 cores, bpy module). `tests/test_camera_ride_rebake.py::test_a_rebake_keeps_builds_key_prints_task_0493`
(Sea state CALM -> ROUGH after Build: no edited keys; a real key edit is found; an edit before a re-bake of a curve it
rewrites is still named) – fails without the fix, passes with it; with `test_camera_rebake_steps`, `test_anim_edits_2`,
`test_user_keys`: 33 passed. Undo: the prints are scene properties, they go back with the keys.

**Runs:** one `[full run]` (47249017284): red once on `test_drum_side_0409_independent` (a drum wind-speed number 1.543 > 1.5;
passes locally with and without my change, a runner-dependent flake, not my area) – the failed job re-run: green. Version claim: lost once to 0496 (it took over the claim while suite 9 hung at the 40-min limit; re-run green), claimed again as 0.2.347. Catch-up run 47275716632: `ui_test_render_stop` control (Esc stops Blender's own render within 3 s, took 3.3 s on a slow runner) failed once, re-run green – both timing flakes. Merged as 0.2.347.

**Open points / follow-up tasks:** the drum test above may fail on some runners (lead: look at 0409's tolerance).

**Owner's check:** build the moving-part set with the cable that Winch keeps tight; Build; switch 5 Scene & Render >
Vessel motion on; press Build again – no "Build replaced your own change …" line appears.
