# 0679 – Study: one standard export for operator simulators – the model, its functions and its PLC map in an open file, and a game-engine player that reads it (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** the session's branch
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

- [x] The format table and the engine table, every fact with its source and date
- [x] Blender 5.2's USD / glTF export measured on the gantry and the stress model; `FORMAT-NOTES.md` pushed early
- [x] The machine file's draft schema + the gantry sample in `tasks/0679/`
- [x] The prototype: the gantry loaded, joints built from the file, moved by a value and by the OPC UA test server
      (pictures + numbers), or the reason it could not run and what ran instead
- [x] Report below: In short, Choices for the owner (★ per choice), Proposed tasks (files, model · effort, size, lane,
      after what), For the lead; the pick page on `main`; the TASKS.md row "done – findings"

## Not in this task

Any app code; writing to a PLC or PLCSIM (0680); physics tuning and the operator's controls (0680); the 3D page's own
fixes (0678's rows); Fresing's licence or prices; contacting any company or vendor.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 14 Dec 2026. Findings only: no app code changed, nothing merged. Prototype on
the branch `claude/upbeat-clarke-mpjz2f` (`tasks/0679/proto/`). Results, schema, notes and pictures in `tasks/0679/`.

### In short

- **Yes, it works, and most of it is already in the app.** Every joint is already a pair of nodes (an axis node and a
  moving node above the parts). Blender's own glTF and USD exporters keep that tree, and each part carries its id.
- **What I lean to: one `.glb` (glTF 2.0) for the model, plus one small open JSON file beside it, "the machine file".**
  The JSON holds the machine's functions (lead motions), joints, limits, the PLC tag map, units and part ids. glTF is
  read by every engine; physics in glTF is still a draft, so the joints live in the machine file. For NVIDIA's
  Omniverse / Isaac Sim, the same joints can go into a USD file as standard UsdPhysics joints (proven here).
- **Proven on the test gantry:** a reader that knows nothing of Fresing Render loaded the `.glb` + machine file and
  built the 4 joints. It moved them by a function ("Pick and index", a composite) and by 0589's OPC UA test server,
  reading only. It matched Blender's part positions within 0.001 mm. The joints were in place a median **11 ms** (p95
  15 ms) after the PLC's time stamp.
- **Godot itself could not be fetched here** (its website and its GitHub releases were refused by this session's
  network). A Python stand-in did the engine's part. The real Godot test is the first build task's.
