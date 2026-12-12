# 0536k – Units 5b: plan sheets, drawings, DXF and PDF in the project's output units

**Who:** worker · **Status:** waits – after 0536e and 0612 (both briefed 12 Dec) · **Branch:** `task/0536k-units-sheets`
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
