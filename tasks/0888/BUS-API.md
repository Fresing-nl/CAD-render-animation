# How to write a part of a bus (task 0888a)

For 0888b – g. 0888a is on `main`; what 0888b adds is on `claude/nifty-wright-x9ghjh` until it lands.
The examples below are run by `tests/test_bus_note.py`. Metres and tonnes everywhere; x forward, y left, z up. What holds for every vehicle – levels, `make(v)`, choices, `Bench`, paint, lamps, tags – is in `tasks/0883/TRUCK-API.md`; here is only what a bus has of its own.

## In one minute

- A bus is one short text of choices. Each choice that has a shape is a **module**, found by its file; no list to edit. Modules: a type, a front, a rear, a side panel, a window, a door, a drive, a seat, mirrors, a thing.
- Places, bays, doors, seats, weight, law, refusals and what gives way are worked out by `bus_space.py`. A module only says how much room it takes, what it needs and how it is drawn.
- **Nothing is ever stretched.** A length is a `Step` of the wheelbase; nose and tail stay as they are; between them stand more bays and more rows.
- Everything is drawn for the **left** side and mirrored. Where traffic drives on the left, the whole door side changes over by itself.

| Folder in `core/vehicles/` | What | Class | Whose |
| --- | --- | --- | --- |
| `buses/` | a type (= a design of the kind "bus", `bus_<id>`); **its own front, rear, bays and doors may stand in the same file** (`MODULES = (…)`) | `Bus`, … | b: city, coach · c: regional, articulated · d: double, old |
| `buses/_floors.py` | floors two types share | `Level` | b |
| `bus_parts/` | `ends.py` `sides.py` `doors.py` the plain ones · `base.py` roof, floor, axle, wheel · `power.py` · `things.py` roof, rear, sides, mirrors | | b |
| `bus_parts/bellows.py` | bellows, turntable | `Shape` | c |
| `bus_parts/hull.py` | the far shape: worked out from the bus, nothing to do per type | `Shape` | a |
| `bus_inside/` | seats, driver's place, aisle, stairs, what stands on the floor | `Seat`, `Shape`, `Thing` | e |

The shapes there now are plain ones of the right size. **Better ones: give them an id of their own, `fits=("<word>",)`, and name them in the type's `usual`.** `Shape`s there is one of each: replace the drawing, keep the `id`. All types are `offered=False` until the owner has seen them.

## Coordinates

| Part | x = 0 | y | z = 0 |
| --- | --- | --- | --- |
| the bus | the first axle | middle | the road |
| front | where the sides begin; reaches `v.length` (its `deep`) forward | middle | the road |
| rear | where the sides end; reaches `v.length` back | middle | the road |
| panel, window, door, post, arch, driver's window | the front end; reaches back to `-v.length` | the outer face at `v.half` | the road: it fills `v.z0` … `v.z1` |
| roof, floor, aisle, deck | the front end; reaches back to `-v.length` | middle | the road |
| seat | the front end of its row | middle of the bus, the aisle ends at 0.30 | the platform |
| driver's place | where the sides begin; reaches 1.60 back | middle, he sits at +0.72 | the road (`v.driver_z` = his floor; with a high floor the bus's floor is as low as his up to here) |
| bellows, turntable | the middle of the joint | middle | the road |
| thing on the roof | its front end | middle | the roof |
| thing at the rear | the bus's rear end | middle | the road |
| thing along the side | its front end | the bus's outer face = 0 | the middle of the panel |
| thing inside | its front end | middle of the bus, it stands on the side opposite the doors | the road (`v.floor_z` = the floor) |

## The side: bands and bays

A type's `Level` says how high everything is (one choice of "Floor"). Its `bands` cut the side into strips from the skirt to where the roof begins, each filled from front to rear with bays of its own `widths`; the first width is the usual one, the others fill up what is left; a post of less than about 0.4 m takes the rest. **So no bay is ever cut.** Doors go through as many bands as they are high; a wheel arch cuts only the lowest band; opposite the front door is the driver's window. The second door moves by up to `slack` so that the posts get small.

