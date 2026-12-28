# Ready-made camera moves – what `core/camera_moves.py` gives (0854a → 0854b, c, e)

No Blender in it. Tests: `tests/test_camera_moves.py`. Metres, degrees, seconds; z up; the front of a model is −Y.

## In one look

```python
from ..core import camera_moves as cm

ground = cm.ground_of(lowest_z, highest_z, floor=floor_z or None, water=waterline_z or None)
model = cm.Subject(lo, hi, ground)                    # logic.cached_bounds; points= for a tighter picture (below)
part = cm.Subject(plo, phi, ground)                   # only for a move round / to a part
move = cm.make(cm.Choices(kind="ORBIT", turn=180.0, height="EYE"), model, part_or_None, aspect)   # width / height
f = move.sample(fps)                                  # or move.poses(times_s), move.at(t)
f.matrices()                                          # n x 4 x 4 camera matrices, f.lens (mm), f.focus (m)
move.seconds, move.notes, move.closed, move.distance
```

- **Store only the choices** (the fields of `Choices`) and the part's name. Same choices + same box + same ground = the
  same move, bit for bit; a changed model gives a move that fits it at the next Build.
- **The panel:** `KINDS[id]` = label, tooltip, which options it has (in order), `part` = may take a part, `turns` = the
  turns to offer. `OPTIONS[key]` = label, items `(id, label, tooltip, value)`, default. A choice the kind does not have
  is not looked at. The enum **numbers** are the step's own: give each a fixed number, new ones at the end.
- **Kinds:** `ORBIT` · `LOOP` · `PUSH_IN` · `PULL_OUT` · `CRANE_UP` · `CRANE_DOWN` · `HERO` · `SLIDE` · `TOP_DOWN` · `TOP_UP` ·
  `FLY_OVER` · `FOLLOW` · `FOCUS_PULL` (0854e, below).
- **Wrong choice / no size:** `ValueError` with a sentence for the user.

## Time

- `Choices.seconds=None` = the pace rule (6.0 s → 6.6 s on the 8 m crane, 8.5 s on the 130 m ship; Quick x 0.7, Calm x
  1.5). Show it as the step's length when the move is added; when the user types a length, pass it as `seconds`.
- `motion` / `ramp` are the step's own Motion and Ramp (`camera_path.ramped`, as today). A Loop is always even.
- `sample(fps)` has a picture at both ends; a **Loop leaves out the last** (it is the first of the next round). When the
  step needs a key on its last frame: `move.at(move.seconds)` = the first place again.
- Keys: go from the matrix to a quaternion and call `make_compatible` with the one before. Straight above (Top-down) a
  "track to" constraint is undefined: use the matrices.

## The ground

`ground_of(lowest, highest, floor, water)`: the higher of floor and water; one that lies above the whole model does not
count; with neither, the lowest point. For a ship give the water (`scene["fr_waterline_z"]`), at a quay the quay's
floor too. It is **one height**: on hilly terrain give the highest ground near the model, or check the way with
`cameras.blocked`. No camera goes lower than 0.3 m above it (less beside a small thing); "Person's eye" = 1.7 m above it.

## What it holds to

- Every corner of `move.subject` (the part, or the model) stays in the picture the whole way, and the camera stays out
  of its box. The one kind that cannot: Slide with Look: Straight ahead (its middle stays in; the note says so).
- **It does not see the other parts.** A move round or to a part may pass through the rest of the model: note `AMONG`.
- `move.notes`: `code` + `text` for the panel (keep a row for it: the panel stays still): `SMALL` (smaller than a
  person: the eye is lower) · `FAR` (a part high up seen from the ground is small) · `PASSES` · `AMONG` · `SAME_SIZE` ·
  `UNDER` (the part lies under the ground / water) · `LEAVES` · `THROUGH` (`swing`).

## Helpers for the doors (0854c)

- "Fly around this" = `ORBIT` + the part; "Push in to this" = `PUSH_IN` + the part with
  `side=cm.facing(model, part)`: the model's corner nearest to the part. **Work it out when the step is added and store
  the number** – else the move can change sides when the model does.
- `cm.side_of(camera_place, model.centre)` = the `side` that makes a move start where the camera already is.

## "Move to" as an arc

`cm.swing(a, b, middle, lens=(mm, mm), box=model, seconds=, motion=, ramp=, aspect=)` → a `Move` from camera matrix `a`
to `b`, exact at both ends. Side, height, lean and the model's size in the picture go evenly from one to the other
(today's straight line from top to side makes the model 1.4 times as large half way). With `box` it widens where it
would cut the model or the ground; when that is not possible: note `THROUGH`. It is not switched on anywhere: "Move to"
is a step users already have, so 0854b offers it as a choice and never changes an existing step.

## Curves (0854d)

`move.places(n)` → n places + the way the arc heads at each (for the end directions). A point every 30° = 13 for a
whole turn.

## Shake

`Choices.shake` = `HANDHELD` · `WALK` · `VEHICLE` · `DECK`, `strength`, `seed`. A turn only (0.25 – 0.6°), so it looks the
same at 3 m and 130 m and never moves the camera into anything. It comes and goes in 0.6 s at both ends; in a Loop it
runs on. The move stands a little further back to leave room for it. For another camera (0854e): `cm.shake_at(kind, t,
seconds, strength, seed)` → radians up / sideways / lean.

## Fly-over, Follow, Focus pull (0854e)

- **`FLY_OVER`**: all of the model in the picture at the start, its far end at the end; what it has passed leaves the picture (note
  `OVER`). `cm.long_side(model)` = the side it comes from by itself.
- **`FOLLOW`**: `make` gives where the camera stands (twice as far as the part just fits); **`cm.follow(move, track, fps, ground=None)`**
  takes it along: `track` = the part's middle per picture (n x 3), `ground(x, y)` = heights it stays above. The lag is 0.25 / 0.6 / 1.2 s,
  less when the part is so quick that the camera would stay more than a quarter of its distance behind.
- **`FOCUS_PULL`**: `make(choices, model, near, aspect, other=far)`; `move.pull` = when, how wide, the f-stop; `frames.sharp` = the
  distance per picture. `pull.near` / `pull.far` may be n x 3 when the parts move. Notes `PICK`, `NO_PULL`, `HIDES`, `FAR_SMALL`.
- **`cm.shaken(matrices, angles)`** lays `shake_at`'s angles on any camera's matrices.
- `swing` keeps every corner in the picture (0.97 of it), or what the two cameras themselves show.

## Speed (4-core web machine)

One moment 0.1 – 0.2 ms; placing a move 0.5 – 3 ms from the box; 10 s at 50 pictures a second about 1 ms more. With
`points=` (corners of the parts' boxes; keep the `Subject` as long as the model is the same): 3,000 points about 10 ms,
25,000 points 25 – 70 ms. Use the box while a slider moves on a big model.
