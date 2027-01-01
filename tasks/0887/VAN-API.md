# How to write a part of a van (task 0887a)

For 0887b – i. The code is on branch `claude/quirky-euler-9v0vp1` until 0887a is on `main`: **start from it** (merge it first; it holds 0883a and 0836e1).
**Read `tasks/0883/TRUCK-API.md` first:** a van is put together the same way – one module = one file found by its line `MODULE =`, own coordinates, `v` with what it asks for, four levels, three sorts of choice, sentences for what does not fit. Here stands only what is different. The examples are run by `tests/test_van_note.py`. Metres and tonnes; x forward, y left, z up.

## What is different from a truck

- **Length and height are steps as sold,** never a free number: `Van.steps` and `Van.roofs`. Only a body on a chassis has a free length.
- **A van has an inside:** two walls, a floor, wheel boxes, and doors that stay free. Places are handed out there too.
- The van itself is one shape for each combination of `SHELL` (below); what stands in and on it are shapes of their own, shared by all vans.

| Folder in `core/vehicles/` | What | Class | Whose |
| --- | --- | --- | --- |
| `vans_new/` | a van type (= a design of the kind "van", `van_<id>`) | `Van` | b, c, d, i |
| `vans_first/` | the six of 0836e1 as they were (`large` is replaced and gone). A van of the same id in `vans_new/` takes its place; delete the old file then | `Van` | – |
| `van_base/` | `below.py`: wheel, axle, exhaust, battery, frame | `Shape` | a |
| `van_bodies/` | what is built on a chassis | `Body` | e |
| `van_fit/` | in the load space, on the roof, front, rear, outside; `_trades.py` = the ten trades | `Thing` | f |
| `van_people/` | seats and what people need | `Thing` | g |
| `van_cranes/` | small cranes | `Crane` | 0897a |

`vans_new/` needs an `__init__.py` with one line of docstring. The files there now are plain shapes of the right size: **replace them, keep their `id`.** `van_body.py` stays as it is; b's own tools are in `van_kit.py`.