- **Reference player: ★ Godot 4 (4.8, 10 Dec 2026).** MIT licence: no fee, seats or royalty, whether the simulator is
  for own use or sold. It reads glTF natively and also at runtime in an exported program, so one Windows program could
  open any export. Its gap: no articulation solver for physics (0680's question).
- **Two things to fix in the exporter.** (1) The app hides the joints' moving nodes; with "selected only" Blender
  drops them and the joints are lost. (2) Blender's GPU instancing keeps an id for only 5,565 of the 25k ship's 23,841
  parts. Without instancing every part keeps its id; the file is 34 instead of 20 MB.
- **Looks:** flat colour, metal and roughness survive. Every texture-like look is lost in Blender's plain exporter:
  6 of 89 materials of the ship turned plain white, and no material has a texture. The app's own 3D-page export already
  bakes those, so the simulator export should use that path.
- **Size and speed (4-core web machine, software graphics – your RTX 3090 will be far faster):** the 25k ship exports
  in 13–17 s to a 20–34 MB `.glb`, opens in a WebGL engine in 3.3 s and turns at 3 frames a second here. 0678 found
  the same draw-call wall for the 3D page: a 100k ship will need parts merged per material in the player.

### 1. The formats (each fact at its source, 14 Dec 2026; "read" = the source itself, "snippet" = a search result only)

| What the app holds | OpenUSD + UsdPhysics | glTF 2.0 (base + ratified extensions) | glTF physics drafts (`KHR_physics_rigid_bodies`, `OMI_physics_*`) | `KHR_interactivity` | FMI / FMU | AutomationML | Asset Administration Shell |
|---|---|---|---|---|---|---|---|
| **Status** | usd-core 26.11 (21 Oct 2026, read); UsdPhysics in the core repo (read); AOUSD Core Spec 1.0 (Dec 2025, snippet) | 2.0; registry: `EXT_mesh_gpu_instancing`, `KHR_animation_pointer`, `KHR_node_visibility`, `KHR_lights_punctual` ratified (read) | KHR: "Review Draft" (read); OMI: "Stage 1 Proposal" (read) | "Complete, Ratified" in the registry (read); submitted July 2026 (snippet) | FMI 3.0.2, Nov 2024 (snippet) | IEC 62714-1:2018 + parts (snippet) | IEC 63278-1:2023; IDTA specs v3.2 Jul 2026 (snippet) |
| **Licence** | TOST 1.0 = Apache 2.0 with a changed trademark clause (read) | Khronos spec; registry texts CC BY 4.0 (read) | Khronos / OMI | Khronos | code BSD-2, docs CC BY-SA 4.0 (read) | IEC text paid (snippet) | IDTA specs CC BY 4.0 (read / snippet) |
| Geometry + instancing (100k-part ship) | holds: meshes, instanceable prims, PointInstancer (read) | holds; instancing with `EXT_mesh_gpu_instancing` – **but instances lose their own node and id** (measured) | as glTF | – | no | holds (COLLADA) | no (can carry a file) |
| Materials (PBR) | holds: UsdPreviewSurface (measured: Blender writes it) | holds: metallic-roughness (measured) | as glTF | – | no | old-style COLLADA | no |
| Joints + limits + speeds | **holds**: revolute / prismatic / fixed, limits, drives with target position / velocity, max force (read) | **no** (only animation) | with the draft: joints, limits, drives (read) | sets values at run time | as behaviour, no scene joint | COLLADA 1.5 kinematics (from memory) | no |
| Lead motions (one function → several joints, composites) | **no** – mimic / gearing only in NVIDIA's PhysxSchema (snippet) | no (baked clips only) | no | can, as a logic graph | as model maths | PLCopen logic (from memory) | no |
| Cables / hoses / chains (they bend) | baked shapes as time samples (from memory) | baked: animated nodes / morph targets | as glTF | – | could compute shapes, no geometry | no | no |
| Sea and the vessel's motion | baked animation (from memory) | baked node animation | as glTF | can loop it | as a model | no | no |
| PLC tag map | no (custom attributes only) | no (`extras` only) | no | variables, no tag binding | the variables are the interface | PLCopen + CAEX signals (snippet) | as a description; live data via OPC UA |
| Screens (0579) | no | no; `KHR_texture_video` "Initial Draft" (read) | no | can switch materials | no | no | no |
| Cameras | holds | holds | holds | can move them | no | no | no |
| Units and up axis | holds: `metersPerUnit`, `kilogramsPerUnit`, `upAxis` (read) | fixed: metres, +Y up, right-handed (read) | SI | – | units per variable | COLLADA unit / up | – |
| Stable part ids (0595) | prim paths (from memory) – but Blender renames prims (measured) | **no**: "names are not suitable for deterministic referencing" (read); ids only in `extras` | no | by index | variable names | CAEX ids (from memory) | global ids |

**What this means:** no single open standard holds what the app knows. USD comes closest for joints, but has no place
for functions, the PLC map or screens. glTF holds the model best for game engines, but has no joints. FMI, AutomationML
and the AAS are industry wrappers: no game engine reads them, and they are not scenes. So: **a standard file for the
model + a small Fresing file for the rest**, with the standard joints added where a standard has them (UsdPhysics today;
glTF physics once ratified).

The other studies' data, per item:

| Data | Where it would go |
|---|---|
| 0590 – joints found in a customer's STEP | the result is joints → the machine file's `joints` (and UsdPhysics in USD) |
| 0592 – conveyors and product flow | in no format → a machine-file extension later (belt, speed, where products appear and leave) |
| 0594 – the cell clock of signals, one object per workpiece | signals → the machine file's `signals`; a cell's sequence → `functions` with `events` (0609 already writes them) |
| 0595 – stable part ids | `extras.fr_uid` (glTF) / `userProperties:fr_uid` (USD): **written today** (measured) |
| Sea, vessel motion (0402–0405) | a description, not baked: the sea is already 64 sine rows (`core/sea.Spec`) and the vessel's motion is sines too – a player can reproduce it exactly (0680) |
| Cables, hoses, chains | baked per joint value (a table of shapes along the function) for machine cables; a hanging load or a sea cable is physics (0680) |
| Screens (0579) | a machine-file entry: which material is the screen + its source (picture, video file, later live) |
| Lifting, cranes | joints + functions as any machine; the hoist rope is a cable |

### 2. What Blender 5.2.3's exporters write today (measured, 4-core web machine, Blender as a Python module)

Exported with `export_scene.gltf` (GLB, extras on) and `wm.usd_export` (custom properties, preview surface). Read back
with pygltflib and Pixar's usd-core 26.11 (`tasks/0679/results/*/readback.json`).

| Model | Parts | Triangles placed | glTF export | glTF size | USD export | USD size | Peak memory |
|---|---|---|---|---|---|---|---|
| Test gantry (4 joints, 3 functions) | 33 | ~6.5k | 0.08 s | 0.23 MB | 0.06 s | 0.28 MB | – |
| Stress model, GPU instancing on | 11,228 | 2.12 M | 7.0 s | 18.3 MB | 15.6 s | 8.9 MB | 2.0 GB |
| Stress model, instancing off | 11,228 | 2.12 M | 6.0 s | 24.4 MB | 14.6 s | 8.9 MB | 2.0 GB |
| 25k ship (`pccheck/stress_ship.py --size 25k`), instancing on | 23,841 | – | 16.9 s | 20.4 MB | 45.3 s | 11.3 MB | 3.3 GB |
| 25k ship, instancing off | 23,841 | – | 13.1 s | 34.0 MB | 44.5 s | 11.3 MB | 3.2 GB |

(Import at Draft before that: stress 62 s, ship 65 s from an empty cache.)

What is in the files:

- **Joints: not as joints, in neither file.** What is there is the app's node chain: `Joint X` (axis node; its local +Z
  is the axis) → `Joint X (motion)` → the parts. The axis node also carries `fr_joint` / `fr_kind` in its extras.
  That chain is enough to rebuild every joint exactly (proven below).
