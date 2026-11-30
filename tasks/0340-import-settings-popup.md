# 0340 – Painted, bare and partly painted parts come in right + the import settings popup (Finish)

> **Lead 30 Nov (before the start):** (1) **Saved data (0416 (b)):** the per-model import choices are one property group
> on the model root (not JSON in an `fr_` string); colour rows keyed by hex, looks by material id; designed so 0342 and
> 0341 only add fields. It is part of the baseline's format – if 0416a has merged, list every new field in
> `tests/data/compat/fields.json`. (2) **`reimport.py`:** task 0428 changes `_take_names` there – update your branch to
> `main` before you edit `reimport.py`. (3) The import's own ".001" / "…12.004" copy names stay with 0345, not here.

**Who:** worker · **Status:** done (30 Nov 2026, **0.2.305**) · **Branch:** `claude/eager-goldberg-kearb4` (the session's own;
the brief named `task/0340-import-settings-popup`)
**Started by:** lead, 25 Nov 2026.
- Owner, 23 Nov 17:07: every steel part of a work model came out bare steel although it is painted in Inventor.
- Owner, 25 Nov 12:38: wants a popup with import settings, where you choose and then press Continue. Default: keep the
  painted surface.
- Owner, 12:52 / 12:56: "the paint and bare material and partly painted are very important to the app" – **high
  priority means done well: don't go too fast.**
- Split on 12:5x: the other popup options are in **0342**. This task also takes the paint part of 0287; 0287 keeps rows
  18, 20 and 19 of 0328 and runs after this one.

· **Model:** Opus · effort **Max**

**Area:** Import / Looks:
- `core/part_types.py`, `core/cad_materials.py`: the paint rule.
- New `core/import_options.py`: pure logic – colour rows and their defaults, stored settings.
- New `blender/import_settings.py`: the popup.
- `blender/ops_import.py`: the popup after the file is picked or dropped, Import again, model update.
- `importer/step_meta.py`, additive: a quick pre-scan for colours with part counts, appearance and material names, and
  weld bodies present.
- `blender/build.py`: the finish per colour, painted faces.
- `blender/props.py`, `blender/reimport.py`, additive: the settings are stored per model, and a model update keeps them.
- `core/functions.py`, additive.
- Its tests, guide, PC-check line, tour stop and CHANGELOG.

**Not:**
- `core/rules.py` group naming and the part-type keywords (0287).
- `ui_material_picker.py` (0287 row 19); reuse its list of looks, don't change it.
- Settings files.
- Part size, fasteners, sub-assemblies, floor, "use these next time" (**0342**).
- The weld files of 0323: only call their "find welds" step, or skip it.

**Starts after:** **0323** (welds from CAD; it changes `ops_import.py` and `reimport.py`) is merged to `main`. The lead
gives the start prompt then.

## Goal

1. A part that is painted in the CAD file comes in painted in its colour, a bare part comes in as its material, and a
   part with some faces painted comes in with exactly those faces painted and the rest bare.
2. Whatever its CAD material is, it comes in the way it looks in Inventor (and Fusion), with no set-up.
3. A small popup after choosing the file shows this as a list of the file's colours, each **Paint** or **Material**,
   which the user can change before pressing **Continue**.

## Background

- **The bug:** only paints, powder coat and plastics take the CAD colour (`cad_materials.COLOURED`,
  `takes_cad_colour`; used in `part_types.cad_group` and `cad_look_for_group`). A part whose material is steel or cast
  iron becomes bare steel, even when Inventor shows it painted yellow.
- **The owner's test files:** the owner attaches three small STEP files made in Inventor (material steel):
  1. bare material
  2. painted
  3. some faces painted, the rest bare material

  They are **attach-only: never commit them** (public repository). For the repository tests, write invented files that
  copy what Inventor writes, with a new `tools/make_test_painted.py` (OCC, as `tools/make_test_weldment.py` does).
- Existing pieces:
  - Material and appearance names from the file text: `importer/step_meta.py`, which also gives names of single faces
    by colour.
  - Face colours: `importer/step_reader.py` `_face_colors`.
  - Paint on single faces: 0235.
  - Looks list: `materials_lib` and the 0273 picker's library, own materials included.
  - Adjust a look: 0314.
  - Model update keeps the work: 0052, 0324.
  - Drop = button: 0289.
  - Options today: Detail and Up axis in the file browser's side panel (`FRESING_OT_import_step.draw`).

## Step 1 – findings first, then the owner's OK (no building before it)

1. Read the three files and write down in the report, per file, exactly what Inventor wrote:
   - the colour entities (part, body, face), with their RGB values;
   - the `STYLED_ITEM` / `FILL_AREA_STYLE` names;
   - the material names (`PROPERTY_DEFINITION` / `MATERIAL_DESIGNATION`);
   - how the painted faces of file 3 differ from the rest.

   Say what today's import does with each file (render one picture of each).
