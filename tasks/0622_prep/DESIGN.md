# P0622 – design of 0622 "Surroundings W2: doors that open" (prep, 11 Dec 2026)

Made by the prep session of 0622 (CLAUDE.md 2, "Prep sessions"). Read with `BRIEF-DRAFT.md` (draft – lead review),
`numbers.json` (what was measured, where) and `img/` (two Cycles pictures of the prototype). The prototype is on the
branch **`prep/0622-doors-that-open`** (= `main` at a56796b + 4 new files + 2 small edits, never merged); section 9
says what the real task takes from it.

Built on: 0618's core (`core/workshop.py`: `Opening`, `opening_spec`, `Part`, `OPENINGS`; hand-over
`tasks/0618/WORKSHOP-API.md`), 0620a–d (merged: `blender/maker_workshop.py` with `LEAF_HOOKS` / `AFTER` / `LOOKS`,
the page `ui_maker_workshop.py`, Place the machine), 0617's app-made crane (`blender/workshop_crane.py`: how an app-made
model is marked, gets joints and a lead motion), the joints (`blender/joints.py`) and the lead motions (0309).

## 1. What 0622 adds, in one paragraph

Every door of the workshop that can open – personnel door, double door, roller door, sectional door, gate (swing pair
or sliding) – becomes a small **app-made model with one joint** (a double door / swing gate: one joint + its second leaf
following it). It hangs in its wall's opening and **rebuilds with it**: a corner, a wall, the opening's place, width or
height moves → the door's objects move and change size in place, its joint keeps its name and value, its limits follow
the new size. The door's leaf that 0618 drew still is no longer drawn for such an opening (0620a's `LEAF_HOOKS` claim);
the frame, the roller's guides and barrel and the sectional's tracks stay 0618's still parts. A roller door's curtain
**winds onto a roll at the top** that grows as it opens (owner, 11 Dec: "also doors that roll into a roll in the top"),
and a sectional door's panels run up and over **along their tracks** – both done by Geometry Nodes that read the joint
through one simple-expression driver (works with scripts off, nothing runs in Python while playing). One button
makes a lead motion **"Open the doors"** (every door, staggered). All doors share ONE model root "Workshop doors", left
out of the clash check and out of Place the machine.

## 2. Files

