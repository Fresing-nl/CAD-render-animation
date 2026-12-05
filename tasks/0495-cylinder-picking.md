# 0495 – Cylinders: pick the rod itself, say why next to the button, no ring left behind (B9 row 5)

**Who:** worker · **Status:** open – can start; **`ui_motion.py` only after 0482 has merged** (it holds the claim now;
update your branch to `main` first) · **Branch:** `task/0495-cylinder-picking`
**Started by:** lead, 4 Dec 2026 03:0x (0485 = AI user tests B9, fix group F6; A7b) · **Model:** Sonnet · effort Medium
**Area:** `blender/cylinders.py` (~395), `blender/ops_cylinders.py` (`add_picks` ~40, "Add selected" ~69), `blender/ui_motion.py`
(the Cylinders sub-panel only), their tests.
**Not:** the general click rule – a click on a part selects its top-level sub-assembly (`logic.subassembly_for_pick`,
`handlers.py`: 0350b's files, and the owner decides that rule – 0468 open point 1); `hover.py` (call `cast` as it is);
`joints.py` (0488).

## Why

B9 (0485, A7b – a hydraulic arm with a cylinder): in Cylinders a click on the rod picked the whole "ARM.ASM" (2 of 2);
**Add cylinder** then did nothing in the view – the reason was only in a cut-off status line ("'ARM.ASM' moves with
joint … remove it from that joint first …"); the tester found CYL.ROD in 2 Structure herself; with the barrel tube alone,
a ring and the hose fitting stayed behind when the arm moved (`tasks/0485/a7b_cylinder_ring_left_behind.jpg`).

## Read first

`tasks/0485-ai-user-tests-b9.md` section 2 row 5 and its picture, section 8 (F6), "Open points" (A7b needs another run);
the axis pickers in `ops_cylinders.py` / `ops_motion.py` (how they pick the part under the mouse with `hover.cast`);
0089's and 0475's reports.

## Do

1. **A picker for the rod's and the barrel's parts** in the Cylinders sub-panel ("Pick in the view…"): a click takes
   the **part under the mouse** (as the axis pickers do), not its sub-assembly; Add selected stays as it is.
2. **The reason next to the button:** when Add cylinder cannot add, its check's text shows on the button's row (the
   panel stays still – a row that is always there), not only in the status line.
3. **Parts fixed to the barrel:** when the barrel's parts are picked, offer the parts fixed to them in the same
   sub-assembly (ring, hose fitting) – "Also take the 2 parts fixed to the barrel?" – so nothing stays behind when the
   arm moves.
4. **Tests:** the arm test model (or a small invented arm with a cylinder in a sub-assembly): pick rod / barrel by click,
   the refusal text on the row, the offered fixed parts, the arm moved – no part left behind.
5. Guide: the Cylinders lines + tooltips; the function list's `changed=`.

## Done when

- [ ] Row 5's three parts fixed (pick, reason on the row, fixed parts offered)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (an arm with a cylinder: Cylinders → Pick in the
      view → click the rod – the rod is picked, not the arm)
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

**Chat / date:** worker, Claude Code on the web, 4 Dec 2026

**What changed:** Cylinders (4 Motion) and the Set-up window's picks: (1) **Pick in the view…** under Barrel and Rod
(`fresing.cylinder_pick_view`, modal, like the axis pickers): each click adds the **part under the mouse**, not its
sub-assembly (`ops_cylinders.pick_part`); Esc / right-click / Enter ends. (2) The check's text is now under **Add
cylinder** in a line that is always drawn (grey hint when a pick is missing, red when it is a conflict, "Ready: …"
otherwise) – `ops_cylinders.add_reason`. (3) **Also take the N parts fixed to the barrel?** (`cylinders.fixed_parts`:
small siblings of the barrel pick in its sub-assembly that touch it, not on a joint / cylinder / mechanism, not
touching the rod; button `fresing.cylinder_take_fixed`). Guide lines added. No subagents.

**Tested and measured** (4-core web machine, Blender 5.2.3): `tests/test_cylinder_parts.py` 21 passed (3 new: part not
subassembly, reason text, fixed parts offered and taken); real-app `cylinder` 22/22 (34 s). The modal click itself is
not simulated in a real-app test (only its work, `pick_part`, is tested) – the owner's check below covers it.

**Runs:** 1 `[full run]` (47249626142) green, 51.9 min (queued behind other tasks).

**Open points / follow-up tasks:** the A7b arm of 0485 needs another run by the tester. `changed=` of
`machines.cylinder` is set at the version claim.

**Owner's check:** an arm with a cylinder: 4 Motion > Cylinders > **Pick in the view…** under Rod, click the rod – the
rod (not the whole arm) appears in the list. Pick the barrel tube the same way: the panel asks "Also take the 2 parts
fixed to the barrel?" – press it, then Add cylinder and click the 2 pins; move the arm: nothing is left behind.

**Released as 0.2.352** (claim taken 4 Dec 13:26 after a long queue). Runs: one `[full run]` (green, 51.9 min), then the
version push (a full run, green), then a push of `main`'s task-list changes onto the green commit (docs run on `main`,
release jobs green). The first claim (0.2.349) ran out while the branch waited for a docs run that never started (the
merge brought only task files) and went to task 0304; the second claim fixed this by pushing `main` right after the
check. Merge conflicts at the second claim: version lines, CHANGELOG, and `machines.cylinder`'s entry (task 0304 added
`lesson=`) – settled by hand.
