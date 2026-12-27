# Vehicles made in code – how to use and add them (task 0836b)

For 0836c – f (more kinds), 0836g / h (the page, tour, 3D page), 0846 / 0847 (driving), 0628 and later tasks that put many on a road.
Files: `core/vehicles/` (no Blender) and `blender/vehicles.py`.

## 1. In short

```python
from ..core import vehicles as V
from . import vehicles, lamps

sp = V.new("truck", body="box", cab="day", paint={"scheme": "cab", "c1": "RAL 3020", "c2": "RAL 9010"}, dirt=0.4)
ob = vehicles.add(scene, sp, at=(12, 3, 0), heading=0.5)        # the front axle's middle, on the ground; radians from +X
vehicles.change(scene, ob, doors="driver")                      # what no longer fits beside it gives way
vehicles.set_state(ob, "BRAKING")                               # 0836a's lamps
vehicles.remove(scene, ob)
```

Vehicle coordinates: **x forward, y left, z up, metres; the front axle at x = 0, the road at z = 0.** One vehicle is one object
(plus the lamps' glow and lights and a logo as children). Many at once: `add(..., lights=False)`, then one `lamps.refresh(scene)`.

## 2. The text of choices

`vehicles.spec(ob)` reads it, `V.write(sp)` / `V.read(text)` turn it to and from the short JSON kept in `ob["fr_vehicle"]`.

| Word | What |
| --- | --- |
| `kind` | van, truck … |
| `design`, `made` | which look of that kind (section 6), and the version of its shape the vehicle was made with |
| the kind's fields | `V.get(kind).fields`: van `doors` `load` `extra`; truck `body` `cab` `extra` `doors` |
| `paint` | `{"scheme", "c1", "c2", "c3", "kit"}`; schemes `core.vehicles.paint.SCHEMES`; colours "RAL 5010" or "#1A2B3C"; colours per part, finish, wear, names: `tasks/0883/PAINT-API.md` |
| `dirt` | 0 … 1 |
| `state` | one of 0836a's `core.lamps.STATES` |
| `plate` | up to nine signs: A B D E F G H K L M N P R S T U V X Y Z, 0 – 9, "-" |
| `seed` | the number it was drawn from |
| `trailer` | a trailer's own text (its kind has `hitch`) |

- **Only what fits is offered:** `V.options(sp, "body")`; why not: `V.why_not(sp, "extra", "tail_lift")` → a sentence. `V.change` keeps
  what was chosen last and lets the others give way. `V.problems(sp)` → sentences, `[]` = all right.
- **Design first:** a page shows `V.kinds(group, offered=True)`, then a picture of every `V.designs_of(kind)` (the most common first; `.title`, `.colour` = one that suits
  it), then the choices. `V.change(sp, design=…)` (and `vehicles.change(scene, ob, design=…)`) keeps what the new design is made with too and lets the rest give way.
  `V.options(sp, "design")` = only the designs that fit the other choices as they are.
- **The van and the truck of 0836b are drafts:** `van_draft`, `truck_draft`, never shown, never at random. Until 0836c1 / e1 bring designs, `V.new("van")` gives the draft
  and `V.random_spec(1)` says "No vehicle fits what is held". **A test names its design:** `V.new("van", design="van_draft")`.
- **Rules for all kinds** (`spec.RULES`) already know `body` box / curtain / reefer / tank / mixer / tractor / tipper / hook_lift, `extra` tail_lift,
  `crane` behind_cab / rear, `cab` sleeper / high. **Use these ids** and the rules hold by themselves.
- **Legal sizes** (`spec.LEGAL`, Directive 96/53/EC Annex I, read on 23 Dec 2026): 12.00 m · with semi-trailer 16.50 · truck and
  trailer 18.75 · 2.55 wide, refrigerated 2.60 · 4.00 high · king pin to the trailer's rear 12.00. Counted from the kinds' `size`.
- A word this app does not know stays in the text.

## 3. Random

`V.random_spec(seed, hold)`: the same number gives the same vehicle. `hold` = `{"group": "truck"}`, `{"kind": "van", "scheme": "white"}`,
`{"colours": ["RAL 5010", "RAL 3020", "RAL 9016"]}`, `{"cab": ("day", "sleeper")}`, `{"dirt": 0.1}`, `{"state": "DRIVING"}`. One design, several, or how
often each: `{"design": "truck_a"}`, `{"design": ("truck_a", "truck_b")}`, `{"design": {"truck_a": 3, "truck_b": 1}}` (such numbers work for `kind` and the fields too).
Only designs on offer are drawn, unless one is held by its id. Holding one choice leaves the others as they were. How often: the kind's, the design's and each option's `weight`, `paint.ROAD` (white vans 57 % in a British count of 2012; the rest is an estimate, not a count).
Doors open and the company scheme never come at random; hold them.

**The invented plate:** nine signs `K4R-7T2-X`, letters and digits strictly in turn, a plain blue strip without a country's letters. Checked against
<https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Europe> (23 Dec 2026; partly read): none of the ordinary series described there has
that form. Not found there: the forms of Germany, Austria, Switzerland, Turkey and some small countries. Belgium allows freely chosen plates.

## 4. Many of them

- Equal choices share one set of meshes: near ≤ 60,000, light ≤ 6,000, far ≤ 300 triangles. Paint, dirt, plate and lamps are numbers on the vehicle,
  so colours do not cost a new mesh. `vehicles.set_level(ob, "AUTO" | "NEAR" | "LIGHT" | "FAR")`; Auto: near to 25 m, light to 120 m from a 35 mm camera.
- **From points** (a car park, a road): one `add`ed vehicle as the instance, and the numbers as point attributes –
  `vehicles.numbers(sp)` gives them (`fr_v_a` … `fr_v_r`, `fr_v_t1` – `t3`, vectors), plus 0836a's `fr_lamp_…`. The materials ask the point first, then the vehicle.
- A ray (`scene.ray_cast`) meets the shared shape: `vehicles.of_hit(scene, hit_object, hit_matrix)` → the vehicle. `vehicles.of(child)` for a child.
- A shape is made in 4 – 8 s, once: it is kept in the import cache's folder (`vehicles/`), then read in under 0.1 s.

## 5. Driving

`ob = vehicles.add(scene, sp, parts=True)`: an empty with the parts `body`, `wheel_fl` …, `door_fl` …, `steer`, each about its own axle or hinge.
`vehicle_rig.set_up(scene, ob, vehicles.rig(ob))` makes it ready to drive (`tasks/0847/RIG-API.md`), with its fifth wheel or drawbar coupling.
`vehicles.meta_of(...)["doors"]` = each door's hinge, "z" and its angle, or "slide" and its way.

## 6. A new design, a new kind

**Design** = the whole look of one vehicle: proportions, face, roof line, windows, lamps, wheels, details. Cab, body, paint, doors and dirt are choices *within* it.

### A design: one file in `core/vehicles/designs/`

`designs/truck_long_round.py`; it is found by itself, no list to edit, so many tasks can add designs side by side.

```python
from ..kit import *            # Skin, Model, Part, Axle, Door, tube, rbox …
from ..parts import *          # lamps, mirrors, seats, plates, wipers
from ..spec import Design, Rule, Size
from .. import wheels

def make(sp, level="near", split=False) -> Model:      # level "near" or "light"; split = doors closed, parts that move named
    ...
DESIGN = Design("truck_long_round", "Long distance, rounded nose", "truck",
                lambda sp: Size(-4.8, 1.4, 2.55, 3.9), make, weight=2.0, colour="RAL 5010",
                only={"cab": ("sleeper", "high")}, waist=lambda sp: 1.3,
                couplings=lambda sp: {"fifth_wheel": (-3.25, 0, 1.2)})
```

- **The file's name is the id and never changes:** saved projects name it. The title may.
- `only` = the kind's choices this design is made with; the first one is what a new one has. A field that is not named: all of them.
- `rules` = what does not go together in this design alone. `zones`, `waist`, `couplings`, `hitch`: only when it differs from the kind.
- `offered=False` = a draft or one that is no longer wanted: never shown, never at random, still made when asked for by id. **Never delete a design that was in a release.**
- **Better shape later = raise the design's `version`.** Vehicles that stand somewhere keep their shape until the user changes them.
- `size(sp)` → `Size(rear, front, width, height, conditioned)` without mirrors, a beacon counted. `tests/test_vehicles_core.py` `test_a_shape` compares it with
  the shape, with the triangles, lamps and doors: add your set-ups to its list (`SETUPS`, with `"design"`).
- `Model`: `parts`, `skin`, `lamps`, `axles` (`Axle`; `wheels={"L": "wheel_fl", "R": "wheel_fr"}`), `doors` (`Door(pivot, "z", degrees)`; a front-hinged left
  door opens with a **negative** angle), `boxes` (the far shape's blocks behind the cab), `logo`, `steer`.
- **`Part`:** `mat` = a name of the files in `looks/` ("body" = the paint), `node` = the part that moves, `lamp` = `"<lamp>:<role>"` (0836a), `zone` 0 cab, 1 body, 2 rear that gets hatched.
- Tools: `kit.Skin` (a rounded body from a coarse cage; `cut` lays a window, a door, a lamp into it with rolled edges), `parts.py` (lamps, mirrors, seats,
  plates, linings, wipers), `wheels.py` (tyres, rims, mudguards). `designs/truck_draft.py` is the example with the most: one cab stretched into four.
  What several designs share goes into a file of its own beside the kind (`trucks.py`), not into another design.
- **Stay within the triangles:** `kit.within` thins what is over; look at the result when it had to take away more than a third.
- Changed the kit so that every shape looks different: raise `bake.CODE`.
- A lamp in a rounded nose: nothing to do, `bake` works out how far the shared headlight must stand clear (`Lamp.ahead`).

### The choice sheet (round 1)

```
~/venv/bin/python tools/vehicle_sheet.py truck --task 0836c1 --out tasks/0836_page/c1 --with body=tractor
```

Every design on offer from three cameras (front corner at eye height, side, rear corner), the same light, in mid-grey and in its own `colour`, with a page:
numbers, a tick and a line for remarks per design, a Copy bar. `--designs a,b` = only these (drafts too), `--width 480 --samples 8` = a quick look, `--page-only` = the
texts again. The cameras stand as far off as the largest design needs, so a small one looks small.

### A kind: a file in `core/vehicles/` with a line `KINDS =`

```python
KINDS = (Kind("skip_truck", "Skip truck", "truck", (Field("doors", "Doors", (Option("closed", "Closed"), Option("driver", "Driver's door open", 0))),),
              weight=0.3, zones=lambda sp: True, couplings=lambda sp: {"drawbar": (-6.4, 0, .9)}),)
```

- The choices all its designs share, their rules, how often the type is seen. It needs at least one design. The word `design` is there by itself: not a field.
- `Option.weight` 0 = never at random. The first option is the default. `Field(..., shape=False)`: a choice that changes no mesh.
- A trailer: group "trailer" and `hitch(sp)` → `("fifth_wheel" | "drawbar" | "ball", (x, y, z))`, of the kind or of each design. `V.trailers(sp)` = the designs that fit a truck.

**The house rules (0836):** sizes from a real one within 2 % or 30 mm, our own design; no badge, name, grille pattern or lamp signature of a make; no
reference picture or drawing in the repository.

## 7. Nothing to change in a shared file – and what a branch not on `main` yet has to move (task 0915)

Everything a new vehicle brings is **a file of your own, found by its name**. When your merge of `main` conflicts in one of these places, take `main`'s side and move your lines:

1. **A look** (you added to `looks.py`): `LOOKS = {"slate": (colour, roughness, metal, coat, dirt)}` in `core/vehicles/looks/<what>.py`; grain (`ROUGH`), own colour (`OWN_COLOUR`), `UNDER` go into the same file as `GRAIN`, `OWN`, `UNDER`.
2. **A name that is there already** ("sand"): use that look; two files with different numbers for one name are refused, with both names. No `KEYS`, no order to keep.
3. **A fact a module asks for** (you added to `FACTS` in `<family>_frame.py`, to `facts()` and to the test's list): `FACTS = {"floor": Fact("what it is", lambda lay: lay.floor_at, 0.18)}` in a file in one of the family's folders, often the module's own (`from ..modular import Fact`; `bodies/facts.py`). The third value is what the tests draw with.
4. **A family** (you added an import, `SHELF.load()` and a loop to `__init__.py`): nothing any more. `<family>_frame.py` with `SHELF = Shelf(…)` and `designs()` is found. Its line in the package's docstring goes: say it in the first lines of your frame.
5. **A new group** ("Boats", you added to `spec.GROUPS`): `GROUP = {"boat": "Boats"}` beside `KINDS`.
6. **Kinds of pieces** (lists in `assembly.py`, `bake.py`): a kind whose name begins with "wheel" is a wheel; its limits stand in your family's `BUDGET` and `FAR`.
7. **Wheels that throw up no dirt** (a line in `blender/vehicles.py`): `sprays = False` in your `Frame`.
8. **Numbers:** a look's numbers changed → no `VERSION`; a module drawn better → its own `version`; only new nodes in `blender/vehicles.py` or `vehicle_paint.py` raise `VERSION`, only a change to every shape raises `bake.CODE` (take the higher one + 1).
9. **`trailer_bodies.py` is `trailer_walls.py`** (0884a; a folder has the old name), `chassis/base.py` and `bodies/plain.py` are gone (0883e, 0883g / h: the real ones), `Layout.standing` of a truck is `at_work`.
10. **Names of moving parts:** a module that is there more than once gets `Piece.prefix` ("axle2." + "beam") or `Piece.tag` ("leaf_a" + "_2"); `modular.hung` turns its hinges when it is mirrored.

## 8. Not in it yet

Buttons, tour stop, PC-check line and guide (0836g), the 3D page (0836h: until then "2 vehicles" stands under what is left out).