- `Band(…, fill=True)` (0888b, the city bus): no post is left; every stretch between doors and wheels takes bays of `widths[0]`, its last one takes what is over (half to one and a half as long).
- `Level(fairing=…)` = metres the painted roof edge stands above the roof deck (`v.fairing`); the units on the roof lie between the edges. `Bus(arch=…)` = metres of the arch beyond the tyre, each way.
- `v.pane == "sign"`: the first window behind the front door, on the doors' side: the line's number stands in it.
- `between="flap"`: panels between the first and the last axle are the module `flap` (luggage).
- `floor_rear` and `up`: behind the second door the floor and the band edges are higher ("low entry").
- A bay knows its own `v.length`, `v.z0`, `v.z1`; a window also `v.glass` = (lower, upper edge of the pane) and `v.pane` = glazed · closed · emergency. A front and a rear can ask for `v.bands` = ((from, to, glass from, glass to), …) of the side it meets, so the pane line runs on.

**Ask for as little as you can:** each fact more is a reason for a mesh of its own. All facts: `bus_frame.FACTS`.

## A type

```python
# buses/shuttle.py
from ..bus_frame import Band, Bus, Level, Step

LOW = Level("Low floor", (Band("lower", .29, 1.12, (1.00, .75, .50)), Band("glass", 1.12, 2.80, (1.45, 1.10, .75), (1.16, 2.56))), roof=2.95, floor=.37, seats=.28,
            ceiling=2.31, step=.32, driver=.31, clear=2.52, standing=5.5, tags=("low",))
MODULE = Bus("shuttle", "Shuttle bus", kin=("city", "service"), levels={"low": LOW}, ahead=2.80, doors=("front_middle", "front"),
             steps=(Step("l1", 9.30, (4.50,)), Step("l2", 12.10, (5.90,)), Step("l3", 18.10, (5.90, 11.90), (7.65,))),
             kerb=11.2, usual={"length": "l2", "power": "diesel", "door": "swing_in", "on_roof": ("aircon", "hatch")})
```

- `Step(id, length, axles, joints)`: metres from the first axle back. Two in `axles` without a joint = a third axle that carries; `joints` = the middle of each bellows (1.45 m long). Ids never change.
- `kin` = the words `fits` and `not_for` of parts look at. In use: `city` `regional` `coach` `service` (all that run on a line) `double` `old` `articulated`.
- `doors` = the patterns it has (`bus_frame.DOORS`), the first = usual; `widths` = {"single", "double"} with their frame; `rest` = what the other doors are; `near_axle` = how far before the wheel arch the second one ends.
- `usual` = what a new one has, by the choice's name. What does not suit the drive (rails on a diesel) stays away by itself.
- `kerb` = tonnes empty at `kerb_at` metres with a diesel; `person` = tonnes each. The drive and the things add theirs.

## A front, a window, a door

```python
# buses/shuttle_parts.py
from ..bus_frame import Door, Front, Window
from ..bus_parts._kit import Wall, cap
from ..kit import Door as Hinge


def face(v):
    b = Wall(v)
    b.add(cap("FRONT PANEL", "body", v.half, v.length, .38, v.skirt, 1.0, v.pick(12, 7, 3)), cap("SCREEN GLASS", "glass", v.half, v.length, .38, 1.0, v.edge, v.pick(12, 7, 3), .012),
          cap("ROOF CAP PANEL", "body", v.half, v.length, .38, v.edge, v.roof_z, v.pick(12, 7, 3), 0))
    b.lamp("HEADLAMP", "dipped.L", "dipped", (.03, .15, .12), (v.length, .93, .68), (1, 0, 0), .012, "lens_glass", both=True)
    return b.done()


def bay(v):
    b = Wall(v)
    b.wall("SIDE GLASS", "glass", -.05, -v.length + .05, *v.glass, 0, .008, 0)
    if v.near:
        b.wall("GLASS FRIT", "frit", 0, -v.length, v.z0, v.glass[0], 0, .008, 0)
    return b.done()


def leaf(v):
    b, half = Wall(v), v.length / v.leaves
    for k in range(v.leaves):
        node, x = ("leaf_a", "leaf_b")[k], -k * half
        b.wall("DOOR GLASS", "glass", x, x - half, v.step, v.clear, -.014, .02, 0, node)
        b.doors[node] = Hinge((x if k == 0 else x - half, v.half, v.step), "z", 85.0 if k == 0 else -85.0)
    b.wall("DOOR HEADER", "gloss", 0, -v.length, v.clear, v.z1)
    return b.done()


MODULES = (Front("shuttle", "Shuttle face", face, asks=("length", "half", "skirt", "edge", "roof_z"), fits=("city",), deep=.45),
           Window("shuttle", "Shuttle windows", bay, asks=("length", "z0", "z1", "half", "glass"), fits=("city",)),
           Door("shuttle", "Shuttle doors", leaf, asks=("length", "z1", "half", "leaves", "step", "clear"), fits=("city",)))
```

