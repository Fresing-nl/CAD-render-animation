# 0536d – Units 3 (U3): site-scale fields and hand-labelled settings shown in your units

**Who:** worker · **Status:** open – can start (0536b 0.2.480; 0531, 0533 merged) · **Branch:** `task/0536d-units-fields`
**Started by:** lead, 12 Dec 2026 17:2x (study 0536, picked 5 Dec 23:03) · **Model:** Opus · effort Medium
**Area:** `blender/props.py` (the settings below + "shown" twins), new `blender/units_fields.py` (one helper for every
shown field: get / set / label / redraw on a switch), `core/offshore_units.py` (becomes a thin caller of `core/units.py`
or goes – say which), **only the label / `prop` lines** of these settings in their panels (`ui_*.py`, `ui.py`,
`welds.py`, `decals.py`, `ops_lifting.py`, `xviews.py`, `ops_maker_terrain.py`, `maker_simple.py`, `render_pace.py`,
`screens.py` …), `tests/data/compat/fields.json` (only if a stored field changes – it should not), tests.

## Goal

Every setting whose number the user types or reads shows **his** units: the 27 site-scale lengths (water depth,
layback, vessel length / beam, sea cut-away, cable lengths, sling legs, clearances, zone margin …) in his **Distances**
unit, and the settings that store mm / m / t / ° / mm/min / rpm with the unit written in their name or tooltip ("Max
size (mm)", "Bleed (mm)", "Position (mm)", masses in t …) in his unit for that kind – with the unit in the label. Stored
values stay as they are (SI / the stored unit); nothing in a project changes.

## The owner's picks (5 Dec 2026 – the table at the top of `tasks/0536-study-units.md`)

Pick 1 ★ B – the app's own units (`core/units.py`); **Blender's own fields where they fit** (part sizes keep drag,
Ctrl+wheel, "2 ft 3 in"). Pick 4 ★ two kinds of length: Sizes (mm / in) and Distances (m / ft). Pick 5 decimal inches,
feet + inches a choice. Pick 8 the app reads 2,5 as 2.5 where it reads the text itself.

## Background (read first)

- The study's report §1 (27 site-scale fields of 114 Blender length fields – they share the scene's one length unit
  with the 87 part-scale ones today), §5 ("0531's water depth and layback in metres are the first 'shown' fields – a
  FloatProperty with get / set in metres and the unit in the label; U3 swaps the fixed factor for `units.show` / the
  Distances unit"), §7 open points (**what Blender does with "2,5" in a field with `unit="NONE"` – measure first**).
- **Today's pattern:** `props.py` `_shown_get` / `_shown_set` (~3556) over `core/offshore_units.py` – `sea_layback_m`,
  `sea_depth`, `sea_laid`, `mbr` (~3792–3810, ~6851).
- 0536h's report: "55 settings and 29 setting names / 6 panel labels with '(mm)', '(°)' … the property stores mm / m and
  the user types that number – showing another unit means converting the field, which is 0536d. 'Lens (mm)' stays mm."
  0536b: the scene's length unit follows Sizes (`units_choice.apply_scene`); `units_choice.screen_choice()` is what the
  screen draws (Metric in a Learning hub project – pick 9).
- Re-run `python3 -I tools/units_inventory.py --csv /tmp/inv.csv`: rows with `what = setting` are your list (281 on 12
  Dec: 213 Blender unit, 30 unit in the name, 25 in the tooltip, 13 in the code name; 246 in `props.py`).

## Do

1. **Measure first (report):** typing "2,5", "2.5", "2 ft 6 in", "100 mm" into (a) a Blender length field, (b) a
   `unit="NONE"` shown field, under Metric and Imperial and the comma choice; what Blender stores. Decide the shown
   field's subtype from that (the study's route B: Blender's own length fields **stay** for part-scale sizes; site-scale
   ones become shown fields in Distances).
