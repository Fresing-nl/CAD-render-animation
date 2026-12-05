# 0536 – Study: metric and imperial units, chosen per kind of measurement

**Who:** worker · **Status:** done – findings (4 Dec 2026; pick page `tasks/0536_page/`) · **picked 5 Dec 2026 23:03 → 0536a – 0536j** · **Branch:** `claude/upbeat-sagan-1s27q9` (the web session's branch)
**Started by:** lead, 4 Dec 2026 (owner 22:28) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0536-study-units.md` (report), `tasks/0536/` (prototype scripts, pictures), a pick page
`tasks/0536_page/` (index.html + img/, radios with the ★ ticked + a Copy bar). No change to `fresing_render/`.
**Not:** any code in the app; the build tasks (the lead briefs them after the owner's picks).

## Owner's picks (5 Dec 2026 22:56, final 23:03)

Pick page: https://claude.ai/artifact/FS8AF531Cf9kroDuUs4dbj (private to the owner – this table is what you read).
His line: `0536 pick: 1 B · 2 both · 3 menu · 4 two · 5 decimal-in · 6 lb-kip · 7 knots · 8 hint+read · 9 metric · note:
knots selectable per user, kn and kt for different industries. Allow user to choose if they use "," or "." and have
"users pc" be standard or the organisation be standard. (1st organisation standard and after that user pc standard of ","
and ".". Allow a user to save and select between multiple custom selection and name them, an organisation can also make
custom units presets.` Then his answers to the lead's four questions (23:03): "1. kn standard · 2. as you suggest · 3. as
suggested · 4. yes".

| # | asked | pick in words | task |
| --- | --- | --- | --- |
| 1 | how it is built | ★ B – the app's own units (`core/units.py`); Blender's fields where they fit (part sizes keep drag, Ctrl+wheel, "2 ft 3 in") | 0536a, 0536d |
| 2 | whose choice | ★ yours on this PC for the screen + "Units for outputs" per project (plan sheet, 3D page, video labels) | 0536b, 0536i |
| 3 | quick switch | ★ Fresing menu > Units ▸ (no status-bar text) – now also lists the presets: Metric · Imperial · Company / Department · Mine · Save as… · Per kind… | 0536b |
| 4 | lengths | ★ two kinds: Sizes (mm / in) and Distances (m / ft) | 0536a |
| 5 | imperial sizes | ★ decimal inches (0.531 in); feet + inches a choice with a fraction precision 1/16 · 1/32 · 1/64 (part of a preset) | 0536a |
| 6 | mass / force imperial | ★ lb, kip, kip·ft | 0536a |
| 7 | speeds at sea | ★ knots in both systems (kind "Sea speed"); **note: the knot symbol per user – "kn" (standard, ISO) or "kt" (aviation / weather)**; a tooltip "kn = knots · kN = kilonewton" | 0536a, 0536b |
| 8 | decimal comma | ★ the app reads 2,5 as 2.5 where it reads the text itself **+ changed 23:03: the one-time tip for a user whose decimal sign is the comma** (Blender's own fields always show a point and read 2,5 as 2 + 5) | 0536a, 0536b |
| 9 | own checks | ★ PC check, test tour and guide pictures stay metric (the PC check says so in its header) | 0536b |
| note | decimal sign | **comma or point, chosen per user; not chosen → the organisation's standard (company / department set-up file) → the PC's Windows decimal sign → point.** A user may change his own screen; the organisation's choice is the default for project outputs. Digits grouped by a space in both systems. Files programs read keep the point (G-code, DXF, JSON, STEP, glTF, the 3D page's data); CSV keeps 0522's rule | 0536a, 0536b, 0536c, 0536i |
| note | presets | **named presets: the user saves, names and picks his own; a company / department brings its own** in its `.frsetup` set-up file (0272) – read-only for the user, "Copy to mine". A project's "Units for outputs" stores the units themselves (every kind + decimal sign + knot symbol), the name only as a label | 0536a, 0536b, 0536c |
| 23:03 | volume, acceleration | **own rows in Settings > Units** (Volume: l / US gal …; Acceleration: mm/s² / in/s² …) | 0536a, 0536b |

Build tasks (the study's U1–U6, U2 split): **0536a** U1 helper · **0536b** U2a the choice (menu, Settings > Units, own
presets, decimal sign, knot symbol, "Units for outputs", the tip) · **0536c** U2b company / department presets + the
organisation's standard · **0536d** U3 shown fields · **0536e–h** U4a–d texts per lane · **0536i** U5 outputs ·
**0536j** U6 lessons, guide, tooltips.

## Owner's wish (4 Dec 2026 22:28)

"Metric and imperial selection in the menu, plus an advanced selection per measurement type in the app, where the user
can pick mm, cm, m, inch etc."

## Today (lead's check on `main`, 4 Dec 22:3x – re-check before you rely on it)

- The import sets Blender's scene units to Metric / millimetres (`blender/ops_import.py` ~67; also
  `material_sheet.py`, `material_pictures.py`). About 114 properties use Blender's `DISTANCE` subtype / length unit,
  so they follow Blender's scene units; about 41 places write "mm" (or "m") into a label by hand.
- The measure tool has its own unit choice `MM / M / INCH` (`core/measure.py` `UNITS`, `UNIT_WORDS`, `_PER_M`).
- Lifting has its own: `core/lifting.py` `LENGTH_UNITS = {"m", "mm", "ft"}`, `ui_lifting_make.py` `UNIT_WORDS` (t, t·m,
  m/s, °); `lifting_plan.py` reads the scene's length unit.
- G-code reads G20 / G21 (`core/gcode.py`); the app's own programs write G21 (`core/toolpath.py`).
- Briefed, not started: **0531** shows water depth and layback in metres and adds a bend radius (MBR) – it goes
  ahead as briefed; your design says how its fields join the unit choice later.

## Do

1. **Inventory:** every place the user reads or types a quantity – length (part sizes, offsets, cable Ø, water
   depth), mass, force / load (t, kN, lbf, short ton), torque / moment, speed (m/s, knots, rpm, feed mm/min · in/min),
   angle, pressure, area / volume, temperature if any, file sizes not. Per kind: which files, how many fields, Blender
   subtype or hand-written label. A table in the report (grouped by kind and by panel), made by a script you keep in
   `tasks/0536/`.
2. **What good tools do:** Inventor / Fusion (document units vs. display), SolidWorks, Blender (scene units, Separate
   Units, Unit Scale), a crane / lifting tool and an offshore tool if you can find their public docs. What a CAD
   engineer, a sales person and an animator expect. Short, with sources.
3. **Design (2–3 routes, measured where it matters):**
   - Stored values stay SI as today (never change a saved project); only showing and typing change.
   - The simple choice: **Metric / Imperial** in the Fresing menu (or the top bar – propose where), plus **Advanced**
     in Settings: a unit per kind (length: mm · cm · m · in · ft · ft+in; mass: kg · t · lb · short ton; force: kN · t
     · lbf · kip; speed …; angle ° / rad), with decimals per kind. Metric / Imperial fills the per-kind units with
     standards; changing one per-kind unit shows "Custom".
   - Per user (Settings file, like the Colours tab) or per project, or both (a project may carry "shown in" for a
     client) – say what each costs and recommend one.
   - Typing: "2 ft 3 in", "1.5 m", "300" (in the chosen unit) – what Blender's own parser does with Imperial and Unit
     Scale, and where the app needs its own (hand-labelled fields, the lifting and measure tools, the side panel).
   - One helper (`core/units.py`, no Blender) every panel calls: format and parse per kind. How the 41 hand-written
     labels and the lifting / measure tools' own unit lists move onto it, in which order and by which lanes (one task
     per file set; name the shared files: `props.py`, `ui*.py`, `prefs.py` / `ui_settings.py` = the Settings chain).
   - Outputs: the lifting plan sheet, the 3D page's measure tool and labels, the guide's pictures (stay metric?),
     G-code (never converted – its own G20 / G21), exports (units of the file format, unchanged).
   - Big models (owner 1 Dec): switching units must not touch parts – only redraw the panels.
4. **A clickable mock-up** of the menu switch and the Settings tab (Advanced) – an HTML page in `tasks/0536_page/`;
   pictures 2560 px wide + 100 % crops (invented models only).
5. **The pick page** for the owner: one card per choice with an explanation, ★ on your recommendation, radios + a Copy
   bar; it ends with the proposed build tasks (file sets, order, which lanes wait) and what stays LATER.

## Done when

- [x] report (In short · inventory table · routes · recommendation · proposed tasks · open points) + mock-up + pick
      page + scripts on the branch; TASKS.md row → "done – findings"; push the report, the page and the row to `main`
      (`[skip ci]`)

**Running beside it now:** findings only – touches no app file. Read `tasks/MERGING.md` and `git branch -r` only to
know which tasks are moving the files your proposed tasks would use (0477a, 0502, 0476a, 0481a = the Settings chain;
0531 = the sea cable box; 0533 = lifting).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 4 Dec 2026. Findings only – no file in `fresing_render/` changed.
Pick page: `tasks/0536_page/index.html` (mock-up: `tasks/0536_page/mockup.html`, clickable).

### In short

- **Today the app shows units three ways:** 161 settings are Blender number fields that follow the project's scene
  units (114 lengths, 30 angles, 16 times, 1 speed); **44 settings carry a unit written by hand** in their name or
  tooltip and store it as typed (mm, mm/min, rpm, t, kg, knots, °, mm/s²) – not SI; and **~840 texts a user reads**
  (panels, tooltips, messages, the 3D page) write the unit by hand in 139 files, with **12 separate private
  `_mm()` formatters**. A further ~580 such texts are the owner's checks (PC check, test tour) – they stay metric.
- **Blender's own unit system cannot do the wish by itself** (measured in real Blender 5.2.3): it has ONE length unit
  for every length field. Millimetres show a water depth as "124000 mm"; feet show a bolt hole as "0.0443'"; Separate
  Units shows it as "0' 531.496 thou". It has no force, moment or pressure units, and its imperial mass word is "tn".
- **Typing a decimal comma is a trap today:** "2,5" typed into a metre field stores **7 m**, into a millimetre field
  **7 mm**; "1,5,3" stores 9 m (Blender reads the comma as a list and adds it up). No message. Blender's own fields do
  read "2 ft 3 in", "2' 3\"", "300 mm + 2 in" and "3 yd" correctly.
- **A switch touches no part:** Blender's scene units flipped on an 11,228-object scene: 70 ms, the depsgraph reports
  only the scene (0 objects, 0 geometry); the saved project is not marked as changed. An app-only switch is a value in
  memory + a redraw.
- **Recommendation (★ route B):** one helper `core/units.py` (format + read per kind – prototyped, 34 checks, 0.7 µs to
  show a value, 10 µs to read "2 ft 3 1/4 in"); the choice **per user** (settings file, like Colours) with Metric /
  Imperial / Custom in the **Fresing menu** and **Settings > Units** for the per-kind list; **Sizes and Distances as two
  kinds** (mm for parts, m for water depth and crane radius); the scene's length unit follows Sizes; the 27 site-scale
  Blender fields and the 44 hand-labelled settings get a "shown" field (0.25 µs a read); **outputs** (plan sheet, 3D
  page, video labels) get a per-project "units for outputs" so a US client's plan stays in feet on every PC.
- **6 build tasks**, U1 (the helper, new files only) can start now; the rest one lane at a time after the Settings
  chain and the running lifting / sea-cable tasks.

### 1 · Inventory (script `tasks/0536/inventory.py`, full list `tasks/0536/inventory.csv`, tables `tasks/0536/inventory.md`)

Method: Python's `ast` over `fresing_render/` (the model makers `demo_model/`, `lifting_model/` left out) and a regex
over `fresing_render/web/*.js`. A setting's kind comes from Blender's `unit=` / `subtype=`, else from a unit in its
name ("Speed (rpm)"), code name (`small_part_mm`) or tooltip. A text counts where a unit word follows a number or a
`{value}` ("{d * 1000:.1f} mm", "(t)"); English words that look like units ("3 in the list", "4K", part codes such as
"CH8-4L-13", regular expressions) are left out. Counts are source places, not what one screen shows. The script can be
re-run by the build tasks as their checklist.

**Settings (205 with a kind of measurement):**

| kind | Blender number field (follows the scene's units) | unit written by hand | stored as (hand-written ones) |
|---|---|---|---|
| length | 114 | 12 | mm (7), m (5) |
| angle | 30 | 8 | ° |
| time | 16 | – | s (not part of the switch) |
| speed | 1 | 4 | knots (2), mm/s, m/min |
| mass | – | 6 | t (5), kg |
| feed | – | 5 | mm/min |
| turning speed | – | 3 | rpm |
| acceleration | – | 6 | mm/s² (3), °/s² (3) |

Of the 114 Blender length fields, **27 are site-scale** (default ≥ 2 m or limit ≥ 20 m): water depth, layback, vessel
length / beam, sea cut-away, cable lengths, sling legs, clearances, zone margin – 26 in `props.py`, 1 in
`ops_lifting.py`. They share the scene's one length unit with the 87 part-scale fields.

**Hand-written units in texts a user reads (841 places, 139 files; owner checks left out):**

| area | places | kinds (most) |
|---|---|---|
| lifting (`core/lifting*.py`, `ui_lifting*.py`, `lifting*.py`) | 285 | length (m, mm), mass (t), angle, kPa, kN, t·m |
| cables, hoses, tracks | 104 | mm, m, °, m/min |
| sea, weather, surroundings | 62 | m, km, knots, m/s, ° |
| CNC / milling | 50 | mm, °, rpm, L |
| motion (joints, cylinders, way covers, lead motions) | 40 | mm, °, mm/s |
| web 3D page (`fr_measure.js`, `fr_page.js`) | 34 | mm (the page's measure tool is mm only), t, L |
| people, props, placing | 31 | m, mm, km/h |
| looks, decals, assets | 25 | mm, ° |
| welds | 18 | mm |
| lessons | 10 | mm, ° ("Type 1000 in X (mm)") |
| import, house, measure, clash, render, settings, other | 182 | mostly mm / m / ° |

By where they go: 596 texts made in code (summaries, result lines), 99 tooltips, 58 panel labels, 32 error messages,
27 page texts, 20 setting names, 9 reports. By kind: length 513, angle 170, mass 75, speed 30, volume 14, pressure 9,
turning speed 8, force 7, feed 6, acceleration 6. **Owner checks** (PC check, test tour, self-test, liquid lab): 583
more places – they compare numbers with the guide and stay metric.

**Own unit lists today:** the measure tool (`core/measure.py` `UNITS` MM / M / INCH, per scene); lifting's file
readers (`core/lifting.py` `LENGTH_UNITS` m / mm / ft, `MASS_UNITS` t / kg / lb – the units a load chart file is
written in, not what is shown); `ui_lifting_make.py` `UNIT_WORDS` (the crane dialog: 31 m, 6 mm, 26 t, 12 °, 4 m/s,
2 t·m fields); `lifting_plan.units(scene)` (mm when the scene's length unit is mm, else m); `core/lifting_drawing.length_text`
(the plan's drawings); 12 private `_mm()` helpers (`paths.py`, `tracks.py`, `spool.py`, `flex.py`, `ui_flex.py`,
`ui_motion.py`, `lifting.py`, `core/clash.py`, `core/tracks.py`, `core/tools.py`, `core/weld_cad.py`,
`core/weld_symbols.py`, `core/import_options.py`). G-code reads G20 / G21; the app's programs write G21.

### 2 · What other tools do (sources at the end)

| tool | where the choice lives | per kind? | typing |
|---|---|---|---|
| **Inventor** | Document Settings > Units – stored **in the file** (template sets new ones) | length + mass + angle + time, precision per linear / angular | "12mm" in an inch file is kept as typed and shown converted |
| **Fusion** | Preferences > Default Units (new designs) + per design "Change active units" | one length unit per design | units in expressions |
| **SolidWorks** | Document Properties > Units, **per document**; MKS / CGS / MMGS / IPS or **Custom** (only Custom allows per-kind); a quick switch in the **status bar**; **dual dimensions** on drawings | per kind under Custom | fractions only in IPS |
| **Blender** | Scene > Units, **per project**: Metric / Imperial, one length / mass / time / temperature unit, Unit Scale, Separate Units | no force / pressure / moment | "2 ft 3 in", sums; a comma adds up (measured) |
| **OrcaFlex** (offshore) | per model: **SI / US / User** – SI = m, t, kN, °C; US = ft, kips, kips, °F; User = pick length, mass, force, time, temperature; switching converts the data | yes (User) | – |
| **Lift planners** (3D Lift Plan, Terex Liftplan, Desktop-Crane) | a US / metric (imperial / metric) choice | not documented | – |

What people expect:
- **CAD engineer (Inventor / SolidWorks):** the model's sizes in mm or decimal inches with fixed decimals; the switch
  in one place; typing another unit ("12mm") works anywhere. Never "1.35 cm" (Blender's adaptive) or "0.0443'".
- **Sales person / client:** the plan, the 3D page and the video in the client's units, whatever the maker's PC
  shows – so the units of outputs belong to the project (the document), as in Inventor / SolidWorks.
- **Animator / Blender user:** Blender's own fields keep working (drag, Ctrl+wheel, "2 ft 3 in"); scene units in
  Blender are per file.
- **Crane / offshore engineer:** a site in metres and tonnes (or feet and kips / short tons), knots at sea in both
  systems, load moment in t·m (charts) or kip·ft, ground pressure in kPa / t/m² or psi / ksf – OrcaFlex's "US" uses
  kips for mass and force.

### 3 · Measured (web machine, 4 cores; real Blender 5.2.3 under xvfb with factory settings, and bpy 5.2.3 as a module)

| what | result | script |
|---|---|---|
| Blender's fields under each scene setting (real app, picture `tasks/0536_page/img/05_blender_today.png`) | mm: 13.5 mm · 32500 mm · 124000 mm; m: 0.0135 m · 124 m; Adaptive: 1.35 cm · 124 m; in: 0.531" · 4882"; ft: 0.0443' · 407'; ft + Separate: 0' 531.496 thou · 406' 10"; load 12500 kg / 12.5 t / 27558 lb; wind 9.5 m/s → 31.2 ft/s | `tasks/0536/real_fields.py` |
| Typing into Blender's own length field (real app, Location X) | m: "2,5" → **7 m**, "2.5" → 2.5 m, "1,5,3" → **9 m**; mm: "2,5" → **7 mm**, "300" → 0.3 m, "2 ft 3 in" → 0.6858 m; ft: "2' 3\"" → 0.6858 m; in: "1 500" → refused ("invalid syntax"), value kept | `tasks/0536/real_typing.py`, result `real_typing_result.txt` |
| Same through Python (`bpy.utils.units.to_value`) | the same sums; imperial `to_string` shows 12.5 mm as "492 thou"; Blender's categories: length, mass, velocity, acceleration, area, volume, rotation, time, temperature, … – **no force, pressure, moment** | `tasks/0536/blender_units_probe.py` |
| Scene units flipped, 11,228 objects (225 meshes, 561 drivers, chains of 10) | **70 ms**, depsgraph: 1 ID (the scene), 0 objects, 0 geometry, 0 transforms (one object moved: 22 ms, 5 objects) | `tasks/0536/switch_cost.py` |
| Saved project marked as changed by a unit switch from a timer (real app) | **no** (`is_dirty` False after open and after the switch) | `tasks/0536/real_typing.py` |
| "Shown" field (FloatProperty get/set over the stored SI value) | read 0.25 µs (plain 0.06 µs); typed 100 ft → stored 30.48 m; a switch changes no stored value | `tasks/0536/view_prop_cost.py` |
| Prototype `core/units.py` | 34 checks pass (show, read, round trip of every unit, Custom); show 0.7 µs, read 10 µs | `tasks/0536/units_proto.py`, `test_units_proto.py` |

### 4 · Routes

Common to all: **stored values never change** (SI where they are SI; the 44 hand-labelled settings keep their stored
unit – the helper takes `stored="mm"`); a switch only redraws; G-code keeps G20 / G21; file exports keep their format's
units; the owner checks (PC check, test tour, self-test) and the guide's pictures stay metric.

**Route A – Blender does it.** The menu switch sets the scene's Metric / Imperial and one length / mass unit; the
hand-written texts call the helper. *Cost:* smallest (no field changes). *But:* one length unit for parts and site
(124000 mm or 0.531" vs 4882"), wind in ft/s, no force / pressure / moment kinds, mass "tn"; scene units are per
project, so a per-user choice must be written into each project at open (measured harmless: 70 ms, not dirty).

**Route B ★ – the app's own units, Blender's fields where they fit.** `core/units.py` (kinds, units, presets, decimals,
`show`, `read`) – one module every panel, message, sheet and the page call. The scene's length unit follows **Sizes**
(so the 87 part-scale Blender fields keep drag, Ctrl+wheel and Blender's "2 ft 3 in"); the **27 site-scale fields and
the 44 hand-labelled settings** become a "shown" field: a FloatProperty with get / set over the stored value, the unit
word in the label ("Water depth (ft)"), drag kept, a bare number typed in the shown unit. Texts call `units.show()`.
*Cost:* one property per moved setting (71) + the texts lane by lane. *Typing:* units words in "shown" fields are not
read (Blender's expression evaluator) – a number in the shown unit is; the decimal-comma trap stays in Blender's own
fields (a hint in Settings > Units says it).

**Route C – text fields everywhere.** Every quantity a StringProperty with get / set through `units.read()`: commas,
"2′ 3 1/4″", fractions everywhere. *But:* no drag / Ctrl+wheel on any number, 205 settings changed, every test that sets
a field changes. Most work, least Blender-like.

**Per user, per project or both** (route B; any route can take any of these):

| | cost | good for | bad for |
|---|---|---|---|
| per user (★ for the screen) | a small settings file `<config>/fresing_units.json` (like `fresing_layout.json` – an extension's own preferences do not survive a restart with the app template, CLAUDE.md 8); at load and switch the scene's length unit is set (70 ms, not dirty) | the engineer sees his units in every project, also a client's | a project sent to a US client opens in the receiver's own units (that is right for him) |
| per project (Blender's way) | a saved choice → `tools/compat_fields.py --record` + a field in the format list | outputs, a project made "for" a client | the user's own screen changes with each project he opens |
| **both (★)** | per user for the screen + one per-project choice **"Units for outputs: As my units / Metric / Imperial"** (plan sheet, drawings + DXF, 3D page + its measure tool's start unit, video labels) | everything above | one more setting (in the Units tab's fold and in the outputs' own panels) |

**Where the quick switch lives (★ the Fresing menu):** Fresing menu > **Units: Metric ▸** (Metric · Imperial · Custom
– greyed until a per-kind unit is changed · Per kind of measurement… opens Settings > Units). Options: also a small
"Units: Metric" text in the status bar (SolidWorks' place), or only in Settings.

**Kinds (★ 10 + Sea speed by pick 7, Sizes and Distances apart):** Sizes (mm · cm · m · in · ft · ft+in), Distances (mm · m · ft · ft+in),
Mass (kg · t · lb · short ton), Force (kN · t · lbf · kip), Moment (kN·m · t·m · lbf·ft · kip·ft), Ground pressure
(kPa · t/m² · bar · psi · ksf), Speed (m/s · m/min · km/h · kn · ft/s · mph), Sea speed (kn · m/s · mph – knots in both systems), Feed (mm/min · m/min · in/min), Turning
speed (rpm · °/s), Angle (° · rad); decimals per kind. **Metric** = mm, m, t, kN, t·m, kPa, m/s, kn at sea, mm/min, rpm, °;
**Imperial** = in, ft, lb, kip, kip·ft, psi, mph, kn at sea, in/min, rpm, °. Changing one shows **Custom**. Temperature only when
something shows one (welds / coolant later).

**Typing (route B):** Blender fields (Sizes): Blender's parser – "300" = 300 of the shown unit, "1.5 m", "2 ft 3 in",
"2' 3\"" all right (measured); decimal comma wrong (measured – a Blender limit). "Shown" fields: a number in the shown
unit. App texts the user types (the lifting dialog's chart rows, the CSV reader, the measure tool's copy): `units.read()`
– comma = point, "1 500" = 1500, "3 1/2 in", "2′ 3″", a plain reason when it cannot ("'kg' is not a unit of sizes").

**Outputs:**
- lifting plan sheet, drawings, DXF: the project's output units (today `lifting_plan.units(scene)` = mm or m by the
  scene); the DXF keeps metres inside and says its units in its header – inch DXF LATER.
- 3D page: its measure tool (`fr_measure.js`, mm only today) gets a unit button (mm · m · in · ft+in) that starts in the
  output units; labels and the Film's captions in the output units. The page needs a small JavaScript twin of `show()` –
  a test compares the two case by case (as the toolbox format does).
- video labels and captions: output units.
- guide pictures: stay metric (made with factory settings); the guide gets one "Units" section.
- G-code: never converted; writing inch programs (G20) LATER.
- exports (glTF, STEP, the welds' and house formats): their format's units, unchanged.

**Big models:** the switch writes one small file and the scene's unit settings (scene only – measured: no object, no
mesh, 70 ms at 11,228 objects), then tags the side panel, the top bar and the 3D view's labels for a redraw. Nothing
is rebuilt.

### 5 · Recommendation

Route B, per user for the screen + "Units for outputs" per project, the switch in the Fresing menu with Settings > Units
(Advanced) for the per-kind list, 10 kinds with Sizes and Distances apart, knots at sea in both systems is a pick
(below), the owner checks stay metric. 0531 goes ahead as briefed: its water depth and layback in metres are the first
"shown" fields (a FloatProperty with get / set in metres and the unit in the label) – U3 later swaps the fixed factor
for `units.show` / the Distances unit, nothing else changes.

### 6 · Proposed build tasks (the lead briefs them after the picks)

| # | what | files | waits for | model |
|---|---|---|---|---|
| **U1** | `core/units.py` (kinds, units, presets, decimals, show, read, stored units) + tests; the 12 private `_mm()` helpers call it (same text, so no picture changes); `tasks/0536/inventory.py` → `tools/units_inventory.py` with a precheck-free test that lists what is left | new `core/units.py`, `tests/test_units.py`; the `_mm` files (one-line changes) | nothing – can start after the picks | Opus · Medium |
| **U2** | the choice: `fresing_units.json`, Fresing menu > Units ▸, Settings > Units tab (list, decimals, Custom), the scene's length unit follows Sizes at load + switch, redraw; the per-project "Units for outputs" (a saved choice: compat fields); tooltips, guide section, PC-check line, tour stop, function entry | `ui_topbar.py`, `ui_settings.py` (`TABS`), `prefs.py` / `settings_store.py`, `handlers.py` (load), `props.py` (one field) | the Settings chain (0477a → 0502 → 0476a → 0481a: `ui_settings.py`, `ui.py`) | Opus · Medium |
| **U3** | the 27 site-scale Blender fields + 44 hand-labelled settings → "shown" fields; their panels' labels | `props.py` + the `ui_*.py` of each (motion, CNC, sea / cables, lifting) – full runs | U2; lifting part after **0533**; sea-cable part after **0531** | Opus · Medium |
| **U4** | the texts per lane (`units.show`): **a** lifting (285 places, `core/lifting*.py`, `ui_lifting*.py`, the crane dialog's `UNIT_WORDS`), **b** cables / sea / weather (166), **c** CNC + motion + way covers (90), **d** people, looks, welds, import, house, clash, measure tool (its own list becomes "As my units" + the override) | per lane | U1 (U3 of the same lane first if it runs) | Sonnet · Medium (a: Opus) |
| **U5** | outputs: plan sheet, drawings, DXF header, 3D page (JS twin, measure-tool unit button, labels, Film captions), video labels | `lifting_plan.py`, `core/lifting_drawing.py`, `web/fr_measure.js`, `fr_page.js`, `web3d*.py`, `video.py` | U2 (the output choice), U4a | Opus · Medium |
| **U6** | lessons' texts ("Type 1000 in X (mm)" → in the user's unit), the guide chapter, `docs/TOOLTIPS-TODO.md` rows | `blender/lessons/`, `docs/` | U4 | Sonnet · Low |

**LATER:** inch G-code (G20) written by the app; inch DXF; temperature; a per-field override; dual display
("13.5 mm [0.531 in]", SolidWorks' dual dimensions) on the plan sheet; reading a typed decimal comma in Blender's own
fields (Blender itself would have to change).

### 7 · Open points

- The decimal comma in Blender's own fields (measured: "2,5" → 7) is there **today** in all 161 Blender fields, metric
  too – not only an imperial problem. Route B can only warn (a hint in Settings > Units, and the guide); route C fixes
  it at the price of dragging. The lead may want a small separate task: a one-line hint under the first field a Dutch /
  German Windows user types into (the PC's decimal sign is readable from Windows).
- What Blender does with "2,5" in a field with `unit="NONE"` (the "shown" fields of route B) was not measured – U3
  measures it first; if it also sums, the shown fields get the same hint.
- `pccheck` / tour texts stay metric – a user who picks Imperial and runs the PC check reads metric numbers there.
  Proposed: say so in the PC check's header line.
- The inventory's "other text" bucket (596) includes core data tables (gear names "WLL 2 t", sea-type descriptions);
  each U4 task reads its own rows in `inventory.csv` and decides which are names (stay) and which are values (move).
- The task brief named the branch `task/0536-study-units`; this web session could push only to
  `claude/upbeat-sagan-1s27q9` – the work is there and on `main`.

### Sources

- Inventor, Document Settings > Units: https://help.autodesk.com/cloudhelp/2014/ENU/Inventor/files/GUID-823253D9-FFC6-4708-9F37-207883ECA597.htm
  and About Units of Measure: https://help.autodesk.com/cloudhelp/2022/ENU/Inventor-Help/files/GUID-671A8679-AEC1-413A-A23B-428967648CE6.htm
- Fusion units: https://knowledge.autodesk.com/support/fusion-360/learn-explore/caas/sfdcarticles/sfdcarticles/How-to-Change-Units-in-Fusion-360.html
- SolidWorks Document Properties – Units: https://help.solidworks.com/2020/English/SolidWorks/sldworks/HIDD_OPTIONS_UNITS_NEW.htm ;
  Units and Dimension Standard: https://help.solidworks.com/2022/English/SolidWorks/sldworks/hidd_units_dim_std.htm
- Blender Scene Properties > Units: https://docs.blender.org/manual/en/4.0/scene_layout/scene/properties.html
- OrcaFlex General data (units systems SI / US / User): https://www.orcina.com/webhelp/OrcaFlex/Content/html/Generaldata.htm
- 3D Lift Plan FAQ (US or metric): https://3dliftplan.com/Info/FAQ.aspx ; Terex online planner:
  https://www.khl.com/news/online-planning-tool-from-terex-cranes/1105863.article
- Windows' measurement system setting (LOCALE_IMEASURE): https://learn.microsoft.com/en-gb/windows/win32/intl/locale-imeasure

**What changed:** only `tasks/` – this report, `tasks/0536/` (inventory script + CSV + tables, Blender probes, the
prototype and its tests, the mock-up's picture script), `tasks/0536_page/` (pick page, mock-up, 8 pictures), the
TASKS.md row. No app file. One push to `main` with `[skip ci]` (a `tasks/`-only push starts no run anyway).

**Tested and measured:** see section 3 (web machine, 4 cores; real Blender 5.2.3 under xvfb with factory settings – not
the app; bpy 5.2.3 as a module; an invented 11,228-object scene, an invented crawler crane in the mock-up). Nothing
on the owner's PC.

**Open points / follow-up tasks:** section 6 (U1–U6, LATER) and section 7.
