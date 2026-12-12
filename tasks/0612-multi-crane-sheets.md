# 0612 – Multi-crane lift M4: plan sheets – one per crane + one combined, drawings per event, DXF

**Who:** worker · **Status:** open – can start (0609 0.2.456, 0610 0.2.467, 0547 merged) · **Branch:** `task/0612-multi-crane-sheets`
**Started by:** lead, 12 Dec 2026 17:2x (study 0573, picked 10 Dec 21:55, all ★) · **Model:** Opus · effort Medium
**Area:** new `core/lifting_multi_sheet.py` (the pages – pure, no Blender), `core/lifting_sheet.py` (only small shared
helpers you need – a new function, existing ones unchanged), `core/lifting_drawing.py` (an event's views – new
functions), `blender/lifting_plan.py` (hand a multi-crane lift to the new sheet; `write_pdf` / `write_dxf` /
`summary`), `blender/ops_lifting_plan.py` (only if a button needs a new operator), `blender/ui_lifting_multi.py` (one
"Plan sheets…" button where the lift is shown – say where), PC-check line, function entry, guide, tests.

## Goal

For a multi-crane lift (0610's lift item) the planner gets **one plan sheet per crane plus one combined sheet** (PDF),
and **2D drawings per event** (PDF pages + DXF), ready to be checked and signed by the competent person: who holds what
at every moment, the worst moments, the tandem limit each crane is held to and **who entered it**, the clearance between
the cranes, and a line "Lift directed by: ____". The app computes; it never calls the lift safe.

## The owner's picks (10 Dec 2026 21:55 – the table at the top of `tasks/0573-study-multi-crane-lift-plans.md`)

| # | Pick | On the sheets |
| --- | --- | --- |
| 5 | entered-75 | each crane's tandem limit (75 % offered, entered by the user) – red above it; the sheet **names who entered it** (0610's field) |
| 7 | band-warn | the shaded band where 10 cm of hook place moves > 0.3 t – drawn on the share curves, with the warning in words |
| 12 | per-crane-plus-combined | **one sheet per crane + one combined**: the slider strip with the events, the share curves, the band, the worst moments, the distance between the cranes, the tandem limit and who entered it, "Lift directed by: ____" |

## Background (read first)

- The study's report §1 (sources – **quotes not read at their source**, see step 6), §3 (checks per crane at every
  moment), §5 M4 row, open points; the sheet's own sentence it proposes: *"Shares from statics with ropes as the plan
  places them; the limit per crane entered by <name>. A multi-crane lift is a planned, directed lift: name the person
  who directs it."* and 0533's Prepared / Checked / Approved sign-off.
