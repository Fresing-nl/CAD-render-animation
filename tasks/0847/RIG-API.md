# The vehicle rig – what other tasks write and read (0847a)

For **0836b** (a library vehicle that is ready to drive), **0846c** (driving along a path) and **0847b / c** (coupling,
uneven ground). Files: `core/vehicle_rig.py` (no Blender: the text, the plan, the driving sums) and
`blender/vehicle_rig.py` (the joints in the scene).

A vehicle on its wheels = **ordinary joints** of the app + **one text** ("the spec", JSON) in
`scene.fresing.vehicle_rigs`. Nothing runs while playing: followers follow by the app's own tables.

## 1. The text (0836b writes it, `format` 1)

Metres. Vehicle frame: **x forward, y left, z up**; z = 0 the ground, x = 0 the front axle, y = 0 the middle.
Parts are named by their part ID (`build.PROP_UID`). `python3` check of the form: `core.vehicle_rig.problems(spec)` →
`[]`; of the sense: `core.vehicle_rig.check(spec)` → notes (`bad` = cannot be made).

```json
{"format": 1, "name": "Crew van",
 "frame": [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1],
 "max_steer": 0.61,
 "axles": [
  {"name": "Front", "steered": true, "suspension": "STRUT", "travel": [-0.08, 0.08],
   "sides": {
    "L": {"wheel": {"parts": ["…"], "at": [0, 0.78, 0.33], "r": 0.33, "w": 0.22, "axis": [0,1,0], "twin": false},
          "knuckle": ["…"], "lower_arm": ["…"], "damper_high": ["…"], "spring": ["…"], "tie_rod": ["…"],
          "points": {"lca_in_f": [0.1,0.35,0.2], "lca_in_r": [-0.1,0.35,0.2], "lca_out": [0,0.7,0.2],
                     "strut_top": [-0.03,0.6,0.85], "tie_in": [-0.1,0.35,0.25], "tie_out": [-0.13,0.7,0.25]}},
    "R": {}}},
  {"name": "Rear", "steered": false, "suspension": "RIGID", "beam": {"parts": ["…"]}, "sides": {"L": {}, "R": {}}}],
 "steering_wheel": {"parts": ["…"], "at": [-0.8,0.37,1.0], "axis": [-0.8,0,0.6], "ratio": 15},
 "rack": {"parts": ["…"]}}
```

| Field | What |
| --- | --- |
| `frame` | 4 × 4, row by row: vehicle frame → the **top object's own coordinates** (its CAD place). Left out = the same |
| `max_steer` | rad, the largest angle of the innermost steered wheel; left out = 35° |
| `sides` | `L`, `R`, or `M` alone for one wheel in the middle |
| `wheel` | everything that rolls; `at` the centre, `r` the tyre's radius; `axis` with camber / toe, y positive |
| `suspension` | `NONE`, `SIMPLE` (straight up and down), `DOUBLE_WISHBONE`, `STRUT`, `TRAILING_ARM`, `RIGID` |
| `travel` | [down, up] in metres; left out = a quarter of the tyre's radius each way |
| `knuckle` | what steers and goes up and down but does not roll (upright, brake caliper) |
| roles | `lower_arm`, `upper_arm`, `arm`, `damper_low`, `damper_high`, `spring`, `tie_rod`; axle: `beam.parts`, `beam.springs` (leaf springs: ride along), `beam.track_rod` |
| `beam.hung` | (0896b) what is pinned to the frame and goes with a rigid axle: a list of `{"parts", "at", "to", "name", "on", "bends"}` – `at` = its pin, `to` = its point on the axle, `on` = the number of the axle the pin rides on (else the frame), `bends` = a spring (left out of the clash check). Each becomes a joint that follows both wheels' travel |
| `plate` | (0896b) the fifth wheel: `{"parts", "at", "most"}`, turns about Y; a drive with a trailer lays it against the trailer |
| `points` | needed: wishbone `lca_in_f/_in_r/_out`, `uca_in_f/_in_r/_out` · strut `lca_…` + `strut_top` · trailing `arm_pivot` (+ `arm_axis`). Extra: `kingpin` + `kingpin_top` (a point and one above it), `spring_low/_top` (damper's two ends), `tie_in`, `tie_out` |

A plain vehicle needs only `wheel` (and `steered`): without a knuckle the wheel steers about its own middle.

**Ready with no set-up:** after the vehicle's parts are in the scene

```python
from fresing_render.blender import vehicle_rig
rig = vehicle_rig.set_up(scene, top, spec, name="Crew van")      # top = the object that carries the whole vehicle
```

One joint batch, no undo step of its own (the caller's). `RuntimeError` with the reason in words – then nothing was changed,
also when it stopped half-way. Only `top`'s own parts are read and written; your `spec` stays as it is (the app adds `round`, `sig`,
`joints`, `left_out` to its own copy). Set up again: a vehicle that was driven stays where it is.

## 2. The joints

Found by key, never by name (the user may rename them): `vehicle_rig.joint(scene, rig, key)`; all of them:
`vehicle_rig.joints_of(scene, rig)` → `{key: joint}`. Every joint carries `motion["fr_rig"] = "<rig uid>:<key>"`.

**Leaders** – the only ones that take a value:

| Key | Value |
| --- | --- |
| `steer` | rad, + = left: the angle of a bicycle's front wheel with the same wheelbase. Each steered wheel gets its own angle from it. Missing when nothing steers |
| `<n><side>.roll` (`1L.roll`) | rad, + = forward. No limits |
| `<n><side>.travel` | m the wheel stands higher against the body than in the CAD, within the joint's limits. Missing at `NONE` |

`<n>` = the axle's number from the front, from 1. Everything else (arms, upright, damper, tie rod, rack, track rod, steering
wheel) **follows**: never write it. A wheel already turned by a joint of the user's own keeps that joint; its direction
may be the other way: write rolls with `vehicle_rig.set_roll(scene, rig, key, rad)`, or multiply by
`vehicle_rig.roll_sign(joint)`.

