# 0505 – Study: your own lifting gear in a few clicks – spreader beams, frames and special tools from your STEP, used once or saved for reuse

**Who:** worker · **Status:** done – findings · **picked 10 Dec 21:46 → 0605–0608** · **Branch:** claude/hopeful-curie-4lx5sa
**Started by:** lead, 4 Dec 2026 (owner 17:50: "load in custom lifting gear, with very easy setup, also allowed for the
current project or save lifting equipment to the Fresing Render lifting equipment folder for reuse"; 18:0x: "two studies
now") · **Model:** Opus · effort Medium
**Area:** findings only – `tasks/0505-study-own-lifting-gear.md` (this file's report), `tasks/0505/` (prototype code,
raw numbers, invented test models) and `tasks/0505_page/` (pictures + pick page) on your branch. No change to
`fresing_render/`, `tools/`, `tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the owner's photos (makers' product photos of spreader frames – never copy, trace or model them; make your
own invented gear); the owner's STEP files; any employer's or client's work; the Fresing 400; the private vessel's
equipment.

## The owner's picks (10 Dec 2026 21:46)

`0505 pick: 1 both · 2 proposed · 3 use-once · 4 four · 5 model-or-plate`

**Note:** "the default of pick 3 can be changed in Settings; window must fit a 1080p screen (steps fold); WLL per hole position and a top sling angle limit for adjustable spreaders; read the real hole size so the shackle fit is checked, soon after; my check = one of my own gear models on my PC"

→ **0605** O1 core (positions + sling-angle limit, awkward test models) · **0606** O2 window (fits 1080p, steps fold;
Settings: which Keep button is the default; Owner's check on one of his own gear models, on his PC) · **0607** O3 use
it · **0608** the importer keeps each hole's real size (shackle fit).

## Why

The owner showed (in words): two **H-shaped spreader frames**, each with a lifting eye on top and hooks hanging at the
four arm ends, and a big **lifting frame** with hooks along it. Companies own such gear and want it in their plans as
it is. **The library format can already hold it:** `core/lifting_gear.py` kinds `spreader_beam` / `lifting_frame` with
`top` and `bottom` padeyes in the item's own frame, `height`, `cog`, `wll`, `mass`; one item = a folder
`<name>/<name>.json` + its model (`.step` / `.glb` / `.obj` / `.fbx`) + a picture (`core/lifting_library.py`), in the
library folder "Lifting equipment" at the levels Company / Department / Mine (`core/locations.py`, Settings >
Locations). **But today a user makes one by writing that JSON by hand.** The owner wants it **very easy**, and either
**used once** (kept in this project) or **saved for reuse** in the Fresing Render "Lifting equipment" folder – and then
it is a node in the node maker (0503 runs beside you) with a picture of the user's own model.

## Read first

- CLAUDE.md sections 2, 6 (projects keep choices; a project opens on a client's PC; keep saved data small), 8
- `core/lifting_library.py` (format, folders, checks), `core/lifting_gear.py` (spreader / frame fields, `gear_of`),
  `core/lifting_set.py` (G1's graph: how a library item is referenced – `ref`, `default_lookup`), `core/locations.py`
  (levels, `.frsetup`), `blender/lifting_rig.py` + `ops_lifting_rig.py` (how today's rigging uses library gear)
- The app's easy set-up pattern: "Make a crane…" (task 0204: `blender/ops_lifting_make.py`, `ui_lifting_make.py`),
  "Set up a crane" (0203: `blender/setup_crane.py` – steps and a Check step), function windows
  (`blender/form_window.py`, task 0282), the hover picker (`blender/hover.py` – a click in a hole puts the point on the
  hole's axis, as 0232's lift points), Import settings (0340 / 0342 – reading a STEP)
- `tasks/0458-study-lifting-gear-builder.md` (picks box: "Save to the library" / "Use once"), `tasks/0479-*.md` (G1),
  `tasks/0503-study-gear-nodes-top-down.md` (nodes with pictures – it also tries a picture made from an own item's model)

## Do

1. **The flow – as few clicks as possible**, in one function window "Make lifting gear…" (reached from the gear window's
   cards strip as "+ My own gear…" and from 3 Lifting – propose where): (a) a STEP file, **or a part / sub-assembly
   already in the project** (a frame the user drew in his own assembly); (b) the kind – spreader beam, lifting frame,
   special tool (yoke, upending tool, clamp …; propose the list and what each needs); (c) **where it hangs** (top eye /
   eyes) and **where loads hang from it** (hooks, padeyes, shackle holes): the app proposes them (round holes with a
   level axis near the top / bottom, hook-shaped parts, parts named HOOK / PADEYE / OOG in English, Dutch and German),
   the user confirms or clicks others (hover picker); (d) **WLL** typed – required, never guessed – per item and per
   point where they differ; mass and centre of gravity from the CAD (volume × density by material, as the app reads
   materials) or typed; (e) name; picture made from the model (0503's picture maker); (f) **Use once** (kept in this
   project) or **Save to my library** (level Mine by default; Department / Company where the user may write – Settings >
   Locations). Count the clicks for an H-frame with 1 eye + 4 hooks; aim for one screen.
2. **Checks in plain words:** no WLL, no top point, a bottom point above the top, the centre of gravity far off below
   the top eye (the item hangs tilted – show by how much), a point's own WLL below its share; what the node maker shows
   for the item (ins = its top points, outs = its bottom points, its picture, its WLL).
3. **Kept where:** "Use once" – what the project stores so it opens on a client's PC without the user's library (a copy
   of the model's mesh and the item's numbers inside the project, as pack items are copied – CLAUDE.md 6; say the size);
   "Save to my library" – today's format, extended only where needed (say what an old file reads as); turning a
   used-once item into a saved one later; editing a saved item (Edit… → the same window), and what happens to projects
   that used the old numbers (they keep their copy until the user picks the new one – a project never changes by itself).
4. **Prototype in the real app** (Blender 5.2.3): the window with its steps on invented models made in the study (OCP /
   cadquery – an H-frame spreader with a top eye and four hooks, a lifting yoke with three top holes, a simple beam with
   two padeyes); time each step (reading a STEP, finding points, the picture).
5. **What G needs:** files and split into build tasks by file set (two tasks never share a file), tests, PC-check /
   guide / tooltip / function-list / tour lines; after G2 in the Lifting lane.

## Pictures and page for the owner

2560 px wide + 100 % crops: each step of the window on the H-frame; the proposed points marked; the check messages;
the saved item in Settings > Locations' folder; the node it becomes (a mock is fine – 0503 owns the canvas). Look at a
contact sheet yourself first. A short page `tasks/0505_page/index.html` with **3–5 choices** (Pick if / Leave empty if /
Why ★, an explanation per choice), **radios with ★ ticked and a Copy bar** (`0505 pick: 1 <slug> · 2 <slug> · … · note:
…`) – e.g. where the window starts, points proposed or only clicked, "Use once" or "Save" as the default, the kinds list.

## Done when

- [x] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the answers to steps 1–4 with
  numbers (clicks, seconds), the proposal, open points, **the build tasks grouped by file set**
- [x] `tasks/0505_page/` with the pictures and choices (the lead reads it and publishes it); prototype in `tasks/0505/`
- [x] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [x] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 4 Dec 18:1x):** 0503 (the node maker top-down – findings), 0504 (slings round a part –
findings), 0500 (Lifting L-F2, holds the version claim), 0497, 0498, 0488a, 0499, 0501, 0487, 0477a. **You change no
shared file**; you only read the lifting code.

---

## Report (filled in by the chat that did the task)

### In short

- **"Make lifting gear…" works in one window with six steps** (model · kind · points · WLL + mass · name + picture ·
  keep). On the H-frame (1 eye, 4 hooks): **5 clicks + typing the WLL** for Use once, 6 for Save to my library.
- The app **found every eye and hook on all three invented models** (11 points, within 0.3 mm), left a Ø40 hole in the
  middle of a beam alone, ticked the yoke's middle hole of three, and proposed the right kind on all three.
- Times in the real app on the 4-core web machine: reading the STEP **1.7–2.8 s**, finding the points **≤ 0.002 s**,
  mass + CoG **≤ 0.02 s**, its picture **0.2–0.4 s**.
- Mass from the model = the CAD's within 0.1 % (4,241 / 1,921 / 4,465 kg). A typed plate mass should win.
- **Use once** costs a project 80–170 KB (the gear's mesh + 0.5 KB of numbers): it opens on a client's PC.
- **Save to my library** writes today's format (a folder: .json + .step + .png, 180–380 KB); only three small additions.
- Two gaps for the build: today the rigging draws a spreader as **boxes, never its model**; and G1's set graph finds
  only built-in items (`default_lookup`), not your library or a project's own copy.

### 1 The flow (prototype: `tasks/0505/proto_app.py`, a function window registered by the script, real app 5.2.3)

One window, **"Make lifting gear"** (function window of task 0282, 560 × ~1,180 px at scale 1), steps top to bottom:
1. **The model** – A STEP file | Parts in this project (the selected parts / sub-assembly). A STEP is read with the
   app's own import (draft quality) into the project the moment it is picked; "hframe.step: 8 parts, 6,756 triangles –
   read in 1.7 s".
2. **What it is** – proposed from the points (`proto_gear.guess_kind`): several top holes in one part → yoke; ≥ 3 load
   points spread in plan → frame; 2 or more in a line → spreader / lifting beam; else special tool. Right on 3 of 3.
3. **Where it hangs / where loads hang from it** – ticked lists, markers in the 3D view (green top, blue bottom, grey
   left out, orange CoG). "Click another point…" = the hover picker (a click in a hole lands on its axis); "Point's own
   WLL…" per point.
4. **WLL** (t, red until typed, never guessed) – own mass and CoG from the model, "from the model (steel 7,850 kg/m³)".
5. **Name** (proposed from the STEP's top assembly) and **its picture** (made at once, 512 px).
6. **Checks** (box) and **Keep it**: Use once | Save to my library (Mine · Department · Company where you may write).

**Clicks, H-frame, from the Equipment panel:** Make lifting gear… (1) · Browse + double-click the file (2) · click the
WLL field (1) + type 12 + Enter · Use once (1) = **5 clicks**; Save: + Save to my library (1) = 6. From project parts:
select the sub-assembly (1) + Make lifting gear… (1) + WLL (1) + Use once (1) = 4. A missed point: + 1 click each.

**Where it starts (proposal, pick 1):** "+ My own gear…" in the gear window's cards strip (G2) and "Make lifting
gear…" in 8 Lifting plan > Equipment (`core/places.py`: FRESING_PT_lifting_equipment).

**Finding the points** (`tasks/0505/proto_gear.py` `propose`, from the importer's round-face axes `fr_axes` and names):
- a **hole**: a round face whose axis is within 15° of level, radius 8–130 mm, in the top or bottom quarter of the
  item's height; the point = the hole's axis at the middle of the part. A hole at mid height is listed grey ("not at the
  top or the bottom"), one click to add.
- a **hook**: a part named HOOK / HAAK / HIJSHAAK / HAKEN / KRANHAKEN with a level round face (its bowl); the point =
  the bowl's inside bottom (axis − major radius + bar, the bar read from the part's lowest point). Error 0.3 mm.
- names (whole words, EN / NL / DE): PADEYE, LIFTING EYE / LUG, EYE, OOG, HIJSOOG, ÖSE / OESE, LASCHE,
  ANSCHLAGLASCHE, ANSCHLAGPUNKT, LIFT(ING) POINT, HIJSPUNT, SHACKLE, SLUITING, SCHÄKEL – they only add "and its name";
  a named part with no level hole is listed grey ("click its hole").
- the importer gives faces on one axis ONE axis with the largest radius (CLAUDE.md 8, task 0122): a padeye's round end
  makes its Ø76 hole read as Ø240. The finder does not use the radius beyond the 8–130 mm band; a shackle choice from
  the hole size needs the real bore (an importer change – open point).
- several top holes in one part (a yoke): the one most nearly over the CoG is ticked, the others are spares.

### 2 Checks (plain words, `proto_gear.checks`; red refuses Use once / Save, amber is said)

| Check | Words (as in the prototype) | Level |
|---|---|---|
| no WLL | "Type the WLL from the item's plate or certificate – the app never guesses it." | red |
| no top / no bottom point | "Pick where it hangs: at least one top point (click in its hole)." | red |
| bottom above top | "'X' is not below the top point: a load point must hang lower than where the item hangs." | red |
| CoG beside a single top eye | "Empty, it hangs 11.9° tilted: its centre of gravity is 71 mm beside the top eye. With the load it may hang level – the plan checks that." (yoke, middle hole; the outer holes 52° / 41°) | amber |
| CoG off the middle of several top points | "… 0.15 m off the middle of its top points: the legs to them will not share equally." | amber |
| a point's own WLL below its share | "'HIJSHAAK C': its own WLL 2.5 t is below its share of the item's 12 t (3 t) – the plan limits the load to 10 t when it hangs evenly." | amber |
| own mass > half the WLL | "… check the WLL includes it or not (the plate says)." | amber |

**The node it becomes** (mock on the page; 0503 owns the canvas): title = name + WLL, its picture, **ins = its ticked
top points**, **outs = its ticked bottom points** (numbered, named after the part: "hooks A–D"), own mass, and where it
is kept ("mine" / "this project"). A yoke's spare holes are not ins; the plan may move the hook to a spare (open point).

### 3 Kept where

- **Use once** – the project keeps its own copy: the gear's meshes (they are the imported parts, made into one hidden
  object "FR gear <name>" in a collection outside the model) + the item's JSON (0.5 KB) as a custom property on that
  object. Measured: **+296–710 KB unpacked, +78–173 KB compressed** for the three items (draft facets; 652–6,756
  triangles). A load's `spreader` and a set node's `ref` name it `project:<name>`. Nothing outside the project is
  needed: it opens on a client's PC.
- **Save to my library** – today's format 1.0 written by `LL.write_item` + the STEP and picture copied beside it:
  folders of **182 / 206 / 383 KB**, read back `ok` by `read_item` with model and picture found. Three additions (1.1,
  only additions):
  1. `rigging.top_spare` – a yoke's other holes. `top` keeps only the hole used, so **an older app reads a yoke as a
     beam with one eye** (writing all three into `top` would make today's rigging hang it from all three: wrong).
  2. `rigging.bottom_wll` – a point's own WLL (t per point). An older app ignores it and uses the item's WLL only.
  3. kind `lifting_tool` in `core/lifting_gear.KINDS` with `rigging.tool` = "yoke" / "upending" / "clamp" … – today
     `gear_of` refuses it ("is not rigging gear (kind 'lifting_tool')", measured). Until then a yoke is written as
     `spreader_beam`.
  Also `made_from` (the STEP's name, an existing field) and `mass_from`: "model" | "plate".
- **Every use copies into the project**, also from the library (as pack looks, CLAUDE.md 6) – so a project never
  depends on the library and never changes by itself.
- **Used once → saved later:** "Save to my library…" on its card writes the JSON + the STEP if it is still where it
  was, else a .glb from the project's mesh (the web 3D writer; the library takes .glb) + the picture.
- **Editing a saved item:** Edit… opens the same window filled in; Save writes over its folder and raises
  `revision`. Projects keep their copy; their card says "a newer HF-12 is in your library – Use the new one" (compared
  by revision + a hash of the numbers), nothing changes until clicked.

### 4 Prototype numbers (`tasks/0505/numbers.json` = bpy module, `timings_app.json` = real app)

| Model | Parts / triangles | Read STEP | Find points | Mass + CoG | Picture | Points right | Mass vs CAD |
|---|---|---|---|---|---|---|---|
| H-frame HF-12 (1 eye, 4 hooks, a decoy hole) | 8 / 6,756 | 1.65–2.79 s | 0.0015 s | 0.015 s | 0.19–0.44 s | 5 of 5 (hooks 0.3 mm), decoy left out | 4,241.0 / 4,241.6 kg |
| Yoke YK-3 (3 top holes, 2 padeyes, ballast) | 5 / 792 | 1.89–2.32 s | 0.0015 s | 0.005 s | 0.23 s | 5 of 5, middle hole ticked | 1,921.1 / 1,921.0 kg |
| Lifting beam LB-6 (1 eye, 2 padeyes) | 4 / 652 | 1.67–2.25 s | 0.0011 s | 0.003 s | 0.17–0.21 s | 3 of 3 | 4,464.5 / 4,464.6 kg |

4-core web machine, Blender 5.2.3 under xvfb (software drawing); first read of a session the slower number. The
picture is a Workbench render (no graphics card needed); 0503's picture maker replaces it. Measured, not tried: the
point finder on a real company model with hollow sections, chamfers and welds (the owner's STEP files stay out).

Found on the way:
- `blender/lifting_rig.py` draws a spreader / frame as boxes from its padeyes (`_box`), never its own model: the
  build must draw the item's mesh (the project copy) on the hook.
- `core/lifting_set.default_lookup` knows only the built-ins: a set node `ref` to a saved item gave "'…/YK-3 yoke' is not
  in the library: pick the item again." With a lookup that includes it, the numbers came right (8,000 kg WLL, 1,921 kg,
  2 outs). G2 must pass a lookup: project copies → library → built-ins.
- A project after an import was ~33 MB here before the gear (the empty project 0.5 MB) – not from this feature; not
  looked into further.

### Proposal

Do as above with the ★ picks of the page: both doors, points proposed and ticked, Use once as the default button,
four kinds, mass from the model with the plate's mass winning. Build after G2 in the Lifting lane.

### Open points

- The hole's true bore (for "which shackle fits") needs the importer to keep each round face's own radius (today one
  axis per line with the largest radius) – a cache change (`CACHE_VERSION`), its own small task in the import lane.
- A yoke in a plan: the plan should pick the hole over the CoG of **load + yoke** (not the empty yoke's): with G4.
- Special tools that turn the load (upending) need tandem first; clamps / C-hooks hold a load by a seat, not a point:
  v1 takes them as a point, later tasks may add seats.
- Hollow sections modelled solid make the model mass too high: the plate mass field covers it (said in the window).
- Picked points from parts in the project: points are kept in the gear's own frame; a model update of the source
  assembly does not change a used-once copy (as intended), Edit… re-reads it.

### Build tasks (after G2; two tasks never share a file)

| Task | Files | What | Model |
|---|---|---|---|
| **O1** core | new `core/lifting_own.py` (finder, kind guess, checks, item data, the project-copy format), `core/lifting_gear.py` (`lifting_tool`, `top_spare`, `bottom_wll`), `core/lifting_library.py` (1.1 fields, `revision`, `mass_from`), tests `tests/test_lifting_own.py` + an independent test file, test models `tools/make_test_gear.py` → `tests/data` + `fresing_render/data` (`test_gear_*.step`) | finder + checks + format, no Blender | Opus · High |
| **O2** window | new `blender/own_gear.py` (import into the project, markers, picture via 0503's maker, Use once copy, Save, Edit…, `project:` refs), `ops_own_gear.py`, `ui_own_gear.py`; one button each in `ui_lifting.py` (Equipment) and G2's `ui_gear.py`; `form_window.WINDOWS`; `core/places.py`, `core/functions.py`; guide section + pictures; tooltips; PC-check line `lifting.own_gear`; tour stop in the `lifting` set; real-app test `tools/ui_test_own_gear.py` | the window of this study | Opus · High |
| **O3** use it | `blender/lifting_rig.py` + `core/lifting_set.py` lookup (project → library → built-ins), draw the item's own mesh on the hook instead of boxes; "newer in your library – Use the new one" on its card (G2's `gear_window.py` – after G2 is merged) | rigging and nodes use own gear | Opus · Medium |

O1 → O2 → O3 one after another (O2 needs O1's core, O3 needs O2's project copy). `props.py` additions only in O2.

### This task

Prototype and numbers in `tasks/0505/` (`make_models.py` → `models/*.step` invented, `proto_gear.py`, `run_bpy.py`,
`proto_app.py`, `numbers.json`, `timings_app.json`); page and pictures in `tasks/0505_page/` (2560 × 1440 screenshots
+ 100 % window crops). No subagents. Nothing outside `tasks/` and the TASKS.md row changed. All pushes `[skip ci]`.