- **The app hides each joint's moving node** (the eye). Exported with "selected only", Blender drops the moving node
  and hangs the parts on the axis node. The joint is then gone. An exporter must show those nodes first (4 of 4 on the
  gantry).
- **Part ids:** glTF `extras.fr_uid` on every part's node – but with GPU instancing only on the nodes that stay nodes:
  2,551 of 11,228 (stress) and 5,565 of 23,841 (ship). USD keeps `userProperties:fr_uid` on all (11,540 / 24,911
  prims).
- **Names:** glTF keeps Blender's names. USD changes every character outside A–Z, a–z, 0–9 and `_` to `_`
  (`Joint X (motion)` → `Joint_X__motion_`, `TEST.GANTRY` → `TEST_GANTRY`). A reader must find nodes by id.
- **Instancing in USD: none.** `use_instancing` writes no instanceable prims for the app's shared meshes: 11,228 Mesh
  prims. The file is still the smallest; I expect the crate format stores repeated arrays once (from memory, not
  checked).
- **Frames:** glTF is +Y up (Blender converts: glTF (x, y, z) = Fresing (x, z, −y), so a local +Z axis becomes local +Y).
  USD stays Z up with `metersPerUnit` 1.
- **Reading back:** pygltflib (pure Python) 3.1 s (stress) / 5.3 s (ship); usd-core opens the stress file in 0.19 s
  and the ship in 0.42 s.
- USD also got a DomeLight (the world); glTF got no camera (the floor and camera were left out on purpose).

`tasks/0679/FORMAT-NOTES.md` (pushed early for 0680) has the lean, the joint and function rules and the frames.

### 3. The machine file (draft 0.1)

Schema `tasks/0679/machine.schema.json` (JSON Schema 2020-12); sample `tasks/0679/results/gantry/machine.json`
(8.9 kB). It holds:

- `format` "fresing-machine", `version` "0.1", `made_by`;
- `units` (m, rad, s) and `frame` (Fresing's = Blender's: right-handed, Z up);
- `model[]`: each file with its kind and a 3×3 `from_fresing` (glTF: the Y-up turn);
- `joints[]`: `id`, `kind` (slide / turn), `frame_node`, `motion_node`, `axis_local`, `limits`, `rides_on`, `moves`
  (part ids), `follows` (couplings), `home`, the world `origin` / `axis` as a check, and optional `max_speed` /
  `max_accel`. **Speeds are not in the app today**: a simulator (0680) fills them in;
