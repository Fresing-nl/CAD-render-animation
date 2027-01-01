# How to write a part of a truck (task 0883a)

For 0883b – m, 0884a, 0836g and 0885. The code is on branch `claude/gracious-mccarthy-qlbccp` until 0883a is on `main`: **start from it** (merge it first).
The examples below are run by `tests/test_truck_note.py`. Metres and tonnes everywhere; x forward, y left, z up.

## In one minute

- A truck is one short text of choices. Each choice that has a shape is a **module**: a cab, an axle set, a thing, a body, a crane.
- One module = one file, or a few alike in one file, with a line `MODULE = …` or `MODULES = (…)`. It is **found by its name**; no list to edit. Files that start with `_` are not looked at.
- A module says three things: **how much room it takes, what it needs, how it is drawn**. Places, wheelbase, weights, refusals and what gives way are worked out for it (`truck_space.py`).
- It draws itself **in its own coordinates**, from what it asked for and nothing else. Equal values = one mesh, shared by every truck.
- A body's `hangs` = metres at its rear end where it hangs down beside the frame (a refuse body's hopper 1.45; 0883i): the last axle then stands that much further forward, and nothing hangs on the frame's sides there.
- A body's `over` = metres it reaches behind the frame's end (a mixer's hopper and chute 1.10; 0894b): the frame then ends close behind the last axle and the wheelbase takes the rest, down to `Axles.short` (8x4: 4.25) where an axle set has one; a short body stands wholly on its frame. The layout says how much is really left in `la.over`. `clear` = more air than the usual 50 mm between cab and body (mixer .15: its tank and hoses stand there).
- No module names another. When two do not go together, say so with tags (`needs`, `gives`).

| Folder in `core/vehicles/` | What | Class | Whose |
| --- | --- | --- | --- |
| `cabs/` | a cab type (= a design of the kind "truck") | `Cab` | b, c, d |
| `cabs_first/` | the six of 0836c1 as they were. A cab of the same id in `cabs/` takes its place; delete the old file then | `Cab` | – |
| `chassis/` | `axle_sets.py` · `rails.py` · `axle.py` · `wheel.py` (one shape each) · `guards.py`, `_steel.py` (what they draw with) · `on_frame.py` · `behind_cab.py` · `at_rear.py` | `Axles`, `Shape`, `Thing` | e |
| `extras/` | roof, front, sides of the cab | `Thing` | f |
| `bodies/` | one file per body | `Body` | g, h, i |
| `cranes/` | loader cranes and other kinds | `Crane` | j, 0897a |

The files there now are plain shapes of the right size. **Replace them, keep their `id`:** saved trucks name it.

## Four levels (`tasks/0885-simple-and-detailed-vehicles.md`)

Write `make(v)` once. `v.close` = Close-up · `v.near` = Close-up **and** Normal · neither = Traffic. `v.pick(48, 24, 8)` = a number for each.
`if v.close:` stands before what one sees only from under 5 m (bolts, seals, small letters); `if v.near:` before what traffic does without (hoses, inside).
What is still over the limit is thinned by itself; planned thinning looks better. No Close-up yet: say `close=False`, Normal is then the best level.

| Triangles | Close-up | Normal | Traffic | Far (part of the whole's 300) |
| --- | --- | --- | --- | --- |
| cab | 120,000 | 25,000 | 6,500 | 76 |
| a wheel (all of a truck share one or two meshes) | 15,000 | 3,100 | 130 | 22 |
| body | 80,000 | 9,000 | 900 | 44 |
| crane | 60,000 | 6,000 | 450 | 24 |
| a thing | 20,000 | 1,800 | 80 | 12 |
| an axle · the rails | 25,000 · 30,000 | 3,300 · 2,700 | 80 · 70 | 0 · 12 |
| **whole truck** | 300,000 | 60,000 | 15,000 | 300 |

`BUDGET` in `truck_frame.py`; the whole truck counts, so a thing at its limit should be the exception. With four or five axles 4,000 more Normal an axle (0883e: an 8x4 with crane has 64,000). Tractor today: 50,000 – 58,000 Normal.
**All levels have the same size, wheels, lamps and hinges.**

## What a module draws with

`make(v) -> kit.Model`. `v` holds the module's own choices and the facts it lists in `asks`; asking for anything else is an error, on purpose.
Facts (`truck_frame.FACTS`): `frame_z`, `axle_z`, `tyre_r`, `tyre_w`, `rim_r`, `rim`, `tread`, `cab_back`, `cab_roof`, `cab_width`, `cab_size`, `bonnet`, `doors`, `length`, `gap`, `bed`, `load`, `springs`, `side`, `half`, `deep` (a cab's mount, for what stands on it); since 0883e `lead`, `first`, `partner`, `lifts`, `pusher`, `guards`, `hubs`, `motor` …
**Ask for as little as you can:** every fact more is one more reason for a mesh of its own. A new fact: a line `FACTS = {"name": Fact("what it is", lambda lay: …, example)}` in your own file or in `bodies/facts.py` (task 0915; `VEHICLE-API.md` section 7).

`chassis/_kit.py` `Bench(v)` collects parts: `add`, `block` (`far=True`: also in the far shape), `rail`, `pair` (left → both sides), `lamp`, `done(zone)`; everything of `kit.py` and `parts.py` works too.

- **Paint:** material `body` = the truck's paint. `zone` 0 = the cab, 1 = the body behind it, 2 = its rear (`done(1)`), 3 = a crane (set for you). All about paint, letters and contour tape: `PAINT-API.md`.
- **What moves** is a part with `node="…"` and a `kit.Door(pivot, how, far)` in `model.doors`, in the module's coordinates. `how`: `"z"` upright hinge, `"y"` across (+ lifts what lies ahead), `"x"` along (+ lifts what lies left; 0883h), `"slide"`.
- **Lamps:** `core/lamps.py` kinds and names; left ones end in `.L`. Two modules may use the same name: a second one gets a number.
  Behind a 2.55 m wide body the outer edge of the low beam and of the roof marker lamps stands at |y| ≥ 0.875 (R48: at most 400 mm from the vehicle's side), also on a narrow cab.
- **`boxes`** = (size, middle) of the far shape's boxes. **`logo`** = where a sticker may go.

## What it says about itself (every class)

`id`, `label` (as the user reads it) · `version` (raise it when the shape gets better: trucks that stand somewhere keep theirs) · `weight` (how often seen; 0 = never at random) ·
`fields` (choices of its own) · `mass` (tonnes, or `mass(v)`) · `gives` (tags) · `needs` = `(("tag", "why not, one sentence"), …)`; `"-tag"` = must not be there.

**Tags there are:** `fifth` · `floor` (a loading floor at the rear) · `open` / `closed` · `tips` · `drawbar` · `lamps` · `beacon` · `marks` (boards of a wide load) · `traction` (batteries) · worked out: `rigid` / `tractor`, `2_axles` … `5_axles`, `air` / `steel`, `crane_behind_cab` / `crane_middle` / `crane_rear`.

**Three sorts of choice** (`spec.py`; a page draws them without knowing trucks):

| | Value | Not said |
| --- | --- | --- |
| `Field(id, label, (Option(id, label, weight), …))` | one of the list | the first |
| `Number(id, label, from, to, step, unit)` | a number | `None` = automatic |
| `Several(…)` | a list, each `"id"` or `["id", {its choices}]`, in the order chosen | `None` = the usual ones |

A module's own choice arrives as `v.<id>`; on the truck it is called `body_<id>`, `crane_<id>` or `cab_<id>`. A `Number` may arrive as `None`: decide then (`v.height or 2.4`).
**A size is a number with a step, never a stretched mesh.** Steps of 0.05 m; a finer one makes a mesh of its own for every value.

## A cab

Own zero: the front axle's middle at x = 0, **the road** at z = 0, drawn on the frame height `Seam.frame`. The cab owns everything ahead of its back wall and above the frame, with bumper, front wheel arches and steps. Rails, front axle and wheels are the chassis'.

```python
# cabs/long_round.py
from ..chassis._kit import Bench
from ..truck_frame import Cab, Mount, Seam

FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
ROOF = {"sleeper": 3.10, "high": 3.74, "extra_high": 3.92}


def make(v):
    b, top = Bench(v), ROOF[v.cab_size]
    b.block("CAB", "body", (2.4, 2.5, top - 1.1), (.34, 0, (top + 1.1) / 2), .10, 4, far=True)
    if v.close:
        b.block("DOOR SEAL", "rubber", (.02, .01, 1.4), (-.1, 1.255, 1.8))
    return b.done()


def seam(v):
    top = ROOF[v.cab_size]
    return Seam(back=-.86, roof=top, front=1.54, width=2.50, frame=1.02, side=-.95, mounts={
        "roof_front": Mount((.55, 0.0, top - .1), half=.80, deep=.12),              # half its width across, half its size along
        "roof_rear": Mount((-.25, 0.0, top), half=1.0, deep=.32),
        "screen": Mount((1.30, 0.0, 3.0), FORE, 1.05, .10),
        "bumper": Mount((1.52, 0.0, .75), FORE, 1.05, .32), "grille": Mount((1.54, 0.0, 1.36), FORE, 1.05, .23),
        "door": Mount((-.62, 1.25, 2.2), LEFT, .2, .8), "back": Mount((-.86, 0.0, 1.8), (-1.0, 0.0, 0.0), 1.1, .7)})


MODULE = Cab("long_round", "Long distance, round nose", make, seam=seam, asks=("doors",), sizes=("sleeper", "high", "extra_high"), tyre=(.46, .54), tonnes=.35,
             usual={"axles": "4x2", "body": "tractor", "tyre": "315/70R22.5", "rim": "alloy", "left": ("tank", "skirts"), "right": ("tank", "battery", "skirts"), "behind": ("deflectors",)},
             often=5, colour="RAL 5005", waist=lambda v: 1.17, about="Today's long-distance truck", offered=False)
```

- `sizes` from `truck_frame.SIZES` (`short_day`, `day`, `sleeper`, `high`, `extra_high`, `crew`), the first = what a new one has; `bonnets=("short", "long")`. They arrive as `v.cab_size` and `v.bonnet` without asking.
- `side` = from where back the frame's sides are free. `lift` = how far it may stand below and above `Seam.frame` (−0.10 … +0.12): the cab goes up and down with the frame.
- `tyre` = the smallest and largest tyre radius under its arches. `tonnes` = heavier than a day cab. `usual` = what a new one has; anything the user may change.
- `offered=False` until the owner has seen it.
- `gives` = what the cab itself brings: `"side_fairings"` (the deflectors behind it leave theirs out), `"air_intake"` (the intake behind the cab leaves its pipe out).
- `longer` = metres its nose is longer than the old rules allowed (Directive 96/53/EC, article 9a: an aerodynamic cab): the length limits of truck, tractor with trailer and road train give way by so much.
- `asks=("free",)` → `v.free` = metres free behind the back wall (steps of 0.1, at most 0.8); `Seam.behind` = room the cab's own springs need there: what stands behind the cab starts after it.
- A `Model(..., made=True)` has its levels already: the frame does not thin it again (`cab_kit.as_module`).
- The sleeper of the round nose has its own deflector on the roof and so **no `roof_rear` mount**: what wants to stand there is refused in words.

## An axle set

```python
# chassis/axle_sets.py
from ..truck_frame import Axles

#         rear: ((x from the first driven rear axle, driven, steered, twin tyres, lifts), …)
MODULE = Axles("8x4_steered_tag", "8 x 4, two steered axles", front=(0.0, -1.995), rear=((0.0, True, False, True, False), (-1.37, True, False, True, False)),
               wheelbase=(5.1, 6.2), overhang=(.715, .56, 3.33), kerb=(6.81, 2.73), rated=37.0, weight=4, source="fmx84rf3l, fh84rf6l")
```

`wheelbase` = first front axle to first driven rear axle; `tractor` = the same with a fifth wheel (`()` = there is none). `overhang` = behind the **last** axle: least, most as a share of the wheelbase, most. `kerb` = own tonnes on the front and rear axles. `rated` = tonnes it is built for. Numbers from a maker's sheet, named in `source`.
Its shape is drawn by the `Shape` modules `rails`, `axle`, `wheel` – there is one of each; `v` tells an axle whether it is `driven`, `steered`, `twin`, `lead` (before the first driven rear axle's group),
`first`, `pusher`, `lifts`, and `partner` = where the middle of a driven pair is. **For the vehicle rig** an axle's moving parts have nodes of their own: `beam`, `springs`, `track_rod`, `knuckle.L` / `.R`, `damper_low.L`, `damper_high.L` …; on the
vehicle they stand behind the axle's name (`axle2.beam`; `Piece.prefix`). `truck_rig.py` turns them and `axle.points(v)` into the rig's text (a RIGID axle, `tasks/0847/RIG-API.md`).
**The frame:** upper edge z = 0, 270 mm high, outside at y = ±0.425; whoever hangs something on it: `_steel.arms`, `strap`, `bolts`, `lipped` (a door with its joint), `latch`, `tread`. At Normal `_steel.rbox / turned / bracket` leave the round edges out by themselves.

## A thing

`where` says which list it stands in, and what its zero is:

| `where` | List | x = 0 | z = 0 | Takes |
| --- | --- | --- | --- | --- |
| `side` | `left`, `right` | its front end, reaches back to −room | frame's upper edge | `room(v)` metres of the frame's side between the wheels |
| `behind` | `behind` | the cab's back wall, or the thing before it | frame | `room(v)` metres: the body starts further back |
| `rear` | `rear` | the frame's end | frame | `slots`: `low`, `middle`, `floor`, `lamps`, `boards`; `room(v)` = how far it stands out |
| `roof`, `front`, `door` | `roof`, `front`, `side` | the middle of its `mount` | the same | `area(v)` = ((across from, to, along from, to), …) on that mount |

Draw side things and door things for the **left**; the right one is mirrored. y counts from the truck's middle (the rail stands at 0.43); on a `door` mount from the door.

```python
# chassis/on_frame.py
from ..chassis._kit import Bench
from ..truck_frame import Number, Option, Field, Thing


def room(v):
    return (v.litres or 0) / 400                       # 0.40 m2 across


def tank(v):
    b, L = Bench(v), room(v)
    b.block("FUEL TANK", "alu", (L, .64, .62), (-L / 2, .86, -.38), .13, v.pick(6, 3, 1), far=True)
    if v.close:
        b.block("TANK LABEL", "white", (.12, .002, .08), (-.2, 1.181, -.30), 0)
    return b.done()


MODULE = Thing("tank_example", "Fuel tank", tank, where="side", room=room, mass=lambda v: .1 + .00085 * v.litres, most=2, grow="litres", likes=600,
               fields=(Number("litres", "Litres", 150, 900, 50, "l"), Field("style", "Shape", (Option("alu", "Aluminium"), Option("steel", "Steel")))))
```

- `grow` = the `Number` that is made to fit when it is automatic, up to `likes`. The refusal reads "Fuel tank of 600 l needs 1.51 m; between the axles 0.90 m are free on the left".
- `fills=True` = along the whole free side, over the others (skirts, side guard); `v.length` says how long. With `around=True` (side guard) only where nothing hangs that `shuts=True` the side itself (tank, battery box, tool box …). `most` = how many of it in one list. `high(v)` = how far it stands up.

## A body

Own zero: its front wall x = 0 (it reaches back to −`v.length`), the frame's upper edge z = 0. Its own subframe is part of it.
Since 0883g a `Body` may also say: `floor` (its loading floor above the frame; a tail lift comes up to it) · `bearing(v)` (that floor as data, read by `Layout.floors()`) · `check(v, layout)` = `(("why not, one sentence", ("choice that gives way", …)), …)` · `usual` as a function of its own choices · `kit.Door(…, "x", …)` = swings up about a hinge along the vehicle.

```python
# bodies/box_smooth.py
from ..chassis._kit import Bench, markers
from ..truck_frame import Body, Field, Number, Option


def make(v):
    b, L, h = Bench(v), v.length, v.height or 2.40
    b.block("BOX WALL", "body", (L, 2.55, h), (-L / 2, 0, .10 + h / 2), .02, 2, far=True)
    if v.close:
        for k in range(int(L / .6)):
            b.block("RIVET ROW", "alu", (.012, .004, h - .1), (-.3 - .6 * k, 1.277, .10 + h / 2), 0)
    markers(b, (-.5, -L + .6), 1.28, .14, 4)
    b.logo = [(s, -L / 2, 1.5, .7 * L, 1.0, 1.276) for s in (1, -1)]
    return b.done(1)


MODULE = Body("box_smooth", "Box, smooth", make, weight=3, length=(3.6, 9.6, .05, 6.2), high=lambda v: .10 + (v.height or 2.40), width=lambda v: 2.55,
              fields=(Number("height", "Height", 2.0, 3.0, .05), Field("door", "Rear doors", (Option("double", "Two doors"), Option("roller", "Roller")))),
              gives=("floor", "closed"), mass=lambda v: .45 + .22 * v.bed, asks=("bed",), usual={"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)})
```

- `length` = least, most, step, usual; `None` = a fifth wheel. The user's choice is `body_length`; wheelbase and frame follow it.
- `v.length` is always the whole length it is drawn at; `v.bed` (asked) the same for `mass` and `least`. `least(v)` = tonnes it must be able to carry to make sense: more axles are asked for when they are not left.
- (0883h) `standing(v)` = True when it is drawn at work (tipped, ramps down): the law's sizes then do not count. `reach(v)` = metres it reaches behind its length. `floor(v)` = `Floor(z, front, rear, width, strong, each, lash)`: where a load stands – height, free area, the strongest places and the tonnes each carries, the lashing rings; on the truck `layout.floor()` gives it in the truck's coordinates (`None` = nothing to stand on).
- (0883h) The state a body has on the road is called `rest`, `closed`, `up` or `folded`, a state at work has a name no other body uses: a choice with the same id goes along when the body is changed.
- (0883h) One piece, or works over the rear: `needs=ONE_PIECE` / `OVER_THE_REAR` from `bodies/_open.py`. That file and `bodies/_loads.py` have the parts bodies share: bed, sides, posts, rams, rings, props, and loads (heaps, pallets, drums, logs, pipes, beams).
- `conditioned=True`: may be 2.60 m wide. `usual`: things every truck with it has.

## A crane

Own zero: its front x = 0 (reaches back to −room), the frame z = 0, the column where you like.

```python
# cranes/knuckle.py
from ..chassis._kit import Bench
from ..truck_frame import Crane, Field, Option

SIZES = {"s": ("10 tm", .70, 1.03, 2.0, 2), "l": ("32 tm", .97, 3.13, 2.45, 3)}          # room, tonnes, height, axles: maker's sheet


def make(v):
    b, (_l, room, _t, high, _a) = Bench(v), SIZES[v.size]
    b.block("CRANE COLUMN", "body", (.36, .40, high), (-room / 2, .4, high / 2), .04, v.pick(4, 2, 1), far=True)
    return b.done()


MODULE = Crane("knuckle", "Loader crane", make, places=("behind_cab", "middle", "rear"), room=lambda v: SIZES[v.size][1], mass=lambda v: SIZES[v.size][2], high=lambda v: SIZES[v.size][3],
               axles=lambda v: SIZES[v.size][4], needs=(("-closed", "A loader crane needs an open bed"),),
               fields=(Field("size", "Size", tuple(Option(i, s[0]) for i, s in SIZES.items())), Field("pose", "Stands", (Option("folded", "Folded", 9), Option("work", "At work", 0)))))
```

`crane_at` says where: behind the cab, in the middle (the bed is split in two), at the rear. `v.pose` changes `high` and `width` too when it does so in reality.
**In its `room` the crane has the truck to itself, the frame's sides too** (support legs); a wheel may be there: folded legs end above z = 0.
**There is one (0883j):** `cranes/loader.py`, every choice in it. The fact `crane_at` tells a crane which way the bed lies. For the page (g, m): `blender/vehicle_crane.py`
has the button `fresing.vehicle_working_crane` ("Make it a working crane"), `spec(root)` = is this a truck with such a crane, `why_not(root)` and `WORDS`, the two sentences that say which crane it is.
**More kinds (0897a):** `timber`, `stiff`, `brick` (`places=("rails",)`: on rails over the bed, `bed` and `bed_floor` tell it how long and how high), `demount`. A new knuckle crane is a table of
`Size`s in `cranes/_numbers.py` and a file like `cranes/timber.py`: its choices from `cranes/_kit.py`, the rest from `shared()`. A crane may also say `hangs(v)` = ((from x, to x), …): what it takes
of the frame's sides elsewhere (legs under the rear end). Put its name into `KINDS` of `tests/crane_through.py`: then 3,000 at random are looked at, folded and at work, and whole trucks too.
Only the loader crane has a working crane of the app behind it; `why_not` says so for the others.

**Body and cab:** nothing of a body stands before its front wall (x = 0) lower than the cab's roof. A canopy over the cab asks for `cab_roof` and `frame_z` and is drawn only when it clears it.

## What there is to ask (pages, randomizer, paint)

`from fresing_render.core import vehicles as V`

| Call | Gives |
| --- | --- |
| `V.fields(sp)` | the choices this truck has **now**, each with `sort`, `label`, `group` (`truck_frame.GROUPS`) – never `kind.fields` |
| `V.value(sp, "wheelbase")` | what an automatic one comes to; of a `Several` what is really there |
| `V.listed(sp, "left")` | the things of a `Several` as they were chosen, or the usual ones: add one or take one out and hand it to `change`. **Not `value`'s:** there an automatic tank has its litres, and handed back it keeps them |
| `V.options(sp, name)` | what fits beside the rest; of a `Several` what can be added |
| `V.why_not(sp, name, option)` | the sentence for a grey row; "" = fits |
| `V.change_said(sp, axles="6x4", …)` | (the new truck, [what gave way, in sentences]); `ValueError` with a sentence when it cannot be |
| `truck_frame.FRAME.layout(sp)` | the truck worked out: `places()`, `size()`, `coupling()`, `empty`, `most`, `load`, `on_front` (tonnes), `axle_list()`, `pieces()` |
| `V.trailers(sp)`, `V.change_said(sp, trailer=…)` | the trailers that fit; height, swing and length are checked |

Order of a truck, front to back: cab, things behind it, crane, body. What gives way first is `TruckFrame.order`.
**Randomizer (l):** `TruckFrame.lead` and every module's `weight` drive today's; put yours in `truck_uses.py` and hand the finished truck to `FRAME.give_way(sp, keep)`.

## Automatic sizes, and where they come from

`truck_space.py` says each rule beside its source. Wheelbase + frame behind = the body's length; the frame behind the last axle is 0.42 × the wheelbase when it is free to choose, never outside the axle set's range.
Weights: Directive 96/53/EC, Annex I (18 t on two axles, 26 on three – 25 without twin tyres and air springs –, 32 on four (the directive asks for the same tyres and springs there; without them it has no number, and the Dutch axle loads allow more), and 5 t for each metre between the first and the last). Five axles: the directive says nothing; RDW's overview (version 2025-01): 50 t for one truck, 10 t on an axle, 27 t on three close ones with twin tyres (24 without), and never more than the maker's own 43.
Over the legal size only with `permit="yes"`; that brings beacons and marker boards by itself.

## In Blender (k, m, 0884a, 0885)

`core/vehicles/assembly.py` `put_together(pieces, …)` says which shared shape stands where; `blender/vehicle_pieces.py` shows it. Each module's shape is one hidden object per level; a combination is a few points that carry them, plus its own far shape. `vehicles.add / change / spec / of_hit / set_level / rig` do not notice.
A shape is made once and kept on disk (`bake.cached_piece`), so a new combination of known modules costs hundredths of a second.
**Materials (k):** a shape does not know its truck. Where a point is on the whole truck: `vehicles._rest(b)`, never the attribute `rest` by itself. The wheels' spray: `vehicles._fans`, from `fr_v_w1` / `fr_v_w2`. A lamp's number: `lamps._number`. Raise `vehicles.VERSION` / `lamps.VERSION` when the nodes change.
**Close-up (0885):** `bake_piece(p, budget, 0, split, levels=("close",))` makes it, in a file of its own; nothing asks for it yet.

## For trailers (0884a)

True for every vehicle and in `modular.py`: `Module`, `Values`, `Shelf` (finding the files), `Piece`, the levels, `pack` (places along a line), `Clash`, and `Frame` = why not, change, give way, random. A trailer's file says its own classes, `FACTS`, a `Shelf` of its folders, a `Frame` with `fields` and `work_out`, and a layout with `clashes`, `value`, `pieces`, `axle_list`, `size`, `coupling`, `waist`; `Frame.limits` = its triangles per kind of piece. `truck_frame.py` + `truck_space.py` are the example.

## Before you push

`~/venv/bin/python -m pytest -q tests/test_truck_frame.py tests/test_truck_note.py`: it takes every module that is there, in every size, and says what is over its limit, sticks out of its room, or asks for a fact it does not name.
