# 1017 – the level "Full": how a part for it is made (hand-over of 1017a)

For whoever draws the inside of a cab (b), what lies behind its panels (c), under the frame (d), or takes it to a game (g). The code: `core/vehicles/cab_room.py`
(room, slots, parts), `modular.py` (the level), `cab_kit.py` (panels with two sides). Built on the branch of 1017a; b, c and d start when it is on `main`.

## 1. The level

| | |
| --- | --- |
| name | `modular.FULL` = `"full"`. **Not in `LEVELS`**: those go by the distance and have a limit each in every `budget`. |
| in a module | `v.full` is True; `v.close` and `v.near` are True too, so everything of Close-up is there |
| who draws more | a module that says `full=True` and draws it behind `if v.full:`. One that does not shares its Close-up: same file, same mesh |
| limit | `modular.FULL_MOST[kind]`: cab 300,000 · wheel 30,000 · body 120,000 · crane 90,000 · thing 30,000 · axle 60,000 · rails 80,000 · a part on the cab 20,000 · **one slot inside or behind 45,000**. A whole truck ≤ 1,500,000, all that stands in the cab ≤ 350,000, all behind its panels ≤ 250,000 |
| never | anything left out because it is hidden; anything new at Close-up, Normal, Traffic or Far (`tests/cab_prints.py` compares them) |

## 2. The room of a cab, as numbers

`cab_room.room(kind, size, drive="left")` -> `Room`; of a truck: `layout.room`. It runs the cab's own drawing once without cutting its skin (0.3 s, then kept). Nothing is
typed; a new cab that calls `c.inside(…)` has its room. Metres; x forward from the front axle, y left, z up from the road.

| Number | What |
| --- | --- |
| `floor`, `tunnel_half`, `tunnel_top` | the floor's upper side; the engine tunnel |
| `doors` | `{"door_fl": {outline, low, high, front, rear, hinge, how, far}}`, a crew cab `door_rl` too: `low` = the foot of the door's outline, .06 – .86 m under the floor |
| `screen_low`, `screen_high`, `screen_half`, `windows` | the glass; `windows` = (name, "side" or "back", outline) |
| `dash`, `dash_top` | x of the dashboard's edge towards the driver, z of its top |
| `front_wall`, `back_wall`, `back` | ((z, x), …) of the inside on the middle line; the furthest-forward x of the back wall |
| `hip`, `eye`, `shoulder`, `reach`, `wheel`, `heel`, `passenger`, `hip_high` | the driver. `hand` = 1 on the left, -1 on the right |
| `bunk`, `bunk_z`, `bunk_high`, `bunk_high_z`, `rear_seats`, `curtain` | what it has |
| `across(x, z)`, `ahead(y, z)`, `behind(y, z)`, `above(x, y)` | how far the inside of the linings lies at a place |
| `inside(points)`, `cut("HEAD LAMP")` | is it in the room; the outlines cut into the skin |

What a driver measures (hip above the heel .43, eye .655 above the hip, reach .64 …) stands in ONE place: `cab_room.DRIVER`. When `tasks/1017/REF-inside.md` says
other numbers, change them there. **A part never reads the room.** It gets its slot's numbers.

**What the room does not say** (measured by the independent tester, 30 Dec): `ahead` measures the cab's body, not the hatch before it: just under the screen the hatch's upper edge
lies up to 126 mm inside the dashboard's room (long_square; site 124, town 106, electric 74, long_round 24) – hidden from both sides. · The drawn `FLOOR` ends .13 – .41 m before the
front wall, so pedals stand over a hole until a part fills `in_floor` (its room goes all the way); in electric/low_entry the frame comes up to 15 cm through it, just at the heel,
in town 7 cm. · The pedals' room is only .16 m wide in old_bonnet (the engine tunnel): three pedals need a tunnel that is narrower there. · Close-up's simple steering wheel leans the
wrong way (its top towards the driver), at every level but Full; not changed here.

## 3. The slots

`places(room)` -> `{slot: Place}`. `Place`: `at` = the slot's zero, `wide` (across), `deep` (along), `high`, `box` = the room from the zero, `says` = more numbers, `pair` = the
same once more on the right, mirrored, `on` = what it moves with. Sizes are rounded **down** to 1 cm, so that sizes of one cab share their parts.

**Inside** (folder `cab_inside/`, zero → what else can be asked)

