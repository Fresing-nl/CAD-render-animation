# 0547 – Lifting G2c: the printed plan names the set and lists its gear (item, WLL, use %, count)

**Who:** worker · **Status:** done · **Branch:** your own (`task/0547-plan-sheet-gear-list` or
the session's)
**Started by:** lead, 8 Dec 2026 (0458 "Lead's additions": "the printed plan names the rigging by a code – G2 prints the
set's name + a gear list") · **Model:** Sonnet · effort Medium
**Area:** `fresing_render/blender/lifting_plan.py` (`rigging_words` l. ~354 and the sheet's words l. ~404–454),
`fresing_render/core/lifting_sheet.py` (a gear-list table on the sheet, with its existing `table(...)` helper), tests;
the guide's plan-sheet paragraph + its picture if it shows the rigging line; the function list's `changed=`.
**Not:** the gear window / canvas (0546's, done), units of the numbers beyond today's sheet units (0536e – the lifting
texts in your units – comes after and will reuse this table's cells), the hoist in the drawings (G3), anything saved.

## Why

The printed lifting plan (0412 / 0500 / 0533) says what hangs on the hook in a line from the old fields
(`load.sling` / `shackle` / `spreader`) – for a set from the Lifting gear window (0546, kept on the load as
`gear_nodes.KEY` = `"fr_gear_set"`) it shows a path or code such as `builtin:CH8-2L-10`. A crane supervisor reads
the sheet: it must say the set's name and what is in it.

## Facts on `main` (lead, 8 Dec 11:4x – check, don't trust)

- `lifting_plan.rigging_words(load)` builds "Sling …; Shackles …; Spreader …; 4 legs (4 taut)" from the old fields and
  `load.rig_result`; the sheet gets it as `("Rigging", rig_words)` and `rigging=rig_words`.
- A set on a load: `gear_window.has_set(ld)` / `gear_window.graph(ld)` (→ `gear_nodes.graph(ld)`, a
  `core.lifting_set.Graph`); its numbers per node: `lifting_set.numbers(node)` (`Numbers.wll`, `mass`, …); the rating:
  `lifting_set.rate(g, angles, load=…)` → `Rating.rows` (per node, use %), `.weakest`, `.words`; labels:
  `core/gear_layout.tooltip(kind, label, numbers)` / `word(kind)`; `lifting_set.mass(g)` = the gear's mass.
- `lifting_sheet.table(page, x, top, cols, rows, size=7.0, bottom=0.0, …)` draws a table; `step_rows`, `title_block`
  show the style.

## The work

1. **Names:** the sheet's "Rigging" line says the set's name (as the gear window shows it; a template set: its card's
   name) – never a path or `builtin:` code. An old load with only `sling` / `shackle` / `spreader` keeps today's
   words, minus any code (its label from `ui_lifting.gear_label`).
2. **The gear list** (new table under the lift's numbers, same font and line style as `step_rows`): one row per kind
   of item, repeats counted – **Item · WLL · Use % · Count** (+ mass if it fits the width at A4; say which in the
   report). Use % from the rating at the plan's angles (the same numbers the window shows); the weakest row marked as
   the window marks it (bold or "weakest"); over 100 % red, as the window. A set too long for the page continues on
   the next page with the table's head repeated (or the existing continuation – find it).
3. Words for a set that is not rated (problems): the row's use % "–" and the window's problem sentence under the
   table.
4. One sheet picture for the guide (A4, the 0478 (b) set or a 4-leg chain set on the IBC example), 2560 px wide + a
   100 % crop of the table, in the report.

## Tests

pytest: the table rows for a template 4-leg set, a spreader set, an old-fields load, a set with a problem; names never
contain `builtin:` / a path; a long set continues on page 2. Real app: the existing lifting-plan PDF test reads the
new table's words (text extraction as today's sheet test does).

## Done when

- [ ] the sheet names the set and lists its gear; old loads keep their words without codes
- [ ] tests green on GitHub; merged with a version (CLAUDE.md 7); guide + function list updated
- [ ] report: "In short", the picture + crop, "For 0536e" (which cells carry units), "Open points"
- [ ] TASKS.md: this row done

## Report (filled in by the chat that did the task)

### In short
Page 1 of the printed plan now says the set's name (a card's or a saved set's name; an unnamed set is named from what is in
it, e.g. "4-leg chain set" – never a path or `builtin:` code) and has a **Lifting gear** table under the lift's data:
**Item · WLL · Use · Count · Mass**, one row per kind of item with repeats counted (4 chain legs = one row, 4). Use % is
`lifting_set.rate` at the Put-on angles and the load's mass – the numbers the window shows; the weakest item is bold +
"(weakest)", over 100 % red; a set that cannot be rated shows "–" and the window's sentence under the table; a long set
continues on the next page with the head repeated. Old loads (sling / shackle / spreader fields) keep their words, minus
any code. Mass fits at A4 (widths scale to 150 mm). Set name: cards and "Load a saved set" now store `name` inside the set
text (`g.extra["name"]`; no new field, the set text keeps unknown keys).
Files: new `core/lifting_gear_list.py`, `core/lifting_sheet.py` (`Info.gear`, `table(marks=)`), `blender/lifting_plan.py`
(`gear_of`, `rigging_words`), `blender/ops_gear.py` (name at start). Tests: `tests/test_lifting_gear_list.py` (7: 4-leg,
spreader, hoist, no codes, over 100 %, problem, page 2) + real-app `test_the_pdf_names_the_set_and_lists_its_gear`.
Picture: `tasks/img/0547_gear_sheet_2560.png` (A4 page 1, 2560 px), crop `tasks/img/0547_gear_table.png`; the guide has a
1600 px version (`docs/img/lifting_plan_gear.png`). Runs: 2 full runs (the branch's `[full run]` 89 min as GitHub was busy; then the version push ran full, not catch-up, because `main` had brought shared files) – both green, no failure; waited ~4 h for the version claim behind other tasks.

### For 0536e
Cells with units: WLL ("3.15 t"), Mass ("22 kg"), and the summary line under the table ("Rating 6.62 t · load 6 t").
Use is a percent. All built in `lifting_gear_list.rows()` / `.gear().summary`.

### Open points
- The hook row (crane hook / fixed point) shows no WLL or use when the card's hook has no WLL entered.
- The gear list shows the set's own "Rigging" row only when a set exists; mixing a set with old fields uses the set.
- The sheet's Rigging line reads "name – N items, M kg".
