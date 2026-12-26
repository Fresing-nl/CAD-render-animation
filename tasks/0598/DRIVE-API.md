# DRIVE-API – one drive / path tool for everything that drives

**Version 3 – 22 Dec 2026: section 18 holds wherever it differs from the sections before it.**

**Version 2 – 10 Dec 2026 (end of study 0598).** Version 1 was written before the measurements; this version has
what they settled (the change list is at the bottom; changed places are marked **v2**). Numbers: the study's report
(`tasks/0598-study-vehicles-round-2.md`), measured with the prototype in `tasks/0598/proto/` (`drivecore.py` = this
note as code, `measure_drive.py`) and `tasks/0598/curves/` on a 4-core web machine.
Readers: study **0597** (vessels – it designs its vessel model and controls *behind* this interface), the lead (build
briefs of the Vehicles and Sea lanes), later the build task of the shared drive core.

Sources merged here: 0306's recorder (`tasks/0306_proto/drive.py`, cars) and 0312's seven-point list + its
`tools/vessels_proto/drive.py` (vessels). Nothing here is app code yet; names are proposals for the build.

## 1 · The idea in five lines

1. **One tool** – "Drive" – records, smooths, edits and follows paths for anything that moves over a surface:
   car, truck (+ trailer), crane on wheels, forklift, tracked machine, vessel.
2. The tool knows **nothing about wheels or water**. Each kind plugs in a small **motion model** (how the thing
   answers its controls on the plane) and a **controls map** (what each key / stick does).
3. A drive is stored in **one editable form**, whoever made it (drawn or driven): path points, speed keys along the
   path, and a **heading channel off the path** (crab) – plus waits and reverse pieces.
4. At Build the tool turns that form into a **track**: one row per frame on the flat plane (x, y, heading, speeds,
   controls). That is "the **real line**" – it is drawn beside the path wherever the thing cannot follow the path as
   drawn.
5. **Each lane adds its own third dimension to the track:** Vehicles = wheels on the ground, suspension, pitch / roll;
   Sea = heave / pitch / roll from the waves the vessel meets. The drive core never does that.

```
 keys / game controller ─► controls map (per kind) ─► motion model (per kind) ─► samples 30 Hz ─► fit ─┐
                                                                                                        ▼
 clicks on the ground ──────────────────────────────────────────────────────────────────────► DRIVE (editable form)
                                                                                                        │ plan (at Build,
                                                                                                        ▼  and live while editing)
                                 the lane's own part  ◄── TRACK: per frame x, y, heading, u, v, r, controls
                 Vehicles: ground height, ride, wheels            (= the real line, drawn beside the path)
                 Sea: waves met, heave / pitch / roll
```

## 2 · Files (proposal for the build)

| File | What | Owner |
| --- | --- | --- |
| `core/drive.py` | samples, controls, the model protocol, recorder, the editable form, `fit`, `plan`, `redrive` – no Blender, no kind | Drive core (the API piece, built first) |
| `core/drive_curve.py` | the path curve: points → length, point, heading, curvature | Drive core |
| `core/drive_models.py` | the registry of kinds (`register(kind, model class, controls map)`) + the simplest model "glide" for tests | Drive core |
| `core/drive_car.py` | models: car / truck / forklift (rear steer) / all-wheel steer + crab / tracked (skid steer) | Vehicles lane |
| `core/drive_vessel.py` | the vessel's 3-way model, its controls map, its pilot | Sea lane (0597 designs it) |
| `core/gamepad.py` | XInput through ctypes (Windows only) → the same four axes | Drive core, own task (independent review) |
| `blender/drive.py`, `ops_drive.py`, `ui_drive.py` | stored drives, the modal live drive, drawing of path / real line / handles, the "Drive" step | Drive core |

A kind is added by registering a model – the core's files are not edited for a new kind (study 0585's rule).

## 3 · Units and frames

- SI inside: metres, seconds, radians, m/s. Shown through `core/units.py` (km/h, mph, knots – a kind names its usual
  speed unit).
- World: Blender's, z up. **Heading** = angle of "ahead" from +x, anticlockwise seen from above, radians, unwrapped
  (never jumps by 2π inside a track).
- The **reference point** is the point of the thing that the path goes through and that (x, y) of a sample means.
  The model names it: car / truck = middle of the rear axle (it does not slide sideways); forklift = middle of the
  front (load) axle; tracked = middle between the tracks; **vessel = the pivot 0597 picks (midship or its turning
  point – 0597 says which)**. `model.reference` gives its place in the thing's own frame, so the app can put the root
  object.
- Body speeds: **u** ahead (+ forward, − astern / reverse), **v** sideways (+ to the left / port), **r** yaw rate
  (+ anticlockwise).

