# 0499 – Learning hub fixes: the tester's way in from Help, tour stops that match their cards, a learning project saved as your own (B8 F2 row 2, B9 F7, B7 H-F3, 0496's open point)

**Who:** worker · **Status:** done in 0.2.361 – `ops_tour.py` only after 0497 has merged (update your branch to `main`
first) · **Branch:** `task/0499-learning-hub-fixes`
**Started by:** lead, 4 Dec 2026 15:4x (0484 F2 row 2, 0485 F7, 0483 H-F3, 0496's open point; after 0304) ·
**Model:** Sonnet · effort Medium
**Area:** `blender/tour.py` (stops 87 – `_check_atc` ~3776 –, 89, 91, 98–104, 117; the toolpath set; the stops'
`where`; the project names when saved elsewhere, the export folder), `blender/hub_progress.py` (~322: `tour_open`
without `test`; the progress box vs the backup question), `blender/ops_tour.py` (after 0497: `TEST` and the names /
folders of a saved learning project only), `blender/ops_toolbox.py` (~91, the "no longer waiting" popup),
`tools/tour_versions.py` (record), tests.
**Not:** `ui_tour.py` (0497; B8 row 12 – buttons next to the list – waits for the owner's pick P5 and goes with B8 F1),
`ui_topbar.py`, `lock.py` (0497), `ops_lifting_make.py` (the chart's file window – 0500), `lesson.py`, `lessons/`.

## Why

- **B8 row 2:** Help > Make the Learning hub… > "Open it now" opens the learner's face – the tester (H3) did all 33
  stops and could mark none. The owner's pick P1 decides the final names; until then "Open it now" after a make from
  Help opens the tester's face.
- **B9 rows 11, 12, 20, 21, 22:** stop 91's toolpath covers the finished part at the last frame; stop 87's tools are
  there but tiny and the first change comes at frame ~5,100 while the card makes you look at the start; stops 98 / 102
  / 103 name notes the panel does not show; stop 118's popup keeps saying "This job is no longer waiting" after a good
  bake; stops 117, 104, 100, 89, 99 show something other than their cards say.
- **B7 row 5** (known since 0440 / 0441 / 0455, still on 0.2.340): a learning project saved under your own name keeps
  "Test tour" everywhere – cameras "Tour lifting …", "Learning hub stops" lines, picture names, Save As in `…/Test
  tour/Test tour 0.2.340 files`, renders in `Exports/Test tour 0.2.340/`.
- **0496's open point:** the hub's progress box can sit over the backup question.

## Read first

`tasks/0484-ai-user-tests-b8.md` row 2 and P1; `tasks/0485-ai-user-tests-b9.md` rows 11, 12, 20, 21, 22 (pictures in
`tasks/0485/`); `tasks/0483-ai-user-tests-b7.md` row 5; `tasks/0496-updates-settings-words.md` open points;
`tasks/0304-learning-hub-basics-workspaces.md` (what the hub looks like now); 0447's report (`TEST`).

## Do

1. **B8 row 2:** "Open it now" after a make from Help passes `test=True` (the tester's face with OK / Problem / Note… /
   Copy results). Only the way in changes – no renames (P1 later).
2. **B9 row 11:** stop 91 hides the toolpath for its last shot (or the card names the toggle).
3. **B9 row 12:** stop 87 starts at (or names the frame of) the first tool change and frames the carousel; `_check_atc`
   checks what the card promises, not only pocket copies on frame 1.
4. **B9 row 20:** stops 98 / 102 / 103 say where the notes are, or the stop opens that panel.
5. **B9 row 21:** stop 118's popup closes when the job is done (or says "Done – sent back to House Planner").
6. **B9 row 22:** stop 117 says "Live preview" where it needs it; 104's Set-up window step 2 (Spindle) as the card says;
   100 without the zebra stripes at the last frame; 89's toolpath in the colour the card names; 99 clears the previous
   stop's grey block. Per stop: fix the stop or the card – say which in the report.
7. **B7 row 5:** a learning project saved elsewhere under a new name: one rename of the hub's project names (cameras,
   saved scenes, the stops lines, picture names) to the project's name; Save As and the export folder use that name;
   file windows start in Documents (the chart CSV window is 0500's). A project inside the hub keeps today's names; an
   old learning project changes only when it is saved under a new name, never on open.
8. **0496's open point:** the hub's progress box never covers the backup question (wait for it, or move).
9. Tour stamps `changed=` on every stop changed; the guide and the stops' text where words change.

## Done when

- [ ] each row before / after; **pictures at 2560 px wide + 100 % crops** of stops 87, 91 and 100 (a contact sheet in
      the report)
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (Help > Make the Learning hub… > Open it
      now: OK / Problem show; stop 91's last frame shows the part; "Lifting plan" saved as "My lift" in Documents –
      cameras and the export folder say "My lift")
- [ ] TASKS.md: this row done; the Learning lane: B8 F1 (+ row 12) next, after the owner's P2–P5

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

**Chat / date:** Claude Code on the web (Sonnet, effort Medium), 4 Dec 2026, branch `claude/cool-mayer-fj9w25`.

**What changed** (the tester's stop numbers are 2 lower than today's: 87 = `atc`, 91 = `toolpath`, 100 = `liquid_tilt`):
- B8 row 2: "Open it now" after a make from Help (or the stops panel) passes `test=True` (`ops_tour.HELP`, `hub_progress.STATE["test"]`); the learner's entries stay the learner's face. Only the way in; no renames.
- B9 row 11 (toolpath): fixed the stop – Go hides the program's lines; the card names "Show toolpath".
- B9 row 12 (atc): fixed the stop – Go shows the first tool change under way (`OWN_TIME`, like `hand`), camera 0.9 -> 0.55 m round the carousel; `_check_atc` checks the carousel has turned and tools stand in it at that frame.
- B9 row 20: fixed the cards – the liquid checks' number is in the tester's results; `where` says they are stand-alone rigs.
- B9 row 21: popup says "Done – sent back to House Planner" / "Started – progress is in 5 Scene & Render > …".
- B9 row 22: fixed the cards for 117 (house: Live preview), 89 (rotary4: colours need Live preview), 104 (set-up: the test gantry has no spindle, step 2 empty); fixed the stop for 99 (each liquid check shows only its own rig, `_lab_only`).
- B7 row 5: Save As on a hub project proposes its title in Documents; saved under a new name (the app's Save As), cameras and saved scenes "Tour ..." become "<name> – ...", the project stops being a hub project (`tour.make_own`, `TAG_OWN`; `is_tour` is False). Inside the hub nothing changes; never on open.
- 0496's open point: the progress box hides while the backup question is on screen (20 s after it was shown).
- Guide: Open it now, the backup wait, saving a learning project as your own.

**Tested and measured** (4-core web machine, Cycles CPU): new tests in `tests/test_tour.py` (own name, atc / toolpath, lab rigs, Open it now) and `tests/test_toolbox_forward.py` (popup) pass; contact sheet `tasks/img/0499-contact-sheet.jpg` (rows: stop 87, 91, 100; left before, right after; 2560 px renders, full-size files not committed). Stop 91's render looks the same before and after – the lines are viewport-only (not in renders); the change shows in the viewport.

**Runs:** 3 full runs + 1 reuse. Run 1 red: tour-versions record and the compat field `fr_tour_own` (marked derived) forgotten; run 2 red once: the render-stop test's 3 s limit read 3.34 s on a busy runner (job 30 min instead of 11) – re-run of that job green; run 3 (merge + 0.2.361) green; main's fast-forward ran as reuse and published v0.2.361. Claim waited ~1.5 h behind 0487 and 0402.

**Open points / follow-up tasks:**
- Stop 100 (tilted plate): the staircase pattern ("zebra") of the thin liquid film at the last frame is still there – it is how the liquid sheet is drawn (`liquid.SHOW` cells), not the stop. Needs a liquid-lane task.
- A project saved through Blender's own browser (not the app's Save As) is renamed in memory only after the fact – not done: only the app's Save As renames.
- The "Learning hub stops" lines go with `is_tour` (no stops panel in an own project); the left panel's lesson box is unchanged.
- The backup wait is the 20 s after the question appears; a slower answer lets the box back.

**Owner's check:** Help > Make the Learning hub… > Make it > Open it now: OK / Problem show. Stop 93 (toolpath): Go shows the part without lines. Open the Lifting plan sample > File > Save As: it proposes "Lifting plan" in Documents; save it as "My lift": its cameras say "My lift – …" and renders go to `Exports/My lift/`.
