# How to write a part of a train (task 0905a)

For 0905b – g. The code is on branch `claude/affectionate-einstein-r8aunf` until 0905a is on `main`: **start from it** (merge it first; 0883a's is in it).
**Read `tasks/0883/TRUCK-API.md` first:** the levels, the three sorts of choice, tags, paint and nodes are the same here and are not said again. The examples below are run by `tests/test_train_note.py`. Sizes: `REF-trains.md`.

## In one minute

- **A vehicle** (locomotive, wagon, coach, metro car, tram body) is one short text of choices. Each choice that has a shape is a **module**, found by its line `MODULE =` or `MODULES =` in `core/vehicles/trains/`.
- A module says **how much room it takes, what it needs, how it is drawn**. Places, axle loads, weights, refusals and what gives way are worked out for it (`train_space.py`).
- **A train** is vehicles behind one another, each either way round (`consist.py`). Some rows stay together: a **unit**.
- `trains_plain/` holds plain shapes of the right size for everything. **To replace one, write a module with the same `id` in `trains/`**: it takes the plain one's place by itself; saved trains name the `id`, so never change it. Do not edit `trains_plain/`.
- The kinds are `rail_loco`, `rail_wagon`, `rail_coach`, `rail_metro`, `rail_tram` (`rails.py`).

| Role | Class (`train_frame.py`) | What | Plain ones in |
| --- | --- | --- | --- |
| body | `Body` | what stands on the running gear | `locos.py`, `wagons.py`, `cars.py` |
| head | `Head` | what a body ends in: cab, gangway, nose, balcony | `heads.py` |
| gear | `Gear` | a bogie, one axle in guides, axles in a stiff frame | `gear.py` |
| end | `End` | the coupling and what it stands on there | `ends.py` |
| thing | `Thing` | pantograph, tank, air conditioner, lamps, tail boards | `things.py` |
| load | `Load` | container, timber, coil, machine | `loads.py` |
| shape | `Shape` | `wheelset`, `beam`, `stand`: one of each | `gear.py` |
| start | `Start` | a real sort of vehicle as a set of choices | `trains/starts_*.py` |
| unit | `Unit` | a ready row | `trains/units.py` |

## Places

Metres, x to the front, y to the left. **The vehicle's x = 0 is the middle between its two couplings' faces, z = 0 the top of the rail.** Coupled vehicles stand exactly their lengths over the couplings apart.

| Module | x = 0 | z = 0 |
| --- | --- | --- |
| body | the body's middle; `v.length` = without heads and couplings | rail |
| head | where it meets the body, stands out to +x (the rear one is turned for you) | rail |
| gear | its pivot | rail |
| `wheelset` | the axle | the axle |
| end | the coupling's face; the body begins `v.reach` behind it | rail |
| thing `where="roof"` | its front end, it goes to −x | the roof |
| thing `where="below"` | its front end, it goes to −x | rail (`v.floor` = the floor) |
| thing `where="end"` | the end's wall, stands out to +x | rail |
| load | its middle | what it stands on |

`trains/_kit.py`: `Bench(v, zone)` with `box(name, material, (x0, x1), (y0, y1), (z0, z1), rounding, steps, both=, far=)`, `side`, `section`, `drum`, `rail`, `lamp_at`, `lamps_three`, `heap`, `add`, `ready()`. `both=True` = also on the other side, `far=True` = also the block seen from far away. `s.near`, `v.near`, `v.close`, `v.pick(…)` as on a truck. Paint: zone 0 = the first colour (cab), zone 1 = the second (body).
`sized(asks, …)` gives a body the choices width, floor and height (`body_across`, `body_bed`, `body_top`).

## Limits

| Triangles | Close-up | Normal | Traffic | Far |
| --- | --- | --- | --- | --- |
| body | 90,000 | 16,000 | 1,700 | 60 |
| head | 50,000 | 9,000 | 900 | 48 |
| bogie | 24,000 | 5,000 | 320 | 24 |
| set | 5,000 | 900 | 110 | 12 |
| bogies | 9,000 | 1,300 | 100 | 24 |
| sets | 2,000 | 260 | 40 | 12 |
| beam | 5,000 | 900 | 60 | 0 |
| end | 9,000 | 1,300 | 120 | 24 |
| thing | 12,000 | 1,800 | 120 | 12 |
| load | 24,000 | 3,200 | 260 | 12 |
| stand | 3,000 | 500 | 40 | 0 |

`set` = one wheelset. The whole vehicle 300,000 · 60,000 · 6,000 · 300: when all pieces together are over it (two cabs on four bogies), each gives a few hundredths of its own, by itself (`BUDGET["whole"]`, `modular.fair`); inside it nothing changes. With more than four bogies the bogies and wheelsets take the plainer lines `bogies` and `sets` (`v.many`). `BUDGET` and `FAR` in `train_frame.py`. Shapes are shared: forty equal wagons cost one. The plain modules are `close=False`: whoever draws one in detail adds the Close-up.

## A body

```python
# trains/example_shed.py
from ..train_frame import Body, Field, Option
from ._kit import Bench, sized


def make(v):
    s = Bench(v, 1)
    s.box("SHED SHELL", "body", (-v.length / 2, v.length / 2), (-v.wide / 2, v.wide / 2), (v.floor, v.high), .06, 2, far=True)
    s.box("SOLE BAR", "chassis", (-v.length / 2, v.length / 2), (.95, 1.05), (v.floor - .25, v.floor), .01, 1, both=True)
    if v.ribs == "yes" and v.near:
        for k in range(1, int(v.length / 1.5)):
            x = -v.length / 2 + 1.5 * k
            s.box("RIB", "body", (x - .04, x + .04), (v.wide / 2, v.wide / 2 + .03), (v.floor, v.high - .1), .005, 1, both=True)
    return s.ready()


MODULE = Body("shed", "Shed", make, kinds=("rail_wagon",), length=(9.0, 24.0, .01, 14.0), over=2.8, clear=lambda v: v.bed - .25, holds=lambda v: 60.0, mass=lambda v: .7 * v.length,
              usual={"gear": "goods", "head": "wall", "tail": "wall", "body_across": 2.8, "body_bed": 1.2, "body_top": 3.9},
              **sized(("wide", "floor", "high", "length"), fields=(Field("ribs", "Ribs", (Option("yes", "Yes"), Option("no", "No"))),)))
```

- `length` = least, most, step, usual **over the couplings**. `over` = from the coupling's face to the pivot. `clear` = its lowest part over the bogies: too low is a sentence.
- What it asks for (`asks`) comes from `FACTS` in `train_frame.py`: `length`, `wide`, `floor`, `high`, `front_x`, `rear_x` (the pivots, from the body's middle), `low` (free length between the bogies), `gear_high`, `fill` (0 … 1), `loaded`, …
- **It holds something:** `holds(v)` = tonnes; the choice `load` appears, `v.fill` says how full.
- **Something stands on it:** `gives=("bays",)` and `bays(v)` → `Bay(x0, x1, z, width, takes)`; `takes` = `container`, `flat`, `coil`, `vehicle`, `semi`, `model`; `pin` = x where a trailer's king pin usually stands; `high` = height free under a deck above; `strict` = nothing wider than `width`. The choices `loads` and `carries` appear.
- `room(v)` = metres it needs at least from floor to top (a door). `roof(v)` = stretches where things can stand; `belly(v)` = height free under the floor; `low(v)` = metres in its middle that hang low; `doors(v)` = `(x, width, floor there)`; `waist(v)` = height of a two-colour line.

- **Since 0905b:** `says=("number", "name", "mark")` = what it has a place for (also on a `Head`; `words.strip`, `Model.logo`: `TRAIN-WAY.md`) · `zone=1` = may be painted beside the cabs, 0 = in their colour · `stand(v)` = the height roof things stand on when the roof
  is lower than `high` · a `Text(id, label, …)` field is a text the user types; in a load it is that thing's own.

## A head, a coupling

```python
# trains/example_ends.py
from ..train_frame import End, Head
from ._kit import Bench


def nose(v):
    s = Bench(v, 0)
    s.box("NOSE SHELL", "body", (0, 1.2), (-v.wide / 2 + .1, v.wide / 2 - .1), (v.floor - .2, v.high - .1), .3, 4, far=True)
    s.lamps_three(1.2, 1.6, v.high - .5)
    return s.ready()


def hook(v):
    s = Bench(v)
    s.box("HOOK", "steel", (-v.reach, 0), (-.06, .06), (v.end_z - .08, v.end_z + .08), .02)
    return s.ready()


MODULES = (Head("nose", "Short nose", nose, kinds=("rail_loco",), long=lambda v: 1.2, mass=1.0, asks=("wide", "floor", "high", "end"), close=False),
           End("hook", "Plain hook", hook, joins=("hook",), height=(.8, 1.0, .9), reach=.4, bend=60, mass=.1, asks=("end", "end_z", "reach"), close=False))
```

- Two ends couple when they share a word in `joins` and their heights differ by at most `apart`. In use: `screw` (buffers), `type10`, `metro`, `tram`, `tram_rod` (an old tram's rod with a pin), `knuckle`, `sa3`, `link`, `bar`, `joint`, `arm`.
- `support`: `own` (a bogie of its own near that end) · `shared` (it stands on the bogie under the coupling and takes the neighbour's end on it) · `rests` (on the neighbour) · `carries` (on its own bogies, and a neighbour rests on it). A joint is always one `rests` against one `shared` or `carries`.
- **Lamps:** `s.lamp_at(name, "white" or "red", place)`. Never choose the function yourself: white and red of each end have their own, and `Row.lamps()` says which are on.

## A bogie

```python
# trains/example_gear.py
from ..train_frame import Gear
from ._kit import Bench


def make(v):
    s = Bench(v)
    s.box("BOGIE SIDE", "chassis", (-1.4, 1.4), (.95, 1.05), (.3, .75), .03, both=True, far=True)
    s.box("BOLSTER", "chassis", (-.3, .3), (-1.0, 1.0), (.5, .9), .03)
    return s.ready()


MODULE = Gear("short_goods", "Short goods bogie", make, kinds=("rail_wagon",), axles=lambda v: (.9, -.9), wheel=lambda v: .46, half=lambda v: 1.4, high=.9, load=22.5, speed=120, bend=75, mass=4.4, asks=("axles_x", "wheel_r"), close=False)
```

- **Do not draw wheels in it:** the wheelsets are put in at `axles` for you and turn by themselves. `mass` is the bogie **with** its wheelsets.
- `driven(v)` = numbers of the axles with a motor. A vehicle has power and pull only with a gear that has some.

## A thing, a load

```python
# trains/example_things.py
from ..train_frame import Load, Number, Thing
from ._kit import Bench


def horn(v):
    s = Bench(v)
    s.box("HORN", "steel", (-v.long, 0), (-.2, .2), (0, .15), .02)
    return s.ready()


def crates(v):
    s = Bench(v)
    s.box("CRATES", "wood", (-v.long / 2, v.long / 2), (-1.1, 1.1), (0, 1.4), .02, far=True)
    return s.ready()


MODULES = (Thing("horn", "Horn", horn, where="roof", kinds=("rail_loco",), fields=(Number("long", "Length", .3, .8, .1, "m"),), usual={"long": .5}, room=lambda v: v.long, high=lambda v: .15, mass=.02, close=False),
           Load("crates", "Crates", crates, on="flat", fields=(Number("long", "Length", 1.0, 12.0, .1, "m"),), usual={"long": 4.0}, size=lambda v: (v.long, 2.2, 1.4), full=6.0, most=40.0, close=False))
```

- Lists: `roof`, `below`, `front_on`, `rear_on` for things, `loads` for loads. `room(v)` = metres it takes; `grow` = its number made to fit when it is automatic, up to `likes`; `most` = how many. `power` = volts from a wire (a pantograph).
- A load's weight is the choice `tonnes` of its entry, else `full`: `["c40", {"tonnes": 28}]`.
- **Other vehicles and models on a wagon:** `carries` = `[{"vehicle": <its text>}, {"model": "Pump", "size": [6, 2.5, 2.4], "tonnes": 18}]`, each with `at` (metres from the wagon's middle; without it the first free place) and `turned`. A trailer goes into a bay that takes `semi`; the stand is put under its king pin. `lay.stands` says where each one's zero goes: whoever puts the wagon into the scene puts them there.

## A start, a unit

```python
# trains/example_starts.py
from ..train_frame import Field, Option, Start, Unit

MODULES = (
    Start("example_open", "Open wagon, short", kind="rail_wagon", usual={"body": "open", "length": 12.0, "pivots": 7.0}, tare=20.0, weight=1, source="REF-trains.md 2.4"),
    Unit("example_pair", "Two open wagons", kind="rail_wagon", close=False, fields=(Field("face", "They stand", (Option("same", "The same way"), Option("back", "Back to back"))),),
         cars=lambda v: (("example_open", {"rear": "bar"}, False), ("example_open", {"front": "bar"}, False)) if v.face == "same" else (("example_open", {"rear": "bar"}, False), ("example_open", {"rear": "bar"}, True))),
)
```

- Say only what differs from what the body usually has. `tare` = the real one's empty weight: the body is made to weigh what is missing. `bend` = the smallest radius when the real one's is known.
- `offered=False` until the owner has seen it. No make, no railway company, no type name.

## A vehicle, a train

```python
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import consist as C

wagon = V.new("rail_wagon", design="rail_container_60", loads=("c20", ["c40", {"tonnes": 24}]))
t = C.new("electric", (wagon, 10), ("unit", "container_90"), ("tank", 4))
row = C.Row(t)
row.length, row.mass, row.power, row.pull, row.speed, row.bend, row.title()
row.faults()                                                         # [Say(text, cars)], [] = everything goes together
C.fits(row, C.Track(gauge=1.435, radius=150, axle=22.5, platform=400, edge=.76, outline=(3.15, 4.65), grade=10, wire=True))
text = C.write(t)                                                    # what a project stores; C.read(text) gives the train back
```

- A design's id is `rail_` + the start's. `V.fields`, `V.change_said`, `V.why_not` as for a truck.
- `C.add(t, item, at, turned)`, `remove`, `turn`, `reverse`, `split(t, at)`, `join(a, b)`, `apart` (a unit into single cars), `replaced(t, k, text)`. All give a new train, or a `ValueError` with a sentence. A unit goes, turns and stays whole. Put lists of cars together with `join` or `add`, never with `+`: they number the units.
- `faults()` = the train by itself: couplings, heights, gauge, an end that rests on nothing, axle loads with the neighbour's weight. `fits()` = the train on a track. Both only say it, they forbid nothing. A vehicle this app does not know keeps its place in the text and is named; it has no length and couples with nothing.

## For whoever drives it (0905e)

| | Gives |
| --- | --- |
| `row.cars` | `Car`: `k`, `sp`, `lay`, `turned`, `at` (**its x = 0, metres behind the train's front**), `front`, `rear`, `axles` (tonnes on each), `behind(x)` |
| `row.runs()` | every bogie and beam front to back: `Runs(car, name, kind, at, axles, radius, on, shared)`, places in metres behind the front |
| `lay.supports` | the same on one vehicle: `name`, `kind` (`bogie`, `beam`), `x`, `on` (the beam it is under, "" = the body), `axles` (from the pivot), `sets` (names of its wheelsets), `turned`, `shared` |
| `lay.pivot`, `lay.rests` | {"front": x, "rear": x} of what the body stands on at each end, {end: x} where it rests on a neighbour |
| `row.lamps(forward)` | per car {lamp function: 1.0}: white at the end that goes first, red at the last |
| `row.pull`, `row.power`, `row.driven`, `row.mass`, `row.needed(grade)` | kN, kW, tonnes on driven axles, tonnes, kN to get going on a climb |
| `lay.swing(R)`, `row.room(R)`, `lay.off(end, R)` | room in a bend; where a coupling's middle stands beside the track's middle |
| `lay.required_width(R)` | the width of the room it takes in that bend: `fits` holds it against `Track(outline=…)`. A track that has more room in its bend says so: `Track(wider=metres on each side)` – how much real ones have was found in no source that opens |
| `row.locks(i)` | the radius under which the buffers at coupling i (`row.joints()[i]`) can lock |
| `row.doors()` | (metres behind the front, width, floor, car) on each side |

**Nodes that never change with the length:** `bogie_1`, `bogie_2` … and `beam_1` … from the front, `set_1`, `set_2` … the wheelsets from the front. A bogie turns about its pivot, a wheelset about its axle, a body lies between its two pivots. A body that rests on neighbours (a tram's hanging one) lies between the neighbours' ends.
Put in the scene with `parts=True` (`blender/vehicles.add`), each of these is an object of its own under the vehicle's root, none under another: a wheelset does not follow its bogie by itself.

## Not in it

- **It is no design tool.** Weights are the real ones' where a source gave them, the rest are estimates; pull without a number is a quarter of the driven weight; 5 kg a tonne to get going is an estimate.
- Double-stack well wagons and the stand for a trailer's king pin are only plain shapes: 0905b, c. The outline counts a pantograph as folded.
- Doors, couplings that open, a pantograph on its wire, loading: 0905f. Today a pantograph is up or down as a choice (`up`, `reach_up`).
- The app does not offer rail vehicles yet: `weight` 0 for the kinds and `offered=False` for the starts.

## Before you push

`~/venv/bin/python -m pytest -q tests/test_train_frame*.py tests/test_train_note.py`: it takes every module that is there and says what is over its limit, larger than it says, or does not go together.
