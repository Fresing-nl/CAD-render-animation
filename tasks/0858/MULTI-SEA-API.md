# A load on several cranes at sea (task 0858f) – for tasks that build on it

| What | Where |
| --- | --- |
| who stands on what, mode, what it holds against | `blender/lifting_multi_sea.sides(scene, it)` → [`core.Who`] |
| do the cranes stand on different things | `is_apart(scene, it)` |
| the other cranes of one ship on the same load | `mates(scene, crane)` → [(crane, hoist joint)] |
| why the lift cannot be (sails, floats) / the winches do not go together | `refused(scene, it)` / `why(scene, crane)` – '' = fine |
| the panel's words | `line(scene, it, short=False)` → (words, red?) |
| numbers for Check | `sea_of(scene, it)` → `core.Sea` on `lift.sea`; rows `BETWEEN`, `SEA` |
| how much rope the winch gives while the load still stands | `engaged(scene, crane, frames)` 0 … 1 |

**Side** = `""` (stands still) or the vessel (`SHIP`, `SHIP:<uid>`, `…:LEVEL`). Hooks on one side: the hang empties ride the ship and get the
winches' common rope as `delta_location`. Two sides: the ride is off; `delta_location` and `delta_rotation_quaternion` take the
load from its table's pose to the pose hung from the real hooks: `R' = dR · R`, `t' = t + dt`.

**Not in it:** the web 3D page (the load of two sides as on a still sea), the jerk at pick-up, the load's own swing between two ropes.
