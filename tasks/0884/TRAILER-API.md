# How to write a part of a trailer (task 0884a)

For 0884c – m and 0885. The code is on branch `claude/gifted-ride-orfbwk` until 0884a is on `main`: **start from it** (merge it first; 0883a's is in it).
**Read `tasks/0883/TRUCK-API.md` first:** the levels, the three sorts of choice, tags, paint, lamps and nodes are the same here and are not said again. The examples below are run by `tests/test_trailer_note.py`.

## In one minute

- A trailer is one short text of choices. Each choice that has a shape is a **module** in a file of its own, found by its line `MODULE =` or `MODULES =`.
- A module says **how much room it takes, what it needs, how it is drawn**. Places, axles, weights, refusals and what gives way are worked out for it (`trailer_space.py`).
- The twenty of 0836d1 are **starts**: sets of choices in `designs/semi_*.py`. A new trailer is usually a start and one or two new modules.

| Folder in `core/vehicles/` | What | Class | Whose |
| --- | --- | --- | --- |
| `trailer_chassis/couplings.py` · `fronts.py` | king pin, drawbars, ball · straight, neck, goose neck | `Coupling` · `Front` | d; g adds fronts |
| `trailer_chassis/frames.py` | where decks, axles and free sides lie, and the beams | `Chassis` | d (looks), f – i add |
| `trailer_chassis/axles.py` · `stands.py` · `lamps.py` | axle, wheel, guards · legs · rear bar, markers, boards | `Axle`, `Shape` · `Stand` · `Lamps`, `Shape` | d |
| `trailer_extras/things.py` | side guard, boxes, spare wheel, tail lift, ramps, stakes … | `Thing` | d, e, f |
| `trailer_bodies/<name>.py` | one file per body | `Body` | e, f, g, h, i |
| `trailer_loads/<name>.py` | one file per load | `Load` | k, h |
| `designs/<id>.py` | a start | `start(…)` | all |

The files there now are plain shapes of the right size. **Replace them, keep their `id`:** saved trailers name it. Drawing tools of 0836d1 for bodies (curtain, ribbed walls, doors, tank, container …): `trailer_walls.py`; for the frame: `trailer_parts.py`.
Kinds (`semis.py`): `semi_curtain`, `_box`, `_reefer`, `_flat`, `_container`, `_tipper`, `_tank`, `_low`, `_long`, `_heavy`, `trailer_drawbar`, `trailer_car`, `trailer_link`. A new kind is one line there.

## Places

**`d` = metres behind the coupling** (king pin or eye), to the rear; what stands ahead of a king pin is negative. y to the left, z up from the road. The vehicle's own x is 0 at its first axle: x = first axle's d − d.

Every module is drawn in its own coordinates; its zero:

| | d = 0 | z = 0 |
| --- | --- | --- |
| coupling, front, frame | king pin or eye | road |
| axle, legs, rear lamps | its middle; the lamp bar's outer face | road |
| **body** | front edge of the bed | the bed's top (without a bed: the frame's `floor`) |
| **load** | the load's front | what it stands on |
| thing: `side`, `under`, `neck` | its front end | the bed's top |
| thing: `front`, `rear` | the bed's front edge, its rear edge | the bed's top |
| thing: `edge` | its middle; it is repeated along the bed | the bed's top |

`_kit.Bench(v)` takes places as (d, y, z): `box(name, material, (d0, d1), (y0, y1), (z0, z1), rounding, steps, both=, node=)`, `tube`, `side_plate`, `lamp`, `add`; `both=True` = also on the other side; `ready(boxes, far, shares)` gives the model, `boxes` = blocks for far away `(d0, d1, half width, z0, z1)`. `s.near` and `v.near`, `v.close`, `v.pick(…)` as on a truck. `s.frame` = the frame's paint.

## Limits

