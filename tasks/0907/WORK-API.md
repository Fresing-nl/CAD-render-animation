# WORK-API – machines that look after the track (task 0907b)

For **0905e2** (the moves as steps of the animation), **0907d** (the works train) and 0898 (stones that lie where they fell). No Blender in any of it: `core/track_work.py` says
how far every part is out, `core/vehicles/trains/work_*.py` draws the parts. Metres; x ahead; zero = the middle of the vehicle, on the rail.

## The six

| Design | Body | Its move | From |
| --- | --- | --- | --- |
| `rail_tamper` | `tamper` | `tamper(place, at)` | metres and the sleepers |
| `rail_regulator` | `regulator` | `regulator(place, begin, end)` | metres |
| `rail_ballast` | `ballast` | `ballast(place, begin, end, which)` | metres |
| `rail_grinder` | `grinder` | `grinder(place, begin, end)` | metres |
| `rail_crane` | `rail_crane` | `crane(u, to)` | 0 … 1, standing still |
| `rail_wire_car` | `wire_car` | `wire(u, to)` | 0 … 1, standing still (or rolling slowly) |

Everything is a function of where it is, never of the clock: keys can be set at any metre, in any order, and backwards works.

## One moment

```python
from fresing_render.core import track_work as W
at   = W.groups(sleepers, per=3)              # sleepers = metres along the track (0904's list, points included); per = the body's choice "per"
now  = W.tamper(place, at)                    # place = where the tines' middle is with the frame at the back = the vehicle's place + pivot x of the part "tines"
each = W.shares("tamper", now)                # {moving part: share}
```

`share` is what `parts.opened` and a rig's joints take: a turning part turns `share × far` degrees, a sliding one goes `share × far` metres. A part sits on the one its `on` names. Always start from the shape drawn with
`body_pose = "travel"`: every share is 0 there. (`body_pose = "work"` is for a still.)

- **Tamper:** the machine rolls on evenly, the frame stands still over the ground from 32 % of each group on (`GO`), dives, presses, opens, comes up, then springs on. `raised(x, rollers)` = how much higher the track lies behind the
  rollers (30 mm over 10 m): the 0904 track may take it, nothing breaks without. A rest of sleepers too few for a block is left out.
- **Regulator:** arms and side ploughs first, then the middle plough and the brush. `brush` = turns.
- **Ballast wagon:** four flaps, `which=(1, 4)` = the outer two. The stones that fall are one part, `STONES`, drawn with the pose "work" and the choice `stream`: show it while a flap is open.
- **Grinder:** the sparks are the part `SPARKS` of the pose "work": show it while `now["sparks"]`.
- **Crane:** legs → feet → boom → sections → turn. `hook` = metres of rope let out. `to` = any goal, `CRANE.pose("work")` is one.
- **Overhead-line car:** first up, then aside. The basket turns back what both arms turn, so that its floor stays level; whoever keys `arm` and `fore` himself sets `basket` from `wire()`'s last line.

## Parts drawn as long as the pose needs them

No joint says how long these are; between two poses they follow by moving their points from the one drawing to the other (same points, same order), as `tasks/0907b`'s films do:
`DIVE ROD` (tamper) · `PLOUGH RAM`, `BRUSH RAM`, `BRUSH LINK` (regulator) · `BOOM RAM`, `HOIST ROPE` (crane) · `SUCTION HOSE`, `FRAME RAM` (grinder).

## Limits

- The tines fit a pitch of 0.60 – 0.65 m on plain track. In points the long sleepers are followed, the rails in between are not looked at.
- At work the crane and the overhead-line car are higher than the wire (11.4 m and 8.8 m): `outline()` says so.
- Not made: the ballast cleaner, the stabiliser, the measuring train (a coach of 0905).
