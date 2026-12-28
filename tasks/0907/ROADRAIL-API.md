# ROADRAIL-API – road vehicles that go on the rails (task 0907a)

For **0905e2** (the button "Get on the rails"), **0908d** (excavators), **0891d** (platforms), 0904f (the wire) and whoever gives a vehicle rail wheels.
Three modules: `core/rail_gear.py` the gear in numbers · `core/road_rail.py` the whole way on and off (both without Blender) · `blender/road_rail.py` its pieces in
the scene. Shapes: `core/vehicles/rail_parts.py`. Metres, radians; x ahead, **zero = the middle of the front axle on the road**. The clip `tools/road_rail_clip.py` uses all of it.

## A vehicle has the gear

- **Truck** (0883): things `rail_front` (list "front") and `rail_rear` (list "rear"), field `rail_rear_drive`: `tyres` | `own`. **Van** (0887): `at_front`, `at_rear`, the same ids. One can be
  chosen at a time (with its own choices as `["rail_front", {"colour": "black", "web": "solid"}]`); `blender.road_rail.why_not(root)` says in words what is missing. Not on a tractor, not with a tail lift or a crane at the rear.
- Body `line_platform` (truck): the platform for the overhead line. Its moving pieces: `mast_1` (up 1 m), `mast_2` (up 2 m), `platform` (up 2 m, turns about z). Rail on top at 5.4 m: a wire at 5.5 m is free. Choices: `pose`, `wide`, `rail`, `under`.
- **Choices of the gear** (`rail_parts.looks()`, the same for 0908d and 0891d): `colour` of the arms (yellow, black, galvanised, as the vehicle), `web` of the rail wheels (holes, closed). Paint schemes, logo and numbers: 0883k's, nothing of its own.
- **Any other vehicle, the user's own too:** `g = rail_gear.fit(tyres, nose, tail, clear)` – `tyres` = `Tyre(x, r, y, w, inner, steered)` front to rear – then
  `road_rail.fit_on(scene, top, g, frame=F)`; `F` = the vehicle's frame in `top`'s coordinates (a model that looks along -x: turned half round). `colour=`, `holes=` as on a truck. `take_off(top)` removes it. The gear's numbers are kept
  as JSON on `top["fr_rail_gear"]`. Both axles hang outside the vehicle, on its bumpers. The numbers can come from its set-up on wheels (0847: `vehicle_find.spec_of`).
- `gear_of(root)` → `Gear` or None, for all of them.

`Gear.way`: `tyres` (the rear tyres stand on the rail and drive, the front ones hang 60 mm free) · `own` (motors on the rail wheels, all tyres hang) · `press` · `towed`. `fit` chooses `tyres` when the
rear tyres cover 25 mm of the rail or more, else `own`. `g.why_not()` = why it cannot, in words.

## On and off

```python
from fresing_render.core import road_rail as R, rail_drive as D
from fresing_render.blender import road_rail as RR

g   = RR.gear_of(root)
mv  = R.Move(g, on=D.Place("t1", 64.0, 1),             # where its NOSE stands on the track, and which way it looks
             start=(x, y, heading),                      # its zero on the road now; None = it stands on the track already
             goals=(D.Goal("t1", 160, wait=5),), leave=(x2, y2, heading2),      # leave None = it stays on the track
             nose=size.front, tail=size.rear, width=size.width)
mv  = replace(mv, goals=(*mv.goals, R.back_at(mv)))     # it has to be back at the crossing to get off
txt = R.to_text(mv)                                      # THE one thing to save; from_text(txt) == mv
done = R.work(w, mv, mdl, floors=R.crossing(w, "t1", m, wide, long, heading, panel), blocks=())     # 1 – 1.5 s; ValueError in words
pose = done.at(times)                                    # any moments in any order; 5,200 of them in 0.03 s
```

- `mdl` = how it drives on the road: `drive_car.from_rig(vehicles.rig(root), drive_models.make("truck"))`, a van `make("car", "Van")`; without a set-up `R.model(...)` (left out: made from the gear).
- `floors` = where it may drive: outlines (as in `park_plan`). `crossing(...)` makes them from a road over the track; `panel` = m of paved track to either side. **0904e's level crossing should hand over the same outlines.**
- **Going back, `rail_drive` stops the rear end at a goal** – `R.back_at(mv)` is the goal that ends where it got on.
- `done.parts` = (name, from, to) in seconds: `road_on lock_on front_down settle look rear_down lights_on ride lights_off rear_up look_off front_up lock_off road_off`. **One axle at a time** (a safety rule):
  the front with the rear tyres braked, a little to and fro to settle, then the rear. `Times` stretches the parts. `done.lamps` = [(second, "road" | "ahead" | "back")].

## Into keys (0905e2)

`RR.rows(root, g, pose)` → {object: (n, 4, 4)} local matrices: the vehicle (world place) and its eight pieces `rail_f`, `rail_f_axle`, `rail_f_ram`, `rail_f_rod`, `rail_r` … · `RR.joint_values(scene, root, pose)` →
{joint name: (n,)}: steering, tyres, springs of its set-up (`drive.joint_keys` takes them) · `RR.light(root, what)` the lamps at the seconds of `done.lamps`. `RR.put(scene, root, done, t)` shows one moment (the clip does that).
**Nothing runs while playing.** A step's bake as `blender/drive.bake` does it: rows → `k.okeys`, `thin_keys.thin` (between the parts almost everything stands still). The pieces have no joints: they are keyed as objects.
Three clicks for the button: the vehicle · the place on the track (a crossing) · where it goes. Default for `leave`: straight on over the crossing.

## What 0908d (excavator) and 0891d (platform) need

- The gear in numbers is there: `rail_gear.digger(tracked=False | True)` and `rail_gear.platform(...)` give the sizes of `REF-work.md` part 1 (rail wheels 0.56 m on excavators, motors of their own, all tyres or the tracks lifted).
- They need: a place on the under-carriage at **both ends** (y ±0.40 – 0.57, about 0.35 m high) free over the whole swing; the numbers of their axles (`Tyre`) or, on tracks, the two ends of the track's flat.
- The shapes: `rail_parts.draw(bench, end, "rail_f" | "rail_r", at=(x, z), carrier="beam", motor=True)` in their own module, as `chassis/rail_gear.py` does it in ten lines; `moving=rail_parts.moving(tag)`. The rest
  (`gear_of`: one more kind) follows by itself. On a turning upper body the gear belongs to the under-carriage's object.

## Limits

- The ground is flat at the rails' height, the track straight and level where it gets on. The platform's and the crane's work is not in `road_rail`: the clip moves them by hand.
- It looks right; it is no proof that a vehicle may run on a railway. Sizes: published numbers of REF-work.md, else estimates after photos (marked in `SIZES`).
