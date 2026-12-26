# TRACK-API – a vessel that sails: her line, her track, her motion

Task 0839a, 22 Dec 2026 (version 2: after the independent test). For **0839b** (Blender: Build, the line drawn, things on board), **0839c** (kinds, panel),
**0838a** (the wake) and **0843** (recording, driving). Pure Python + NumPy, no Blender, nothing stored.

| File | What |
| --- | --- |
| `core/drive_curve.py` | the curve through a path's points (DRIVE-API section 7); knows nothing about ships – cars use it too |
| `core/vessel_track.py` | points + ship + current → `Trip` → `Track` (one row per time) |
| `core/vessel_motion.py` | `ride` / `ride_trip`: heave, roll, pitch along a track, on 0403's hull numbers |

## In ten lines

```python
from fresing_render.core import sea, vessel_motion as vm
from fresing_render.core.vessel_track import KNOT, Point, Ship, sail, PathError

ship  = Ship(length=85.0, turn_radius=150.0, top_speed=14 * KNOT)
trip  = sail([Point(0, 0, speed=5.0), Point(600, 100), Point(900, 500, stop=30.0)], ship,
             current=sea.current_vector(spec), begins="sailing", ends="standing", t0=0.0)
times = [frame / fps for frame in frames]                       # the sea's own seconds: Scene Time > Seconds
resp  = vm.response(length, beam, roll_period, strength, lam=…)   # the numbers spec_motion gets today
track, ride = vm.ride_trip(sea.sines(spec), trip, times, resp)   # her way before the film is worked out as well
trip.notes                                                      # plain sentences for the panel
```

## Units and axes

Metres, seconds, radians, m/s. (x, y) = the **sea's own coordinates**, the ones its rows count in (world − the sea
object's place, as `blender/vessel_motion.core_settings` does for `centre`). `psi` = where the **bow** points, from +x,
anticlockwise, never jumping by a whole turn (key it as it is).

**The rig.** Today's hull lies along x with the bow at −x. So at every frame:
`place (x, y, heave) · Rz(psi − π) · Ry(pitch) · Rx(roll)`; Euler XYZ = `(roll, pitch, psi − π)`. With the bow at −x
and still that is exactly today's rig (`rotation_euler` 0 = roll, 1 = pitch). `x, y` is her **middle** – the same point
`centre` is today –, not her pivot.

## Points and ship

- `Point(x, y, speed=None, stop=None, astern=False)`. `speed` over the ground; None = passed through (v² goes straight
  between the points that have one, DRIVE-API). At least one speed, or `sail(cruise=…)`. `stop` = seconds she lies still
  there; `astern=True` = from this point on stern first, until a point without it. She comes to a standstill where the
  direction changes and keeps her heading.
- `Ship(length, turn_radius, top_speed, spin, accel, decel, pivot)`: 0 = not known, a usual value (turning radius 1.75
  lengths, 10 kn to nothing in 4 lengths). 0839c gives each kind's; `spin` (rad/s) = thrusters.
- `begins` / `ends`: "standing" or "sailing" (straight on before / after the line). A `stop` at the first / last point =
  standing.
- Refusals are `PathError` (a `ValueError`) with a sentence for the user; doubled points are dropped.

## Trip

`.seconds`, `.length` (m), `.t0`, `.notes`, `.tight` (`Tight(at0, at1, radius, needs, off, x, y)`: where the line asks too
much; draw it red there), `.curves` (the asked curves: `curve.point(s)`), `.line(middle=False)` (n × 2, the line her
pivot really sails), `.time_at(at)` → (comes, leaves) at a place counted in points, `.track(times)` for **any** times, in
any order, also before and after the line, `.before(first, seconds)`.

