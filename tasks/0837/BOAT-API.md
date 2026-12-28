# Boats and ships made in code – how to write and use them (task 0837c1)

**Since 0890a: start with `tasks/0890/SHIP-API.md`.** Boats and big ships are put together from modules there; sections 5 – 8 below (what a shape gives, tools, rules, the scene) hold for both. A design drawn whole (section 4) still works. The seven boats' field `load` is now `none boxes gear`, a crane is an entry of `cranes`.

For 0837c2 … (tugs, supply, cargo, barges, jack-ups), the page, tour and 3D page. The same words as `tasks/0836/VEHICLE-API.md`.
Files: `core/boats/` (no Blender), `blender/boats.py`, `tools/boat_sheet.py`. **State 24 Dec 2026: on the branch `claude/busy-thompson-jz88r7`**, not on
`main` yet; seven designs wait for the owner's picks. Parts marked *(round 2)* are agreed here and still to be built.

## 1. In short

```python
from ..core import boats as C
from . import boats

sp = C.new("ctv", design="ctv_axe_bows", load="container", paint={"scheme": "BLUE"})
root = boats.add(scene, sp, at=(12, 3, 0), heading=0.5)      # the middle of her length on the water; radians from +X
boats.remove(scene, root)
```

**Boat coordinates:** metres; x forward (0 = the middle of her length over all), y to port, z up; **z = 0 is the water she floats in at her usual weight.**
In the scene: one empty (her text in `root["fr_boat"]`), under it one object per moving part (`ob["fr_boat_part"]` = its name) and `body`.

## 2. No list two tasks both edit

| You add | One file of your own | Found by |
| --- | --- | --- |
| kinds and their choices | `core/boats/<family>.py` with `KINDS = (Kind(...),)` | the line `KINDS =` |
| a design | `core/boats/designs/<id>.py` with `DESIGN = Design("<id>", …)` | the line `DESIGN =`; file name = id |

**An id never changes** (saved projects name it): kind, design, field, option, moving part, lamp. A better shape = raise `Design.version`. A design that is not picked, or an
old one: `offered=False` (never shown, never at random, still made when asked for by id). Groups are there already: `wind small harbour cargo flat` (`spec.GROUPS`).
What several designs share goes into `fit.py` / `shared.py` only as a **new** function; never change one that is there (it changes finished boats). Shapes only your
family needs stay in your family's file.

## 3. A kind and its choices

```python
KINDS = (Kind("tug", "Harbour tug", "harbour", (Field("load", "On deck", (Option("clear", "Clear deck", 2), Option("crane", "A small crane", 1))),)),)
```

Ids in use – **use the same word for the same thing:** field `load`: `clear crane container both gear`. `Option.weight` = how often at random (0 = never). Not allowed as
a field: `kind design made paint dirt state name port seed`. `Rule` = two choices that do not go together, with the sentence that says why.

## 4. A design

```python
DESIGN = Design("ctv_axe_bows", "Axe bows, house amidships", "ctv", size, make, floats, weight=2, scheme="WHITE", about="One plain sentence.")
```

| Field | What |
| --- | --- |
| `size(sp)` | `Size(stern, bow, width, height, deep)`: x of her last and first point, breadth over fenders, highest point over the water, deepest under it |
| `make(sp, level)` | the shape, a `model.Model` (section 5); `level` = `near light far` |
| `floats(sp)` | a `core/vessel_kinds.Kind`: `replace(BY_KEY["CTV"], length=…, beam=…, lwl=…, draught=…, below=…, weight=…)`. **Weigh the hull you made** (section 6) |
| `only` | `{"load": ("clear", "gear")}`: the choices she is made with, the first = a new one's |
| `scheme` | a paint that suits her (`core/ship_setup.SCHEMES`) |

## 5. What `make` gives

`Model(parts, hull, lamps, moves, logo, deck)`

- `parts` = `core/vehicles/kit.Part` (name, material key, points, triangles, normals, node). Material keys: `core/boats/looks.py`. **Painted** by the scheme:
  `hull house deck funnel band crane gear mark tube` (the hull shader paints boot-top and under-water by height itself: no parts of your own); plain: `rubber alu steel
  chrome bronze rail yellow orange white box engine …`; glass: `glass clear`.
