# How to write a part of a machine (task 0891a)

For 0891c – j. The code is on branch `claude/busy-hawking-o7mpj7` until 0891a is on `main`: **start from it** (merge it first).
The examples are run by `tests/test_machine_note.py`. Metres, degrees, tonnes; x forward, y left, z up; **front axle x = 0, road z = 0**.
What is the same as on a truck (four levels, `Bench`, lamps, tags, the three sorts of choice, versions) is in `tasks/0883/TRUCK-API.md` and not said twice.

## In one minute

- A machine is one short text of choices. Each choice with a shape is a **module**: a body, a drive, a mast, a bucket. One file each, or a few alike, with a line `MODULE = …` or `MODULES = (…)`; **found by its name**, no list to edit.
- A **kind** (forklift, digger) says its size classes, which modules it can have and its `Plan`: where things go. No module names another one.
- **An arm is worked out, not drawn.** It is hinges, slides, cylinders, chains and hoses (`Rig`); its pose is a few numbers ("forks at 2.40 m"). Rails, sections and rods are the same shape at every pose.
- What does not fit is not offered, and says why in one sentence. What gives way to a new choice is worked out for you.
- It is a picture, not a load chart: what a machine lifts is a **size class**, and the page says so.

| Folder in `core/vehicles/` | What | Class | Whose |
| --- | --- | --- | --- |
| `machine_kinds/` | a type of machine | `Machine` | c – g, one file each |
| `machine_parts/` `bodies.py` | chassis, hood, counterweight | `Body`, `Weight` | c – g: a **new file** of your own |
| `drives.py` · `runs.py` · `places.py` | diesel, gas, electric · wheels, tracks · guard, cabs, standing | `Drive` · `Run` · `Place` | c – g: a new file |
| `masts.py` · `booms.py` · `digger_arms.py` · `loader_arms.py` · `scissors.py` · `lattices.py` | arms | `Arm` + `Shape`s | c – g |
| `legs.py` · `things.py` · `shapes.py` | outriggers · lamps, camera, marks · cylinder, chain, hose, axle, wheel | `Legs` · `Thing` · `Shape` | everyone: add, do not change |
| `machine_tools/` | what hangs in front | `Tool`, `Coupler` | h, one file each |

`machine_frame.py`, `machine_space.py`, `machine_arm.py` and `modular.py` are 0891a's. The files there now are plain shapes of the right size. **A better one replaces it and keeps its `id`** (saved machines name it), with a higher `version`.

## Triangles

| | Close-up | Normal | Traffic | Far |
| --- | --- | --- | --- | --- |
| body | 70,000 | 9,000 | 850 | 50 |
| cab | 75,000 | 10,000 | 900 | 50 |
| weight | 30,000 | 4,500 | 350 | 14 |
| tool | 46,000 | 4,500 | 420 | 14 |
| drive | 22,000 | 2,200 | 150 | 0 |
| arm (each shape of it) | 20,000 | 1,500 | 280 | 48 |
| cylinder (each piece) | 2,600 | 330 | 36 | 0 |
| chain, hose, rope | 4,500 | 420 | 40 | 0 |
| axle | 10,000 | 700 | 50 | 0 |
| wheel | 14,000 | 1,500 | 110 | 22 |
| leg (each shape) | 14,000 | 900 | 100 | 24 |
| thing | 10,000 | 700 | 60 | 0 |
| **whole machine** | 350,000 | 60,000 | 6,000 | 300 |

`BUDGET` and `FAR` in `machine_frame.py`. A large smooth casting needs more: `Module(budget=(close, near, light))` in its place (0891b); the whole machine stays within 200,000 / 60,000 / 6,000 with everything on it. A mast of four stages counts four times. **From far away only what has `b.boxes` (or `b.far` = a few plain plates) is there**: give every large part one, 12 triangles a box.

## A small thing

Drawn standing on its edge: foot at 0, z = out, x = forward (on a wall: down). `mount` = the edges it can sit on, best first: `roof_front`, `roof_rear`, `hood`, `back`, `side_l`, `post_l`, `post_rear` – and any your kind's `Plan.mounts` adds. Two on one edge stand 5 cm apart by themselves; no room = a sentence.

