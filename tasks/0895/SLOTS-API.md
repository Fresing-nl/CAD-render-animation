# SLOTS-API – places for vehicles, and the planner that fills them (task 0895a)

For **0894c**, **0884h** (car transporters), **0890b** (car carrier), **0893b** (car box), **0899a / b** (lifts), **0895b – d** (the app, car parks,
ships). Pure Python + NumPy, no Blender.

Files: `core/park_slots.py` (places, sections 1 – 3), `core/park_ways.py` (the way-finder), `core/park_plan.py` (the planner, section 4). Four worked
examples – a truck and trailer for eight cars, 40 bays, a garage, a ship's deck for 200 cars – are in `tests/park_sites.py`, their pictures beside this note.

SI and radians. x, y on the ground, z up; heading anticlockwise from +x. Write a truck, a ship or a hall **in its own frame** (a vehicle:
x ahead, y left, front axle at x = 0, road at z = 0) and put it down with `site.moved(x, y, heading, z)`. Everything refused is a `ValueError`
whose text is a sentence for the user.

## 1. In twenty lines

```python
import math
from fresing_render.core import park_plan as K, park_slots as P

truck = P.Site(
    name="Car transporter",
    decks=[P.Deck("upper", hinge=(0, 0, 2.5), states={"road": P.At(), "load": P.At(tilt=math.radians(13.5))}, seconds=20),
           P.Deck("ramps", states={"road": P.At(), "out": P.At()}, seconds=6)],
    lanes=[P.Lane("ramps", [(-12.6, 0, 0.0), (-8.4, 0, 0.6)], width=2.3, needs={"ramps": "out"}),
           P.Lane("low", [(-8.4, 0, 0.6), (0, 0, 0.6)], width=2.3, needs={"upper": "road"}),
           P.Lane("top", [(-8.4, 0, 2.5), (0, 0, 2.5)], width=2.3, on="upper", needs={"upper": "load"})],
    slots=[P.Slot("L1", (-2.4, 0, 0.6), length=4.6, width=2.0, height=1.70, weight=2200, lane="low"),
           P.Slot("U1", (-2.4, 0, 2.5), length=4.6, width=2.0, height=1.50, weight=2000, lane="top", on="upper")],
    blocks=[P.Block("upper deck", ((-8.4, -1.1), (0, -1.1), (0, 1.1), (-8.4, 1.1)), 2.42, 2.5, on="upper"),
            P.post("post left", -0.1, 1.24, 0.12, 2.5), P.post("post right", -0.1, -1.24, 0.12, 2.5)])

site = P.join(P.yard(60, 30), truck.moved(10, 4, 0))
```

## 2. The words

**`Slot`** – one vehicle stands there.

| Word | What | Left out |
| --- | --- | --- |
| `id` | its name, one of a kind in the site | – |
| `at` | (x, y, z) of its middle, on the surface the wheels stand on | – |
| `heading` | the way the nose points of a vehicle that drove in **forwards** | 0 |
| `slope` | + = that nose stands higher | 0 |
| `length`, `width` | what a vehicle may take up, mirrors not counted in the width | – |
| `height`, `weight` | the highest (m) and heaviest (kg) it takes, **as it stands on the road** | no limit |
| `enter` | how it may be entered: `("forwards", "backwards")`, or one of them | both |
| `lane` | the lane that leads to it. "" = straight off the floor it lies on (a garage, a bay without lanes) | "" |
| `on` | the deck it rides on | "" |
| `needs` | how decks must stand while one drives in or out: `{"upper": "load"}`; the lane's own `needs` count as well | {} |
| `after` | places that must be filled before it (when they are filled at all) | () |
| `free` | places that must be empty while one drives in or out. Two that name each other: only one of them is filled, the other vehicle is refused | () |
| `stand` | "middle", "front", "rear": where in its length a shorter vehicle stands | "middle" |
| `prefer` | the lower, the sooner it is taken; equal: the order of the list | 0 |
| `title` | what the user reads | `id` |