| Triangles | Close-up | Normal | Traffic | Far |
| --- | --- | --- | --- | --- |
| wheel | 9,000 | 2,600 | 130 | 22 |
| axle | 6,000 | 1,300 | 60 | 0 |
| frame | 40,000 | 12,000 | 1,300 | 60 |
| front | 16,000 | 4,200 | 400 | 30 |
| legs | 12,000 | 2,600 | 200 | 12 |
| body | 90,000 | 24,000 | 2,300 | 90 |
| load | 50,000 | 13,000 | 1,500 | 60 |
| thing | 12,000 | 2,600 | 190 | 12 |
| edge | 900 | 330 | 50 | 0 |
| lamps | 14,000 | 4,200 | 520 | 12 |
| lashing | 30,000 | 9,000 | 700 | 0 |

The whole trailer 200,000 · 60,000 · 6,000 · 300. With more than four lines the wheels and axles take a plainer limit of their own (`wheels`, `axles`; `v.many`). `BUDGET` and `FAR` in `trailer_frame.py`. **Repeat, do not enlarge:** one wheel, one axle, one stake stand many times; a trailer twice as long costs hardly more. Today every module is `close=False`: whoever draws it in detail adds the Close-up.

## A body

```python
# trailer_bodies/tarp_low.py
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Body, Field, Option


def make(v):
    s = Bench(v, zone=1)                                             # zone 1 = the body's paint
    s.box("TARP WALL", "tarp", (0, v.long), (-v.wide / 2 + .02, v.wide / 2 - .02), (.01, v.height), .03, 2)
    if v.bows == "seen":
        for k in range(1, int(v.long / 1.2)):
            s.box("TARP BOW", "alu", (1.2 * k - .02, 1.2 * k + .02), (-v.wide / 2 + .05, v.wide / 2 - .05), (v.height, v.height + .015), .004)
    return s.ready([(0, v.long, v.wide / 2, 0, v.height)])


MODULE = Body("tarp_low", "Low tarpaulin", make, weight=1, asks=("long", "wide", "height"), high=lambda v: v.height + .015, height=(.6, 2.7, .05, 1.2), dense=1.6, mass=.9,
              needs=(("level", "It needs a level bed from front to rear"),), fields=(Field("bows", "Bows", (Option("hidden", "Hidden"), Option("seen", "Seen"))),),
              usual={"left": ("side_guard",), "right": ("side_guard",), "under": ("air_tanks",)}, close=False)
```

- `v.long` = the bed's length, always known. `height=(least, most, step, usual)` makes the choice `body_height`; `v.height` is always a number. Usual height: what is left under 4.00 m, at most the usual one.
- `width=` over all when it is not the bed's · `conditioned=True` up to 2.60 m · `closed=False` = something can stand on the bed · `edge` = the floor's edge under it (`alu`, `steel`, `painted`, `box`) · `out(v)`, `back(v)` = how far it stands out in front and behind · `dense` = tonnes on a metre when nobody says a weight.
- `usual` = what a trailer with it has; any choice may be named there. `states=(Field("tip", …),)` = a choice under its own name on the trailer (0884j moves it); `special(v)` = it is at work, not on the road.
- **Since 0884e a `Body` may also say:** `poses={state: {option: {node: share}}}` = the state is a pose of parts with hinges, not another shape · `only={state or own choice: (own choice, (values))}` = shown only then · `side(v)` = metres it reaches beside the bed (a door, an awning) · `says(v)` yields `(sentence, *fields)` = what cannot be in this body.
- `Chassis.trough(q)` = `(from, to, depth)` of a well for coils, or `()`; a body asks for `trough`. A `kit.Door` turns about `"z"`, `"y"`, `"x"` or slides.
- **Closed bodies:** the shared tools are in `trailer_bodies/_closed.py` (walls with holes, rear doors, roller, side door, cargo, lamps); `box.py` shows how.
- A body for one frame only: the frame `gives=("mine",)`, the body `needs=(("mine", "It needs …"),)`; a frame without a bed is closed to `open` by itself.

## A thing

