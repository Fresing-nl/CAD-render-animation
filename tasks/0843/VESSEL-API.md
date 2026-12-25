# VESSEL-API – the ship behind the drive tool (task 0843a)

For **0843b** (from drive to film) and **0843c** (ready manoeuvres). `core/drive_vessel.py`, pure Python + NumPy. How the drive
tool itself works: `tasks/0846/CORE-API.md`. SI, radians; a sentence for the user is a `ValueError`.

```python
from fresing_render.core import drive as D, drive_plan, drive_vessel as V, vessel_kinds as VK

V.register(own_kinds)                          # puts "vessel" in the list of what can be driven – see "Not offered yet"
model = V.Vessel(VK.BY_KEY["PSV"])             # or drive_models.make("vessel", "Platform supply vessel")
track = drive_plan.plan(drive, model, fps, surface)      # surface.flow / surface.wind give current and wind

sailed      = V.sailed(model, track)           # core/vessel_track.Track: her MIDDLE -> core/wake.py, vessel_motion.ride_trip
loads, jets = V.propellers(model, track)       # frames x propellers -> the wash, the turning parts
commands    = V.commands(model, track)         # the same as vessel_work.Command per frame (0838c: core/wash.moves)
V.places(kind)                                 # (kind, m ahead of her middle, m to port, m diameter) per propeller
```

## What is where

- **The drive's place is her pivot**, 3/8 of her length from the bow (the same as `vessel_track.PIVOT`). `V.middle(model, x, y,
  heading)` and `V.pivot(…)` go between the two. Give her start to `model.start(x, y, heading)` as a **pivot**.
- `track.u`, `v`, `r` are through the water at the pivot; `sailed.u`, `v` at her middle.
- **Controls:** `go` = the lever, a share of her full **thrust**, it stays (half = about 0.7 of her top speed); `steer` returns by itself;
  `side`, `spin` only while held and only where she has them. A yacht and a RIB have no `side`, a yacht no `spin`.
- **Space** (`Controls.stop`, one press): full astern until she stands, then a vessel with DP (PSV, cable-layer, jack-up) holds that
  place and heading: `own["hold"]` = (x, y, heading), the flag `drive.HOLD`. The others lie still and drift. Moving any control by 0.05
  takes over. `own["mode"]`: drive · stopping · settling · hold · idle.
- **Too much current or wind to hold:** `own["cannot_hold"]`, the flag `drive.CANNOT_HOLD`, and she drifts. Limits:
  `model.hold_side` (her sideways speed) and `model.hold_surge` (0.3 x her top speed, own number).
- **A film that starts with her standing** (`model.start` with u = 0) starts still over the ground, whatever the current.

## Measured (the chat machine, 4 cores)

- Top speed, 90 % of cruise after `accel_s`, spin, sideways speed: within 1 % of the kind. Turning circle and crash stop: within 2 %.
- Holding in 1 m/s of current from any side: less than 0.01 m off. In 0.6 m/s that turns right round in 31 minutes: less than
  0.1 m; round in 13 minutes: 0.11 m.
- A line in still water: off by less than 0.1 of her length. Across a 2 kn current, standstill to standstill: up to 0.36 of her length
  off just after she sets off, less than 0.15 on the second half, ends less than 0.12 of her length from the last point.
- 6 µs a step; a plan costs about 6 ms per second of film.

## Own numbers (no source; change them in the module)

Top speed astern 0.55 of ahead · side and spin thrusters keep a quarter of their strength at cruise speed · holds against 0.3 x top
speed from ahead · her house for the wind (a quarter of her length, 0.6 of her beam high): she drifts at 3 – 7 % of the wind ·
an azimuth swings round at 3 turns a minute, a propeller goes from nothing to full in 3 s · helm angle 35°.

## The propellers

`load` 0 … 1 = turns a minute as a share of full: the root of the share of thrust. `jet` = the way the **water** goes, 0 = to the bow, as
`vessel_work`. The kinds JET and OUTBOARD come out too; `vessel_work.KINDS` has only AZIMUTH, TUNNEL, SHAFT: take SHAFT for them
there, or widen it. A long film can be done in stretches: `propellers(model, part, start=(loads[k], jets[k]))`.

## What changed in the drive core (0846a's files)

- `Target.bend`: how the path bends `Model.preview(state)` metres further on, so a slow turner starts her turn in time. Kinds without
  `preview` see nothing of it.
- A piloted thing that cannot hold its place and lies in a current or wind **ends its piece where it arrives**, still over the ground; before,
  the planner waited until it stood still in the water, far down the current. What comes after (a wait) drifts.
- A note when an angle asked for (`heading_keys`) cannot be kept: she turns towards the current as far as she must.

## Not offered yet

`"vessel"` is **not** registered when the module is read: the panel "Drives as" lists every registered kind, and a ship would drive over
land there. 0843b calls `V.register(own)` once it has a `drive.SURFACES["vessel"]` (flat water, current, wind) and places her by
her pivot instead of the middle of her feet. `tests/test_drive_app.py` runs every registered kind along 70 m of land: leave ships
out there. `test_ships_are_not_offered_on_land_yet` then goes.

For 0843c: pushing on at a turbine and towing are not in here; a tow is `drive_plan.towed` with the tug's track.
