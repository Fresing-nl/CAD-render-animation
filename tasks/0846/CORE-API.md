# CORE-API – the drive tool's core (task 0846a)

For **0846b** (cars, trucks, forklift, crawler), **0846c** (recording in Blender, panel, step kind) and **0843a** (the ship's model).
Pure Python + NumPy, no Blender, nothing runs while a film plays. It is `tasks/0598/DRIVE-API.md` as changed by its section 18;
where this note differs, this note is what is built.

| File | What |
| --- | --- |
| `core/drive_controls.py` | keys, controller, steering wheel → `Controls`; `Axis`, `ControlsMap`, `Binding` |
| `core/drive.py` | `Model`, `State`, `Limits`, `Target`, `Surface`, `Recorder`, `play`, `Drive`, `Piece`, `Curve`, editing, `to_data` / `from_data` |
| `core/drive_fit.py` | `fit`, `state_at`, `redrive`, `from_track` |
| `core/drive_plan.py` | `plan`, `Planner`, `Track`, `towed` |
| `core/drive_models.py` | `register`, `kinds`, `make`; `Glide`, the plainest model – the example to copy |

SI and radians everywhere. World x, y; heading anticlockwise from +x, never jumping by a turn. `u` ahead, `v` to the left, **at the
reference point**; `r` the yaw rate. Everything refused is a `ValueError` whose text is a sentence for the user.

## In twenty lines

```python
from fresing_render.core import drive as D, drive_fit, drive_models, drive_plan
from fresing_render.core.drive_controls import ControlsMap

model = drive_models.make("glide")                        # Drive.kind, Drive.preset
keys  = ControlsMap(model.axes)
rec   = D.Recorder(model, model.start(x, y, heading), surface)      # surface may be None

# every timer tick, whatever its length:
state = rec.tick(keys.tick(held, pressed, device, dt), dt)          # state.x, .y, .heading -> show it
state, controls = rec.back(5.0); keys.set(controls)                 # "go back 5 s"

drive, report = drive_fit.fit(rec.array(), model)                   # the take -> something that can be edited
drive = D.move_point(drive, 0, 3, (12.0, 4.5))                      # that piece now follows its smoothed path
data  = D.to_data(drive);  drive = D.from_data(data)                # what the project stores

job = drive_plan.Planner(drive, model, fps, surface)                # Build: in steps that can be stopped
while not job.step(0.02): show(job.share)
track = job.track                                                   # one row per frame, first to last
```

## A model (0846b, 0843a)

Inherit from `D.Model`, or give a class of your own the same names.

- `kind`, `name`, `axes` (`{"go": Axis("pedal"), "steer": Axis("return"), …}`; `pedal`, `lever`, `return`, `hold`; an axis that is
  not there is not offered), `reference`, `speed_unit` ("km/h" / "kn"), `length`.
- `follows`: **"exact"** = stays on the path, `pilot` is never asked · **"piloted"** = steered along by its own `pilot` · **"towed"** =
  not planned, `drive_plan.towed(...)`.
- `step(state, controls, dt, env) -> State` – pure: a **new** `own` dict each time. `dt` ≤ 20 ms. `env.flow`, `env.wind` in m/s over the
  ground; **the core adds the flow to the place**, never the model. `controls.analog` = a stick (a wish: use your own steering rate
  and smaller lock); `controls.wheel` = a steering wheel's angle in rad (a position), else None.
- `limits(u) -> Limits`: `r_min`, `yaw_max`, `steer_rate` (change of curvature, 1/(m s)), `acc`, `dec`, `u_max`, `u_reverse` (+), `v_side`,
  `can_spin`, `can_reverse`, `can_hold`, `a_lat`. `r_min` 0 = no limit on the path.
- `resume(state, controls) -> State`: fill `own` back in from a place on a track (steering angle, crab angle, gear, midship speed).
  The base's only calls `start` – **write your own**, a re-drive starts here.
- `tol` = how close the smoothed path keeps to the driven one (None: 5 cm; piloted 0.5 m or 3 % of the length). `still` = slower than
  this is standing (0.01 m/s).
- State's `own` keys the core reads: `reverse`, `hold`, `cannot_hold` (the flags), `applied` (go, steer, side, spin as really applied).
- Piloted: `pilot(state, target) -> Controls` and `lookahead()`. **It must follow `target.astern` and `target.heading_off`**: the bow
  points along `path_heading` + half a turn when astern + `heading_off`. `target.to_end` = metres left (inf: it runs on),
  `target.end` = there: stop. `target.speed` and `to_end` are **over the ground**: in a current, brake and judge "she lies still" by
  the speed over the ground (0597's pilot brakes through the water and stops 150 m short in 2 m/s against her). The core lets her
  go on from where she stopped as long as that brings her nearer, and says in a note how much is missing. Optional `turn(state, heading, rate, place)` for a turn on the spot
  (`place` None = lies still and drifts); without it the core's own is used.
- `drive_models.register("car", make, "Car", ("Small car", …))` at the bottom of your module; `make(preset)` gives the model.

True body speeds, please: a crane driving at a crab angle has both `u` and `v` (the prototype wrote it all into `u`).

## The drive

`Drive(kind, preset, pieces, made)`; `drive.as_driven` = nobody edited it. `Piece.kind`:
- **"drive"** along `points` (n × 2), `start_dir` / `end_dir`, `reverse`, `closed`, `speed_keys` (at, m/s), `heading_keys` (at, rad off the
  direction of travel, + = nose to the left). `at` counts in points: 2.25 = a quarter of the way from the third to the fourth.
- **"wait"** for `seconds`; **"spin"** `heading_keys` = (seconds, angle from the heading it starts with). `hold` True = holds its place,
  False = drifts (matters to a ship). Any piece can have a `wait` before it.
- `D.register_piece(kind, plan_fn)` for a kind of your own: `plan_fn(piece, ctx)` returns `drive_plan.Rows` (or yields now and then).
  Its settings go in `piece.extra` (plain data).

A driven piece keeps its recording (`samples`) and is **played by its own clock** until something in it is edited; the others stay as
driven. Editing: `move_point`, `add_point`, `delete_point`, `edit(drive, i, speed_keys=…, wait=…)`, `drawn(kind, points)`. Each gives a new
`Drive`. A point two pieces share moves both. A path stops only at its ends: to stop on the way, split it.

A speed key of 0 at an end = it stands there; no key at an end = it stands there too; a key above 0 at the last point **and** at the
next piece's first = it runs on without stopping. The next piece starts at the speed the one before really came in with (a bend can
have kept it slower): it speeds up or brakes from there.

An edited piece that starts a few centimetres or up to 2° beside where the last one ended is faded onto its path; further off it
steers there and a note says so. A recorded piece that comes in elsewhere, turned (3°) or at another speed (8 % of the top speed)
follows its smoothed path from then on, with a note.

A path may bend tighter than the thing turns: it runs wide, with a note how far. One that turns straight back (within 1° of 180°) is
refused: end the piece there and draw the way back as a new one.

## The track

`Track`: arrays, one row per frame from 0 to the end (waits included): `t x y heading u v r`, `go steer side spin` as pressed,
`ap_go … ap_spin` as applied, `flow_x flow_y`, `s` (m along the piece), `off` (m beside the path, + = left), `piece`; and `starts` (s at which
each piece starts), `notes` (sentences for the panel), `seconds`. Over the ground = `u, v` turned by the heading + the flow.
On an edited piece of an exact kind `steer` is the share of full lock the path needs (0846b: the front wheels), `side` the share of
the crab angle.

`plan(..., cruise=)` = the speed where the drive says none (m/s; 60 % of the top speed). The same drive gives the same track on every
computer and with any `step` budget.

`Surface` (0846b / 0843a make their own): `prepare(xy, margin)`, `height`, `normal`, `grip` take arrays; `flow(x, y, t)`, `wind(x, y, t)` give two
numbers. Speeds in a drive are along the ground on a slope.

`towed(track, hitch, length, heading)` = the track of a trailer's axle or a barge's pivot. `hitch` = ahead and left of the leader's
reference point (behind it: negative).

## Devices (0846c)

A device has `name`, `kind` ("keys", "pad", "wheel") and `read()` → {name: raw number}, or None when it is gone (then `map.lost`, its axes are
0 and the keys go on). `Binding` = which number does what, with rest, end, dead zone; `pad_binding()`, `wheel_binding()` are the
starting ones; `to_dict` / `from_dict` for the user's own – in the app's settings folder, never in a project.
A device whose `read()` fails in any way counts as gone.
Give `tick` the presses since the last tick in order (`pressed`): two quick taps in one slow tick are two notches.

## Driving a stretch again

```python
state, controls = drive_fit.state_at(drive, model, i, at, track)    # track: a plan you already have (a ship's takes 1 – 2 s)
rec = D.Recorder(model, state, surface); keys.set(controls)
…
drive, info = drive_fit.redrive(drive, model, i, at, rec.array())   # info["why"]: a sentence for the panel
```

Only on a "drive" piece. The old part before the place, the take's own pieces, and – when the take ended within
`join_distance(model)` of the old path and 20° of its direction – a short join and the rest of the old path. Recordings are kept.
A take that never moves changes nothing.
**When it does not rejoin, the drive ends where the take ends** (`info["dropped"]` = pieces of the old drive that went): it ended
elsewhere, or too close to the old end to steer back, or too fast to stop where the old path stops. `info["why"]` says so – show it.
