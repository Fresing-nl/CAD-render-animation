# 0536 – Study: metric and imperial units, chosen per kind of measurement

**Who:** worker · **Status:** running (4 Dec 2026) · **Branch:** `claude/upbeat-sagan-1s27q9` (the web session's branch)
**Started by:** lead, 4 Dec 2026 (owner 22:28) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0536-study-units.md` (report), `tasks/0536/` (prototype scripts, pictures), a pick page
`tasks/0536_page/` (index.html + img/, radios with the ★ ticked + a Copy bar). No change to `fresing_render/`.
**Not:** any code in the app; the build tasks (the lead briefs them after the owner's picks).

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

- [ ] report (In short · inventory table · routes · recommendation · proposed tasks · open points) + mock-up + pick
      page + scripts on the branch; TASKS.md row → "done – findings"; push the report, the page and the row to `main`
      (`[skip ci]`)

**Running beside it now:** findings only – touches no app file. Read `tasks/MERGING.md` and `git branch -r` only to
know which tasks are moving the files your proposed tasks would use (0477a, 0502, 0476a, 0481a = the Settings chain;
0531 = the sea cable box; 0533 = lifting).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
