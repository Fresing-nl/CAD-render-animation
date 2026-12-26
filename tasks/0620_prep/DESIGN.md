# P0620 – design of 0620 "Surroundings W1c: the Workshop tab" (prep, 10 Dec 2026)

Prep session (CLAUDE.md 2, "Prep sessions"). **Draft – lead review.** Read with `BRIEF-DRAFT.md` (the brief, cut in
pieces) and `numbers.json` (what the prototype measured). The prototype is on the branch **`prep/0620-workshop-tab`**
(never merged): it is `main` + 0618's branch (`claude/admiring-mendel-ni364e`) + 0619's branch
(`claude/upbeat-tesla-q359a8`) merged, plus four prototype files (§9). Neither 0618 nor 0619 was on `main` when this was
written (0618's hand-over note `tasks/0618/WORKSHOP-API.md` is); **0620 starts when both are merged.**

Measured on the web machine (4 cores, no graphics card), Blender 5.2.3 as a Python module, Cycles on the processor.
Nothing was measured on the owner's PC.

## 1. What 0620 adds, in one paragraph

The Workshop tab below 0619's step "1 Floor plan": draw walls over the plan with snaps (or take them from a DXF layer,
or start from a rectangle on the Simple page), the rooms they close with their settings (eaves, roof, roof lights,
floor, columns, lamps), still doors and windows clicked onto a wall, single columns, **Place the machine** (the
model's root only), Detail Shell / Full, and the building standing in the scene as app-made objects that are **rebuilt
in place** – only the parts a change touches. The project stores the workshop's settings (0618's dict) and nothing
else. 0622 (doors that open), 0623 (cranes on a runway), 0621 (looks), 0624, 0625, 0630 and the generator (0635) plug
into it (§7).

## 2. Files

| File | New / shared | What |
| --- | --- | --- |
| `blender/maker_workshop.py` | new (prototype ✓) | the workshop in the scene: stored settings ↔ objects, rebuild in place, materials by kind, lamps, the hooks, Place the machine |
| `core/workshop_draw.py` | new (prototype ✓) | the Draw walls tool's rules without Blender: a chain of snapped clicks → walls (side, T-joints, close), `pick` |
| `blender/ops_maker_workshop.py` | new | the view tools (modals on 0619's `ops_maker_plan._ViewTool`): Draw walls, Pick / drag a corner, Add opening, Add column, Place the machine; the page's buttons (Walls from layer, Make rectangle, Rebuild all, Remove) |
| `blender/maker_workshop_draw.py` | new | the view's drawing while a tool runs (POST_VIEW: the chain, corners, the picked item); the help line stays 0619's `maker_window.say` |
| `blender/ui_maker.py` | 0619's, **edit** | the Workshop steps 2–7 and the Simple page replace today's greyed "2 Walls, rooms, doors" box (`draw_window`) |
| `blender/props.py` | shared, **add a block** | on `FRMaker`: `workshop`, `detail`, `collection`, `pick`, `side`, `thickness`, `opening_kind` + the get / set fields of the picked item (§3) |
| `tests/data/compat/fields.json` | shared | the new fields recorded and marked (§3) |
| `core/compat.py` `FAMILY_DATA` / `COMPAT_SETS` | shared, add | "workshop" stores choices → in the test project's sets |
| `blender/travel_check.py`, `core/travel_check.py` | shared, add | only if the owner says yes to Q1 |
| `tour.py`, `pccheck/checks.py` (+ `heavy.py`), `core/functions.py`, `docs/USER-GUIDE.md`, `__init__.py` | appended | §8 |

**Not touched:** `core/workshop.py`, `core/workshop_trace.py` (0618 – call only; a missing call goes in the report as
a 0618 follow-up, or a small additive function at the end with its test), `blender/surroundings.py`, `world.py`
(0554 / 0555 / 0570 / 0637), `core/dxf_read.py`, `core/plan.py`, `blender/maker_plan.py` (0619 – call
`floor_lines`, `snap`, `placement`, `has_plan`), `blender/workshop_crane.py` (0617).

## 3. Saved data (CLAUDE.md 6: choices only, everything else rebuilt)

**One JSON text** `FRMaker.workshop` = `json.dumps(core.workshop.to_data(ws), sort_keys=True)` – the ONLY saved
workshop data. Why one text and not a tree of property groups:
- 0618's dict is already the one description a project, a preset (0625), a saved workshop and a generated one (0635)
  hold; a second description in property groups would have to be kept equal to it for ever.
- It carries its own `format` number and `from_data` refuses a newer one in words; unknown keys are kept (`more`), so
  0622 / 0623 / 0624 add keys without a change here.
- No enum numbers or defaults to freeze in `fields.json` beyond a handful of plain fields.
- A text property on the scene is part of the undo memory: Ctrl+Z brings the settings and the meshes back together
  (the meshes are in the memfile too). The cache (`maker_workshop.get`) is keyed by the text, so it follows an undo.
- Measured: the example's two rooms = 3,573 bytes; writing the text costs nothing on a 25,000-object scene (no
  `update=`, nothing is re-evaluated: `numbers.json` `big_scene_25k.text_write_and_update_s` = 0.000).