```python
# trailer_extras/example_box.py
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Number, Thing


def make(v):
    s = Bench(v)
    y = v.wide / 2
    s.box("CHAIN BOX", "plastic", (0, v.length), (y - .55, y - .04), (v.hang - .52, v.hang - .02), .03, v.pick(3, 2, 0))
    return s.ready([(0, v.length, y, v.hang - .52, v.hang - .02)])


MODULE = Thing("chain_box", "Chain box", make, where="side", asks=("wide", "hang"), fields=(Number("length", "Length", .5, 1.5, .05, "m"),), room=lambda v: v.length, grow="length", likes=1.0, tall=.54, mass=.05, close=False)
```

- `where` = `side` (lists `left` and `right`), `under`, `front` (`front_things`), `neck` (`neck_things`), `rear`, `edge`. Draw side things for the **left**; the right one is mirrored.
- `room(v)` = metres it takes along the trailer. `grow` = the number made to fit when it is automatic, up to `likes`. `fills=True` = along what is left. `lanes`: `side` beside the beams, `middle` between them. `behind=True` = behind the wheels when there is room.
- For `side` and `under` z = 0 is the road and `v.hang` is the height it hangs from; `tall` = how far it hangs down.
- `edge`: `step` = about every how many metres; `joined=True` = pieces of `step` metres laid end to end, as many as fit (a rail, a strip of tape). `rear`: `slots` = what it takes (`floor`, `low`, `hook`), `room` = how far it stands out. `couplings=lambda v: {"drawbar": (x, z)}` = a second trailer can hang on it.

## A load

```python
# trailer_loads/pallets.py
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Load, Number


def rows(v):
    return int(v.rows or 6)


def make(v):
    s = Bench(v)
    for k in range(rows(v)):
        s.box("PALLET LOAD", "wood", (.82 * k, .82 * k + .80), (-1.2, 1.2), (.15, 1.5), .01, both=False)
        s.box("PALLET", "wood", (.82 * k, .82 * k + .80), (-1.2, 1.2), (0, .144), .004)
    return s.ready([(0, .82 * rows(v), 1.2, 0, 1.5)])


MODULE = Load("pallet_rows", "Pallets, two side by side", make, fields=(Number("rows", "Rows", 1, 16, 1),), size=lambda v: (.82 * rows(v) - .02, 2.4, 1.5), mass=lambda v: 1.0 * rows(v),
              needs=(("open", "It needs an open bed"),), close=False)
```

`on`: `bed` (in the middle of the longest bed that takes it), `locks` (a container), `ends` (**the load is the beam**: it reaches from one support to the other; blade, tower section, long tube). `size(v)` decides; too long or too heavy is a sentence.

**A load that suits the bed and is tied down (0884k).** `asks=NEEDS` of `trailer_loads/_goods.py`, then `room(v)` = the bed's free length, width, height and tonnes; the choice `FILL` = full, half, a few. `blocks=lambda v: (loads.box(0, 1.2, .5, 1.1), …)` says where straps go: each `Block` is from … to along the load, its outline across (y, z) and, for a machine, its `grips` for chains. Straps, chains, net, cover, corner guards then come by themselves (`Layout.tied()`), clear of stakes and of the gap in a pulled-out bed. `tie="chains"` for a machine, `every` = metres between straps, `spans=True` = stiff enough to lie over that gap.

## A frame

```python
# trailer_chassis/frame_example.py
from ._kit import Bench, deck
from ..trailer_frame import Chassis, Deck, Lay


def lay(q):
    rear = q.whole - q.ahead                                         # q = trailer_space.Layout, its numbers worked out
    return Lay((Deck(q.front_d, rear, q.floor),), rear, q.group(rear), ((q.front_d + .05, rear - .3),))


def make(v):
    s = Bench(v, v.paint)
    s.girder([(-v.ahead, v.floor - .04), (v.rear - .05, v.floor - .04)], [(-v.ahead, v.floor - .14), (1.6, v.floor - .14), (2.6, v.floor - .5), (v.rear - .05, v.floor - .3)], .6)
    deck(s, -v.ahead, v.rear, v.floor, v.wide)
    return s.ready([(-v.ahead, v.rear, v.wide / 2, v.floor - .3, v.floor)])


MODULE = Chassis("plain_beams", "Two plain beams", make, lay=lay, asks=("ahead", "rear", "floor", "wide", "paint"), numbers={"length": (7.0, 14.0, .01, 12.0), "floor": (1.1, 1.5, .01, 1.3)},
                 fronts=("straight", "level"), lines=(1, 4), over=.2, girder=.6, under=lambda q: q.floor - .5, gives=("floor", "level"), usual={"body": "open"}, close=False)
```