## 4 · Samples

One row per 1/30 s **of the model's own clock** (not per timer tick – ticks are irregular):

| Column | Meaning |
| --- | --- |
| `t` | seconds since the drive started |
| `x`, `y` | the reference point, world metres |
| `heading` | rad, unwrapped |
| `u`, `v`, `r` | body speeds (m/s, m/s, rad/s) |
| `go`, `steer`, `side`, `spin` | the four control axes **after** the controls map (what the model was given), each −1 … 1 |
| `flags` | bit set: 1 = reverse gear, 2 = stop-and-hold, 4 = fine |

`speed` asked for by 0312 = `hypot(u, v)`; 0306's steer angle is the model's own state and is recomputed from the
curve at Build. A float32 array (n × 11). A kind may add columns after these; the core ignores them.

## 5 · Controls

Four axes and three buttons, the same for keyboard and controller. **What a key does to an axis is set per kind**:

| Behaviour | Meaning | Example |
| --- | --- | --- |
| `pedal` | the axis follows the key while held and falls back to 0 when let go (rates per kind) | a car's throttle and brake |
| `lever` | a press moves it one notch (10 %), held = 40 % a second; **it stays** when let go | a vessel's throttle lever, a tracked machine's travel lever |
| `return` | goes towards the key's side while held (rate-limited), **returns to the middle** when let go | steering wheel, helm |
| `hold` | on only while held | sideways thrust, spin |

| Axis | Keys (default) | Car / truck / forklift | Crane on wheels | Tracked | Vessel |
| --- | --- | --- | --- | --- | --- |
| `go` | Up / Down | `pedal`: Up = throttle, Down = brake; Down held at a standstill = reverse | as car | `lever` | `lever` (Up / Down, stays) |
| `steer` | Left / Right | `return`, less lock at speed | as car | `return` | `return` (helm) |
| `side` | Q / E | – (not offered) | `hold`: crab steering (all wheels the same way) | – | `hold`: slide on the thrusters |
| `spin` | A / D | – | – | `hold`: tracks against each other | `hold`: turn on the spot |
| button `stop` | Space | brake to a stop | brake to a stop | stop | lever to 0 **and hold the place** (DP) when the vessel has it |
| button `fine` | Shift | half rates | half | half | half |
| button `mark` | Enter | ends the take | | | |

- A kind that does not use an axis does not list it: its keys do nothing and the help line does not show them.
- Game controller: left stick x = `steer`, right trigger / left trigger = `go` up / down (pedal kinds: throttle /
  brake; lever kinds: lever up / down), right stick x = `side`, right stick y or the bumpers = `spin`, A = `stop`.
  Dead zone and curve in the core (`stick()` of 0306). A stick gives the axis directly (`analog`), with a light filter.
- `controls_map.tick(held_keys, pad_state, dt) -> Controls(go, steer, side, spin, stop, fine)` – pure, so a test can
  play a list of `(t, "press" | "release", key)` like a person at the keyboard (both prototypes did this).
- The keyboard alone must be fully usable: every axis has keys; the controller only makes it smoother.

## 6 · The motion model (what a kind plugs in)

```python
class Model:                      # one instance = one preset's numbers (a "Test car", a "Tug")
    kind: str                     # "car" | "truck" | "forklift" | "crane" | "tracked" | "vessel" | …
    axes: dict                    # axis name -> behaviour + rates, see 5 (missing axis = not offered)
    reference: tuple              # the reference point in the thing's own frame (x ahead, y left, z up), metres
    speed_unit: str               # "km/h" | "kn"
    follows: str                  # "exact" | "piloted"  (see 8)

    def start(self, x, y, heading, u=0.0) -> State: ...
    def step(self, state, controls, dt) -> State: ...      # dt <= 0.02 s; pure and deterministic; no Blender
    def limits(self, u) -> Limits: ...                     # at forward speed u, see below
    def pilot(self, state, target) -> Controls: ...        # only for follows == "piloted"
```

- `State`: `x, y, heading, u, v, r, t` + `own` (a dict the model keeps for itself: steer angle, gear, lever, rudder
  lag …). `step` returns a new State; the core calls it in sub-steps of at most 20 ms whatever the timer does (0306:
  a 6 Hz view lost a third of the way without sub-steps).
- `Limits`: `r_min` (tightest turning radius at this speed, m), `yaw_max` (rad/s, spin included), `steer_rate` (how
  fast curvature may change, 1/(m·s); 0 = no limit), `acc`, `dec` (m/s²), `u_max`, `u_reverse`, `v_side` (m/s; 0 = cannot
  slide), `can_spin`, `can_reverse`, `can_hold`.
