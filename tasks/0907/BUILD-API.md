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
→ in and down from −4.2 to −19.4 / −20.2 → a sleeper goes down at `SET` = −2.55 → the first wheel of the train on the new track at about −21.8 → clips at −26.5. Sleepers stay where they lie: `places()` gives
their places on the line, the machine only decides how many are there.

## What should move (draw each as a node of its own: `Part.node`, `Module.moving`)

| Part (names begin with) | Module | How |
| --- | --- | --- |
| `GRIPPER`, `JAW`, `PRESS`, `SLEEPER` | `lay_unit` | up and down between the chute (about `lift` = 0.45) and the ballast (0), once per 0.60 m; the jaws ± 0.06 m outwards |
| sleepers on the chute and the belt | `track_layer` | forward one place per sleeper: 0.31 m on the belt, 0.71 m on the chute; then the first one is gone and the row is as before |
| `TRACK SHOE`, `TRACK LINK` | `layer_crawler` | round the loop by the metres driven; one shoe further = the same picture |
| the whole gantry | `track_gantry` | along the train by its Number `back` (0 … 3 now: raise it, or move it in the scene); `holds` = layer / none |
| `CLAW` and what hangs on the chains | `track_gantry` | down to a stack: from 1.66 to 0.20 + 0.335 × layers above its own rails |
| the stacks | load `sleepers` | `layers` 4 → 1; an empty wagon has `loads` = [] |
| `PRESS ARM` | `clip_place` | in and out 0.05 m at every sleeper |

## Open

- On a finished track the crawler stands in the sleepers: the train only makes sense with the track half built. That is why nothing is offered until 0907d.
- The track with fewer clips pressed on (between `SET` and `CLIPS`) is not drawn apart: 0904's sleepers come with their clips on.
