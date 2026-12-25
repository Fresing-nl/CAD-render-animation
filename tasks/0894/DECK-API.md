# DECK-API – decks that carry cars (task 0894c), for 0884h, 0836g, 0846, 0883m and 0895b

Two files in `fresing_render/core/vehicles/`, no Blender: **`car_decks.py`** works out who stands where, **`car_deck_parts.py`** draws it with any
`Shop` (`bodies/_special.py`). The truck's own body, `bodies/car_transporter.py`, is the worked example. Metres and degrees; `d` = metres **back** from
the body's front wall, `z` = metres above **the road**, + pitch = the end towards the cab is higher.

## 1. In fifteen lines

```python
from fresing_render.core.vehicles import car_decks as C
from fresing_render.core.vehicles.car_deck_parts import Works
from fresing_render.core.vehicles.bodies._special import Shop

trailer = C.Carrier(length=9.0, frame=.72, wheels=((4.6, .40), (5.5, .40)), cab=None, front=-.6, rear=9.9)
load = C.arrange(trailer, (C.CARS["hatch"],) * 4)      # 0.2 s; kept, so asking again costs nothing
load.stands, load.pans, load.floor                     # cars in their places · the pieces under those above · the lower deck's line
load.words                                             # () or ("A small car finds no place: …",)
site = C.places(load, x0, "Trailer")                   # core/park_slots.Site for the planner (tasks/0895/SLOTS-API.md)

b = Shop(v)                                            # in the body's make(v)
w = Works(b, load, frame=v.frame_z)                    # flat=1, down=1, out=True: while it is loaded; empty=True: nobody on it
w.lower(); w.posts(); w.upper(); w.arms("arm"); w.ramps(); w.levers(6.0)
for k in range(len(load.stands)):
    w.car(k, cover=False, paint="plate_white")
```

## 2. `Carrier` – what carries, as numbers

| Word | What | Left out |
| --- | --- | --- |
| `length` | front wall to rear end | – |
| `frame` | the frame's upper edge above the road | – |
| `wheels` | `((d of the axle, tyre radius), …)`: the lower deck steps over them | – |
| `cab` | `(d of its front, d of its back wall, its roof)`; a trailer: `None` | `None` |
| `front`, `rear` | as far as a car may reach (a trailer: over the drawbar, `front=-.9`) | 0 · length + 1.60 |
| `decks` | 2 or 1 | 2 |
| `room` | clear width between the posts | 2.24 |
| `rear_z`, `bare`, `top` | how low the rear end lies · where the deck begins to carry itself · the height allowed | .62 · behind the last wheel · 4.00 |
| `lifted` | cars are put on by a crane: how steep the deck lies while loading does not matter | `False` |

`Car` = `length, width, height, axle` (nose to front axle), `base, weight, line` (its upper outline), `under` (nose, belly, tail). `CARS` = nine plain
ones of our own; `CARS["hatch"].sized(length=4.1)`; `measured(points)` reads one from any model (the user's own car).

`arrange(c, cars, keep_order=False)` tries which cars go below, in which order and which way round, and tilts each piece above in steps of 3° up to
15°: the calmest answer wins. Kept free: 100 mm above a roof, 70 mm to the next car, 35 mm above the cab; no cell of the comparing grid (80 mm) may
touch. The drawn stand-ins stay inside their outline (`line`, `under`) to 1 cm, a test says so; a real model does when it was read with `measured`.
With `keep_order` the first car stands at the front above. A car whose nose is too low for the ramps or the deck as they lie while loading gets no place
(`climbs`, `drives_up`). What stays behind: first who is too wide or too high for any place, then the one without whom the rest fits, else the highest.
`touching(c, stands)` checks it again from the outlines alone.

## 3. The machine under it: `rig(load)`

One straight pair of side beams from the hinge `a` in the front posts to `end`, held at `b` by the arms that stand on `foot`. Each car has a piece of
its own between them; `moves()` = how each piece is moved from lying flat in the beams to its place on the road. While loading all pieces lie flat, the
rear end is down by `down` degrees and the deck is pulled out to `last`; the ramps (`RAMP`, 2.80 – 6.60 m, two pieces or three) come out until they lie
half as steep as the deck, so a low nose has the same small bend twice. While cars drive in below it is raised by `lifted_by(load)` (0.32 – 0.80 m). `Works.car_matrix(k)` = where the vehicle of place `k` stands now, for **any** model whose zero is the
front axle's middle on the ground.

## 4. `places(load, x0)` for the planner

Decks `upper deck` (road, load, high), `piece 1` … (road, tilted, load) riding on it, `ramps` (road, out, up); lanes `ramps`, `lower deck`, `ramps to the upper
deck`, `upper deck`; slots `"1"` … as in `load.stands`, each with the largest car that goes there (length **or** height as far as it says with the other as it is, not both at once; width; weight) and the only way in
that fits (`forwards` / `backwards`). `vehicle(car, name, at=(x, y, heading))` = a car as the planner knows it. For the places the app worked out, give each
car its own: `park_plan.load(site, cars, {name: park_plan.Wish(place)})`.

## 5. For 0884h: what is not here

- **The bridge from truck to trailer** (loose plates between the two upper decks): neither drawn nor a lane. Join the two sites with a lane of your own.
- **A semi-trailer's upper deck in two halves.** `arrange` places 3 + 4 cars on 13.60 m (tried: 6 – 7 of 8, 1 s), but `rig` has one pair of beams with one
  hinge: 13 m long is more than a real one. Two loads on two `Carrier`s one behind the other is the short way.
- **1 truck in 100 of all kinds and lengths** the planner says of that the decks cannot go to how they stand on the road, or that a piece is in the way, though
  the outlines are clear: it compares in slices of 10 cm.
- Real trailers put car noses over each other's bonnets more tightly than the 70 mm kept here.
- Rubber marks where tyres turn and the threads of the spindles are drawn; dirt and rust come from Condition (`core/condition.py`), not from here.