| Field | Kind (`fields.json`) | Note |
| --- | --- | --- |
| `FRMaker.workshop` | choice | the JSON text above |
| `FRMaker.detail` | choice | SHELL / FULL (`core` "simple" / "full"); default FULL |
| `FRMaker.side`, `thickness`, `opening_kind` | choice | the Draw walls / Add opening tools' last settings (outer wall 0.30, inner 0.20 – study 2.2) |
| `FRMaker.collection` | derived | the workshop's own collection (pointer) |
| `FRMaker.pick` | derived | "room r1" / "wall w3" / "opening o2" / "corner n4" / "" – what the page shows the settings of |
| get / set fields of the picked item (`room_eaves`, `room_roof`, `room_pitch` …, `wall_thickness` …, `opening_at` …) | derived | **no storage, no `update=`**: `get` reads the cached workshop, `set` writes a changed copy and rebuilds (`maker_workshop.set_room` etc.). 0498: a Scene property with `update=` re-evaluates the whole scene at every set (~150 ms at 25k objects); get / set costs nothing |
| keys `fr_ws_part`, `fr_ws_lamp` (objects), `fr_ws_kind` (materials) | derived | tags on app-made things |

**Risk R1 (prove in the real app):** a change through a get / set field of a Scene property group should push the
UI's own undo step (it does for stored fields); if it does not, the page's fields call `ops_panels.undo_step` after
the set. The prototype tested the set in the module only (`tests/test_maker_workshop_proto.py::test_a_room_setting_by_get_set`).

Before the baseline (CLAUDE.md 6) nothing else; once the baseline is set, a new `core.workshop.FORMAT` needs a chain
step that upgrades the JSON (from_data can do it in one place).

## 4. The objects and rebuild in place

- **Collection** "FR workshop" (its pointer in `FRMaker.collection`), linked to the scene. **One object per part** of
  `core.workshop.parts` ("FR ws wall w1" …, tag `fr_ws_part` = the part name); the workshop's objects are found through
  that collection only (`maker_workshop.objects`) – never a walk over `scene.objects` (0468).
- **Meshes** written with `foreach_set` from `Part.arrays()` (`co`, `vertex_index` = 0…n−1, `loop_start`, one UV layer
  "metres", `material_index`). Faces do not share points (0618), so flat shading is right without custom normals.