- `Lay(spots=…)`: where a 20 ft container alone may stand, the rearmost first. `gives=("walls",)`: beams stand along the low bed, no stakes or rings there. `gives=("second",)`: a body ends with the last bed, the fifth wheel is behind it.
- `lay(q)` says where decks, axles and the free length for things lie. `q` has `whole` (its length), `front_d` (= −`ahead`), `floor`, `bed`, `neck`, `n` and `nf` (lines at the rear, at the front), `pitch`, `pull`, `tyre`; `q.group(rear)` = the axles with their overhang. `frames.py` shows two decks, wells and lines before the bed.
- `numbers` = what can be sized: `length`, or `bed` when the length follows from the axles; `floor`. `pull=(first, each further one, step)` with a choice `tubes`. `widens`. `lines`, `front_lines`, `tyres`, `axle`, `fronts` = what it goes with, the first is what it gets.
- `low=lambda v, d: …` (0884d) = the lower edge of the beams `d` metres behind the king pin. Axles, guards, flaps and boxes hang from it (`v.hang`); without it they hang a fixed distance under the bed, and may touch nothing.
- `U.service(s, top, bottom, y, axles, tyre_r, a)` in `trailer_chassis/_under.py` = pipes, brake valve, cross members and type plate along a two-beam frame, in one line.
- For the driving (0884b): the shapes of an axle, its arms, knuckles and rods are pieces on the node `body`; only the wheels have nodes of their own.
- Tags of frames: `floor` (a bed), `level` (from front to rear, for closed bodies), `locks`, `saddles` (tanks), `tips`, `beam` (two supports), `second` (a trailer behind it), `light` (behind a car), `boards`.

## Since 0884f: what opens, and what one load asks of its bed

- **What opens:** a body's or a load's `states` = choices whose first option is "at rest"; `away = {(state, option): {node: share 0 … 1}}` says which part goes how far. `pose()` reads it, 0884j moves the same parts. Every node has a `Door` in `s.m.doors` and a name in `moves`.
- **Hinges:** `Door(how=…)` "z" (a door), "y" (a tailgate), **"x"** (along the vehicle: drop boards, tipping to the side), "slide".
- `aside` = room a movement needs beside the body; `within` = a load stands between the boards; `room`, `bays` = a tank's compartments, the bunks a timber load lies on.
- **A load on a "seat"** (`on="seat"`) stands on what its frame gives it: the coil trough, the glass rack's ledges. `special` = the kind of bed it asks for; another bed refuses it in a sentence.
- A frame's `pulls(sp …)` = how far it pulls out for the load that is on it (45 ft container: 1.524 m); `well` = the body starts at the frame's floor.
- Containers: `trailer_loads/containers.py`; their castings stand on `GRID` (5.853 m, ISO 668).

## Since 0884h: boats, and vehicles as the load

- **A boat** is a load with `hull=` (its key for `boat_fit.hull`). The frame `gives` "keel", the body "holds"; body and frame then have `v.boat` (key, where its bow stands). `boat_fit.pairs / rests / keel_at` say where a pair of arms, a pad and a block go. A hull of your own: `boat_fit.put(name, points, triangles)`.
- **A frame that sinks** says `sinks` (metres) with a state; everything on the node `deck_down` goes down with it. `rides` = the node body and load go along with.
- **A body that carries by itself** (cars on decks) says `carries` (tonnes) and `refuses` (each fault of its own choices: a sentence and the choices that can give way). A load's `reach` = how far it hangs over the step in front of its bed.

