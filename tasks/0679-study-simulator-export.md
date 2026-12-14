# 0679 – Study: one standard export for operator simulators – the model, its functions and its PLC map in an open file, and a game-engine player that reads it (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** the session's branch
**Started by:** lead, 14 Dec 2026 (owner 14 Dec 09:28: "What if I could use all the data from Fresing render, and PLC
connection and make a standardized way to export that into a game engine to make machine operator simulators?";
box 10:4x: two studies – this one (the export and a player) and **0680** (the operator loop, physics, the market))
· **Model:** Opus · effort High · **Place:** Claude Code on the web
**Area:** findings only. Pushes to `main` touch only `tasks/0679-study-simulator-export.md`, `tasks/0679/`,
`tasks/0679_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only
(`tasks/0679/proto/`). No version, no claim, no app code on `main`.
**Not:** building anything into the app; copying code from any project into this repository; naming or contacting any
company (the owner's employer, the automation firm, the port firm – "a company" only); any real customer model; the
Fresing 400 (never, in no form). Other makers' product names only in this report's research notes, never in the app,
guide, site or pictures.
**Running beside it:** **0680** (its twin – reads your `tasks/0679/FORMAT-NOTES.md`, see Do 2), findings studies 0669,
0670, 0676; app code 0579d, 0584c, 0585f, 0621f – no shared files.

## Goal

The owner gets a plain picture of how everything Fresing Render knows about a machine – its parts and looks, its joints
and limits, its functions (lead motions), its PLC tag map (study 0589 C) – can leave the app as **one standard,
open export** that a game engine reads to become an operator simulator: which open format(s), what small open Fresing
part sits beside it (what no standard covers), which engine Fresing would use as its own reference player, what it
costs in worker tasks – plus a pick page. A prototype shows the test gantry exported, loaded in a game engine, its
joints built from the file and moved by a function and by a (test) OPC UA server.

## Background – what the app already has (read only what you need)

- **Joints** (slide / turn, limits) – `blender/joints.py`; **lead motions** (one slider per machine function, rows of
  joint · 0 % / 100 % · window · easing, composites since 0572) – `core/lead_motions.py`, `blender/lead_motions.py`;
  0573's `Sequence` / `Event` in `core/lead_motions.py`.
- **The 3D page export** – glTF + its player, one clip per joint, lead motions as sliders – `blender/web3d*.py`,
  `core/web3d_lead.py`, `fresing_render/web/`; study 0678 (3D page round 2, done 14 Dec) lists what fails there today
  (read its In short: e.g. a workshop with a door cannot be exported). **File > Export mesh** (0395): STL / OBJ / glTF.
- **Study 0589** (PLC, waits for the owner's picks): the mapping table (tag → joint / lead motion, scale, offset, sign),
  the OPC UA test server and client prototype in `tasks/0589/proto/` (on `main`; the study's branch is
  `claude/cad-render-task-0589-08zp2e`); its pick 5 ★ = **Fresing Render itself stays read-only to a PLC**. A simulator program
  that writes is study 0680's question – this study exports the map; it never writes to a PLC.
- **Studies 0590** (joints found in a customer's STEP), **0592** (conveyors and product flow), **0594** (an automated
  cell: a cell clock of signals, one object per workpiece), **0595** (CAD add-ins: stable part ids) – all done, picks
  open. Their data is what a simulator of a cell would also need: say per item whether the format holds it.
- Sea, vessel motion (`core/sea*.py`, 0402 – 0405), cables / hoses (the Cables and Cable-lay lanes, 0532a – b), lifting and cranes
  (0546, 0573, 0609 – 0615), screens on faces (0579). Materials: the app's code looks and the Fresing assets pack.
- Blender 5.2 has its own USD and glTF exporters (the app bundles Blender 5.2.3 LTS). The web machine has Blender
  (see CLAUDE.md section 4 for how the tests start it).
- Outside facts the lead found (14 Dec, search extracts – **check each at its source, quote the date**): OpenUSD's
  UsdPhysics schema holds rigid bodies, joints (revolute, prismatic …), limits, drives and colliders; glTF's physics
  extension `KHR_physics_rigid_bodies` is still a **draft** (multi-vendor `OMI_physics_joint` exists);
  `KHR_interactivity` (behaviour graphs) was submitted for ratification in July 2026.

## Do

1. **The formats** – a table, each fact checked at its source with a date: **OpenUSD + UsdPhysics**, **glTF 2.0**
   (+ `KHR_physics_rigid_bodies` / `OMI_physics_*` / `KHR_interactivity`), and as side options **FMI / FMU**
   (behaviour models), **AutomationML** and the **Asset Administration Shell** (industrial data). Rows = what the app
   holds: geometry + instancing (a 100k-part ship), materials (PBR: what survives of the app's code looks), joints +
   limits + speeds, lead motions (one slider driving several joints, composites), cables / hoses / chains (they bend –
   baked shapes or a description?), the sea and the vessel's motion, the PLC tag map, screens (0579), cameras, units
   and up axis, stable part ids (0595). Per cell: holds it / with an extension / not at all.
2. **What Blender 5.2's exporters write today:** export the gantry (`tools/make_test_gantry.py`) and the stress model
   (`tools/make_test_stress.py`) from the app's Blender to USD (`.usdc` / `.usda`) and glTF; read the files back with
   `usd-core` (pip) and a glTF reader: are the joints there (no – then what is), instancing, materials, names, the
   hierarchy, the size, the time. **Early, as soon as you know it:** push `tasks/0679/FORMAT-NOTES.md` (one page: the
   format you lean to, how a joint and a function are written, the coordinate frame) – study 0680 builds on it.
3. **The Fresing part beside the standard file** – what no standard covers: draft a small open description (in this
   study only, call it "the machine file"; a JSON schema + a sample for the gantry): functions (lead motions) with
   their joints and ranges, the PLC tag map (0589's MAPPING rows), units, frames, part ids, a format version and how it
   is upgraded (CLAUDE.md section 6's baseline rules: only adds). Say which licence such a spec usually carries (e.g.
   MIT like the `toolbox-format` repository) – a choice for the owner.
4. **The engines** – Godot 4, Unity, Unreal, NVIDIA Omniverse / Isaac Sim: licence terms for an industrial company
   that builds a simulator for its own use and one that sells simulators (each at its source, dated – **not legal
   advice**), which formats each reads natively or by a plug-in (USD, glTF, glTF physics), their physics engines
   (Godot's Jolt, PhysX, Chaos), Windows needs, and what Fresing would ship to a customer. Recommend a **reference
   player** for Fresing and say why.
5. **Size and speed:** export time, file size and load time in the engine for the gantry, the stress model (11,228
   parts) and – if the time allows – the 25k ship (`claude/study-whole-ship-cad-hwl39x`'s generator); frames per
   second on the web machine (software graphics – say so; the owner's RTX 3090 will be far faster); what instancing /
   level of detail a 100k-part ship needs in the engine.
6. **The prototype** (branch only, `tasks/0679/proto/`): the gantry → the chosen format(s) + the machine file → a
   minimal Godot project, run **headless** (the official Godot release binary; check its licence and download from the
   official source – if the web machine refuses the download, say so and use a Python stand-in for the reader) that
   loads the model, builds the joints from the machine file, moves them by a function value, then by **0589's OPC UA
   test server** (the player reads only – writing is 0680's). Screenshots of two poses. Measure: load time, the time
   from a tag change to the joint's new value.
7. **Assets and outputs:** which looks survive the export (the app's code looks are Blender node trees – a game engine
   needs baked textures or its own shaders); what the CLAUDE.md section 6 rules on assets inside outputs mean for a
   game export (the rule text, no money talk). Fresing's own licence and price questions are **not** in this report;
   if one comes up, put it in one neutral line under "For the lead".
8. **The pick page** `tasks/0679_page/index.html` (one offline file; radios with ★, an explanation per choice, the
   prototype's pictures, a Copy bar with a pick line `0679 pick: 1 … · 2 … ·`). Choices at least: the format(s), the
   machine file's licence, the reference engine, what the first build task exports, where the exporter lives (a menu in
   the app, or a separate tool beside it).

## Done when

- [ ] The format table and the engine table, every fact with its source and date
- [ ] Blender 5.2's USD / glTF export measured on the gantry and the stress model; `FORMAT-NOTES.md` pushed early
- [ ] The machine file's draft schema + the gantry sample in `tasks/0679/`
- [ ] The prototype: the gantry loaded, joints built from the file, moved by a value and by the OPC UA test server
      (pictures + numbers), or the reason it could not run and what ran instead
- [ ] Report below: In short, Choices for the owner (★ per choice), Proposed tasks (files, model · effort, size, lane,
      after what), For the lead; the pick page on `main`; the TASKS.md row "done – findings"

## Not in this task

Any app code; writing to a PLC or PLCSIM (0680); physics tuning and the operator's controls (0680); the 3D page's own
fixes (0678's rows); Fresing's licence or prices; contacting any company or vendor.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

### In short

### Choices for the owner

### Proposed tasks

### For the lead