What really is in the way is found by the planner from the shapes: `after` and `free` are only for what the shapes do not show.

**`Lane`** – a way in: a ramp, a deck to drive over, a painted lane, a gate (its first point is the gate).
`points` = [(x, y, z) …] in the way one drives in · `width` between its edges · `height` = room above it, for painted lanes too (a height bar) (None: only what stands over it) ·
`needs`, `on` as above · `one_way` (True: nobody drives in against the points; out goes on through the far end when
that leads outside, else back the way it came, against a painted arrow if need be) · **`open`** False: edges on both sides, one leaves it only at its ends (deck, ramp); True: painted on the floor, one turns off
it anywhere (car park). Lanes hang together where an end of one lies within 0.3 m of another one's end or line: that is a junction.
A bend in the **height** of the points is a real bend: nose, tail and belly are checked there. A bend from above is rounded by the planner.

**`Deck`** – something that carries lanes, places and things and **stands differently**: `states` = {name: `At(lift, tilt, ahead)`}, metres and radians
from how its things are written down; `tilt` + = the end towards `heading` goes up, about `hinge` (x, y, z); `now` = how it stands at first,
`road` = how it stands for driving off (default "road"), `seconds` = how long a move takes, `weight` = the most it carries (kg), `on` = another
deck it rides on. A tail lift, a ramp that folds out, a hoisting ship's deck and a car lift are decks.

**`Block`** – what may not be driven into: `outline` [(x, y) …] (any simple outline), `z0`, `z1`, `on`. A kerb is a low block: the
wheels may not cross it, the body may hang over it. Ready-made: `post(id, x, y, size, height)`, `wall(id, points, thick, height)`, `kerb(id, points)`.
**A deck's own plate is a block** (`on` that deck): that is how the planner knows what is too high under it.

**`Floor`** – where wheels may go freely: `outline`, `z`, `on`. No floor at all = open ground without an edge at z = 0.

**`Vehicle`** – `P.vehicle("Red car", "car", "Small car", at=(x, y, heading))`: `drive_models`' presets with a height, weight, ground clearance and mirrors
of their class; or `P.Vehicle(name, model, …)` with your own numbers (`height`, `weight`, `clear`, `nose`, `tail`, `mirrors`, `roof`).

## 3. Rules

- Data only: `site.to_data()` / `P.site_from(data)` are plain JSON. Words a newer version adds are kept and ignored.
- `site.check()` → what is wrong with it, in sentences ([] = fine). Run it in your tests.
- `P.fits(slot, vehicle)` → "" or why not ("0.12 m too high").
- `site.place(slot_id, states)` → (x, y, z, heading, pitch) of a place with the decks standing so. `site.moved(...)`, `P.join(a, b, …)`; `join` puts the site's
  name before an id that is there twice.
- Rows of bays: `P.bays(prefix, start, direction, n, angle, length, width)`; one behind the other in a lane: `P.in_lane(lane, lengths, gap)`.
- A truck's own lamps, cars and straps are none of this: only places, ways and what is in the way.

- **The deck ramps lead down from must meet them:** a lane's end counts as joined within 0.3 m, in height too, with the decks standing as that lane needs it.

## 4. The planner (`core/park_plan.py`)

```python
cars = [P.vehicle("Red car", "car", "Small car", at=(-20, 0, 0)), P.vehicle("Blue car", "car", "Small car", at=(-20, 8, 0))]
plan = K.load(site, cars)                                      # who goes where, in what order, by which way
held = {"Red car": K.Wish(slot="L1", via=[(-12, 2)], speed=1.5)}
again = K.load(site, cars, held, before=plan)                  # the rest is worked out again round what the user set
out = K.unload(plan)                                           # all of them, or: only=["Red car"]
```

