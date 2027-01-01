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
- Piloted, since 0843a: optional `preview(state)` = metres ahead at which she wants to know how the path bends; it comes as
  `target.bend` (1/m, + = to port; 0 without `preview`). A thing that cannot hold its place (`limits.can_hold` False) and lies in a
  current or wind ends its piece where it arrives, still over the ground; what comes after it drifts.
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
On an edited piece of an exact kind `steer` is the share of full lock the path needs, `side` the share of the crab angle. The kinds of
0846b say it themselves (`controls_at`): there `steer` is how far the stick would be over at that speed, as on a driven piece. How the
wheels stand comes from `drive_car.wheels`, never from this column.

`plan(..., cruise=)` = the speed where the drive says none (m/s; else the model's `cruise` – on wheels at most 30 km/h –, else 60 % of the top speed). The same drive gives the same track on every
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

# How each kind drives (task 0846b)

`core/drive_car.py`, `core/drive_trailer.py`; for **0846c / d**, **0847b, c, f**, **0836b**. No Blender.

```python
model = drive_models.make("truck", "Truck, three axles")      # kinds: car, truck, forklift, crane, tracked
model = drive_car.from_rig(rig_spec, like=model)              # a vehicle 0847 put on its wheels: its own axles and fifth wheel, wheel names as its joints
drive_car.facts(model)                                        # [("Turning circle", "19.1 m across, kerb to kerb"), …] for the panel

track = drive_plan.plan(drive, model, fps)
w = drive_car.wheels(model, track)                            # one row per frame
steer, roll = w.of("1L")                                      # rad: + = left, + = forward, roll 0 at the first frame
steer_joint = model.steer_angle(w.bend)                       # 0847's one Steer value
w.notes                                                       # sentences for the panel
left, right = drive_car.track_ways(model, track)              # "tracked": metres each track ran

b = drive_trailer.behind(model, track, [drive_trailer.TRAILERS["Semi-trailer"]])       # one or two
b.units, b.tracks, b.angles, b.notes                          # a drawbar trailer is two units: its front axle and its body
drive_car.wheels(b.units[0], b.tracks[0])                     # its wheels

f = drive_trailer.Follower(model, trailers, x, y, heading)    # while driving: once per tick, any tick length
f.step(state.x, state.y, state.heading); f.places; f.jammed; f.lost
kept = f.state(); f.restore(kept)                             # "go back 5 s": keep one with each of the recorder's
```

- **A vehicle is a list of axles**: `Axle(x, track, steer, driven, r, twin, only, y)` (`only` "L" / "R" and its `y`: an axle with one
  wheel missing), `steer` = the furthest its inner wheel turns (0: it does not steer).
  x = 0 is the front axle, x ahead, y left. It turns about the middle of the axles that do not steer; when all steer, about the
  line where the first and the last reach their end together (`from_rig`: the middle of all axles, as 0847's joints).
- **`track` is the track of `model.reference`**, the middle of that line (a car: its rear axle), not of the vehicle's origin. A top object
  whose origin is the front axle stands at `x − cos(h) · model.line`, `y − sin(h) · model.line`.
- **A wheel stands the way its own middle moves, and rolls the metres it goes that way.** While the vehicle stands, the wheels are
  turned over steadily from how it came to how it leaves; a stop too short for that gives a note. On a changed path a sudden change
  of the bend is spread a little, and no wheel is drawn past its end: there it slides instead, and a note says so. Two or three axles that do not
  steer are dragged sideways a little in a bend: that is what they really do.
- **Keys:** throttle; brake, and held 0.35 s after it stands: backwards. The stop key never reverses. Key and stick steer no harder than
  the kind's calm sideways pull at that speed; a steering wheel is a position (`ratio`) and only the tyres' grip (0.7 g) limits it.
- **Crab steering** only when every axle steers. "(road)" cranes steer their front axles only and go 85 km/h.
- **Tracked:** steering slows the inner track until it stands; `spin` runs the two against each other. No track goes over its top speed,
  also on an edited path (`bend_speed`).
- **Trailers** move in steps of 5 cm of way along the leader's arc. Past its largest angle at the hitch a trailer jams (it does not go
  through) and is then dragged sideways: `folds`, a note. `lost` = steering cannot straighten it any more while reversing.
  `tightest(model, trailers)`, `standing(model, trailers, bend)` = the steady bend. Semi-trailers need a vehicle with a fifth wheel ("Tractor unit").
- **Known:** of some 4,600 drives with keys pressed at random two ran 0.4 m wide of what was driven once changed (a hard bend straight
  after a stop); a note says so. Untouched, every take plays as driven.
- Hooks a model of your own may have (all optional): `cruise`, `bend_speed(bend)`, `controls_at(u, v, r, bend)` → {row name: values}.

# Trailers that steer, the room they need, reversing to a dock (task 0884b)

`core/drive_trailer.py` (steering), `core/drive_swept.py`, `core/drive_back.py`; for **0884a, c, g**, **0836f4**, **0885**. No Blender. A trailer
without a `Steering` gives the same tracks as before, to the bit.

```python
S, T = drive_trailer.Steering, drive_trailer
q = T.steered(T.TRAILERS["Semi-trailer"], "led", math.radians(43))      # all axles; or Trailer(axles=…, steering=S("led", …)) by hand:
#   Axle.steer > 0 says which axles steer and how far their inner wheel turns
b = T.behind(model, track, [q], hand=[T.Hand(at=(0, 20, 30), steer=(0, 0.2, 0))])   # by hand on top, over the way (m) or by="time"
steer, roll = drive_car.wheels(b.units[0], b.tracks[0]).of("3L")        # as before, now with an angle
b.units[0].stands                                                       # frames x axles: how each axle's middle stands
b.of, b.ends, b.notes                                                   # whose unit; when axles first stand at their end; sentences
T.ratios(q)                                                             # [(axle, share of the angle at the king pin)]: rods, cylinders

r = drive_swept.swept(model, track, b)                                  # b may be None: the vehicle alone
r.width, r.wheels, r.tails, r.notes                                     # widest strip; under the wheels alone; per trailer (m, s)
leg = r.legs[0]; leg.line(leg.left), leg.line(leg.right)                # the band on the ground; leg.wheel_left / _right

k = drive_back.back_in(model, q, x, y, heading, angle, dock=(X, Y, H))  # or way=[(x, y), …] for the middle of the rear
if k.ok:                                                                # H = the trailer's heading there: away from the dock
    t = drive_plan.plan(k.drive, model, fps)
    b = T.behind(model, t, [q], k.angles, lands=k.lands)                # always with angles and lands
else: show(k.why); k.ahead                                              # metres straight ahead first: back_in(…, first=k.ahead)
```

| `Steering.kind` | Which axles | In reverse |
| --- | --- | --- |
| none ("stiff") | none | – |
| "self" | follow like a castor, out of the sum until they reach their end | locked straight, and above `lock_speed` (40 km/h) |
| "led" | by the angle at the hitch: a semi's king pin, a drawbar trailer's front axle | the same |
| "bogie" | the group turns under the load up to `turn`; the load has no wheels of its own (`chassis` None), the bogie is a unit | the same |
| "lines" | every line about one point; `crab` = made to stand all the same way | the same |
| "hand" | only by hand; `by_hand=True` = the others too, on top (not "self") | the same |

- **The line.** A trailer that steers turns about the line at `x0` (its unit's `line`, so its reference point): the middle of its stiff axles;
  (`line=` elsewhere is refused); none stiff: "lines" the middle of all, else where the last axle takes `share` of the king pin's angle; or `line=`. Every axle stands
  at atan((x − x0) k), k = sin β / (L cos β − e): β = the angle at the hitch, L = hitch to line, e = the hitch ahead of the
  puller's own point. That makes all wheels roll about one point in a steady bend, also with the fifth wheel ahead of the rear axle. On the
  way into and out of a bend they slide up to 1 – 3°, as rods do. k stops where the first wheel reaches its end.
- **By hand**: the angle at which the *last* axle (the bogie) would stand if nothing else steered it, + = its wheels to the left (the rear
  goes left going ahead). The others go along in their ratio.
- Refused: led axles on a trailer hardly longer than its hitch lies ahead of the puller's wheels.
- **"bar"** (`Trailer.kind`): heavy modules on a bar without wheels, hinged at the front (x = 0): two units, bar and trailer.
- **Dollies**: `Trailer(…, fifth=…, dolly=True)`, a jeep dolly ("semi") or one on a stiff bar ("centre"), before a semi-trailer; not counted as a
  trailer: `[jeep, low_loader]`, `[semi, dolly, semi]`.
- **`angles`** has one column per unit: at every hitch; for a bogie its angle to the load. A trailer with a bogie or a bar is two units.
  Everywhere the same sign: the heading of what is pulled less that of what pulls it, + = turned to the left (`back_in(angle=)` too).
- **While driving:** `f.step(x, y, heading, speed, hand=[angle or (angle, crab) or None])`; `f.stands`, `f.at_end`. Keep `f.angles` at the end
  of every stretch in reverse and hand them to `behind` as `lands=[(seconds, angles)]`.
- **Why `lands`:** pushed, a trailer runs away from any difference (e^(way / L): 400-fold over 50 m for a semi, a millionfold for a car
  trailer), so rounding in the track decides where it ends. Worked out from its end, that stretch is as steady as driving ahead.
  When the drive before it was changed and it no longer fits (3°), or it does not go back there at all, a note says so and it is worked out
  forwards. An edited reversing stretch itself cannot be told from a good one: work the reversing out again after every change of it.
- **Swept:** measured square to the way of the vehicle's own point (across a ring every place on a body stays with the place of the way it moves on with), every 0.25 m, per stretch in one direction. *Tail swing* = how far the part
  behind a trailer's line comes out of what everything ahead of it swept there. Steady rings agree with the sum on corner radii within 3 cm.
  Against published numbers: next to the sources below. A bogie that turns freely (not led by the king pin) would swing its tail less
  than ours (published 0.68 m, ours 1.2 m); round a bend that goes on they are the same.
- **Reversing:** one semi-trailer or one centre-axle trailer, stiff or steered (one that follows by itself is locked), at 0.8 m/s. The truck is
  really driven, with its own steering, so the drive is a recording. Two trailers, a drawbar trailer: refused in a sentence. The way
  must need no change of direction; "start N m further back" is tried up to 40 m. Mostly 0.05 – 0.4 s to work out, a refusal (it tries every distance) up to ~2 s.
  "No way was found": the search tries smooth ways only; close beside a dock at 70 – 90° a driver who first swings wide may still do it.

## Where the numbers come from

Published data of vehicles of the class. The app names no make. **A** = read in the maker's own data sheet, **B** = from a search
result's excerpt of the page only (the page itself could not be opened from the build machine), **own** = our choice.

| Preset | Published | Own choice |
| --- | --- | --- |
| Car | B: wheelbase 2.865, 2.795, 2.70 m; width 1.915; track 1.585 / 1.59 m; turning circle 11.7 m; steering ratio 16.7 → 2.85, 1.90, 1.62, 11.7, 16 ([1](https://www.media.volvocars.com/ca/en-ca/models/xc60/2022/specifications), [2](https://media.volvocars.com/se/sv-se/models/v90-cross-country/2023/specifications), [3](https://www.automoli.com/au/vehicles/mazda/cx-5/cx-5-3896/), [4](https://cars-data.com/en/bmw/x3/2004/2-0d-high-executive--33929/specs)) | overhangs, speeding up, braking |
| Small car, Van | – | all |
| Truck, two axles | A: wheelbase 4.70 m, 15.9 m kerb to kerb, overhangs 1.32 / 2.90 m ([5](https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fl42r512l_gbr_eng.pdf)) | tracks, tyre radius |
| Truck, three axles | A: 4.90 m + 1.37 m, 19.1 m kerb to kerb, overhangs 1.37 / 2.67 m, turning about the middle of the bogie ([6](https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fm64r1l_gbr_eng.pdf)); tyres 315/80 R 22.5 ([7](https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fmx62rt1a_gbr_eng.pdf)) | tracks |
| Truck, four axles; Tractor unit | – (tractor + semi-trailer: checked against the EU turning circle) | all |
| Forklift | B: 2.5 t, wheelbase 1.60 m, track 0.97 m, 19 km/h, turning radius 2.18 – 2.24 m ([8](https://www.indeks.com.tr/diesel-forklifts/25-ton-diesel-forklift), [9](https://shytger.en.made-in-china.com/product/qBPxQXmvnMcd/China-2-5-Ton-China-Brand-New-Hot-Sale-Diesel-Forklift-Truck.html)) | inner wheel to 80°, which gives 2.19 m at the middle of its tail |
| Cranes | B: 100 t, five axles, all steer, 85 km/h ([10](https://liebherr.com/en/sgp/products/mobile-and-crawler-cranes/mobile-cranes/liebherr-mobile-cranes/ltm-1100-5.3.html)) | axle places = the app's own invented cranes; 38° at the wheels, 20° crab, 20 km/h on site; which axles steer on the road. **No published turning circle found** |
| Crawler crane | A: 100 t, 1.7 km/h, 0.80 m shoes; 5.13 m over the tracks, 6.28 m long as read off the drawing → 4.33 m between them ([11](https://www.deldencranes.co.uk/wp-content/uploads/2017/10/CKE900G.pdf)) | 6° a second on the spot |
| Excavator | B: 20 – 22 t, 2.38 m between the tracks, 2.98 m wide ([12](https://devel.monark-cat.com/320-2/)) | length, 5.4 km/h, turning speed |
| Semi-trailer | B: 96/53/EC: with its tractor inside a ring of 12.50 / 5.30 m ([13](https://legislation.gov.uk/eudr/1996/53/annex/I/data.pdf)) – a test drives it: 5.34 m inside | lengths (13.6 m, 7.70 m to the axles) |
| Other trailers; every largest angle at a hitch | – | all |
| Semi-trailer, last axle follows | B: such axles turn 8 – 27° and are rigid in reverse ([14](https://bpw.de/en/products/axle-running-gears/steering-axles)); one maker ±15°, locked above 15 km/h or in reverse ([15](https://joskin.com/en/equipment/quadra/steering-axles)); often locked above 40 km/h ([16](https://www.kfz-tech.de/Engl/NachlaufachseL.htm)) | 40 km/h, which axle, how fast it swings back |
| (check, no preset) swept width and tail swing of a stiff, self-steering, king-pin-led and turning-bogie semi-trailer | A: 3.7 m wheelbase, axles at 6.4 / 7.7 / 9.0 m, 11.25 m radius: 5.2 / 4.9 / 4.6 / 3.8 m in a corner, 6.3 / 5.9 / 5.0 / 3.8 m on a circle ([19](https://hvttforum.org/wp-content/uploads/2019/11/Comparative-Performance-Of-Semi-Trailer-Steering-Systems-Jujnovich.pdf)); a real 40 t truck measured: 5.45 m led, 7.23 m locked ([20](https://hvttforum.org/wp-content/uploads/2019/11/IMPLEMENTATION-OF-ACTIVE-REAR-STEERING-OF-A-TRACTOR-SEMI-TRAILER-Jujnovich.pdf)) – tests drive both: ours 5.3 / 5.0 / 4.7, 6.4 / 5.8 / 5.2 / 3.8, and 5.48 m | – |
| Semi-trailer, axles led | B: three axles led by the king pin, 43° ([17](https://www.directindustry.com/prod/broshuis-bv/product-201391-2296070.html)) | share 0.5 of the king pin's angle at the last axle, lengths |
| Turning bogie, heavy modules, every line steers, dollies | B: lines that steer up to 45° ([18](https://www.faymonville.com/md/technology/axles-and-steering/knuckle-steering-with-hydraulic-suspension/)) | all else |

Speeding up, braking and the pull in a bend are calm on purpose (study 0598), far below what the vehicles can.
