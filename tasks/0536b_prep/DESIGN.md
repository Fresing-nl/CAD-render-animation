# P0536b – prep of task 0536b "Units 2a: the choice" – DESIGN

**Prep session:** Claude Code on the web, 11 Dec 2026 (session branch `claude/kind-turing-7sg8b1`). **Prototype:** branch
`prep/0536b-units-choice` (never merged; no version, no claim, no `[full run]`). Read with: the owner's picks in
`tasks/0536-study-units.md` (section "Owner's picks"), the helper's report `tasks/0536a-units-helper.md`.

## 0 · In short

- **Nothing on `main` blocks 0536b any more** except the lead's wish to land **0585f (Settings sections registry)** first.
  0536b needs **no edit of `prefs.py`** (its store is its own file, like the study said) and **one line** in each of
  `ui_settings.py` (`TABS`), `ui_topbar.py` (the menu line) and `__init__.py` (the register hook). With 0585f merged
  first, the `TABS` line becomes a `section(...)` call – the page's draw is already its own module (`ui_units.py`).
- The prototype runs: **Fresing > Units: Metric ▸** (Metric · Imperial · Mine · Save · Save as… · Per kind…),
  **Settings > Units** (13 kinds with unit + decimals, decimal sign Follow / Comma / Point, knot kn / kt, feet + inches
  1/16–1/64, own presets, this project's **Units for outputs**), `<config>/fresing_units.json`, Blender's own fields
  following Sizes, the Learning hub kept metric, the decimal-comma tip's rule. 20 tests (11 no-Blender, 9 bpy) + a
  real-app run with pictures (`img/`).
- **Measured** (web machine, 4 cores): a switch on 11,228 objects **57–68 ms**, the depsgraph sees **the scene only**
  (0 objects, 0 moved), the project is **not marked changed**; opening an 11,228-object mm project as an Imperial user
  0.98 s (0.94 s as Metric – the load handler costs ~40 ms); the undo / redo handler with nothing to set 47 µs. Real
  app: Ctrl+Z after a switch takes the cube back and keeps the user's inches; Ctrl+Shift+Z too.
- **One hidden coupling found:** `lifting_plan.units(scene)` read the scene's length unit to choose mm or m for the plan
  sheet – once the scene follows the user's Sizes, an Imperial user would have flipped every plan sheet to metres. The
  prototype keeps the project's own unit in `fr_plan_length` the first time the user's units replace it (0536i then
  moves the sheet to the output units).
- **6 questions for the owner** (section 7), all with a ★; **3 for the lead** (section 8).

## 1 · What 0536b builds (the picks it carries)

| pick | in 0536b |
| --- | --- |
| 2 – yours for the screen + "Units for outputs" per project | the per-user file; the project's stored output units (the units themselves, the name only a label) |
| 3 – Fresing menu > Units ▸ | Metric · Imperial · Company / Department (0536c fills it) · Mine · Save as… · Per kind… |
| 7 – knot symbol per user, kn standard | Settings > Units, "kn = knots · kN = kilonewton" in its tooltip |
| 8 → the one-time decimal-comma tip | `tip_due()` + where it shows (Q3) |
| 9 – the owner's checks stay metric | Learning hub projects draw Metric; the PC check's header says "metric" |
| note – decimal sign own > organisation > PC > point | Follow / Comma / Point; `organisation()` returns None until 0536c |
| note – named presets per user | Save, Save as…, Delete (rename: in the page, Q1) |
| 23:03 – Volume + Acceleration rows | the 13 kinds of `core/units.KINDS` |

Not 0536b: company / department presets and the organisation's standard (0536c), "shown" fields (0536d), texts per
lane (0536e–h), the outputs themselves (0536i – they call `units_choice.output_choice(scene)`), lessons + guide chapter
(0536j).

## 2 · `main` today (re-checked 11 Dec 23:xx)

- `core/units.py` (0536a, 0.2.383): `current()` = Metric **with the PC's decimal sign** (Windows `LOCALE_SDECIMAL`) –
  so on a Dutch / German Windows the texts that already go through `units.show` (0536g, 0536h: ~120 places) write
  "12,5 mm" today (read from the code, not seen on the owner's PC). `set_current()` is the hook 0536b fills.
- No `fresing_units.json`, no "Units" anywhere in the UI. The settings window's tabs: `ui_settings.TABS` (13 tabs);
  `prefs.settings_tab` keeps the last one (a free string – a new key "units" needs no change there).
- Settings file: `settings_store` keeps every `FRESING_AP_prefs` property in `fresing_settings.json` (only scalars:
  bool / int / float / str / enum / colour) – a list of presets does not fit it; the study's own file stays.
- Scene units: the app template and `ops_import` set Metric / millimetres; `material_sheet`, `material_pictures` set
  Metric on their own scenes; **`lifting_plan.units(scene)`** reads `length_unit` (section 3.7). Nothing else in the app
  reads the scene's units (`grep unit_settings`).
- The Fresing menu: `ui_topbar.TOPBAR_MT_fresing.draw` – 0549a (running: `MARK_FILES`, `mark_icon` only) and 0647
  (brief: the right region only) touch other parts of the file.
- Running beside it on files 0536b touches: **none** of `ui_settings.py`'s `TABS` lines, `ui_topbar.py`'s draw,
  `lifting_plan.py`. 0553b adds one EnumProperty to `prefs.py` (0536b does not touch `prefs.py`).

## 3 · Design

### 3.1 Files (one owner per file)

| file | what | new / changed |
| --- | --- | --- |
| `core/units_store.py` | the file `fresing_units.json` (format, read never fails, broken file kept aside, atomic write, no file for a new user), `Store` (working set, `from`, own sign + knot, own presets, tip), `label()`, `use / set_unit / set_decimals / set_fraction / save / save_as / rename / delete`, `blender_units(preset)`, the output-units text (`output_text`, `output_units`, `output_label`) | new (prototype: 330 lines) |
| `blender/units_choice.py` | the store in memory, `commit()` (write + `units.set_current` + scenes + redraw), `apply_scene / apply_all`, handlers `load_post` / `undo_post` / `redo_post`, `metric_project` (Learning hub), `output_choice(scene)` / `set_output`, the window-manager group `FRUnitsUI` (get / set over the store), the operators, `tip_due` | new |
| `blender/ui_units.py` | `TOPBAR_MT_fresing_units`, `menu_text()`, `draw_menu_line`, `draw_page` (Settings > Units) | new |
| `blender/ui_settings.py` | one `TABS` line + `draw_units` (3 lines) – or 0585f's `section(...)` | one addition |
| `blender/ui_topbar.py` | one line after Settings… (`ui_units.draw_menu_line(layout)`) | one addition |
| `fresing_render/__init__.py` | `units_choice.register()` after `settings_store.register()`, `unregister()` early | two additions |
| `blender/lifting_plan.py` | `units(scene)` reads `fr_plan_length` first | 6 lines |
| `pccheck/core.py` | the text block's first line + ", numbers in metric (your screen: Imperial)" when the user's file is not Metric | one line |
| `tests/test_client_view_frozen.py` | 5 allowed operators + 1 popup, counts (108, 45, 24) | on purpose |
| `tests/data/compat/fields.json` | keys `fr_output_units` (choice), `fr_plan_length` (choice) | `compat_fields.py --record` |
| visible bits | `core/functions/help.py` entry, a tour stop in `tour_sets/crane.py` (HUB_SET, like `keys_tab`), a PC-check line in `pccheck/lines/app.py`, guide section + anchor, `SEARCH-WORDS.md` line, `guide_questions.json` question | additions |

No `props.py`, `prefs.py`, `handlers.py` or `ui.py` edit → lane runs while building (the `__init__.py` change only adds).

### 3.2 The file `<config>/fresing_units.json`

```json
{"format": "fresing-units", "version": 1,
 "working": {"format": 1, "name": "Metric", "level": "mine", "units": {"size": "mm", "distance": "ft", ...},
             "decimals": {}, "decimal": null, "knot": "kn", "fraction": 16},
 "from": "Metric", "decimal": ",", "knot": "kt",
 "mine": [{"format": 1, "name": "Offshore", "level": "mine", ...}],
 "tip": "shown"}
```

- **The working set is the truth**; `from` only names it. Only what differs from a new user's start is written; a new
  user (or one back on plain Metric, follow, kn, no presets, no tip) has **no file** – the file is removed.
- Reading never fails: no file = Metric; damaged = copied aside as `fresing_units.broken-<time>.json` + one note, Metric;
  a newer version read as far as known; an unknown unit keeps Metric's for that kind with a note (`units.from_dict`);
  two own presets of one name or an own preset called Metric / Imperial: the second left out with a note.
- Why not `fresing_settings.json`: a list of presets is no scalar preference (`settings_file.Kind` has none), IT may copy
  a user's units alone, and 0536c's company presets come from the `.frsetup` file in the same shape (`Preset.to_dict`).
- Background Blender (queue, PC check, kit, self-test) reads nothing (`usable()`, as `settings_store`): metric.
  `FRESING_UNITS_FILE` names a file for tests.

### 3.3 Label, Save, Save as (Q1)

`Store.label()` – what the menu and the page say after "Units:" / "In use:":
- the name of the preset the set came from when it still equals it ("Metric", "Offshore");
- "**<name> (changed)**" after a change of one kind, decimals or the fraction (the sea types' "(changed)", task 0402);
- a set that equals a preset by its units reads as that preset (Imperial picked by hand kind by kind = "Imperial");
- "**Custom**" when it came from nothing (its preset deleted) and matches none.
- The user's decimal sign and knot symbol are **his own, beside the preset** – they never make a preset "(changed)"
  (owner's note: the sign is chosen per user).
- **Save** writes the working set into the own preset it came from (greyed for Metric / Imperial / a company preset);
  **Save as…** asks a name (refused: empty, Metric, Imperial, Custom, "… (changed)", a name already there – said in the
  dialog). Changing a kind's unit drops that kind's own decimals (another unit has its own standard).

### 3.4 Blender's own fields follow Sizes

`units_store.blender_units(preset)` → each local scene's `unit_settings`, set only where a value differs (CLAUDE.md
section 8: setting a value it already has costs an update for nothing):

| Sizes | system | length_unit | | Mass | mass_unit |
| --- | --- | --- | --- | --- | --- |
| mm / cm / m / µm | METRIC | MILLIMETERS / CENTIMETERS / METERS / MICROMETERS | | kg / t | KILOGRAMS / TONNES |
| in / ft | IMPERIAL | INCHES / FEET | | lb | POUNDS |
| ft + in | IMPERIAL | **INCHES** (Q5) | | sh tn | POUNDS (Blender 5.2.3 refuses TONS / TON – measured) |

Angle → `system_rotation` DEGREES / RADIANS; `scale_length` 1; `use_separate` off. A Sizes unit metric with a Mass unit
imperial (or the other way) takes the system's standard mass (kg / lb) – Blender has one system for both.

**When:** at a switch (`commit`), after every load (`load_post`, appended after `compat`'s first handler), after every
undo / redo (`undo_post`, `redo_post` – an undo step holds the scene's units of its moment). **Measured**
(`measure_switch.py`, bpy 5.2.3, 11,228 objects, 225 meshes, chains of 10): switch 57–68 ms, one depsgraph update
naming the scene only (0 objects, 0 moved), `is_dirty` stays False; open as Imperial 0.98 s vs 0.94 s. The kept part
tree (`handlers._keep_or_drop`): a scene-only update with no flags is read as a selection (`_only_selection`) – **check
in the build** that a switch keeps it (else it costs one tree rebuild at the next click: 0.08 s at 25k).
**Real app** (`app_shots.py`): cube added + undo step, switch to Imperial, Ctrl+Z → the cube is gone, the scene still
INCHES; Ctrl+Shift+Z → INCHES. (Whether the scene would have gone back to mm *without* the handler was not tried.)

No Scene property with `update=` anywhere (task 0498: ~150 ms a set at 25k objects): the page's fields are
`WindowManager.fresing_units` (`FRUnitsUI`), each an Enum / Int with `get` / `set` over the store – nothing is stored in
the window manager, nothing in a project.

### 3.5 The owner's checks stay metric (pick 9)

- **Learning hub projects** (`tour.is_tour(scene)`): `units.current()` is Metric while one is open and its scenes get
  millimetres; the user's file is untouched. The menu reads "Units: Metric (test tour)", the page says why. Every
  other project follows the user again at the next load.
- **PC check, queue, kit, self-test:** background Blender, no file read → Metric. The PC check's text block's first line
  says "numbers in metric" and, when the user's file is not Metric, "(your screen: Imperial)" – the runner reads the
  file through `units_store.read` (no Blender needed).
- **Guide pictures:** made in a fresh settings folder → Metric (no change).

### 3.6 A project's "Units for outputs" (pick 2)

- Stored as the scene ID property **`fr_output_units`** = `json.dumps(Choice.as_units())` (every kind's unit and
  decimals, the decimal sign as it came out, the knot word, the preset's name as a label); absent / "" = **As my
  units**. Written on **every local scene** of the file (one project, one choice); read from the scene asked.
- An **ID property, not a `props.py` field**: no `props.py` edit (lane runs), no `update=` on a Scene property, and it
  is exactly the "units themselves" the pick asks for. `compat_fields.py --record` → kind **choice** (the user's work:
  from the baseline on a change of its meaning needs a chain step).
- The page shows it as one drop-down: As my units · Metric · Imperial · each own preset · and, for a project made on a
  PC with another preset, "**<its name>**" (kept in this project). Picking a preset stores that preset **with the
  user's own sign and knot** at that moment.
- **`units_choice.output_choice(scene)`** = `units.output_choice(stored, user_choice())` – the one call 0536i's plan
  sheet, drawings, 3D page and video labels make. A project opened on a PC without the preset keeps its outputs
  (tested: Imperial outputs with a comma stay so for a metric, point user).
- Where it shows (Q4): ★ Settings > Units, box "This project" (and later, by 0536i, a row in each output's own panel).

### 3.7 The plan sheet's unit (the hidden coupling)

`lifting_plan.units(scene)` returned "mm" when `scene.unit_settings.length_unit == "MILLIMETERS"`, else "m" (two
callers in the plan, two PC-check lines, three independent tests). With the scene following Sizes, an Imperial user's
INCHES would have turned every plan sheet to metres. The prototype: the first time `apply_scene` changes a scene, it
keeps that scene's own length as **`fr_plan_length`** ("mm" / "m"); `units()` reads it first, the old rule after. Test:
a metres project stays "m" after the user's switch and after a reload; an mm project stays "mm". 0536i replaces
`units()` by the output units and the key becomes dead (derived from then on).

### 3.8 Settings > Units (picture `img/settings_units_*.png`)

Top to bottom: **In use: <label>** · Save · Save as… — the presets as buttons (Metric · Imperial · own ones, each with
an ×) — the hint "kept for you, never in a project" — **Per kind of measurement**: 13 rows (title, unit drop-down,
decimals) — Decimal sign (Follow · Comma 12,5 · Point 12.5) · Knot symbol (kn · kt) · Feet + inches to (1/16″ · 1/32″ ·
1/64″, greyed unless Sizes or Distances is ft + in) — an example line in the user's units ("13.5 mm · 124.00 m ·
12.50 t · 9.50 m/s · 2.0 kn") — the Blender-fields hint — **This project:** Units for outputs.
Seen in the real-app picture, to fix in the build:
- "In use: Imperial (ch…" is cut off next to Save / Save as… → the label on its own row, the buttons under it.
- The drop-downs cut their long names ("in/min (inches per …") → the item's name is the unit word only ("in/min"), the
  title goes into the item's description; the column then fits at the default width.
- "Decimals" written 13 times → one column heading, the spinner without text.
- A 14th tab makes the tab row 14 × 86 = 1,204 px at UI scale 1: it no longer fits one row in a 1,200 px window
  (`ui_settings.per_row`; `tests/test_settings_blender.py` said 1,200 – the prototype moved it to 1,300). The Settings
  window as it opens is narrower anyway (four rows of tabs in the picture); 0585f / 0549b add no tab (0549b's Look goes
  into Colours).
- The page is longer than the window (the sign, knot, examples and "This project" below the fold at 1080p) → the
  sign / knot / fraction rows **above** the 13 kinds (they are the ones a user changes), the 13 kinds in a fold
  "Per kind of measurement" that is open when the set is "(changed)" or Custom.

### 3.9 The Fresing menu (picture `img/fresing_menu_units_line.png`, `img/units_menu_metric.png`)

"**Units: Metric ▸**" right under Settings… (the prototype's place). The submenu: Metric · Imperial (radio marks) ·
[0536c: Company / Department, read-only, under their headings] · Mine (heading + each own preset) · the "(changed)" /
Custom line when the set is one · Save · Save as… · Per kind… (= `fresing.settings(tab="units")`). In a Learning hub
project: "Units: Metric (test tour)". `ui_topbar.entries()` lists operator ids – a submenu is no operator: the tour /
PC check checks the menu line by drawing `TOPBAR_MT_fresing` into a recording layout (the `_Any` pattern).

### 3.10 The decimal-comma tip (pick 8, Q3)

`tip_due()` = the user's sign comes out as "," and the tip was never answered. Text (prototype): "Your numbers are
written with a comma (12,5 mm). Blender's own number fields – part sizes, places, the camera – show and want a point:
type 2.5, not 2,5 (that reads as 2 + 5 = 7). The app's own fields read both." "Got it" (`fresing.units_tip`) sets
`tip: "shown"` in the file. ★ It shows **once as the What's next card's quiet line** (the slot "Next to learn" uses –
one line + Got it, never a window); the same words stay as a hint in Settings > Units under the decimal sign. Who sees
it: on a Dutch / German / French Windows **every** existing user at the first start of the version (Follow → the PC's
comma) – that is the owner.

### 3.11 Client view

Allowed (each says why on its class, `fr_client_view`): `fresing.units_use`, `units_save`, `units_save_as`,
`units_delete`, `units_tip` – they change only the user's own file and screen. **Not** allowed: the output units (a
project change – the drop-down is drawn greyed there). `tests/test_client_view_frozen.py` gets the five names and the
popup on purpose (counts 103 → 108 allowed, 23 → 24 popups).

### 3.12 What later tasks take from it

| task | takes |
| --- | --- |
| 0536c company / department presets | `Store`, `units_store.find` (add the set-up's presets after the built-ins, level company / department, read-only: Save greyed, "Copy to mine" = `save_as`), `units_choice.organisation()` (now None) |
| 0536d "shown" fields | `units.current()` (already) – the scene's length unit is Sizes, so the 87 part-scale Blender fields need nothing |
| 0536i outputs | `units_choice.output_choice(scene)`; `lifting_plan.units` → the output units; `fr_plan_length` then derived |
| 0549b Light / Dark (Fresing menu > Look ▸) | the same menu pattern (`ui_*.draw_menu_line` one line in `ui_topbar`) |
| 0536j guide chapter | the section 0536b writes (one "Units" section) grows into the chapter |

## 4 · Split into pieces (study 0585: an API piece first, then pieces side by side)

0536b is mid-sized (prototype ~700 lines + tests). Two ways – Q for the lead (L1):
- **★ One task, Opus · Medium** (the prototype is most of it): the build takes the three new files from the prep
  branch, fixes the page (3.8), adds the tip, the PC-check header, the visible bits and tests.
- **Three pieces**, if the Settings / menu lanes are crowded: **0536b0 API** (`core/units_store.py`,
  `blender/units_choice.py` without the page, the `__init__` hook, `lifting_plan.units`, tests) → **0536b1 the page
  + menu** (`ui_units.py`, the `TABS` and `ui_topbar` lines, the tip, Client view list) ∥ **0536b2 visible bits**
  (function entry, tour stop, PC-check line + header, guide) – b2 needs b1's names only (fixed in BRIEF-DRAFT).

## 5 · Risks

1. **The plan sheet's unit** (3.7) – the only reader of the scene's units today; covered by `fr_plan_length` + test.
   0536i must remove the key's use.
2. **Undo** (3.4): Blender's memfile undo restores the scene's units of the step; the handlers set them back after each
   undo / redo. Seen working in the real app; the build keeps a real-app check (step in `ui_test_settings.py` or its
   own small script).
3. **0536g / 0536h texts already follow `units.current()`**: once the user picks Imperial, ~120 texts switch, the other
   ~800 stay metric until 0536d / e / f / i. A mixed screen for a while – say so in What's new ("more of the app
   follows in the next updates").
4. **Blender's fields in inches**: a part 13.5 mm shows 0.531" and a 124 m crane radius 4882" in Blender's own fields
   (study's measure) until 0536d makes the 27 site-scale fields "shown" fields – the reason Distances exist.
5. **A user with a comma sign gets the tip at once** (on the owner's Windows): one quiet line, not a window (Q3).
6. **0585f** may change how a tab is added: only the one `TABS` line differs.

## 6 · Measurements and files of this prep

| file | what |
| --- | --- |
| `measure_switch.py` | the switch on 11,228 objects (results in 3.4) |
| `app_shots.py` | the real-app run: undo / redo after a switch, the pictures in `img/` |
| `img/fresing_menu_units_line.png` | the Fresing menu with "Units: Metric ▸" |
| `img/units_menu_metric.png` | the Units submenu |
| `img/settings_units_metric.png`, `img/settings_units_imperial_changed_comma.png` | Settings > Units, Metric; Imperial with Distances in m and a comma ("Imperial (changed)") |

Prototype tests on `prep/0536b-units-choice`: `tests/test_units_store.py` (11), `tests/test_units_choice.py` (9), plus
the frozen lists and `fields.json`. **Run locally instead of a GitHub lane run** (the prep branch was pushed
`[skip ci]` to spare the shared runners): the three pytest pieces a lane run picks for `ui_settings.py`, `ui_topbar.py`
and `lifting_plan.py` (35 files, 585 tests) – green after `tests/test_settings_blender.py` was moved on purpose (the 14th
tab: names and `per_row`); the real-app tests **settings 76/76, start 69/69, firstsetup 59/59** (`ci_real_app.py`
under xvfb). Not run: the real-app tests quiet, locations, search, left, layout, jointarrows, assetpicker (the same
lane picks them; they only meet the new code through the extra tab and menu line).

## 7 · Questions for the owner (★ = the prep's suggestion)

- **Q1 – a change while a preset is in use.** ★ The menu shows "Metric (changed)"; **Save** keeps it in your own preset
  of that name (Metric / Imperial stay as they are: there Save as… asks a name). / Every change goes straight into your
  preset (no "(changed)"; Metric / Imperial changed = "Custom").
- **Q2 – the first-start set-up.** ★ Step 2 "Your work" gets one row "Units: Metric · Imperial" (a new user in the US
  starts right). / No row – Fresing > Units only.
- **Q3 – the decimal-comma tip.** ★ Once, as the quiet line on the What's next card (Got it), and always as a hint in
  Settings > Units. / A small window at the first start. / Only the hint in Settings > Units.
- **Q4 – where "Units for outputs" is set.** ★ Settings > Units, box "This project" now, and a row in each output's own
  panel when 0536i makes the outputs follow it. / Only in the outputs' panels (0536i).
- **Q5 – Blender's own fields when Sizes is feet + inches.** ★ Inches (0.531") – Blender's own feet + inches writes
  13.5 mm as "0' 531.496 thou". / Feet (0.0443').
- **Q6 – Client view.** ★ A client may switch his own screen's units (nothing in the project changes); the output units
  stay locked. / Units locked too.

## 8 · Questions for the lead

- **L1** one task or three pieces (section 4).
- **L2** 0585f first (as `TASKS.md` says) or 0536b now with one `TABS` line – the prototype shows 0536b needs no
  `prefs.py`, so 0585f is no file conflict for it, only a pattern question.
- **L3** the PC-check header line touches `pccheck/core.py` (text block) – fine in this task, or with 0536i?