```python
# machine_parts/strobe.py
from ._kit import Bench, Thing, rbox


def make(v):
    b = Bench(v)
    b.add(rbox("STROBE FOOT", "black", (.10, .16, .02), (0, 0, .01), .004, 1))
    b.lamp("STROBE", "beacon", "beacon", (.03, .14, .05), (0, 0, .05), (1, 0, 0), .006)
    return b.done()


MODULE = Thing("strobe", "Flat strobe", make, mount=("roof_front", "hood"), wide=lambda v: .18, at=0.0, high=lambda v: .08, needs=(("roof", "A strobe needs a roof to stand on"),))
```

## A tool

Where its x = y = z = 0 is depends on what holds it (`HEADS` in `machine_frame.py`; your tool's `heads` must hold the arm's `head`):

| `heads` | Zero | Hung on |
| --- | --- | --- |
| `carriage` | x = the forks' **front face**, z = their underside | a mast |
| `coupler` | the same; a bucket's back edge | a boom, a loader |
| `pins` | the pin at the stick's end; x points on along the stick, the tool opens towards **–z** | a digger |
| `hook` | the point the hook hangs from | a rope |
| `deck` | the middle of a platform's floor | a scissor |

What holds a tool ends `back_of(v)` behind x = 0; everything of the tool lies in front of that, and hooks reach back to it: `hooks_at(v)` = (y, lower z, upper z) of the four places a carriage or coupler can be hooked on. `tool_scale(v)` = its thickness for the size class (1 = 3.5 t). A digging bucket's link pin is `digger_arms.bits(s)["ear"]`.
`box(v)` = its outermost corners, for the ground and the machine itself. `takes` = the size classes it is made for, `mass` its weight, `ahead` how far it pushes the load out, `least` = what must be left to carry: too heavy or too far out for this machine = "it would tip forward".
`fits(v)` = [("why these numbers do not suit this machine, a sentence", ("wide", …)), …]; legs have the same.

```python
# machine_tools/carpet_pole.py
from ..machine_parts._kit import Bench, Number, Tool, back_of, rbox, tool_scale, tube


def long(v):
    return v.long or 2.5


def make(v):
    b, s, d, L = Bench(v), tool_scale(v), back_of(v), long(v)
    b.add(rbox("POLE PLATE", "body", (.03, .50 * s, .46 * s), (-.015, 0, .23 * s), .005, 1), *(rbox("POLE HOOK", "body", (d, .06, .07), (-d / 2, y * s, .40 * s), .005, 1) for y in (-.16, .16)))
    b.add(tube("CARPET POLE", "steel", [(0, 0, .20 * s), (L, 0, .20 * s)], .035 * s, v.pick(28, 16, 6)))
    b.boxes = [((L, .07 * s, .07 * s), (L / 2, 0, .20 * s))]
    return b.done()


MODULE = Tool("carpet_pole", "Carpet pole", make, asks=("lifts",), heads=("carriage", "coupler"), takes=(1.0, 6.0), mass=.12, least=lambda v: .3 * v.lifts, ahead=lambda v: .5,
              box=lambda v: ((-.03, -.25 * tool_scale(v), 0.0), (long(v), .25 * tool_scale(v), .46 * tool_scale(v))), fields=(Number("long", "Length of the pole", 1.5, 4.0, .1),))
```

(A `Number` nobody chose arrives as `None`: decide then, in one small function that `make` and `box` both use.)

