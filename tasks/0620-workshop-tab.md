# 0620a–e – Surroundings W1c: the Workshop tab (five pieces)

**Started by:** lead, 11 Dec 2026 (study 0571 picks; prep P0620 `tasks/0620_prep/` – DESIGN, numbers, prototype on
`prep/0620-workshop-tab`) · **Pieces and models:** each piece's header below. **0618 (0.2.457) and 0619 (0.2.458) are
merged:** 0620a can start; 0620b, c, d after 0620a; 0620e after b, c, d.

## Lead's review (11 Dec) – read first

**Owner's answers (11 Dec 17:23):** "Continue" to the ★ defaults of DESIGN §11 – taken as his answers:
Q1 the workshop built from the plan is listed in the travel check, default *keep* · Q2 making a workshop switches the
one-click hall background off and says so in one line · Q3 one workshop per project for now · Q4 *Place the machine*
moves all models together · Q5 the workshop stays out of the clash check · Q6 0620 also reads openings from a door
layer ("Doors from layer ▾"). If he changes one, the lead adds it here before the piece it touches starts.
- **Wave 0 today:** 0585c / e and **0585d3 are merged** – the tour stop goes in its own `tour_sets/<set>.py`, classes by
  a `CLASSES` tuple (`blender/registry.py`), never `__init__.py`'s list. **0585d1 / d2 are not merged yet**, so the PC
  check and the function list are still one file each: 0620e does them all, as the draft says (if d1 / d2 merged
  first, follow their paste line).
- **0621's looks (prep P0621, lead's L2):** 0620a calls `maker_looks.apply` where a part becomes an object (slots from
  `Part.arrays()["slots"]`, `material_index` after the slots) **if 0621 has merged by then; otherwise a plain stand-in
  material per surface kind and a single function `_look_for(kind, choice)` that 0621 will replace**; 0620c leaves room
  for the look rows (0621 DESIGN §3.6).
- 0617 (overhead crane, `claude/cool-knuth-6t3dw7`) and 0637 (halls) wait for the owner's picture OK; whoever merges
  second merges `main` first. 0627 (terrain) runs beside – different tab, different files.

**Starts when** 0618 (`claude/admiring-mendel-ni364e`) and 0619 (`claude/upbeat-tesla-q359a8`) are both on `main`.
**Order** (0585 rules): **0620a** first and alone → **0620b ∥ 0620c ∥ 0620d** (one layer, three start sentences
together) → **0620e**. Each piece takes from the prep branch `prep/0620-workshop-tab` what it names
(`git show prep/0620-workshop-tab:<file>`); **never merge that branch** (it carries 0618's and 0619's unmerged work).
If Wave 0's area registries (0585c–e) are in by then, 0620b–d each carry their own function entry / guide section /
tour stop / PC-check line and 0620e shrinks to the real-app test + pictures; otherwise 0620e does them all.

```
0620a (API) ──► 0620b tools ∥ 0620c page ∥ 0620d machine + Simple ──► 0620e tour · PC check · guide · real-app test
```

---

## 0620a – Workshop tab P0: the workshop in the scene (settings ↔ objects, rebuild in place, hooks)

**Who:** worker · **Status:** done (11 Dec) · **Branch:** `claude/happy-maxwell-m08y65`
**Model:** Opus · effort High · **Area:** new `blender/maker_workshop.py`, new `core/workshop_draw.py`, `props.py`
(one block on `FRMaker`), `fresing_render/__init__.py` (registration), `tests/data/compat/fields.json`,
`core/compat.py` (`FAMILY_DATA` / `COMPAT_SETS`: "workshop"), new `tests/test_maker_workshop.py`,
`tests/test_workshop_draw.py`. **Not:** `core/workshop.py` / `workshop_trace.py` (0618 – call only), `maker_plan.py`
(0619), any button or page.

### Goal
The calls every other piece uses: the workshop's settings stored in the project as one text, the building standing in
the scene as app-made objects, rebuilt in place, fast on a big model – no buttons yet.

### Background
- DESIGN.md §3 (saved data), §4 (objects, the measured slot rule), §7 (the hooks) are the contract.
- Take from the prep branch: `fresing_render/blender/maker_workshop.py`, `fresing_render/core/workshop_draw.py`, the
  `FRMaker` block of `props.py` (the get / set pattern of `room_eaves`), `tests/test_maker_workshop_proto.py` and
  `tests/test_workshop_draw_proto.py` (rename, keep every check). Numbers: `tasks/0620_prep/numbers.json`.
