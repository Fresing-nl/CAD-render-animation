# 0536e – Units 4a: lifting texts in your units

**Who:** worker · **Status:** done (0.2.501) · **Branch:** `claude/modest-volta-3v29w1`
**Started by:** lead, 12 Dec 2026 17:2x (study 0536, picked 5 Dec 23:03) · **Model:** Opus · effort Medium
**Area:** one-line text changes (a number + its unit → `core.units.show(...)` / 0536h's `core/units_text.py`) in the
inventory's area **"lifting"**: `core/lifting*.py`, `blender/lifting*.py`, `blender/ui_lifting*.py`,
`blender/ops_lifting*.py`, `setup_crane.py`, `ops_setup_crane.py`, `crane_example.py`, `lifting_zones.py`,
`lifting_rope.py`, `gear_window.py` / `own_gear.py` texts; **the crane dialog's `UNIT_WORDS`** (`ui_lifting_make.py`);
a new `tests/test_units_texts_lifting.py`.
**Not:** `props.py` and every setting's label (0536d, running beside you in the same `ui_*` files – your lines are the
texts); **the plan sheet family** `blender/lifting_plan.py`, `core/lifting_sheet.py`, `core/lifting_drawing.py`,
`core/lifting_gear_list.py`, the DXF / PDF (outputs → **0536k**, after you and 0612); `tour_sets/*`, the PC check, the
self-test (stay metric – pick 9); `core/lifting.py`'s `LENGTH_UNITS` / `MASS_UNITS` (the units **a load-chart file is
written in**, not what is shown); files programs read (`units.machine`).

## Goal

Every lifting number a user reads in the app – check rows, warnings, the gear window, hover texts, rigging, zones,
reach, the crane dialog, multi-crane share bars, wraps, own gear – follows his units (Metric / Imperial / per kind,
decimal sign, his decimals). Stored values stay SI.

## The owner's picks (5 Dec 2026 – the table at the top of `tasks/0536-study-units.md`)

As 0536g / 0536h: every value a user reads follows his units; stored values stay SI; digits grouped by a space; decimal
sign his own → the organisation's → the PC's → point; files programs read keep the point. Pick 6 ★ mass / force
imperial = **lb, kip, kip·ft** (a moment in t·m → kip·ft). Pick 4 Sizes (mm / in) and Distances (m / ft) – choose per
text by what it is (a shackle pin Ø = Sizes; a boom length, a radius, a clearance = Distances); say the rule.

## Background

- **0536h's report is your pattern** (`core/units_text.py`: `mm()`, `m()`, `deg()` keep the old decimals on the
  Metric standard so a metric text reads exactly as before; tests with `choice=units.METRIC_CHOICE`; an Imperial and a
  comma case per file; "value or name" per place – names stay).
- Inventory on 12 Dec (`python3 -I tools/units_inventory.py --csv /tmp/inv.csv`, area "lifting"): **439 texts** –
  most in `core/lifting.py` 44, `core/lifting_zones.py` 32, `core/lifting_own.py` 29, `core/lifting_wrap.py` 28,
  `core/lifting_gear.py` 26, `ui_lifting.py` 23, `core/lifting_multi.py` 22, `core/lifting_path.py` 20,
  `core/lifting_reach.py` 20, `core/lifting_library.py` 19, `core/lifting_shapes.py` 19, `lifting_rig.py` 16,
  `core/lifting_hoist.py` 15 … (the tour sets' 24 and the plan sheet family's ~20 are not yours).
- Kinds you need beyond 0536h's helpers: mass (t → lb / kip by size: say the rule), force (kN → kip / lbf), moment
  (t·m → kip·ft), pressure (kPa → psi; ground pressure), speed (m/s, m/min). Add them to `core/units_text.py` (your
  lines at its end) or call `core/units.py` directly – one way, say which.
- 0612 (multi-crane plan sheets) runs beside you in the sheet files – not yours; `core/lifting_multi.py`'s texts are.

## Do