- **0609 (core, 0.2.456):** `core/lifting_multi.py` – `Lift`, `Moment` (per crane: share, use, rope off plumb,
  clearance), `Band`, `Checked`, events, worst per crane, `ordered(rows)`. **0610 (app, 0.2.467):** the lift item
  `FRMultiLift` (cranes, holds, events with the user's names, the tandem limit + who entered it), the load's table
  every 1 % (`blender/lifting_multi_table.py`), the master lead motion with stops at the events.
- **The single-crane plan sheet:** `blender/lifting_plan.py` (`steps`, `info`, `write_pdf`, `write_dxf`, `summary`,
  `units(scene)` – mm or m) and `core/lifting_sheet.py` (`Info`, `title_block`, `table`, `signoff_boxes`,
  `step_rows`, `sheet_pdf`), `core/lifting_drawing.py` (`plan_view`, `side_view`, `measures`, `length_text`). 0547 put
  the gear list on it (`core/lifting_gear_list.py`). **Reuse these – a multi-crane sheet should look like the same
  family**, not a new design.
- **Units:** write every length / mass through the helpers the single sheet uses (`units(scene)`, `length_text`,
  `lifting_multi._t` / `_pct` / `_deg`). 0536k comes after you and turns the whole plan sheet family to the project's
  output units in one go – do not add a units system of your own.
- 0611 (the set-up window) is **not** briefed yet; your button goes where the lift is shown today (0610's
  `ui_lifting_multi.py` / the master's row) – one line, named in the report, so 0611 can move it.

## Do

1. **Findings first (short, in the report):** what 0610's lift item gives per 1 % (the table) and per event; how long a
   table read + the core's `Checked` rows take for a 2- and a 3-crane lift on the web machine; how many pages each
   sheet needs on A4 / A3.
2. **Per-crane sheet** (one per crane): title block (as the single sheet; "Crane 2 of 2 – <crane name>"), the crane's
   share curve over the slider 0–100 % with the events as ticks and their names, its use % against its chart, the
   tandem limit line (red where above) + "Limit 75 % entered by <name> on <date>" (0610's fields; empty → "not
   entered" in red and the sheet says it cannot be signed), rope off plumb against the entered limit, the worst moments
   (a table: moment %, event before / after, share, use, rope angle, clearance), the crane's set-up (as the single
   sheet's chart line), sign-off boxes.
3. **Combined sheet:** the slider strip with the events (renamed names), every crane's share curve on one chart + the
   band (pick 7) with the warning in words, the distance between the cranes (booms, ropes, hook blocks) over the slider
   with its minimum, a table of the events (moment %, each crane's share / use), the study's sentence (above), **"Lift
   directed by: ____"**, sign-off boxes.
4. **Drawings per event:** plan + side view at each event (the load, the cranes, the ropes) through
   `core/lifting_drawing.py`'s views – new functions for two or three cranes beside the existing ones; PDF pages after
   the sheets; DXF one file per event in `dxf_dir(scene)`.
5. **Where it starts:** the existing "Plan sheet" action on a multi-crane lift's load (or the new button) writes the
   set: `<project> – multi-lift <name> – crane 1.pdf` … `combined.pdf` (or one PDF with all – decide, say why), DXF
   files beside; `summary(scene)` counts them; a refused case in one sentence (lift not proposed, a crane gone –
   0610's `problems`).
6. **Sources:** no standard is quoted on the sheet unless you opened its page and read the words there (the study read
   only search snippets: OSHA 1926.1432, HSE, ISO 12480-1, BS 7121-1, DNV-ST-N001, WorkSafeNB …). If a page opens:
   quote ≤ 1 sentence with its clause and date in a footnote, and record in the report what you read. If not: the sheet
   uses only the app's own sentence above – that is enough. **Never a 75 % or 20 % rule as the app's judgement.**
7. **Tests:** pure tests of `core/lifting_multi_sheet.py` with a fake 2- and 3-crane `Checked` (page count, the limit
   line red above, "not entered" refused-to-sign line, the band drawn, worst moments ordered, an event renamed shows its
   name); a DXF per event reads back the way the single sheet's tests read theirs (`tests/test_lifting_plan_app.py`, `tests/test_lifting_drawing_independent.py`); the real app with 0610's two-AT-100 test
   lift (`tools/ui_test_multi_sheet.py`: make the set, files exist, page counts, Ctrl+Z harmless).
8. **Pictures for the report:** each sheet's first page at 2560 px wide + a 100 % crop of the combined chart – the
   owner reads plan sheets closely.
9. PC-check line `lifting.multi_sheet` (makes the set for the PC check's lift in a temp folder, counts pages, time),
   function entry, guide (Lifting > Multi-crane lift: "Plan sheets"), search words.

## Done when

- [ ] per-crane sheets + the combined sheet + drawings per event (PDF) + DXF per event; the study's sentence + "Lift
      directed by: ____"; limit + who entered it; band; worst moments; distance between the cranes
- [ ] no unread quote on any sheet (report lists what was opened)
- [ ] tests + real-app test; pictures in the report; PC-check line, function entry, guide
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**
- [ ] TASKS.md: this row done; 0536k's row: "can start when 0536e is merged" (if 0536e merged first: "can start")

## Not in this task

The set-up window (0611); the 3D page / clip (0613); overhead cranes, crane + hoist (0614 / 0615); output units
(0536k – after you); the mesh clash along the slider (LATER); `props.py` (nothing new saved – if you need a field, stop
and say "WAITING FOR YOU: a field").

**Running beside it (lead 12 Dec 17:2x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first, a task
that has merged frees its files):**
- **0621b–e** workshop looks (`maker_looks*.py`, `floor_looks.py`, `core/workshop_looks.py`, `core/workshop_doors.py`,
  `core/floor_wear.py`, `tools/colour_inventory.py`, `fields.json`) – 0621f after them.
- **0579b1–b3** Screens (`ops_screens.py`, `ui_screens.py`, `logic.py`, `fade.py`, `reimport.py`, `remove.py`,
  `section.py`, `core/places.py`, `item_window.py`, `ops_screens_window.py`, `ui_screens_window.py`, **`ui_topbar.py`
  one menu line**, `__init__.py`, `ops_screen_video.py`, `travel_check.py`, **`web3d.py`**, `core/travel_check.py`,
  `tests/test_client_view_frozen.py`, `fields.json`, `core/functions/scene.py`) – 0579b4 after them.
- **0604f** slings made visible (`pccheck/lines/lifting.py`, `core/functions/lifting.py`, `props_scale.py`,
  `tour_sets/lifting_wrap.py`, guide).
- **0622d** doors that open (`maker_doors.py`, `ui_maker_workshop.py`, `pccheck/heavy.py`, `pccheck/lines/scene.py`,
  `core/functions/scene.py`, guide).
- **0659a / 0659b / 0659c** the test box (`pccheck/runner.py`, `selftest.py`, `pccheck/core.py`, new `nights.py`,
  `pccheck/stress.py`, new `stress_ship.py`).
- **The same wave (briefed together, 12 Dec 17:2x):** 0549b (Look: Light · Dark · Follow Windows), 0572d (Lead motions
  drop-down), 0612 (multi-crane plan sheets), 0608 (round faces keep their own radius), 0536c (company / department unit
  presets), 0536d (shown fields), 0536e (lifting texts), 0536f (cables / sea / weather texts), 0536i (3D page + video
  in output units); 0536k (plan sheet / drawings / DXF in output units) waits for 0536e and 0612.
- **Shared one-line entries** (the guide, `docs/SEARCH-WORDS.md`, `tests/data/functions_dump.json`,
  `tests/data/guide_questions.json`, `tests/data/tour_versions.json`, `tests/data/compat/fields.json`, the Client view's
  frozen lists, a PC-check `lines/*.py` file, a `core/functions/*.py` entry, a menu line): add yours; **whoever merges
  second merges `main` and keeps both.**

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, session branch `claude/trusting-davinci-tc5zps`, 12 Dec 2026. No subagents.

**What changed:**
- `core/lifting_multi_sheet.py` (new, no Blender): `gather` = the lift checked along its slider with the moments kept
  (101 moments for a planar lift, 51 otherwise, + the events / bands / worst of 0609's core); `crane_pdf` = one sheet per
  crane (title "Crane k of n – name", its crane and chart, the tandem limit "entered by" or **not entered** in red,
  three charts over the slider 0–100 % – share, use of chart with the limit line and the curve red above it, rope off
  plumb –, the events as ticks with their names, the worst-moments table: moment, events before/after, share, use, rope
  angle, distance to the other cranes, then the directed-lift sentence and sign-off; with no limit: "This sheet cannot
  be signed: no tandem limit is entered for <crane>."); `combined_pdf` = the slider strip with its events, every
  crane's share on one chart (played solid, planned dashed) with the hand-over band shaded and its warning in words,
  the distance between the cranes with its least value and the entered minimum, the events table, the study's sentence,
  **Lift directed by: ____** (large), sign-off; then one page per event: plan + side view.
- `core/lifting_drawing.py`: `MultiStep`, `multi_apart` / `multi_measures` (nearest distance between two cranes'
  booms, ropes and hook blocks), `multi_plan_view` / `multi_side_view` (outlines, radius and hook-height dims, the
  distance as a dim, " (3D)" when the side view shows it shorter); the same `to_dxf` as the single sheet.
- `blender/lifting_multi_plan.py` (new): the project side – the active load's lift, its cranes' parts and load points
  at rest, file names "<project> – multi-lift <lift> – <crane>.pdf" / "… – combined.pdf", DXF "multi-lift <lift> – NN
  <event> – plan|side view.dxf" (only this lift's old ones replaced), `summary`, `count_words`.
- **The button:** the existing **Plan sheet (PDF)…** and **Drawings (DXF)…** in 8 Lifting plan > Plan and drawings hand
  over to it when the active load is in a multi-crane lift (`lifting_plan.write_pdf / write_dxf / summary`); the panel
  says so in one line. The DXF button's poll now also passes for such a load (no crane picked). No new operator, no
  new saved field (`props.py` untouched). The sheet uses the core check and does not write events back.
- Separate PDF files per crane + one combined (each crew gets its own sheet; the combined one for the person
  directing). One DXF per view per event, as the single sheet.
- PC check `lifting.multi_sheet` (order 256; shares the lift set-up `_tandem_beam` with `lifting.multi_slider`),
  function `lifting.multi_sheet`, guide section `lifting-multi-sheets`, search words + a guide question,
  `tests/data/functions_dump.json` rewritten.
- **Sources:** no standard is quoted. Tried: osha.gov (403), worksafenb.ca (refused by the proxy); hse.gov.uk answered
  but was not read. So the sheets carry only the app's own sentences (0609's `SHEET_*`), never a 75 % / 20 % rule.

**Tested and measured** (web machine, 4 cores, no graphics card):
- `tests/test_lifting_multi_sheet.py` (10, pure: study 0573's column on 2 cranes and the deck module on 3 with one
  crane without a limit – page counts, red above the limit, "not entered" + refused signature, band drawn, worst in
  the table's order, renamed event everywhere, nearest distance checked against every segment pair, DXF per event reads
  back with CRANE / LOAD layers), `tests/test_lifting_multi_sheet_app.py` (3, bpy: 0610's two-AT-100 lift – files,
  pages, DXF, project unchanged, refusals in one sentence), `tools/ui_test_multi_sheet.py` 14/14 in the real app
  (incl. Ctrl+Z twice + redo after the sheets), PC check `lifting.multi_sheet` + `lifting.multi_slider` OK.
- Times: two-AT-100 lift – the whole set (2 crane sheets + combined of 3 pages) 4.5 s in bpy, 10 s in the real app
  under xvfb; DXF ~1 s. Study column (core only): gather 1.3 s, pages A4: 1 per crane, combined 1 + 4 events.
  3-crane deck module: gather ~1.3 s for 51 moments (its full check 5 s).
- Pictures (invented study column, sample charts): `tasks/img/0612-crane-sheet.png`, `0612-combined-sheet.png`,
  `0612-event-page.png` (2560 px wide), `0612-combined-chart-100.png` (100 % crop of the share chart).
- Runs: 4 on GitHub – lane run red (the guide search list holds at most 80 rows: the new row replaced by "tandem lift" in the section title); first `[full run]` red (a missing colour-inventory row for the new sheet file, the PC-check dump not rewritten); second `[full run]` green (49006091996); catch-up after merging main ran full (49020525145) – one piece (suite 12) over its 15 min limit, re-run alone, green. Released as 0.2.502.

**Open points / follow-up tasks:**
- 0610's props have no "entered on <date>" for the limits; the sheets print only "entered by <name>". A date would be a
  new saved field (owner's OK needed).
- The share chart's dashed lines (the plan's share) are not in its legend on the combined sheet (the crane sheet says
  it under the charts).
- Writing the set in the real app takes ~10 s with no progress bar (the single sheet has none either).
- The load outline in the drawings is the load's parts at rest; for a load without parts (a box) its box.

**Owner's check:**
1. Open a project with two cranes and a load in a multi-crane lift (or 0610's example), Propose the lift.
2. In 3 Lifting > Loads pick that load; in 8 Lifting plan > Plan and drawings the panel says "Multi-crane lift “…”:
   one sheet per crane + the combined sheet …".
3. Click **Plan sheet (PDF)…**: three PDFs appear in the outputs folder – one per crane ("Crane 1 of 2 – …") and
   "… – combined.pdf" with every crane's share on one chart, the yellow hand-over band, "Lift directed by: ____" and
   one drawing page per event.
4. Clear one crane's tandem limit and make the sheet again: that crane's sheet says **not entered** in red and "This
   sheet cannot be signed …".
5. Click **Drawings (DXF)…**: two DXF files per event open in your CAD program with layers CRANE, LOAD, DIMENSIONS.
