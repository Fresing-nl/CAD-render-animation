# SLOT-APP – the deep, narrow slot in the app (task 0920)

For **0879b** (a cable run inland) and the private practice film. Branch until it is on `main`: `claude/sweet-wright-eyxpwf` (it holds
0874 and 0861c). The solver: `tasks/0861/SOIL-API.md`, "A deep, narrow slot".

## The user's way

4 Motion > Live ground: click the digging part (a block, a boom with a CAD chain) and tick **Moves the ground**, or click a wheel of a
chain the app made (4 Motion > Tracks and belts) and press **The chain on it**. Then, for that part, tick **Digs a narrow slot**. The
defaults give the film. Depth = the part's own: lower its joint and the slot gets deeper.

## What is stored – the part's row, `scene.fresing.soil.parts[i]`

| Field | Default | Words |
| --- | --- | --- |
| `slot` | off | Digs a narrow slot. While it is on, `press` and `takes` do not count |
| `slot_width` m | 0 | 0 = the part's own width |
| `slot_hold` m | 0 | Stays open: the length of the cable guide or box behind the boom |
| `slot_within` m | 6 | Shuts within: metres the part goes on, not seconds |
| `slot_own` | on | As the soil does (clay stays open, the others fall shut) |
| `slot_shuts` % | 100 | Falls shut, when `slot_own` is off |
| `slot_up` % | 10 | Comes up |
| `slot_heaps` | BOTH | BOTH, LEFT, RIGHT (as the part goes), AWAY |

## From a script (an example, a kit, a test)

```python
from fresing_render.blender import ops_soil, soil
ops_soil.tick(scene, [track, …], press=True)          # what the machine stands on, first: it tells the height of the ground
ops_soil.tick(scene, [block], slot=True)              # a plain block or a boom that digs a slot
ops_soil.tick_chain(scene, item, slot=True)           # a made digging chain: item of scene.fresing.tracks
row = soil.row_of(scene, block)                       # its settings, the table above
row.slot_hold = soil.hold_for(scene, row, guide)      # m from the digging part's back to the back of the cable guide
```

- **The cable guide is not ticked.** Ticked as an ordinary digging part it stands in the slot and would shovel it out: it is refused, with the
  reason and the metres for "Stays open".
- **The chain runs only when a step runs it:** `ops_tracks.add_motor_step(scene, item)`, then its `start` and `duration`. The side that digs has to
  carry the soil up: `item.reverse = True` when it goes down there (the teeth lean with it; before `tick_chain`). Build warns when a digging chain
  stands still, or runs so nearly whole links a picture that it seems to (`chain_make.after_build`).
- A boom that slides out: nothing to do, the slot follows its length.
- Other code reads the ground as before: `soil.height_at`, `soil.dug`; what lies under it, also where the slot is shut again:
  `soil.run_of(scene).sim.f.profile(x + h, y + h)` with `h` = half a cell (`run.shift()`), heights less `f.z0`.
- `slot` is one choice of the part, so the same film comes out of Build, a jump, the queue and a saved project.

**It looks right, it is no calculation** of depth, forces or stability.

## The example

`blender/slot_example.py` on `test_slot_box.step` (`tools/make_test_slot_box.py`: a plain box on two long tracks, one cable over one arc): `set_up(scene)` = the 60 m film with 4, 10 and 2 m deep, `set_up(scene,
**SHORT)` = 16 s down to 4 m; `result(scene, frame)` = the numbers (cables over the bottom, soil on them, width, depth). Two things a machine of
your own needs too: its cable shoe turns so that it follows the bottom the nose cut (`shoe_at`), and in a bend it is steered so that the boom,
not its middle, runs along the way (`way`: headings).
