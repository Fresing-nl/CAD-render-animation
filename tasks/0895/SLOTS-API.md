# SLOTS-API – places for vehicles, and the planner that fills them (task 0895a)

For **0894c**, **0884h** (car transporters), **0890b** (car carrier), **0893b** (car box), **0899a / b** (lifts), **0895b – d** (the app, car parks,
ships). Pure Python + NumPy, no Blender.

**State: the form of a place (sections 1 – 3) is settled – write your places by it. Section 4 is being built and may still move a little.**

SI and radians. x, y on the ground, z up; heading anticlockwise from +x. Write a truck, a ship or a hall **in its own frame** (a vehicle:
x ahead, y left, front axle at x = 0, road at z = 0) and put it down with `site.moved(x, y, heading, z)`. Everything refused is a `ValueError`
whose text is a sentence for the user.

## 1. In twenty lines

```python
from fresing_render.core import park_slots as P

truck = P.Site(
    name="Car transporter",
    decks=[P.Deck("upper", hinge=(-0.4, 0, 2.65), states={"road": P.At(), "load": P.At(tilt=math.radians(12))}, now="road", seconds=20)],
    lanes=[P.Lane("low", [(-12.6, 0, 0.0), (-9.0, 0, 0.92), (-0.6, 0, 0.92)], width=2.24, needs={"upper": "road", "ramps": "out"}),
           P.Lane("top", [(-9.2, 0, 2.65), (1.4, 0, 2.65)], width=2.24, on="upper", needs={"upper": "load"})],
    slots=[P.Slot("L1", (-2.8, 0, 0.92), heading=0, length=4.6, width=2.24, height=1.62, weight=2200, lane="low"),
           P.Slot("U1", (-0.7, 0, 2.65), heading=0, length=4.6, width=2.24, height=1.50, weight=2000, lane="top", on="upper")],
    blocks=[P.post("post 1L", -0.8, 1.19, 0.13, 3.3), …])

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
| `free` | places that must be empty while one drives in or out | () |
| `stand` | "middle", "front", "rear": where in its length a shorter vehicle stands | "middle" |
| `prefer` | the lower, the sooner it is taken; equal: the order of the list | 0 |
| `title` | what the user reads | `id` |

What really is in the way is found by the planner from the shapes: `after` and `free` are only for what the shapes do not show.

**`Lane`** – a way in: a ramp, a deck to drive over, a painted lane, a gate (its first point is the gate).
`points` = [(x, y, z) …] in the way one drives in · `width` between its edges · `height` = room above it (None: only what stands over it) ·
`needs`, `on` as above · `one_way` (True: nobody drives in against the points; out always goes back the way it came, or on through the far end when
that leads outside) · **`open`** False: edges on both sides, one leaves it only at its ends (deck, ramp); True: painted on the floor, one turns off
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

## 4. The planner (`core/park_plan.py`)

```python
plan = park_plan.load(site, cars)                              # who goes where, in what order, by which way
plan = park_plan.load(site, cars, {"Red car": Wish(slot="U1", turn=1, enter="backwards", via=[(3, 4)], speed=1.5, gap=5)}, before=plan)
back = park_plan.unload(plan)                                  # or only=["Red car"]
plan.steps        # one list: Step(kind "drive" | "deck", who, start, seconds, …), each drive with an ordinary drive.Drive
plan.refused      # {"Tall van": "…why, and what would help"}
```
