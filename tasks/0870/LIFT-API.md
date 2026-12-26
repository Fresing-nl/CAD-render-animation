# LIFT-API – a cable lifted from a rack and laid over a quadrant, no Blender

Task 0870c, 23 Dec 2026. For **0870d** (in the app). `fresing_render/core/cable_lift.py`: NumPy only, no Blender, no
graphics card, no helper program, nothing stored.
**It looks right; it is no calculation of forces** – say so in the guide and the panel.

## In ten lines

```python
from fresing_render.core import cable_lift as cl, paths

path  = paths.solve(start, [bend, wheel, bend], end)                 # 0870b's cable over the quadrant: it ends as this
rack  = [cl.Support(cl.Box(lo, hi), M, "Rack 1"), …]                 # or a mesh: blender/flex_avoid.py's bodies
sups  = [cl.Support(cl.Ground(0.0), name="Deck")] + rack + cl.groove(wheel, r)
hook  = cl.way(picked, laid, top=5.0, pictures=let_go - take + 1)    # (pictures, 3): up, over, down
film  = cl.Film(line, r, sups, [cl.Lift(way, take, let_go)], stiff=None, min_radius=1.5, over=path)
there = film.work(k, budget=0.015)                                   # False = not there yet: call again
x     = film.points(k)                                               # (n, 3), node i = metre film.s[i], in every picture
grip  = film.at(k, film.lifts[0].at)                                 # where the sling or the grip holds
for sentence in film.words(): …                                      # what the user must know, in plain words
```

## Units and input

- Metres, world axes, z up. Pictures count from 0; every lift's `way` has a place for every picture of the film.
- `start`: the cable's **middle line** at picture 0, as it lies there, any spacing (a `paths.Path.points`, a CAD cable's
  line, a drawn line). It must not go through anything. Give a drawn or CAD line enough points in its bends.
- `radius`: half the cable's thickness. `stiff`: the bending length in metres (`core/flex.stiff_length`); None = 20
  thicknesses. `min_radius`: the smallest bend allowed; the cable gets much stiffer there.
- `ends`: `"lying"` (free) or `"fixed"` (place and direction stay) for the first and the last point.
- `over`: the path it lies on at the end – a `paths.Path` or a line. It need not be as long as the cable: what sticks out
  on either side goes on straight, as far as there is something to lie on, and else lies where it comes to lie. `over_at`: the metre of `over` where the **first** lift's point comes to
  lie; None = the place nearest to where that lift lets go. `turn`: None finds out which way round.
- Wrong input raises `ValueError` with a sentence for the user.

## Supports

| | |
| --- | --- |
| Deck, floor, terrain | `Ground(z)` or `Ground(function of x, y arrays)` |
| Beam, plate, box | `Box(lo, hi)` (from `core/flex_avoid`) |
| Roller, sheave, quadrant | `Drum(radius, lo, hi, a0, a1)` + `frame(centre, axis, x)`; a slice of at most half a turn |
| Groove with two rims | `groove(wheel, r, width, rim, x, a0, a1)`: three supports from a `paths.Wheel` |
| A cable that lies there | `Rope(points, r)` |
| Any CAD part | a mesh body of `blender/flex_avoid.py` |

`Support(body, matrix, name, friction)`: the matrix has no scale; **supports stand still during the film**. `name` is for
the app's own use. Friction 0.6 when nothing is said.

## Lifts

`Lift(way, take, let_go, at=None, name="")`: `way` is where the **held point of the middle line** is – hook, slings and
grip are drawn above it by the caller. It holds from picture `take` to `let_go`. `at` = the metre it takes; None = the
one nearest to `way[take]`. A hook a little beside the cable (or beside its last place) is brought onto it on the way, softly;
more than 0.25 m is said. **A second lift that takes the cable later: give its `at`** (None looks at the start line).
One lift may hand the cable over to the next in the air; the one that lets go last lays it down.

`way(start, end, top, pictures)` = up, over at height `top`, down, soft at both ends.

- **The hook makes the time.** No part of the cable goes faster than 1.4 x the fastest hook; hook still = cable still, to
  the last bit. After the last lift lets go the cable lies on the path, and 0870b takes over there. In a hurried film the
  last bit (up to 20 mm) settles while the hook goes away: let the `way` go on for a few pictures after `let_go`.
- **Without `over`** the cable falls on, at the hook's pace, for as long as the hook moves after it let go: let go where it lies.
- **Hold it at the top of the quadrant**, or at two places round it. Held far from there it climbs over the quadrant "by
  itself" (the funnel lifts it, no crane does); `words()` then names the metre to take.
- **Give it time:** a second or two for a whole lift (30 – 60 pictures) is where the last centimetre goes wrong. From 100
  pictures on, cables of 80 mm and more came to lie exactly in every one of the tester's random scenes.
- **Go high enough:** `top` at least the quadrant's top + 1.5 m, or the cable's two sides brush the quadrant.
- Two places (2 m to both sides of the top) are better when the cable is thin and soft or the quadrant is wide.
- **More cables, one after another:** the cable already laid is a `Rope` (+ its groove) for the next. Lay the
  **farthest quadrant first**: the lying ends of a cable are not lifted over one that lies in between (it stops there and
  `words()` says so).

## What the numbers keep (all of them tests)

| | Limit | Seen |
| --- | --- | --- |
| Length, whole cable | 0.1 % | 0.02 % |
| Farthest any point goes in a picture | 1.5 x the hook | 1.44 x |
| Depth in a support, the deck or another cable | over 10 mm: said | under 3 mm; now and then 5 – 16 mm at a rim, for a picture |
| End: distance from the path of `paths.py` | – | 0 (closer than 20 mm when it is let go: put exactly on it; else `words()` says how far) |
| Bend below `min_radius` | said | 1 – 2 % below: not said |

## The film

- Same input, same film, to the last bit (on the same computer): no clock, no random numbers. `points(k)` works out the pictures from the start
  to `k` when they are not there yet and keeps them (300 pictures of 160 points: 1 MB). Anything changed = a new `Film`.
- `work(k, budget)` does at least one picture a call; use it in a timer with the picture number in the panel.
- `fine(k, per=4)`: the smooth curve through the nodes, for the drawn tube. `bend(k)` = (smallest radius, metre),
  `off(k)` = how far the cable is from each hook that holds it, `deepest(k)` = how deep it lies in each support.
- **`words()`**: a bend that is too tight; a hook that loses the cable, and what is in its way; a cable pressed into something
  or lying in it at the start; an end that is not on the path; a place to hold it that cannot work. Empty = nothing to say.
- `points(k)` is the film's own array and cannot be written to.
- Nothing here belongs in the project: it is worked out again from the choices at Build.

## Cost (4-core web machine, 300 pictures, a cable of about 30 m)

| | s |
| --- | --- |
| One hook, 150 mm cable, 163 points | 2 – 3 |
| Two hooks, a stop, a high rack, a fixed end | 2.5 – 3 |
| Thin cable (more points) | 5 – 6 |

A mesh body costs more than a box or a drum: use the simple ones for rack and quadrant where they fit.

## Pictures

`tasks/0870/lift.jpg`, drawn from the numbers by `tasks/0870/make_lift_sheet.py`.

## Left out on purpose

Forces, tension and crane load · supports that move (a quadrant hanging on its own crane, a ship under way: work in the
ship's own frame) · twist · a cable that touches itself · a lying end lifted over something.