1. Per place: **value or name** (names stay: "WLL 2 t" in a gear name, a chart file's column header); values →
   `units.show` / `units_text`.
2. The crane dialog: `UNIT_WORDS` (31 m, 6 mm, 26 t, 12 °, 4 m/s, 2 t·m fields) shows the user's units; a typed value
   is read in them (`units.read`) and stored as before.
3. Tests with `choice=units.METRIC_CHOICE` (texts unchanged); an Imperial and a comma case per file; a check row's
   limit and value in the same unit; the crane dialog round trip.
4. Re-run the inventory: area "lifting" at 0 places left except the listed ones (tour sets, plan sheet family, names –
   each kind with why).
5. No guide picture changes (they are metric). Function entries' `changed=` only where a visible text changed in a
   function's own panel.

## Done when

- [x] area "lifting" at 0 places left (or each listed with why); crane dialog in the user's units
- [x] tests: metric unchanged with the point choice; Imperial and comma cases per file
- [x] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"**
- [x] TASKS.md: this row done; 0536k's row: "can start when 0612 is merged" (if 0612 merged first: "can start")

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

**Chat / date:** Claude Code on the web (Opus), 12 Dec 2026

**What changed:**
- **`core/units_text.py`** (end of file): `t()`, `kg()`, `kn()`, `tm()`, `kpa()`, `speed()`, `size()`, `dist()`, `cm()`,
  `angle()`, `number()` – each takes the value in the unit the old text used, keeps its decimals on the Metric standard
  (`"g"` = the old `:g`). **Rules:** every mass in the Mass unit (Imperial lb – one unit for all masses, never a switch
  by size, so a check row's value and limit always read alike); force kN → kip, moment t·m → kip·ft, ground pressure
  kPa → psi, speed m/s → mph; a text written in mm is a **Size** (in), in m a **Distance** (ft), in cm `cm()`; a hoist's
  own "25 kg" stays kg on Metric (`metric="kg"`). Points "(x, y) m" use "; " between the numbers with a decimal comma.
- **About 250 places converted** (by file: `core/lifting.py` ~40 – its `_t` / `_ft` / `_pa` carry every check row –,
  `lifting_zones` 22, `lifting_hoist` 10, `lifting_own` ~25, `lifting_wrap` 20, `lifting_multi` 17, `lifting_path` 25,
  `lifting_reach` 16, `lifting_set` 9, `lifting_snap` ~15, `lifting_hang` 3, `lifting_setup` 1; blender: `ui_lifting` 17
  (readout, CoG, ground now, share bars …), `lifting_rig` 11, `setup_crane` 6, `lifting`, `lifting_path`, `ops_lifting`,
  `ops_lifting_rig`, `ui_lifting_multi`, `lifting_multi_sets`). Old `{:,.2f}` commas are now no-break-space groups
  (from 5 digits), minus "−" – the owner's pick.
- **The crane dialog:** on Metric with a point the dialog is as before (the numbers, "Lengths in m, masses in t").
  Otherwise each field with a unit is drawn as a text twin (`<field>_u`, get / set) in the user's units – "111.5 ft",
  "88 000 lb", lists "80.0, 100.0, 120.0 ft" (";" with a comma) – read back with `units.read` (any unit may be typed)
  and stored in the field as before; a text that cannot be read is kept out and its reason drawn under the fold. Its
  range / mass / size problems (`lifting_model/params.py`) and the tail-swing line follow the units too.
- New tests: `tests/test_units_texts_lifting.py` (helpers + dialog round trips, 9), `_a.py` (6), `_b.py` (11), `_c.py`
  (7) – Metric as before, Imperial and comma per file, a check row's value and limit in one unit.

**Left on purpose (inventory "lifting": 439 → 189 texts):** tour sets (27, pick 9); the plan-sheet family + the zones
HTML / SVG page and `lifting_zones.needed_line` (~30, outputs → 0536k); gear and shape catalogue **names** (~45:
"Bow shackle 4.75 t", "chain link 10 mm"; `lifting_gear.label` too – `ui_lifting.gear_label` reads it back for "per
leg"); the load-chart **file format** words (`lifting_library` 19: "radius (m); capacity (t)", example rows, a field's
file unit) and `lifting_setup`'s messages in the set-up file's own units; setting labels "Counterweight (t)", "Mat (m)",
"Allowable (kPa)" … (0536d, shown fields); fixed rule texts ("amber from 3°, red above 6°", "0° … 90°", OSHA "10 ft
(3.05 m)"); developer self-checks read by tests / tour / PC check (`check_rig`, `check_hang`, `lifting_rope.check`,
`crane_example`); code docstrings; `lifting_path.DATA_BOX` (a stored callout template, an output → 0536i/k); own-gear
position **names** ("at +0.5 m", user-renamable keys); wind area per tonne (m²/t – no kind); "bar" = a round bar.

**Tested and measured** (4-core web machine, bpy module): the 4 new files (33 tests) and the lifting suites of every
changed module run by the three subagents: ~2,130 + 574 passed, 11 xfailed; one existing test changed
(`test_lifting_multi.py`: "−180°"). GitHub: 2 full runs – the `[full run]` (1 piece red: `ui_test_lesson_independent`'s simulated Ctrl+Z did not reach the app, no changed file involved; re-run of that job green) and after the claim a full run on the merge (green; `main` brought shared files, so no catch-up).

**Subagents:** three writers (one owner per file: A core checks, B core rigging / multi / own / path / reach, C blender
files); the worker wrote the helpers, the crane dialog and `params.py`, reviewed the leftovers and made A's point
"(x, y)" use "; " with a comma like B's.

**Open points / follow-up tasks:** unitless factors ("1.4 ×") and percentages keep a point with a comma user (no kind);
the gear button names stay metric names; 0536k takes the plan sheet, zones page and `DATA_BOX`.

**Owner's check:** Fresing menu > Units > Imperial. Open the crane example (8 Lifting plan): the readout says radius and
hook height in ft, the check rows (crane use, outriggers, ground) say lb / kip / psi, each row's value and limit in the
same unit. Equipment > Make a crane…: the numbers read "111.5 ft", "88 000 lb"; type "100 ft" in Boom fully out – it
takes it. Back to Metric: everything reads as before.
