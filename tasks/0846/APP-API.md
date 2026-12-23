# APP-API – paths in the app (task 0846c)

For **0846d** (drive it yourself), **0847a** (wheels turn and steer), **0839e** (a ship's line in the view). The core: `CORE-API.md`.

| File | What |
| --- | --- |
| `blender/drive.py` | `scene.fresing.drives` (`FRDrive`): the thing, its path, what it stands on, Build |
| `blender/steps/drive.py` | the step "Drive" (`DRIVE`, number 18): hooks only |
| `blender/drive_view.py` | paths in the 3D view with no button first – **knows nothing about drives** |
| `blender/drive_dots.py` | the drives' `Source` for it – the example to copy |
| `blender/ops_drive.py`, `ui_drive.py` | buttons, "Draw a path…", 4 Motion > Drive along a path |

## A drive

`drive.add(scene, ob, points, z=None, kind="glide", preset="")` → its item · `get`, `active`, `drive_of(scene, ob)` · `read(item)` →
`core.drive.Drive` (**shared: never change it**, the core's edits give a new one) · `write(scene, item, drive)` → stored, its steps
get their new length (no undo step: the caller pushes one, `ops_panels.undo_step`) · `track_of(scene, item, fps)` → the plan, kept.

- What is stored: `thing`, `data` (`core.drive.to_data` as JSON), `speed` (m/s), `radius`, `ride`, `front`; `home` while an animation
  is built. `measured` is worked out again. `Drive.extra["z"]` = the height the path starts at (which floor).
- The place that follows the path is the **middle of the feet**. `standing(item, W)` = from the thing's own coordinates to there
  (x ahead, y left, z up). `places(item, track, surface)` → its place at every row.

## A kind of vehicle (0846b, 0847a)

- A module `core/drive_*.py` or `core/vehicle_*.py` with `drive_models.register(` in it is found by itself; the panel shows the
  choice "Drives as" as soon as there is more than one kind.
- `drive.MODELS[kind] = fn(item, drive)` → a model with the item's own numbers (its measured wheelbase). Without it: `make(kind, preset)`.
- `drive.SPEEDS[kind]` = m/s of a new drive · `drive.SURFACES[kind] = fn(scene, item)` → a `core.drive.Surface` (the sea). A surface
  without `walk` carries the thing level at `height(x, y)`.
- **`drive.BAKE_HOOKS.setdefault(kind, []).append(fn)`**, `fn(k, b, item, ob, track, f0)`: called by Build after the thing's own keys;
  row i of `track` is frame `f0 + i`. **`drive.joint_keys(k, joint, label, f0, values)`** keys a joint at every frame and says which
  two steps move it at the same time (the later one takes over).

## Lines in the view (0839e)

```python
from . import drive_view as V

class Courses(V.Source):
    def shown(self, context): ...              # the V.Line's to draw now: way (n, 3), dots, real, notes, active; KEEP them
    def work(self, context, line): ...         # a V.Work on a copy: move, slide, turn, add, delete, rest, keep, ground
    def outline(self, context, line, row): ... # (k, 3) round the ship there
    def words(self, context, line, dot, row): ...
    def menu(self, layout, context, line, dot, row): ...
V.SOURCES.append(Courses())                    # at register()
```

- A `Dot` has a `kind`: "point" and "stop" are dragged over the ground, "speed" and "heading" along the line; the wheel turns every
  dot but a plain point. `row` = where on `way` it sits.
- `Work` methods change the copy and set a new `work.line`; they return the dot in the hand. `ValueError("a sentence")` = refused, said
  beside the mouse, the line stays. `rest(budget)` is called about 20 times a second while it is held: work on the real way there.
- One undo step per edit is pushed by `drive_view`. Nothing is written before the mouse button is let go.
- `V.edit(context, source, line, lambda w: …)` = one edit from a button. `V.STATE["tool"]` = something with `line`, `words()` that is
  being drawn (`ops_drive.Tool`).
- `shown` is asked at every mouse move and redraw: a kept line costs nothing, one worked out there makes the whole app slow.
