# Things for gardens (and yards) – how to ask for one (task 1015c)

For 1015e (places them), 1015d (draws the yard's things the same way), 1020d. Written before the code; names here are fixed, the table of
things at the end is written by `python3 tools/garden_things_table.py`. All lengths in metres, all angles in degrees.

## In one line

A thing is a small plain dict – what, how large, which make, colour, wear, number – and stands at `(x, y, z)` with a heading. The core
says its outline, height, door and what must stay free; Blender draws it, near or far, from one shape however often it is used.

```python
from fresing_render.core import garden_things as G
a = G.ask("shed", size=(3.0, 2.4), wall="wood", roof="gable", door="open", colour="green", wear=0.4, number=17)
i = G.info(a)            # i.outline [(x, y) …] · i.height · i.box (lo, hi) · i.free [outline …] · i.door (x, y, width) or None · i.at_wall · i.on
```

| Word | Is |
| --- | --- |
| `thing` | an id of `G.things()`; an unknown one raises `KeyError`, `G.nearest(name)` gives the id closest to a word |
| `size` | (width x, depth y) or (…, height); left out = the usual size. `G.things()[id].least` / `.most` say how far it goes; more is cut to it. Things with fixed sizes ignore it |
| its own choices | `G.things()[id].choices` = {word: (allowed values …)}, the first is the usual one. A wrong value raises `ValueError` |
| `colour` | a word of `G.COLOURS`, `"#rrggbb"`, or `""` = one of the thing's usual colours, by `number` |
| `wear` | 0 … 1: 0 brand new, 0.3 looked after, 0.6 left outside for years, 1 forgotten |
| `number` | any whole number: which of its few forms, colour, tone and stains it has. Same ask, same thing, for ever |

`ask` gives a dict of plain numbers and texts: keep it in JSON as it is. Two asks that differ only in colour, wear or number mostly share one
shape (`G.shape_key`), so vary those freely; every new size or choice is a new shape, so take sizes from steps of 0.1 (buildings 0.2).

## Where it stands

- **Its frame:** the origin on the ground in the middle of its footprint, **front to −y, back to +y**, z up. Turn it by `heading` about z.
- **`at_wall`:** `"back"` its back (+y) must stand against a wall or fence · `"may"` it likes to · `"hang"` it hangs on one, the wall's face
  is the plane y = `i.back` · `"lean"` it leans and falls over without one · `"free"` stands free on all sides.
- **`on`:** `"hard"` paving or a slab · `"grass"` · `"any"` · `"soil"` a bed.
- **`outline`** is what it covers on the ground, corner by corner, anticlockwise. **`free`** are outlines beside it that must stay empty: a
  door's swing, the way of a swing, the seat side of a bench.
- A thing sinks nothing into the ground, so on a slope stand it at the lowest corner's height; `i.deep` says how far below z = 0 it is drawn (a pool
  in the ground, legs that hide a slope).

## In Blender

```python
from fresing_render.blender import garden_things as GT
ob = GT.add(scene, a, at=(4, 2, 0), heading=90)                    # one object: click, drag, turn, delete, Shift+D
ob = GT.add_many(scene, [(a, (4, 2, 0), 90), …], name="Gardens")   # one object for thousands; still asked by row
GT.take_out(scene, ob, row)                                        # that row becomes an object of its own
GT.change(ob, colour="red", wear=0.8) · GT.asked(ob) · GT.set_level(ob, "AUTO" | "NEAR" | "FAR" | "CLOSE")
```

Use `add_many` for a place, `add` for what the user puts there himself. Colour and wear are numbers on the thing (or on its row) that the
materials read through the instance: no mesh and no material is made for a new colour.

## Levels and their limits (triangles)

| | small (a ball, a pot) | middle (a bike, a table) | large (a shed, a garage) | seen |
| --- | --- | --- | --- | --- |
| Close-up | 40,000 | 120,000 | 250,000 | 0918's rule: made for a picture, taken out after it |
| Normal | 2,500 | 9,000 | 16,000 | from about 4 m |
| Far | 120 | 300 | 400 | smaller than about 30 points in the picture |

## To draw one (1015d: the same, in `core/yard_things/`)

One file a family; a line `THINGS = (…)` in it is found by itself. No list to edit, no Blender in it.

```python
from ..garden_things.base import Thing, Draw
def _bench(d: Draw, a):                    # a.w, a.d, a.h, a.wear, a["style"], a.rnd = a seeded random.Random
    d.box("wood", (a.w, .09, .035), at=(0, -.1, .43))     # wood's grain runs along the longest side by itself
    if d.close: d.bolt("steel", at=(…))                   # d.level: "close" | "near" | "far"; far: few plain faces
THINGS = (Thing("bench", "Garden bench", _bench, (1.5, .6, .85), least=(1.1, .5), most=(2.0, .7), choices={"style": ("slats", "stone")},
                at_wall="back", on="any", colours=("oak", "green")),)
```

Looks by word (`G.LOOKS`): `paint`-like ones take the thing's colour, the others have their own; a new look is one line there. A thing at wear 0 is
clean. **Worn or new is never in the shape** – except what only an old thing has (a board off), which is a choice of its own (`state`).