- Big-model rules (0468 / 0498, CLAUDE.md 8): never walk `scene.objects`; no `update=` on these fields (get / set);
  material slots never rewritten on a geometry change; new objects only when parts appear / go.

### Do
1. `FRMaker`: `workshop` (JSON), `detail` (SHELL / FULL, enum numbers fixed), `collection`, `pick`, `side`,
   `thickness`, `opening_kind`, and the get / set fields of the picked room / wall / opening / column (DESIGN §6's
   lists); `compat_fields.py --record` + mark the kinds (§3).
2. `maker_workshop.py` finished: `get` / `put` / `copy`, `build`, `rebuild(names, was_names)`, `remove`, the change
   calls (`move_corner`, `set_room`, `set_wall`, `set_opening`, `add_opening`, `remove_*`, `add_column`, `new_from`,
   `from_layer`), `problems(scene)` = `check` sentences through `core/units.show`, the lamps instancer, `place_machine`,
   the hooks `LOOKS`, `LOOK_CHOICES`, `LEAF_HOOKS` (claims / make / update / remove), `AFTER`. A load handler that drops
   the cache; nothing rebuilt at load (the meshes are saved).
3. `core/workshop_draw.py` finished: `Chain` (snaps, close, end on a corner / wall, side, back, finish), `pick`;
   **openings from a door layer** (Q6 ★): a door line across or along a wall → an opening of its length.
4. Tests: the prototype's 16, plus rebuild = fresh build for **every** change kind (corner, wall, room, opening,
   column, detail), undo of a change in the module (two steps back), save / reopen / a project copy keep the text and
   the objects, a newer `format` refused in words, Detail Shell ↔ Full; measure a corner move and a room setting with
   25,000 objects (≤ 0.35 s on the web machine with one update) and on the Stress model.

### Done when
- [x] DESIGN §3–§4 in code; `fields.json` marked; tests green locally and on GitHub; merged (`--claim --no-version` if
      nothing visible)

### Report (0620a, 11 Dec 2026)
Branch `claude/happy-maxwell-m08y65` (the session's branch rule; the brief named `task/0620a-workshop-scene`).
**What changed**
- `blender/maker_workshop.py` (new): the settings are ONE JSON text `FRMaker.workshop` (sorted keys, compact) +
  `detail`; read once per text (`_CACHE`, so it follows an undo; dropped at load). Unreadable / newer text → `get`
  returns None and `error()` says why in words; `put` refuses nothing it can write. One object per part in the
  collection "FR workshop" (`fr_ws_part`, `fr_ws_kind`), rebuilt in place from `W.changes` + parts that appear; gone
  parts dropped. Every mesh has a slot for each of the 22 surface kinds from the start (a geometry change only renumbers
  `material_index`). Lamps = one point cloud + Geometry Nodes instancing the light collection "FR ws lamp light".
  Change calls `move_corner`, `set_room`, `set_wall`, `set_opening`, `add_opening`, `remove_opening`, `add_column`,
  `set_column`, `remove_column`, `remove_wall`, `remove_corner`, `apply_chain`, `new_from`, `set_detail`,
  `from_layer` (replace or merge), `doors_from_layer`, `place_machine` (roots through `panel_cache.model_roots`),
  `remove`; `problems` / `problem_line` through `units.show`. Hooks `LOOKS` / `LOOK_CHOICES` (stand-in looks through ONE
  `_look_for(kind, choice)` until 0621), `LEAF_HOOKS` (claims / make / update / remove), `AFTER`.
- `core/workshop_draw.py` (new): `Chain`, `pick` from the prototype; **doors from a layer** (Q6 ★): a line along a wall
  (≤ 15°, ≤ 0.30 m off) gives an opening over its span (touching / overlapping spans join); a line across a wall with one
  end on it is a leaf – its length is the width, placed beside the hinge on the swing's side; kind by width (≤ 1.3 door,
  ≤ 2.6 double, else roller). `Doors.apply` refuses (in words) a door that does not fit or that brings a new problem.
- `props.py`: the `FRMaker` block – `workshop`, `detail` (SHELL 0 / FULL 1), `collection`, `pick`, `side`, `thickness`,
  `opening_kind` and the picked room / wall / opening / column / corner fields, all get / set (no `update=`); "by size"
  as ENUM_FLAG fields. `__init__.py`: `maker_workshop.register()`. `fields.json`: the five choices marked choice, every
  picked-item field and the keys `fr_ws_kind` / `fr_ws_lamp` / `fr_ws_part` derived.