## 3. Driving (0846c)

```python
spec = vehicle_rig.spec(rig)
V.steer_of(spec, curve)            # the Steer joint's value for a way's 1 / R (+ = left), at the turning line
V.turn_line(spec)                  # x of the point that follows the way: the middle of the axles that do not steer
V.largest_steer(spec)              # the Steer joint's limit
M, rolls = V.roll_step(spec, steer, ds)   # drive ds metres: the vehicle's 4 x 4 move in its own frame, {roll key: rad}
F = vehicle_rig.frame(rig)         # 4 x 4: vehicle frame -> top's own coordinates
```

**Sliding:** steered wheels and the axles on the turning line roll clean. An axle that does not steer and stands off that line (a
tandem, a 4-axle vehicle with one steered axle) is dragged sideways in a curve by `|curve * (axle_x - turn_line)|`; the check says how much.
With four or more axles, the finder proposes the first two as steered when they stand close together. A steered wheel's centre swings round its king pin
(`V.wheel_turn(spec, axle, side, curve)` → turn, direction, centre). The numbers hold at the CAD height of the wheels.

A path's drive keys three things: the **top object** (new basis = `basis @ F @ M @ F.inverted()`), `steer`, and every roll.
Rolls of a curve are exact per piece of constant curvature; add up pieces. Backwards = a negative `ds`.
"Try it" does the same by hand; `vehicle_rig.back_to_start(scene, rig)` puts it back – call it before you key a path.

## 4. The ground (0847c)

`<n><side>.travel` sets a wheel's height against the body; its limits are the reach that was worked out (it can be shorter
than asked). `V.centre(side)`, `V.radius(side)` = wheel centre and tyre radius in the vehicle frame; the tyre touches at
`centre - (0, 0, r)`. Pitch, roll and height of the body = the top object, as in 3.

**The ride** (`blender/vehicle_ride.py`, sums `core/vehicle_ride.py`, ground `core/vehicle_ground.py`). `ride` is a hook of
`drive.BAKE_HOOKS`: at Build it reads the drive's keys (where it goes), replaces height and lean of the thing, keys every
`<n><side>.travel`, and lets it come to rest after the drive. It runs for "Leans with it" when one made vehicle hangs under the
thing; a kind of its own calls `vehicle_ride.ride(k, b, item, ob, track, f0)` after its keys. It writes neither Steer nor the rolls: `vehicle_drive` (0847g) does, after it.

- `vehicle_ride.AFTER.append(fn)`, `fn(k, scene, rig, ride, f0)` = called with the finished ride. `vehicle_ride.LAST[rig.uid]` = `(f0, ride)`.
- `ride.place` (n, 4, 4) the vehicle frame in the world; `travel[key]` m; `load[key]` = how much of the wheel's weight at rest it
  carries (0 = in the air) – for tracks and dust (0847e); `rolled[key]` m over the ground – divide by `V.radius` for a roll;
  `pitch`, `roll` rad; `tail` = rows after the drive's end; `notes` = sentences for Build.
- The text of a vehicle gets `"ride": {"class", "load", "firm", "lean", "stabiliser"}`, each only when changed; a preset may write
  `class` (CAR, TRUCK, CRANE, FORKLIFT) and `stabiliser` (0 … 1).
- **Tyres (0847e):** `"ride": {"tyres": "HARD" | "NORMAL" | "SOFT"}` (missing = round) – `vehicle_tyres.put(rig, pressure)`. Then the vehicle stands lower by
  `ride.squash` m (what its tyres give standing still) and `ride.contact[key]` = `(reach (n,), up (n, 3))`: hub to ground square to the ground, and
  the ground's normal in the world. `r - reach` = how deep the tyre is pressed in. The tyre parts carry the modifier `FR tyre` while an animation is built.
