# 0492 – Drum settings and words: the first layer follows the diameter, sensible minimums, say when Build was taken off (0486 F4, F7, F8, F10)

**Who:** worker · **Status:** open – can start (beside 0489: it owns `core/spool.py`, this task the Blender side) ·
**Branch:** `task/0492-drum-settings-words`
**Started by:** lead, 4 Dec 2026 03:0x (0486's proposed fix task 2) · **Model:** Sonnet · effort Medium
**Area:** `blender/spool.py` (`_read` ~544, `_setup` ~1764, `changed` ~1842, `status` ~1989, `after_draw` ~2034,
`bake` ~2057), `blender/props.py` (`FRSpool` ~3454 only, additively), `blender/ui_spool.py` if a line moves, their tests.
**Not:** `core/spool.py` (0489 – it adds the refusals for a pitch narrower than the cable and r1 < d / 2 in `_check`;
show its words as they are; if 0489 has not merged when you need them, catch the `ValueError` text as it is today),
`joints.py` (0488 – call `joints.set_table` as it is), `animation.py` (0362, then 0493).

## Why

0486: a new cable diameter keeps the old first-layer radius (a Ø300 rope sits 140 mm into the barrel) and "Read it
again" then blames missing flanges (F4); a first-layer radius of 1 mm is accepted and stops the window 2.6 s (F7); a
fleet-angle warning typed −1° clamps to 0 and turns the status red on a drum whose level wind keeps 0° (F8); changing
Grooves while it plays quietly takes the Build off while the message still says "'Spooling': 8.0 s, 201 frames" (F10).

## Read first

`tasks/0486-cable-line-independent.md` rows F4, F7, F8, F10 (cause per row), "What worked"; scripts
`tasks/0486/s5_drum_app.py`, `s7_diam.py`, `ra_undo.py`; 0409's and 0080's reports (how r1 is read).

## Do

1. **F4:** store the barrel radius (the surface) and work out the rope's middle from it and the current diameter, so
   the first layer follows a new diameter; an old project's stored `r1` still opens the same (read it as before and
   convert once – CLAUDE.md 6, an additive field with a default). "Read it again" with a rope too thick for the drum
   says "the cable is too thick for this drum" instead of the flange line.
2. **F7:** the first-layer radius cannot go below d / 2 (props minimum where it can be static, a plain refusal
   otherwise).
3. **F8:** the fleet-angle warning: 0 = off (say so in the tooltip), no red line from rounding noise.
4. **F10:** when a change takes the Build off, the message line says so ("The Build was taken off: Build again").
5. **Tests:** diameter 30 / 100 / 300 mm on the test drum (first layer on the barrel), old-project `r1` read, minimums,
   fleet 0 = off, the message after a Grooves change; `tests/data/compat/fields.json` additively if a field is added.
6. Guide: the Drums and carousels lines for First layer radius, Fleet-angle warning, the message; tooltips.

## Done when

- [ ] F4, F7, F8, F10 fixed (before / after per row); an old project opens with the same drum
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green (it edits `props.py`);
      version claim; merged; released (CLAUDE.md section 2); report with an **"Owner's check"** line (the test drum:
      set the cable's Diameter to 100 mm – the rope lies on the barrel)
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

**Chat / date:** Claude Code on the web, Sonnet, 4 Dec 2026

**What changed:** `FRSpool` got two hidden fields: `barrel` (the barrel's surface radius, read at "Read it again") and
`r1_was` (derived, both in `fields.json`). F4: the first layer's radius and the largest radius follow the cable's
Diameter (`spool.first_layer`); a typed radius sets the barrel from it; an old project's r1 (no barrel) is read as it is
and converted once. "Read it again" with a rope too thick says "The cable is too thick for this drum", and the red
status line says so too (never a flange line). F7: a first-layer radius below d / 2 is set to d / 2. F8: fleet warning
0 = off (tooltip, guide), no red from rounding noise (1e-6). F10: a change that takes the Build off sets the message
line "The Build was taken off: Build again". Guide + tooltip text updated.

**Tested and measured** (web machine, 4 cores, bpy module, test drum): `tests/test_spool_settings.py` (7 tests:
Ø30 / 100 / 300 mm → r1 = barrel + d/2 and back, old-project r1, minimum, fleet 0, too thick on read and in status,
message after a Grooves change); `test_spool.py`, `test_spool_full_independent.py`, `test_compat_fields.py`,
`test_user_guide.py` green locally.

**Runs:** 3 full-size runs plus a task-list merge. The first full run went red once on the known 0487 render-stop timing test (3.7 s against 3 s, unrelated to the drums); a re-run of that job was green. The second full run, after the merge of `main` and the version raise (0.2.355), was green. The merge of the last task-list changes started no run; `main`'s run for it published v0.2.355. The version claim took about 9 hours to get, because other tasks took it ahead of this one.

**Open points / follow-up tasks:** 0489 may add its own core refusals; this task catches none of them – the core's
"largest radius" refusal can no longer be reached by a thick cable (r_max is kept ≥ r1 for drawing).

**Owner's check:** open the test drum, set the cable's Diameter to 100 mm in 4 Motion > Cables and paths: the rope
lies on the barrel (First layer grows by 45 mm). Set 300 mm: the drum line turns red "The cable is too thick for this
drum". Back to 20 mm: it is as before.
