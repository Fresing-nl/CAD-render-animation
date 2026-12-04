# 0505 – Study: your own lifting gear in a few clicks – spreader beams, frames and special tools from your STEP, used once or saved for reuse

**Who:** worker · **Status:** open – can start · **Branch:** (your session's own)
**Started by:** lead, 4 Dec 2026 (owner 17:50: "load in custom lifting gear, with very easy setup, also allowed for the
current project or save lifting equipment to the Fresing Render lifting equipment folder for reuse"; 18:0x: "two studies
now") · **Model:** Opus · effort Medium
**Area:** findings only – `tasks/0505-study-own-lifting-gear.md` (this file's report), `tasks/0505/` (prototype code,
raw numbers, invented test models) and `tasks/0505_page/` (pictures + pick page) on your branch. No change to
`fresing_render/`, `tools/`, `tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the owner's photos (makers' product photos of spreader frames – never copy, trace or model them; make your
own invented gear); the owner's STEP files; any employer's or client's work; the Fresing 400; the private vessel's
equipment.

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

- [ ] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the answers to steps 1–4 with
  numbers (clicks, seconds), the proposal, open points, **the build tasks grouped by file set**
- [ ] `tasks/0505_page/` with the pictures and choices (the lead reads it and publishes it); prototype in `tasks/0505/`
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 4 Dec 18:1x):** 0503 (the node maker top-down – findings), 0504 (slings round a part –
findings), 0500 (Lifting L-F2, holds the version claim), 0497, 0498, 0488a, 0499, 0501, 0487, 0477a. **You change no
shared file**; you only read the lifting code.

---

## Report (filled in by the chat that did the task)