- **Motion blur (0847e):** the step's `drive_blur`; `vehicle_blur.apply(scene, f)` before a picture is rendered by anything new that renders a film.
- **The wheels' turning (0847g):** `vehicle_drive.turn_wheels` is the last hook of every kind (`BAKE_HOOKS`). It reads the thing's keys as they are by then, and
  the `.travel` joints' – so whatever a hook before it does to height, lean or place is in the rolls; a new hook goes before it
  (`insert(0, …)`), never after. `core/vehicle_roll.rolled(place, plan, key, values, r)` = one wheel's angle per picture from the vehicle frame's places.
  `vehicle_drive.vehicle_of(scene, thing)` = the vehicle a thing *is*; `drive.MEASURES` / `MODELS` make it drive with its own axles.
  `vehicle_rig.AFTER_SET_UP.append(fn)`, `fn(scene, rig, had)` = called when a vehicle was set up.
- **A cab on springs of its own (0886):** `"cab": {"parts", "links", "kind": AIR | COIL | RUBBER, "at" (middle of its springs), "pivot", "up": [down, up] m, "nod", "lean",
  "tilt" rad, "hatch": {"parts", "at", "far"}, "mirrors": {"L" | "R": {"parts", "at", "on": <the door's part>}}}`; missing = the cab is part of the body. Joints, all moved by
  themselves: `cab.up` > `cab.nod` > `cab.lean` > `cab.tilt` (carries the cab) > `cab.hatch`, `cab.mirror.L` / `.R`; the steering wheel rides on `cab.tilt`. `"ride"` gets `cab_firm`
  and `idle`. `vehicle_cab.bake(k)` keys them after ALL steps, from the thing's final keys, only for a thing in `k.rides`; a step on one of the first three takes the cab over.
  Ready move: `vehicle_cab.tilt_moves(scene, rig, up)` = [(joint, value, seconds, starts at)], `vehicle_cab.in_the_way(scene, rig)` = names.
- Ground: every mesh `ground_drag.Ground` sees, props too (a speed bump), and the terrain through `vehicle_terrain.feel` (0847d).

**The terrain** (0847d; `core/terrain_marks.py`, `blender/vehicle_terrain.py`). `terrain_marks.height(t, x, y)` = the terrain + its potholes and
ruts + its kinds' own unevenness; `marks` = holes and ruts only (m, 0 or below, ridges above). `vehicle_terrain.write(scene)` draws the fine
ground under every drive of a made vehicle (called by the ride); `add_holes`, `add_ruts`, `fill` = one change each. `grip(ground, x, y, z)` =
share of a dry road's grip. `ford(t, xy, z)` = (depth m, place) of the water wheels at those heights go through – 0862d starts here.

**A road** (`core/road_way.py`, `blender/drive_road.py`). A drive's `extra["road"]` = the route: `{"road", "dir", "from", "turns", "to", "made"}`.
`road_way.walk(t, route)` → `Way` (dense line, `exits` to choose); `drive_road.add(scene, ob, route)` = a drive on it. A lane that changes a
drive's points itself lets the route go (`drive_road.own` compares them with `made`).

## 5. Coupling (0847b)

`"coupling": {"kind": "FIFTH_WHEEL" | "TOW_BALL" | "EYE", "at": [x,y,z], "part": "…"}` on the vehicle that pulls,
`"hitch": {"at": […], "part": "…"}` on the one behind: kept as they are by 0847a, read by 0847b.

**Crab (0847b).** `"crab": rad` = the largest crab angle, only when every axle steers (`V.crab_most`; else 0). Then the plan has a second leader
`"crab"`, and per steered wheel a joint `<wheel>.crab` on `<wheel>.steer`, about the same king pin; the upright and the wheel ride on it. The body's way slants by
the angle: `V.roll_step(spec, steer, ds, crab)`. One of the two alone is exact. Both at once: the wheel's angle is the sum, `V.crab_slip` says how far off
its way it stands (a few degrees). `drive_car.from_rig` takes `crab` too; a drive keys `"crab"` beside `"steer"` (0847f, `vehicle_drive._steering`) wherever its track slides (`Track.v`).

**Speeds (0847b).** `"speeds": {"top", "back", "acc", "dec"}` in m/s and m/s²; missing = the preset of its class (`vehicle_presets.speeds_of`).
`drive_car.from_rig` applies them. They change no joint (no "Set it up again").

**Steering modes (0847b).** `"steering": {"mode": "ROAD" | "SITE", "road": n, "crab": rad}`, only on the all-terrain cranes: ROAD = the first n axles steer,
SITE = all, with crab. `vehicle_presets.set_mode` makes the joints again: a joint kept in Python is gone after it.

**Presets (0847b).** `core/vehicle_presets.py`: `.frvehicle` files; `blender/vehicle_presets.py`: `presets()`, `look`, `use`, `save`, `ready` (a crane). A file in
`fresing_render/data/vehicles/` is in the list by itself; 0836's vehicles carry their own text and need none.

**Trailers (0884c).** Three more fields, all optional: `"turns_about"`, `"dolly"`, `"legs"`, and `"hitch"` has a `"kind"` too: `tasks/0884/COMBO-API.md`.

## 6. What keeps it

A model update finds the parts again by ID, works the points out again when they moved, and names a wheel that is gone.
Copy and paste brings the whole rig when all its parts are in the copy. Remove takes it along.
