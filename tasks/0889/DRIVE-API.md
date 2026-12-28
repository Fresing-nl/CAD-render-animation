# How a modular transporter drives – for 0889b, 0889d, 0889f, 0890f, 0900b (task 0889c)

Metres, radians, seconds. World ground plan; `x` forward, `y` left. "Pair" = one arm with its axle and two wheels.

## Without Blender
- `core/heavy_ride.py` `Machine.of(layout, pivots)` = a layout of 0889a as numbers: `places` (pairs, 2), `numbers` (each pair's line), `middle`, `drawn` (bed height as drawn).
- `core/heavy_drive.py` `Transporter(…)` is a `drive.Model` (kind `"spmt"`). A piece's `extra["program"]` is one of `PROGRAMS`: `along`, `held`, `crab`, `side_l`,
  `side_r`, `point`. `steer(...)` → every pair's angle per frame; `slide(...)` = degrees a wheel is off rolling (steps below 1 mm do not count).
- `core/heavy_bed.py` `level(ground, places, low, high, height, lean, most, …)` → `Bed` (`z`, `a`, `b`, `pairs`, `hangs`, `said`). `most` = the lean allowed beyond the one asked.
- `heavy_ride.ride(m, x, y, h, height, lean, most, ground, z0, fps, afloat=)` = steering, bed, wheels and linkage of a whole way at once.
- `heavy_bed.Barge(long, wide, gives, slow)` = a deck that goes down and leans as the load comes on (0890f: put your ship's own numbers in, or use its `settle`).

## In the app
- `blender/transporter.py`: `add(scene, spec or choices, at, heading)`, `let_drive(scene, root)`, `change`, `remove`, `of(scene, any object of it)`, `machine(root)`.
  Object tree: root (its place on the ground) > bed (part `body`: hang a load, beams or stools here) > wheels (one object).
- The list `scene.fresing.transporters` (`transporter_settings.py`): `loads`, `with_` (acts as one with another), `ship`, `ramp`, `ship_gives`, `height`, `may_lean`.
- `blender/transporter_ways.py`: `go` (a path), `bed` (a Bed step, `load="TAKE" | "LEAVE" | "KEEP"`), `under`, `down`, `corner`, `aboard`. All make ordinary steps.
- Taking a load = what lies over the bed is lifted from the frame the bed touches it. Beams and stools (0889d): give them as loads too, or parent them to the bed.
- Hooks: `drive.NEW[kind](scene, thing, drive)`, `drive.NOT_GROUND` (what a drive must not take for ground). `drive.MADE_FROM` (fn(item) → what
  else a drive's plan hangs on: here how the drives before it left the wheels, `transporter.before(item)`).
- `heavy_bed.between(want, least, top, fps)` = a calm height that keeps every pair's stroke, also over an edge. `heavy_bed.together(...)` = two beds under
  one load. `transporter.outline / lies / span` = how a thing lies seen from above (any heading; never use its box in the world's directions).
- Wheel angles in `Ride.left / right` are seen from the arm: the world's rolling less what the arm turned.

## Another carrier with the same wheels (0889b)
Make a `Machine` with its own places and stroke, register a model of its own with `drive_models.register`, and reuse `level` and `steer`.
