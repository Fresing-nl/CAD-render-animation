# Slots and parts: bumper, lamps, grille, mirrors … of a cab or a van (task 0903a)

For 0903b, c, 0883c, d, f, 0887c, d, i, later cars and buses. The code is on branch `claude/ecstatic-knuth-uoyosi` until 0903a is on `main`: **merge it first** (it holds 0883a, 0883e, 0887a).
**Read `tasks/0883/TRUCK-API.md` first** (vans: `tasks/0887/VAN-API.md` too): a part is a module like a tank – one file found by its line `MODULE =`, `v` with what it asks for, own choices in `fields`, sentences for what does not go together. Only what is different stands here.

## The idea

- A **slot** = a named place on a type: its zero, its outline, what stands behind it, and **which of the type's own parts stand there now**.
- A **part** = one file in `cab_parts/` or `van_parts/`. It says for which slot it is. It knows no type; a type knows no part.
- **"Standard" is always the first choice** and means: what the type draws itself. It is never written into a project's text, so a vehicle from before stays as it is, to the triangle.
- **One mesh per part, never one per combination.** The type is still drawn once. As soon as one slot is changed it is shown as its *core* (what lies in no slot), one *slice* per slot that stays, and the chosen parts. The slices are cut out of the same drawing by the names in `drawn`; you do nothing for it.
- A type without slots works as before. A slot nobody has a part for shows no choice.

| Slot (`core/vehicles/slots.py`) | On the page | Trucks | Vans | Behind it |
| --- | --- | --- | --- | --- |
| `bumper` | Bumper | yes | yes | open |
| `hatch` | Front hatch (bonnet) | yes | – | open |
| `headlamps` | Headlamps, both sides one choice | yes | yes | open, cut into `bumper` or `hatch`, or by themselves |
| `grille` | Upper grille | yes, cut into `hatch` | yes (its lower one belongs to the bumper) | open |
| `intake` | Lower grille | yes, cut into `bumper` | – | open |
| `foglamps` | Fog lamps | yes | yes | open, cut into `bumper` |
| `visor` | Sun visor | yes | – | closed |
| `mirrors` | Mirrors | yes | yes | closed |
| `steps` | Steps (vans: `label="Side step"`) | yes | yes | trucks open, vans closed |
| `arches` | Wheel arch edges | yes | yes, front and rear | open (a groove) |
| `deflectors` | Air deflectors | yes | – | closed |
| `markers` | Side marker lamps | yes | yes | closed |
| `strips`, `railcover` | Side strips, Sliding door rail | – | yes | open (a groove) |
| `handles` | Door handles | – | yes | closed |
| `rearbumper`, `taillamps`, `plateholder` | Rear bumper, Rear lamps, Number plate holder | – (`chassis/`) | yes | open, open, closed |

Another place? Add a line to `SLOTS`: no `_` in its id, no id another choice has (`left`, `side`, `front`, `plate` … are used).