| Slot | Zero | Asks |
| --- | --- | --- |
| `in_dashboard` | its edge towards the driver, middle, top; the part hangs down, a cowl or a screen may stand .18 over it | `front`, `driver_y`, `knee`, `tunnel_half`, `tunnel_high`, `hand` |
| `in_instruments` | the same edge, before the driver | `hand` |
| `in_screen` | the same edge, .10 m on the driver's side | `hand` |
| `in_wheel` | middle of the wheel | `lean`, `floor`, `dash` (where its column ends). What turns has the node `steer`, and the model says `steer=((0,0,0), axis)`: see `plain_wheel.py` |
| `in_stalks` | on the column, just under the wheel | `lean` |
| `in_levers` | on the tunnel beside the driver | `hand` |
| `in_pedals` | the heel | `wall` |
| `in_driver_seat`, `in_passenger_seat` | on the floor, under the hip | `hip_high`, `back` (free behind the hip up to the bunk, the second row or the wall: .18 – .64), `foot` (half the width beside the engine tunnel, .08 – .26: **what is lower than `tunnel_high` stays within it**) |
| `in_rear_seats` | on the floor at the back wall (crew cab) | `hip_high`, `tunnel_half` |
| `in_floor`, `in_tunnel` | the floor at the back wall | `profile`, `tunnel_half`, `tunnel_high` |
| `in_linings` | the same | `profile` ((z, half the width), …) in the middle, `skin` = the same at five places along the cab, `openings` (windows and doors) |
| `in_roof` | the lowest point of the roof at the back wall | `roof`, `fall` |
| `in_lockers_front` | the locker's rear edge over the screen; not in low cabs | `front` |
| `in_lockers_rear` | under the roof at the back wall; not where there is an upper bunk | |
| `in_bunk_low`, `in_bunk_high` | underside of the bunk at the back wall | `base`; `lower` |
| `in_under_bunk` | the floor at the back wall | |
| `in_back_wall` | the same | `wall`, `openings` |
| `in_curtains` | the rail beside the seats, over the windows | `front` |
| `in_lamps` | the roof over the seats | `roof`, `fall` |
| `in_things` | the dashboard's top | `driver_y` |

**Behind** (folder `cab_behind/`)

| Slot | Zero | Asks |
| --- | --- | --- |
| `behind_engine_wall` | the wall's furthest-forward point, at its foot; the room lies behind that point, so follow `wall` | `wall`, `floor` |
| `behind_hatch` | the same wall at the hatch's foot. `deep` = the room up to the closed hatch: 3 – 7 cm, a bonnet 1.5 m | `outline`, `hinge`, `wall` |
| `behind_grille`, `behind_lamps` (pair) | on the nose at the opening's foot; the room begins .10 behind it | `outline`, `half` |
| `behind_bumper` | on the bumper's nose at its foot | `front` |
| `behind_door` (pair) | on the skin at the door's hinge; `on` = `door_fl` | `wall` ((z, y), …: the door's outside where it lies furthest in – stand 25 – 55 mm behind it), `outline`, `hinge`, `openings` |
| `behind_roof` | between roof and lining at the back | `roof` |
| `behind_steps` (pair) | on the outside at the steps' foot | `outline` |

A cab without such a place has no such slot (a day cab has no bunk). **An empty slot keeps today's simple piece at Full**; a filled one replaces it (`cab_room.DRAWN` says which
names). At the other levels the simple piece always stays.

## 4. A part

One file in `cab_inside/` or `cab_behind/` with a line `MODULE = …` or `MODULES = (…)`. It is found by itself: no list to edit, no other file to touch.

```python
from ..cab_room import Inner, loft, repeats, spread
from ..kit import Model, rbox

def make(v):                                   # v.wide, v.deep, v.high always; the rest only when asked for
    ...
    return Model(parts)                        # about the slot's zero; of a pair the left one

MODULE = Inner("comfort_seat", "Comfort seat", make, slot="in_driver_seat", family="comfort_seat",
               wide=(.62, 9.0), deep=(.70, 9.0), high=(1.20, 9.0), asks=("hip_high", "back"), weight=3)
```

- `wide`, `deep`, `high` = the room it can be made to, from – to. Below "from" the **next smaller one of the same `family`** comes; when none is small enough the choice is
  refused in a sentence ("… it needs 0.60 m, this cab has 0.52 m there (wide)"). More room than "to" stays empty.
- **What the user chooses is the family.** A slot with two families gets its list by itself (group "Inside the cab"); the most common one (`weight`) is the standard.
  `fields=(…)` = choices of its own: on the page once its slot has a second family and the user has picked this one (as with the slots outside); a part that is alone in its slot
  shows none. `takes=("in_instruments",)` = it brings those itself. `plain_dashboard` does so with instruments and screen: give your own dashboard more weight, or take the plain one out,
  before a separate `in_instruments` part can stand.
