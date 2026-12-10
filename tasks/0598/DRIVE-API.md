# DRIVE-API – one drive / path tool for everything that drives

**Version 1 – 10 Dec 2026 (early note of study 0598).** Written before the measurements; the parts marked
**(open)** are settled later in the study and this file is then updated (the change list is at the bottom).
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
  speed_keys  [(at, speed m/s)]       straight lines between keys; none = the preset's cruise speed with ramps
  heading_keys [(at, angle rad)]      heading OFF the path's direction (+ = nose to the left); none = along the path
  from_road                           optional: the road it was taken from (terrain O3) – then points follow that road
```

- **`at` is a place on the path counted in path points: point index + share of the way to the next point** (2.25 = a
  quarter of the way from point 2 to point 3). Moving a point moves only the keys next to it; adding a point renumbers.
  (0306 stored a share of the whole length, 0312 metres – both shift every key when one end of the path is edited.)
  **(open: checked in the prototype.)**
- A direction change (a 3-point turn) or a stop is a **new piece**: a piece never changes direction inside.
- **Heading channel off the path** – the third channel 0312 asked for: a vessel crabbing on DP, sliding sideways onto a
  quay, spinning on the spot (a piece of length ~0 with heading keys over *time* – see `spin_piece` below), and for
  wheels: an AT crane in crab steering. Kinds without `side` / `spin` never get heading keys.
- `spin_piece`: a piece whose points are one place; its keys run over seconds instead of along the path (turn on the
  spot, hold on DP for 20 s).
- **The curve through the points (open – settled by this study with measurements on a car and a vessel drive):**
  candidates C2 cubic spline (0306), centripetal Catmull–Rom (`core/camera_path`, 0312), others. The core hides it:
  `drive_curve.Curve(points, start_dir, end_dir, closed)` → `.length`, `.point(s)`, `.heading(s)`, `.curvature(s)`,
  `.locate(xy)`, `.too_tight(r_min)`, `.at_to_s(at)` / `.s_to_at(s)`. Write nothing that depends on which curve it is.
- The raw recording of a driven piece (the samples) is kept with the piece **until the user edits that piece** (so
  the tolerance can be changed afterwards); after an edit only the form above stays. **(open: size measured in the
  prototype.)**

## 8 · From a Drive to a track – `plan`

`plan(drive, model, fps, surface=None) -> Track` – at Build, and live (in a thread or in steps) while the user edits:

1. Curve per piece; speed wanted = the speed keys (or cruise).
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

## 9 · The surface – what the lanes hand to the plan and take from the track

```python
class Surface:                               # all optional; world metres; arrays in, arrays out
    def height(self, x, y): ...              # m
    def normal(self, x, y): ...              # unit vector (slope)
    def kind(self, x, y): ...                # ground kind id -> grip (and dust / spray later)
    def flow(self, x, y, t): ...             # m/s over the ground: a current (vessels); none on land
```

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
   `tol` default per kind: car 5 cm, truck 10 cm, vessel max(0.5 m, 3 % of its length).
3. Speed keys: straight lines within 0.3 m/s (vessel 0.3 kn) of the driven speed.
4. Heading keys (only kinds with `side` / `spin`): heading minus the path's direction, within 1.5°; zero where the
   thing barely moves.
5. `report`: points, keys, largest and mean distance from the driven line per piece – shown to the user
   ("142.6 m → 22 points, within 25 mm").

## 12 · Re-drive a stretch – `redrive`

`redrive(drive, piece, at, samples) -> Drive`: the user clicks a place on the path, the thing is put there with the
track's state at that place (speed, heading, the model's own state) and the live drive starts. When the take ends:
- if the new line came back to the old path (within a kind's join distance and 20° of its direction) the old path is
  kept from there on and the two are joined over one join length (no kink: the curve is fitted across the join);
- else everything after `at` is replaced.
Keys outside the re-driven stretch keep their places (that is why `at` counts in path points).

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
2. Its controls map from the table in 5 (lever that stays, helm that returns, Q / E, A / D, Space = stop and hold).
3. Say what it needs in `Surface.flow` (current) and what the Sea lane's bake hook reads from the `Track`.
4. Where this note does not fit a vessel (towing a barge, two vessels in formation, a vessel following another
   thing's track, speed keys in time instead of along the path for DP work …): write it in 0597's "For the lead" and it
   is merged here – never a second recorder.

## Changes

- v1, 10 Dec 2026: first note. Open: the curve kind (7), `at` in path points (7), keeping the raw recording (7),
  whether trucks with trailers are "exact" or "piloted" (6).