- `Wall.wall(name, material, from x, to x, from z, to z, out, thick, round, node)` = a panel in the side, in traffic only its outer face; `inner` = a lining; `cap` = a rounded end wall, `loft` = rings joined to a tube; all in `bus_parts/_kit.py`.
- A door draws everything from `v.z0` to `v.z1`: sill, opening (`v.step` … `v.clear`), header, and its steps up to `v.floor_z`. **Doors of one width are one mesh** for the whole bus.
- **What moves** has a `node` and a `Hinge`. The bus adds the door's number: `leaf_a_1`, `leaf_b_1` (front door), `leaf_a_2` … `v.open` (choice "Doors now") = drawn open.
- `v.open` and the numbers are the same for every kind of door: f changes how a leaf goes, not its name.

## A seat, a thing, a drive

```python
# bus_inside/shuttle.py
from ..bus_frame import Power, Seat, Thing
from ..bus_parts._kit import Bench


def shell(v):
    b = Bench(v)
    b.block("BENCH", "seat", (.42, .86, .08), (-.36, .75, .42), .02 if b.near else 0, v.pick(3, 1, 0))
    return b.done()


def unit(v):
    b = Bench(v)
    b.block("ROOF UNIT", "body", (v.length, 1.8, .22), (-v.length / 2, 0, .11), .04 if b.near else 0, v.pick(3, 1, 0), far=True)
    return b.done()


MODULES = (Seat("shell", "Shell seats", shell, fits=("service",)),
           Thing("heat_pump", "Heat pump", unit, where="roof", mount="middle", asks=("length",), room=lambda v: 1.8, wide=lambda v: 1.8, high=lambda v: .22, mass=.2, each=True),
           Power("fuel", "Synthetic diesel", mass=0.0, brings=()))
```

- `Thing.where`: `roof` · `rear` · `front` · `side` · `inside`. `mount` = where it would rather be: on the roof front, middle, rear; inside `door` (opposite the second door), `front`, `rear`. `room(v)` = metres along the bus (at the rear: how far it stands out – **it counts in the legal length**), `wide(v)` on the roof, `high(v)`, `tall(v)` at the side. `each=True` = one on every body. `grow`, `likes`, `most`, `slots` as on a truck.
- `Power.places` = where its energy can be (`roof`, `rear`, `floor`: only under a high floor), the first = usual; `brings` = the things that are then on the roof.
- `Seat.people` = seats in one piece. Rows stand every `pitch` metres on both sides wherever no door, stair, wheelchair place or bellows is. **Ask for `stand`** = how far below the platform the floor is: the leg goes down to there. `stand` -1 = the bench
  sits on the box over a wheel, its lower edge 0.36 above z = 0, no leg: where the floor is low, two benches stand there back to back (one of them turned round by the bus), feet on the floor before and behind the box.
