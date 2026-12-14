# P0639 – Design: the background "Workshop with overhead crane" (Backgrounds lane)

**Prep session** (CLAUDE.md 2, "Prep sessions"), 14 Dec 2026, web machine (4 cores, no graphics card). Read: study
0570 (its picks 10 Dec 22:44: `workshop=yes`, `crane_split=shared`, `yard=yes`; "one hall, not two"; "same bar as
0571: pictures for the owner's OK"), 0617's crane (`core/` + `blender/workshop_crane.py`), 0618's hand-over
(`tasks/0618/WORKSHOP-API.md`), 0620's maker (`maker_workshop.py`, `maker_simple.py`), 0621's looks (`maker_looks.py`),
0622's doors (`maker_doors.py`, `maker_doors_motion.py`), prep P0623 (`tasks/0623_prep/`, its prototype branch) and the
one-click backgrounds (`core/surroundings.py`, `blender/surroundings.py`, `world.py`).
**Prototype:** branch `prep/0639-workshop-crane` (= `main` at 14 Dec 00:0x + 0623's prototype files + 3 new files + small
edits, §10). Never merged. **Numbers:** `numbers.json` (written by `tests/test_bg_workshop_proto.py`).
**Pictures:** `img/` (1280 × 720, 32 samples, denoised, Cycles on the processor of the 4-core web machine: 21–87 s each, `img/times.json`; JPEG copies).

## 1. What the owner gets

In 5 Scene & Render > Background & surroundings a new choice **"Workshop with overhead crane"** (group Workshop). One
click puts the machine in a hall sized round it, with a double-girder crane over it (10 t on the test mill, its yellow
paint and capacity plate from 0617), columns along the walls, high-bay lamps above the crane, roof lights, two roller
doors and a personnel door in the front wall, **the end door open to an asphalt yard**, welding bays with screens at
the back, a cantilever rack with steel bars, plates on trestles, gas bottles, benches. The crane plays the lead motion
**"Lift and move"** – the hook goes up in the load bay inside the open door, the bridge and trolley take it across, it
comes down over the machine. Because the hall **is** a Surroundings-maker workshop, *Surroundings maker > Workshop*
opens it for changes (more doors, another roof, the crane's colours in 0623's step 6 Cranes).

Pictures (`img/`): `inside.jpg` (from the open door's corner), `back.jpg` (from the rack towards the open door),
`door.jpg` (from the yard through the open door), `outside.jpg` (a camera outside the front wall with today's halls'
round cut-away – the "keyhole", Q2) and `dollhouse.jpg` (the same camera, the front wall left out of the picture – ★ Q2).

## 2. The one decision: the background writes a maker workshop

| | A ★ – the background writes a maker workshop | B – the background draws its own hall from the maker's parts |
| --- | --- | --- |
| one hall (0570 pick) | yes: the same text, objects, looks, doors, crane | two code paths drawing one kind of hall |
| change it later | the maker opens it as it is | a second "convert to my workshop" |
| crane, doors, looks | 0623's runway, 0622's doors, 0621's looks for free | all three called by hand, kept in step by hand |
| what a project stores | the background's choice + the maker's ONE text (already saved) | the choice + the crane's joints; the hall derived |
| the risk | the background touches the user's own work (the maker's text) → §5's rules | none of that, but every maker change must be copied |

**A ★.** The background stays the thin layer: it plans (`core/bg_workshop.plan`), hands the plan to the maker
(`maker_workshop.new_from`) and adds what only a background has (contents, yard) to its own collection, rebuilt from the
choice like every other background. The background's record sits **inside the workshop dict**
(`ws.more["background"]`: format, kind, the machine's box, the capacity and a **fingerprint** of the dict as made) – a
key 0618's `from_data` keeps and writes back, so **no new saved field** and nothing new in `fields.json` but the enum
item. `core.bg_workshop.touched(ws)` = None (not a background workshop) · False (as made) · True (changed in the maker).

## 3. The files

| File | Owner (piece) | What |
| --- | --- | --- |
| **new** `core/bg_workshop.py` | 0639a | `plan(lo, hi, choices) -> Plan` (§4), `capacity_for`, `fingerprint`, `touched`, the contents' and the yard's shapes |
| **new** `blender/bg_workshop.py` | 0639a (+ 0639b the view) | `build` (from `surroundings._build`), `clear` (from `surroundings.clear`), the open door, Lift and move, the cut-away keys |
| `core/surroundings.py` | 0639a | **additive**: `Kind("WORKSHOP_CRANE", 11, …)` at the end of `KINDS` (number 11 – check no other branch took it, §8 R7), `SHORT`, a `build` branch (the extent only) |
| `blender/surroundings.py` | 0639a | four small edits: `_build` calls `bg_workshop.build`; `clear` calls `bg_workshop.clear`; `_is_crane` leaves the workshop's crane and doors out of the machine's box (**F3**); `_update_live` gives this kind the halls' transparent steps |
| `blender/surroundings.py` materials | 0639b | the contents' looks (`weld_curtain`, `steel_plate`, `steel_bar`, `bottle_grey` / `bottle_red`, `asphalt`; prototype: plain paints) |
| `blender/maker_looks.py` (0621's) | 0639a | **additive**: `OUTPUT = []` – hooks `(t, shader) -> shader` before the output (the cut-away group). 0621f is running in the same lane's files: whoever merges second merges `main` |
| `core/workshop.py` + `blender/maker_workshop.py` + `maker_doors.py` + `maker_cranes.py` | 0639a (or a small maker-lane task first) | **F2**: the workshop's floor height (§6) |
| `blender/maker_simple.py` (0620d's) | 0639a | `hall_background_off` also takes `WORKSHOP_CRANE` off when the Simple page makes a workshop (§5) |
| `blender/ui.py` (Background & surroundings) | 0639c | the kind's rows (§7) – the Scene & Render panel, `ui.py` is a shared file: additive rows only |
| `blender/world.py` | 0639c through the Scene & Render lane | this kind lights with the sky (the open door shows it), as the sea kinds do – one line in `apply`'s `light_kind` |
| tour set, `pccheck/lines/scene.py`, `heavy.py`, `core/functions/scene.py`, guide, `fields.json`, a real-app test | 0639c | §7 |

**Waits for:** 0623a on `main` (it owns `core/workshop_runway.py`, `blender/maker_cranes.py`, 0617's additions; the
prototype carries 0623's prototype copies – the build never takes those, it calls 0623a's). 0621f (running) for the
looks tab only through `maker_looks.py` (one additive line).

## 4. The rules – `core/bg_workshop.plan`

Worked out from the machine's box (all its parts, the workshop's own crane and doors left out – **F3**). Rules of thumb
for pictures, not a design:

1. **Across** (the crane's span, y): the machine + `AISLE_Y` 3.5 m each side + `WALL_ZONE` 1.6 m for the contents
   along each long wall, up to a metre, at least `MIN_WIDTH` 15 m, at most `MAX_WIDTH` 36.5 m (a 35 m span between the
   columns' faces; wider: a line says the machine fills the hall).
2. **Along** (the runway, x): the machine + `AISLE_X` 5 m before and behind + `WELD_BAYS` 8 m at the back end +
   `LOAD_BAY` 6 m inside the open end door, up to the column bay (6 m), at least `MIN_LENGTH` 24 m.
3. **Eaves**: from `max(7 m, machine + 4 m)` in steps of 0.5 m until **0623's runway rules** (the crane as high as fits
   under the roof and the lamps) give a hook that stays `CLEAR_OVER` 2.0 m above the machine's top – a load and its
   slings go over it. At most 20 m.
4. **The crane**: ONE runway entry `workshop_runway.new_entry(ws, "r1", capacity_t=…, girders=2, name="Workshop
   crane")`; span, length, rail height and brackets are 0623's (never stored here). Capacity by the machine's
   footprint (`capacity_for`: ≤ 4 m² 5 t, ≤ 15 m² 10 t, ≤ 40 m² 20 t, more 32 t – Q4).
5. **The lamps** hang above the crane: the room's lamp drop is set to 0623's `lamp_drop` (as 0623's *Add crane*).
6. **Doors**: front wall (y min) two roller doors (5 m, 6 m above 9 m eaves) and a personnel door; end wall (x min)
   one roller door, **open** (0622's joint at its upper limit); three high windows in the back wall.
7. **The machine's place**: the hall's corner so that the machine stands across the middle and in the length between
   the load bay and the welding bays. The machine is never moved.
8. **Contents** (role "contents", the root's frame): three welding booths with screens, a table, a welder each; a gas
   bottle rack beside them; a cantilever rack (4 arms × 3 levels) with bars and beams along the back wall; four plates
   on trestles by the load bay; two benches and a tool trolley along the front wall between the doors. **Never** in the
   machine's space + 1.2 m (a test); the yard: asphalt 30 m out of the end door.
9. **Lift and move** (0617's `lift_and_move`): pick in the load bay (1 m up), place 0.6 m over the machine's top.

Measured (`numbers.json`, `plan` alone, pure Python):

| Machine (w × d × h m) | Hall L × W × eaves | Capacity | Span | Rail | Hook highest | Plan |
| --- | --- | --- | --- | --- | --- | --- |
| bench 1.2 × 0.8 × 1.4 | 30 × 15 × 7.0 | 5 t | 13.56 | 5.03 | 5.57 | 0.38 s |
| test mill 2.5 × 2.2 × 2.8 | 30 × 15 × 7.0 | 10 t | 13.56 | 4.85 | 5.40 | 0.43 s |
| frame 8 × 4 × 4 | 36 × 15 × 8.5 | 20 t | 13.44 | 5.84 | 6.46 | 0.85 s |
| big 14 × 9 × 9 | 42 × 20 × 13.5 | 32 t | 18.24 | 10.45 | 11.17 | 0.40 s |
| too wide 10 × 34 × 6 | 36 × 36.5 × 10.5 | 32 t | 34.37 | 7.09 | 8.15 | 0.35 s (+ the line) |

The plan's time is 0623's R2 (the bridge's reach measured on the crane's shapes, `parts()` per eaves step): 0623a's
`envelope()` from the sizes brings it to a few ms.

## 5. Living with the maker – the rules (prototype: rows 1, 2, 3)

| Situation | ★ What happens |
| --- | --- |
| 1. No maker workshop, the background is picked | the plan is written (`new_from`, detail Full), the crane made by 0623's sync, the door opened, Lift and move added (slider 0 %), the contents and the yard built |
| 2. The background goes (another choice), its workshop untouched | the workshop, its crane and doors go with it (`bg_workshop.clear`; measured 0.33–0.48 s) |
| 3. …the workshop was changed in the maker | it stays as the user made it, the crane too; only the contents and the yard go (the panel's line says so) |
| 4. A maker workshop of the user's own is there when the background is picked | it stays; the background adds the contents round the machine and – when its room with the machine has no crane – a runway with a crane (Q1). Prototype: it stays, nothing added |
| 5. Fit surroundings to the model / a model update | an untouched one is planned again round the new box (0617's `remake` keeps the crane's joints and their values; the lead motion's rows are clamped – 0623's R6); a changed one: one line "Your workshop was changed in the maker – make it bigger there" |
| 6. The Simple page's *Make the workshop* while this background is on | as with today's halls: the background goes to the plain colour (`hall_background_off` takes this kind too) – the user's new workshop replaces the background's |
| 7. Ctrl+Z after picking the background | the choice, the workshop text and its objects come back together (the 0565 rule: the build runs inside the property's update – **a real-app test**, R1) |
| 8. A project opened on another PC | nothing is rebuilt (the meshes are saved); the record's `format` is the background's own, not the workshop's |

## 6. Findings

- **F1 (0623's) is fixed on `main`:** `maker_workshop.NOT_MACHINE` (0622a) already leaves `fr_wcrane` roots out of
  *Place the machine*; 0623's prototype test asserts the old fault and fails today – 0623a turns it round.
- **F2 – the workshop's floor is always z = 0** (0618's slab top), but a machine's feet need not be: the **test mill's
  lowest point is z = −0.90 m** (measured), so the hall's floor would stand 0.9 m up its legs while today's halls put
  their floor under the machine (`root.location.z = lo.z − floor_offset`). ★ The workshop gets a **floor height**
  (`Workshop.floor_z`, a saved key of the ONE dict, default 0; `parts()` adds it to every z, the lamps, the doors'
  frames, 0623's runway matrix and the clash-free tests read it) – the maker lane's change, additive, before the
  baseline (Q9). Never move the machine. The prototype puts the mill's root on z = 0 first (tests and pictures).
- **F3 – today's backgrounds measure an app-made crane as the machine.** `surroundings._model_box` leaves out only
  Lifting cranes (`fr_lifting`): 0617's crane (and 0622's doors) count, so a Factory hall round the tour's crane example
  is sized round the crane's runway. The prototype's `_is_crane` leaves out `fr_wcrane` and `fr_ws_doors` (a test
  holds the box unchanged after the background made its crane). The fix helps today's halls too.
- **F4 – the halls' cut-away is a keyhole on solid walls.** The halls' walls are thin one-sided panels; the cut cone
  (`_cutaway`, 1.15 × the machine's radius + 0.3 m) was made for them. On the maker's thick walls with real looks it
  opens a round hole the size of the machine (`img/outside.jpg`, and a sliver in `img/door.jpg`). A **doll's house**
  (the walls whose outside faces the camera, with their doors, left out of camera rays; light and shadows stay) reads
  as a cut-away model (`img/dollhouse.jpg`, mocked per object in `picture.py`). For a moving camera (turntable,
  animation) it must be the shader's choice per pixel, not a flag per object: ★ a node group that cuts a surface when
  the camera stands outside the hall's outline **and** the surface lies on the camera's side of the plane through the
  machine's middle facing the camera (0639b) – Q2.
- **F5 – floors are never cut.** The first prototype put the cut keys on the maker's floor too: a grey disc round the
  mill. Floors and the yard carry no keys (as `NEVER_IN_THE_WAY` for the halls).
- **F6 – a small machine in a big hall.** The rules give 30 × 15 × 7 m even for a 1.2 m bench machine (the minimums:
  a crane hall with welding bays) – in `img/inside.jpg` the mill is small. Q3.
- **F7 – the times** (bpy module, web machine, the test mill, nothing else in the scene): picking the background
  2.3–2.95 s over four runs (the workshop's build with its first looks 2.1–2.4 s, the crane + door + Lift and move 0.014 s, contents +
  yard 0.2 s); switching away 0.33–0.48 s. Not measured at 25k objects (0623 measured *Add crane* 4.1 s there – relations
  rebuilt): 0639a measures picking the background with the Stress model loaded (Heavy line, §7).
- **F9 – the cut must sit on both sides of 0621's camera-ray gate.** Put after the gate it broke 0621's test (the gate
  must be the last node); put only on the detailed side, the walls a camera ray cuts would still cast their plain
  colour's shadow. The prototype's `maker_looks.OUTPUT` hooks run on the detail and the plain shader, then the gate.
- **F10 – this kind's own layout has no floor** (the maker workshop brings it): `tests/test_surroundings.py`'s floor
  check leaves it out like the sea; the yard's top is z = 0 like every background floor.
- **F8 – the lead motion's slider is 0 … 100 %** (`lead_motions.position`), not 0 … 1.

## 7. Visible bits (CLAUDE.md 6) – 0639c

- **Panel rows** (Background & surroundings, under the choice; the panel stays still – one line always drawn): Detail
  (`env_detail`: Simple = the workshop's Shell, Detailed = Full), Floor Used / Clean (0637's `env_floor` → the
  workshop's `weather` used / new), **Capacity** (Q4: only if picked), the line ("A 30 × 15 m hall, 10 t crane.",
  "Your workshop was changed in the maker: …"), a button **Change in the Surroundings maker…** (opens the maker on the
  Workshop tab).
- **Function entry** `scene.bg_workshop_crane` in `core/functions/scene.py` (family of the backgrounds, the setting
  `background`), guide anchor `bg-workshop-crane`; **lesson**: none (no learning set uses a background).
- **Tour stop** in the backgrounds' set: the test mill in the background, Lift and move played; `check`: one crane, 3
  joints, the hall's numbers, the door open; 0 clashes in Lift and move (the hook travels 2 m over the machine).
- **PC check** `scene.bg_workshop` (Full): pick the background on the test mill, a small Cycles picture inside, the
  lead motion at 50 %, `ctx.metric` of the build; **Heavy** `heavy.bg_workshop`: the same with the Heavy machine
  (`expected` from 0639a's Stress number).
- **Guide**: 5 Scene & Render > Background & surroundings > Workshop with overhead crane + pictures; search words
  (workshop, overhead crane, bridge crane, welding bay, crane hall); a guide question.
- **Real-app test** `tools/ui_test_bg_workshop.py` (`META`): pick it in the drop-down, Ctrl+Z (all back), pick again,
  play Lift and move, open the maker (the workshop is there), change the eaves, pick another background (it stays).
- **fields.json**: the enum item 11 (`compat_fields.py --record`); no other saved field (§2).

## 8. Risks

- **R1 undo** – the background's update makes ~40 objects, a crane, joints and a lead motion inside a property update;
  0565's rule says a change made outside an undo step can crash Ctrl+Z. The real-app test does Ctrl+Z / Ctrl+Shift+Z
  twice; if it fails, the choice runs the build from a timer after the update and pushes its own step.
- **R2 the user's work** – §5 rows 3–5 are the only places the background touches the maker's text; the fingerprint
  must ignore what 0621 / 0622 write back by themselves (a door's choices, the weather) or every workshop reads
  "changed". The prototype's fingerprint covers the whole dict – a test changes the door's hand through the page and
  asks `touched` (0639a).
- **R3 performance** – the build at 25k / 100k objects (relations rebuilt for every new object, CLAUDE.md 8); the
  contents as ONE object today (+ copies of masters as 0637's racks if more are added).
- **R4 cut-away cost** – the cut node group in every maker look (opt-in per object: without the keys it cuts nothing,
  but Cycles still runs its nodes): measure 0621's look time rule (≤ 1.3 ×) with it in.
- **R5 the camera outside the hall** – a tall or wide machine's fitted camera often stands outside (0570 open point):
  Q2's doll's house is what makes this background usable for them.
- **R6 0623a's shape** – 0639a calls `workshop_runway.new_entry`, `plan`, `maker_cranes.sync` / `roots`; if 0623a
  renames them, 0639a follows (the prototype's calls are listed in §10).
- **R7 the kind's number** – 11 is the next free number today; other preps of the lane (0638 outdoor, 0641 drydock,
  0642, 0643) may claim kinds too. The lead gives numbers in order of merge; a clash is caught by `fields.json`'s frozen
  enum test.
- **R8 0640 (industrial yard)** – the same hall seen from outside: `plan` is written so 0640 can call it with the
  machine outside (a `yard=True` choice: the hall beside the machine, the yard round it). Nothing here blocks it.

## 9. Questions for the owner (★ = the default the draft brief uses)

- **Q1 Your own workshop is there when you pick the background:** ★ *it stays; the background adds the crane (if its
  room has none) and the contents* · it is replaced (Ctrl+Z brings it back) · the choice is refused with a line.
- **Q2 The camera outside the hall:** ★ *doll's house – the walls on the camera's side are left out of the picture*
  (`dollhouse.jpg`) · the round keyhole of today's halls (`outside.jpg`) · the hall grows until the camera is inside.
- **Q3 Size for a small machine:** ★ *at least 30 × 15 m with 7 m eaves* (a crane hall) · tighter, 24 × 12 m · only
  as big as the machine needs.
- **Q4 The crane's capacity:** ★ *by the machine's size (5 / 10 / 20 / 32 t)* · always 10 t · a choice in the panel.
- **Q5 Picking another background:** ★ *the hall goes unless you changed it in the maker* · the hall always stays
  (it is the maker's then).
- **Q6 Fit surroundings to the model:** ★ *an unchanged hall is made to fit again* · never.
- **Q7 The crane in a still picture:** ★ *parked, slider at 0 %* · at work, the hook on its way (as in the pictures,
  55 %).
- **Q8 Which door is open:** ★ *the end door, the yard seen through it* · the front door nearest the camera · all shut.
- **Q9 The machine's feet below the floor (F2):** ★ *the hall's floor goes to the machine's feet* · the machine is put
  on the hall's floor (its root moved).

## 10. The prototype (branch `prep/0639-workshop-crane`) – what to take

| File | What it proves | Take for the build |
| --- | --- | --- |
| `fresing_render/core/bg_workshop.py` (new) | §4's rules on five machines, the fingerprint, the contents outside the machine's space | yes – the contents get shape (0570's bar) and 0637's masters / copies; `plan` gets `floor_z` (F2) and 0623a's `envelope` |
| `fresing_render/blender/bg_workshop.py` (new) | §5 rows 1–3, the open door (`joints.limits(j)[1]`), Lift and move, the cut keys, the cut-away group | yes – rows 4–7, F4's doll's house group instead of the keyhole, floors never cut |
| `core/surroundings.py`, `blender/surroundings.py` (small edits, marked "prep P0639") | the kind, `_build` / `clear`, **F3**, the transparent steps, 6 stand-in colours | yes |
| `blender/maker_looks.py` (`OUTPUT`, 2 lines) | the hook | yes |
| `tasks/0639_prep/picture.py` | the five pictures, the doll's house as a per-object mock | as the guide's / PC check's picture set-up |
| `tests/test_bg_workshop_proto.py` (8 tests) | §4's numbers, F3, §5 rows 1–3, the lead motion over the machine, the cut-away on the looks | rename, keep every check, add rows 4–7 |
| 0623's prototype files (`workshop_runway.py`, `maker_cranes.py`, `workshop_crane.py` additions, its test) | copied from `prep/0623-runway-cranes` so 0639 runs on today's `main` | **no** – 0623a's |

Run: `FR_P0639_NUMBERS=tasks/0639_prep/numbers.json ~/venv/bin/python -m pytest -q tests/test_bg_workshop_proto.py`
(8 passed, 11 s). With the edits, `test_surroundings.py`, `test_maker_looks.py` and 0623's copied test (its F1 test
marked xfail) pass: 111 passed, 1 xfailed. Pictures: `PYTHONPATH=. ~/venv/bin/python tasks/0639_prep/picture.py 32 tasks/0639_prep/img`.