A tool with **parts that move** gives `rig(v, base, at)`: `base` = the node it hangs on, `at` = its zero there. Its `make` is then not used (`None`): the still part is a `Put` too. Kind `"tool"` in every `Put`, `head` = `None`, `moves` with ids of its own (the user's `to_tip_bin`). Each shape is a `Shape` in `MODULES`; it gets only the numbers in its `Put`.

```python
# machine_tools/tipping_bin.py
from ..machine_parts._kit import Bench, Move, Node, Put, Ram, Rig, Shape, Tool, back_of, hooks_at, rbox, tool_scale

TIP = Move("tip_bin", "Bin tipped", 0.0, 50.0, "°", 1.0)


def rig(v, base, at):
    (x, y, z), s = at, tool_scale(v)
    pin, k = (x + .30 * s, y, z + .10 * s), {"high": round(s, 3)}
    return Rig([TIP], [Node("bin", "Bin", base, pin, "y", lambda p, _at: -p["tip_bin"])],
               [Put("bin_frame", {**k, "sizes": (round(back_of(v), 3), *(round(q, 3) for q in hooks_at(v)))}, base, at, "tool"), Put("bin_box", k, "bin", pin, "tool")],
               [Ram("bin", "Tipping cylinder", (base, (x + .07 * s, y, z + .06 * s)), ("bin", (x + .09 * s, y, z + .46 * s)), .025 * s)], [], None, [("bin", (x + 1.05 * s, y, z + .60 * s))])


def frame(v):
    b, s, (d, y, z0, z1) = Bench(v), v.high, v.sizes
    b.add(*(rbox("BIN HOOK", "black", (d + .02, .06 * s, .08 * s), ((.02 - d) / 2, q * y, z), .004, 1) for q in (1, -1) for z in (z0, z1)), rbox("BIN FRAME", "black", (.03, .70 * s, .46 * s), (.015, 0, .25 * s), .004, 1))
    b.add(*(rbox("BIN ARM", "black", (.38 * s, .03 * s, .07 * s), (.19 * s, q * .30 * s, .06 * s), .004, 1) for q in (1, -1)), rbox("CYLINDER FOOT", "black", (.08 * s, .10 * s, .02 * s), (.055 * s, 0, .035 * s), .002, 1))
    return b.done()


def box(v):
    """Drawn from its pin at 0."""
    b, s = Bench(v), v.high
    b.add(rbox("BIN FLOOR", "body", (.85 * s, 1.0 * s, .02 * s), (.325 * s, 0, .02 * s), .002, 1), *(rbox("BIN WALL", "body", (.02 * s, 1.0 * s, .50 * s), (x * s, 0, .26 * s), .002, 1) for x in (-.09, .74)),
          *(rbox("BIN SIDE", "body", (.85 * s, .02 * s, .50 * s), (.325 * s, q * .49 * s, .26 * s), .002, 1) for q in (1, -1)), rbox("CYLINDER EAR", "body", (.13 * s, .08 * s, .04 * s), (-.16 * s, 0, .40 * s), .002, 1))
    b.boxes = [((.85 * s, s, .50 * s), (.325 * s, 0, .26 * s))]
    return b.done()


MODULES = (Tool("tipping_bin", "Tipping bin", None, asks=("lifts",), heads=("carriage", "coupler"), takes=(1.0, 6.0), mass=.15, least=lambda v: .3 * v.lifts, ahead=lambda v: .1, moves=(TIP,), rig=rig,
                box=lambda v: ((0.0, -.5 * tool_scale(v), 0.0), (1.05 * tool_scale(v), .5 * tool_scale(v), .6 * tool_scale(v)))),
           Shape("bin_frame", "Frame of the bin", frame, asks=("high", "sizes")), Shape("bin_box", "Bin", box, asks=("high",)))
```

## An arm

`work(v)` -> ({its own numbers that were automatic}, [("why not, a sentence", ("choice", …)), …]) · `rig(v, base)` -> `Rig` · `high(v)` = how high it is lowered (a door).
**Give every place as it is with all joints at zero**, in the machine's coordinates: boom level, mast upright, nothing slid out. The rig works out the rest.

| | |
| --- | --- |
| `Move(id, label, from, to, unit, step, rest)` | one number of the pose, the user's `to_<id>`; `rest` = as it drives. An arm's `moves` have the widest range of any size, the rig's own ones the real range |
| `Node(id, name, on, at, how, value, way)` | a part that moves on another: hinged about `x`, `y`, `z` at `at`, or `slide` along `way`. `value(p, at)` = degrees or metres. About y a positive angle **lifts the front**. **Every node needs a shape or a node on it**, and a plain name: it becomes a hinge the user sees |
| `Put(shape, v, on, at, kind, turn, rot)` | a rigid shape on a node. The shape is drawn from its own 0 out of `v` only: equal numbers = one mesh for every machine. Round them (`round(x, 3)`) |
| `Ram(id, name, (node, pin), (node, pin), r)` | a cylinder. Barrel, rod and how many go into each other come from its shortest and longest over the whole travel; more than about 1.75 to 1 becomes telescopic. "The cylinder goes from … to …" = move a pin |
| `hose(id, name, on, (node, point), leaves along, (node, point), arrives from, r, slack)` | a hose that keeps its length. `on` = the node it is drawn on. `slack` 1.06; lay it where it has room at both ends |
| `Line(id, name, on, path, "chain" or "hose", v, keeps)` | a chain or rope with a way of its own: `over(…)` lays it round wheels |
| `linked(pin, arm, target, bar)` | the angle of a rocker tied to a point by a bar of fixed length |
| `Rig(moves, nodes, puts, rams, lines, head, marks, feels)` | `head` = (node, point) the tool hangs on; `marks` = its outermost points (the size over all); `feels` = points that must not get into the machine |

```python
# machine_parts/tilt_arm.py
from ._kit import SIDE, Arm, Bench, Move, Node, Number, Put, Ram, Rig, Shape, hose, pinned, plate, rounded

HI = 62.0


def long(v):
    return v.long if v.long is not None else 2.0


def work(v):
    L = long(v)
    return {"long": L}, ([(f"An arm of {L:g} m is too long for this frame: at most 3 m", ("long",))] if L > 3.0 and v.lifts < 4 else [])


def rig(v, base):
    (x, _y, z), L = v.arm, long(v)
    return Rig([Move("raise", "Arm", 0.0, HI, "°", 1.0)],
               [Node("lever", "Arm", base, (x, 0.0, z), "y", lambda p, at: p["raise"]), Node("lever_head", "Head of the arm", "lever", (x + L, 0.0, z), "y", lambda p, at: -p["raise"])],
               [Put("tilt_beam", {"long": round(L, 3), "wide": .16}, "lever", (x, 0.0, z)), Put("tilt_beam", {"long": .14, "wide": .30}, "lever_head", (x + L + .112, 0.0, z))],
               [Ram("raise", "Lifting cylinder", (base, (x + .15, 0.0, z - .55)), ("lever", (x + .55 * L, 0.0, z - .10)), .045)],
               [hose("lever_hose", "Hose to the head", "lever", ("lever", (x + .8 * L, .12, z)), (1, 0, .3), ("lever_head", (x + L + .2, .12, z)), (-.3, 0, 1), .010, 1.15)],
               ("lever_head", (x + L + .30, 0.0, z - .20)), [("lever_head", (x + L + .25, 0.0, z + .06))])


def beam(v):
    b, L, w = Bench(v), v.long, v.wide / 2
    b.add(plate("TILT ARM", "body", rounded([(-.06, -.07), (L + .05, -.06), (L + .05, .06), (-.06, .07)], .05, v.pick(8, 5, 1)), SIDE, -w, w, .006 if v.near else 0), pinned(v, "ARM PIN", (0, 0, 0), w + .02, .03))
    b.boxes = [((L, 2 * w, .13), (L / 2, 0, 0))]
    return b.done()


MODULES = (Arm("tilt_arm", "Arm that tilts up", None, asks=("lifts", "arm"), work=work, rig=rig, moves=(Move("raise", "Arm", 0.0, HI, "°", 1.0),), head="coupler", high=lambda v: v.arm[2] + .1,
               stands={"half": {"raise": .5}, "up": {"raise": 1.0}, "out": {"raise": .3}}, fields=(Number("long", "Length of the arm", 1.5, 4.0, .1),)),
           Shape("tilt_beam", "Beam", beam, asks=("long", "wide")))
```

`F.FRAME.layout(sp)`: `.rig`, `.state.at(node, point)` = where a point is now, `.mechanism()` = all hinges, limits, cylinders as plain data, `.table("raise")` = how every joint follows one number (0891i). `F.FRAME.towards(sp, (x, y, z))` = the machine with its tool there (`None` = any).

## A kind of machine

`Klass(id, label, tonnes, {numbers}, often)`: the size classes; `wheelbase`, `width`, `top` (roof), `r1`, `w1`, `r2`, `w2` (tyres) are read by the frame, the others are yours (`v.n`, `g.<name>`).
`plan(g)` -> `Plan`: the back, the nose, the driver's place, **where the arm is hung on (`arm`), how wide it may be there (`arm_wide`) and where the front face of what it carries is as it drives (`face`)**, the ring it turns on, the free stretches for legs, the edges for lamps, `exhaust`, `bottle`, `flap` (the cover on the side), `solids` = boxes a tool may not go into: (x from, x to, half width, z from, z to, turns with the upper part).
`has` = the modules per role, the first = what a new one has; `""` first or among them = "none" is a choice. `gives=("turns",)` = the upper part turns: `Plan.ring`, and body, cab, weight and drive stand on it; the body's `base` is the lower half. `steers` with `"bent"` = it bends at `Plan.waist`; `base` is the front half.
`starts` = well-known ones, freely changed afterwards. **`offered=False` until a look has the owner's OK.** An empty role (no legs, no arm) is simply left out.

```python
# machine_kinds/yard_hauler.py
from ..machine_frame import Klass, Machine, Mount, Plan


def plan(g):
    wb, W, deck = g.wheelbase, g.width, 1.05
    return Plan(rear=-wb - .75, nose=.12, under=.24, floor=.55, deck=deck, seat=(-.85, 0.0), room=(1.20, min(W * .8, 1.2)), arm=(.24, 0.0, .82), arm_wide=W - 2 * g.w1 - .1, face=2.55,
                mounts={"hood": Mount((-wb - .4, 0.0, deck), (0, 0, 1), W * .3), "back": Mount((-wb - .752, 0.0, .8), (-1, 0, 0), W * .3)}, exhaust=(-wb - .3, -.3 * W, deck), flap=(-wb + .50, -wb + 1.0, W * .44, .45, .95),
                solids=((-wb - .75, .2, W / 2, .24, 1.0, False),))


SIZES = (Klass("3", "3 t", 3.0, {"wheelbase": 1.9, "width": 1.5, "top": 2.3, "r1": .36, "w1": .24, "r2": .36, "w2": .24}, 2), Klass("5", "5 t", 5.0, {"wheelbase": 2.2, "width": 1.7, "top": 2.4, "r1": .42, "w1": .28, "r2": .42, "w2": .28}, 1))

MODULE = Machine("yard_hauler", "Yard hauler", None, kind=("forklift", "Forklift"), sizes=SIZES, plan=plan, steers=("rear", "all"), has={"body": ("forklift",), "drive": ("diesel", "electric"), "run": ("four",), "place": ("guard",), "arm": ("tilt_arm",), "tool": ("forks", "bucket")},
                 usual={"size": "3", "things": ("beacon",)}, about="Carries things over a yard.", starts={"yard_3t": ("Yard hauler, 3 t", {"drive": "electric"})})
```

**Works at both ends:** the frame tries your kind at the least and the most of every number it lets the user set (wheelbase, width, roof, tyres), and your arm at the ends of its own. A pin that comes too near another there gives "no cylinder goes from … to …": move the pin with the machine, or say in `work` / `fits` that it does not fit.

## Rules

- What a module may ask for is the list `FACTS` in `machine_frame.py`, each with one line on what it is; a shape in a `Put` only its second half (`long`, `high`, `wide`, `thick`, `r`, `sizes`, …). `swing` = how far the inner steered wheel turns, `clear` = half the width free between the wheels, turned too: a chassis or weight beside steered wheels stays within it. A new fact: one line there, one in `Layout.places`; ask 0891a's files' owner. **Ask for little**: each fact is one more reason for a mesh of its own.
- Never stretch a mesh. A size is a number with a step.
- Black is not one black: `black`, `chassis`, `rubber`, `castiron`, `gloss` side by side; the looks are 0891b's (`tasks/0891/MACHINE-WAY.md`).
- No make: own badge, colours, face. No sticker of a company on an upper part that turns (the logo stays with the machine, not with the part).
- What the driver sees through (`glass`) and small things (`thing`) have no far shape.
- `mounts(v)` of a driver's place brings `roof_front`, `roof_rear`, `post_l`, `post_rear`; a new edge gets a new name.
- Check yours with `tests/machine_hits.py`: `anyone` = a random machine at a random pose; `hits(lay)` = what stands inside what, over 12 mm (tyres and the arm's own parts too; a pin in its eye is meant to); `loose(lay)` = what hangs in the air. `tests/test_machine_frame.py` takes in every kind in the folder by itself.
- `size()` is worked out from `marks`, cylinders, wheels and the tool's `box`: give the arm a mark at each corner that can be outermost.
- A saved text of an unknown machine or with damaged numbers: ask `V.problems(sp)` first. `F.FRAME.layout` takes it for good.

## A finished look over several pieces (0891b)

A machine drawn after a real one is one drawing in several modules. Its plan says `look="forklift_35"`; a module with that look asks for the fact `look` and draws it, else the plain shape; its `version` goes up.
A small thing may ask for it too (lamps on their arms). What hangs on the arm gets the look of the arm (`Rig(…, look=)`), not of the plan: forks fit the carriage they hang on.
Example: `machine_parts/forklift_35.py`, its tests `tests/test_forklift_35.py` (every other mast, drive, weight, place and size with it: nothing collides, nothing hangs loose).
