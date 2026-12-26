# 0536k – Units 5b: plan sheets, drawings, DXF and PDF in the project's output units

**Who:** worker · **Status:** done 13 Dec – 0.2.517 · **Branch:** `claude/task-0536k-cad-render-8hp33y`
**Started by:** lead, 12 Dec 2026 17:2x (study 0536's U5, split by the lead: the 3D page and video are **0536i**) ·
**Model:** Opus · effort Medium
**Area:** `blender/lifting_plan.py` (`units(scene)` → the output units; `fr_plan_length` becomes derived – 0536b's open
point), `core/lifting_sheet.py`, `core/lifting_drawing.py` (`length_text` and the views' texts), `core/lifting_gear_list.py`,
0612's `core/lifting_multi_sheet.py`, the DXF header (`$INSUNITS` / `$MEASUREMENT` – the drawing's real unit), the other
PDF outputs (`core/pdf.py`'s callers that write a size on paper – 0536h left `core/pdf.py`'s texts to you), tests,
guide (Lifting > Plan sheet).

## Goal

Plan sheets (single crane, 0612's per-crane and combined), their drawings, the DXF files and the other sheets the app
prints speak the project's **"Units for outputs"**: lengths in the output Sizes / Distances, masses in t or lb / kip,
moments in t·m or kip·ft, the decimal sign of the output choice. A DXF says in its header which unit its coordinates
are in, and those coordinates are in that unit.

## The owner's picks

Pick 2 ★ "Units for outputs" per project (plan sheet, 3D page, video labels); pick 6 lb, kip, kip·ft; note "decimal
sign": the organisation's choice is the default for outputs; files programs read keep the point. **LATER (not here):**
inch DXF chosen separately from the sheet, dual display "13.5 mm [0.531 in]" on the plan sheet.

## Background

- 0536b's report: `lifting_plan.units` reads `fr_plan_length` (the unit the project had before the user first replaced
  it); "→ the output units, then `fr_plan_length` becomes derived".
- 0612's report (when merged): which helpers its sheet uses for its numbers – it was told to use the single sheet's.
- 0536e's report (when merged): the kinds / helpers it added to `core/units_text.py` – reuse them.

## Do

1. Every number on the sheets and drawings through the output choice; the sheet's unit legend line ("Lengths in ft,
   masses in kip") in the title block.
2. DXF: coordinates in the output length unit; header `$INSUNITS` set to match (a test reads both back, the way
   `tests/test_lifting_plan_app.py` reads the plan's DXF); a metric project's DXF reads the same as before (test).
3. Old projects: `fr_plan_length` read once as the project's output choice when no output choice is stored (the plan a
   user made in mm keeps mm).
4. Tests: a sheet in Metric unchanged (text compare); Imperial and comma cases; 0612's sheets in Imperial; DXF units.
5. Pictures: one Imperial plan sheet page at 2560 px + a 100 % crop in the report.

## Done when

- [ ] sheets, drawings, DXF and other printed outputs in the output units; DXF header matches its coordinates
- [ ] metric outputs unchanged; old projects keep their plan unit
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**
- [ ] TASKS.md: this row done; 0536j's row: check whether it can start (after 0536e–h)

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

**Chat / date:** Claude Code on the web, 13 Dec 2026.

**What changed:**
- **Plan sheet (PDF), single crane:** every length, mass, force and ground pressure on every page (data, checks,
  steps table, step pages, pads table, crane use, gear list, rigging words) in the project's **Units for outputs**,
  with its decimal sign. Every page's title block carries one legend line ("Lengths in ft · masses in lb · forces in
  kip · ground pressure in psi"). The scale bar is in round feet for feet outputs.
- **Multi-crane sheets (0612):** per-crane and combined sheets the same way: their charts (load share, apart distance)
  take the output unit and convert the series.
- **DXF:** coordinates in the output **Sizes** unit (mm → `$INSUNITS` 4 / `$MEASUREMENT` 1; in → 1 / 0; ft → 2; cm → 5;
  m → 6), the title line names it ("lengths in in"), dimension texts in Distances. `core/dxf.Writer(insunits=,
  measurement=)`.
- **HTML plan sheet (Clearance & zones):** rows, ring labels, axis titles and the scale bar in the output units, plus a
  "Units:" line.
- **How:** `core/units.using(choice)` writes every default `units.show` in one choice for a block of code; the sheet
  writers run inside it. Stored path-check rows (written in the screen's units) are rewritten with the new
  `units_text.retext(text, from, to)`, and since this task the stored result notes the units it was written in.
- **Old projects:** a saved project without Units for outputs gets `fr_plan_length` once at load ("mm" / "m" from its
  saved length unit) and keeps that plan unit until outputs are set. A new project stores "" at its first save, so it
  follows its outputs. `fr_plan_length` is now read only by `units_choice.py` (fields.json file list re-recorded).
- **Metric is unchanged:** on the Metric standard, PDF texts compared with `main` (m and mm plans) are identical apart
  from the new legend line. DXF files of a metric project are identical byte for byte (plan and side views).
- Guide (`docs/guide/130-lifting.md`, carried after 0537b): Plan and drawings – the DXF's unit, and a "Units" bullet.

**Tested and measured** (4-core web machine, AT-40 + pump skid test lift):
- New `tests/test_lifting_units_0536k.py` (10 tests: lengths per choice, legend, metric sheet the same plus the legend,
  Imperial and decimal-comma sheets, DXF units and header (inch coordinates = mm / 25.4, cm = 5), `retext`, `using`
  after an exception, the HTML SVGs, 0612's multi-crane sheets in Imperial).
- `tests/test_lifting_plan_app.py`: end to end in Imperial (PDF, DXF, HTML; no metric unit left in the PDF's
  numbers; rigging words in lb). Afterwards "As my units": the metric PDF equals the one before, apart from the time.
- `tests/test_units_choice.py`: an older project keeps mm / m until outputs are set; a new one follows its outputs.
- Lifting, units, DXF, guide and compat tests: all green, apart from `test_lifting_ground_0660.py::test_thinning_is_quick`
  (a timing assert), which fails on unchanged `main` on this machine too – made robust in this task (see Runs).
- Picture: one Imperial step page at 2560 px, `tasks/img/0536k_imperial_page.png`; 100 % crop of the title block and
  rigging, `tasks/img/0536k_imperial_crop.png`.

**Runs:** 4 test runs. One lane run (the real-app ground drawing's "no pass while dragging" on a slow GitHub runner;
0 passes locally; green after a re-run of that job). Two `[full run]`s: the first was red on `test_thinning_is_quick`
(0660), which timed one cold call: it passed only when no earlier test in its worker had warmed the outline code, and
my new test file did. Now best of three warm calls, thinned under 0.6 of the old way. The second was green after
re-runs of two known flaky pieces (lessons real-app undo; `test_drag_is_no_slower_with_the_plan`, the same on `main`
locally). Then the merge of `main` (0537b's guide split, carried with `tools/guide_carry.py`; the 0660 test settled
by hand, so a full run) was green, and `main` was fast-forwarded to it.

**Open points / follow-up tasks:**
- A SAMPLE chart's **name** keeps the words its crane file gives it ("… boom 10.8 m …"): it is a name, not a measured
  number, so it is not converted.

**Owner's check:**
1. Open a lifting project (or **Help > Make test tour project** and the lifting set), then **Fresing > Units ▸** and set
   **This project: Units for outputs** to **Imperial**.
2. In **8 Lifting plan > Plan and drawings**, click **Plan sheet (PDF)…**. You should see feet, lb, kip and psi on
   every page, and at the top of each title block "Lengths in ft · masses in lb · forces in kip · ground pressure in psi".
3. Click **Drawings (DXF)…** and open a file in Inventor or DWG TrueView. The drawing should come in at the right size
   (its unit is inches).
4. Set Units for outputs back to **As my units** (Metric) and make the plan sheet again. It should look as before,
   with the new legend line "Lengths in m · …".