- `functions[]`: the lead motions exactly as `core/lead_motions.to_data` writes them – rows, composites (`LEAD` rows),
  stops, events – with the easing formulas in `function_rule`;
- `signals`: the OPC UA source (`access: "read"`) and 0589's map rows (tag, type, unit, joint, scale, offset, sign;
  a heartbeat tag);
- `parts[]` (optional: 2.2 MB for the stress model, 4.9 MB for the ship – the model file's extras carry the ids too,
  so a big export can leave it out) and `extensions` for later (conveyors, screens, sea).

**How it is upgraded** (CLAUDE.md section 6's rules carried over): a minor version only **adds** optional fields or new
choices; a reader takes every minor of its major and ignores what it does not know; a change of meaning is a new major
version. 0680's writes (an operator's buttons into a simulated PLC) come in as new map entries with `access: "write"` –
an addition, so a 0.1 reader still works.

**Licence:** open specs of this kind usually carry **MIT** for the schema, checker and samples – the owner's
`toolbox-format` repository does (MIT, its `LICENSE`). Khronos and IDTA put their spec *texts* under CC BY 4.0. Your
choice (pick 2).

### 4. The engines (not legal advice; 14 Dec 2026)

The vendors' own pages were refused by this session's network, so Unity, Unreal and NVIDIA licence terms below are
search snippets – check them before relying on them.

| | Godot 4 | Unity 6 | Unreal Engine 5 | NVIDIA Omniverse / Isaac Sim |
|---|---|---|---|---|
| Latest | 4.8, 10 Dec 2026 (read: `CHANGELOG.md`) | Unity 6 | 5.9 EULA in force 10 Dec 2026 (snippet) | Isaac Sim pip 6.2.0.0, 13 Oct 2026 (read) |
| Own use | MIT: free, no seats (read) | Personal free up to USD 200k revenue; Unity Industry for non-game companies above USD 1 M, per seat (one page: USD 4,950 a year); internal users counted from 2027 (snippet) | seats only above USD 10 M group revenue under the 5.9 EULA, was USD 1 M (snippet) | free to develop and test; production terms per NVIDIA's product terms – unclear (read / snippet) |
| Selling simulators | MIT: ship the licence text + Godot's `COPYRIGHT.txt` (Jolt, FreeType, Mbed TLS …) (read) | Industry seats above USD 1 M; whether the internal-users charge applies to a customer's installs is unclear (snippet) | 5 % of gross above USD 1 M per product (snippet) | only inside a "compatible application"; Enterprise for redistribution (snippet); Isaac Sim's code is Apache 2.0 but needs the proprietary Kit SDK (read) |
| USD | no (read) | importer pre-release, editor only (snippet) | USD Stage plug-in (snippet) | native |
| glTF | built in, recommended; **also loads `.glb` at runtime in an exported program** (read: godot-docs) | glTFast, Apache 2.0 (read) | Interchange importer (snippet) | through a converter (from memory) |
| glTF physics | `OMI_physics_body` / `_shape` / `OMI_collider`; **no joint extension, no KHR physics** (read in source) | none (read) | not found | – (UsdPhysics instead) |
| Physics | Jolt, default for new 3D projects; hinge, slider, 6-DOF joints (read); no reduced-coordinate articulations (from memory) | PhysX + ArticulationBody (reduced coordinates) (snippet) | Chaos (snippet) | PhysX 5 on the GPU, USD articulations (read) |
| Windows | Windows 10+, Vulkan / Direct3D 12, or OpenGL / D3D11 (Compatibility); editor ~200 MB (read) | editor several GB (from memory) | editor 40–60 GB+ (from memory) | NVIDIA RTX only; Isaac Sim minimum RTX 4080 / 16 GB VRAM, Windows 11 (read / snippet) |
| OPC UA | none built in; a GDExtension on open62541 (MPL-2.0, read) exists in an open industry simulator project (snippet); or C# with the OPC Foundation's .NET stack, **now MIT** (read: its `LICENSE`, "Copyright (c) 2005-2026, OPC Federation AISBL") | the .NET stack (MIT) | plug-ins (snippet) | a Python library in a Kit extension (from memory) |
| Fresing would ship | one Windows program (`.exe` + `.pck`) + the MIT text + `COPYRIGHT.txt` + open62541's MPL notice | the built player + Unity's notices; seats | the packaged app + Epic's notices; a royalty report past USD 1 M | a Kit app; every customer PC needs an RTX card |