- **Material slots are the expensive part.** Measured with 25,000 other objects (`numbers.json`, scratch runs in the
  report): rewriting a mesh's geometry + one update 0.20–0.25 s; **changing its material slots 1.4–1.6 s** (Blender
  rebuilds its relations; `materials.clear()` + `append`, or a new mesh swapped in). So:
  1. every workshop mesh gets **one slot per surface kind's default material from the start** (`W.KIND_IDS`, 22) + the
     choices it uses; a change that only moves faces between kinds renumbers `material_index`, never the slots;
  2. the slots are rewritten only when a **new material choice** appears (a user picked another cladding – a click,
     not a drag);
  3. the same materials in another order are a renumbering (the prototype's first version rewrote slots on every
     eaves change: 1.5 s; after this rule 0.21–0.27 s).
- **New / removed objects** cost the same relations rebuild (0498: ~1.7 s at 25k, ~7–8 s at 100k). They come only when
  parts appear or go (a room added, Detail Shell ↔ Full, a roof kind with / without trim) – a click, never a drag.
- **Lamps:** ONE object "FR ws lamps" = a mesh of points (one per lamp, from `lamp_points`) with a Geometry Nodes
  modifier that instances the collection "FR ws lamp light" (one point light, not in the scene) on every point – a
  change of the lamp count is geometry, not objects. Measured: 24 light instances in the depsgraph; Cycles 64 × 48 px,
  8 samples, the camera inside the hall looking at the floor: mean brightness **0.82 with the lamps, 0.18 without**.
  Object Info of a light gives no instance – it must be **Collection Info**. EEVEE not tried (no GL here): the build's
  real-app test must render it once with EEVEE on GitHub's machine if it can, else the owner checks on his PC.
  Power, colour and spot shape are 0621's ("lamps" look) – 0620 puts a first guess (400 W point).
- **Materials until 0621:** one plain material per kind (`W.KIND_COLOUR`), named "FR ws <kind>", tagged `fr_ws_kind`,
  glass and roof light 30 % alpha, the lamp glow emitting. `LOOKS` hook (§7) lets 0621 answer first.
- **What is measured** (`numbers.json`; the example = 0618's two-room workshop, 39 parts, 3,074 triangles):

| Change | Parts remade | Geometry + meshes | With one update, 25,000 other objects |
| --- | --- | --- | --- |
| Build the example from its settings | 39 | 0.016 s (0.004 geometry + 0.012 meshes) | – |
| Move one corner 1.5 m (both rooms change) | 27 | 0.013 s | **0.25–0.29 s** |
| A room's eaves (get / set field) | 30 | 0.010 s | **0.21–0.27 s** (1.3–1.6 s before the slot rule) |
| Add a door | 3 | 0.003 s | – |
| A 120 × 40 m hall, 14 m eaves, Full / Shell | 13 / 6 | 0.019 / 0.004 s | – |
| Walls from the example's own plan lines (A-WALL) | 7 walls, 7 openings, 2 rooms | 0.010 s | – |
| Walls from 0619's made-up test hall (A-WALL) | 4 walls, 1 room, 0 openings (its door is on A-DOOR only) | 0.0006 s | – |
| A rebuild in place = a fresh build of the same settings | every part, vertex for vertex | test ✓ | – |
| Project file with the example | +3.6 kB of settings; 159 kB the whole file | – | – |

- **Dragging a corner on a big model:** 0.25 s per update at 25k objects is ~4 frames a second. Rule for the build:
  live rebuild while dragging when the scene is small (< ~5,000 objects, `panel_cache` count), else the drag draws the
  walls' outlines (POST_VIEW, from `lines_of` / `layout`) and rebuilds once at release. Measure on the Stress model.

## 5. The tools in the maker's view

All are modals on 0619's `ops_maker_plan._ViewTool` (`floor_at` gives the floor point and **metres per pixel**, so a
snap radius of 12 px is `12 * px_m`), work only in the maker window's view, pass navigation through, Esc / right click
stop, and say what to do on the help line (`maker_window.say`). **Undo (CLAUDE.md 8, task 0565):** a modal that changes
the project on its own clicks pushes an undo step **after every finished change** (`ops_panels.undo_step`) and has
**no `UNDO` flag** of its own; while a chain is half drawn Ctrl+Z is swallowed (Backspace steps back), when nothing is
pending it passes through and the tool re-reads the workshop.