`Track` columns: `t, x, y, psi, u, v, r, ug, vg, px, py, s, at, off`.
- `u` / `v` = ahead / to port **through the water** (the wake: 0838a takes `t, x, y, psi, u, v`), `ug` / `vg` = the same over
  the **ground** (the waves she meets), all at her middle; `r` = turn rate; `px, py` = her pivot; `off` = metres beside
  the asked line. `track.place(ahead, port)` = any other point of her (the stern: `ahead = -length / 2`);
  `track.through_water(ahead)` its (u, v).
- `from_places(t, x, y, psi, current)` makes a Track from a recording (0843).

## How she sails

- Her **pivot** (3/8 of the length from the bow, ahead and astern) runs on the line and does not slip; her middle and
  stern swing out. So a line drawn by the user is the pivot's line; at a point she passes, `px, py` is on it.
- Too tight a corner: up to seven ways of rounding it are sailed, the closest that comes back on the line is taken. She
  may be far beside a hairpin she cannot make (up to about two turning radii; more when the next corner comes before she
  is back): `notes` and `tight` say so. When there is too little room after the last corner she ends **beside the last
  point** (a note "She ends 145 m beside point 3"), and an astern piece starts from where she really is.
- A current: she steers into it, the speed over the ground stays as asked (within `top_speed` through the water). The
  angle belongs to the speed she sails at there and stays while she slows down, waits or starts: **the turn limit holds
  while she sails; at less than that her thrusters help**. Where she changes speed in a turn in a current the turn can be
  up to about 15 % over the limit for a moment. A current that carries her along at more than half her speed over the
  ground: thrusters again (more over the limit, and a note). A current stronger than she sails is refused.
- `ends="sailing"` in the middle of a turn: she straightens out over one turning radius, then goes straight on.
- The curve: a 2 km straight beside a 22 m span still bows about 2 m (three helper points, as DRIVE-API settled).

## Motion

- `response(length, beam, roll_period, strength, gains=None, lam=0)` – an ocean type (`spec_motion`'s numbers). Rows =
  `sea.sines(spec)`.
- `response_custom(settings, sea_waves)` + `custom_rows(settings, sea_waves)` – Calm / Rough / From the wind (`motion`'s
  numbers). The swell's direction hangs on `settings.bow_az`: give it one value for the whole trip (her heading at its
  start) and draw the sea with the same rows, or the sea turns with her.
- `ride(rows, track, resp, before=None, eye=None, near=None)` → `Ride(heave, roll, pitch, zeta)`, one value per time.
  A track that stands still all along (and `before` too) = `spec_motion` / `motion` as today, to 1e-9.
- **Always give the time before the film** (`ride_trip` does: 40 roll periods). A film that starts in a turn is otherwise
  up to 2° off in its first minute.
- **Far away:** `eye` = the middle of the drawn waves in sea coordinates ((x, y) or one per time;
  `surroundings._camera_centre`: the camera's place, held within near / 2), `near` = the reach the sea was made with
  (`max(40, 5 × machine size)`). She then rides only the waves drawn at her place. Leave both out for the vessel the
  camera is with.
- Lying still all along leaves out the waves too small to see, as today; a trip that sails at any time keeps them: the
  same minute at a quay differs by up to 5 % of the motion between the two.
- `ride` wants its times in order, at most a few tenths of a second apart; `ride_trip` takes any step (it works out the
  way between them) and one time alone. More than 6 hours is refused.
- `vm.planing(speed, length)`: a fast boat over Froude number 0.6 – the motion is then a guess; the panel may say so.
- `steady(rows, resp, x, y, psi, vel, t)` = the sum of sines on a straight line (for a rig with sine modifiers).
- Keys: one per frame for x, y, psi, heave, roll, pitch is enough (linear between them: under 0.001° at 25 fps for an 85 m ship).

## Measured (4-core web machine)

A line of 40 points: 0.05 s; its track of 10 minutes at 25 fps: 3 ms. A minute of film with its 5–7 minutes of lead on
64 waves: 0.2 s; ten minutes of film: 0.5 s.