- **Not changed, on purpose:** `core/compat.py`. There is no family "workshop" (the maker's functions are family
  "scene", which already stores data and is covered; a new family name fails `family_problems`), and the tour set
  "maker" has no workshop until 0620e – so 0620e adds "maker" to `COMPAT_SETS` when its stop builds one.
**Tests** – `tests/test_workshop_draw.py` 12 (the prototype's 7 + doors along / across / mirrored / two leaves / refused
/ none), `tests/test_maker_workshop.py` 27 (rebuild = fresh build for every change kind incl. Shell ↔ Full and a drawn
chain, slots kept, hooks, picked fields, refusals, undo two steps, save / reopen / copy, newer format and garbage text,
from layers + merge, place machine, lamps light the hall in Cycles: 0.05 → 0.78 mean, 25k objects).
`test_compat_fields.py` 17 green; tooltip check strict OK.
**Measured (4-core web machine, bpy module)**
- 25,000 objects, one update: corner move 0.21–0.22 s, room eaves 0.22–0.24 s (target ≤ 0.35 s); writing the text 0.0 s.
- Stress model (11,557 objects after a Draft import), 60 × 40 m hall: corner move 0.16–0.25 s, room eaves 0.16–0.17 s,
  Shell → Full 1.4–1.8 s (Full adds objects and the lamps: a relations change, CLAUDE.md 8).
- The example: 39 parts, 3,122 triangles, 20 lamps, built in 0.034 s; a corner move rebuilds 27 parts in 0.012 s.
  The text 3.6 kB; the project 163 kB.
**Runs** – 2: one `[full run]` (green, 33.6 min) and the catch-up after the claim (one real-app piece, the independent lesson test, red on the runner – 38/38 locally on the merged code, green when that job was re-run); then two merges of task-file-only commits of `main` (no run).
**Open** – R1 (Ctrl+Z of a get / set field from the UI) belongs to 0620b / 0620c's real-app tests; EEVEE with the
instanced lights (R3) not tried (no GL here); `fields.json`'s "files" lists of older entries drift (0585d3 moved the
tour stops) – left as they were to avoid merge conflicts; a later `--record` sets them.

---

## 0620b – Workshop tab P1: the tools in the maker's view

