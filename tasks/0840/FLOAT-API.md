# How to use core/floaters.py (task 0840a, for 0840b and 0840c)

No Blender, NumPy only. Metres, kilograms, seconds, radians. The coordinates are the sea's own: z = 0 is the still
water (in the app: world z less the waterline). Same input = same film, bit for bit; a body moves the same alone or
among others.

```python
from fresing_render.core import floaters, sea
b = floaters.Bodies([{"name": "Container 1", "size": (6.06, 2.44, 2.59), "mass": 12300, "cg": (0, 0, -0.645)}, …])
water = floaters.Sea(sea.drawn(spec), wind=(vx, vy))        # surroundings.spec_sea's Drawn: the sea as the film shows it
sim = floaters.Sim(b, water)
s = sim.start(xy, yaw=…, t=t0)                              # lying as in still water, on the wave there
for s in sim.frames(s, frames, fps, t=t0): …                # frame 0 first; stop whenever you like (Cancel)
P, R, s = sim.run(s, frames, fps, t=t0)                     # all of it: (frames + 1, N, 3), (frames + 1, N, 3, 3)
```

`P` is the **centre of gravity**. The box's middle = `P - R @ cg`. `R` is body → world; `euler(R)` = Blender's XYZ
angles (they jump at ±180°: unwrap them before keying, or key quaternions), `rotation(roll, pitch, yaw)` the other way.
`t` is the time `Drawn` takes: the first frame's time in the sea's clock, not always 0.

## A body

| Field | What | Left out |
| --- | --- | --- |
| `size` | the box round it, m (each side 0.05 – 400) | needed |
| `mass` | kg | needed |
| `name` | said in every fault | "Body 3" |
| `cg` | centre of gravity from the box's middle, m | the middle |
| `volume` | m³ that keep the water out (a cylinder: 0.785 × its box; an open pallet: its wood) | the whole box |
| `inertia` | kg m² about the centre of gravity | an even box |
| `cd`, `cd_air` | drag in water and wind | 1 |
| `eddy` | how much its edges brake the roll (0: none) | 3, the owner's ±11° |
| `tie` | `{"point": (x, y, z), "length": m, "at": (x, y, z) from the box's middle, on the box}`; it stretches at most 6 cm in still water; a body that starts farther off is hauled in at 2 – 4 m/s | not tied |

The body's axes may point any way (a CAD part's z axis may lie level): the film is the same.

A wrong value raises `ValueError` in plain words that start with the name: show it as it is.

## How deep it lies (before any Build)

`lie = floaters.lying(b, R=None)`: arrays `R`, `z` (centre of gravity over the water), `sinks`, `wet` (share under
water), `draught`, `freeboard`, `tilt` (it turned over by so much: say so). ~0.1 – 0.3 s for a few bodies.

## The sea

`Sea(drawn=None, wind=(0, 0), floor=None, more=(), rho=1025)`. `drawn=None` is still water. `floor`: a height (m, below
0) or `fn(x, y) -> z` on arrays (a terrain; NaN = no ground there); left out: the sea's own depth, or none in deep water
(a sunk body then falls for ever). Only the box's 8 corners feel it, so nothing narrower than the body; slopes are felt
(it slides from 27° on). It is ground, not a wall: a floating container driven end on against a step
stops there, but what leans on a sharp step rattles – give the floor slopes, no jumps (up to 2.5 : 1 is tried); quay
walls: "Hits" below.

`more`: other waves – a passing ship's (0840c) –, each `fn(x, y, t) -> (height, vx, vy, k)`: at the surface the height
(m) and the water's level speed (m/s, **without** the current), and `k` (rad/m, 2π / its length): how fast it fades with depth. For one plain
wave `a·sin(k·s − ω·t)`: speed `a·ω·sin(…)` along s, ω² = 9.81·k. It is asked 7 times per cell and step: keep it quick.