2. **One helper** `blender/units_fields.py`: `shown(key, kind, stored="m")` → get / set pair (through `core/units.py`
   `show` / `read`, the stored unit, the user's choice incl. decimals), `label(text, kind)` → "Water depth (ft)", and a
   redraw of the panels on a units switch (0536b's switch calls it). Replace `_shown_get` / `_shown_set` with it.
3. **The list:** the 27 site-scale fields → Distances shown fields; the hand-labelled settings (unit in name / tooltip /
   code name) → shown fields of their kind (mass, speed, feed, turning speed, acceleration, angle where stored in °,
   sizes stored in mm); labels with the unit; tooltips without a fixed unit. **Stay:** "Lens (mm)", the PC check / tour
   / self-test (pick 9), the owner checks; Blender's own part-scale length fields (they follow the scene already). List
   each setting with what it became (a table in the report, or `tasks/0536d/fields.md`).
4. **Typed input in modals** (0536h's leftovers: `ops_place.py` "type a number (mm)", `ops_xviews.py` "{typed} mm along
   its way") – read the user's unit through `units.read`; the hint says the unit.
5. **Saved data:** stored fields unchanged (`fields.json` unchanged – a test says so); shown twins are not saved.
6. **Speed:** a panel with 20 shown fields draws as fast as before (± 0.1 ms, measured); a units switch with 11,228
   objects stays under 0536b's 57–68 ms.
7. Tests: per kind a round trip metric / imperial / comma; a stored value unchanged by a switch; the measure from step 1
   as a test of the shown field's typing; a real-app test (`tools/ui_test_units_fields.py`: Imperial → the sea's water
   depth in ft, type 100 → stored 30.48 m; Ctrl+Z; back to Metric).
8. Guide: Units – "which fields follow your units" (short), search words.

## Done when

- [ ] the 27 site fields and the hand-labelled settings shown in the user's units with the unit in the label (the table
      of what became what); stored values and `fields.json` unchanged
- [ ] one helper; 0531's shown fields moved onto it; modals read the user's unit
- [ ] typing measured and tested; speed measured; real-app test
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**
- [ ] TASKS.md: this row done

## Not in this task

Texts in messages / summaries / tooltips that are not a setting's label (0536e lifting, 0536f cables / sea / weather –
running beside you in the same `ui_*` files: **your lines are the settings' label / `prop` lines, theirs are the
texts**); outputs (0536i / k); lessons (0536j); organisation presets (0536c).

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

**Chat / date:** Claude Code on the web, 12 Dec 2026 (one session, no subagents – the work was one shared helper and
many one-line label changes; the independent check of typing is the real-app test).

**What changed:**
- **One helper** `blender/units_fields.py`: `twin(cls, key, kind, stored)` adds two unsaved FloatProperty twins with
  get / set over the stored setting before the class is registered (`<key>_u` with the stored precision, `<key>_u_i`
  with imperial decimals – no fewer than the stored precision shows); `prop(layout, owner, key, text=)` draws the right
  one with the unit in the label ("Water depth (ft)"); `label`, `unit_word`, `typed_number` / `show_number` for the
  modals. The factor comes from the new `core/units.field_unit(kind, stored, choice)`: **while the user's unit for a
  kind is Metric's standard, a field keeps its stored unit** (Metric users see exactly what they saw before: m, mm,
  m/min, t …); ft+in shows as decimal ft (distances) or inches (sizes).
- **What became what:** `tasks/0536d/fields.md` – 66 settings in 25 classes (distances, sizes, mass, force, speed, feed,
  turning, acceleration, angle, sea speed) and the list of what stays. 0531's hand-made twins (`_shown_get` /
  `_shown_set`) are gone; their 5 names (`sea_depth_m`, `sea_layback_m`, `sea_laid_m`, `mbr_m`) are kept as twin names.
- `core/offshore_units.py` is a thin caller of `core/units.py` (no own factors any more).
- **Modals:** Place (Move: the size unit, Turn: °) and Exploded views read typed numbers in the user's unit and take a
  comma or a point alike; the hint names the unit.
- **Stored data unchanged:** no stored setting changed; twins are skipped by `compat.saved_fields()`; `fields.json`
  lost only the 5 derived lines of 0531's old twins (they were never choices).
- The highlight (lessons, Show me, the function list) takes a twin for its stored setting (`units_fields.KEY_OF`): the
  function list keeps naming `hs`, `mbr`, `clearance_m`.
- Guide: Units – "Which fields follow your units" (short); `SEARCH-WORDS.md` #units row: "unit in brackets, in my units".
  Units' tip text: number fields want a point ("2,5" in a number field reads 2 + 5).
