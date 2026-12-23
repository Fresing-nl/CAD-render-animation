# SCENE-API – several vessels in the scene (task 0839b)

For **0839c** (kinds), **0839d** (foam, wake, waves per vessel), **0839e** (panel, the line in the view), **0843b**, **0844b**
(the 3D page), **0838**. Code: `blender/vessel_sail.py`, `core/thin_keys.py`; the sums: `TRACK-API.md`.

## What a project keeps

`scene.fresing.vessel` (`FRVessel`): `ships` (`FRShip`), `ships_index`, `belongs` (which model root goes with which vessel,
by part id; without a row a model goes with the hull its foot stands on – its lowest parts no joint moves), `others` (STILL | NEAREST: what stands on no vessel). An **empty list = the one vessel of before**, to the byte.

| `FRShip` | |
| --- | --- |
| `uid`, `name`, `own`, `kind` | `own` (at most one) = the scene's own vessel: the Vessel deck, or what "Vessel motion" moved before; its rig keeps the names `FR Vessel` / `FR Vessel pivot`. `kind`: "" until 0839c |
| `auto_size`, `length`, `beam`, `roll_period`, `bow_turn` | the hull; `bow_turn` turns the bow that was read from the outline |
| `turn_radius`, `top_speed` (kn), `spin` | 0 = a usual value (`core.vessel_track.Ship`) |
| `sails`, `points`, `speed` (kn), `begins`, `ends`, `wait` (s) | her line: `FRShipPoint.at` in the scene's x, y; own speed, stop, astern per point |
| `m_*` | measured, derived: never set them (`m_length = 0` = measure again) |

A prop, light, empty the user gave to a vessel himself: `ob["fr_goes_with"]` = a uid or `ASHORE`.

## Calls

```python
from fresing_render.blender import vessel_sail as VS
sh = VS.add(scene, [model_root], "Tug")         # ValueError with a sentence; no objects + Vessel deck = the own vessel
VS.set_line(sh, [VS.start_of(scene, sh), (200, 0), {"at": (400, 90), "speed": 6, "stop": 30, "astern": False}])
VS.give(scene, objects, uid | VS.ASHORE | "")   # then vessel_motion.changed(scene)
VS.remove(scene, uid)
VS.problems(scene)          # everything to say before Build, each a sentence (= notes + cannot + meets)
VS.hull(scene, sh)          # Hull: mid, psi, length, beam, box, pivot, inside(x, y); where she was put
VS.trip(scene, sh)          # (Trip | None, why not) – kept; Trip.tight = draw red, Trip.seconds, Trip.line()
VS.assign(scene)            # {object name: uid | None}: who goes with whom; VS.ship_of(scene, ob)
VS.ships / ship / own / sailing(scene), VS.has_line(sh), VS.is_keyed(sh)
vessel_motion.rig_of(ob)    # the empty that moves an object (instead of vessel_motion.rig("pivot"))
```

Keep a vessel's **uid**, not the `FRShip`, across `add` / `remove` (a list that grows moves its rows in memory).

## Before Build, Build, after

- **Before:** every vessel lies where she was put and moves on the waves there (built-in sines on drivers).
- **Build** (`VS.bake`, before swinging loads, camera, hoses, cables) keys the rig of every vessel that sails: x, y, z, roll,
  pitch, turn, each thinned to 1 mm / 0.01°, linear. Then the camera; then `VS.refine`: a vessel far from the camera rides
  only on the waves drawn out there (the camera's rides and the swing are worked out once more when that changed something).
- **After:** strength, sea: keyed again at once along the built line. A line, speed, size, or a vessel put elsewhere or removed: the
  film stays as built and asks for Build & play (`animation.STALE`). Stop: every vessel lies where she was put again.
- The film's frame 1 = second 1 / fps of the sea; `wait` counts from there.

## The rig

`FR Ship <uid> vessel` → `… pivot` (the own vessel: `FR Vessel` → `FR Vessel pivot`), models and things on board hang on the
pivot by the same Child Of as before. Chains for Still, Level and hanging loads are made when needed. A vessel's whole
motion: `M = T(x, y, z) · Rz(q) · Ry(pitch) · Rx(roll) · B`, `q = psi − π`, `B = Rz(π − psi0) · T(−pivot)`. Still = M without heave,
roll and pitch: such a part still sails and turns with her.

## For the next parts

- **0839c:** a kind fills `roll_period`, `turn_radius`, `top_speed`, `spin` (and `core.Response`'s numbers in `VS._sea`).
- **0839d:** the foam round the hulls ("FR Sea: hull foam") is ONE object: it goes along only while everything that floats goes with
  one vessel; with two it stays behind. Place per frame: `VS.trip(scene, sh)[0].track(times)` in the sea's coordinates.
  `vessel_work`'s "Ahead" (the water runs past) and a line on the own vessel together are named by `problems`.
- **0839e:** `problems()` takes 0.1 – 1 s on a big model: never at a redraw – ask when a line is let go, keep the answer. While a point
  is dragged draw from numbers and write `at` at the release. The first point: `VS.start_of(scene, sh)` (the point of the hull that
  follows the line, a little ahead of her middle) – then the film starts exactly where she lies. Buttons are there:
  `fresing.ship_add`, `ship_remove`, `ship_goes_with` (no panel, no guide, no tour yet).
- **0844b:** on the 3D page the vessels stand still; `web_left_out` says so and there is no Film while one sails.
- **0838 / 0843b:** nothing here reads or writes the wake.