## A coupling, a front, an axle, legs, lamps

One of each class in `trailer_chassis/` shows how: `couplings.py` (`how`, `height`, `ahead`, `wide`, `turns`, `fold`), `fronts.py` (`length`, `deck`, `clear`), `axles.py` (`track`), `stands.py` (`at`, `y`, `couples`), `lamps.py`. What each says is written beside it in `trailer_frame.py`.

## A start

```python
# designs/semi_example.py
from ..trailer_frame import start

DESIGN = start("semi_example", "Flat bed, short", "semi_flat", {"frame": "ladder", "body": "open", "length": 10.2, "axles": 2, "left": ("tool_box", "side_guard"), "lamps": "round"},
               weight=1, colour="RAL 3003", about="Two axles, for work in town.", offered=False)
```

Say only what differs from what the frame and the body usually have. `offered=False` until the owner has seen it. A number holds as long as the part it belongs to is the start's.

## What there is to ask

`V` = `fresing_render.core.vehicles`; `V.fields`, `V.value`, `V.options`, `V.why_not`, `V.change_said` as for a truck. `lay = trailer_frame.FRAME.layout(sp)`:

| | Gives |
| --- | --- |
| `lay.size()`, `lay.places()`, `lay.pieces()`, `lay.axle_list()` | size, what hangs where, the shapes, the axles |
| `lay.empty`, `lay.most`, `lay.weight`, `lay.on_pin` | tonnes: the trailer, what it may carry, its load, on the king pin. An **automatic** weight is what it may carry, not what lies on it |
| `lay.loaded`, `lay.pin_now`, `lay.axles_now`, `lay.gross()` | does it carry something (a load, or a weight that was chosen); what rests on the truck and on the axles then, else empty. These are held against the truck, the dolly and the 60 t |
| `lay.swing()`, `lay.clear()`, `lay.bar()` | how far its front reaches round the king pin; what is free behind the king pin; from the eye to the bed |
| `lay.hitch()`, `lay.couplings()` | what it is pulled by, what can hang behind it: `{"drawbar": (x, y, z)}` |
| **`lay.drive()`** (c) | the numbers `core/drive_trailer.Trailer` takes: axles with their steering, hitch, fold, a second trailer's coupling. Angles in degrees |
| **`lay.moves()`** (j) | every part that moves: `node`, `name` in plain words, `pivot`, `how`, `far`, `carries` |
| `spec.train(sp)` | the vehicle and all trailers behind it, each with its x |