**Model:** Opus · effort High · **Branch:** `task/0620b-workshop-tools` · **Needs:** 0620a on `main`
**Area:** new `blender/ops_maker_workshop.py` (the modals + the page's buttons), new `blender/maker_workshop_draw.py`
(POST_VIEW drawing), new `tools/ui_test_maker_workshop.py` (its first steps); `__init__.py` (registration).
**Not:** `ui_maker.py` (0620c), `maker_window.py` / `ops_maker_plan.py` (0619 – subclass `_ViewTool`, call
`floor_at`, `say`).

### Do
1. Draw walls, Pick, Drag a corner, Add opening, Add column (DESIGN §5's table): help line words, snaps in pixels →
   metres from `floor_at`, Esc / right click, navigation passes.
2. **Undo** (CLAUDE.md 8, 0565): an undo step after every finished change (`ops_panels.undo_step`), no `UNDO` flag;
   Ctrl+Z swallowed while a chain is pending, passed when idle. Real-app test: draw two chains, Ctrl+Z ×2, redo.
3. The drag on a big model (DESIGN §4): live under ~5,000 objects, outlines + one rebuild at release above; measure on
   the Stress model with a workshop (frames a second while dragging).
4. Walls from layer / Doors from layer buttons (replace or add, asked when walls exist); the plan's Move / Turn /
   Scale move the walls with it (R4).

### Done when
- [x] every tool works in the real app (`ui_test_maker_workshop.py` on GitHub: draw the test hall's walls by clicks,
      a T-wall, a door, drag a corner, undo / redo); tests green; merged

### Report (0620b, 11 Dec 2026)
Branch `claude/blissful-carson-wkseka` (the session's branch rule; the brief named `task/0620b-workshop-tools`).
**What changed**
- `blender/ops_maker_workshop.py` (new): `_WsTool(_ViewTool)` + the five view tools of DESIGN §5 – `fresing.ws_draw`
  (a chain on a copy; Enter ends, Backspace back, Ctrl no catching, Esc drops the chain first, then stops; Ctrl+Z is
  swallowed while clicks are pending and passed when idle), `ws_pick` (click picks, press + drag moves a corner, Delete /
  X removes the picked item), `ws_corner`, `ws_opening` (the nearest straight wall, the middle on whole 0.1 m or the
  wall's middle, kept clear of end walls, its height kept under the eaves; a refusal in words at the click), `ws_column`;
  page buttons `ws_from_layer` (layer list from the plan's shown layers; replace or add – asked in a small menu when
  walls exist), `ws_doors_from_layer`, `ws_rebuild`, `ws_remove`, `ws_remove_item`. Every finished change of a modal
  pushes its own undo step (`ops_panels.undo_step`), no `UNDO` flag on the modals. Registered by `CLASSES` (no
  `__init__.py` edit). None in the Client view's list.
- **The drag** (`_Drag`): live rebuild under `LIVE_LIMIT` = 5,000 objects; above it only outlines are drawn and the walls
  are made once at the release (Esc puts the corner back).
- `blender/maker_workshop_draw.py` (new): ONE POST_VIEW handler, added while a tool runs (`hold` / `release`): the
  pending chain, the thickness band, the drag's outlines, the opening's place, the plan preview, the picked item.
- `core/workshop_draw.py` (0620a's, added to): `outlines`, `CornerDrag`, `OpeningPlace` / `opening_place` / `refusal`,
  `move_with`, `NO_SNAP`; `Chain.hover` turns a point the plan catches (end, crossing, line …) on a workshop wall's face
  or near a corner into that wall / corner – without it the test's T-wall caught on the plan's grid crossing at the
  wall's inside face and never ended on the wall (found by the real-app test).
- **R4 – the walls follow the plan:** `blender/maker_plan.py` (0619's, added to – `MOVED` / `PREVIEW` hook lists):
  Move / Turn / Scale by the plan's own tools call `MOVED(scene, was, now)` and `maker_workshop.follow_plan` moves every
  corner, column and opening by the same map (openings keep their share of a scaled wall); while the plan is dragged the
  walls' outlines move with it (`PREVIEW`). Loading another plan moves nothing.
**Tests** – `tests/test_workshop_tools.py` 18 (pure: outlines, corner drag snaps, openings placed / refused, move_with,
the T-wall chain on a plan crossing); `tests/test_ops_maker_workshop.py` 13 (bpy: drag live / Esc / no change / big file,
pick, walls follow the plan moved / turned / scaled, a new plan moves nothing, the preview, from layer replace / add +
doors, rebuild / remove item / remove, tools need the maker window, ids and no UNDO flag); `test_maker_workshop.py`,
`test_maker_plan.py`, `test_client_view_frozen.py`, `test_form_window.py`, `test_registration_0585e.py` green; tooltip
check strict OK. **Real app** `tools/ui_test_maker_workshop.py` (META `maker_workshop`, 18 checks), 18/18 on the web
machine: the test hall's 40 x 22 m by clicks (a corner caught 4 px off), a T-wall clicked wall to wall (2 rooms), Ctrl+Z
×2 while Draw walls runs (one chain a step), Ctrl+Shift+Z ×2, Esc, a roller door, pick + drag a corner + Ctrl+Z, Walls /
Doors from layer, the plan moved by the mouse (walls off by 0.000000 m), a column.
**Measured (4-core web machine, bpy module)**
- Stress model (made + imported at Draft: 11,542 objects; with the example workshop 11,582): a drag step with outlines
  0.07 ms (max 0.27 ms) – the frames are Blender's own draw; the release (one rebuild + its undo step) 1.26 s. The live way
  there would cost 0.15 s a step (6.8 frames a second): the outline way above 5,000 is right.
- 25,000 small objects: outline step 0.05–0.44 ms, release with update 0.38 s, a live step with update 0.26 s.
**Runs** – 3 test runs: the branch's `[full run]` (green, 26 min); the merge of `main` ran as a lane run – `main` had brought `props.py` / `__init__.py` (0620d, releases), so no catch-up could prove it – then that merge with `[full run]` (green, 21 min) under the claim; a last merge of task files only (no run) and the fast-forward. The claim was taken by others twice (0620d, 0585d1) before it came free (~45 min waiting).
**Open** – the plan's typed x / y / turn fields on the More page and "Make smaller" do not move the walls (they set the
place without the `MOVED` hook – 0619's fields; a small follow-up if wanted); cranes / mezzanines / markings (later
tasks) are not moved by `follow_plan`; Q2 (the hall background off once a workshop is made) left to 0620d; the page's
buttons are drawn by 0620c; R1 (Ctrl+Z of a picked item's field from the page) is 0620c's real-app check.

---

## 0620c – Workshop tab P2: the page (steps 2–7)

**Who:** worker · **Status:** done (11 Dec) · **Branch:** `claude/cool-allen-2u2n6b`
**Model:** Opus · effort Medium · **Branch (brief):** `task/0620c-workshop-page` · **Needs:** 0620a on `main`
**Area:** `blender/ui_maker.py` (0619's – the Workshop steps replace the greyed box), new `blender/ui_maker_workshop.py`
if `ui_maker.py` grows past ~400 lines, `tests/test_ui_maker_workshop.py`. **Not:** `props.py` (0620a made the fields –
a missing one goes back to 0620a's author or into 0620e).

### Do
1. More: steps 2 Walls · 3 Rooms (a UIList of rooms + the picked one's fields) · 4 Doors and windows · 5 Columns ·
   6 The machine (its buttons from 0620d) · 7 Building – DESIGN §6. Buttons of 0620b by their ids (`fresing.ws_*`,
   DESIGN §5's list); a button whose operator is not registered yet is drawn greyed.
2. The problems line always drawn (panel stays still); material choice fields only when `LOOK_CHOICES` has them.
3. Fits 1080p at UI scale 1 and 1.25 (steps fold, one open at a time like Settings); every length through
   `core/units`; tooltips (`tooltip_report.py --strict`).
4. Draw time: the page's draw stays < 5 ms with a 40-room workshop (`ui_maker.DRAW_TIMES`).

### Done when
- [x] pictures of every step at 1920 × 1080 looked at; tooltips; tests green; merged

### Report (0620c, 11 Dec 2026)
Branch `claude/cool-allen-2u2n6b` (the session's branch rule; the brief named `task/0620c-workshop-page`). No version
(`--claim --no-version`; the CHANGELOG line and the release come with 0620e). 0620b merged just before this piece:
its operators carry exactly the page's ids, so after the merge every button but Simple's is live (`fresing.ws_later` stays
for a button whose operator is missing).
**What changed**
- `blender/ui_maker_workshop.py` (new, `ui_maker.py` would have passed 400 lines): More = **2 Walls** (Draw walls blue,
  Walls from layer… with a DXF plan, thickness, side; the picked wall's thickness / height / plinth / curve, the picked
  corner's x / y, Remove) · **3 Rooms** (the rooms as rows – name + size, the picked one depressed, at most 10 + "and N
  more"; the picked room's name, eaves, roof, angle, ridge, roof lights, parapet, overhang, columns, lamps) · **4 Doors
  and windows** (kind, Add a …, Doors from layer…, the openings as rows, the picked one's settings, Remove) · **5
  Columns** · **6 The machine** (how many models, Place the machine) · **7 Building** (Shell / Full, Rebuild all, Remove
  the workshop, every problem). A setting that follows the size table has a link toggle and is greyed while it follows
  (a 0 from the table shows words: "up to the roof", "by the room's width"); settings the roof kind does not use are
  greyed, not hidden (the page stays still).
- **One step open at a time**, 1 Floor plan included (a fold in More on the Workshop tab, in `ui_maker.draw_plan`):
  opening a step closes the open one; a new pick (in the view or a row here) opens its step. Default: 1 while there is
  no workshop, then 2. Without this the Rooms step ran off a 1080p screen under an open plan step.
- **The problems line** under step 1 is always drawn: "No workshop yet" / "No problems." / the first problem "(and 2
  more)", red when one stops the build.
- Buttons by their ids (DESIGN §5: `fresing.ws_draw`, `ws_from_layer`, `ws_doors_from_layer`, `ws_opening`,
  `ws_column`, `ws_machine`, `ws_rebuild`, `ws_remove`, `ws_remove_item`); one that is not registered is drawn greyed as
  `fresing.ws_later` (poll False, its tooltip says what the button will do). Two small operators of this file:
  `fresing.ws_show` (a row picks its room / opening; again = unpick) and `fresing.ws_later`. Material rows: 0621's
  `ui_maker_looks.draw_wall / draw_room / draw_opening / draw_workshop` when that module exists, else the plain choice
  field only when `maker_workshop.LOOK_CHOICES` has the kind – today hidden. Simple: 0620d's `maker_simple.draw` when
  it exists, else a greyed box that points to More.
**Tests** – `tests/test_ui_maker_workshop.py` 7 (fake layout: every field / operator named exists, each step with each
kind of pick, one open at a time + a pick opens its step + step 1 in the group, a row picks / unpicks and a field writes
the text, a missing operator greyed and a registered one live, the problems line with a newer app's text, draw time
with 40 rooms); `test_maker_plan`, `test_maker_workshop`, `test_client_view_frozen`, `test_registration_0585e`,
`test_functions`, `test_start` green; `tooltip_report.py --strict` OK.
**Measured (4-core web machine)** – the page's Python with 40 rooms, the Rooms step open: median 0.75 ms (fake layout).
In the real app under xvfb (`ui_maker.DRAW_TIMES`, the whole page with step 1, the made-up 40 × 22 m hall from 0619's
DXF): 3.0–5.3 ms a draw (the most of the last 5 draws). Pictures at 1920 × 1080, UI scale 1 and 1.25, every step looked
at – the Rooms step fits at both (at 1.25 to the bottom edge): `tasks/img/0620c_page.png`.
**Runs** – 3: `[full run]` red on one test (`test_compat_fields` read the fold id "fr_ws_step_" as a saved key – renamed
"maker_ws_step_"), `[full run]` green (34 min, 133 jobs), then after the claim the merge of `main` (0620b) – a lane run,
green (6 min); `main` fast-forwarded to it (810a0fb).
**Open** – R1 (Ctrl+Z of a get / set field from the page) is not proven in the real app here: 0620e's real-app test does
it (a room's eaves by its field → Ctrl+Z). The rows of rooms / openings are buttons, not a UIList (a UIList needs a
collection property, and props.py was not this piece's). For 0620b / 0620d: give the operators exactly the ids above;
`maker_simple.draw(layout, context)` is called under the problems line.

---

## 0620d – Workshop tab P3: the Simple page, Place the machine

**Status:** done (11 Dec) · **Branch:** `claude/tender-mendel-vf6ej6`
**Model:** Sonnet · effort Medium · **Needs:** 0620a on `main`
**Area:** new `blender/maker_simple.py` (the Simple page's maker: rectangle + doors + detail → `new_from`), new
`blender/ops_maker_machine.py` (Place the machine modal), their tests. **Not:** `ui_maker.py` (0620c draws the Simple
page from `maker_simple.draw(layout, context)`, which this piece writes in its own file).

### Do
1. Simple (DESIGN §6): Start from ▾ My plan / A rectangle / Preset (greyed), width, depth, eaves, roof, how many doors
   (roller doors spread on the long wall + one personnel door), Crane ☐ (greyed until 0623), Detail →
   **Make the workshop**; the one-click hall background switched off with one line (Q2 ★) – set the background's
   choice, never edit `world.py` / `surroundings.py`.
2. Place the machine: every model root moves together (Q4 ★), follows the mouse, click puts it down, Ctrl+wheel / R
   turns 15°; roots only (`panel_cache.model_roots`), never a part; Build after it keeps the place (test on the test
   mill: place, Build, play, the parts' motion unchanged relative to the root).

### Done when
- [x] a 3 × 4 m shed and a 120 × 40 m hall from the Simple page look right (pictures); place + Build test; merged

### Report (0620d, 11 Dec 2026)
**What changed**
- `blender/maker_simple.py` (new): the Simple page's form on the window manager (`wm.fresing_maker_simple`: Start from
  ▾ A rectangle / My plan / A preset, width, depth, eaves, roof, pitch, doors, Crane ☐ greyed) – a form, not saved
  with the project, so no `props.py` / `fields.json` change; `make(scene, …)` = `core.workshop.rectangle(doors=False)`
  + `door_row` (roller doors spread evenly along the long wall, one personnel door beside the first, a shed or a wall
  too short for rollers gets personnel doors; what does not fit is counted and said) → `maker_workshop.new_from`;
  refuses a workshop with a stopping problem in words; switches the one-click hall background (Factory / CNC /
  Assembly / Warehouse) to the plain colour and says so in the same line (Q2 – only the background's own choice is
  set, `world.py` / `surroundings.py` untouched); `fresing.ws_make` (one undo step); `draw(layout, context)` = what
  0620c's `ui_maker.py` calls on the Simple page: the form, one line that is always there (the panel stays still),
  Detail Shell / Full, Place the machine (greyed without a model). `__init__.py`: register / unregister the form.
- `blender/ops_maker_machine.py` (new): `fresing.ws_machine` – a modal in the maker's view: the model roots follow the
  mouse (`panel_cache.model_roots`, never a part), all together keeping their places to each other (Q4), R or
  Ctrl+wheel turns 15°, a click puts down (one `undo_step`, no `UNDO` flag, Ctrl+Z swallowed while it runs), Esc / right
  click puts everything back exactly, navigation passes.
**Tests** – `tests/test_maker_simple.py` 9 (shed, 120 × 40 m hall, no doors / too-small walls, refusal in words, hall
background off once, Shell / Full, the operator replaces the workshop, the page draws in every state < 50 ms, the
test crane: place the root, Build, the boom's place relative to the root unchanged and the placed root kept).
Found by the test: a door in a very short wall reached past its end – doors now keep 0.5 m clear of the wall ends.
`tooltip_report.py --strict` OK, client-view / registration / form-window / places / compat-fields tests green.
**Pictures** (Cycles, stand-in colours until 0621): the 120 × 40 m hall – three roller doors, one personnel door, roof
lights; the 3 × 4 m shed – a flat-roofed box with its door on the long side.
**Open** – the Simple page is drawn only when 0620c calls `maker_simple.draw` (and `ws_machine` is in no other
button yet); the real-app click test of Place the machine is 0620e's; "My plan" on Simple only points to More step 2.

---

## 0620e – Workshop tab P4: tour stop, PC check, function entries, guide, the real-app test

**Model:** Opus · effort Medium · **Branch:** `task/0620e-workshop-visible` · **Needs:** 0620b, 0620c, 0620d merged
**Area:** appends to `tour.py` (stop `maker_workshop` in 0619's set "maker"), `pccheck/checks.py` (`maker.workshop`),
`pccheck/heavy.py` (`heavy.maker_workshop`), `core/functions.py` (4 entries – DESIGN §8), `docs/USER-GUIDE.md` +
pictures, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`, `tools/ci_real_app.py` / `ci_check_pccheck.py`
counts; the travel-check line (Q1 ★: the workshop listed, default keep) in `blender/travel_check.py` /
`core/travel_check.py`; CHANGELOG + version (CLAUDE.md 7).

**Lead's review (11 Dec 23:5x) – read first; it overrides the Area line above where they differ:**
- **Wave 0 (0585a), 0585d1, 0585d2 are on `main`:** no counts any more in `tools/ci_real_app.py` /
  `ci_check_pccheck.py` – the real-app test declares itself with a `META` header (`"checks"` = the number it
  reports); the PC-check lines go in `fresing_render/pccheck/lines/scene.py` (next to `maker.plan`), the function
  entries in `fresing_render/core/functions/<family>.py` (the file of their `family=`); the tour stop in
  `blender/tour_sets/maker.py` (0619's set). CLAUDE.md section 6 has the rules.
- **Running beside it:** 0621a (workshop looks API, queued for the claim) – if it merges before your tour stop's
  pictures, take its looks; if not, the stand-in materials are fine and 0621's later pieces retake. 0627b (Outdoor
  tab) and 0637 (hall floors) also append to the tour / guide – plain appends, the merge driver settles them.
- **CI:** GitHub gives ~95 jobs at once tonight (ticket #5132294); one `[full run]`, then
  `git fetch && git merge origin/main` and `--claim --when-free` in the background (CLAUDE.md 2, step 2).

### Do
0. (From 0620a's report) add "maker" to `core/compat.COMPAT_SETS` once the stop builds a workshop.
1. Tour stop (DESIGN §8): walls from A-WALL + the door from A-DOOR (Q6), pitched roof, lamps, the mill placed; check
   numbers; two shots (outside, inside). `tests/test_tour_clash.py` stays 0 for the set (the workshop is scenery,
   Q5 ★ – make sure the clash check never sees it).
2. PC check Full + Heavy lines with pictures and metrics; guide sections with window pictures at 1920 × 1080; search
   words; a question each in `guide_questions.json`.
3. The real-app test of 0620b extended over the whole tab (Simple → More → a room's eaves by its field → Ctrl+Z (R1) →
   Place the machine → save → reopen → the same building).

### Done when
- [x] every visible-bit rule of CLAUDE.md 6; GitHub green (one `[full run]`); version claimed; merged; release link to
      the owner; report with the numbers of all five pieces

### Report (0620e, 11–12 Dec 2026)
Branch `claude/eloquent-galileo-xtazkq` (the session's branch rule; the brief named `task/0620e-workshop-visible`).
**What changed**
- `blender/maker_workshop.py`: `set_up_test` / `check_test` / `test_cameras` / `room_middle` – the tour's and the PC
  check's workshop: 0619's made-up DXF hall, walls from A-WALL (pitched, eaves 7 m), the roller door from A-DOOR,
  high-bay lamps, Full, the mill placed in the room's middle. `check_test` also proves no workshop object is a model
  part or in `clash.objects` (Q5). `travel_item`: the travel check lists the workshop as a kept **info line** (Q1 ★
  "listed, default keep"; `core/travel_check` kind "workshop").
- Tour set "maker" (`tour_sets/maker.py`): stops `maker_workshop` (outside) and `maker_workshop_inside`; the plan's
  stop hides the hall (`setup=`), the workshop's stops show it. `tests/test_tour_clash.py` 0 for the set (no animation;
  the workshop is not a part).
- PC check: `maker.workshop` (Full, `lines/scene.py`: set-up, a corner move, the eaves, two Cycles pictures) and
  `heavy.maker_workshop` (`heavy.py`: the same on the Heavy machine, slowest of 5 changes, the workshop removed again).
- Function entries `scene.maker_walls` / `maker_rooms` / `maker_openings` / `maker_machine` (`core/functions/scene.py`),
  guide sections `#workshop`, `#workshop-rooms`, `#workshop-doors`, `#workshop-machine` with two window pictures (1920 ×
  1080, from the real-app test) and two Cycles renders (outside, inside); 1 line in `SEARCH-WORDS.md`, 4 questions.
- **Fixed on the way:** Simple's Make the workshop put the rectangle's corner at the origin – the machine stood in the
  corner; it now stands round the models' middle (`maker_simple._round_the_model`, test added).
- "maker" in `tools/make_compat_project.COMPAT_SETS` (0620a's open point); `tests/data/tour_dump_0585d3.json` rewritten.
**Tests** – `tests/test_maker_workshop_visible.py` 5 (the tour's workshop on the test mill, the clash check never sees
it, the travel check's info row and nothing taken out, the two cameras, `check_test` says what is wrong);
`test_maker_simple.py` +1. **Real app** `tools/ui_test_maker_workshop_tab.py` (META `maker_workshop_tab`, 13 checks),
13/13 on the web machine in 42 s: Simple → Make the workshop (30 × 18 m, 2 roller + 1 personnel door), More → Walls /
Doors from layer (40.0 × 22.0 m), a room row picks the room and its step opens, its Eaves +2 m (the roof 2 m up) and
**Ctrl+Z: eaves, roof and every part's vertices back (R1)**, Place the machine by the mouse + R (15.00°), Ctrl+Z /
Ctrl+Shift+Z, Full + Lamps field (28 lamps), save + reopen (same text, parts, vertices, the mill 0.000000 m off). The
eaves edit is made as a button makes it (the value set, then Blender's undo push) – no simulated click into the field.
**Measured (4-core web machine)**
- PC check `maker.workshop` (bpy module): set-up 0.71–0.74 s (walls from layer 0.011 s, doors 0.003 s), a corner move
  0.008–0.009 s, the eaves 0.008–0.012 s; two 1920 × 1080 draft pictures on the processor 75 s (160 × 90 in the check: 5 s).
- `heavy.maker_workshop` scaled down (331 objects): made 0.76 s, a corner move 0.011 s, the eaves 0.010 s.
**The five pieces' numbers** – 0620a: corner move with 25,000 objects 0.21–0.22 s, Stress model 0.16–0.25 s, the
example built in 0.034 s; 0620b: drag step with outlines 0.07 ms on the Stress model, release 1.26 s; 0620c: the page's
draw 3.0–5.3 ms in the real app (40 rooms); 0620d: a 3 × 4 m shed and a 120 × 40 m hall from Simple; 0620e: above.
**Runs** – 5 full-size runs. `[full run]` 48896267273 red (a stop title over 32 characters, three dumps out of
date) → fixed; `[full run]` at 00b9b4a green. The catch-up after the first claim (0.2.479) ran full (main had brought
code) and went green in 10.2 min, but the fast-forward was refused (queue commits had moved `main`) and the claim was
given back in the same command – my mistake; queued again. Second claim 0.2.486: merge of `main` (tasks 0403, 0536b,
0553b, 0534, 0553d, 0658, 0622a) ran full, 139 of 140 jobs green; the one red piece, the Lead motions top-bar test in
the Client view (`ui_test_lead_motions`, 26/28), is outside this change and went green on **Re-run failed jobs**.
**On the merges** – main's terrain function entries (0627b) took the same `order=` numbers as the workshop's: renumbered
1500–1508 (workshop 1500–1504, terrain 1505–1508). The question "put the machine in the hall" found main's new hall-
floor section first: reworded to "place the machine in the workshop". `docs/SEARCH-WORDS.md` would have had 83 rows
(the test allows 80): only the `#workshop` row kept; all four workshop questions still come in the top 3.
**Open** – the mill is hidden by the roof in the maker's top view (the guide shows a render from inside for Place the
machine); the picked room is not an undo step, so Ctrl+Z also unpicks it (harmless; the real-app test picks again);
stand-in colours until 0621; the plan's typed x / y / turn still do not move the walls (0620b's open point).