- `core/functions` scanner and `tools/tooltip_report.py` read `UF.prop(layout, owner, "key")`; `functions_dump.json`
  follows (sea_bends: `mbr`, "Min. bend").
- No PC-check line, tour stop or function entry: no new function – existing rows show other units.

**Tested and measured** (web machine, 4 cores, Blender 5.2.3):
- **Typing (step 1, real Blender under xvfb, `tasks/0536d/real_typing.py`, results `real_typing_result.txt`):** Blender's
  length field (Metric/mm): "2,5" → 0.007 m (read as 2 + 5 mm), "2 ft 6 in" → 0.762 m, "100 mm" → 0.1 m, "5/2" works;
  Imperial/in: "2.5" → 0.0635 m, "2,5" → 0.1778 m. A shown field (no unit): "2,5" → 7 (Metric) / 7 ft (Imperial),
  "2.5" in Imperial → 0.762 m, "5/2" works, "2 ft 6 in" / "100 mm" / "1 500" are refused and the value is kept. So: the
  shown field takes plain numbers in the unit its label names; Blender's own fields stay for part-scale sizes.
- **Speed:** 20 shown fields read as a panel draws them (twin + label): +0.03 ms a draw, Metric and Imperial
  (`tasks/0536d/speed.py`, bpy module). A units switch on 11,228 objects (0536b's `measure_switch.py`): 74 / 65 / 63 ms
  (first with warm-up; 0536b measured 57–68) – the twins add nothing to a switch (nothing stored changes).
- Tests: `tests/test_units_fields.py` (83: per kind a round trip Metric / Imperial / comma / comma-imperial, metric
  factors exactly 1, twins read / write the stored setting, Imperial water depth 100 ft = 30.48 m, labels, every twin
  has a tooltip, twins not saved / not in `fields.json`, a panel draws the twin, modal typing, the highlight);
  `test_offshore_units.py` rewritten for the real factors. Real app: **`tools/ui_test_units_fields.py` 12/12** (Imperial
  → Water depth (ft) clicked, typed 100 + Return → 30.48 m stored, Ctrl+Z → 20 m, Metric back); `ui_test_sea.py`
  passes again with the highlight fix.
- Runs: 3 full runs. 1st red (two panel tests looked for the old labels – fixed; the drag timing of
  `test_lifting_path_app`, flaky); 2nd green after re-running one flaky piece (`test_lead_bars`: it holds a list item
  while the list grows – red in 2 of 3 runs here, worth a fix in its lane); 3rd after the merge of `main` (code
  conflicts settled by hand in five panel files, so full again): green after re-running a lost artifact upload,
  `test_lead_bars` and 0660's new `test_thinning_is_quick` timing. Released as 0.2.511.
- Not redone: the guide's panel pictures (labels now carry their unit).

**Open points / follow-up tasks:**
- The "speed" kind's Imperial unit is mph (wind / vehicles): a cable speed of 10 m/min shows as 0.373 mph. A sea / cable
  user may want ft/min – a preset question for the owner (Settings > Units can pick ft/min per kind today).
- A twin's decimals are fixed per unit system (stored precision in Metric, imperial decimals otherwise); the comma
  choice's decimals and own presets' decimals do not change a field's decimals (texts do).
- Number fields (Blender's and shown) want a point: "2,5" reads as 2 + 5. Said in the Units tip and the guide; Place
  and Exploded views take both.
- Not done (named in `fields.md`): the lifting and terrain operators' dialog fields (form windows need their own twin
  path), the workshop maker's fields (lanes 0621 / 0622), angular CNC rates (no kind).

**Owner's check:**
1. Fresing > Units ▸ **Imperial**.
2. 5 Scene & Render > Background & surroundings: Background **Sea**. The rows read "Water depth (ft)", "Water level
   (ft)", "Height Hs (ft)" … with feet values.
3. Click the Water depth number, type **100**, press Enter: it shows 100. Fresing > Units ▸ **Metric**: it shows 30.5 m.
4. Ctrl+Z: the old depth comes back.
5. 2 Structure > Place: click a part, **Move with mouse**, type **2,5**: the line at the bottom reads 2.5 with the unit
   (mm in Metric, in in Imperial); Esc puts it back.
