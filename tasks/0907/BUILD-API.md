# Hand-over 0907c → 0907d: the train that builds track

Shapes only: nothing moves yet, and the four vehicles and the train are **not offered** (`Start.offered` is False; the unit has no such switch: see "Open").

## Where things are

| File | What |
| --- | --- |
| `core/rail_lay.py` | the rails' way and which sleepers are down, as functions of `u` = metres ahead of the laying machine's crawler. Pure. `rail(u)` → y, z of the left rail's head; `places(front, first, last)` → where sleepers lie; `SET`, `CLIPS`, `LAID` … |
| `core/vehicles/trains/track_layer.py` | the beam `track_layer`, crawler `layer_crawler`, `lay_unit`, `lifted_bogie`, the two ends `layer_tail` / `layer_seat` |
| `…/track_layer_cab.py` | head `layer_cab` with the pick-up arms |
| `…/track_wagons.py` | `track_feeder`, `track_flat`, `clip_place`, load `sleepers` |
| `…/track_gantry.py` | thing `track_gantry` |
| `…/starts_track.py` | the starts and the unit `track_train` (`wagons`, `kind`, `gantry`) |
| `…/_works.py` | shared numbers and pieces: beams, railings, clamps, `ties()` (0904's sleepers), chains, rams |
| `tools/track_train_sheet.py` | pictures with the track half built: `cars()` = every vehicle's place, `track()` = how the scene is put together (0907d's scene does the same with `blender/rails.py`) |

## The line

`u = 0` is the crawler's pivot = `lay.pivot["front"]` of `rail_track_layer`. The machine drives to +. In order: rails lie ready at y ± 1.62 on the ballast → lifted from u = 12.9 → past the crawler
→ in and down from −4.2 to −19.4 / −20.2 → the next sleeper waits at `WAITS` = −3.53 → it goes down at `SET` = −2.55 → the first wheel of the train on the new track at about −21.8 → clips at −26.5. Sleepers stay where they lie: `places()` gives
their places on the line, the machine only decides how many are there.

## What should move (draw each as a node of its own: `Part.node`, `Module.moving`)

| Part (names begin with) | Module | How |
| --- | --- | --- |
| `CARRIAGE SIDE / BEAM / HEAD / ROLLER`, `COLUMN BUSH`, all of the next row | `lay_unit` | back 0.98 m to the sleeper that waits (`track_layer.WAITS` = -3.53), forward again to `SET` |
| `GUIDE COLUMN`, `GRIPPER`, `JAW`, `PRESS`, `SLEEPER` | `lay_unit` | up and down: `lift` = 0.38 at the table, 0 on the ballast, once per 0.60 m; the jaws ± 0.06 m outwards. Room is there for 0.42 (test) |
| sleepers on the chute and the belt | `track_layer` | forward one place per sleeper: 0.31 m on the belt, 0.355 m on the chute (between two dogs), the last one slides onto the table |
| `TRACK SHOE`, `TRACK LINK` | `layer_crawler` | round the loop by the metres driven; one shoe further = the same picture |
| the whole gantry | `track_gantry` | along the train by its Number `back` (0 … 3 now: raise it, or move it in the scene); `holds` = layer / none |
| `CLAW` and what hangs on the chains | `track_gantry` | down to a stack: from 1.66 to 0.20 + 0.335 × layers above its own rails |
| the stacks | load `sleepers` | `layers` 4 → 1; an empty wagon has `loads` = [] |
| `PRESS ARM` | `clip_place` | in and out 0.05 m at every sleeper |

## Worth knowing

- The machine is drawn at work: its rail arms reach 1.77 m from the middle (its sides 1.50), the crawler and the blade stand on the ballast, 0.40 m under the rail. To travel over a finished track the arms fold in and the crawler, the blade and the gripper lift: not made yet.
- The clip wagon's belt has no guides at its sides: the gantry's claws come down there. The machine's own guides open like a funnel at the joint.
- The gantry's arms swing in over the rails round their post (`ARM POST`); drawn they look forward.
- The gantry's cab is entered by a ladder that folds down at its back, while no stack is under it.

## Open

- On a finished track the crawler stands in the sleepers: the train only makes sense with the track half built. That is why nothing is offered until 0907d.
- The track with fewer clips pressed on (between `SET` and `CLIPS`) is not drawn apart: 0904's sleepers come with their clips on.
