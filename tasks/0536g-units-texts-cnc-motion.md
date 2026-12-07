# 0536g – Units 4c: CNC, motion and way-cover texts in your units

**Who:** worker · **Status:** done – 0.2.393 · **Branch:** `task/0536g-units-cnc-motion`
**Started by:** lead, 6 Dec 2026 23:5x (study 0536 picked 5 Dec 23:03) · **Model:** Sonnet · effort Medium
**Area:** one-line text changes (a number + its unit → `core.units.show(...)`) in the CNC and motion files of the
study's inventory (`tasks/0536/inventory.csv`, areas **"CNC / milling"** 50 places and **"motion"** 40 places):
`blender/gcode.py`, `doublearm.py`, `ops_doublearm.py`, `rotary.py`, `machining.py`, `toolpath.py`, `ui_gcode.py`,
`ops_gcode.py`, `ui_coolant.py`, `tc_person.py`, `core/toolpath.py`, `core/liquid.py`, `core/machining.py`,
`core/gcode.py`, `core/tools.py` (10 – CNC tools, listed under "other"); `blender/ui_motion.py` (14, incl. its private
`_mm`), `waycover.py`, `ui_waycover.py`, `core/waycover.py`, `kinds.py`, `ops_cylinders.py`, `cylinders.py`,
`lead_motions.py`, `joints.py`, `hover.py`, `core/keys.py`, `animation.py` (4), `states.py` (3); their tests; a new
`tests/test_units_texts_cnc_motion.py`.
**Not:** `props.py` (setting names and the 44 hand-labelled settings are 0536d's); Blender's own number fields; G-code
and other files programs read (they keep the point and mm – `units.machine`); the PC check, test tour and self-test
texts (they stay metric – 0536 pick 9); lessons (0536j); the web page (0536i); the choice itself (0536b).

## Owner's picks (5 Dec 2026 23:03) – the table at the top of `tasks/0536-study-units.md`

Every value a user reads follows his units (★ B, `core/units.py`); stored values stay SI; digits grouped by a space;
**decimal sign: his own → the organisation's → the PC's Windows sign → point**; files programs read keep the point.

## Today (lead's check on `main` 0.2.389)

- `core/units.py` (0536a): `show(value, kind, *, stored=None, unit=None, choice=None, decimals=None, word=True,
  trim=False, sig=None)`, `machine(value, digits)`, `current()` (until 0536b: **Metric with the PC's decimal sign** –
  so on a Dutch / German PC "12.5 mm" becomes "12,5 mm" as soon as a text goes through `show`: that is the owner's pick),
  `PLAIN` (the old `_mm()` text byte for byte), `KINDS` with `size` (mm / in), `distance` (m / ft), `mass`, `force`,
  `moment`, `pressure`, speeds, `feed`, `turning`, `angle`, `volume`, `acceleration`.
- 0536a's report: `ui_motion.py`'s `_mm` → this task; °/s² stays with Angle as written; flow (l/min) and area are not
  kinds yet (leave such texts, list them).
- Re-run the inventory as your checklist: `python3 -I tasks/0536/inventory.py` (or `tools/units_inventory.py` if 0536a
  moved it) – your areas must end at 0 places left, or each left one listed with why (a name, not a value: "WLL 2 t" in a
  part's name stays).

## Do

1. Per place: decide **value or name** (a value moves to `units.show(v, kind, stored=…)`; a name stays). Keep the same
   decimals as today unless the preset's are clearly better; mm-sized things are kind `size`, site-scale lengths
   `distance`, feeds `feed`, spindle speeds `turning`.
2. Tests compare texts with `choice=units.METRIC_CHOICE` (point) so they are the same on every PC; add one test per
   file that the Imperial choice gives inches / feet / lb, and one that the comma choice gives "12,5 mm".
3. `animation.py`, `states.py` and `ui_motion.py` last: 0480f changes them now (a step kind, its box) – whoever merges
   second merges `main` first; the lines differ.
4. No picture changes on the web machine (Linux, point) – check the guide pictures that show these texts are unchanged.
5. A short guide line in 6 Animation / 4 Motion is not needed (0536j writes the Units chapter); tooltips unchanged.

## Done when

- [ ] the inventory's CNC and motion areas at 0 places left (or each listed with why)
- [ ] tests: metric texts unchanged with the point choice; Imperial and comma cases per file
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
      (nothing to see on a point PC; on his comma PC the motion and CNC texts show "12,5 mm")
- [ ] TASKS.md: this row done

**Running beside it now (lead 6 Dec 23:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green / merging: **0526** (`material_picker.py` 6 lines, `materials.py`, `logic.py`, `ops_main.py`, `tour.py`, `ui.py`
  4 lines) · **0545** gear canvas (`gear_nodes.py`, `ops_gear_nodes.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_snap.py`) – waits for the owner's OK on its pictures
- started 6 Dec 23:4x: **0476a** (new `part_show` files; `joint_show.py`, `prefs.py`, `ui_settings.py` Colours tab) ·
  **0508** (`material_picker.py`, `ops_material_picker.py`, `ui_material_picker.py`, `core/libraries.py`,
  `blender/libraries.py`, `world.py`, `ui.py` strips) · **0516** (new `core/outputs.py`, `render.py`, `video.py`,
  `queue.py` output path, `ops_web3d.py`, `web3d.py`, `web3d_film.py`, `ui_web3d.py`, `core/web3d.py`, `web/fr_page.js`) ·
  **0524** (`ops_copy.py`, `copy.py`) · **0512** (new `travel_check` files, one call in `ops_web3d.py` and the
  save-for-sending places)
- this wave (briefed 6 Dec 23:5x): **0532b** (`blender/paths.py`, `core/paths.py`, new `tools/make_test_lay.py` + its
  test data) · **0480d** (new `anim_bars.py`, `ops_anim_bars.py`; reads `animation.py`) · **0480f** (`animation.py` a
  kind at the end, `states.py`, `turntable.py`, `sequence.py`, `ui_motion.py` step box, `props.py` additions) · **0480i**
  (new `core/freeways*.py`, `blender/freeways.py`, `ui_xviews.py` one row, `props.py` an item at the end of the view
  kinds) · **0536g** (one-line texts in CNC / motion / way-cover files) · **0536h** (one-line texts in people / looks /
  welds / import / house / clash / measure files) · studies **0550–0553** (`tasks/` only)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py`, `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`): add only; whoever merges second merges `main` and adds one more
  to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Sonnet), 7 Dec 2026

**What changed:** 64 of the 92 hand-written places in the CNC / motion / way-cover files now go through `units.show`
(inventory: 92 → 28 left, "through units" 2 → 61): check lines of the double arm, rotary axes, G43 length mismatch, tool
descriptions, cylinder / animation warnings, way-cover lines, toolpath result, joint value text, lead-motion text,
`distance_words`, hover "Hole Ø…". New `mdec=` in `units.show` (decimals a text had in a metric unit; an imperial unit
takes the preset's own, so 10 mm is "0.394 in", not "0 in"). Digits are now grouped and minus is "−" (the helper's
rule), so a few tests changed their expected text (waycover, rotary, couplings).

**Left (28), each on purpose:** areas "mm²" (no kind yet); `l/min` flow (`ui_coolant.py`); G-code and program text
(`toolpath.py` Stock comment, `doublearm.py` test program, `gcode.py` rpm / L words – machine files keep mm);
`joints.py` "round face Ø" (hover parses it; `hover.py` shows the converted one); `kinds.py` MBR line (its `mm`
formatter comes from `paths.py` – 0536f); setting names `Visibility (m)`, `Drop size (mm)`, `Speed (kn / rpm / m/min /
mm/s)` in `ui_motion.py` (0536d "shown fields"); docstrings of `core/liquid.py`, `core/toolpath.py`, a tooltip in `joints.py`,
CSS in `core/keys.py`. One visible change: the operator-hand warning said "15 cm", now "150 mm" (size kind has no cm).

**Tested and measured:** web machine (4 cores, Linux, point): new `tests/test_units_texts_cnc_motion.py` (metric / Imperial /
comma for way covers, tool text, `distance_words`) + the tests of every changed file; GitHub: 2 full runs (the first red:
`test_couplings` expected "-40.0 mm", now "−40.0 mm"; fixed), then a full run on the merge (green), docs run on `main`
(green), release 0.2.393 published and offered. 3 runs in all. No picture changes (point, metric).

**Owner's check:** on a point PC nothing to see. On your comma PC: Motion > Joints value ("Distance: −40,0 mm"), the Double
arm Check lines and a way cover's line show "12,5 mm".

**Open points / follow-up tasks:** `ui_motion.py` setting labels and the `l/min` / `mm²` kinds → 0536d / a later kind.