| Tool | Clicks | Change | Rebuild |
| --- | --- | --- | --- |
| **Draw walls** | corners, snapped (`workshop_trace.Snapper` over `maker_plan.floor_lines` + the workshop's own corners / walls; right angles to x / y / the last wall); a click on the first point closes; a click on a corner / a wall of the workshop ends the chain; Enter ends; Backspace = last point back | `core.workshop_draw.Chain.finish`: the clicked line turned into the centre line by **side** (inside / centre / outside face, `centre_points`), ends on a corner join it, ends on a wall split it (T-joint), `sync_rooms` once | `changes(node=…, was=)` over the corners touched; new parts made |
| **Pick** (the default when no tool runs) | a click picks a corner / opening / wall / room (`workshop_draw.pick`, nearest within the radius, a room by the point inside) → `FRMaker.pick` → the page shows its settings | – | – |
| **Drag a corner** | press on a picked corner, drag, release; Ctrl = no snaps | `move_node` | `changes(node=, was=)` (live or at release, §4) |
| **Add opening** | the kind from the page (door, double, roller, sectional, gate, window); a click on a wall; its middle snaps to 0.1 m and to the wall's middle; the size from `OPENINGS` | `add_opening`; `check` refuses overlap / off-wall in words on the help line (red) | `changes(opening=)` = its wall + its two parts |
| **Add column** | a click; snaps to a room's grid | `ws.columns.append` | "columns" |
| **Place the machine** | the model follows the mouse, a click puts it down; R or the wheel with Ctrl turns it 15° | the **model's root(s)** only (`panel_cache.model_roots`, `matrix_world`) – parts never touched (0468); a root is never a free move, so Build keeps it (CLAUDE.md 8) | none |

**Operator ids** (fixed here so 0620b's tools and 0620c's page agree): `fresing.ws_draw` (Draw walls),
`fresing.ws_pick` (the picking modal), `fresing.ws_corner` (drag a corner), `fresing.ws_opening` (Add opening, its kind
from `FRMaker.opening_kind`), `fresing.ws_column`, `fresing.ws_machine` (Place the machine), `fresing.ws_from_layer`
(walls), `fresing.ws_doors_from_layer`, `fresing.ws_make` (the Simple page's Make the workshop), `fresing.ws_rebuild`
(Rebuild all), `fresing.ws_remove` (Remove the workshop), `fresing.ws_remove_item` (the picked wall / opening /
column / corner). None of them is in `lock.ALLOWED` (the Client view does not edit workshops).

**Walls from a layer** (a button, DXF only): `walls_from_layer(floor_lines, layer)` → `Traced.words()` on the page →
**Use these walls** replaces the workshop (asks first when it has walls) or **Add them** merges. Measured above.

**The plan must not move under the walls:** once walls exist, Move / Turn / Set the scale of the plan ask "Move the
walls with the plan?" (yes = the same transform on the nodes) – or 0620 keeps the walls where they are and says so.
Q-free default: move them with it (the walls were drawn on the plan).

## 6. The page (ui_maker.py, Workshop tab)

0619's rules hold: the window fits 1080p (1440 × 860 at scale 1, page 380 px), steps fold, lengths through
`core/units.py`, one blue button per section (CLAUDE.md 6 UI rules), the panel stays still (a problem line is always
drawn: "No problems" or the first problem + "and 2 more").

**Simple** (study 2.10): Start from ▾ *My plan* (Draw walls / Walls from layer) · *A rectangle* (width, depth, eaves,
roof ▾ Flat / Pitched / Mono, pitch – `core.workshop.rectangle`, which furnishes columns and lamps by size) · *Preset*
(greyed: "comes with a later update", 0625) → **Make the workshop** (blue); How many doors (roller doors on the long
wall, spaced evenly; one personnel door beside the first); Crane ☐ (greyed until 0623); Detail Shell / Full; Place the
machine.

**More**: 1 Floor plan (0619) · **2 Walls** (Draw walls [blue], Walls from layer ▾, thickness, side, the picked wall's
thickness / height / plinth / curve, the problems line) · **3 Rooms** (a list of rooms; the picked room's name, eaves,
roof ▾, pitch, ridge ▾ long / short, roof lights + width, parapet, overhang, floor ▾, columns ▾ + bay / across /
section, lamps ▾ + spacing / drop) · **4 Doors and windows** (kind ▾, Add …, the picked opening's place from its
corner, width, height, sill, open (still), flip) · **5 Columns** (Add column, the picked one's section / height / turn)
· **6 The machine** (Place the machine, turn) · **7 Building** (Detail, Rebuild all, Remove the workshop). Material
choices per wall / roof / floor appear when 0621 gives lists (`LOOK_CHOICES` hook, §7); until then they are hidden.

## 7. What later tasks plug into (the contract)

| Task | Hook in `maker_workshop.py` | What it gets |
| --- | --- | --- |
| **0621** looks | `LOOKS.append(fn(kind, choice) -> Material | None)`; `LOOK_CHOICES[kind] = [(id, words), …]` for the page's choice fields | the kind and the user's choice per face; UVs in metres (0618). No geometry change |
| **0622** doors that open | `LEAF_HOOKS.append(h)` with `h.claims(ws, opening) -> bool`, `h.make(scene, ws, oid, coll)`, `h.update(scene, ws, oid)` (the opening moved / resized: keep the model and its joint, move it), `h.remove(scene, oid)` | the claimed opening's still leaf part is never built (`_claimed`); `opening_spec(ws, oid)` (centre, along, inner, hinges); the frame stays 0620's part. The door model is an app-made model with a joint – a rebuild must **never** remake it (its joint value, keys and lead-motion rows would go) |
| **0623** cranes on a runway | `AFTER.append(fn(scene, ws, names))` after every build / rebuild | the part names that changed; `column_points(ws, room)`, `layout(ws)`; its cranes in the dict's `cranes` list. Same rule: a crane model is moved, not remade |
| **0624** mezzanine, trusses, markings | more modal tools on the same base; its parts come from the core as new part names | nothing new here – `changes()` must name its parts (0618 / 0624) |
| **0625** presets, Add model from project | `maker_workshop.new_from(scene, ws)`; `get`, `to_data` | a workshop = the JSON text; "Add model from project" copies that text (+ the plan) – no objects travel |
| **0630** buildings outdoors | Q3: one workshop per project now; 0630 may need several (a list of these texts, one collection each) – keep the functions taking the scene's one workshop but never hard-code the collection name outside `collection()` | |
| **0635** generator | writes the dict → `new_from` | |

## 8. Visible bits (CLAUDE.md 6)

- **Function entries** (`core/functions.py`): `scene.maker_walls` (Draw walls, Walls from layer), `scene.maker_rooms`
  (rooms' settings, roofs, columns, lamps), `scene.maker_openings` (still doors / windows), `scene.maker_machine`
  (Place the machine), each `panel="TOPBAR_MT_fresing"`, `button="fresing.maker"` like 0619's `scene.maker_plan`, a
  guide anchor each.
- **Tour stop** in 0619's set "maker" (test mill + the made-up hall): `maker_workshop` – walls from layer A-WALL (4
  walls, 1 room 40.0 × 22.0 m on the centre lines), a roller door at the A-DOOR line (6–11 m from the corner) added by
  `add_opening`, pitched roof 7 m, lamps; the machine placed in the room's middle; `check`: 1 room, 4 walls, 1
  opening, the root inside the room, no stopping problem. Shot from outside with a cut-away? (the roof hides the mill –
  a second shot from inside). Every tour animation gives 0 clashes: confirm the workshop's objects are not model parts
  for the clash check (they carry no model marks – check `clash` reads only model parts) – see Q5.
- **PC check** `maker.workshop` (Full): build the tour's workshop, time the build and one corner move
  (`ctx.metric`), a picture outside and inside (Cycles, small). **Heavy** `heavy.maker_workshop`: the corner move and a
  room setting with the Heavy machine loaded (the 25k floor above) – `expected` ~0.3 s at 25k on the web machine.
- **Guide**: "Surroundings maker > Workshop" sections with pictures of the window at 1920 × 1080 (`guide_screens.py`
  with `FRESING_WORKSPACE_START="All functions"`).
- **Search words** (`docs/SEARCH-WORDS.md`): hall, shed, building, walls, roof, doors – they are not all in titles.

## 9. The prototype (branch `prep/0620-workshop-tab`)

| File | What it proves | Take for the build |
| --- | --- | --- |
| `fresing_render/blender/maker_workshop.py` | settings ↔ objects, `write_mesh` with stable slots, rebuild in place, lamps as one instancer, `move_corner` / `set_room` / `add_opening` / `new_from`, `place_machine`, the hook lists | yes – rename nothing; finish `remove` / errors / `problems` |
| `fresing_render/core/workshop_draw.py` | the chain: snap, close, end on a corner / wall, side, back, finish (T-joints), `pick` | yes |
| `fresing_render/blender/props.py` (block on `FRMaker`) | the JSON text, detail, collection, pick, one get / set field (`room_eaves`) | the pattern; add the rest (§3) |
| `tests/test_maker_workshop_proto.py` (9, bpy) / `tests/test_workshop_draw_proto.py` (7, pure) | the numbers in `numbers.json` | rename, keep every check |

Not in the prototype: the modal operators, the view drawing, the page, the real-app test. Pictures:
`proto_outside.png` (the example from outside, 960 × 540, 16 samples, plain colours – 5.4 s on 4 cores).

## 10. Risks

- **R1** undo of a get / set field (§3) – a real-app test: set eaves, Ctrl+Z, the meshes and the text both back.
- **R2** undo while a modal runs and the 0565 rule (§5) – a real-app test: draw two chains, Ctrl+Z twice, Ctrl+Shift+Z.
- **R3** EEVEE with instanced lights (§4) – not tried here.
- **R4** the walls and the plan going apart when the plan is moved after drawing (§5).
- **R5** 0618's `changes()` must stay "never too small" for every new key 0622–0624 add; the prototype's test "rebuild
  = fresh build" (vertex for vertex, slot for slot) is the guard – keep it and run it on every change kind.
- **R6** the drag on a big model (§4) – the Stress model with a workshop: one corner drag, frames a second.

## 11. Questions for the owner (★ = the default the draft brief uses)

- **Q1 The travel check:** the plan is listed before a project copy or a 3D page leaves the PC (0619). Is the
  **workshop built from it** the company's too? ★ *List it too, default "keep"* (it is a building, not the drawing) ·
  list it with default "leave out" · not listed.
- **Q2 The one-click hall background** (5 Scene & Render > Background, today's four halls): when a workshop is made,
  ★ *switch the one-click hall off and say so in one line* · keep both (they overlap) · ask each time.
- **Q3 One workshop per project** for now ★ · several from the start (a list; the outdoor buildings of 0630 will need
  several – they can add it then).
- **Q4 Place the machine** with several models in the project: ★ *all models move together* · the picked one only.
- **Q5 The clash check and the walls:** ★ *the workshop stays out of the clash check* (it is scenery) · check the
  machine and its motion against the walls, columns and doors (useful in a tight workshop, costs time).
- **Q6 Doors drawn on their own layer** (a door line across the wall with no gap in the wall's lines, as 0619's test
  hall and many company drawings have): ★ *0620 also reads openings from a second layer* ("Doors from layer ▾ A-DOOR":
  a line across or along a wall → an opening of its length) · by hand only.
