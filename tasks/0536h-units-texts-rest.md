# 0536h – Units 4d: the rest in your units – people, looks, welds, import, house, clash, the measure tool

**Who:** worker · **Status:** open – can start (0536a merged 0.2.383) · **Branch:** `task/0536h-units-rest`
**Started by:** lead, 6 Dec 2026 23:5x (study 0536 picked 5 Dec 23:03) · **Model:** Sonnet · effort Medium
**Area:** one-line text changes (a number + its unit → `core.units.show(...)`) in the inventory's areas (`tasks/0536/
inventory.csv`) **"people, props, placing"** (31: `core/people.py`, `core/place.py`, `people.py`, `ops_place.py`,
`ui_place.py`, `props_scale.py`), **"looks, decals, assets"** (25: `core/finishes.py`, `assets_scene.py`, `decals.py`,
`core/assets_pack.py`), **"welds"** (18: `core/weld_cad.py`, `welds.py`, `weld_symbols.py`, `ui_welds.py`, `ops_welds.py`,
`core/welds.py`, `blender/weld_cad.py`), **"import + structure"** (11: `import_settings.py`, `importer/mesh_reader.py`,
`core/export_mesh.py`, `reimport.py`), **"house"** (7), **"clash check"** (3), **"measure + section"** (3),
**"render, video, labels"** (3), **"app, settings, panels"** (8: `ui.py`, `ops_panels.py`, `core/locations.py`) and
from **"other"**: `ops_main.py` (9), `demo.py` (5), `core/pdf.py` (4), `core/studio.py` (3), `sheet.py` (3),
`ops_drawn.py` (3), `drawn.py`, `core/presets.py`; **the measure tool's own unit list** (`core/measure.py` `UNITS` MM /
M / INCH per scene, `ops_measure.py`, its panel) gets **"As my units"** – the new standard for new projects – and keeps
MM / M / INCH as an override; tests; a new `tests/test_units_texts_rest.py`.
**Not:** `props.py` (0536d); lifting (0536e – after 0546); cables / sea / weather (0536f – after 0532b); CNC / motion
(0536g); `core/tools.py` (0536g); the web page and outputs (0536i); lessons (0536j); the PC check / test tour /
self-test (stay metric); files programs read (`units.machine`).

## Owner's picks (5 Dec 2026 23:03) – the table at the top of `tasks/0536-study-units.md`

As 0536g: every value a user reads follows his units; stored values stay SI; digits grouped by a space; decimal sign
his own → the organisation's → the PC's → point; files programs read keep the point. The study's U4d line: the measure
tool's own list becomes "As my units" + an override.

## Today (lead's check on `main` 0.2.389)

- `core/units.py` as in 0536g's brief (`show`, `machine`, `current()` = Metric with the PC's decimal sign until 0536b,
  `METRIC_CHOICE` for tests, `PLAIN`).
- The measure tool's `UNITS` is a stored scene enum: **append "As my units" at the end with an explicit number**, keep
  the old items' numbers (an old project's saved MM reads MM – test it); a new project starts on "As my units".
- 0476a and 0508 run now in the welds / looks lists and the material picker – your lines are text lines inside them;
  whoever merges second merges `main`. `ui.py`: 0508 adds picture strips – your 5 places are other lines.

## Do

1. Per place: **value or name** (names stay: a decal's "M8", a part kind's size in its name); values → `units.show`.
2. The measure tool: "As my units" (sizes in his Sizes unit, distances in his Distances unit by the measured length –
   say the rule you choose, e.g. below 1 m = Sizes), the override list as today; its guide line and tooltip.
3. Tests with `choice=units.METRIC_CHOICE`; an Imperial case and a comma case per file; the measure tool's old saved
   values read the same.
4. Re-run the inventory: your areas at 0 places left, or each left one listed with why.
5. No picture changes on the web machine (check the guide pictures with these texts).

## Done when

- [ ] the listed areas at 0 places left (or each listed with why); the measure tool's "As my units" + override
- [ ] tests: metric unchanged with the point choice; Imperial and comma cases; old measure settings read the same
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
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

**Chat / date:** Claude Code on the web (Sonnet 5.5), 7 Dec 2026

**What changed:**
- **The measure tool:** a new item **"As my units"** (number 3, the old items keep 0–2) and it is the standard for a new
  project. The rule: a length below 1 m is written in the user's **Sizes** unit, from 1 m up in his **Distances** unit
  (a size line "500.0 × 250.0 × 100.0 mm" or "5.00 × 3.00 × 0.50 m" uses the biggest side to choose; the copied value
  has no grouping spaces). mm / m / inch stay as an override; the Units row is now a drop-down (four items did not fit
  the popover). Its guide line and tooltip say so. A project that saved mm / m / inch reads the same (tested with a
  real save and open). `fields.json` re-recorded (the setting's default is now "As my units").
- **`core/units_text.py` (new, ~30 lines):** `mm()`, `m()`, `deg()` = `units.show` that keeps the *old decimals* while
  the user is on the Metric standard for that kind (a message that said "12 mm" still says "12 mm"), and takes the
  unit's own decimals in Imperial; the decimal sign comes from the choice.
- **Messages through it (about 55 places):** people (walk / reach warnings, the self-check), props placing (moved,
  on the floor, edge picked), welds (list rows, gap and leg messages, groove / fillet notes), clash rows (`clash.mm`),
  CNC-run "past its travel", decals' size, drawn hoses / chains, import "parts under …", select-small, camera path,
  re-import "moved", assets-scene checks, house sun angles, the demo's notes, sheet messages, output-size note.
- `tools/units_inventory.py`: "360° photo" is no longer counted as an angle (32 false places).

**Tested and measured** (4-core web machine, bpy module): new `tests/test_units_texts_rest.py` (11 tests: metric with
the point choice reads as before, an Imperial and a decimal-comma case, old measure units, the number-3 item, a saved
"mm" project reads mm); the tests of every changed area (welds, people, place, clash, xviews, decals, import, house,
measure, CNC run, user guide, compat fields) – 574 passed, 1 xfailed. Inventory "the rest": 290 → 207 places (of which
32 were false "360°" hits). GitHub: 2 full runs (the first with 1 red job: a timing check in lifting, `test_drag_is_no_slower_with_the_plan`, 0.451 s against a limit of 0.448 s on a busy runner – passes locally, re-run green; the claim then took a second full run, because the merge of `main` brought shared files).

**Left on purpose (207 places, not 0)** – each kind has one reason:
- **55 settings and 29 setting names / 6 panel labels with "(mm)", "(°)" …** (`props.py`, `ui.py` "Max size (mm)", "Bleed
  (mm)", `ui_place.py` "Position (mm)", `weld_symbols` "Length (mm)", `xviews` X / Y / Z): the property *stores* mm / m
  and the user types that number – showing another unit means converting the field, which is **0536d** ("shown fields").
  `props.py` is 0536d's file anyway. "Lens (mm)" stays mm (a lens is always mm).
- **63 tooltips and 94 other fixed texts** with an example in the text ("Slow and relaxed: 0.9 m/s", "1.65 m", "VDI … Ra 1.6 µm",
  finish and drill-point descriptions, enum items): Blender evaluates an enum item's description once at start, so it
  cannot follow the choice; most are a name or a standard's value (VDI, "118° drill", "A4: 297 × 210 mm"), not a measured
  value. A person's height names the preset ("1.75 m").
- **Typed input** (`ops_place.py` "type a number (mm)", `ops_xviews.py` "{typed} mm along its way"): the modal reads
  millimetres; reading the user's unit there is 0536b's "read" side.
- **Files and other programs:** `core/pdf.py` (PDF operators in pt / cm / m, an output → 0536i), `importer/mesh_reader.py`
  (the importer's own process, the model's units), `core/export_mesh.py` (the file's unit), `core/house_scene.py` /
  `core/house_hash.py` (the house format's checker texts), `core/tools.py` (0536g), `core/compat_fields.py` ("in" = the
  word), 9 more "in" = the word.
- `core/measure.py` `angle_text` stays "35.00°" (angles are degrees in both systems; the Angle kind's radians come with 0536b).

**Owner's check:** Open Measure on the top bar: the Units row is now a drop-down that starts on "As my units". Measure
a 500 mm face gap: it reads "500.0 mm"; a 2.5 m distance reads "2.50 m". (Switching the app to Imperial comes with 0536b –
nothing to see before.) Open an old project that used inch: it still says inch.

**Open points / follow-up tasks:** the fixed-example tooltips could be rewritten when the settings window (0536b) can
rebuild enum texts at a unit switch; 0536d takes the stored-mm settings; 0536b needs `units.set_current` called from
the choice (the measure tool reads `units.current()`).