- **The model moves on the flat plane only.** It never reads the ground or the sea. What the surface does to the
  plan comes in through `Surface` (9).
- `follows`: **"exact"** = the reference point stays on the path and the heading on the path's direction (wheels that
  do not slide: car, truck, forklift, crane, tracked); the model is used for the limits and for live driving.
  **"piloted"** = the thing is steered along the path by `pilot` through `step` and ends up *near* the path (a vessel;
  possibly a truck with a trailer). 0597's vessel is "piloted".
- `pilot(state, target)`: `target` gives the nearest path point, the look-ahead point, the planned speed there, the
  wanted heading-off-path there. 0312's line-of-sight steering + thrusters sharing the yaw is exactly this.

## 7 · The editable form – a `Drive`

What a project stores (the user's work – everything else is rebuilt):

```
Drive
  name, kind, preset                  which model
  object                              the thing's root
  pieces: [Piece]                     in the order driven
  made = "drawn" | "driven"           (driven: fitted from a recording)

Piece
  points      n x 2 world metres      what the user drags; the curve goes THROUGH them
  start_dir, end_dir                  optional unit vectors: how the curve leaves its first / reaches its last point
  reverse     bool                    driven backwards / astern
  closed      bool                    a loop (a circle track, a patrol)
  wait        seconds                 standing still before this piece starts
  speed_keys  [(at, speed m/s)]       between keys the speed changes at a steady rate (v2); none = cruise with ramps
  heading_keys [(at, angle rad)]      heading OFF the path's direction (+ = nose to the left); none = along the path
  from_road                           optional: the road it was taken from (terrain O3) – then points follow that road
  samples                             the raw recording of a driven piece – kept until the piece is edited (v2, below)
  helpers                             v2: hidden points the tool adds itself (see "The curve")
```

- **`at` is a place on the path counted in path points: point index + share of the way to the next point** (2.25 = a
  quarter of the way from point 2 to point 3). Moving a point moves only the keys next to it; adding a point renumbers.
  (0306 stored a share of the whole length, 0312 metres – both shift every key when one end of the path is edited.)
  **v2 – measured** on a 205 m path: after dragging a far point 8 m, adding a detour of two points or deleting a
  point before it, a key stayed within 0.01–0.07 m of its place on the ground; stored as metres from the start it
  moved 1.8–27 m, as a share of the length 0.35–5.2 m. (Dragging the key's *own* neighbour point 3 m moves the key
  1.9 m with it in all three ways – as wanted.) Settled: `at`.
- A direction change (a 3-point turn) or a stop is a **new piece**: a piece never changes direction inside.
- **Heading channel off the path** – the third channel 0312 asked for: a vessel crabbing on DP, sliding sideways onto a
  quay, spinning on the spot (a piece of length ~0 with heading keys over *time* – see `spin_piece` below), and for
  wheels: an AT crane in crab steering. Kinds without `side` / `spin` never get heading keys.
- `spin_piece`: a piece whose points are one place; its keys run over seconds instead of along the path (turn on the
  spot, hold on DP for 20 s).
- **The curve (v2 – settled): a C2 cubic spline through the points, knots by chord length** (0306's), for every
  kind. Measured (`tasks/0598/curves/`): on the same 8 clicks the steering angle jumps 12.05° at a point with
  centripetal Catmull–Rom and 0.29° with C2 (steering rate at 30 km/h: 1,108 against 25 °/s); a recorded drive fitted
  with C2 keeps the driver's own steering rate (40 against 44 °/s driven; Catmull–Rom 1,111) and needs the fewest
  points; a vessel steered by its pilot ends up on the same track whichever curve (≤ 2.3 m apart while it is 16–64 m
  off the path), a thing put exactly on the curve gets steps of 4.5–10 °/s in its turn rate with Catmull–Rom and none
  with C2. Dense curve of 8 / 30 / 200 points: 0.4 / 1.4 / 10 ms. Clothoids and a local quintic were tried and dropped
  (iterative, failed on 33 of 200 wild click sets; no gain). **Camera and walk paths keep their Catmull–Rom**
  (`core/camera_path`) – nothing measured speaks for changing them.
  What C2 costs, and what the core does about it:
  1. **It bows off a straight beside a short span** (up to 1.72 m on a long straight into a tight corner). The core
     adds hidden **helper points** on a span more than 2.5 x as long as its neighbour (three per end; 9.5 cm left); they are
     never shown or dragged and are worked out again at every edit.
  2. **A corner comes out tighter than clicked** (three clicks on a 6 m radius → 3.6 m at the tightest): the too-tight
     warning (`Curve.too_tight(r_min)`) is part of the drawing, with the place marked.
  3. **It is global**: dragging a point moves the curve a little 2–3 points away (> 1 cm over 3 points, Catmull–Rom
     2). Editing one point is fine; **joining a re-driven stretch needs pins** (12).
  The core hides the curve: `drive_curve.Curve(points, start_dir, end_dir, closed)` → `.length`, `.point(s)`,
  `.heading(s)`, `.curvature(s)`, `.locate(xy)`, `.too_tight(r_min)`, `.at_to_s(at)` / `.s_to_at(s)`.
- **The raw recording stays with a driven piece until that piece is edited (v2 – settled, and it is played):**
  an unedited take is **played back from its samples, by its own clock** – the thing does exactly what was driven,
  for every kind, standing still and turns on the spot included (measured: 0.0 m apart at the same moment, the full
  duration; also a piloted vessel). A `Drive` keeps the whole take (`recording`) while none of its pieces is edited;
  when one piece is edited the other pieces keep their own slices. Only when the user edits the piece (a point, a key) does the form
  above take over, and the recording is dropped. Why: the fitted form holds the *line* within the tolerance (car
  47 mm, truck 83 mm, tug 0.87 m) but not the *moment* – the same moment is 0.1–0.7 m off on average for wheels
  (2.2 m at worst, car) – and a piloted vessel that follows its own fitted path again is 3.3 / 7.2 m off on average
  (tug / PSV, 14 / 22 m at worst) and 27–60 % slower, because the pilot is more careful than a person at the keys.
  Size in the project: 30 rows a second x 11 float32 = 1.3 kB a second (car, 37 s: 49 kB, 20 kB packed; PSV, 7 min:
  605 kB, 259 kB packed) against 0.4–0.5 kB for the form. Stored packed (zlib) as one array per piece.

## 8 · From a Drive to a track – `plan`

`plan(drive, model, fps, surface=None) -> Track` – at Build, and live (in a thread or in steps) while the user edits:

0. **v2:** a driven piece that still has its recording is played from its samples (7); the rest below is for drawn
   and edited pieces.
1. Curve per piece; speed wanted = the speed keys (or cruise). **v2:** between two keys v² runs in a straight line
   over the distance (a steady acceleration – a straight line in v gave seconds of drift on a 40 s drive), never below
   0.05 m/s while moving.
2. **Speed planner:** lowered where the model's limits say so – a bend tighter than `r_min(u)`, curvature changing
   faster than `steer_rate`, the grip the surface gives, then back-propagated with `dec` so the thing slows *before*
   the bend, forward with `acc`, a stop at a piece's end.
3. **exact** kinds: place = the curve at the distance driven, heading = the curve's direction + the heading keys.
   Where the curve is tighter than the thing can turn at any speed, the steering is clamped and the track **leaves
   the path** there (the real line).
   **piloted** kinds: `pilot` + `step` from the start state to the end; the track is wherever the model went.
4. `Track`: arrays per frame – `t, x, y, heading, u, v, r, go, steer, side, spin`, plus per piece `s` (distance
   along), `off` (distance from the path, m) and `notes` (plain sentences: "54 % of the path bends tighter than the
   PSV's 149 m turning radius: slowed to 2.5 kn there").
5. **The real line** = the track's (x, y). The app draws it beside the path where `off` is more than a tolerance
   (per kind: car 5 cm, vessel 0.5 m), with the note at the worst spot. Where they agree only the path is drawn.

The same `plan` gives the duration of the Drive step on the time line.

**v2 – measured cost** (4-core web machine): a car's 241 m in 3 pieces: 5 ms; the 1 km round: curve 11 ms + speed
plan 25 ms; a piloted tug's 1,059 m: 1.4 s, a PSV's 1,893 m: 5.1 s (the model stepped at 20 ms – 0597's to make
faster or run in steps). A note the plan gives on a drawn 155 m path: "bends slow it on 81 % of the way, down to
24 km/h (asked 54)".

## 9 · The surface – what the lanes hand to the plan and take from the track

```python
class Surface:                               # all optional; world metres; arrays in, arrays out
    def height(self, x, y): ...              # m
    def normal(self, x, y): ...              # unit vector (slope)
    def kind(self, x, y): ...                # ground kind id -> grip (and dust / spray later)
    def flow(self, x, y, t): ...             # m/s over the ground: a current (vessels); none on land
    def prepare(self, xy, margin): ...       # v2: "a thing will pass along these points" – see below
```

- **v2 – `height` must include everything a wheel feels**, not only the terrain's grid: the terrain's own heights
  (0.5 m cells) + the ground kind's roughness + bumps, potholes and ruts (stamps and props with their height).
  A 0.5 m grid alone gets a 0.9 m speed bump wrong by 41 mm. `prepare` lets the surface fill **fine tiles** (6.4 m
  tiles at 5 cm) under the corridor once, so the per-wheel lookups are an array read (0.1 µs a point against 1.2 µs
  direct and 21 µs by a ray): the 1 km round filled 334 tiles (22 MB) in 2.0 s. The study's interface note for the
  terrain briefs (0571's O1 / O3 / O9) is in the report.
- **v2 – the Vehicles lane's ride on a slope:** the track's place is turned onto a **carrying plane** through the
  wheels' ground points (smoothed over 0.15 s) and 0306's ride (springs, dampers, tyres) runs only on what is left –
  the unevenness – with gravity along the slope. (0306's ride fed with terrain heights directly pitched the car 9°
  and sank its wheels 12 cm on a 6 % road.) `tasks/0598/proto/ride_terrain.py`.

- Vehicles: `height` / `normal` / `kind` from the terrain (0571's tiles) or any mesh; the plan uses the slope for the
  speed along the surface and `kind` for grip in bends; the ride solve (wheels, suspension) is the Vehicles lane's own
  pass over the finished track.
- Sea: `flow` = the current; the track's place is over the ground, the model's speeds are through the water. Waves
  **do not steer** the vessel in this tool; the Sea lane reads the waves at the track's places and adds heave / pitch /
  roll (0597's part: encounter frequency and so on).
- No surface given = a flat plane at z = 0 (tests, the live drive's first version).

## 10 · Recording a drive – live

- A modal operator on a timer. Every tick: `dt` = real time since the last tick (capped at 0.5 s: a hitch is not
  caught up); `controls_map.tick`; `model.step` in sub-steps ≤ 20 ms; the recorder writes a sample whenever the
  model's clock passes the next 1/30 s; **only the thing's root object is moved** (no suspension, no waves solved
  live); a thin line shows the way driven so far.
- The keys are read as held state (press / release events; Blender sends each once – measured in 0306).
- Esc = throw the take away; Enter = keep it → `fit`; Backspace = back 5 s and go on from there.
- The view's frame rate is the limit, not the model (0.1 ms per simulated second for a vessel, less for a car).
  A camera that follows the thing while driving is part of the tool (chase view from behind / top view).

## 11 · From a recording to a Drive – `fit`

`fit(samples, model, tol=None) -> Drive, report`:

1. Split into pieces where the direction changes or the thing stands still (a twitch under 0.3 m is dropped).
2. Per piece: resample every 10 cm (vessels: 1 % of the length), smooth the tick jitter, then **as few points as keep
   the curve within `tol`** of the driven line – and never tighter than `model.limits().r_min`.
   `tol` default per kind: car 5 cm, truck 10 cm, vessel max(0.5 m, 3 % of its length). **v2:** a vessel's points
   are at least 0.15 x its length apart (at a full length the fit missed its tolerance: 2.7 m against 0.96 m).
3. Speed keys (**v2**): as few as keep the speed within 2 % of the kind's top speed (the v² rule of 8), then scaled
   so the piece lasts exactly as long as it was driven.
4. Heading keys (only kinds with `side` / `spin`): heading minus the path's direction, within 1.5°; zero where the
   thing barely moves.
5. `report`: points, keys, largest and mean distance from the driven line per piece – shown to the user
   ("142.6 m → 22 points, within 25 mm").

**v2 – measured** (simulated keys through each kind's model; fit time on the web machine):

| Kind | Driven | Pieces | Points | Keys (speed + heading) | Line within (max / mean) | Fit |
| --- | --- | --- | --- | --- | --- | --- |
| Car | 241 m | 3 | 43 | 14 + 0 | 47 / 16 mm | 83 ms |
| Truck | 167 m | 4 | 43 | 16 + 0 | 83 / 12 mm | 58 ms |
| Rear-steer (forklift-like) | 62 m | 6 | 30 | 24 + 0 | 26 / 12 mm | 22 ms |
| Crane carrier, crab steering | 283 m | 2 | 39 | 12 + 22 | 94 / 15 mm | 189 ms |
| Tracked (skid steer, spins) | 37 m | 2 | 10 | 15 + 21 | 99 / 33 mm | 10 ms |
| Tug (piloted) | 1,059 m | 1 | 37 | 18 + 51 | 0.87 / 0.15 m | 1.0 s |
| PSV (piloted) | 1,893 m | 1 | 19 | 14 + 24 | 1.78 / 0.44 m (tolerance 2.55) | 0.6 s |

The same code fitted all seven; only the model and its tolerance differ. "Line within" is the fit's own report; the
independent check measured against the raw samples: car **62 mm** (its 6.8 m full-lock reverse piece misses the 50 mm
tolerance), truck 82, rear steer 41, crane 93, tracked 97 mm – see 17 for why and what the build does about it.

## 12 · Re-drive a stretch – `redrive`

`redrive(drive, piece, at, samples) -> Drive`: the user clicks a place on the path, the thing is put there with the
track's state at that place (speed, heading, the model's own state) and the live drive starts. When the take ends:
- if the new line came back to the old path (within a kind's join distance and 20° of its direction) the old path is
  kept from there on and the two are joined over one join length (no kink: the curve is fitted across the join);
- else everything after `at` is replaced.
Keys outside the re-driven stretch keep their places (that is why `at` counts in path points).

**v2 – pins.** Because the curve is global, the kept parts of the old path moved when a stretch was replaced: by
22 mm before the cut and 1.23 m after the rejoin. `redrive` therefore adds two **pin points** taken from the old
curve on each kept side of a joint (in the first ~8 m): with them the old path moves 4 mm before the cut and 94 mm
after the rejoin (10 mm when the new take ends somewhere else). Pins are ordinary points the user can delete.
A re-drive takes 31–50 ms. The re-driven stretch keeps its own recording; the pieces beside it count as edited.

## 13 · Drawing and editing (what the user sees – the same for every kind)

- Draw: click on the ground (or the water) → points; the curve shows at once; Enter ends. Drag a point, click the line
  to add one, X deletes. Speed keys and heading keys are dots **on the path** with a small label (36 km/h, 8 kn,
  "15° to port"); drag along the path, wheel = value.
- The real line and its notes beside the path (8). A ghost of the thing at the mouse's place along the path.
- "Drive along this road": a terrain road's centre line becomes a piece (`from_road`), offset to its lane.
- Lists and numbers through the usual panels; all numbers through `core/units.py`.

## 14 · On the time line

A **"Drive" step** (a step kind of study 0585's registry, 0585g): duration from `plan`; its bake writes the root's
keys per frame and calls the lane's hook for the rest (`drive.BAKE_HOOKS[kind]`: Vehicles = ride + wheels; Sea = the
waves met). Lead motions, cameras that follow, the clash check and the 3D page read keys as today.

## 15 · What 0597 (vessels) does with this

1. Write the vessel as a `Model` (6): `step` = 0312's 3-way model on today's presets, `limits(u)`, `pilot` = its
   line-of-sight follower, `follows = "piloted"`, `reference` = the point it wants the path to go through.
   **v2 – what this study measured with 0312's model and pilot behind this interface (for 0597 to improve):**
   a tug on a drawn 155 m x 8 path: 2.8 m off on average, 16 m at worst; a PSV on a path 9 % tighter than its 149 m
   turning radius: 19 m on average, 70 m at worst – the real line and its note matter most for vessels. A recorded
   vessel drive is exact as long as it is not edited (7); once edited, the pilot decides how close it stays.
   The curve kind makes no difference for a piloted vessel (7).
2. Its controls map from the table in 5 (lever that stays, helm that returns, Q / E, A / D, Space = stop and hold).
3. Say what it needs in `Surface.flow` (current) and what the Sea lane's bake hook reads from the `Track`.
4. Where this note does not fit a vessel (towing a barge, two vessels in formation, a vessel following another
   thing's track, speed keys in time instead of along the path for DP work …): write it in 0597's "For the lead" and it
   is merged here – never a second recorder.

## 16 · v2 – what the prototype covers and what it does not

`tasks/0598/proto/drivecore.py` implements sections 3–9, 11 and 12 (no Blender): models car / truck / rear-steer /
crab / tracked + 0312's vessel behind `Model`, `fit`, `plan`, `redrive`, the helper points and pins.
`measure_drive.py` runs every kind through play → fit → plan and writes `tasks/0598/out/drive.json`.
Not prototyped: the live modal drive in Blender for this API (0306's and 0312's own live drives ran in the real app),
the `lever` / `hold` behaviours' feel on a real keyboard, the game controller (Windows only), `closed` pieces,
`spin_piece` editing, `Surface.flow`. **A truck with a trailer stays "exact"**: the trailer is a follower worked out
from the truck's track (1,488 frames in 9 ms), not a piloted kind.

## 17 · v2 – what the independent check found, as rules for the build

An agent that did not write `drivecore.py` checked `fit` / `plan` / `redrive` with its own code and tried to break
them (`tasks/0598/check/`; `repro.py A` … `N` reproduces each fault in seconds – **they are V0's first tests**). It
confirmed the numbers of 7, 11 and 12 and found the faults below. Two were fixed in the prototype (an unedited take
is played by its own clock; an empty take gives an empty track with a note). The rest are rules for the build:

| # | Found in the prototype | Rule for the build |
| --- | --- | --- |
| 1 | **Crab steering breaks the edited form.** Where the crab angle changes at low speed the *path* bends tighter than the turning circle (R 4.0 m against 6.7), `plan` falls back to its clamped follower and leaves the driven line by 0.49–0.85 m and 13°. Heading keys were forced to 0 "where it barely moves": a machine that stops while crabbed swings 20° in its last 0.3 m. | For a kind with `side`, the too-tight test and the limits apply to the **heading's** turn (path direction + heading-off), never to the path's own curvature. Heading keys **keep their value** through a standstill. |
| 2 | **Slow work loses its timing.** Speed keys within 2 % of the *top* speed (0.5 m/s for the car): creeping at 0.25 m/s for 20 s, then driving off, came out 5.1 s and 13.4 m wrong at the same moment. | Speed keys are fitted **on time**: every place on the path is reached within 0.1 s of when it was driven (and the piece's duration matches). |
| 3 | **Slow or on-the-spot motion is dropped.** Under 0.05 m/s counted as standing (a crawler on one lever notch, 0.048 m/s: 0 pieces); a turn on the spot was stored nowhere (25° wrong between two pieces); the track had no rows while waiting and pieces sat off the frame grid. | "Standing" is per kind (a share of its slowest working speed, and only with no yaw); a turn on the spot is a **spin piece** (7); the track has **one row per frame from the first to the last frame**, waits included; a piece's ends are not cut to whole frames. |
| 4 | Full-lock starts: the fitted path came out tighter than the turning circle over ~0.2 m at its start (truck 6.35 m against 6.72), so the clamped follower took over and ended 0.46 m and 10° off. | The fit's "never tighter than `r_min`" is enforced at the ends too (the end direction's curvature is part of the fit); the follower's steering rate is the model's own. |
| 5 | **The fit checked its tolerance against the smoothed line** and the nearest curve vertex: it reported 46.8 mm where the raw samples were 61.7 mm off, and 25 mm on a dead straight. On a 3.4 km take it could never pass: 528 points, 1.5 GB, 5–7 s. | The tolerance is checked against the **raw samples**, point to segment; a long take is fitted in windows of a few hundred metres (memory and time then grow with the length, not its square). |
| 6 | Drawn paths: one click, a double click, or a piece under about 1 m crashed `plan`. | A path of fewer than two different points is refused when drawn; short pieces plan like any other. |
| 7 | `redrive`: a take that stays within 1 m of the old path never "rejoins" (the rest of the old path was thrown away); a take with a second piece (brake, reverse) lost that piece; a take that never moves crashed; a crabbing machine started the re-drive 20° off (the state at the cut ignored the heading keys). | Rejoin is looked for from the take's **end** backwards, not after it first leaves the path; a take's extra pieces are inserted as pieces; an empty take changes nothing; the state at a place includes the heading-off and the model's own state. With a sharp take the kept path before the cut moved up to 49 mm – pins on **both** sides. |
| 8 | Piloted kinds: the edited form's replay ignored heading keys and `reverse` (a tug sliding sideways was replayed bow first; astern replayed ahead). | `pilot`'s target carries the wanted heading-off and the direction (ahead / astern); 0597's pilot must follow both. (An unedited take is unaffected: it plays from its recording.) |
| 9 | Small: crab samples had `v` = 0 (the model wrote speed along the path into `u`); `fit` assumed the take starts at t = 0; a negative speed key was taken as positive. | Samples carry true body speeds; times are taken relative to the first row; speed keys are checked when set. |

What held up under the tester's stress: hitches of 0.3–1 s, a 2 fps view, ticks of zero or negative length, opposite
keys together, 10 s of standing in the middle, 30 shunts (30 pieces, none lost), three laps of the same circle,
full-lock reversing, a lever thrown from forward to reverse. No hang and no NaN in 56 cases.
Not checked by it: the Catmull–Rom curve kind, slope and grip in the plan, the speed planner of drawn paths beyond
crashes, the vessel pilot's quality, the trailer, closed pieces, frame rates other than 25 fps, drives beyond 3.4 km.

## 18 · v3 – the owner's picks and what a ship needs (22 Dec 2026, lead) – **read this before 5 – 12: where it differs, this section holds**

**Picks (0598, all ★):** bumps = props and strokes · curve = the C2 spline for every drive path, camera and walk paths stay · an unedited take plays exactly as driven · Xbox-type controller after the keyboard · car and truck first, then the all-terrain crane, trailer, forklift, tracked · tyres that squash · motion blur offered with one tick · start now, V0 – V10. **His note:** later also other controllers such as a steering wheel (he has a Logitech G920).

From `tasks/0597/r1/FOR-0598.md` (its point number in brackets):

1. **Reference point and `v`** (1): `v` is the sideways speed **at the reference point**. A vessel's is 0.375 of her length from the bow; it stays the same going astern.
2. **Heading keys of a piloted kind are written only where the driver used `side`, `spin` or hold** (2). Drift in a turn and crabbing into a current are the model's own, never keys.
3. **Current and wind** (3, 4): `Surface.flow(x, y, t)` and new `Surface.wind(x, y, t)`. `step(state, controls, dt, env)` with `env = (flow, wind)` at the thing; both default to none. The core adds `flow` to the place after every step, in `plan` **and** in the live drive; wind is the model's own affair. `pilot`'s target carries the flow.
4. **Samples and Track** (5, 6, 9): samples have **12** columns as listed in 4 (`flags` is the 12th). The Track also has `flow_x, flow_y`, and the controls **as applied** (`ap_go, ap_steer, ap_side, ap_spin`) beside those pressed: a crash stop shows full astern, not an idle lever.
5. **Flags** (16): bit 8 = cannot hold.
6. **`Target.to_end`** (7) = metres left in the piece. The planner brakes with a share of `limits(u).dec` (a vessel 0.5), never with a crash stop.
7. **`controls_map.tick(held, pressed, device, dt)`** (8): `pressed` = the presses since the last tick, so two quick taps in one slow tick are two notches.
8. **Spin piece with `hold`** (10): true = holds her place, false = lies still and drifts. "Be at point 4 at 14:32" is not built now.
9. **A lane may register a piece kind of its own** (11), such as "push on" at a turbine: `register_piece(kind, plan_fn)`. The core knows only drive, wait and spin.
10. **Followers** (12): `follows = "towed"` = a pure function of a leader's Track (hitch point, length). A truck's trailer and a towed barge are the same pass. `Piece.from_track(other, side, delay)` for two in formation.
11. **Astern** (13): `Limits.u_reverse` is its own number. Sharing the axes over thrusters (14) is the Sea lane's.
12. **Points are cleaned before any curve is built** (16): within 1 mm of the one before = dropped; not a number = refused in words; fewer than two different points = refused.

### Where the controls come from: a device, not "a game controller"

So that a steering wheel fits later without a change in the core:

- A **device** has a name, a kind (`keys`, `pad`, `wheel`), and `read()` → named raw values. The controls map turns them into the four axes. The core never names a make.
- An axis value says whether it is **a wish or a position**. A stick is a wish: the vehicle's own steering rate and its smaller lock at speed apply. A steering wheel is a **position**: the front wheels stand where the wheel stands, through the vehicle's steering ratio, without return-to-middle or the smaller lock; only the vehicle's largest steering angle and steering rate limit it.
- Throttle and brake are two values that can both be pressed; `go` = throttle − brake. A pedal may be reversed or not reach its end: the map has a rest value, an end value and a dead zone per axis.
- What a user set for a device (which axis does what, the ends) is **his, in the app's settings folder**, never in the project.
- A device that is pulled out: its axes go to 0 at once, the keyboard takes over, the take goes on.

### Settled since v2

- The curve is on `main` as `core/path_c2.py` (roads); `core/drive_curve.py` is made by 0839a around it. Nobody writes a third.
- Step kinds: one file in `blender/steps/` (0585g is merged). Terrain, stamps and roads are merged (0627, 0629a – c).
- Names: 0836 owns `core/vehicles/` and `blender/vehicles.py` (what a vehicle looks like). The rig is `vehicle_rig` (how it moves).

## Changes

- v1, 10 Dec 2026: first note. Open: the curve kind (7), `at` in path points (7), keeping the raw recording (7),
  whether trucks with trailers are "exact" or "piloted" (6).
- **v2, 10 Dec 2026 (end of the study):** the curve = C2 with chord-length knots, helper points, the too-tight
  warning (7); `at` confirmed with numbers (7); the raw recording is kept **and played** until a piece is edited (7,
  8); speed keys change at a steady rate (v² straight between keys), 2 % tolerance, duration matched (8, 11); a
  vessel's point gap 0.15 x its length (11); pins at a re-drive's joints (12); `Surface.prepare`, heights that
  include roughness and bumps, the carrying plane (9); the measured table per kind (11); trucks with trailers stay
  "exact" (16); the independent check's faults as rules for the build (17). Nothing in sections 3–6 (units, samples, controls, the model protocol) changed: what 0597 wrote
  against v1 still fits.
- **v3, 22 Dec 2026 (lead, after the owner's picks):** section 18 – the picks, the vessel's 16 points (0597), devices instead of "a game controller" (a steering wheel later), what is on `main` by now.