- **Every seat fits the same people** (`bus_inside/people.py`): the middle of each at y = 0.532 and 0.978, the cushion 0.45 above the platform, the hollow of the back at x = -0.56. Also ask for `pitch`: a seat draws the platform its row stands on (`_make.platform`: hollow, a wheel may stand under it).
- **What is fixed inside** (`bus_inside/fittings.py`: ceiling, poles, panes, screens, racks, curtains, steps, stairs) is put in its place by `bus_inside/_fill.py`, by `style` = city, regional, coach or old (from the type's `kin`). A pole and a pane beside a door have their middle at x = 0.
- **Things inside with `seats`** (the table corner): so many rows of the bus's own seats, looking at one another, stand in its room.
- **People:** the choice `people` = none, driver, some, half, full; a person is a piece of the kind `person`, `who` 0 – 7 seated, 10 – 15 standing, 20 the driver. The same bus always has the same people.
- The box over a wheel is drawn by the wheel arch (`v.box` = how far from the middle it begins: 0.40 under benches, 0.60 elsewhere, 0 = the floor lies above it). Things inside never stand on it. The front stairs of a double-decker climb over it.
- What the drive brings onto the roof (`Power.brings`) is always there, also when the user makes the list himself; it is said when it comes back.
- **Tags** (`needs`, `gives`): the type's id and `kin`, `low` `entry` `high` `decks` `tall`, the drive's id, `energy_roof` / `_rear` / `_floor`, `front_door` `middle_door` `second_door` `rear_door`, `articulated`, `seats`, `2_axles` …, `rails`, `arm`, `ball`, `wheelchair`, `rear_window`.

## Choices and what opens (0888b, 28 Dec 2026)

Everything below shows on the vehicle page by itself (each is a `Field`). What there is for every type already:

| Choice | Where it is made | What your type does |
| --- | --- | --- |
| Mirrors: on arms, on the pillars, one of each, cameras, from the roof's edge (coach) | `bus_parts/mirrors.py` | `Front(…, arm=(x, y, z))` = where an arm is bolted on, on the left; nothing = near the upper corner. No arm may touch glass or an open door: `tests/test_bus_open.py` |
| Destination sign (typed), its lamps' colour | `bus_letters.py` | `Front(…, sign=(((point), (out), (up)), width, pitch))` = the plane of the lamps, 20 – 60 mm behind the glass; a rear the same for the line's number |
| Number of the bus (typed) | `bus_letters.py` | `Front / Rear(…, number=(((point), (out), (up)), height))`, on paint, not over a joint |
| Bumpers | the front and rear | ask for `bumper` and draw `parts`, `dark`, `body`, `strips` |
| Rims and wheel covers, kinds of doors, windows with a sliding or tipping part, roof units with or without covers, bicycle rack, advertising frame | their modules | `fits` / `not_for`; the usual one in the type's `usual` |
| Paint, own logo | 0883k | nothing: material `body` for paint, `bumper_black`, `SKIRT` for the second colour |

`sign`, `number` and `arm` may each be a function of the `Level`, for a type with two floor heights (`buses/coach_ends.py`).

**What opens.** A part says it in `opens=(Opens(…),)`, `bus_open.py`:

```python
MOTOR = Opens("motor", {"motor_cover": "Motor cover"}, "motor_room", lambda v: [(-.95, -.06, -.90, .90, .52, 1.38)])
Rear("mine", "…", rear, asks=(…, "open_motor"), opens=(MOTOR,), moving=MOTOR.nodes)
```

- The first word is one of `bus_open.WHAT`: motor, flaps, luggage, roof, filler, front, window. From it come the slider 0 – 100 %, the fact `v.open_motor` (0 … 1) and the hinge in a bus in parts.
- `nodes` = the moving parts and their plain names. Draw a flap in an end with `End.flap`, in a side with `bus_kit.cover`; say how far it stands with `bus_kit.swing(b, {node: v.open_motor})`.
- `motor_room` is the shape behind it (`bus_parts/rooms.py`: motor, sill, filler, front, pack, cooler, bottle, luggage), `room(v)` = the box it may fill. A room is drawn only while its flap is open, or always when the unit has no cover (`bare`).
- Behind the flap the skin needs a hollow of that size (`End.flap` cuts it, in a side leave the outline out of what lies round it): one must not see through the bus.
- A flap that swings out on an arm and stays upright: two hinges, the second `on` the first and turned back by the same angle (`bus_parts/high.hung`: `flap_arm`, `flap`).

**Bands.** `Band(…, arches=True)` (windows of a coach): the panes also meet over the edges of the wheel arches. `v.sweep`, `v.vent`, `v.last`: the black that falls to the front, the bay beside the engine, the last pane.

## Limits

| Triangles | Close-up | Normal | Traffic | Far (part of the whole's 300) |
| --- | --- | --- | --- | --- |
| front | 50,000 | 11,000 | 700 | 0 |
| rear | 25,000 | 9,500 | 700 | 0 |
| a bay | 5,000 | 560 | 86 | 0 |
| a door | 12,000 | 2,400 | 70 | 0 |
| two seats | 2,600 | 420 | 36 | 0 |
| what is fixed inside | 8,000 | 900 | 60 | 0 |
| a person | 2,500 | 280 | 36 | 0 |
| a thing | 16,000 | 900 | 90 | 12 |
| **whole bus** | 300,000 | 60,000 | 6,000 | 300 |
| **articulated, two decks** | 400,000 | 60,000 | 6,000 | 300 |

A bay stands 30 to 50 times on one bus and a row of seats 20 to 50 times: there every triangle counts. The city bus (0888b): 105,000 Close-up, 47,000 Normal, 3,200 Traffic; plain ones up to 118,000, 38,000 and 4,300.

## A bus that bends

It is two (three) bodies. In parts (`B.add(…, parts=True)`) the rear one is the node `body_2`, a hinge "z" at the joint with 54° to each side; its wheels and doors hang on it; the bellows and turntable belong to the body before the joint. **c** makes the bellows bend with it.

`bus_frame.for_drive(sp)` → `(front, rears)`: a `drive_car.Wheeled` and a tuple of `drive_trailer.Trailer`; `drive_trailer.behind(front, track, rears)` gives every body's way and `angles` (radians, frames × joints), its reversing limits and its sentences. The front wheels turn only so far that no joint comes nearer than 4° to its end. **Not solved:** the 24.7 m one steers its last axle in reality; here it follows, so it needs a wider bend.

## Try yours

`tests/test_bus_frame_b.py` measures on the drawn shapes whether two things stand in one place (seats, wheels, stairs, doors, mirrors, roof, joint): run it with your parts, and with more buses: `FRESING_BUSES=0:1250 ~/venv/bin/python -m pytest -q tests/test_bus_frame_b.py` (~70 s).

## Asking a bus

```python
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bus_frame as F

sp = V.new("bus", design="bus_city", length="l3", doors="three")
sp, said = V.change_said(sp, floor="entry")             # what was chosen now stays; what gives way is said in sentences
V.why_not(sp, "length", "l4"); V.problems(sp); V.title(sp)
lay = F.FRAME.layout(sp)
lay.seats, lay.standing, lay.empty, lay.most            # people and tonnes
lay.gaps                                                # the doors: slot, number, x0 … x1, leaves
lay.cells                                               # every tile of both sides
lay.rows, lay.places()                                  # the seats; everything on, in and at it with its room
```

Law in sentences (`REF-buses.md`, part 1): two axles 13.50 m, more 15.00 m, articulated or with a trailer 18.75 m, longer only with the choice "Its own route, with a permit"; 4.00 m high; 4.30 m only where traffic drives on the left (our own limit there: 4.40 m); weight 19.5 / 26 / 28 t (30 t articulated with battery or hydrogen). The bus must carry all its seats taken; what is left is for standing people.

## On offer, and at random (0888g)

A type is on the page with `offered=True`. Random does not read the modules' `weight`: it draws from `bus_uses.py`, by what the bus is for. A new type or a new choice that Random shall use needs a row or a value there, with the
next version (`tasks/0883/USES.md`). Paint that suits a bus: `paint.BUS`; rows "city bus", "coach", "old bus" of `paint.USES`. A new thing or part is on the page by itself.