**In a current** (task 0866f): `x, y, t` are places in the scene, not in the water. A ship's waves ride on the water, so seen
from the scene that plain wave is `a·sin(k·s − (ω + k·c)·t)`, c = the current along s; the speed stays `a·ω·sin(…)` with
the ω in the water. Where the water itself runs past the scene (a vessel "Ahead" sails on the spot), `fn.flow` = (x, y)
m/s says so. `fn.many = True`: the function takes a time per place, which is six times quicker. `core/wake`'s passages do this by themselves (`shift_at`). The core follows the change going along
with the current, averages the wave over a cell by its `k` and bends it by its `k`, as it does with the sea's own: the
same wave given either way moves a box the same. So `k` counts for more than the depth: give the wave's own.

## For hits and cranes

- `held(t)` → `None` or `(indices or a yes / no per body, pos, R, vel, turn)`: bodies something else moves just now. `turn` in body axes, rad/s.
  When it stops naming a body, that one goes on with the speed it had.
- `after(state, t)`: called after every step (1/60 s or shorter); may change `state`.
- `sim.push(state, i, impulse, point)`: N s at a world point; the water that moves along counts in the weight.
  `state.water[0]` is that water (N, 6: xx yy zz xy xz yz, kg), `state.touch` what the ground gave each corner.
- `sim.step(state, t, dt)` is one step, `sim.clamped` how often the guard (40 m/s, 8 rad/s) held one back: 0 but
  for the smallest and lightest (foam blocks) in a severe storm. `State.take(i)` / `Bodies.take(i)` pick some.
- `FloatingPointError` names the body whose motion is no longer a number.

## Hits (task 0840c, `core/floater_hits.py`)

    tug = Obstacle("the tug", [(points, triangles)], band=(-3, 5), path=Path(places, turns, fps))
    hits = Hits(sim, [quay, tug], shapes=[points or None per body], held=fn)
    for state in sim.frames(start, n, fps, after=hits): …
    hits.log        # [(t, body, other's name, m/s)]
    hits.squeezed   # {body: (t, deepest m, names)}: there was no room for it
    hits.overlapping   # {(name, name)}: they lay in each other at the start and pass through until they are clear

- **Bodies are convex** (the hull of their points, few corners, 4 mm; without points their box). **Obstacles are any mesh**: cut
  into outlines at the heights the bodies can reach (`band`, m over the still water, in the obstacle's own coordinates), so
  a flared bow, a cylinder bank or an open dock basin (`keep=` places inside it) are what they are. Gaps narrower than
  0.5 m are closed. `region` cuts a quay of 3 km down to what is near. A path that tilts is followed; past ~20 degrees the
  outlines no longer fit.
- An obstacle moves as its path says, nothing pushes it back. Between bodies momentum is kept to rounding, with the water
  that moves along (`state.water`).
- A hit comes back with 0.2 of its speed, friction is 0.4. A body lies at most a few mm in another (up to
  4 cm for a light or long thing hit at 20 knots); where there is no room, the overlap is shared by both sides and nobody gets
  faster than the fastest there was. `held` there: a yes / no per body, or numbers of bodies.
- Bodies in each other push face on face; a fast hit is looked at once more where the bodies come to lie a step on.
- An open plate thinner than ~2 cm lets a body through that is thrown at it at more than 6 m/s. A closed hull is filled.
- Her waves drawn change over at once where she comes back over her own way; for the push on the water that is spread over 2 s.
- `flow`: as `fn.flow` above, for a sea whose vessel sails on the spot.

**A ship's waves** (`core/floater_waves.py`): `Sea(more=ShipWaves(wake.track(…), wake.Hull(length, hb)).parts)` – the waves
0838 draws, to the last bit. A loaded 20 ft container beside a 32 m tug at 10 knots rolls 4.1 / 3.7 / 1.8 degrees at 15 / 25 / 40 m off
her line. The study's 7.5 degrees at 25 m came from the wave length that 0838b corrected later: the study's own solver gives
3.3 with today's.

## What it cannot do

Bodies do not feel each other's waves or shelter. A body is one box: a hull with a bow floats and rolls, but is no ship
simulation. Slamming is left out. A body the size of a wave and larger pushes the waves less than a real one would (no
diffraction).

## Cost

Web machine, one core, 64 waves, 30 frames a second: 0.4 – 0.5 ms per body per frame for 10 – 1000 bodies; one body
alone 2.4 – 3 ms a frame; lying on the ground about as much. All bodies in ONE `Sim`.
