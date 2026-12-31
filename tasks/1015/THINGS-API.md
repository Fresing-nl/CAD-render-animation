# Things for gardens (and yards) – how to ask for one (task 1015c)

For 1015e (places them), 1015d (draws the yard's things the same way), 1020d. The names here are fixed; the table of
things at the end is written by `~/venv/bin/python tools/garden_things_table.py --write`. All lengths in metres, all angles in degrees.

For a yard use [yard_things](YARD-THINGS.md) for all calls, including info and drawing. The domestic reel is
`hose_reel` and the industrial one is `quay_hose_reel`. Their readers and mesh formats differ.

## Three shelves and the separate yard reader

`G.things()` finds all compatible entries. Use `G.things("garden_things")`,
`G.things("street_things")` or `G.things("land_things")` to check a single shelf.
Each family exports `THINGS`. Duplicate ids within these shelves raise an error.
[Street choices](../1028/a-THINGS.md) and [land choices](../1028/b-THINGS.md) use the
same `G.ask`, `G.info` and `G.draw` calls as gardens.

Select the reader before looking up the word. A yard's `bollard`, `cone`, `shelter`,
`site_hut` and `picnic_table` belong to `yard_things`. The street or country items of
the same spelling belong to `G`. A garden recipe's `lamp` means `garden_lamp`.

## Replacing one drawing in 1034

Keep the call `G.draw(ask, level)`. The seam for one drawing is the **`draw` callback of that
entry's `Thing`**. In `garden_things/base.py` the call is `t.draw(d, q)`, with a `Draw` and an
`Asked`. Put the replacement function in its own file, import it in the family and change just
that entry's callback. A file that supplies only a drawing exports no `THINGS`. Register the id
once. If several ids use one drawing, change only the entry being replaced.

Keep the id, choices and defaults, size limits and steps, number and forms, wear and colours.
Keep the same origin, axes, contact points, outline, space to leave free, door and wall side.
The caller still places and turns the result. Draw all three levels within the limits below.
Check `G.info(ask)`, the old and new bounds, and the same saved asks at each level.

The separate yard reader uses `yard_things.draw(ask, level)` and calls `t.draw(d, g)` in
`yard_things._drawn` with its own `Draw` and `Args`. Its mesh, materials and levels stay with
that reader. Never pass a yard request to the garden reader.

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
| Normal | 2,500 | 9,000 | 36,000 | from about 4 m |
| Far | 120 | 300 | 400 | smaller than about 30 points in the picture |

The large limit is for what is full of other things: a shed with its door open and a mower inside, a rack with bikes. Most large things need 2,000 – 15,000.

The yard's large Normal limit is 16,000 triangles.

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

- `outline`, `free`, `tall`, `fits`, `colours`, `at_wall`, `on`, `deep` may each be a function of the ask. `fits` puts sizes and choices that go together right.
- `d.laid(80)`: what is drawn in it falls over and comes to rest on the points it would really lie on (a bike in the grass).
- `d.other("bike", (x, y, z), rz=90, kind="town")`: another thing inside this one, in its own colour.
- `d.n(close, near, far)` picks a number by level; Far keeps the largest pieces that fit its limit, so draw the large ones as whole faces.
- **Look at one:** `~/venv/bin/python tasks/1015_page/c/sheet.py /tmp/a.jpg "shed:door='open'" bike --samples 12`; **count all:**
  `~/venv/bin/python tasks/1015_page/c/count.py [ids]` (triangles against the limits, height said against height drawn; a few seconds).

Looks by word (`G.LOOKS`): `paint`-like ones take the thing's colour, the others have their own; a new look is one line there. A thing at wear 0 is
clean. **Worn or new is never in the shape** – except what only an old thing has (a board off), which is a choice of its own (`state`).

## The things

↔ = its size can be asked for. Triangles are of the usual one. Bins: the usual colours of a country; towns differ, so `colour` may say another lid.

<!-- things: tools/garden_things_table.py -->
**bikes.py**

| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |
| --- | --- | --- | --- | --- | --- | --- |
| `bike` | 1.85 × 0.62 × 1.08 | `kind`: town, child, sport, cargo, electric, old; `pose`: lean, stand, lie | lean | any | 4,916 | 296 |
| `bike_rack` | 1.9 × 0.5 × 0.8 ↔ | `style`: rail, hoops; `bikes`: no, yes | may | hard | 984 | 318 |
| `bike_shelter` | 3.2 × 2 × 2.2 ↔ | `bikes`: yes, no | back | hard | 20,660 | 400 |

**buildings.py**

| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |
| --- | --- | --- | --- | --- | --- | --- |
| `shed` | 2.4 × 2 × 2.2 ↔ | `wall`: wood, metal, plastic, brick; `roof`: gable, mono, lean_to, flat; `door`: shut, open | may | any | 6,580 | 392 |
| `garage` | 3 × 6 × 2.45 ↔ | `cars`: 1, 2; `wall`: brick, concrete, sheet, wood; `roof`: flat, gable, mono; `door`: up_over, roller, sectional, swing; `state`: shut, open; `joined`: alone, left, right | may | hard | 2,008 | 224 |
| `carport` | 3.2 × 5.4 × 2.4 ↔ | `frame`: wood, steel; `store`: no, yes | may | hard | 1,400 | 276 |
| `greenhouse` | 2 × 2.6 × 2.15 ↔ | `frame`: alu, painted, wood; `door`: shut, open | free | soil | 10,842 | 308 |
| `summer_house` | 3 × 3 × 2.95 ↔ | `finish`: painted, wood; `door`: shut, open | free | any | 15,912 | 396 |
| `pergola` | 3.6 × 3 × 2.4 ↔ | `style`: beams, wall, louvre; `grown`: no, yes | may | any | 1,100 | 204 |
| `playhouse` | 1.6 × 1.4 × 2.1 ↔ | `floor`: ground, raised | free | grass | 6,628 | 400 |
| `chicken_run` | 3 × 1.4 × 1.35 ↔ | – | may | grass | 6,314 | 400 |
| `rabbit_hutch` | 1.3 × 0.65 × 1.05 ↔ | – | back | any | 2,854 | 254 |
| `log_store` | 2 × 0.7 × 1.8 ↔ | `filled`: full, half, few | back | any | 4,524 | 168 |

**children.py**

| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |
| --- | --- | --- | --- | --- | --- | --- |
| `trampoline` | 3.05 × 3.05 × 2.6 ↔ | `net`: yes, no; `ladder`: no, yes | free | grass | 4,416 | 296 |
| `swing` | 2.4 × 1.7 × 2.1 ↔ | `frame`: steel, wood; `seats`: one, two, three | free | grass | 296 | 122 |
| `slide` | 0.56 × 2.4 × 1.55 ↔ | – | free | grass | 1,940 | 192 |
| `sandpit` | 1.5 × 1.5 × 0.28 ↔ | `style`: frame, shell; `lid`: away, beside; `toys`: yes, no | free | grass | 1,558 | 156 |
| `paddling_pool` | 1.5 × 1.5 × 0.37 ↔ | `water`: yes, no | free | grass | 3,360 | 242 |
| `football_goal` | 1.8 × 0.9 × 1.2 ↔ | – | free | grass | 444 | 90 |
| `scooter` | 0.74 × 0.37 × 0.86 | `pose`: lie, stand; `wheels`: two, three | free | hard | 798 | 296 |
| `balance_bike` | 0.86 × 0.42 × 0.57 | `pose`: lie, stand | free | any | 1,310 | 300 |
| `tricycle` | 0.9 × 0.46 × 0.53 | – | free | hard | 1,634 | 300 |
| `pedal_car` | 1.06 × 0.54 × 0.55 | – | free | hard | 2,378 | 298 |
| `ball` | 0.22 × 0.22 × 0.22 | `kind`: football, beach, small, basket, rubber | free | any | 516 | 36 |
| `bucket_spade` | 0.46 × 0.34 × 0.2 | `lies`: no, yes | free | any | 598 | 108 |
| `chalk_drawing` | 1.2 × 1.2 × 0.02 ↔ | `drawing`: house, hopscotch | free | hard | 390 | 96 |
| `see_saw` | 2.2 × 0.36 × 0.95 ↔ | – | free | grass | 1,572 | 138 |
| `tree_house` | 2.4 × 2.4 × 3.6 ↔ | – | free | grass | 9,506 | 400 |

**living.py**

| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |
| --- | --- | --- | --- | --- | --- | --- |
| `table` | 1.6 × 0.9 × 0.74 ↔ | `style`: wood, steel, round, glass, picnic; `laid`: no, yes | free | any | 748 | 108 |
| `chair` | 0.56 × 0.58 × 0.9 | `style`: stack, folding, arm, wire, metal | free | any | 1,356 | 126 |
| `bench` | 1.5 × 0.62 × 0.87 ↔ | `style`: slats, park, stone, sleeper | may | any | 1,320 | 120 |
| `lounge_set` | 2.6 × 2 × 0.86 ↔ | `style`: metal, pallet | may | hard | 9,768 | 396 |
| `parasol` | 2.7 × 2.7 × 2.5 ↔ | `state`: open, shut; `kind`: pole, arm; `cloth`: plain, striped | free | any | 1,604 | 178 |
| `awning` | 3.5 × 2.2 × 2.75 ↔ | `cloth`: striped, plain | hang | any | 1,152 | 258 |
| `barbecue` | 0.76 × 0.72 × 0.95 | `kind`: kettle, gas, brick; `lid`: shut, open | may | hard | 2,772 | 293 |
| `fire_bowl` | 0.8 × 0.8 × 0.4 ↔ | `metal`: rust, black | free | any | 2,206 | 194 |
| `hammock` | 3.2 × 1.2 × 1.25 ↔ | `frame`: wood, steel; `cloth`: striped, plain | free | grass | 1,694 | 156 |
| `deck_chair` | 0.6 × 1.2 × 0.95 | `style`: canvas, wood, plastic; `cloth`: striped, plain | free | any | 600 | 138 |
| `hot_tub` | 2 × 2 × 0.95 ↔ | `kind`: wood, case, inflated | may | hard | 4,280 | 394 |
| `pool` | 3.6 × 3.6 × 0.9 ↔ | `kind`: frame, ground; `ladder`: yes, no | free | grass | 2,380 | 400 |

**mess.py**

| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |
| --- | --- | --- | --- | --- | --- | --- |
| `wheelie_bin` | 0.58 × 0.73 × 1.07 | `kind`: big, small, four; `waste`: rest, paper, green, plastic; `country`: nl, de, be, it, uk, fr, dk; `lid`: shut, full, open | may | hard | 1,272 | 296 |
| `heap` | 2 × 1.8 × 0.8 ↔ | `what`: sand, soil, gravel, rubble, chips; `spade`: no, yes | free | any | 656 | 40 |
| `stone_pallet` | 1.2 × 0.8 × 0.5 ↔ | `what`: pavers, bricks, slabs, blocks, cobbles | free | any | 1,256 | 204 |
| `rubble_bag` | 0.9 × 0.9 × 0.9 ↔ | `what`: rubble, sand, soil, garden | free | any | 2,772 | 226 |
| `washing_machine` | 0.6 × 0.6 × 0.87 | `door`: shut, open; `pose`: stand, lie | may | any | 1,670 | 300 |
| `tyres` | 0.68 × 0.68 × 0.81 | `pose`: stack, one, lean | may | any | 5,808 | 216 |
| `planks_sheet` | 3 × 0.9 × 0.45 ↔ | – | may | any | 3,236 | 78 |
| `broken_chair` | 0.85 × 1 × 0.65 | – | free | any | 1,356 | 126 |
| `skip` | 3.4 × 1.7 × 1.2 ↔ | `load`: full, empty | free | hard | 5,022 | 392 |
| `covered_boat` | 4.4 × 1.7 × 1.44 ↔ | – | free | any | 4,704 | 398 |
| `covered_caravan` | 5 × 2.2 × 2.55 ↔ | `cover`: yes, no | free | hard | 4,948 | 385 |
| `moss` | 0.8 × 0.8 × 0.02 ↔ | `where`: patch, joints | may | hard | 5,160 | 40 |
| `leaves` | 1.4 × 1.2 × 0.35 ↔ | `how`: loose, heap, corner | free | any | 1,680 | 120 |

**work.py**

| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |
| --- | --- | --- | --- | --- | --- | --- |
| `washing_line` | 2.6 × 2.6 × 1.95 ↔ | `kind`: rotary, posts, wall; `washing`: yes, no | free | grass | 1,636 | 220 |
| `pot` | 0.4 × 0.4 × 0.36 ↔ | `style`: round, bowl, square, barrel, tall; `planted`: yes, no | may | any | 776 | 214 |
| `raised_bed` | 2 × 1 × 0.4 ↔ | `style`: wood, sleepers, corten; `planted`: yes, no | free | grass | 2,060 | 366 |
| `compost_bin` | 1 × 1 × 0.9 ↔ | `style`: slats, bin | free | soil | 1,896 | 184 |
| `water_butt` | 0.6 × 0.6 × 1.15 ↔ | `style`: round, barrel, flat; `stand`: yes, no; `pipe`: yes, no | back | any | 2,084 | 288 |
| `hose_reel` | 0.6 × 0.62 × 0.95 | `style`: cart, wall, loose | free | any | 7,194 | 292 |
| `wheelbarrow` | 0.66 × 1.55 × 0.64 | `tray`: metal, plastic; `load`: no, soil, leaves | free | any | 1,640 | 244 |
| `mower` | 0.56 × 1.4 × 1.04 | `kind`: petrol, electric, push, robot | free | grass | 2,514 | 299 |
| `tool` | 0.2 × 0.55 × 1.15 | `kind`: spade, rake, broom, fork, hoe, leaf_rake; `pose`: lean, lie | lean | any | 276 | 52 |
| `ladder` | 0.42 × 0.89 × 3 ↔ | `style`: alu, wood, steps; `pose`: lean, lie | lean | any | 572 | 156 |
| `garden_lamp` | 0.1 × 0.1 × 0.6 ↔ | `style`: post, solar, ball, lantern; `light`: off, on | free | any | 308 | 84 |
| `bird_house` | 0.7 × 0.7 × 1.65 | `kind`: table, box; `pole`: no, yes | free | any | 1,384 | 120 |
| `gnome` | 0.2 × 0.2 × 0.4 ↔ | – | free | any | 2,368 | 115 |
| `ornament` | 0.5 × 0.5 × 0.69 ↔ | `kind`: birdbath, hare, ball, sundial, windmill, fountain | free | any | 644 | 99 |
| `dog_house` | 0.8 × 1 × 0.95 ↔ | `finish`: stained, painted | free | any | 2,616 | 172 |
<!-- /things -->
