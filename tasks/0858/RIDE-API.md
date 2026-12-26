# RIDE-API – the winch of a crane at sea (task 0858d), for 0858e and 0858f

The sums are `core/lifting_ship.py` (`SHIP-API.md`); this note is how one crane of a project asks for them.

## What a project stores

| Where | Field | What |
| --- | --- | --- |
| crane (`FRLiftCrane`) | `sea_mode` | OFF · PASSIVE · ACTIVE · TENSION |
| crane | `sea_on` | what the hook holds still against: `""` the seabed · `SHIP:<uid>` a vessel of the list · `THING:<part id or name>` |
| crane | `sea_on_name` | its name, for the words when it is gone |
| winch (`FRCraneWinch`) | `unit_stroke` m, `unit_period` s, `unit_min`, `unit_max` t | the passive unit; 0 = not known. In the crane's file: `winch.passive` = `{stroke, period, load_min, load_max}` |

On the hoist joint's motion empty: a driver on `delta_location[2]` (keys: the scene's seconds + `T0` -> metres), `fr_sea_winch` (what it
was worked out for; `"film"` when built) and, only while built, `fr_sea_built` (the settings of that film). Off = none of them.

## `core/lifting_sea.py` (no Blender)

| Call | Gives |
| --- | --- |
| `lying(motion, t, origin, turn_put=None)` | a `Ride`: a vessel that lies in the sea at the scene's seconds `t`; `turn_put` for a vessel of the list |
| `ride_at(t, x, y, z, roll, pitch, turn, turn_put, origin)` | a `Ride` from her places |
| `Ride.place(rest)` | (n, 3) where a place (as the ship lies still) is at each moment |
| `rise(ride, other, point)` | (n,) how much higher the point stands than on a still sea, over `other`'s deck |
| `hold(mode, u, dt, winch, unit, start, own)` | (what the winch leaves of it, share of the time at its limit) |
| `pay_out(ride, other, tip, hook, left, plumb)` | (n,) metres of rope at the hook, down is + |
| `numbers(...)`, `words(...)` | the panel's line |

## `blender/winch_sea.py`

| Call | Gives |
| --- | --- |
| `hoist(scene, crane)` | the hoist joint or None |
| `state(scene, crane)` | `''` or why the winch has nothing to do / cannot (a sentence without its full stop) |
| `refusal(scene, crane, mode)` | `''` or why a mode cannot be picked |
| `against(scene, crane)` | (the vessel of the list or None, its name, why it does not work) |
| `numbers_of(crane)` | (`K.Winch`, `K.Unit`), what is not entered is None |
| `_pose(scene, joint)` | (rope's top, hook, the hoist's axis) as the ship lies still |
| `_ride(scene, ship or None, t, sails)` | the **real** motion (ten minutes before the film included), never the camera's cut-down one |
| `_work(scene, crane, joint, tip, hook, last, film, mode=None)` | everything of one crane: `frames`, `paid`, `left`, `rise`, `numbers` |
| `LAST` | the same for each crane of the last Build |
| `slack(scene)` | inside: the winches stand still. `vessel_motion.at_rest`, `swing.straight` and the joints' CAD pose do it themselves |

**For 0858e (the checks):** `LAST[k]["numbers"]` has the film's worst; for a stretch of sea at a pose call `_work(..., film=False)`.
C13 / C14 want the *speed and acceleration of the rope*: `K.active` / `K.passive` on `rise(...)`, not a difference of the drawn keys
(they are thinned to 0.5 mm).
*Check along the path* (0833d, `lifting_sea.Clearance`) reads the crane inside `slack`: the hook goes with the ship there, and the row
says so (`lifting_sea.WINCH`). To take the winch in: `_work(...)["paid"]` moves the load along the hoist's axis at each second.
**`Numbers`** also has `bare` (± m the hook would move with the winch Off, over what it holds against). A built film keeps the line's
numbers on the hoist's motion (`fr_sea_numbers`); `at_limit` counts full rope speed **and** full acceleration.

**For 0858f (two cranes on one load):** each winch works by itself and Build says so; a shared load wants one `rise` for both.
**Order in Build:** `vessel_sail.bake` -> `winch_sea.bake` -> `swing.bake` -> floaters -> cameras -> `vessel_sail.refine` ->
`winch_sea.again` -> `swing.again`.
