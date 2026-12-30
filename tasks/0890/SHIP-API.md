# How to write a part of a boat or a ship (task 0890a)

For 0890b – g and 0892c – h. The code is on branch `claude/wizardly-fermi-vznbwe` until 0890a is on `main`: **start from it** (merge it first; it holds 0837c1 and 0883a).
The examples below are run by `tests/test_ship_note.py`. Metres and tonnes; x forward, y to port, z up. **z = 0 is the water she floats in; x = 0 the middle of her length.**

## In one minute

- One frame from 5 to 400 m. A boat or ship is one short text of choices; each choice that has a shape is a **module**: hull, house, funnel, main deck, thing, crane, drive, load.
- One module = one file (or a few alike in one file) in `core/boats/ship_parts/`, with a line `MODULE = …` or `MODULES = (…)`. **Found by its name**; no list to edit. Files that start with `_` are not looked at.
- A **type** ("heavy transport ship") is one file in `core/boats/designs/`: how long, which proportions, what she usually has. It draws nothing itself.
- A module says **how much room it takes, what it needs, how it is drawn**. Where it stands, the hull's room under it, weights, draught, stability, sentences and what gives way are worked out for it (`ship_space.py`).
- It draws itself **round its own zero** (the middle of its foot) from its own choices and the facts it lists in `asks`. Equal values = one mesh, shared by every ship.
- No module names another.

| In `ship_parts/` now | What | Whose |
| --- | --- | --- |
| `hulls.py` | `one`, `two`, `pontoons`: hulls from numbers | 0890b – e may add their own beside them |
| `houses.py` `funnels.py` `decks.py` `deck_things.py` `roof_things.py` `cranes.py` `drives.py` `loads.py` `units.py` | big ships, first plain shapes of the right size | 0890b – e |
| `boat_*.py` | the seven boats of 0837c1, taken apart: each a hull drawn by its lines and a house | 0892b – f |
| `_boat.py` | the two helpers they share | – |

**Making a look better:** a new file with a module of the same role and a **new id**, and the type's `usual` names it. An `id` never changes and never disappears once it is on `main`: saved ships name it. A better shape under the same id: raise `version`.

## Four levels

Write `make(v)` once. `v.close` = Close-up · `v.near` = Close-up and Normal · neither = Light · `v.pick(48, 24, 8)` = a number for each. Far (≤ 400) is made by itself: the hull and a box per thing in the colour `far=`.

| Triangles of one shape | Close-up | Normal | Light |
| --- | --- | --- | --- |
| hull | 90,000 | 15,000 | 1,700 |
| house | 110,000 | 17,000 | 1,700 |
| deck | 40,000 | 7,000 | 600 |
| load | 40,000 | 5,000 | 420 |
| crane | 30,000 | 5,000 | 420 |
| drive | 16,000 | 3,000 | 220 |
| funnel | 14,000 | 1,800 | 160 |
| thing | 12,000 | 1,800 | 170 |
| unit | 3,000 | 700 | 60 |
| **whole ship** | 400,000 | 80,000 | 8,000 |