**Names that never change with the length:** `wheel_1l`, `wheel_1r`, `wheel_2l` … front to rear, `legs`, `dolly` (what turns with the drawbar), `ramps`, `tail_lift`, `tip`, `tailgate`, `door_rl`, `door_rr`, `door_side` (right), `door_side_l`, `boards_l`, `boards_r`, `roof_up`, `ramp`, `platform` + `platform_up`, `slide_out`, `floor_a` `floor_b` `floor_c`, `bolster_f`, `bolster_r`. (Pulling out is the choice `pull`: the shapes are made for that length, it is no hinge; the tubes of 0884g's frames slide in one another and still overlap at every length, so a move may step the number.) A new moving part: `node="…"`, a `Door` in `model.doors`, and `moving={"node": "Its name in plain words"}` on the module.

**Small ones (0884i).** Kinds `trailer_site`, `trailer_caravan`, `trailer_farm`. Behind a ball trailer and load weigh at most 3.5 t (`BALL_MOST`); a machine or a caravan counts with its own weight (`Body.mass`). Moving parts, by name: `ramp_l_out` + `ramp_l` (pulled out, then laid down), `ramp_front`, `flap_rear`, `door`, `shutter_1` …, `steady_fl` … (corner legs), `hood`, `hatch_1l` …, `mast_1` … `mast_5` (each carries the next), `arms`, `drum`, `board`, `shield_l`, `lid`, `arm`, `boom_l`. **No vehicle has a ball yet:** a car or a van that pulls one gives `couplings` `{"ball": (x, 0, .42)}`.

**Steering** (`steering`, `steered`): `stiff`, `self`, `led`, `bogie`, `lines`, `hand`: the names of `core/drive_trailer.KINDS`. For 0847's rig (RIG-API, section 5): the leader of the front axle is the coupling, the second leader for the rear is the bed; `drive()["steering"]["lines"]` says which lines turn (0 = the first).

**Second trailer:** the thing `hook`, or the frames `link` and `dolly` (a fifth wheel). `sp["trailer"]` may itself have a `trailer`.

## Heavy and long (0884g)

Starts: `semi_low_*` (5), `semi_long_*` (4), `semi_heavy_*` (6), `trailer_drum_big`, `trailer_drum_small`, `semi_drum_three`, `semi_drum_beam`. Files: `trailer_chassis/heavy_low.py`, `heavy_long.py`, `heavy_modules.py`, `drums.py` (shared tools `_heavy.py`), `trailer_bodies/saddles.py`, `trailer_loads/heavy.py`, `trailer_extras/heavy.py`.

- **What a frame may now also say:** `rows(q)` = places of the lines across the trailer, for modules side by side (`(0.0,)` = one) · `follows` = nothing stands between front and rear, the load holds them together · `tare` = tonnes of its own · `slow` = driven slowly, so its tyres carry that many times more · `Lay.laid` = where the load lies when that is not a bed.
- **What a load may say:** `round=True` = it needs saddles, not a flat floor · `on="shaft"` = it hangs on arms (a frame that `gives` "drum"). `q.carried()` = (length, width, height, round) of the load that is chosen: **saddles, arms, girders and the gap between two module groups fit themselves to it** (0884h: use the same).
- **What a load stands on:** `feet(v)` = metres from its front where it stands across the trailer; the frame lays its cross bars there (fact `bars`, `_heavy.bars(v, …)`). `rails(v)` = it stands on two skids along the trailer, this far from the middle. A frame whose wheels stand up through the bed says `pack(q)` = how high the timbers under the load are.
- **A long load** reaches at most 1.90 m ahead of the king pin (`trailer_space.NOSE`); the rest stands out behind.
- **Facts for shapes:** `laid`, `widen`, `rows`, `carried`. `v.many`: 1 = more than four lines, 2 = more than twelve, 3 = such a wheel between two rows, 4 = more than twenty.
- **Tags:** `own_wide` (the frame draws its own widening, no brackets), `front_steers` (the lines before the bed turn too), `drum`.
- **What moves (0884j):** `ramps`, `ramp_rams`, `ramp_ends` (move the first two together, the ends after them), `drum_1` … `drum_3`, `drum_arms` (the drum goes along), `neck` (comes off), `bolster_f`, `bolster_r`, `fifth`. By a number: `pull`, `widen`, `bed`, `floor`.
- **Pictures:** `tasks/0884/heavy_pictures.py`.

## Rules worked out for you, and where they come from

- **On the road** (Directive 96/53/EC, Annex I): 2.55 m wide, 2.60 refrigerated, 4.00 high, 12.00 from king pin to rear, 2.04 from king pin to a front corner, 16.50 and 18.75 m together, tonnes by axle group (`group_road`).
- **Turning:** from the king pin to the middle of the stiff axles at most 8.13 m at 2.55 m wide, worked out from the 12.50 / 5.30 m ring; axles that steer do not count. So a long low flat bed gets steered axles by itself, or is refused.
- **Larger only with `permit="yes"`** ("Wide or long load"); boards come by themselves. Not for a closed body.
- **`long_set="yes"`** = a long combination up to 25.25 m, 60 t, three vehicles (the Netherlands). **Not read at the source:** RDW's and the Staatscourant's pages could not be opened from the sessions; the numbers come from a web search's extracts ([RDW](https://www.rdw.nl/zakelijke-partners/exceptioneel-transport/ontheffing-aanvragen-voor-exceptioneel-transport/aanvragen-jaarontheffing-lzv), [Staatscourant 2012, 26634](https://zoek.officielebekendmakingen.nl/stcrt-2012-26634.pdf)). Which axles and couplings are allowed in it is not checked.
- Behind another trailer (`Layout.second`): the height of its fifth wheel, the second one's front against the first one's body, the first one's rear end against the second one's legs, what its axles carry with both, 0.80 m at a drawbar.
- Behind a truck (`trailer_space.together`): the truck's rear end must clear legs and neck in a bend; the weight on the king pin must suit the truck. The trailer's front against the cab, heights and the drawbar's gap: 0883a's `truck_space`.

What gives way first is `TrailerFrame.order`. A tyre, a length or a thing never changes the frame, the coupling or the body: it is refused with a sentence instead.

## Before you push

`~/venv/bin/python -m pytest -q tests/test_trailer_frame.py tests/test_trailer_note.py`: it takes every module that is there and says what is over its limit, larger than it says, or stands inside something else.

## Wind turbine parts (0884n)

Kind `semi_wind`; starts `semi_wind_flat`, `_dollies`, `_lifter`, `_tower`, `_nacelle`, `_base`, `_hub`. Loads from numbers: `core/vehicles/wind_loads.py`.

- **`wind_loads.Blade(long, root, chord, bend)` / `Tower(long, low, high)`**: `ring(d, n)`, `skin(places, n, hold)`, `tonnes`, `middle`, `ends`. For 0890e (ships) and 0889 as they are: metres, `d` behind the round end, whose axis is y = 0, z = 0. A blade lies leading edge down, turned straight between its root and its rest (`REST` = 0.72 of its length).
- **The user's own:** `find(points, triangles)` (metres) → `Found` (`what`, `place`: its mesh to the load's coordinates, `sure`, `why`); a `ValueError` in words when it is no blade or tube. Its bend may be to either side (`bend` < 0 = the mirror picture: a rotor that turns the other way). `choices(found.what)` = what to give `V.change` (a `ValueError` when no carrier is made for its size: a file in millimetres read as metres says so). The load `wind_own_blade` / `wind_own_tower` draws nothing: the user's mesh goes there with **`lay.own_load(found)`** = 4 x 4 from the mesh to the trailer's coordinates, turned straight so its far end lies in the saddle, raised and turned as its carrier stands now. Ask `sure` first and show `why`. **The window for it is not built** (0884c / the page).
- **A body that holds a load by its round end** says `hold(q)` (where), `carries` (which moving part takes it along), `moved(q, own)` (how it stands now, innermost first), `poses` (its numbers and the hinge each one turns). The load gets it as the fact `stands` and says `on="held"`.
- **Two ends the load itself holds together:** the frame says `rests(q)`; the weight on truck, front dolly and rear dolly follows from it. **A load that reaches behind the axles:** the body says `steady(q)` (its ballast, where); too far = refused with a sentence.
- **For j:** `lay.moves()` = the hinges, `lay.slides()` = what goes by a number: `body_raise` 0–60°, `body_turn` ±180°, `body_lean` ±10°, `body_up`, `body_grip`, `pull`. `how` may now also be `"x"` (about the trailer's length: + lifts its left side).
- **For c:** the lifter is made with z = 0 as the deck it stands on, so 0889a's self-propelled modules can carry the same body. Not joined yet: those modules were not on `main`.
- **A whole transport:** `wind_convoy.transport("blade", load_length=74)`, `day(Turbine(...))` → `[Placed(spec, x, name, role, y)]`; `blender/wind_convoy.add(scene, row, at, heading)`. A truck that cannot carry the king pin's tonnes gets other axles by itself (`8x4_tractor`, new). A permit of the trailer now counts for the truck in front of it too.
- **Not calculated:** how a blade bends, the wind on a raised one (`wind_loads.SAID`: every page that offers these says it).
