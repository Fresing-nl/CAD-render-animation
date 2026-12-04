# 0488 – Big models T2: a joint touches only its own chain

**Who:** worker · **Status:** open – can start; **`build.py` and `logic.py` only after 0350b has merged** (update your
branch to `main` first) · **Branch:** `task/0488-joint-own-chain`
**Started by:** lead, 4 Dec 2026 03:0x (owner 3 Dec: "0345 first, then 0468 T2"; 0345 merged 0.2.341; 0468's ranked
fixes 2 + 5, rows 5–7) · **Model:** Opus · effort High (stacks, couplings, mechanisms, vessel motion – as 0468 proposed)
**Area:** `blender/joints.py` (`cad_pose` ~970, `create` ~1215, `set_axis`, `add_members`, `remove_members`, `swap`,
`set_kind`, `_attach` ~1137), `blender/build.py` (`ensure_bases` ~82 only – after 0350b), `blender/logic.py` (the tree
cache `drop_tree_cache` / `cached_tree` ~338–350 only – after 0350b), a new test file, one PC-check Stress line.
**Not:** `animation.py` (0362 now, then 0493 – call `animation.clear_keys` as it is), `joint_show.py` (T1, merged),
`ui.py` / `ui_motion.py` (0482), `handlers.py` (0350b), the other `cad_pose` callers (cylinders, linkages, place,
copy, lifting – a follow-up in their lanes), the batch path (model update, 0345's kept joints, the demo).

## Why

Owner 1 Dec: on big models an action touches only the parts it affects or that are close by. 0468 found that every
joint click puts **the whole model** into its CAD pose: `cad_pose` clears every key, reads every object's free move
twice, sets every joint to 0 and back and updates the whole scene three times (row 6); `ensure_bases` walks every object
at every joint (row 5); and `_attach` drops the part tree, so the next click builds it again for the whole model (row 7:
0.73 s at 100k). With T1's fix (0469) the click is still ~10 s on the 100k ship; 0468's prototype B + C took
`joints.create` from **12.2 s to 0.37 s** at 100k. T2 makes that real for `create` and the five joint edits.

## Read first

`tasks/0468-study-big-model-actions.md`: "Every 'all parts' step" rows 5–7, "Before / after", what B and C could break,
"Ranked fix list" rows 2 and 5. The prototype `tasks/0468/proto_fix.py` and the driver `joint_click.py` on branch
`task/0468-study-big-model-actions`; the ship generator `tasks/0465/ship_scene.py` on `claude/study-whole-ship-cad-hwl39x`.
T1's report (`tasks/0469-*.md`) for how it keyed its maps; 0345's report (the batch path it keeps).

## Do

1. **Measure first on today's `main`** (0469, 0474, 0475, 0482 changed things since 0468): the joint click on 0465's
   ship (25k and 100k; the owner's way – click the wheel, Add rotate joint, hover the hub, click) and on the stress
   model. Profile; name what is left of rows 5–7.
2. **Fix B:** `cad_pose(scene, objs=…)` poses only the parent chains of the parts it is given (members, base, the
   clicked part) and leaves the rest. The old whole-scene way stays for the batch path and as the fallback when a joint
   or a free move on the chain is not at 0, or a mechanism / coupling sits on the chain (as the prototype did). **A
   constraint on a chain part** (vessel motion's Child Of on a model root): keep its `matrix_world` or call
   `vessel_motion.at_rest` – test it with vessel motion on. **No scene update when nothing on the chain moved.**
3. Use it in `create`, `set_axis`, `add_members`, `remove_members`, `swap`, `set_kind`. One undo step as before; the
   Client view refuses as before.
4. **Fix C** (after 0350b): `ensure_bases` runs once per project (a scene flag), not at every joint.
5. **Row 7** (after 0350b): `_attach` changes the cached tree's branch instead of dropping the whole tree; a wrong or
   stale branch must never be kept (key on the tree's generation as 0482 did). If this gets risky, leave it, measure
   what it would save and report it.
6. **Tests:** the same joint (name, members, axis, keys, poses) before and after the change on stacks (joint on a
   joint), couplings, a linkage, a cylinder, vessel motion on, a part moved freely first, undo / redo, save / reopen;
   a joint on a 25k scene touches no object outside its chain (count or time it).
7. **PC check:** a Stress line "joint on a sub-assembly: create s" (additively in `pccheck/`).
8. Guide: nothing visible changes – no guide text unless a message changes.

## Done when

- [ ] Before / after numbers (25k and 100k ship, stress model) for the joint click and for each of the five edits,
      named machine; same results as before in every test above
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (the 100k ship: the wheel joint – the time from
      click to window back; was ~7 min before 0469)
- [ ] TASKS.md: this row done; the Big models lane line names T6 as next; a "callers follow-up" row proposed for the
      other `cad_pose` callers (cylinders, linkages, place, copy, lifting) with their numbers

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