2. Propose **the rule**. Cover each case:
   - colour only;
   - paint appearance name;
   - a material appearance with a colour override;
   - face colours;
   - a colour equal to the material's own default.

   Include a table of Inventor's and Fusion's default appearance colours for steel / stainless / aluminium / cast iron /
   brass / copper / plastics, with a tolerance, and where each value comes from. Also cover:
   - parts with no material name;
   - AP203 files with colours only;
   - Fusion files, using the existing Fusion test files in `tests/data`.
3. **Stop and ask the owner in this session** with a click box. Show the findings and the rule in short words, plus
   pictures of what each of his files will look like. Build after his OK, and follow any change he asks for.

## Step 2 – build

1. **The paint rule** in `core/` (pure, fully tested): every part and every face gets **Paint (in its CAD colour)** or
   **Material** by the agreed rule.
   - Painted faces keep their own paint; the rest of the part follows the part's own row.
   - A painted part sits in a group per paint colour. In 3 Looks that group can still be switched to its material with
     the picker as usual.
2. **The popup** opens after a STEP file is picked or dropped, and replaces the file browser's side-panel options. The
   side panel then says "Settings come after you pick the file".
   - Small and centred, with the file name and part count at the top, then **Cancel** and **Continue** (Enter / Esc).
   - Every control gets a tooltip.
   - It is a proper dialog that doesn't close when the mouse leaves.
   - **Finish:** **Keep CAD paint** (default) / **CAD material only** (today's way: every row Material).
   - **Colours in this file:** one row per CAD colour (body and face colours), sorted by part count. Each row shows a
     swatch, the colour in words (hex in the tooltip) and the part / face count.
     - Each row has a choice of **Paint** or **Material** (owner: "Material", not "Bare metal" – not all materials are
       metals), with the default from the rule.
     - Each row also has a **fold-out** to pick a specific look: the paints (gloss, satin, matte, powder coat, painted
       cast iron …), which keep the CAD colour, and all materials of the library, own materials included, which are
       used for every part with this colour.
     - More than about 8 colours: the list scrolls, or shows the first 8 and "Show all".
   - **Welds:** a switch, on by default ("Weld beads found in the file: N"). Off: 0323's weld bodies are left out, as
     welds and as parts. Greyed with "No weld beads in this file" when none are found.
   - **Detail** (Draft / Normal / Fine) and **Up axis** (Z / Y) move here, with their stored defaults.
   - Leave room in the layout for 0342's rows (part size, fasteners, More options, "Use these next time"), so 0342 only
     adds rows.
3. **Pre-scan speed:** time the text pre-scan on the EGR cooler line (78 MB) and the stress model.
   - If it takes more than about 0.5 s, the popup opens at once with "Reading the file…" and fills the rows when ready.
   - Continue works before the scan is done; the defaults are then applied during the import.
4. **Stored per model:** each model keeps its choices per colour. Then:
   - **Model update** and **Import again** open the popup filled with them.
   - New colours in a revision get the defaults and are named in the update report.
   - **Old projects** have no stored settings: today's result is kept unless the user changes it. Say clearly in the
     guide / message how to get the new paint on an old model: Model update, then Keep CAD paint.
5. **No popup for scripted imports:** the demo kits, the Learning hub / tour, the PC check, tests and the queue use the
   arguments (defaults). Client view: the popup appears (Import is allowed there, 0062).
6. **Check the demo and test-tour models:**
   - With Keep CAD paint, re-import the demo kits and test-tour models and compare pictures before / after.
   - Any model whose look changes for the worse (e.g. a part meant as bare that now becomes paint) is a rule problem:
     fix the rule, not the model.
   - Steel weldments: a weldment whose parts all carry the same CAD colour gets one look. This is part of 0328 row 20;
     say what remains for 0287.

## Step 3 – review and the owner's OK before merging

1. **Independent review:** a helper that did not write the code reads the rule, its tests and the popup code against
   this brief (CLAUDE.md "Subagents in a worker session"). Fix what it finds and list it in the report.
2. **Pictures for the owner:** Cycles renders (same camera and light) of:
   - his three files and the invented test files, today vs new;
   - a demo kit and the stress model, before / after;
   - the popup (`tools/ui_screens.py`, also at 2560 px).

   Show them in this session and **merge only after his OK**.
3. Real app (`tools/ci_real_app.py`): pick, drop, Import again, model update, Esc / Enter, the fold-out.
4. Speed: an import with defaults must not get more than ~2 % slower (stress model).
5. Every visible change gets:
   - a tooltip
   - a guide entry (1 Import, plus a new "Import settings" part)
   - a PC-check line
   - a tour-stop / function-list entry with `since=` / `changed=`

## Done when

- [ ] Findings + rule in the report, OK'd by the owner before building
- [ ] With defaults: the owner's file 2 comes in painted in its colour, file 1 as bare steel, and file 3 with exactly
      the painted faces painted and the rest bare; Fusion and AP203 test files as agreed
- [ ] Popup: Finish, colour list (Paint / Material + fold-out with paints and all materials), Welds, Detail, Up axis;
      Model update / Import again reopen it with the model's own choices; old projects unchanged until changed; scripted
      imports show no popup
- [ ] Demo kits / test tour checked before / after; nothing got worse
- [ ] Independent review done; pictures OK'd by the owner
- [ ] Tests added/updated; full suite passes; GitHub run green; real-app check
- [ ] Report below filled in, merged, released

## Not in this task

- **0342:** part size, bolts / nuts / washers, sub-assemblies, floor + centred, "Use these next time without asking" +
  the Settings switch.
- **0341:** speed options (one object per sub-assembly, parts hidden inside).
- **0287:** group names in words, one look per weldment's groups, picker names.
- The mesh import (glTF, OBJ, FBX) keeps its own options.

---

## Design (worker, 30 Nov – after the owner's OK; the plan subagents and the review read)

**The rule (pure, `core/`)** – `core/import_options.py`: `part_default(look, appearance, material, colour)`,
`face_default(colour, part_colour, look)`, `decide(choice, default, finish)`, `OWN_COLOURS` (hex, metal, source),
`Row` + `rows_from_tree(tree.json, face_counts)` / `rows_from_scan(scan)` / `merge(rows, stored)`, `paint_group(hex)`
= "Colour #RRGGBB" (today's colour group: one group per paint colour however its parts got it; names in words = 0287),
`is_generic_rule(target)`. `core/colour_words.py`: `words(hex)` ("RAL 2000 Yellow orange" within ΔE 5, else
"Dark blue" …), `plain`, `nearest_ral`, `delta_e` – for the popup rows (hex only in tooltips; 0287 can name groups with
it). No change to `core/rules.py`: a new default rule reaches neither existing projects nor rule sets (no upgrade path
before the baseline), and renaming groups by sorting would move old projects' looks.

**Saved data** (one property group on the model root, lead's note 1; 0342 / 0341 add fields): `Object.fresing_import`
= `FRImportSettings` {`stored` (False = a model imported before 0340: the sorting stays as it was), `finish` (enum
PAINT 0 / MATERIAL 1), `paint_look` (library id, default "paint_satin"), `welds` (default on), `rows` = collection of
`FRImportColour` {`name` = "#RRGGBB", `choice` (enum PAINT 0 / MATERIAL 1), `look` (library id or picker key, '' =
default)}}. Every row is stored with its decision made explicit at the import, so a later app version never changes a
project's look by itself. Detail and Up axis stay where they are (`fr_quality`, `fr_up_axis`, the scene's
`import_quality` / `import_up_axis`). New derived key `fr_cad_base`: the CAD material under a named appearance (a Fusion
paint on steel), so Material can show it. All listed in `tests/data/compat/fields.json`.

**The pre-scan** – `importer/step_meta.scan(path)` / `scan_text`, additive (today's `read` unchanged): every part with
its placed copies (the assembly tree), the body's colour, the faces' colours (faces → shell → solid → part), material and
appearance names, colours set on occurrences, the originating system. Files without any names are read too. Small files
in the app's process; big ones in a helper process (the pure-Python parse would hold Blender's UI) – the window shows
"Reading the file…" and fills its rows when the scan is done; Continue before that = the defaults, worked out at import.

**Where the rule acts** – the sorting, only for models with `stored` settings:
- `blender/logic.py` `sort_plan`: after the rules, `import_settings.adjust(...)` – a part with a metal CAD material whose
  row says Paint, sorted by a default rule (part type, CAD material, colour, Unsorted), goes to its colour's group; a
  colour-only part keeps its colour whatever its row says (it has no material to show; built so after the first
  plan said "sorted again without its colour"); a named-paint part (Fusion) whose row says Material is sorted again
  with its base material. Fastener rules and the user's own rules stay first; a part type's group keeps its own look.
- `blender/faces.py` `plan`: a CAD face set whose row says Material goes to its part's material group (the group before
  the paint: a bare machined face on a painted part); Paint = today's routing.
- `logic.apply_rules`: a group the layer makes new takes the row's look or the model's Paint look.

**The window** – `blender/import_settings.py`: `fresing.import_settings`, a function window (`form_window.open`, in
`WINDOWS`): file name + part count, Finish (Keep CAD paint / CAD material only), Paint look, Colours in this file (a
list: swatch, colour in words, parts / faces, Paint / Material, a fold-out with the paints and every library material,
own materials included; scrolls past 8), Welds (on; "named as welds in the file: N" – beads found by shape are found
while importing, so it is never greyed), Detail, Up axis, room for 0342's rows; Cancel / Continue (Esc / Enter);
centred. Rows live in module state + `WindowManager.fresing_import_rows` (a form cannot hold a collection).
`ops_import.py`: the button, a drop, Import again and Update set a hidden `ask` flag in `invoke`; `execute` with `ask`
opens the window instead of importing; Continue runs `import_step` with the choices. Scripted calls (EXEC: tests, tour,
PC check, demo kits, queue, toolbox inbox) never open it and use the defaults. The file browser's side panel says
"Settings come after you pick the file". `finish_import` stores the settings before the first sort; a model update
reads the old root's settings before it builds and puts them on the new root before its sort (`reimport._carry_over`,
additive); new colours keep the default and are named in the update report.