| Triangles | Close-up | Normal | Traffic | Far |
| --- | --- | --- | --- | --- |
| the van itself | 145,000 | 48,500 | 9,000 | 120 |
| a wheel | 9,000 | 2,200 | 500 | 28 |
| body | 50,000 | 9,000 | 700 | 48 |
| a crane | 60,000 | 6,000 | 450 | 24 |
| a thing | 12,000 | 1,200 | 190 | 12 |
| **whole van** | 200,000 | 60,000 | 12,000 (0885's table; 6,000 before 0887b) | 300 |

`BUDGET` and `FAR` in `van_frame.py`. A thing in traffic should have about 60; what stands inside a closed van can be left out there.

## A van type

Own zero: the front axle's middle at x = 0, the road at z = 0. It draws everything but wheels, axles, exhaust, battery and, on a chassis, the frame and the body.
**It always gets, without asking** (`van_frame.SHELL`), and gets nothing else but its own choices:

| `v.` | Is |
| --- | --- |
| `form` | `closed` · `crew` · `half` · `glazed` · `chassis` · `chassis_crew` · `platform` (cab without a frame, for a low body) |
| `wheelbase`, `rear` | metres; x of its rear end |
| `roof`, `high` | `low` · `medium` · `high` · `extra_high`; its height over all |
| `floor_up` | how much higher the load floor lies with this drive |
| `side_door` | `right` · `both` · `none` |
| `rear_doors` | `doors` · `glass` · `wide` (270°) · `gate` |
| `wall` | behind the seats: `solid` · `window` · `none` |
| `doors` | which stand open: `closed` · `driver` · `slide` · `rear` · `work` |
| `twin` | twin tyres at the rear: the wheel boxes reach further in (`boxes[1]`) |
| `power` | `engine` · `battery` · `engine_rear` (no exhaust is drawn then: draw flap, slots and exhaust yourself) |

**A chassis cab gets `wheelbase` = `rear` = 0 and no doors:** it ends at `seam.back`, one mesh for every length.

```python
# vans_new/large.py
from ..chassis._kit import Bench
from ..spec import Rule
from ..van_frame import OPEN, Mount, Roof, Step, Van, VanSeam

VANS, BARE = ("closed", "crew", "half", "glazed"), ("chassis", "chassis_crew", "platform")


def back(v):
    return -1.59 - {"crew": .90, "chassis_crew": .80}.get(v.form, 0)


def make(v):
    b, end = Bench(v), back(v) if v.form in OPEN else v.rear
    b.block("VAN", "body", (1.0 - end, 2.04, v.high - .3), ((1.0 + end) / 2, 0, (v.high + .3) / 2), .12, v.pick(6, 4, 1), far=True)
    if v.near and v.form not in OPEN:
        b.block("FLOOR", "plywood", (back(v) - end - .2, 1.7, .02), ((back(v) + end) / 2, 0, .56 + v.floor_up), 0)
    return b.done()


def seam(v):
    chassis = v.form in OPEN
    return VanSeam(front=1.0, width=2.04, back=back(v), floor=(.58 if v.form == "platform" else .70) if chassis else .57, half=.91, half_top=.80, tail=v.rear + .13, ceiling=.08,
                   side=(-1.46, -2.77), boxes=(.69, .515), arch=.46, top=(-1.45, v.rear + .30, .72) if not chassis else (-.95, back(v) + .05, .72),
                   mounts={"bumper": Mount((1.0, 0.0, .55), (1.0, 0.0, 0.0), .9, .25)})


MODULE = Van("large", "Large van", make, seam=seam, often=3, colour="RAL 5010", about="A large van of today", offered=False,
             steps=(Step("l3", 3.640, 5.986, ("low", "high"), (*VANS, *BARE), 5.996), Step("l4", 4.490, 6.836, ("high", "extra_high"), (*VANS, *BARE), 6.846), Step("l5", 4.490, 7.391, ("high", "extra_high"), ("closed",))),
             roofs={"low": Roof(2.355, .30), "high": Roof(2.590, .15), "extra_high": Roof(2.798, 0.0)}, forms={"closed": 8, "crew": 2, "half": 1, "glazed": 1, "chassis": 3, "chassis_crew": 1, "platform": .5},
             sides=("right", "both", "none"), rears=("doors", "glass", "wide"), drives=("front", "rear", "twin", "four"), powers=("engine", "battery"), opens=(), floors={"rear": .10, "twin": .12, "four": .05},
             tyre=(.356, .235, .2032), twin=(.357, .205, .2032), track=(.872, .872), rims=("steel", "cover"), gross={"front": 3.5, "rear": 3.5, "twin": 5.0, "four": 3.5, "battery": 4.25}, kerb=2.05, battery=.45,
             rules=(Rule({"power": "battery"}, {"drive": ("rear", "twin", "four")}, "With a battery it has front-wheel drive"),), usual={"length": "l3", "roof": "high"})
```

- `Step(id, wheelbase, length, roofs, forms, bare)`: which roofs and builds this length is sold with; `bare` = its length as a bare chassis cab. Sizes: `tasks/0887/REF-vans.md`, "The steps for a's table"; what is there now is in `vans_first/<id>.py`.
- `Roof(high, load)`: height over all, tonnes it may carry with the rack (0 = nothing).
- `forms` = {build: how often it is seen}. The other lists: the first is what a new one has, unless `usual` says otherwise. Say only what your shape can draw; `opens` likewise. A new kind of rim: a line in `RIMS` and in `van_body.rim_of`, at the end.
- `gross` = tonnes it may weigh, by drive, and with a battery. `kerb` = empty: shortest, lowest, with an engine.
- `raised` = {drive: metres the body stands higher} (four-wheel drive 0.05 when not said). Draw it at normal height; it is moved.
- `rules` = what is not sold together. `behind` = how far a body may reach behind the rear axle: least, most as a share of the wheelbase.
- **`VanSeam`** = what others may use: `half` / `half_top` from the middle to the wall at floor and roof · `boxes` to the wheel boxes with single and twin tyres · `arch` half their length · `side` the side door's opening · `tail` inside of the rear doors · `top` where the roof is flat: from x, to x, half its width. **`front` must not depend on `v.rear`.**
- `dip` = how much lower the roof lies at `top` than `high` (a short cab's roof still rises there): what stands on the roof is put that much lower.
- **Draw the load floor and the wheel boxes** in `make`, at `floor` + `v.floor_up`, from `back` to `tail`: things stand on that height. The seats of a crew van's second row too, their wall at `back` for every length.
- The far shape comes from `model.skin` (and `model.warp`, when it was made longer), or from `boxes`.

## A thing in or on a van

| `where` | List | x = 0 | y = 0 | z = 0 | Says |
| --- | --- | --- | --- | --- | --- |
| `wall` | `left`, `right` | its front end, reaches back to −`room` | the wall | load floor | `room(v)`, `deep(v)` into the van, `high(v)`; drawn for the **left**: it reaches to −y |
| `floor` | `floor` | its front end | its middle | load floor | `room(v)`, `wide(v)`, `high(v)` |
| `roof` | `on_roof` | the roof's `mount`: `front`, `middle` or `rear` | the van's middle | the roof | `area(v)` = ((across from, to, along from, to), …), `high(v)` |
| `rear` | `at_rear` | the van's end | the middle | **the road** | `slots`: `step`, `tow`, `low`, `lamps`, …; `room(v)` = how far it stands out |
| `front` | `at_front` | its `mount` of the van (`bumper`) | the same | the same | `slots`, `room(v)` |
| `cab` | `in_front` | the hips of who sits there, x | the same | the same, up from the seat | `mount`: `driver`, `beside` or `second`; only when the van's seam says where that seat is |
| `outside` | `outside` | the front axle | the middle | the road (raised with the van) | `slots`; asks for what it needs: `wheelbase`, `van_width`, `door_from`, `roof_z` |
| `inside` | `inside` | the front axle | the middle | load floor | what lies on the load space's own walls, floor and ceiling (0887f): linings, rails, lamps. `thick(v)` = the room it takes off every wall; the wall lists start there |

```python
# van_fit/bench.py
from ..chassis._kit import Bench
from ..van_frame import Number, Thing


def draw(v):
    b, L = Bench(v), v.length or 1.2
    b.block("WORK BENCH", "plywood", (L, .50, .04), (-L / 2, -.25, .88), .005, 1)
    if v.close:
        b.block("VICE", "castiron", (.18, .12, .12), (-.2, -.40, .96), .01, 2)
    return b.done()


MODULE = Thing("bench_example", "Work bench", draw, where="wall", room=lambda v: v.length or 1.2, deep=lambda v: .50, high=lambda v: 1.03, mass=.04, grow="length", likes=1.6, most=1,
               fields=(Number("length", "Length", .8, 2.4, .1),))
```

```python
# van_fit/pipe_tube.py
from ..chassis._kit import Bench
from ..van_frame import Number, Thing


def draw(v):
    b, L = Bench(v), v.metres or 3.0
    b.rail("PIPE TUBE", "grey", [(L / 2, -.40, .09), (-L / 2, -.40, .09)], .08, v.pick(24, 12, 5))
    return b.done()


MODULE = Thing("pipe_tube_example", "Tube for pipes", draw, where="roof", mount="middle", on="rack", area=lambda v: ((-.50, -.30, -(v.metres or 3.0) / 2, (v.metres or 3.0) / 2),), high=lambda v: .18, mass=.012,
               fields=(Number("metres", "Length", 2.0, 4.0, .5),), needs=(("rack", "A tube for pipes lies on a roof rack"),))
```

- **On a wall** the shelves keep clear of the side door by themselves. `over=False` = it cannot stand over a wheel box.
- **On the floor** each gets the first place that is wide enough, from the seats back, between what stands at the walls and between the wheel boxes. `above=True` = it may stand over the wheel boxes. `mount="rear"` = it stands at the rear doors (luggage, a lift, a stretcher, a bed); several stand one before the other.
- **What grows on the floor** (`grow`, `likes`) takes as many as fit and leaves room for what comes after it in the list. `likes` may be a function of `v`.
- **`kind="seating"`** = its triangles count against the budget of rows of seats (75,000 / 13,500 / 190), not of one thing. More than three `people(v)` = their weight must fit in what the van may weigh.
- **On the roof** `fills=True` = as long as the roof lets it (`v.length`); beacons and a cooling unit keep their place, it takes the rest. `on="rack"` = it lies on whatever gives the tag `rack`.
- A tow bar gives the tag `ball`: then trailers can be hung on, the ball's middle 0.40 m above the road and 0.03 m inside `room(v)`.
- **`road(v)`** (0887f) = a sentence when European rules for the road (UN R48) do not allow it there; it is said (`layout.road()`), never refused. **`beams(v)`** = main beams it adds: the van counts them all, two or four are allowed.
- A front thing with `mount="grille"` hangs in the grille; a van that has no such mount gets it above the bumper.
- **Facts of the load space and the sheet** (0887f): `tail`, `half`, `half_top`, `box_in`, `box_high`, `arch` (the space); `glass` (the side windows), `panel`, `rear_glass` (what a mark or a grille lies on), `rear_free` (handle and badge, which marks leave free; a van says them in its seam as `free=((from y, to y, from z, to z), …)`); `roof_from`, `roof_to`. The tag `rear_glass` = windows in the rear doors.
- **`van_fit/_fit.py`** has what these need: `Fit` = a `Bench` whose `lod` says from which level a piece shows (0 always, 1 Normal, 2 Close-up), `flank` / `crown` / `leaf` = where the sheet is at a place, `lamp`, `flasher`, `stripes`, `board`. After moving points by hand call `laid` (the normals again).
- **Trades** (`van_fit/_trades.py`): `TRADES`, and `trade(sp, "electrician")` -> (the van with it, a sentence for each thing this van cannot take). For the page's one click (h).
- `people(v)` = seats it brings. **`v.length` is known only to what grows (`grow`) or fills;** others say their size themselves.

**Tags there are:** the build (`closed` … `platform`) · `van` / `chassis_form` · `bare` · the drive (`front`, `rear`, `twin`, `four`) · `engine` / `battery` · `roof_low` … · `side_right`, `side_left` · `windows` (crew, half, glazed) · `wall` (one behind the seats) · `two_doors` / `tailgate` · `open_rear`, `open_side` (that door stands open) · `no_side` · given by modules: `rack`, `beacon`, `ball`, `floor`, `open`, `closed`, `tips`.

**Facts to ask for** (`van_frame.FACTS`): `floor_z`, `roof_z`, `inside_high`, `roof_half`, `wheelbase`, `front`, `rear`, `van_width`, `bulkhead`, `door_from`, `door_to`, `form`, `roof`, `side_door`, `rear_doors`, `drive`, `power`, `frame_z`, `load`, `side`, `sill`, for a driver `wheel_ahead`, `wheel_above`, `wheel_lean`, `wheel_radius`, for the others `beside`, `second` (their places across), wheels as for a truck. Each one asked is one more reason for a mesh of its own.

## Windows and seats: what a van type gives (g -> b, c, d, i)

- **Side windows** are made for you: draw the van closed, then `parts = _windows.glaze(parts, windows, v.near, v.close)`. A `Window(outline, side, kind, mat)`: `outline` = x and z of the opening (`pane_outline(x0, x1, z0, z1)`),
  `side` 1 left or -1 right, `kind` `fixed` or `slide`, `mat` = `TINTS[v.glass]`. It cuts the opening out of the sheet and the lining, and puts in the pane, its black print, the rubber and the inner frame. `row(x0, x1)` shares a long wall into panes.
  Take `fields=_windows.FIELDS` in the `Van`: the user's choices `van_glass` (clear, tinted, dark) and `van_vents` (fixed, sliding).
- **Seats and people in front:** `VanSeam(driver=(x, y, z), beside=(y, …), wheel=(x, y, z, lean, radius), second=(x, (y, …), z))`: `driver` = where the hips are on the cushion, `beside` = the other seats' places across, `wheel` = its middle, how far
  its top leans away from the driver (radians). At most 0.63 m from hips to wheel, or the hands do not reach it. A van without them has nobody in front: the lists do not offer it.
- **Ready-made vans:** `van_people/_ready.py` (`READY`, `choices(r, design)`): for h, to offer; add yours there.
- **A door that opens** is the van's own (`opens`): then the ramp and the lift at work can be chosen.
- `tools/van_people_sheet.py` draws any of it; its `van_new_large` is b's large van dressed as a type of the frame, only for pictures.

## A body on a chassis (e)

As a truck's: its front wall at x = 0, back to −`v.length`, the frame's upper edge (about 0.70 above the road; `platform`: 0.58) at z = 0. **Same class** (`truck_frame.Body`): a truck's body from 0883g – i can be put here with its `make` and other numbers.

```python
# van_bodies/low_box.py
from ..chassis._kit import Bench
from ..van_frame import Body, Number


def make(v):
    b, L, h = Bench(v), v.length, v.height or 2.20
    b.block("BOX WALL", "body", (L, 2.10, h), (-L / 2, 0, h / 2 - .10), .02, 2, far=True)
    b.logo = [(s, -L / 2, 1.1, .7 * L, 1.0, 1.051) for s in (1, -1)]
    return b.done(1)


MODULE = Body("low_box_example", "Low box", make, length=(3.0, 4.5, .05, 4.1), high=lambda v: (v.height or 2.20) - .10, width=lambda v: 2.10, mass=lambda v: .15 + .10 * v.bed, least=lambda v: .4, asks=("bed",),
              fields=(Number("height", "Height", 1.8, 2.4, .05),), gives=("floor", "closed"), needs=(("platform", "A low box needs a platform cab: a frame would be in its floor"),), usual={"at_rear": ("lamps",)})
```

- **A body that stands on a frame** says `needs=(("-platform", "This body stands on a frame, a platform cab has none"),)`; a low one needs `platform`, its floor lies between the wheels.
- The user's choice is `body_length`; it is checked against the wheelbase. Its own choices are `body_<id>`.
- **A chassis has no rear lamps:** every body has `usual={"at_rear": ("lamps",)}` or draws its own.
- **A body the trucks have too** (box, curtain, tipper, drop sides …) calls the truck's `make` with its width; never a second drawing. `van_bodies/_kit.py` has `Shell` (a closed body in van size, also low between the
  wheels), `body()` (the usual needs, lamps and `asks`), `over_cab`, `shutter`, `shelves_in`; `bodies/_open.py` has the open ones' parts.
- **It says more about itself when it moves:** `standing=` (true: it is at work, not on the road), `reach=` (metres it sticks out behind), `floor=` (a number, or a function that gives `truck_frame.Floor`: `Layout.load_floor()`),
  `check=(v, layout) -> [(sentence, fields)]` for a rule of its own ("a box over the cab needs 0.36 m above it").
- **Things at the rear or front** may ask for `floor` and `rear_open` (0 and False without a body): `van_fit/tail_lift.py`, `van_fit/plough.py`.
- Before its front wall nothing stands lower than the cab's roof: a nose over the cab asks for `cab_roof` and `frame_z`.

## A crane (0897a)

The truck's class (`truck_frame.Crane`), found in `van_cranes/`. Own zero as on a truck: its front x = 0, back to −`room`; z = 0 is what it stands on (frame, bed or load floor).

- **Places:** `behind_cab` (on the frame, the bed starts further back) · `rear_right`, `rear_left`, `front_right`, `front_left` (a corner of a flat bed) · `rear_door`, `side_door` (inside a closed van).
  The module gets `crane_at` = `behind_cab`, `front` or `rear`, and `corner` = `right`, `left` or "". On a corner it says `across(v)`: how much of the bed's width it takes.
- **Facts:** `corner`, `door`, `door_open` (`yes` · "" = can be opened · `never`), `bed_floor`, `to_rear`, `to_board`, `wheels_at`, `inside_high`, `wide`. `wrong(v)` gives a sentence and the choices that give way.
- `layout(sp).crane_says()` = the sentence for the page: what the crane takes of the bed and the load. `V.change_said` says it after every choice about the crane.
- A van that becomes a chassis cab, or the other way round, loses its crane, and says so.
- There: `folding` (1, 2, 4 tm), `column` (150 – 1,000 kg), `door` (150 – 500 kg).

## What there is to ask (h, 0836g)

The calls are the truck's (`V.fields`, `V.options`, `V.why_not`, `V.change_said`, `V.random_spec`). `van_frame.FRAME.layout(sp)` = the van worked out: `inside_size()` (length, width, height), `seats`, `places()` (a box round everything in and on it), `load`, `most`, `empty` (tonnes), `on_top` (tonnes on the roof), `size()`, `coupling()`.
`under` = "Must fit under" (a garage): what makes the van too high is refused then. What gives way first: `VanFrame.order`; a van never becomes a chassis cab by itself, nor the other way round, and a garage's height never gives way. **To add one thing to a list or take one out use `V.listed`,** not `V.value`: there an automatic size has become a number.
The old single design of 0836b, `van_draft`, stays as it is for older projects.

- **One thing more in a list:** `[*layout(sp).listed(name), new]`, never `spec.value(sp, name)`: that one holds the length a shelf or a kitchen grew to, and then it cannot shrink for the new one.
## Added with the classic van (0887i)

- **`VanSeam.long`** = length over all when a choice of the type's own changes it (another face). **`VanSeam.bed`** = the length of the body it is sold with.
- **`Van.words`** = other names in the lists: `{"form": {"chassis": "Pick-up"}}`. **`Van.odds`** = how often, where the lists say nothing: `{"roof": {"low": 6, "high": 1}}`.
- **`usual={"body": "…"}`** = the body a type is mostly built with. A body for one type only: `needs=(("<id>", "This bed is part of …"),)`, and the type gives that tag (`gives=("classic", …)`). Its own weight stays low.
- **`gives=("own_frame",)`**: no frame is drawn under a pick-up; the type draws what is below.
- **`rules`** may name the type's own choices as `van_<id>`, and `body`.
- **`belt=True`** + the skin's zones (0 below its dividing line, 1 above): the paint scheme "two". Random then paints it white, in one or in two colours, never as a parcel or building van. A choice `age` (`kept`, `restored`, `faded`, `rusty`; `paint.AGE`) ages the paint.
- A choice with **`shape=False`** does not reach `v`: the same mesh serves all its values.
- **`van_kit.RIMS.update(<rim>=maker)`** = a wheel drawn by a type's own function; the name also goes at the end of `van_frame.RIMS`.
- **Slot `badge`**, and `Slot.must` = the lamps the law asks for in this slot when they differ from `slots.MUST`.

## Estimates, to be replaced when someone knows better

Empty weights, `gross` with twin tyres and battery, `half`, `half_top`, `ceiling` and `behind` are estimates; lengths, wheelbases and heights are from `REF-vans.md`.

## Before you push

`~/venv/bin/python -m pytest -q -n 4 tests/test_van_frame.py tests/test_van_note.py`: takes every module that is there and says what is over its limit, sticks out of its room or asks for a fact it does not name.