**`load(site, vehicles, wishes=None, gap=2, before=None, standing=None)`** → a `Plan`. Every vehicle needs `at` = (x, y, heading) of its body's middle, where it
stands before. `standing` = vehicles that are in already: {name: (Vehicle, place id, "forwards" | "backwards")}. `before` = the plan of a moment ago: ways
nothing changed on are taken from it (a changed wish on eight cars: 0.1 – 0.5 s).
**`unload(plan, only=None, to=None, gap=2, wishes=None, before=None)`** → a `Plan` of the way out; `to` = {name: (x, y, heading)}, left out: to where it came from. With
`only`, whoever is in the way drives aside to where it came from and back in; a note says who. `parked(site, standing)` = a plan of vehicles that just stand
there, for `unload`. **`Planner(site, vehicles, …)`** / `Planner(plan, …, unload=True)`: the same in steps for a progress bar with Stop: `step()` until it says
True, `share` 0 … 1, then `.plan`.

**`Wish`** – what the user set for one vehicle; it is **held**, everything left out is worked out round it:
`slot` · `turn` (1 = the first that drives) · `enter` "forwards" / "backwards" (**backwards = it reverses in**; beside a kerb: its nose against the lane) ·
`via` = points (x, y) of its way over open ground · `speed` m/s · `gap` = s between the one before it standing and it setting off. `gap=K.SOON`: as soon as it stays clear
of those still driving. A `slot`, `enter` or `via` that cannot be → the vehicle is in `refused` with the reason, never quietly somewhere else; a `turn` that would
lock somebody in → a note says which number it became.

**`Plan`**

| | |
| --- | --- |
| `steps` | everything that moves, in one list with times (`Step`, below) |
| `standing` | {name: (place id, "forwards" / "backwards")} at the end; `pose(name)` → (x, y, z, heading, pitch) of its reference point (`drive_car`: the middle of the rear axle) |
| `refused` | {name: why, and what would help}: "its nose touches at the ramps, 0.4 m up it: a flatter ramp of 3.4 m would do" |
| `notes` | sentences about the whole: who drove aside, decks that cannot go back |
| `order`, `seconds`, `states` | the names in the order they drive · the length · how the decks stand at the end |

**`Step`**: `kind` "drive" or "deck", `who`, `start`, `seconds`, `end`, `text`.
- "drive": `slot`, `enter`, `out` (it leaves), `drive` = **an ordinary `drive.Drive`** (0846: pieces, one per gear) for `model`; `track(fps)` = its `drive_plan.Track` from 0 at its start;
  `lie(track)` → (z, pitch) at every frame: the ramp and the deck under it. `way.rows` = the line as found, 5 cm apart (x, y, heading, bend, metres, gear, z, pitch, on a deck).
- "deck": the deck `who` goes from state `was` to `to`. Vehicles standing on it ride along: `site.stand(place id, vehicle, backwards, states)` with your own states in between.

**What it does by itself.** The longest, highest and heaviest first go where they fit; nobody is locked in; up to 9 places the order with the fewest deck moves of all; at the end
every deck goes to `road`. Forwards or backwards, whichever is less work: a change of gear counts as 5 m, a metre backwards as 1.35 m. Bends are never tighter than 1.12 x
its smallest circle, so that the drawn line stays within its steering. It aims at `site.margin` (0.15 m) from everything, and the line as driven keeps at least two thirds of that; less only where the place itself leaves less. Its body,
mirrors and wheels are looked at apart, on ramps and decks the whole side view. The same input gives the same plan, wherever the site lies and however it is turned.
A vehicle more than 1 km away is refused. Whoever has gone past its place on a one-way lane comes to it over the ground.

**Measured** (web machine, 4 cores, one used): eight cars onto the truck and trailer 1 s · 40 bays 6 – 8 s · a van into a garage 0.1 – 0.4 s · 200 cars onto the ship 19 – 28 s.
A small, crammed yard where several cannot get anywhere takes longest: up to about 30 s for eight vehicles, looking for ways that are not there. Use `Planner` with Stop.

**What it does not do:** trailers behind a vehicle (0884b, c); two vehicles that wait for each other half-way; a way over two floors that both have open lanes in between
is found lane by lane, not as a whole. Tilting decks turn about one hinge.