`BUDGET` in `ship_frame.py`. A ship of few parts gives each of them more (a boat's house: about double). What is still over is thinned by itself; planned thinning looks better. A large module may say `normal=1.6`: that many times its kind's limit at Normal, `fine=1.7` the same at Close-up (the whole ship's 80,000 and 400,000 stay; a type may say `whole=(500000, 80000, 8000)` for itself, with the owner's word for it). No Close-up yet: `close=False`.
A module that carries more than its kind does (a boat's hull with all her deck gear) says its own: `limits=(close, near, light)`; a type its own whole: `whole=(…)`; `distant(v)` = a few boxes drawn far away instead of its rooms (task 0892b). A ship of few parts gives each of them more (a boat's house: about double). What is still over is thinned by itself; planned thinning looks better. No Close-up yet: `close=False`.

## Repeated things: units

A rail, window, door, container, car, bollard is a **unit**: one mesh, and places. It does not count in the limits, and a 300 m ship with 4,000 windows stays small.
`Model.many = [(unit id, its choices, [(x, y, z, turn), …]), …]`. The ready ones: `rail window door container car bitts fan lash rib hoop deck_cover deck_plug rope_drum side_bollard sight person fan_box side_vent deck_tube parked_car cargo_box lash_rods road_car hopper_valve ladder_cage deck_winch power_pack hose_reel bottle_rack deck_lamp edge_pipes edge_pipes_end tank_vents hydrant basket scaffold air_fender worker steel_pile rope_coil drums sign_boards hung_hose small_store`, best through `ship_kit.py`:
`guard(path, h)` = a rail along a path · `windows(a, b, z, w, h, step, side, kind)` along a wall (seen from outside a is on the left) · `door(at, turn)` · `gather(many)` = equal ones together.
**A longer ship gets more of them, never longer ones.** Doors, rails and ladders keep their size.

## A house for a big ship

```python
# ship_parts/note_house.py
import numpy as np

from .. import fit as F, ship_kit as K
from ..model import Model
from ..ship_frame import House, Number


def _high(v):
    return 2.8 * v.floors


def _make(v):
    l, w, h = v.long / 2, v.wide / 2, _high(v)
    parts, many = [K.slab("HOUSE", "house", -l, l, -w, w, 0, h, .06), K.slab("BRIDGE GLASS", "glass", l - .05, l + .03, -w + .4, w - .4, h - 1.6, h - .6, 0)], []
    for q in range(int(v.floors) - 1):
        for a, b in (((l, -w), (l, w)), ((-l, w), (-l, -w)), ((l, w), (-l, w)), ((-l, -w), (l, -w))):
            many += K.windows(a, b, 2.8 * q + 1.7, .7, .9, 2.4)
    many += K.door((-l, 0, 0), np.pi) + K.guard([(-l, -w, h), (-l, w, h)])
    lamps = [F.nav(parts, "side.L", "side_red", (l - .5, w + .15, h - 1.2), d=.22, h=.28, board=True), F.nav(parts, "side.R", "side_green", (l - .5, -w - .15, h - 1.2), d=.22, h=.28, board=True)]
    return Model(parts, (), lamps, {}, [], (), K.gather(many))


MODULE = House("note_house", "Plain house", _make, places=("aft", "fore"), ships=(60, 400), share=.8, weight=0, asks=("beam",),
               size=lambda v: (v.long, v.wide, _high(v)), roof=lambda v: (-v.long / 2, v.long / 2, v.wide / 2, _high(v)), eye=lambda v: (v.long / 2, _high(v) - 1.1),
               mass=lambda v: .10 * v.long * v.wide * _high(v), fields=(Number("floors", "Floors with the bridge", 2, 10, 1, "", True, "House"), Number("wide", "Breadth", 5, 60, .1, "m", True, "House"),
                                                                       Number("long", "Length", 6, 30, .1, "m", True, "House")),
               auto={"floors": lambda f: round(2 + f["length"] / 40), "wide": lambda f: min(f["wide"], .8 * f["beam"]), "long": lambda f: max(7.0, .06 * f["length"])})
```

- `size` = length, breadth, height; `rooms(v)` = several boxes `(x0, x1, y0, y1, z0, z1)` when one says too much (bridge wings). **Everything drawn lies inside them** (a test looks); a rail on the roof does not count, a mast stands there.
- `roof` = its free roof: from, to, half its breadth, height – masts, domes and a helideck stand there. `eye` = x and height of the bridge windows: loads in front of it are kept low enough to see over.
- `places`: `aft fore middle side` (at the bow, to starboard: cargo as long as she is passes it). `share` = how much of the deck's breadth it usually takes.
- `auto` = what an automatic number comes to, from the facts. `ships` = the lengths of ship it is made for; on others it is refused with a sentence.

## A thing on deck

`where` says which list it stands in and what its zero is:

| `where` | List | Stands |
| --- | --- | --- |
| `edge` | `stands` | on the main deck at her side, `likes` = where along the free deck (0 = aft); `pair=True` = one on each side |
| `through` | `stands` | the same, and its foot goes through the hull (`holes(v)` = boxes cut out) |
| `crane` | `cranes` | at a side, in the middle or on the house, by its choice `stand` |
| `fore`, `aft` | `ends` | in the middle of the bow or stern deck |
| `bow`, `stern` | `ends` | over the bow or the transom |
| `top`, `beside` | `top` | on the house's roof (the larger `likes` stands further forward), at the house's sides |

**A crane also says** (0890c): `near` = where along the deck it would like to stand (`"aft"`, `"fore"` or 0 – 1), `ways(side)` = the turns to try, the first that is free (standard: boom towards the stern, else towards the bow). A crane at a side that is turned round has its outboard side on its other hand: ask for the fact `heads` (1 = towards the bow, -1 = turned round) and swing to `side * heads`, or it swings inboard over the house.
Whatever of a crane at the side stands on deck must stand on her: a boom rest beyond her bow or side means no free place (`Layout.on_board`). Where there is no deck for a rest, park the boom upright: `{"lifted": 62, "tower": "no"}`.
**A hull with pontoons** gives `hangs_by` in its form (0890c): the metres a thruster hangs from. Its size is judged by that, not by the draught, so it stays when she sinks to work.

```python
# ship_parts/note_thing.py
from .. import fit as F, ship_kit as K
from ..model import Model, Move
from ..ship_frame import Number, Thing


def _make(v):
    l, w, h = v.long / 2, .8, 1.6
    parts = [K.slab("STORE", "house", -l, l, -w, w, 0, h, .04)]
    lid = K.slab("STORE LID", "gear", -l, l, -w, w, h, h + .08, .02)
    lid.node = "store_lid"
    parts.append(lid)
    if v.close:
        parts += [F.cyl("HINGE", "steel", (x, w, h), (x + .12, w, h), .03, 12) for x in (-l * .6, l * .6)]
    return Model(parts, moves={"store_lid": Move((0, w, h), (-1, 0, 0), "turn", 0, 100, title="Lid of the store")})


MODULE = Thing("note_store", "Store with a lid", _make, where="edge", pair=True, most=4, likes=.3, ships=(15, 400), weight=0, size=lambda v: (v.long + .05, 1.7, 1.75), mass=lambda v: .6 * v.long,
               fields=(Number("long", "Length", 1, 6, .1, "m", True, "On deck"),), auto={"long": lambda f: max(1.2, .02 * f["length"])})
```

- Drawn for the **port side**; the starboard one is mirrored. `most` = how many entries in one list, `over=True` = it may stand out over the side, `spots(v, room)` = it stands in several places.
- **What moves** is a part with `node="…"` and a `Move(at, axis, how, lo, hi, on=…, free=…, title=…)`. A second one of the same name becomes `store_lid_2` by itself. Names of 0837c1 hold: `crane_slew crane_boom crane_jib · prop_p … · door …`.
- **What follows by itself** (0890c round 3): a `Move` with `how="aim" | "reach" | "plumb" | "under" | "fixed"` and `to="<another part>"`; it gets no slider. Ropes over wheels: `core/boats/reeve.py`; where everything is at any setting: `core/boats/pose.py`; both explained in `tasks/layout/0890c.md`.
- `mass` in tonnes, `high(v)` = its middle of weight over its foot (0 = half its height). Both count in how she floats.
- `away(v)` = what of its `mass` does not weigh on its foot: ((x, y, z, tonnes), …) in the module's own coordinates. A crane that is turned out: its boom, the crane's own steel. What hangs in the hook is not `mass` but `cargo` (next line). The rest of `mass` stays at its foot. It counts in her list, her trim and how steady she is (`Put.pulls`, `Put.side`).
- **What it carries** is not its `mass`: `cargo=lambda v: (Cargo(tonnes, (x, y, z)), …)` (`ship_goods.Cargo`), the middle of weight in the module's own coordinates, worked out from its choices (how far a crane is lifted and turned). It counts there in her height of weight, how far she leans and how she rolls; it is turned and mirrored as the module's shape is. Never add it to `mass` as well.
  - **On a hook:** `z` and `y` of the **boom's head**, where the rope leaves it, not of the thing below: there it pulls. An empty hook: `()`.
  - **Loose or liquid** (grain, ore, sand, oil, spoil in a hopper): `ship_goods.fill(kind, long, wide, floor, top, x)`, or `Cargo(…, floor=z)` with a density of your own. She takes no more than she can carry at her draught, and with less in it the middle sinks towards `floor`: never at a fixed height. Reckon from the **real** floor (`ship_goods.bottom(depth)` over her bottom), not from the one that is drawn over the water.
  - **She lies deeper for what is in her** (the hopper dredger: her draughts are an empty ship's): `Cargo(…)` with **no** `floor` and its real middle, worked out from the shape it has at that level (`dredge_hopper.sand_cargo`). All of it counts, and she sinks until the water carries it.
  - Her draught is a number one chooses; what the cargo leaves of it is ballast water. `figures()`: `own_weight` + `cargo` + `ballast` = `weight`.

## A boat's hull and house: drawn by lines

Up to about 45 m a hull has a character that numbers do not give. It is drawn **once, at one size**, by its long lines (`hull.Line`: `[(x, half breadth, z)]` from transom to stem, keel first, deck edge last). `Tools t` carries every point to where it is on a longer, wider or deeper one; what is a size of its own (a bollard, a door, a radar) keeps it.

```python
# ship_parts/note_boat.py
import numpy as np

from .. import fit as F, hull as H, shared as S
from ..cabin import Cabin
from ..ship_forms import Plan
from ._boat import SMALL, house, hull

STERN, BOW, DECK = -5.0, 5.0, 1.0
LINES = (H.Line(((STERN, .0, -.45), (0, .0, -.60), (3.6, .0, -.45), (4.6, .0, .1)), 0, 3), H.Line(((STERN, 1.45, -.10), (0, 1.5, -.12), (3.0, .9, .0), (4.75, .0, .35)), .04, 3),
         H.Line(((STERN, 1.6, DECK), (0, 1.7, DECK), (3.2, 1.2, 1.15), (BOW, .0, 1.35))))
PLAN = Plan(LINES, DECK, 0.0, .6, (), spots={"prop": ((-4.2, 0.0, -.55, .28, -.25),)}, main=(STERN + .2, 2.6))


def _gear(v, f, t, parts, moves):
    xs = np.linspace(STERN + .05, 4.6, 10 if F.light() else 24)
    parts += F.both(F.fender(t.P([(x, f.edge0(x), f.top0(x) - .12) for x in xs]), .10, .15))
    for x in np.linspace(-3.5, 1.5, t.n(3)):                                    # a longer boat gets more of them
        parts += F.both(F.tyre(t.A(x, f.edge0(x) + .2, DECK - .35), (0, 1, 0), .28, .16))
    parts += F.bitts(t.A(-4.3, 0, DECK), 90, .3, .05)


def _house(v, t, parts, moves, lamps):
    box = ((-1.0, -1.0), (1.6, -1.0), (1.6, 1.0), (-1.0, 1.0))
    c = Cabin([t.ring(DECK, box), t.ring(2.0, box), t.ring(3.0, ((-1.0, -.9), (1.2, -.9), (1.2, .9), (-1.0, .9)))], .10)
    c.row(1, 0, t.n(3), .1, .85, .05, .04)
    c.row(1, 2, t.n(3), .1, .85, .05, .04)
    c.window(1, 1, .06, .1, .94, .85)
    c.door(0, 3, .5, .75, 1.85, title="Door aft")
    parts += c.parts()
    moves.update(c.moves)
    lamps += S.lights(parts, t.A(1.0, .95, 2.95), t.A(-.2, 0, 4.0), t.A(-1.05, 0, 2.9), t.A(-.2, 0, 4.4), t.A(-.2, .15, 4.0))


MODULES = (
    hull("note_boat", "Small round hull", PLAN, _gear, (.3, .3, .55, .5, .1), (3.0, .75), .6, (3.6, -4.0), .2, .1, ships=SMALL, weight=0),
    house("note_wheelhouse", "Small house", _house, (-1.0, 1.6), 2.0, DECK, ((-1.4, 1.75, -1.25, 1.25, DECK, 3.4), (-.8, .4, -.4, .4, 3.4, 4.8)), .8, (1.2, 2.6), ships=SMALL, long=(2.6, 5.0, 10.0), cut=.2, weight=0),
)
```

- `hull(id, label, plan, gear, over, name, stern, keel, h, port_h, …)`: `over` = how far the gear stands out (aft, fore, each side, up, down) · `name` = (x, height) of her name on the bow, `stern` = its height there, `keel` = x of the draught figures.
- `Plan(lines, deck, y0, inner, cross, spots, main)`: `y0`, `inner`, `cross` for two hulls (0 and `()` for one) · `main` = where the main deck is free to stand on, from – to · `spots` = `{"prop": ((x, y, z, radius, height of the hull over it), …)}`, also `jet`, `engine`.
- `house(id, label, draw, foot, wide, deck, rooms, tonnes, eye, long=(least, most, the boat length it was drawn for), cut=…)`: drawn **where it stood on that boat**; when it grows, everything aft of `cut` moves aft.
- `f.edge0(x)`, `f.top0(x)` = her edge and deck height as drawn; `t.A`, `t.P`, `t.box`, `t.ring` carry points along; `f.across(x, half, z0, z1)` the same for a fender across the bow.
- A rubber boat: `family="tube"` (`boat_rib.py`).

## A hull from numbers

`one` (bow bulb / straight / axe / back / spoon / flat, stern transom / cruiser / slope / pods, fullness, straight middle, sheer, raised ends), `two`, `pontoons`. One formula, so mesh, light, water and weight always agree.
**You rarely write one:** a type sets the numbers. Better plating, weld lines or an anchor pocket = a hull module of your own that calls `hulls._one(v)` or takes `One(Numbers(…))` as its `form` and draws its own skin over it.
A `form` answers: `areas() deck(x) edge(x) side(x, z) under(x, y) at(draught) solid(steps) skin(solid) spots(what, n) blocks()` and `why` = sentences when the numbers do not go together (`ship_form.Form`).

## A type

```python
# designs/note_ship.py
from ..ship_frame import Type, start

DESIGN = start(Type(
    "note_ship", "Small cargo ship", "cargo", (70, 130, 90), ((88, 12.5, 7.0, 5.4), (115, 16.5, 9.0, 6.9)),
    usual={"hull_bow": "bulb", "hull_full": .80, "hull_fore": lambda L: .10 * L, "hull_fore_high": 2.4, "house": "tower", "house_at": "aft", "house_floors": 4, "funnel": "single", "deck": "hatches",
           "drive": "screws", "load": "none", "cranes": [], "ends": ["windlass", "foremast"], "top": ["mast"], "stands": []},
    often={"hull": {"one": 1}, "house": {"tower": 3, "low": 1}, "deck": {"hatches": 1}, "load": {"none": 1}, "drive": {"screws": 1}, "funnel": {"single": 1}},
    sets={"cranes": (((), 3), ((["deck_crane", {"stand": "port"}],), 1))}, slim=(5.4, 8.5), flat=(1.9, 3.4), free=.10, vessel="PSV", knots=12, about="One plain sentence."))
```

- `length` = least, most, usual. `sizes` = real ones `(length, beam, depth, draught)`: numbers are read off the line between them (source: `REF-ships.md`, `tasks/0892/REF-boats.md`).
- `usual` = `{choice: value or f(length)}`; a module's own choice is `hull_bow`, `house_floors`, `deck_holds` … For boats `house_front` or `house_back` = x where the house begins, and `usual["hull"]` names the hull module.
- `often` = what Random picks, how often; what is not named is not drawn. `sets` = whole lists with how often. `slim` = length : beam, `flat` = beam : draught, least and most. `free` = least freeboard as a share of her depth.
- `sunk` = `((length, draught), …)` (0890c): how deep she lies when she fills her tanks to work. She then has the choice "How deep she lies" (`afloat` = `sails` / `works`); any module may ask for the fact `afloat` and stand differently at work (boom up, gangway out). `limits` = `{"beam": (least, most), "depth": …, "draught": …}` where a type goes beyond what a ship has.
- `keeps` = `("hull", "house", "deck", "<a crane>")` (0890c): what makes her what she is. A smaller choice that would cost her one of these is refused with the reason, instead of done without a word; only the length, or that choice itself, may take it away.
- `vessel` = the nearest of `core/vessel_kinds` (how she turns and stops). `offered=False` until the owner has seen her.
- Kinds: `ctv small` (0837c1) · `heavy cargo carrier offshore platform` (`ships.py`). A design that is drawn whole, without the frame (`Design(…)`, `tasks/0837/BOAT-API.md` 4), still works beside these.

## A load, a main deck, a drive

| Class | Own zero, facts | It also says |
| --- | --- | --- |
| `Deck` | the middle of its free stretch, main deck; `bed`, `wide` = metres it may take | `least` metres · `floor(v)` = where a load stands on it, `None` = nowhere · `posts(v)` = x where a crane can stand between holds · `whole=True` = the whole breadth |
| `Load` | the middle of the floor; `bed`, `wide`, `up`, `eye`; offered under booms at rest, or else between them | `once=True` = one, however many places there are |
| `Drive` | the ship's own coordinates; `spots` = `((x, y, z, radius, hull over it), …)` | `what` = `prop pod jet engine`, `count(v)` |
| `Funnel` | the middle of its foot; `tall`, `up` | |

The hull has one fact more, `busy`: where houses, posts and loads stand on her deck – rails end there and bollards keep clear of it.

A fact not in `asks` is an error, on purpose: every fact more is one more reason for a mesh of its own. All of them: `FACTS` in `ship_frame.py`.

## What there is to ask (pages, randomizer, scene)

`from fresing_render.core import boats as B`

| Call | Gives |
| --- | --- |
| `B.new("heavy", design="heavy_transport", length=180)` | her text; `B.random_spec(seed, {"design": (…)})` a random one |
| `B.fields(sp)` | the choices she has **now**, with `sort`, `label`, `group` (`ship_frame.GROUPS`) |
| `B.value(sp, name)` · `B.listed(sp, "cranes")` | what an automatic one comes to · the entries of a list, to add one or take one out |
| `B.options(sp, name)` · `B.why_not(sp, name, option)` | what fits beside the rest · the sentence for a grey row, "" = fits |
| `B.change_said(sp, length=230, …)` | (the new ship, [what gave way, in sentences]); `ValueError` with a sentence when it cannot be |
| `ship_frame.FRAME.layout(sp)` | worked out: `figures()` (weight, own weight, carries, cargo, ballast, gm, roll period, freeboard, air draught, free deck), `size()`, `free_deck()`, `floats()`, `puts`, `clashes`, `pieces()` |

`gm` and `roll_period` are a plain check from the hull's own shape and the weights of the parts. It is a picture, not a stability calculation: say so once on a page. Cranes and cargo at one side are levelled with the ballast she can still carry; if she would lean more than 3 degrees even so, she is refused with the number of degrees. Whether she lies level fore and aft is **not** checked. `air_draught` = her highest point over the water.
What gives way first: `ShipFrame.order`. What was chosen last stays.

## In the scene

`fresing_render/blender/boats.py`: her empty carries the text (`fr_boat`); under it stands an object per module, per part that moves and per sort of repeated thing (`fr_boat_part` = its name).

| Call | What it does |
| --- | --- |
| `boats.add(scene, sp, at, heading, level, lights)` | puts her there: `at` = the middle of her length on the water; -> her empty |
| `boats.change(scene, root, **choices)` | the same boat with other choices; -> what gave way, in sentences. `ValueError` with a sentence: she is as she was |
| `boats.set_level(scene, root, level)` | "close", "near", "light", "far" |
| `boats.paint(root)`, `boats.spec(root)`, `boats.remove(scene, root)` | colours and wear without a new shape; her text; away with her |

- An object whose part is still there **stays the same object**: a turned crane stays turned, what the user hung on it stays on it. What hung on a part that went stays where it was, on the ship.
  So give a part that moves the same `node` name at every level.
- Shapes are shared meshes, kept on disk (the import cache's `boats/`): a second ship of the same parts costs hardly anything. Never write into one.
- A module's shape changed? Raise its `version`: the kept files are made again.

## Rules for every shape

`tasks/0890-…` "Rules for every part" and `tasks/0837/BOAT-API.md` 7 hold: several real ones mixed, no names, badges, line's colours or reference pictures, **no cable-lay equipment in any form**; closed below the water; depth, never a smooth box with lines.
Material keys: `core/boats/looks.py` (a new key: at the end only).

## Before you push

`~/venv/bin/python -m pytest -q tests/test_ship_frame.py tests/test_ship_note.py`: takes every module and type that is there and says what is over its limit, stands out of its room, does not float or asks for a fact it does not name.
