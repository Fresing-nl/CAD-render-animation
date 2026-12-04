# 0500 – Lifting L-F2: the plan sheet's words and the chart file window (0483 B7 rows 6, 9 + row 5's chart window)

**Who:** worker · **Status:** running · **Branch:** `task/0500-lifting-plan-sheet-words`
**Started by:** lead, 4 Dec 2026 15:4x (0483's L-F2) · **Model:** Sonnet · effort Medium
**Area:** `blender/lifting_zones.py` (`plan_sheet` ~669 and its words), `blender/lifting_plan.py` (the PDF's title /
metadata), `core/lifting_zones.py` (`REQUIRED_SOURCE` ~42 – words per obstacle kind), `blender/ops_lifting_make.py`
(`FRESING_OT_lifting_chart_csv` ~234: where its file window starts – B7 row 5's last part), tests.
**Not:** `core/lifting_set.py`, `lifting_gear.py`, `lifting_library.py` (0479 G1 – G2 follows the owner's 0478 picks);
`lifting.py`, `lifting_rig.py`, `ui_lifting*.py` (0490's – merged by then, not needed here); no new clearance number
(that is the owner's pick P4).

## Why

**B7 row 6:** the plan sheet (PDF) says "Chart SAMPLE – 360°, boom 10.8 m" while the worst moment used 8.62 t at 12 m
of another boom; no boom length per step; clearance "–" on every step; "Frame 974.0"; the panel says "9 steps (21
joint moves)", page 1 "4 steps", the pages "Step 1 of 5"; rigging "CH8-4L-13, SH-4" where the panel says "Shackle
8.5 t", "C3 / C4"; labels overlap in the plan view; the PDF title "Lift plan Œ Pump skid" (a broken dash). **B7 row
9:** the clearance between two cranes' hook blocks is judged with "3.05 m needed – OSHA … from power lines". **B7 row
5 (end):** the chart's CSV file window opens in the learning hub's folder with a "Lifting plan, crane from
numbers.blend" name.

## Read first

`tasks/0483-ai-user-tests-b7.md` rows 5, 6, 9, P4 and section 8; `tasks/0490-lifting-load-above-ground.md` (what
changed in the lane just before you); `tasks/0412-lifting-l7.md` (the printed plan, L7).

## Do

1. **Row 6:** the header names the boom length and chart row the worst moment used; every step names its boom length
   and chart row; each step's clearance is the measured value; whole frames; one step count everywhere (panel, page 1,
   "Step n of N" – say which count is right and why); rigging names as in the panel; plan-view labels don't overlap
   (move them or use leader lines); the PDF title written as Unicode ("Lift plan – Pump skid").
2. **Row 9:** the source line names what kind of obstacle the clearance is for: power lines keep the OSHA line; a
   machine, crane or structure gets plain words ("set for this plan" or the like) – the same number until the owner's
   P4 decides a separate machine distance.
3. **Row 5:** the chart CSV window starts in Documents with no learning-hub file name.
4. Tests: the sheet text of the learning set "Lifting plan" with two cranes – no "–" clearance, the title's bytes, one
   step count, the boom per step; the guide's plan-sheet lines.

## Done when

- [ ] rows 6, 9 and row 5's chart window fixed (before / after, a picture of page 1 at 2560 px wide in the report)
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (Lifting plan → Plan sheet (PDF)…: header,
      steps, clearances and the title in his PDF reader)
- [ ] TASKS.md: this row done; the Lifting lane line: G2 next (after the owner's 0478 picks)

**Running beside it now (lead 4 Dec 15:4x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.354): **0490** `blender/lifting.py`, `lifting_path.py`, `lifting_rig.py`, `ops_lifting.py`,
  `ops_lifting_rig.py`, `ops_lifting_make.py`, `ui_lifting.py`, `ui_lifting_make.py`, `props.py` (its box text),
  `tools/ui_test_lifting.py`
- green, the claim queue in this order: **0385** `.github/workflows/assets-release.yml`, `tests/test_site.py`,
  `docs/ASSETS-RELEASE.md` · **0492** `blender/spool.py`, `props.py` (`FRSpool` only) · **0497** `blender/lock.py`,
  `ops_tour.py` (the tester entry's label), `ui_topbar.py`, `ui_tour.py` (the stops panel's `poll`)
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py` (the sea part), `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py`
  (the sea rows), `ui_vessel_motion.py`, `blender/locations.py`, `form_window.py`, `tools/sea_types_pictures.py`,
  `ui_test_sea.py`, `tools/ci_real_app.py`
- running (started 4 Dec afternoon): **0487** `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`,
  `tools/ui_test_render_stop.py`, `tools/ci_times.json`, `tools/ci_groups.py` (`PYTEST_GROUPS`); `decals.py` /
  `reimport.py` only for a real fault
- briefed, waiting: **0360** (after 0287) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json`
- this wave (lead 4 Dec 15:4x): **0498** `blender/animation.py`, `lead_motions.py`, `tree.py` · **0488a**
  `blender/cylinders.py`, `ops_cylinders.py`, `linkages.py`, `ops_linkages.py`, `place.py`, `copy.py`,
  `lifting_rig_out.py`, `setup_crane.py`, `ops_setup_crane.py`, `joints.py` (`remove`, `set_base` only), `handlers.py`,
  `logic.py` (`cached_tree`'s key only) · **0499** `blender/tour.py`, `hub_progress.py`, `ops_tour.py` (after 0497),
  `ops_toolbox.py`, `tools/tour_versions.py` · **0500** (after 0490) `blender/lifting_zones.py`, `lifting_plan.py`,
  `core/lifting_zones.py`, `ops_lifting_make.py` (the chart CSV window only) · **0501** (after 0492) `blender/spool.py`,
  `ui_spool.py`, `paths.py` (`_lay_down` only)
- after the owner's picks (briefs tonight, not yet on `main`): 0477a, 0476's builds (a row click – `tree.py` after
  0498), 0478 / G2, 0480's and 0481's builds, 0286's builds.
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `pccheck/stress.py`, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge
  time. `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker (web, Sonnet), 4 Dec 2026

**What changed:** (row 6) PDF header "Chart" = the chart, boom and chart row of the worst crane-use moment; every step has a
"Boom, chart row" column and line; the clearance is the measured gap, or "more than X m (nothing nearer)" with X the search
distance (it was "–" whenever nothing lay within it – the likely reason for the dashes); whole frames; one step count: the pick
is page 1 of the path and no step, "Step n of N" counts steps only, and the panel's "Propose steps" message now counts a long
luff / telescope in pieces as ONE step (was 9 vs 4); rigging named as in the panel ("Sling …", "Shackle 4.75 t"); plan-view labels
moved apart (`lifting_drawing.declutter`); the PDF title / subject are UTF-16 text strings (the en dash was cp1252 byte 0x96,
read as "Œ"); the file messages say "4 steps and the pick". (Row 9) `Z.required_words`: power lines keep the OSHA line, a machine /
crane / structure says "set for this plan … no standard distance is built in" (same number; the app knows kinds only by name).
(Row 5) the chart CSV window starts in Documents with no file name. Guide updated.

**Tested and measured** (web machine, real bpy): new `tests/test_lifting_sheet_words.py` (5) and `test_the_sheet_words_0500`; the
lifting plan / zones / ground / 0380 / library tests green locally. Page 1 of the PDF rendered at 2560 px wide for the pump
skid example looked right (not committed). A learning set with two cranes was not built: only the wall case ran.

**Runs:** one `[full run]` green (33 min, run 47362200153), then claim.

**Open points / follow-up tasks:** the "boom" in the chart's own name is the chart entry's boom, the step's is the real one – both
shown. Owner's pick P4 (a machine distance) still open. Row 6's "C3 / C4" panel wording not touched.

**Owner's check:** Lifting plan → Plan sheet (PDF)… : the title in the PDF reader's title bar reads "Lift plan – <load>" with a
dash; page 1 "Chart" names a boom and chart row, the steps table has a Boom column and no "–" in Clearance; "Step 1 of N" starts
at the first move after the pick.