**Recommendation: Godot 4 as Fresing's reference player.** It is the only engine with no fee, no seats and no royalty
for own use and for selling. It reads glTF natively and can open a `.glb` at runtime, so one generic program can play
any export without a build per customer. It is small, runs on Direct3D 12 / Vulkan, and Jolt is enough for kinematic
machines. **Omniverse / Isaac Sim** is the second target for a customer who already has it (it needs an RTX card and
NVIDIA's terms): it gets the USD + UsdPhysics file. Unity and Unreal can read the same `.glb` + machine file with a
small importer script, under their own licences – the customer's business, not Fresing's.

### 5. Size and speed

- **Export** (Blender's exporters, above): gantry 0.1 s, stress 6–7 s, 25k ship 13–17 s for glTF; USD is 2–3 × slower
  (15 / 45 s) but half the size.
- **Load in a WebGL engine** (three.js inside the app's bundled model-viewer 4.4.0, headless Chromium with SwiftShader
  = **software graphics**, 1280 × 720, `tasks/0679/results/fps_glb.jsonl`):

  | File | Size | Load | Frames a second (software) | Draw calls a picture |
  |---|---|---|---|---|
  | gantry | 0.2 MB | 1.7 s | 38.7 | 22 |
  | stress, instancing on / off | 18.3 / 24.4 MB | 2.5 / 2.6 s | 6.5 / 5.9 | 3,051 / 11,228 |
  | 25k ship, instancing on / off | 20.4 / 34.0 MB | 3.3 / 3.7 s | 3.0 / 2.6 | 6,659 / 23,840 |

  On software graphics the triangles cost most (instancing changes little here). On a graphics card the draw calls
  become the wall (0678: ~48,000 calls a picture for the ship's page).
- **The stand-in player** works out every node's matrix each frame in 0.2 ms (gantry), 5 ms (stress, NumPy) – an
  engine does this natively.
- **Godot's own load time and frame rate were not measured** (no Godot here).
- **What a 100k-part ship needs in the engine (expectation, not measured):**
  - merge the parts that never move into a few big meshes per material and area, with a side table from triangle to
    part id for picking;
  - keep the moving parts (a joint's members) as their own nodes;
  - Godot's automatic LOD meshes, generated on import (read: godot-docs `mesh_lod`), visibility ranges and occlusion
    culling (read: their docs pages exist; not tried).

  The merge belongs in the **player at load time**, not in the export, so the file keeps every part's id. The 100k
  ship itself was not exported (time).

### 6. The prototype (branch only: `tasks/0679/proto/`)

| File | What it does |
|---|---|
| `export_bpy.py` | The app's own STEP import, joints (0589's gantry set-up) and 3 lead motions ("Pick", "Index carousel" and the composite "Pick and index"). Then Blender's glTF and USD exporters, `machine.json`, and Blender's own part places at 12 function positions as the check |
| `machine_file.py` | Writes the machine file from the scene |
| `readback.py` | What the files hold (outside readers) |
| `player.py` | **The stand-in engine**: loads `.glb` + `machine.json` (no Blender, no app code), builds the joints, function values by the same formulas, tag values by the map, every node's world matrix, a software picture |
| `opc_play.py` | The player follows 0589's `plc_server.py` over OPC UA (asyncua). It reads only: the file has no write call. Endpoint, namespace and map come from the machine file |
| `usd_physics.py` | The USD route: the joints as UsdPhysics prismatic / revolute joints in a layer of its own over Blender's `.usdc` (articulation root, nested rigid bodies, limits, a position drive), and a reader that knows only UsdPhysics |
| `fps_glb.js` | Load time and frames a second in a WebGL engine |

**Results:**

- **The joints, from the file:** the glTF + machine file reader matched Blender's part places at 12 function positions
  within **0.0009 mm** (`player.py check`). The function values matched the app's to 1e-6.
- **The USD route:** the UsdPhysics-only reader matched within **0.0008 mm**: 4 joints found (3 prismatic, 1
  revolute).
- **Moved by a function:** "Pick and index" at 0 % and 100 % (`tasks/0679/img/function_0.png`, `function_100.png`).
- **Moved by the OPC UA test server** (both on the same machine, 20 s, a 60 Hz loop; the server samples and publishes
  every 10 ms):
  - joints in place a median **10.8 ms** after the PLC's source time stamp (p95 15.4 ms, max 19 ms; 1,190 frames,
    5,295 notifications);
  - connect 0.27 s, model load 0.09 s, 0 writes;
  - an engine draws the new pose at its next frame (+ up to 17 ms at 60 Hz);
  - pictures of two steps of the sequence: `img/opc_step2.png` (over the pick place, down), `img/opc_step5.png`
    (across, down, the carousel one pocket on).
- **What could not run:** the official Godot release – godotengine.org and Godot's GitHub releases were refused by
  this session's network (Ubuntu only offers an old Godot 3 package, not the official 4.x). The real Godot project is
  the first player task's; it needs a session whose network allows Godot's download, or a build on GitHub.

### 7. Looks and the assets rules

- **What survives Blender's plain glTF / USD export:** each material's flat base colour, metallic and roughness (the
  app's code looks are Principled BSDF trees with constants for most groups). glTF also gets clearcoat, anisotropy,
  specular and sheen extensions.
- **What is lost:** every look whose inputs are fed by nodes – patterns, grooves, finishes (0274), tool marks, cable
  stripes, decals, pictures. Measured: 1 of 12 materials plain white on the gantry (the carousel disc, "Winch drums &
  sheaves"), 3 of 58 on the stress model, 6 of 89 on the ship (also "Rubber parts", "Seals & O-rings"). No material
  had a texture. USD: 6 of 58 shaders at the default colour.
- **A game engine needs baked textures** (or its own shaders). **The app's Web 3D export already bakes** node-fed inputs
  into seamless 0.2 m tiles (task 0099). The simulator export should take its model from that path (without the
  per-joint clips), not from Blender's plain exporter. 0678's list of what that path misses (the workshop, lifting gear,
  ropes, people, props) then applies to the simulator too.
- **The rules on assets in outputs** (CLAUDE.md section 6: "A project takes its own **copy** of every pack item it uses
  … never a link to the pack", "The app must run without the pack"; and 0344's pick 9, owner 25 Nov 21:41: "assets
  inside an output (a 3D page, its model file, a Fresing Viewer file, a project sent on) may only be used as part of that
  output", the page "never carries a pack file or a pack photo at full size" – baked pictures capped at half size). For a
  game export this means: the `.glb` is such an output. It carries baked tiles, never pack files, at the capped size,
  with the licence sentence beside it. A simulator built on it may use those looks only as part of that simulator, and
  the export must look right without the pack (code looks). No money questions here.

### Choices for the owner

1. **The formats** – ★ **glTF (`.glb`) + the machine file**: every engine reads glTF; what no standard holds sits in
   the small open file. *Also:* add a USD file with UsdPhysics joints for Omniverse / Isaac Sim (proven, a small task);
   or USD only; or wait for glTF physics (still a draft).
2. **The machine file's licence** – ★ **MIT** (as `toolbox-format`), in its own public repository like
   `house-scene-format`: anyone may write a reader. *Or* CC BY 4.0 for the text + MIT for the code; or keep it closed for
   now.
3. **The reference engine** – ★ **Godot 4**: no fee, seats or royalty, own use or sold; loads `.glb` at runtime, so one
   player program for every export. *Or* Omniverse / Isaac Sim (best physics, needs RTX and NVIDIA's terms); Unity
   (articulations, seats above USD 1 M); Unreal (royalty when sold); or no own player – only the files.
4. **What the first build exports** – ★ **the model with baked looks + joints + functions + part ids + the PLC map as
   0589 has it**: everything the app already knows. *Or* also cables baked per function and the sea as a description
   (after 0680); or the model and joints only.
5. **Where the exporter lives** – ★ **in the app, as a Make output "Simulator package"** (a folder or zip: `model.glb`,
   `machine.json`, the licence sentence): the joints, functions and the bake only exist inside a project. *Or* a separate
   command-line tool that opens a saved project in a background Blender (for batch use).
6. **Repeated parts** – ★ **every part its own node** (every id kept; the ship's file 34 instead of 20 MB; the player
   merges at load). *Or* GPU instancing with an id list per instanced node (smaller, needs a Fresing-only field).

### Proposed tasks

Numbers left to the lead. All of them come after the owner's picks (and with 0680's picks for the player's operator
side).

| Title | Files owned | Waits for | Model · effort | Size | Lane |
|---|---|---|---|---|---|
| **The machine file 0.1 in its own public repository**: spec text, JSON schema, checker (`check.py`), samples from a maker, broken-copy tests, MIT, like `house-scene-format` / `toolbox-format` (a new repository: the owner creates it) | the new repository only | picks 1, 2 | Opus · Medium | M | Operator simulator |
| **Simulator package (export)**: a Make output; the model from the Web 3D bake path without clips, every part its own node with `fr_uid`, the joints' moving nodes shown, `machine.json` (joints, functions, part ids, 0589's map when there), the licence sentence; tests reading the `.glb` back the way `player.py check` does; tooltip, guide section, function entry, PC-check line, tour stop | new `blender/sim_export.py`, `blender/ops_sim_export.py`, `core/machine_file.py`, `tests/test_sim_export.py`, `docs/guide/…`, PC-check `lines/web3d.py`, a tour stop; reads `web3d*.py` (0678's fixes first) | picks 4, 5; the machine file task (copies its schema); 0678's "workshop with a door" fix | Opus · High | L | Operator simulator (touches the Web 3D lane's files only by reading) |
| **Reference player (Godot 4.8)**: one Windows program that opens a Simulator package at runtime: joints from the machine file, function sliders, OPC UA read (open62541 GDExtension or C# + the MIT .NET stack – the task decides), static parts merged at load; built on GitHub Actions; the owner tries it on his PC | a new repository (MIT) | pick 3; the machine file task; 0680's picks for its operator side; a session that can download Godot | Opus · High | L | Operator simulator |
| **USD + UsdPhysics output** (only with pick 1's "also"): the layer of `usd_physics.py` written by the app beside `model.usdc`; the fixed-up prim names; a reader test with usd-core | `blender/sim_export_usd.py`, a test | the export task | Sonnet · Medium | S | Operator simulator |
| **Machine-file extensions** (later): screens, conveyors / product flow (0592), cables baked per function, the sea and vessel motion as their description (0680) | the machine-file repository + the export | 0680; 0592's picks | Opus · Medium | M each | Operator simulator |

### For the lead

- **Running tasks' files:** none touched (0579d, 0584c, 0585f, 0621f). The export task reads `blender/web3d*.py`. It
  should come after 0678's fix "a workshop with a door cannot be exported", and not run beside a Web 3D lane task.
- **0680:** `tasks/0679/FORMAT-NOTES.md` has been on `main` since this morning. The joint and function rules are proven
  by `player.py`; speeds and accelerations are not in the app and are 0680's to define (`max_speed` / `max_accel`
  wait in the schema).
- **Network:** Godot's download (godotengine.org, Godot's GitHub releases) and every vendor's licence page were refused
  in this session. A player task needs Godot from a host this environment allows, or must build on GitHub Actions.
- **One fact differs from older notes:** the OPC Foundation's UA-.NETStandard is now MIT (its `LICENSE` read today).
  0589's report and others may say GPL-2.0 / RCL.
- **Neutral:** whether Fresing's own simulator packages or the player get a price or a licence of their own is not in
  this report.
- **Subagents:** two research agents (formats; engines and licences) wrote notes from sources. I checked their key
  "read" facts again myself: Godot 4.8's date, the .NET stack's MIT licence; the agents marked snippets as such. No
  helper agent reviewed the code: it is findings-only prototype code.
- **Runs:** none: every push is `[skip ci]` (`tasks/`-only). Leftover branch: `claude/upbeat-clarke-mpjz2f` (holds the
  prototype – delete when no longer needed).
