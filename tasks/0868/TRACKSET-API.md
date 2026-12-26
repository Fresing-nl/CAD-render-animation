# Machines on track sets – what other tasks may use (task 0868a)

- **`core/track_ride.py`** (metres, radians, no Blender): `ride(Machine, xy, heading, ground, z0)` → `Ride`: `place` (n, 4, 4)
  machine → world, `tilt`, `side`, `slide` (n, sets), `run` = per set (n, tracks) metres, `gap`, `off` (n, sets: how far a track hangs over the raw ground), `ends`. Machine coordinates:
  x forward, y left, z up, 0 at the tracks' underside, the origin = the point that follows the way.
  `Raster(cast)` reads the ground once per 10 cm: `cast(xy (m, 2), z (m,)) -> heights` (NaN = nothing).
- **`core/track_sets.py`**: the machine's text (its docstring lists the fields), `check`, `machine(spec)` for `ride`, `words`.
- **`blender/track_ride.py`**: `rigs(scene)`, `of_top`, `rig_of_thing(scene, ob)` (the machine that carries or is `ob`), `spec(rig)`,
  `joints_of(scene, rig)` → `{"s0.lift", "s0.tilt", "s0.side", "s0.t1.run", …}`, `RIDES[drive or joint name]` = the last Build's.
  Signs: lift + = up, tilt + = front up, side + = left up, run + = forward.
- **Another ground (0861b, the live ground):** append `fn(scene, rig)` to `track_ride.GROUNDS`; it returns a `cast` or None.
  It is asked at Build, before the terrain and the floors.
- **Hooks added to `blender/drive.py`** (any thing that stands in its own way may use them): `PLACES` (fn(item, track, surface,
  z) → (places, notes) or None), `MEASURES` (fn(scene, item or None, ob) → `front`, `ref`, `foot`, `kind`, or None),
  `BAKE_HOOKS["*"]` (every kind).
- **A drawn track (0868b)** needs nothing of its own as long as it is an `FRTrack` with `drive`, wheels and parts: the run joint
  is set as what it Follows. Its outline is read from its parts (`track_ride._measure`); one drawn as a single object has to
  give its lower outline there.