- `version`: raise it when a shape gets better; `kit`'s shapes and `cab_kit.soft_box`, `sheet`, `both_y` may be used.
- Look at `cab_inside/plain_dashboard.py` (follows the screen, pieces between), `plain_seat.py` (a family of two, for two slots), `plain_bunk.py` (repeats), `plain_wheel.py` (what turns).

**It grows, it is never stretched.** `spread(total, [(name, width), …], (least, most))` gives real sizes to the named pieces and fills the rest with plain ones; `repeats(total,
size, least_gap)` says how many of a thing go in, and their gap; `loft(name, mat, rings)` draws what follows a front or a wall. Buttons, screws, screens, belts and hoses keep
their real size.

**Left and right.** `hand` = 1 or -1. (A cab says "left" / "right"; a truck's choice `drive` says "standard" / "right".) Turn what belongs to the driver with it (`y = hand * …`); never mirror a whole part: writing would be the wrong way round.

**Every part of the model:** closed or with both its sides (`cab_kit.two_sided(part)` for a sheet) · what moves has a node of its own and a `Door` (its hinge) in the model's
`doors`, `far` = how far it goes · names in capitals, plain, and different for what is different: `SEAT BELT`, `SEAT LEVER`; the node's name in the truck gets the slot before it:
`in_driver_seat.arm_rest`; the right one of a pair `behind_lamps_r.cap`. On a door: `behind_door.latch`, and it goes along with the door by itself.

## 5. Panels with two sides

At Full every panel cut from the skin is a closed piece: outer sheet, the rolled edge, the fold (1.5 mm) and an inner sheet at 60 % of the edge's depth: 15 mm behind the skin,
20 mm at a door. Glass stays one sheet. `cab_kit.panels(model.parts, model.doors, model.hatch)` -> `[Panel(name, part, node, zero)]`: the skin as single closed panels, each with a
name no other one has ("CAB DOOR LEFT") and its hinge or middle as zero (for g, and for an exploded view). The dark back of the joints lies at 34.5 mm, the lining at 40 mm, so what stands behind a panel of the front starts at 40 mm; **in a door the room is 25 – 55 mm** behind its outside, between its inner sheet and the lining. The rooms of the engine wall and the steps begin at their zero.

**Open doors.** `doors="driver"` of a truck, or doors as pieces of their own (`split`): at Full the dark back of the joints is cut out of the opening, and the opening gets its
rubber, sill, riser and handles, the door its rim, arm rest and pocket (`cab_kit.doorways`; a cab that draws none gets them by itself, from its floor and its belt line).

**Light through a joint.** `tools/cab_light.py <cab> <size> <level>`: rays from 40 directions all round through every joint. "nothing" = one meets nothing at all; "only backs" = it
meets only the back of one-sided sheets: fine in Blender, daylight in a game. At Full both are 0 for all 19 cabs (`tests/test_cab_light.py`); keep it so.

**What a game asks for** (Blender hides all three): every face looks out, no normal points against its face, no sheet is drawn twice in one place. At Full the cab's own shapes are
like that: `kit.true_sides(part)` turns what is inside out and mends the normals. The other modules of a truck (axles, frame, body, wheels) share their Close-up at Full and are
**not** gone through yet: g calls `true_sides` on every part on the way out, and lets no step of the way over merge or drop faces ("remove doubles").

**A lamp inside** (`Model.lamps`, as everywhere): the truck carries it only while it is at Full, by itself.

## 6. Tests for a part

First of all, before you change anything: `~/venv/bin/python tests/cab_prints.py --record` when `tests/test_cab_full.py` says that the prints wait (somebody raised `bake.CODE`). From then on
they show you whether an older level moved.

`tests/test_cab_room.py` takes every part that is on the shelf, in every cab and size, driven from the left and from the right:
- `cab_room.misplaced(part, place, room)` – it stays in its place, out of the walls and the engine tunnel, and behind the skin;
- seats, dashboard, wheel and bunk do not touch each other; all inside ≤ 350,000, all behind ≤ 250,000 triangles;
- closed, known materials, names in capitals, within its limit.

To look at one: `~/venv/bin/python tools/cab_inside_sheet.py --slot in_driver_seat --out <folder>` (all 19 cabs on one sheet).

## 7. Who may touch what

| Task | Files |
| --- | --- |
| b | new files in `cab_inside/`, `cab_room.DRIVER`, `cab_room.FAMILIES` |
| c | new files in `cab_behind/`, `cab_room.FAMILIES` |
| d | `if v.full:` in modules of the frame, with `full=True`; nothing in `cab_room.py` |
| g | `modular.pieces_at(layout, "full")` = all pieces, `modular.joined(…, "full", …)` = one model with nodes and hinges |

A new number for a slot: a line in `cab_room._places` and its meaning in `ASKS`. b and c may both do that: keep to your own slot's lines.