**Triangles of a part:** 12,000 close-up · 1,800 normal · 240 traffic · 0 far (`slots.LIMIT`; the far shape stays the type's). A pair counts twice. What a slot's standard uses is gone when another part stands there.

## A type says its slots

Two or three more words in `Cab(…)` or `Van(…)`: `slots`, `hinges`, and `stands` when more can open than `v.doors` says.

```python
# cabs/note_cab.py
from ..chassis._kit import Bench
from ..kit import Door, rbox
from ..slots import Slot
from ..truck_frame import Cab, Mount, Seam

FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)


def make(v):
    b = Bench(v)
    b.block("CAB", "body", (2.1, 2.5, 2.55), (.45, 0, 2.38), .08, 3, far=True)
    b.block("BUMPER", "body", (.30, 2.5, .60), (1.40, 0, .80), .03)
    b.block("NUMBER PLATE", "plate_white", (.01, .52, .11), (1.556, 0, .66), 0)
    for k, (name, kind, y) in enumerate((("dipped.L", "dipped", .72), ("main.L", "main", .84), ("turn_front.L", "indicator", 1.08), ("position.L", "front_position", .97))):
        b.lamp("HEAD LAMP", name, kind, (.02, .10, .12), (1.555, y, .90), FORE, .004, "lens_amber" if kind == "indicator" else "lens_white", both=True, function="left" if kind == "indicator" else "")
    b.pair([rbox("MIRROR", "black", (.10, .20, .60), (1.10, 1.46, 2.35), .02), rbox("MIRROR ARM", "black", (.03, .14, .03), (1.10, 1.30, 2.5), .005)])
    b.pair([rbox("DOOR", "body", (1.1, .02, 1.7), (.50, 1.255, 2.1), 0)])
    for p in b.out:                                                      # the doors move, and the mirrors with them
        if p.name.startswith(("DOOR", "MIRROR")):
            p.node = "door_fl" if p.V[:, 1].mean() > 0 else "door_fr"
    m = b.done()
    m.doors = {"door_fl": Door((1.06, 1.24, 0), "z", -62), "door_fr": Door((1.06, -1.24, 0), "z", 62)}
    return m


SEAM = Seam(back=-.62, roof=3.66, front=1.56, width=2.5, frame=1.02, mounts={"roof_rear": Mount((0, 0, 3.66), half=1.0, deep=.4), "bumper": Mount((1.55, 0, .80), FORE, 1.05, .30)})
SLOTS = (
    Slot("bumper", (1.55, 0, .80), ((-1.25, -.30), (1.25, -.30), (1.25, .30), (-1.25, .30)), drawn=("BUMPER", "NUMBER PLATE@front"), on="frame", room=(.35, .20), tags=("truck",)),
    Slot("headlamps", (1.55, .90, .90), ((-.26, -.08), (.26, -.08), (.26, .08), (-.26, .08)), drawn=("HEAD LAMP",), pair=True, on="frame", inside="bumper", form="note_slot", tags=("truck",)),
    Slot("mirrors", (1.10, 1.26, 2.35), ((-.05, -.40), (.45, -.40), (.45, .40), (-.05, .40)), look="side", drawn=("MIRROR",), pair=True, on="door_fl", open=False, room=(.10, .40), tags=("truck",)),
)
MODULE = Cab("note_cab", "Cab of the note", make, asks=("doors",), seam=lambda v: SEAM, slots=SLOTS, hinges={"door_fl": Door((1.06, 1.24, 0), "z", -62)}, close=False)
```

| `Slot(…)` | |
| --- | --- |
| `id`, `at`, `outline` | the slot; its zero on the surface, in the type's coordinates; its corners from that zero as seen from outside: (y, z) at the front and rear, (x, z) at a side |
| `look` | `front` · `side` (the left one) · `rear`: which way is out |
| `drawn` | the type's own parts there: names begin so, the longest name wins (`"HEAD LAMP"` takes `HEAD LAMP COVER` too). `@front` / `@rear`: only those before / behind the front axle; `@side`: only those beside the middle. `()` = nothing stands there (a van without a side step): its first choice is called "None". **A lamp's glass, bowl and source lie in one slot** |
| `pair` | the same on the right: you describe and draw the left one. `"right"` = only on the right, still described as if on the left (the sliding door's rail) |
| `also` | `(Also(at),)`: the same part stands there once more (the rear wheel arches). `Also(at, pair, on)` when those differ |
| `on` | what it moves with, below |
| `open` | True: a hole or a groove is behind it, a part must cover the outline. False: closed bodywork, a part may be smaller |
| `room` | metres a part may reach behind the surface and out of it. **Rooms of two slots never overlap**, so two parts never stand in one place |
| `bow`, `lean` | the surface: metres out by the way across, and by the way up (a round nose is `bow=((-1.2, -.3), (0, 0), (1.2, -.3))`) |
| `corner` | `(from, to)` (0903c): metres behind its zero where the vehicle's side begins. A part that goes round the corner (a bumper, a lamp that wraps round) is not held against `outline` and `room` there, only against `to` |
| `must` | lamps and reflectors every part there has to bring, `("tail", "stop", …)` (0903c); a part without one is a fault of `check_part` |
| `form` | the name of its opening, for lamps made for one opening only |
| `inside` | cut into which slot: `"bumper"`, `"hatch"`, or `"arches"` for a marker lamp in the edge |
| `tags` | what parts ask for with `fits`: `truck` / `van`, `old` / `now` / `new`, `site`, `round_nose` … Add your own when a part needs it |
| `standard` | a part of the shelf stands there from the start; then the type does not draw that place (`drawn=()`) |
| `bare` | may be left away: the page also offers "None" (a visor, deflectors). Never lamps |
| `only` | `{"form": ("closed", "crew")}`: a chassis cab has no rear bumper |
| `sized` | `sized(v)` → `{"at": …}`: what differs with the type's size, a van's rear with its length |

**Measure, do not guess:** `slots.measured(parts, look)` gives `at`, `outline`, `bow`, `lean` of parts you have drawn; `slots.surface(parts, look, from, to)` the same of closed bodywork (give it the type without what stands there). `corners`, `about`, `arch` write an outline. Ready to copy: `SLOTS` in `cabs_first/site.py` and `vans_first/large.py`. **Is it right?** `slots.check_type(type, v, parts)` says every fault in a sentence: names that draw nothing, slots that reach into each other, a slot that does not lie on the bodywork, a lamp in two slots, a hinge that is not where the drawing has it. `tests/test_slots.py` runs it for every type on the shelf, and `check_part` for every part in every slot it is offered in. You add no test.

## A part

```python
# cab_parts/note_bumper.py
from ..kit import circle, rbox
from ..slots import Opening, Part, panel
from ..truck_frame import Field, Mount, Option

EYE = tuple(tuple(p) for p in circle(0, 0, .19, 16).round(4).tolist())


def make(v):
    from ..chassis._kit import Bench
    b = Bench(v)
    b.add(panel(v, "front", "BUMPER", v.colour, thick=.06), rbox("NUMBER PLATE", "plate_white", (.01, .52, .11), (.012, 0, -.14), 0))
    b.add(panel(v, "front", "BUMPER TUBE", "steel", ((-1.0, -.29), (1.0, -.29), (1.0, -.22), (-1.0, -.22)), (), out=.08, thick=.06))
    return b.done()


MODULE = Part("note_bumper", "Steel bumper", make, slot="bumper", asks=("outline", "bow", "lean", "holes"), wide=(2.2, 2.6), high=(.45, .9),
              fields=(Field("colour", "Colour", (Option("steel", "Steel"), Option("body", "As the cab"), Option("black", "Black"))),),
              openings={"headlamps": Opening((0, .88, .06), EYE, fill="note_round", form="round_38"), "foglamps": None},
              mounts=lambda v: {"bumper": Mount((.08, 0, -.05), (1.0, 0.0, 0.0), 1.0, .32)}, ahead=lambda v: .08, mass=.06, gives=("towing_eye",), weight=2)
```

```python
# cab_parts/note_round.py
from ..slots import Part, panel


def make(v):
    from ..chassis._kit import Bench
    b = Bench(v)
    b.add(panel(v, "front", "HEAD LAMP PLATE", "black", out=-.01, thick=.03))
    for name, kind, y, z, mat in (("dipped.L", "dipped", 0, .06, "lens_white"), ("main.L", "main", 0, -.07, "lens_white"), ("position.L", "front_position", -.10, 0, "lens_white"), ("turn_front.L", "indicator", .115, 0, "lens_amber")):
        b.lamp("HEAD LAMP", name, kind, (.02, .09, .09), (.01, y, z), (1, 0, 0), .004, mat, function="left" if kind == "indicator" else "")
    return b.done()


MODULE = Part("note_round", "Round lamps", make, slot="headlamps", asks=("outline", "bow", "lean"), forms=("round_38",), weight=2)
```

```python
# cab_parts/note_camera.py
from ..kit import rbox
from ..slots import Part


def make(v):
    from ..chassis._kit import Bench
    b = Bench(v)
    b.add(rbox("CAMERA ARM", "gloss", (.09, .30, .05), (.02, .16, .25), .015), rbox("CAMERA", "gloss", (.12, .07, .08), (.02, .31, .24), .02))
    return b.done()


MODULE = Part("note_camera", "Cameras instead of mirrors", make, slot="mirrors", fits=("truck",), weight=1, ages=("new", "now"))
```

A part draws from the slot's zero: x forward, y left, z up. **Of a pair it draws the left one, with the lamp names of the left** (`dipped.L`, `function="left"`); the right one is turned over for you.

| `Part(…)` beside what every module has | |
| --- | --- |
| `slot` | its place |
| `fits` | tags the slot must have, all of them. **Ask for a tag and a size, not for a type's name.** What does not fit is not in the list |
| `wide`, `high` | the outlines it can be made to, metres |
| `forms` | lamps: the openings they are made for. `()` = drawn to any outline they are given |
| `openings` | its own openings for other slots, below |
| `mounts` | where other things go on it, below |
| `takes` | what it takes beside its slot: a slot (`"intake"`: a one-piece front), a mount (`"roof_rear"`), a place at a van's rear (`"step"`, `"tow"`, `"low"`, `"lamps"`). Taking a slot does not take what is cut into it: name those too. **Taking `headlamps`, `taillamps` or a rear bumper: draw their lamps and say `gives=("headlamps",)`**, else it is refused |
| `ahead` | metres the vehicle gets longer with it, at the front or at the rear. The legal length counts it |
| `beside`, `above` | metres it stands out at each side; its top above the slot's zero when that may be the vehicle's highest point |
| `couplings` | `{"ball": (x, y, z)}` from its zero |
| `mass` | tonnes **more** than the standard, where it matters |
| `gives`, `needs`, `weight` | as for every module. `weight` = how often it is seen; "Standard" has 10; 0 = never at random |
| `ages` | at random only on a type whose slot has one of these tags. By hand it can always be chosen |

**`asks`** may name the slot's facts: `outline` · `slot_wide` · `slot_high` · `bow` · `lean` · `holes` (the openings that must stay open in it), and the vehicle's: trucks `tyre_r`, `cab_size`, `bonnet`, `doors`, `springs` …, vans `form`, `side_door`, `rear_doors`, `power` … (`FACTS`). Ask for little: every different answer is one more mesh. A lamp that does not ask for `outline` is one shape on all types.

**`panel(v, look, name, material, …)`** = a plate cut to the outline that follows the round nose and leaves `holes` open; `on_surface` = points on that surface. A nice part cuts and presses more; the outline, the surface and the holes stay the same.

**Own choices** (`fields`) are on the page as `bumper_colour`, in the same group, like every other choice. The page needs nothing new.

## Openings: a bumper and its lamps

1. The opening belongs to what it is cut into: `headlamps` has `inside="bumper"` (or `"hatch"`).
2. **A bumper that says nothing about a slot keeps the type's opening there:** same place, same outline. It gets it in `v.holes` and leaves it free. The type's own lamps stay, and so does another lamp that was chosen.
3. **A bumper with another opening says it: `Opening(at, outline, fill, form)`** and always brings its own lamps, `fill` = the id of a part. "Standard" then means that part. The type's own lamps do not fit there any more and are not drawn.
4. **A closed opening: `None`.** Nothing stands there. Headlamps and rear lamps can never be closed (UN R48): such a part is refused, with a sentence.
5. **Refused, each with one sentence:** lamps whose `forms` do not have the opening's `form` ("Round lamps: made for another shape of opening than the one in this bumper"), lamps for a closed opening ("… has no opening for fog lamps"), an outline larger or smaller than `wide` / `high`, two parts in one place through `takes`, a thing on a mount that is taken or gone. On the page such a choice is grey and shows the sentence. When the bumper is chosen last, the lamps give way: back to "Standard", and that is said.

## What it moves with

| `on=` | |
| --- | --- |
| `"cab"` | tilts and springs with the cab when the type has a hinge `"cab"` in `hinges`; else it just stands there |
| `"frame"` | stays on the frame: what 0883b draws with `fixed=True` (bumper, steps) |
| `"door_fl"`, `"door_side"`, `"door_rl"` … | opens with that door: mirrors, handles, door strips. Say the hinge in `hinges`, the same `kit.Door` as in the drawing; the right door follows from the left one |

A door that stands on the tilting cab: `Door(…, on="cab")`. Paint, dirt, lamps by state, picking as one thing: all as for every shape. The name `body` as a material = the vehicle's colour.

## Mounts can move

What 0883f and 0887f put on a cab asks for a **mount**, never for a number: `Thing(mount="bumper")`. A part may give the mount another place (`mounts=lambda v: {"bumper": Mount(…)}`, from its own zero), add one, or take it away with `None`. So the bull bar stands on the steel bumper where that has its brackets. The number plate at the front belongs to the bumper: **every bumper draws one.**

## What must be true of a part (tested)

- It covers an open slot's outline, but for `holes`; it stays within the outline and `room`; it says with `ahead` and `beside` how far it stands out.
- It keeps its triangles; its materials are in `looks.KEYS`; headlamps bring dipped, main, position and indicator, rear lamps tail, stop, indicator and reversing, a rear bumper its reflectors and the rear fog lamp.
- Nothing of a real maker: no badge, name, grille pattern or lamp signature.

## What it costs (measured on the 4-core web machine, 0903a)

| 50 vehicles in a scene | shapes of cab and parts | time | meshes |
| --- | --- | --- | --- |
| site truck, all alike | 1 | 9 s | 4.2 MB |
| site truck, 49 different sets of parts | 26 | 11 s | 7.6 MB |
| large van, all alike | 1 | 12 s | 3.7 MB |
| large van, 50 different sets | 27 | 13 s | 6.6 MB |

Most of the time is the first one: the type is drawn once. The plain parts only proved the way: the van's stand in the tests now (`tests/plain_van_parts.py`, 0903c), the cabs' (`cab_parts/_plain.py`) go with 0903b.

**Look at a van's part quickly (0903c):** `~/venv/bin/python tools/van_parts_sheet.py --out <folder> "a: bumper=bumper_step @ nose" "b: headlamps=lamps_strip @ face dusk"` keeps the van's own drawing, so a picture takes seconds. The large van's parts are the examples to copy: `van_parts/_large.py` (`On` = one slot of it: its sheet, its line, a point on it, thinning that always ends).