- `hull` = `(points, triangles)`: one closed body with keel and skegs, without propellers, rails and house.
- `moves` = `{node: Move(at, axis, how, lo, hi, on, free, title)}`: every part that moves is a node of its own; `on` = the node it rides on; `free` = goes round without
  end. **Names:** `prop_p prop_s prop_m · rudder_p … · jet_p … · engine_p engine_p_prop · radar radar2 · search · crane_slew crane_boom crane_jib · bow_door · door…`
  (`p` port, `s` starboard, `m` middle).
- `lamps` = `core/lamps.Lamp`, made with `fit.nav / flood / search` and `shared.lights`: masthead 225°, sides 112.5°, stern 135°, all-round (COLREG 21 – 23).
- `logo` = `[(point, normal, width, height)]`, `deck` = the free deck `(x0, x1, y0, y1, z)`.

**Levels:** at most **80,000** triangles near, **8,000** light, **400** far. Ask `fit.light()` and leave out what nobody sees from 60 m; the far one is made from
the light one by itself *(round 2)*.

## 6. The tools

| File | What |
| --- | --- |
| `hull.py` | `Line(pts, bulge, rows)` = a long line from the transom to the stem [(x, half breadth, z)], keel first, deck edge last. `loft(lines, y0, inner)` → closed (V, T); `solid`, `prism`, `side_prism` = manifold solids to add and cut; `faces(solid, name, sort)` → painted parts |
| `shared.py` | `catamaran(lines, y0, inner, cross)`, `inside(lines, t, z)` = what a bulwark leaves open, `hull_parts`, `names` (name on bow and stern, port, draught figures), `lights`, `props` (propeller, shaft, rudder, nozzle), `side_y(lines)(x, z)` |
| `cabin.py` | `Cabin([Ring(z, outline), …])` with `.window .row .door .parts()`: walls with real openings, doors that turn |
| `fit.py` | rail, fender, bow_fender, tyre, bitts, tow_post, cleat, hatch, vent, louvre, raft, lifebuoy, ladder, anchor, winch, container, crane, radar, dome, whip, horn, propeller, nozzle, rudder, jet, outboard, seat, jockey, helm |

**Check a hull:** `w = core.hull_read.Hull(*model.hull).at(0)` → `w.weight` (t), `w.length`, `w.draught + w.below`, `w.middle` (the weight must sit over it),
`w.hollow` must be False. `floats` says the same weight within 10 %.
Look at her: `~/venv/bin/python tools/boat_sheet.py --out <folder> --kind <kind>` (put your kind in its `TYPES`): three cameras, afloat in one paint and grey out of the water.

## 7. Rules for every shape

- From real ones: a general arrangement for the proportions, the scale from one known size, checked on a second. **Several real ships mixed**, so nobody can name it. No name,
  badge or line's colours; no reference picture in the repository. **No cable-lay equipment**, in no form.
- Below the water too: keel, propellers, rudders or jets. A closed hull, watertight, no hole a camera can look through.
- Names, home ports: `core/ship_setup` (invented; `clean_name`). Her paint: its schemes, or `COMPANY`, or `OWN`.

## 8. In the scene

| Now | |
| --- | --- |
| `boats.add(scene, sp, at, heading, level, lights)` → her empty; `boats.remove(scene, root)`; `boats.spec(root)`; `boats.paint(root)` | |
| `boats.change(scene, root, **choices)` | keeps her place, her parts' values and what hangs on them |
| `boats.set_level(scene, root, "close / near / light / far")` | one mesh per shape and level, shared |
| *(round 2)* `boats.afloat(scene, root)` / `boats.sail(scene, root, …)` | hands her to 0840b (floats and moves in the sea) or 0839b (sails a line) with `floats(sp)` |

Paint and wear are object properties the shared materials read (`fr_ship_<key>`, `fr_ship_wear`): a new paint makes no new material and no new mesh.