**Welds off** – no `weld_cad.after_import`; the weld bodies `weld_cad.detect` finds are left out (`logic.exclude`) and
marked `fr_weld_off` (Show all keeps them out); a model update skips `weld_cad.carry_over` and leaves the new ones out.

**Subagents** – an independent tester (tests from the brief and this design, not from the code) and the independent
review of step 3; both get no worker code to copy, and their findings go back to the worker.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker, branch `claude/eager-goldberg-kearb4`), 30 Nov 2026 – done, released as
**0.2.305**. Machine: the 4-core web machine (no graphics card); started on version 0.2.297.

**Findings (step 1):**

*1. What Inventor 2027 wrote* (the owner's three files, attach-only; AP214 `AUTOMOTIVE_DESIGN`, ST-Developer v20.2).
Each file: one part, one solid of 13 faces; material `S355J2` as `PROPERTY_DEFINITION('material property','material
name')` → `DESCRIPTIVE_REPRESENTATION_ITEM('S355J2','S355J2')`, density 7.85 g/cm³; no `MATERIAL_DESIGNATION`.

| File | Colour on the solid (`MANIFOLD_SOLID_BREP`) | Colours on single faces (`ADVANCED_FACE`) | Faces without their own colour |
|---|---|---|---|
| 1 bare | #DFE0DB (223, 224, 219) | none | 13 |
| 2 painted | #DFE0DB | #DD7100 (221, 113, 0) on all 13 | 0 |
| 3 partly painted | #DFE0DB | #DD7100 on 11 | 2: the round base's side (cylinder) and the bottom face |

- **Every name is empty**: `STYLED_ITEM('')`, `SURFACE_SIDE_STYLE('')`, `FILL_AREA_STYLE('')`, `FILL_AREA_STYLE_COLOUR('')`,
  `COLOUR_RGB('')` – Inventor writes **no appearance names** (Fusion does). Chain: `STYLED_ITEM` →
  `PRESENTATION_STYLE_ASSIGNMENT` → `SURFACE_STYLE_USAGE(.BOTH.)` → `SURFACE_SIDE_STYLE` → `SURFACE_STYLE_FILL_AREA` →
  `FILL_AREA_STYLE` → `FILL_AREA_STYLE_COLOUR` → `COLOUR_RGB`, plus `SURFACE_STYLE_RENDERING_WITH_PROPERTIES` (same
  colour, `SURFACE_STYLE_TRANSPARENT(0.)`). No reflectance, no `OVER_RIDING_STYLED_ITEM`, no layers.
- **Painted faces differ from the rest only by a `STYLED_ITEM` of their own.** The solid keeps the material's colour
  (#DFE0DB) in all three files: Inventor writes the material's appearance colour on the body and the paint on faces.
- Colours are exact 8-bit values (223/255 …). #DD7100 is ΔE 4.4 from the app's RAL 2000 (#DD7907, the Wikipedia value
  in `core/ral.py`) – its nearest RAL. #DFE0DB is ΔE 2.7 from RAL 9002 and 6.2 from RAL 7035: light-grey paint and
  Inventor's steel are told apart only by an exact match, never by "light grey = steel".

*2. What today's import does* (`fresing.import_step`, Normal, Y up; one Cycles picture each, shown to the owner):
- File 1: group "S355J2", Steel (machined), colour unused → **bare steel – right**.
- File 2: part in "S355J2" (steel) + all 13 faces as one face set in "Colour #DD7100" (Paint, satin) → **looks fully
  painted – right** (but two groups and a hex name).
- File 3: 11 faces in "Colour #DD7100", the base's side and bottom bare → **right**.
- So **the three files already come in right** (CAD paint on single faces works since 0.2.9). The owner's work-model
  bug (23 Nov) is a case they do not hold. Made from file 1 in the scratchpad (not committed): **A** the solid's colour
  #DD7100, no face colours (a part painted as a whole) → today **bare steel**; **B** an assembly with two copies, the
  second coloured on its occurrence (painted in the assembly; OpenCascade writes `OVER_RIDING_STYLED_ITEM` +
  `PRESENTATION_STYLE_BY_CONTEXT`, the reader gets an instance colour) → today **both bare**. Cause as the brief says:
  a metal's CAD-material group ignores the CAD colour (`cad_materials.COLOURED`, `part_types.cad_group`).
- Fusion (`tests/data/test_waycover_a.step`, Autodesk Translation Framework = Fusion's STEP writer): 6 bodies with
  appearance "Steel - Satin" #A0A0A0 and material "Steel" → group "Steel - Satin", steel → right. Also right today:
  `test_step_meta.py`'s Autodesk sample and `test_materials.step` (names: "Paint - Enamel Glossy (Red)" → paint).
- AP203: file 3 written as AP203 by OpenCascade keeps the solid's and the faces' colours (here also the material name,
  which other AP203 writers usually leave out) → today the same as file 3.
- The reader already knows the three places a colour can sit: on a face (sub-shape colour), on the part (body), on an
  occurrence / sub-assembly (instance / inherited colour) – `step_reader.add_node`, `_face_colors`.

*3. Default appearance colours* (what a bare part's colour is; tolerance **±2/255 per channel** – Inventor and Fusion
write exact n/255 values, OpenCascade reads them to 4 decimals):

| Material | Inventor (colour in the STEP) | Fusion (appearance name → colour) | Where from |
|---|---|---|---|
| Steel | #DFE0DB 223,224,219 (the owner's S355J2, Inventor 2027) | "Steel - Satin" #A0A0A0 160,160,160 | owner's file 1; owner's Fusion file `test_waycover_a.step` + a public Fusion STEP quoted by web search |
| Cast iron / iron | 191,189,187 (Autodesk metal "Iron") – *not confirmed in an Inventor file* | – | Autodesk Rendering help "About Metal Material" (measured metal colours) |
| Stainless | 203,203,203 (Autodesk metal "Stainless") – *not confirmed* | – | same page |
| Aluminium | 245,245,246 (Autodesk metal "Aluminum") – *not confirmed in Inventor* | "Aluminum - Satin" 245,245,246 (exact) | same page; public Fusion STEP files (ATF v15.8) quoted by web search: 0.96078, 0.96078, 0.96471 |
| Brass | 243,203,124 – *not confirmed* | – | same page |
| Copper | 237,206,195 – *not confirmed* | – | same page |
| (Titanium) | 191,186,179 – *not confirmed* | – | same page |
| Plastics, rubber, glass | no own colour: dyed – the CAD colour is the material's colour (Material in that colour, as today) | as Inventor | today's rule (`COLOURED`) |

Autodesk publishes no list of Inventor's library appearance colours (searched: help pages, forums, public Inventor
STEP files – those show near-neutral greys but cannot be tied to one material). The page:
https://help.autodesk.com/cloudhelp/ENU/ARENDERING/files/GUID-B0F49D7F-76F7-442E-BD9B-F32F69420204.htm. Fusion's
Aluminum - Satin matching that page exactly suggests Autodesk's metal appearances export these measured colours;
whether Inventor 2027's library uses them for its stainless, cast iron, brass and copper materials needs **one
calibration export** from the owner (asked).

*4. The proposed rule* – every colour of the file gets **Paint** (its CAD colour on a paint look) or **Material** (the
CAD material's own look, the colour unused):

| Case | Default | Example |
|---|---|---|
| Face colour different from its part's colour | Paint (the faces) | file 3, file 2 |
| Every face one colour (the solid not) | Paint – the part counts as painted, no face set | file 2 |
| Part colour = its material's own colour (table above, ±2/255) | Material | file 1 |
| Part colour ≠ its material's own colour (material named) | Paint | case A |
| Colour set in the assembly (occurrence, sub-assembly) ≠ the material's own colour | Paint | case B |
| Named appearance (Fusion …): paint, enamel, powder coat, RAL … | Paint | "Paint - Enamel Glossy (Red)" |
| Named metal appearance ("Steel - Satin", "Aluminum - Anodized …") | Material – the name wins over the colour; anodized takes its colour (as today) | the way cover |
| Plastic, rubber, glass (named or as material) | Material in the CAD colour (as today) | "ABS #1A1A1A" |
| No material name (colour only, AP203, vendor files) | the part's name decides first (fasteners, part types: rods, seals … as today), else Paint in its colour (as today) | vendor cylinders keep their chrome rod |
| Fasteners (by name) | their finish from the name, as today | |

Order inside the sorting: fasteners → **CAD paint** (the rows above) → part types → CAD material → colour → Unsorted.
CAD paint beats part types only where the CAD file says so on a part that has a material, or in the assembly (the
designer's choice); colour-only parts keep today's order. Paint look: "Paint, satin" (today's); a colour whose parts are
all cast iron: "Painted cast iron". One group per paint colour, named in words – "Paint RAL 2000 Yellow orange" when a
RAL Classic colour is within ΔE 5, else the colour in words; hex only in tooltips. "CAD material only" = every row
Material. Mock-up renders of cases A and B with this rule (made by hand with the app's group buttons) were shown to
the owner.

*5. 0441 row 16 (lead 30 Nov)* – where each part lives:
- "Colour #333333" kept after a RAL pick: the name comes from the default rule "Colour {color}" (`core/rules.py`,
  0287's area); the RAL pick (`ops_main.FRESING_OT_pick_ral`) only sets `g.color`. In 0340: the paint groups get names
  in words (above). A group named after its colour taking the picked RAL's name needs `ops_main.py` – not in 0340's
  files (lead: include, or 0287).
- Names with hex codes: 0340's paint groups and painted faces get none (above); other "Colour #…" groups → 0287 row 18.
- "Paint, s…": the Material drop-down in 3 Looks (`ui.py`, split column) – not in 0340's files → 0287 row 19.
- "Split by l…": the mesh import's "Split by loose parts" in the file browser (`ops_import.py`) – in 0340's files →
  fixed in step 2.
- Weld list "Length (…": `ui_welds.py` (0323's) – not 0340.

**What changed** (step 2, after the owner's OK):
- **The rule** (`core/import_options.py`, pure, tested): every colour of a file is **Paint** or **Material** by the
  table in finding 4 – a material's own colour (Inventor's bare S355J2 #DFE0DB, stainless, aluminium, cast iron, brass,
  copper, titanium; ±2 of 255) is Material, any other colour on a part with a material, on single faces or set in the
  assembly is Paint, a named appearance decides by its name (Fusion), a part without a material keeps its colour (as
  before). A part whose every face is painted counts as painted (Inventor's way of writing a painted part); a bare face
  on a painted part (a machined bore) comes in bare. A colour whose parts are all cast iron gets "Cast iron, painted"
  while the Paint look is left at its default. `core/colour_words.py`: the colour in words, a RAL Classic name within
  ΔE 5 ("RAL 2000 Yellow orange"), never a hex code in visible text.
- **Where it acts**: `import_settings.adjust` between the rules and the group names (`logic.sort_plan`) and
  `face_chooser` in `faces.plan` – only for models with stored settings. The order agreed in finding 4: fasteners and
  the user's own rules first, then the CAD paint (for a part with a material also before the part types: a painted
  weldment's post tube is paint, not a ground shaft), then part types, CAD material, colour. A part without a material
  is sorted as before, and a part type's group it lands in keeps its own look (plastic, powder coat – found by the
  before/after check below). No change to `core/rules.py`.
  **Group names stay today's "Colour #RRGGBB"** (one group per paint colour however its parts got it): unlike the
  proposal in finding 4 ("Paint RAL 2000 Yellow orange"), names in words are left to 0287 as the brief says – a name in
  words is not unique ("Dark blue" covers many blues) and old projects' and rule sets' groups would split. The window
  shows the colours in words.
- **The window** `fresing.import_settings` (`blender/import_settings.py`, a function window, centred over the main
  window): file name + part count, Finish (Keep CAD paint / CAD material only), Paint look (satin, gloss, matte, powder
  coat, painted cast iron), Colours in this file (swatch, words, Paint / Material; the hex code and the parts / faces in
  the row's tooltip; scrolls past 8; the selected colour's line, why it has its default, and **Look of this colour** – a
  searchable list of the paints and every library material, own materials included), Welds, Detail, Up axis; Cancel /
  Continue (Esc / Enter). It opens after Import STEP…'s file browser, a drop, Import again and Update to new revision…;
  scripted calls never open it. Files over 16 MB are read in a helper process (`importer/scan_job.py`) while the window
  says "Reading the file…"; Continue works before that. The file browser says "Settings come after you pick the file".
- **Stored per model** (`Object.fresing_import` on the model root: stored, finish, paint_look, welds, rows {hex: choice,
  look}; every decision written out, so a later version never changes a project's look by itself; listed in
  `tests/data/compat/fields.json`). Import again and a model update reopen the window with them; a model update keeps
  them, a new colour gets its default and is named in the update report ("New colour Green: Paint (the default) …").
  A model imported before 0.2.305 has none and keeps today's result; the window says **As before** for it.
- **Welds off**: weld beads are left out (as welds and as parts), Show all keeps them out, a model update keeps that.
- 0441 row 16: "Split by l…" fixed (the mesh import's file browser, its own line).
- Tests: `tests/test_import_options.py` (41), `tests/test_import_settings.py` (19), the scan in `test_step_meta.py`;
  real app `tools/ui_test_import_settings.py` (16 checks: pick, Esc, a row switched, a look picked in the fold-out,
  Enter, the stored choices, a model update with a new colour) and 5 more checks in `ui_test_import_again.py` (a drop
  and Import again open the window, Enter imports). PC-check line `import.settings`; tour set **painted** (stop
  "painted"); function `import.settings`; guide "Import settings" (+ 1 Import's steps and the drop paragraph); the
  invented model `tests/data/test_painted.step` (`tools/make_test_painted.py`: Inventor's way of writing bare,
  painted, partly painted, painted in the assembly; revision B adds a colour).

**Tested and measured** (the 4-core web machine, no graphics card, Blender 5.2.3: bpy as a module and the real app
under xvfb; "today" = `main` at 0.2.299):
- **The owner's three files** (attach-only; pictures shown in the session, not committed): **unchanged** – file 1 bare
  S355J2 steel, file 2 orange (now as a painted part, before as 13 painted faces: the same picture), file 3 the 11
  orange faces painted and the round side and bottom bare. They came in right already (finding 2).
- **The invented model** `test_painted.step` (9 parts): today 4 of its cases came in bare – the part painted as a whole,
  the machined part, the copy painted in the assembly, the light-grey painted cover; now every case as the CAD file
  shows it (picture shown to the owner).
- **Every test model** (`tests/data/*.step`, 60 files) imported with today's app and the new one, every part's group,
  look and face groups compared: first run, 6 models had a part type's group lose its own look (plastic handles,
  casters and cable glands, powder-coated sheet metal → satin paint) – **fixed in the rule** (a part type's group keeps
  its look; test `test_a_part_types_group_keeps_its_own_look`), then unchanged. Changed as intended: `test_painted`.
  Changed and asked: the four invented weldment models (`test_weldment_cad_inventor`, `_b`, `test_weldment_gap_*`) –
  their steel parts carry a made-up dark grey (#6B6E73) no CAD program writes for bare steel, so the rule reads them as
  painted dark grey, their tube, foot and bead body with them (one look; picture shown; owner: leave as is). Run
  again with the final code (after the review fixes, the reader read every file again): the same – 55 of 60 unchanged.
- **An invented welding part painted in its welding assembly** (a weldment of 3 parts placed twice, the second
  occurrence RAL 2000, every solid bare S355J2's colour – Inventor's way): today both copies bare; now the painted copy
  orange (all 3 parts), the other bare (picture shown).
- **The public demo** (`demo_vessel` 106 parts, `demo_quay` 23, `demo_park` 764): unchanged (also with the final code).
- **Pre-scan** (the window's rows): the stress model (206 MB, 11,228 placed / 1,995 unique parts, 23 colours) 2.8 s and
  424 MB peak in its helper process (the window opens at once, "Reading the file…"); files under 16 MB in the app
  (~0.2 s at 16 MB); `test_painted.step` < 0.01 s.
- **Import speed with defaults** (stress model, Draft, today / new, twice each, alternating, the two helpers' tests running beside it): today 76.8 s and 76.4 s, new 73.7 s and 76.5 s – no slowdown to measure (the brief allows ~2 %); all 11,228 parts in the same groups with the same looks; with the final code once more: 74.4 s, the same groups.
- **Real app** (`tools/ci_real_app.py`): `importsettings` 16/16 (pick, Esc imports nothing, a row switched, a look
  picked in the fold-out, Enter imports with them, stored on the model, Update to new revision… opens with them and the
  new colour, the report names it), `importagain` 23/23 (a drop and Import again open the window, Enter imports).
- pytest: `test_import_options.py` 41, `test_import_settings.py` 24, `test_import_settings_independent.py` 80 (79 +
  1 xfail), `test_step_meta.py`, `test_faces.py`, `test_rule_sets.py`, `test_part_types*.py`, `test_welds.py`,
  `test_weld_cad*.py`, `test_model_update*.py`, `test_mesh_update_*.py`, `test_lessons.py`, `test_looks_fixes.py`,
  `test_form_window.py`, `test_functions.py`, `test_compat_fields.py`, `test_window_place.py`, `test_import_again.py`,
  `test_weld_cad.py`, the tour's painted set (`test_tour.py`, `test_tour_clash.py`); PC-check line `import.settings`
  OK in 9.3 s (render 7.8 s of it).

*6. The owner's answers (30 Nov, click box):* the rule – **"Yes, build it"**. His work model: steel parts are painted
**sometimes in the part itself** (a standalone part, PT) and **sometimes in the assembly** (a welding part, WP, painted
in its welding assembly; a PT sometimes painted in an assembly too) – both are cases A and B, both in the rule.
Calibration export: **yes** – steps sent (m01–m09 one block per material "As Material", a01 an assembly with a copy
painted in the assembly and a demoted sub-assembly painted as a whole, p01 the block painted as a whole part; AP214 +
AP242). Paint look: **a choice in the popup, default the recommended one** (Paint, satin) – added to the popup.

**Independent review and tests** (step 3; CLAUDE.md "Subagents"): two helpers that did not write the code, on the
session's model. **The reviewer** read the change against this brief and probed it with its own STEP files: 11
findings + 15 nits. **The tester** wrote 80 tests from the brief and the design only (`tests/test_import_settings_
independent.py`, its own invented files made at test time): 28 failed at first. Fixed, each with a test:
- a model update (or a second import) through the window gave the paint groups their Paint look again – a look set in
  3 Looks was lost, and painted cast iron undone (`apply_picks` now applies only what the window changed);
- a rule set's own look for a "Colour #…" group was overwritten (rule sets win over the Paint look);
- **a sub-assembly painted in the assembly came in bare** (the owner's welding part painted in its welding assembly):
  the STEP reader now lets a colour set on an occurrence win over the parts' own inside it, the outermost first
  (`CACHE_VERSION` 10: every file is read again once), and the pre-scan counts it per placed part;
- the Welds switch did nothing in a model update (both ways); two colours picking one coloured material merged into
  one group; Import again showed a Detail it does not use (now greyed, the stored one); Continue during another import
  lost the choices (the window now stays open and says why); choices of a failed or cancelled import were left for a
  later one;
- **a material's own colour now counts only for that material** (a steel part painted white is paint, though
  aluminium's own colour is a white); colours a level apart keep their own choices (and read apart in the window:
  "(darker)" / "(lighter)"); the window's and the import's colours were a level apart for values like 0.1 (the scan
  now rounds as the reader); a multi-solid part (Inventor's "Welds" body) no longer counts as a coloured part in the
  window; bare steel in a part type that paints its colour ("Pipes #DFE0DB") comes in as steel;
- CAD paint now goes before the part types for a part with a material, as agreed in finding 4 (the build had them
  the other way round): a painted weldment's post tube is paint, not a ground shaft (0328 row 20 for painted ones);
- the pre-scan's two quadratic lookups; the PC-check line also runs the helper-process scan (the Windows path:
  Blender's Python, `-I`, no console window); plurals by `core/words`; "As before" stays while the window is open; no
  empty undo step when the window opens; the window is not in F3 search; the lessons' import step mentions the
  window; the update report says what a new colour shows under "CAD material only"; a stored choice for a colour a
  level off shows in the update window.
After the fixes: the tester's 80 – 79 pass, 1 marked as a known limit (below); my own 24 + 41; the two real-app tests (16 + 23 checks).

*7. The owner's answers (30 Nov, click box, after the pictures):* **merge** (after the full GitHub run); the four
invented weldment test models: **leave as is** (they now show grey paint; the rule stays as agreed); group names:
**leave to 0287**.

**GitHub runs** (5 with tests + the release; subagents: the reviewer and the tester above, nothing re-done after the
merges):
- run 1 `[full run]` (d3c94681, 46440935492): red in pytest group 6 – the PC-check line's `since` was ahead of the
  branch's version, and the Client view's allow-list cap; the pending groups run locally found a third (the learning
  list's "new" left out Import STEP, an old function that got better). Fixed in one push.
- run 2 `[full run]` (36fd4395): cancelled by my next push – `main` had moved with clashes in two test / CI lists, and
  a clash at the claim would have made the catch-up a full run while holding the claim; so `main` was merged first.
- run 3 `[full run]` (3c93424b, 46481841692): green, 117 min at 6 jobs at a time (work in progress).
- run 4 (6288f306, 46513685097): `main` again (0432 and merge train batch 1 brought `props.py`, `handlers.py`,
  `installer/`), so the catch-up after the claim would have been full while holding it – merged before the claim, full
  run without the claim: green, 56 min at 12 jobs at a time.
- run 5, after the claim (2514689b, 46524712951): `main` had brought merge train batch 2 (`installer/` again) – full,
  on the merge path since 0466 (every job at once): green, 33 min. In it: version 0.2.305 and its stamps,
  `MIN_LINES_FULL` 176 / `MIN_LINES_TOUR` 134 / `MIN_CHECKS` tour 134 (both sides had raised them to the same number,
  so each merge kept one short – twice), and one fix found by the meeting tests run locally before the push: "6 welds
  from the CAD file", left by a model update with Welds on again, came in the next import's message when that model
  had no welds (every import now clears the old notice first; a test for both Welds settings).
- `main`'s reuse run: 46530397522 (reuse, 3.7 min) published 0.2.305; the installed old version updated itself from it on Windows; offered to the apps.

**Open points / follow-up tasks:**
- **Group names in words → 0287** (the brief; the owner's answer 7): paint groups keep today's "Colour #RRGGBB"; the
  window shows the words.
- **Calibration files** (Inventor 2027 m01–m09, a01, p01; asked 30 Nov, not received): only steel's own colour
  (#DFE0DB, S355J2) is confirmed; stainless, aluminium, cast iron, brass, copper and titanium are Autodesk's measured
  metal colours. Since the review an own colour counts only for its own metal, so a wrong value makes those bare parts
  default to Paint (one click in the window), never a painted part bare. a01 shows how Inventor writes a sub-assembly
  painted in the assembly: the reader follows the STEP meaning (an over-riding style wins), not yet seen in his file.
- **The four invented weldment test models** carry a made-up dark grey (#6B6E73) for bare steel and now come in as grey
  paint – left as they are (owner's answer 7); their guide pictures show bare steel until they are made again.
- **Function windows at UI scale ≥ 1.5** (windows lane, `ops_settings._settle` / `ui_left.fit_width`): on this machine
  the page of every function window (About too) is sometimes drawn empty – its stored width ends a few px wider than
  the window and Blender hides the region as too small (measured: sizex 598 x 1.569 = 939 px in a 939 px area; made 40
  px narrower it draws). Generic, older than 0340; not changed here.
- A part with no body colour and some faces painted comes in wholly in the face colour (the reader's fallback for
  supplier files; Inventor always writes a body colour) – the tester's test is marked xfail with this reason.
- A part without a material painted in an assembly keeps today's order (part types first): the reader does not keep
  where a colour came from. A bare weldment whose post tube is a "shaft" by name still shows two looks – 0287.
- 0441 row 16: the RAL pick keeping "Colour #333333" (`ops_main.py`) and "Paint, s…" (`ui.py`) → 0287 rows 18 / 19;
  the weld list's "Length (…" → 0323's `ui_welds.py`.
- **A test that fails when its file runs alone** (main too, older than 0340): `tests/test_workspaces_independent.py`
  `test_zz_switching_the_extension_off_leaves_blender_as_it_was` – it notes the File menu's `draw` before the extension
  registers; alone, the first registration turns that `draw` into Blender's draw list for good, so the check after
  unregistering fails; in its CI group an earlier file has done it already and it passes. Workspaces / Client view lane.
- The window is centred the first time; later it opens where it was last (as every app window, by design).