| File | New / shared | Who (piece) | What |
| --- | --- | --- | --- |
| `fresing_render/core/workshop_doors.py` | new | 0622a | the doors without Blender: choices (`Door`, `door_of`), which openings open (`opens`), the door's frame in the wall (`frame`), the roller's roll (`coil`, `wound`, `curtain_point`), the sectional's track (`track`, `track_point`, `panel_place`), the model of each kind (`model` → `Model`: empties, pieces = `workshop.Part`s, joints, node numbers), `problems(ws)` |
| `fresing_render/blender/maker_doors.py` | new | 0622a | the hook (`HOOK` in `LEAF_HOOKS`, `finish` in `AFTER`), the objects, joints, Geometry Nodes groups "FR door roll" / "FR door panels", drivers, `update` / `remove`, `doors` / `joint` / `joint_names` lookups |
| `fresing_render/core/workshop.py` | **shared (0618's)** | 0622a | `_build_opening`'s roller and sectional branches only: the roller's guides end where `workshop_doors.coil` says and its barrel turns in two end plates (hood "open") or sits in a hood sized round the FULL roll (hood "box"); the sectional's still tracks follow `workshop_doors.track` (up, a bend of 6 pieces, level) and its still panels sit by `panel_place` – what moves and what stands are the SAME curves |
| `fresing_render/blender/maker_workshop.py` | **shared (0620's)** | 0622a | `machine_roots` leaves out roots tagged in `NOT_MACHINE` (`fr_ws_doors`, `fr_wcrane`); `checked` adds the problems of a new hook list `PROBLEMS` (`maker_doors` puts `workshop_doors.problems` in it) – both additions |
| `fresing_render/blender/joints.py` | **shared** | 0622a | addition `batch_made(scene, objs)`: tells the running `_batch` that these objects were made in it (their places are worked out from their parents, no scene update first). The prototype writes `joints._BATCH` itself – not for `main` |
| `fresing_render/__init__.py` | **shared** | 0622a | `maker_doors.register()` / `unregister()` beside the other hand-called `register()` hooks (an addition: lane) |
| `fresing_render/blender/props.py` | **shared** | 0622b | `FRMaker` get/set fields for the picked door: `door_hand`, `door_style`, `door_swing`; `opening_open`'s get/set reads / sets the door's joint for a door that opens (section 6) |
| `fresing_render/blender/ui_maker_workshop.py` | shared (0620c's) | 0622b | `draw_openings`: the rows of a door that opens (section 6) |
| `fresing_render/blender/maker_doors_motion.py` + `ops_maker_doors.py` | new | 0622c | "Open the doors" (lead motion), lead-motion rows kept through a remake, Build / clash checks, the operators |
| `tour_sets/maker.py`, `pccheck/lines/scene.py`, `core/functions/scene.py`, `docs/USER-GUIDE.md` + `img/`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`, `tools/ui_test_maker_doors.py` | shared appends | 0622d | the visible bits (section 8) |

## 3. Saved data (CLAUDE.md 6: choices only)

| What | Where it is saved | `fields.json` kind |
| --- | --- | --- |
| a door's choices: `hand` ("left" / "right"), `style` ("swing" / "sliding", gates only), `swing` (degrees, 30–180, hinged only), `hood` ("open" / "box", roller doors only) | keys in the opening's `more` inside the ONE workshop text `FRMaker.workshop` (0618 keeps unknown keys and writes them back – checked: `test_door_choices_from_more`) | none new: `FRMaker.workshop` is already a choice |
| how far a door stands open | the joint's own value (the joints are saved as today) | none new |
| `Opening.open` (0618: "how far it stands open in the picture") | stays in the workshop text; **re-meant** for a door that opens: the share it starts at when it is made or remade | none new (inside the text) |
| the door's objects, meshes, node groups, drivers, joint limits, the root | rebuilt from the text (derived) | `fr_ws_doors`, `fr_ws_door`, `fr_ws_door_key`, `fr_ws_door_shape` = **derived** (`tools/compat_fields.py --record`, then mark them) |

Nothing else. `FRMaker`'s new get/set fields store nothing (0498: an `update=` would re-evaluate the whole scene; a
get/set costs nothing). Before the baseline: no upgrade step; an older workshop's openings simply get doors.

## 4. The objects and how a door follows its opening

```
Workshop doors                (empty, model root: PROP_ROOT, UID scope, tag fr_ws_doors, clash.leave_out)
└─ Roller door o1             (empty, the door: tag fr_ws_door = "o1", fr_ws_door_shape = "roller/swing/1")
   ├─ Roller door o1 carrier  (empty: the curtain's plane, TRACK_GAP in front of the wall's inner face)
   │  ├─ Roller door o1 bottom bar   (mesh; joint "Roller door o1" SLIDE up, 0 … height − 0.15)
   │  └─ Roller door o1 curtain      (mesh in rows of 5 cm + GN "FR door roll": in the guides / on the free run / wound
   │                                  on the roll, `workshop_doors.curtain_point`; Lift driven = the joint)
Sectional door o3 → "track" empty, "panels" mesh + GN "FR door panels" (point attribute fr_s0 = the panel's start
                    along the track; Lift driven), joint "Sectional door o3" SLIDE that moves nothing (allow_empty)
Double door o15   → "hinge 1", "hinge 2" empties, "leaf 1", "leaf 2" meshes; joint "Double door o15" ROTATE (leaf 1)
                    and "Double door o15 leaf 2" following it (ratio 1, its axis mirrored: both open to the inside)
Door o2           → one hinge empty + leaf; the jamb by `hand`
Gate o14          → swing: as the double door; sliding: "carrier" empty + gate + floor rail, SLIDE along the wall
```

- **The door's frame** (`workshop_doors.frame(spec)`): x = along the wall (inner × up), y = into the room, z = up,
  origin = the opening's middle at its sill. Everything inside a door is in that frame; a joint's axis is given in it.
- **A size change never moves an axis by itself.** The door empty takes the new frame; the empties (hinges, carrier,
  track) get their new offsets; the meshes are written again in place (`maker_workshop.write_mesh`, slots kept); the
  joints keep name and value, their limits follow the new travel (a value past the new limit is clamped). The joint's
  arrow is a child of the door's base, so it moves with it: no `set_axis` needed (checked: `test_changes_move_doors_
  and_keep_their_joints`, o3's limit 3.85 after its height went to 3.8).
- **A change of kind or style** (roller → sectional, swing gate → sliding, a door → double) changes what the door IS
  (`fr_ws_door_shape`): its objects and joints are removed and made again (the start value from `Opening.open`).
- **The joints of all doors made in one change are made together** (`finish`, put first in 0620's `AFTER`): one
  `joints._batch` for every door, the new objects told to it as made in it. Making 7 doors at 25,000 objects took 14.4 s
  with a batch per door, 4.3 s this way (`numbers.json`).
- **Removing an opening, or making it a window**: the door goes (followers first), the root and collection when no door
  is left.
- **Shell detail** (0620's `simple`): the doors stay and still open (question Q7); their meshes are already light
  (334 triangles for the example's 7 doors).
- **The sectional's path** – the lower roller of each panel runs along the track: up to `rise` = height + 0.05, a
  quarter circle of radius 0.38 m (0.50 above 5 m), then level. The upper roller is one chord (the panel's height) further
  along the track: a fixed-point step + 2 secant steps (< 0.1 mm off the track). The node group does the same steps with
  ~160 Math nodes (`sectional nodes vs core`: 5.4e-7 m). Open = the lowest panel's top edge at the bend
  (travel = height + 0.05).
- **The roller's roll** (`workshop_doors.coil`): the guides end 5 cm above the opening; the barrel (radius 80 mm) turns
  on an axle placed so that the FULL roll touches the curtain's plane and clears the guides by 5 cm. The curtain
  (20 mm, a turn adds 22 mm) runs straight up in the guides, then free from the guides' top to its touch point on the
  roll (the tangent – it leans a little while the roll is small), then winds on an Archimedes spiral; its top edge is
  fixed on the barrel. The amount on the roll = the bar's lift + what the free run gave up as the roll grew (two
  fixed-point steps; the nodes take the same two). Every 5 mm of curtain stays 5 mm (no stretch), the top edge stays on
  the barrel within 0.1 mm, the nodes agree with the core within 0.0015 mm (`numbers.json`). A 4 m door's roll: 0.19 m
  radius when open; it needs ~0.55 m above the opening (`problems`: "needs … above it for its roll").
  `hood` "open" shows the roll on two end plates (the picture `img/roll.png`); "box" closes it in a hood round the full
  roll – the moving curtain is the same.

## 5. Joints and motion

| Kind | Joint (name) | Moves | Limits | Travel ("fully open") |
| --- | --- | --- | --- | --- |
| personnel door | "Door o2" ROTATE | leaf | 0 … swing (90°) | 90° |
| double door, swing gate | "Double door o15" + "… leaf 2" (follows, ratio 1) | leaf 1 / leaf 2 | 0 … swing | 90° |
| sliding gate | "Gate o14" SLIDE along the wall (to `hand`'s side) | gate | 0 … width + 0.1 | width + 0.1 |
| roller door | "Roller door o1" SLIDE up | bottom bar; curtain by its driver | 0 … height − 0.15 | height − 0.15 |
| sectional door | "Sectional door o3" SLIDE (moves nothing) | panels by their driver | 0 … height + 0.05 | height + 0.05 |

- The drivers are `a * 1.0` on the modifier's input `Lift` (`modifiers["FR door"].properties.inputs.<id>.value`),
  reading the joint's motion `["fr_value"]` – simple expressions (`is_simple_expression` True; checked).
- **Lead motion "Open the doors"** (`open_all`): one row per door (sorted by opening id), 0 → its upper limit (a
  hinged leaf to 90°), overlapping staggered windows (door i of n from i/(n+1) to (i+2)/(n+1) of the slider), easing
  "SMOOTH", stage 1, 8 s. A remade door has a new joint (another kind, another name): its rows in
  every lead motion are moved to the new joint as a share of travel (0622c – risk R1).
- **Clash check:** the doors' root is `clash.leave_out` – a door is never checked against the machine nor itself.
- **Build:** the joints are keyed by the lead motion's step like any joint (0309). Nothing door-only runs at Build.

## 6. The page (step 4 Doors and windows, `ui_maker_workshop.draw_openings`)

For the picked opening, when it is a kind that opens, under 0620's rows:

```
Type        [Roller door ▾]
At / Width / Height / Sill  …
Open        [====|-----] 40 %        ← moves the door's joint now (0.07 s a step at 25k objects)
Other side  [ ]
Hinges      (•) Left  ( ) Right      ← door: by hand; double / swing gate: not shown
Roll        (•) Shows ( ) In a box   ← roller door only
Gate        (•) Swing ( ) Sliding    ← gate only
Opens to    [ 90° ]                  ← hinged only (30–180)
            [Open the doors]  (makes / refreshes the lead motion; 0622c)
```

`opening_open`: for a door that opens, get = joint value / travel, set = `joints.set_value` (no workshop rebuild – a
rebuild for every slider step cost 0.36 s at 25k) **and** the share written into `Opening.open` once the slider is let
go (0622b decides how: a get/set cannot tell; candidate: the joint value is the truth, `Opening.open` written only at a
remake – question Q2). A still opening (window) keeps 0620's behaviour.

## 7. What later tasks plug into

- **0621d (door looks):** door parts are written with 0618's surface kinds (`leaf`, `hardware`, `frame`) through
  `maker_workshop.write_mesh`, so `LOOKS` paints them as 0618's still doors – nothing door-only. A door look that
  needs the panel index (sectional) can read the point attribute `fr_s0`.
- **0623 (runway cranes):** also uses `AFTER`; the doors' `finish` stands first (their joints exist when 0623 runs).
  The crane root is in `NOT_MACHINE` already.
- **0625 (presets):** a workshop saved alone carries its doors' choices in the text; the joints' values are not part
  of a preset (they start at `Opening.open`).
- **Later kinds** (high-lift / vertical-lift sectional, a fold door, a fast PVC roll-up door): a new `Model` maker in
  `core/workshop_doors.py` and, if it moves along a curve, a node group in `maker_doors.py` – nothing else changes.

## 8. Visible bits (CLAUDE.md 6)

- **Function entry** `maker_workshop_doors` in `core/functions/scene.py` (family as 0620's entries; panel = the
  Workshop tab's step 4; guide anchor `maker-doors`; tour stop; PC-check line).
- **Tour stop** `maker_doors` in `tour_sets/maker.py` (0619's set): the example workshop, "Open the doors" built, frame
  in the middle – shot; check = 7 doors, 8 joints, the sectional's top panel on its level track.
- **PC-check line** `maker.doors` in `pccheck/lines/scene.py`: make the example workshop, open every door by its joint,
  read the parts' places (roller curtain on its roll, sectional panels on the track, each within 1 mm of the core), a
  picture.
- **Heavy:** `heavy.maker_workshop` (0620e) gains its doors (no new line) – the 25k numbers in `numbers.json`.
- **Guide:** a section "Doors that open" in the Workshop chapter + one picture; `SEARCH-WORDS.md` ("garage door",
  "shutter", "overhead door" → sectional / roller); a question in `guide_questions.json`.
- **Real-app test** `tools/ui_test_maker_doors.py` (META): pick a roller door, drag Open, see the curtain move; change
  it to sectional; "Open the doors"; play a frame.
- No lesson: the maker has no lesson set.

## 9. The prototype (branch `prep/0622-doors-that-open`)

| File | Take it? |
| --- | --- |
| `fresing_render/core/workshop_doors.py` | yes, whole (0622a) – the tests below are written from it |
| `fresing_render/blender/maker_doors.py` | yes (0622a): replace the `joints._BATCH` write in `finish` with `joints.batch_made`; give `open_all` to 0622c's file |
| `fresing_render/core/workshop.py` (sectional branch) | yes, the diff as it is |
| `fresing_render/blender/maker_workshop.py` (`NOT_MACHINE`) | yes; add `PROBLEMS` |
| `tests/test_workshop_doors_proto.py` (12 tests) | yes → `tests/test_workshop_doors.py` |
| `tests/test_maker_doors_proto.py` (12 tests: hangs, nodes vs core (sectional and roller), double, changes, kind change + remove, rebuild all + detail, lead motion, save / reopen, Place the machine, undo, 25k scene) | yes → `tests/test_maker_doors.py`; the 25k test's numbers become a time box or move to the Heavy line |
| `tasks/0622_prep/proto_render.py` | as a model for the guide / PC-check picture (its door colours come through a stand-in `LOOKS`) |

## 10. Risks

- **R1 – a remade door renames its joint.** A kind change makes "Roller door o1" into "Sectional door o1" (another kind
  of joint, another travel). Lead-motion rows that named it would point at nothing. 0622c moves them (share of travel).
  Naming the joint "Door o1" for every kind would keep the name, but the rows' values would mean something else
  (degrees vs metres) – a move is needed either way.
- **R2 – Sort parts into groups / 3 Looks may take door parts.** The doors are model parts under a model root (needed for
  joints); nothing in `logic` / the sorting leaves app-made models out – neither for 0617's crane. 0622a checks Sort on
  a project with doors and, if needed, leaves `fr_ws_doors` (and `fr_wcrane`) out the way the house is.
- **R3 – `joints.batch_made`** is a new entry point into the batch: a wrongly told object reads its place before its
  parent's update. Only objects made in this batch, parented before; a test that a door made in a big scene stands
  where `opening_spec` says.
- **R4 – `core/workshop.py` is 0618's file and 0623 / 0624 will edit it too.** 0622a touches only `_build_opening`'s
  sectional branch (one owner per function).
- **R5 – 0621a is running** and owns `LOOKS`; its signature may change. The doors only call `write_mesh` (0620's), so
  they follow whatever 0621 does there.
- **R6 – EEVEE:** the curtain / panels by Geometry Nodes are checked in Cycles only (no graphics card here); a Live
  preview on the owner's PC is the check (PC-check line picture).
- **R7 – cost of a door at 25k objects:** adding one door costs ~1.6 s (a still door 1.5 s: the relation rebuild of any
  new object); a corner move 0.37 s with 7 doors (0.25 s without). Remaking every door on a kind change is the same
  cost per door. Acceptable for an edit; never in a slider path (the Open slider moves only the joint: 0.07 s).
- **R8 – a door changed after Build:** new limits, the keys stay; a key beyond the new limit is clamped when played. The
  Build is not taken off (as a joint's limit change today) – 0622c says so in the lead motion's line if a door's row
  reaches past its limit.

## 11. Questions for the owner (★ = the default the draft brief uses)

- **Q1** Does every door that can open get its joint (★), or a tick "Can open" per door (off by default)? Every door
  costs ~1.6 s on a 25,000-part project when it is made, nothing while it stands.
- **Q2** The Open slider on the page moves the door at once (★), and that is what is saved. 0618's "Open" (a still
  picture) then means "where it starts when it is made again".
- **Q3** A new gate: swing pair (★) or sliding?
- **Q4** Sectional doors: the usual low-headroom tracks only (★); high-lift and vertical-lift tracks later?
- **Q5** ~~Roller curtain into a box, or a roll that grows?~~ Answered by the owner during the prep (11 Dec: "also doors
  that roll into a roll in the top"): the curtain winds onto a visible roll – in the prototype. Left: does a new roller
  door show its roll on end plates (★ "open") or sit in a closed hood ("box")?
- **Q6** Doors left out of the clash check (★)? (A crane on a runway, 0623, could then pass through an open sectional's
  panels unseen.)
- **Q7** In the light "Shell" detail the doors stay and still open (★)?
- **Q8** "Open the doors" as a button that makes one lead motion (★), or made by itself with the first door?
