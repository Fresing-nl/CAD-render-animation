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
| `kind`, `made` | the kind, and the version of its shape the vehicle was made with |
| the kind's fields | `V.get(kind).fields`: van `doors` `load` `extra`; truck `body` `cab` `extra` `doors` |
| `paint` | `{"scheme", "c1", "c2", "c3", "kit"}`; schemes `core.vehicles.paint.SCHEMES`; colours "RAL 5010" or "#1A2B3C" |
| `dirt` | 0 … 1 |
| `state` | one of 0836a's `core.lamps.STATES` |
| `plate` | up to nine signs: A B D E F G H K L M N P R S T U V X Y Z, 0 – 9, "-" |
| `seed` | the number it was drawn from |
| `trailer` | a trailer's own text (its kind has `hitch`) |

- **Only what fits is offered:** `V.options(sp, "body")`; why not: `V.why_not(sp, "extra", "tail_lift")` → a sentence. `V.change` keeps
  what was chosen last and lets the others give way. `V.problems(sp)` → sentences, `[]` = all right.
- **Rules for all kinds** (`spec.RULES`) already know `body` box / curtain / reefer / tank / mixer / tractor / tipper / hook_lift, `extra` tail_lift,
  `crane` behind_cab / rear, `cab` sleeper / high. **Use these ids** and the rules hold by themselves.
- **Legal sizes** (`spec.LEGAL`, Directive 96/53/EC Annex I, read on 23 Dec 2026): 12.00 m · with semi-trailer 16.50 · truck and
  trailer 18.75 · 2.55 wide, refrigerated 2.60 · 4.00 high · king pin to the trailer's rear 12.00. Counted from the kinds' `size`.
- A word this app does not know stays in the text.

## 3. Random

`V.random_spec(seed, hold)`: the same number gives the same vehicle. `hold` = `{"group": "truck"}`, `{"kind": "van", "scheme": "white"}`,
`{"colours": ["RAL 5010", "RAL 3020", "RAL 9016"]}`, `{"cab": ("day", "sleeper")}`, `{"dirt": 0.1}`, `{"state": "DRIVING"}`. Holding one choice leaves the
others as they were. How often: each option's `weight`, `paint.ROAD` (white vans 57 % in a British count of 2012; the rest is an estimate, not a count).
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

## 6. A new kind

A file in `core/vehicles/` with a line `KINDS = (Kind(...),)`; it is found by itself. No list to edit.

```python
def make(sp, level="near", split=False) -> Model:      # level "near" or "light"; split = doors closed, parts that move named
    ...
KINDS = (Kind("skip_truck", "Skip truck", "truck", (Field("doors", "Doors", (Option("closed", "Closed"), Option("driver", "Driver's door open", 0))),),
              size, make, weight=0.3, waist=lambda sp: 1.3, zones=lambda sp: True, couplings=lambda sp: {"drawbar": (-6.4, 0, .9)}),)
```

- `size(sp)` → `Size(rear, front, width, height, conditioned)` without mirrors, a beacon counted. A test compares it with the shape.
- `Option.weight` 0 = never at random. The first option is the default. `Field(..., shape=False)`: a choice that changes no mesh.
- A trailer: group "trailer" and `hitch(sp)` → `("fifth_wheel" | "drawbar" | "ball", (x, y, z))`.
- `Model`: `parts`, `skin`, `lamps`, `axles` (`Axle`; `wheels={"L": "wheel_fl", "R": "wheel_fr"}`), `doors` (`Door(pivot, "z", degrees)`; a front-hinged left
  door opens with a **negative** angle), `boxes` (the far shape's blocks behind the cab), `logo`, `steer`.
- **`Part`:** `mat` = a key of `looks.py` ("body" = the paint), `node` = the part that moves, `lamp` = `"<lamp>:<role>"` (0836a), `zone` 0 cab, 1 body, 2 rear that gets hatched.
- Tools: `kit.Skin` (a rounded body from a coarse cage; `cut` lays a window, a door, a lamp into it with rolled edges), `parts.py` (lamps, mirrors, seats,
  plates, linings, wipers), `wheels.py` (tyres, rims, mudguards). `trucks.py` is the example with the most: one cab stretched into four.
- **Stay within the triangles:** `kit.within` thins what is over; look at the result when it had to take away more than a third.
- **Improve a kind later = raise its `version`.** Vehicles that stand somewhere keep their shape until the user changes them.
- Changed the kit so that every shape looks different: raise `bake.CODE`.
- A lamp in a rounded nose: nothing to do, `bake` works out how far the shared headlight must stand clear (`Lamp.ahead`).

**The house rules (0836):** sizes from a real one within 2 % or 30 mm, our own design; no badge, name, grille pattern or lamp signature of a make; no
reference picture or drawing in the repository.

## 7. Not in it yet

Buttons, tour stop, PC-check line and guide (0836g), the 3D page (0836h: until then "2 vehicles" stands under what is left out).
