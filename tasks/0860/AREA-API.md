# Outdoor pieces – hand-over note (task 0860g)

For **0860h** (a yard made by rules), **0863** (a real place) and the task that puts them in the Outdoor tab. Pure Python,
no Blender: `fresing_render/core/area_pieces.py` (the pieces, their ground, their data) and
`fresing_render/core/area_shapes.py` (their meshes). Picture: `tasks/0860/area_sheet.jpg` (`area_sheet.py` draws it).
Metres, z up. Nothing in the app uses them yet.

**What was there already and is not made again:** buildings, their aprons and the workshop's own yards (0630), roads and
junctions (0629), rivers, ponds and lakes (0631), the grounds' looks and borders (0800).

## 1. The pieces – each is a stamp of the terrain

| Kind | Order | What it does | Settings (default) |
| --- | --- | --- | --- |
| `ground_pad` | 60 | level (or tilted) ground at any height and angle, banks to the ground round it | `outline`, `plane` (c, gx, gy), `margin` 2, `bank` 2 (= 1 : 2), `slot` 1 |
| `surface` | 65 | asphalt / concrete / gravel inside an outline | `outline`, `surface`, `plane`, `drain` side · channel · ridge, `fall` 0.015, `at`, `axis` (unit vector), `pitch` 0 (m between channels, 0 = one), `edge` none · flush · kerb, `kerb` 0.12, `gaps` ((m along the outline, width), …), `bank` 3, `ragged` 0.4 (gravel), `slot` |
| `quay` | 85 | wall, coping, kerb, bollards, fenders, ladders; the bed dug in front | `points`, `closed`, `water` left · right, `top`, `depth` 6, `level` (the water), `wall` concrete · sheet, `width` 1.5, `apron` 3, `berth` 20, `bank` 2, `kerb` 0.2, `bollards` 20, `fenders` 10, `ladders` 30 (m between them, 0 = none), `slot`, `bed_slot` |
| `fence` | 96 | mesh or palisade, corners, gates; never changes the ground | `points`, `closed`, `style` mesh · palisade, `height` 2, `post` 2.5, `gates` ((m along, width, "swing" · "slide", open 0 … 1), …) |

Orders of the others: road 30 · workshop yard 70 · building, pond, lake 80 · river 81 · the machine's pad 90. A later one
wins the ground where two meet.

- Every piece also has `id` and (not the fence) `reach` = how far its banks go. **`reach` is worked out** – by `add`,
  `change`, `write`, and longer by itself when a brush raises the ground beside; leave it out of written data.
- **The grid shows through:** the drawn ground follows the terrain's grid. A slab lies 1 cm (+ a little where falls meet)
  over its ground; a quay's wall is at least 2.9 grid steps thick (`q.body`), so the ground's vertical step stays inside
  it, and the ground stays level behind it for at least 1.5 steps more.
- **A quay's open ends:** the bed rises to the top over `q.run` = depth × bank metres at each end. A quay shorter than
  2 × run never reaches its depth (`problems` says so). `closed` with the water inside = a basin (dug wall to wall),
  outside = a pier.

## 2. Making and changing them

```python
from fresing_render.core import area_pieces as A

A.add(t, A.surface(t, outline, "asphalt", "channel", edge="kerb", gaps=((20, 6),)))    # the best plane on this ground
A.add(t, A.pad(t, A.rectangle((x, y), 40, 18, 25)))                                    # z=None: as much cut as fill
A.add(t, A.pad_under(t, building))                                                     # a workshop building, aprons too
A.add(t, A.quay(t, line, toward=(x, y), level=-1.4))                                   # the water on the side of (x, y)
A.add(t, A.Fence(points=line, gates=((A.nearest(line, x, y), 6, "slide", 0),)))
A.change(t, "surface 1", surface="concrete")     A.move(t, "surface 1", 5, 0, turn=10)     A.remove(t, "surface 1")
```

- Refused = `AreaError` (a `TerrainError`) in a plain sentence; nothing has changed then.
- **Use `A.add` / `change` / `remove`, not `t.add_stamp` / `move_stamp`:** they measure the banks, also of the pieces on top.
- `surface(at=(x, y, z))`: the top meets that point – a road's end, a door's apron, a quay's `top`. `at_line=(x, y)`: a
  point of the channel. `down=` degrees: where the rain goes on level ground. `grade=`: the most it follows the ground.
- **Water:** a quay digs its berth but brings no water:
  `water.add_body(t, water.Lake(id=…, seed=A.berth_point(q), level=q.level))`. Land lower than `level` within reach of
  the quay's end floods too, as any lake does.
- `A.work(t, id)` = m³ cut and filled + a sentence. `A.problems(t, id)` = what is wrong, in words (nothing is refused).

## 3. As data

`A.read(t)` → a list of plain dicts; `A.write(t, list)` puts them on, all or none. Any setting may be left out, the `id`
too. Order in the list does not matter: a pad is measured before what lies on it.

```json
[{"kind": "ground_pad", "outline": [[0,0],[40,0],[40,18],[0,18]], "plane": [1.2, 0, 0]},
 {"kind": "surface", "id": "cars", "outline": [[0,-30],[40,-30],[40,-4],[0,-4]], "surface": "asphalt", "plane": [1.0, 0, 0.015]},
 {"kind": "fence", "points": [[-5,-35],[45,-35]], "gates": [[20, 6, "slide", 0]]}]
```

They are saved inside the terrain's own store (no new Blender field). `terrain.STAMP_MODULES` loads the module when a
store names a kind; an app from before this task refuses such a store in words.

## 4. Drawing them

`A.sync(t, cache, detail="full" | "simple")` → `Drawn(parts, changed, removed)`: `parts[id]` = an `area_shapes.Mesh`
(`arrays()` for `foreach_set`, as `workshop.Part`; `kind` counts in `area_shapes.KIND_IDS`). Keep one `cache` dict per
terrain. A fence is new too when the ground under it changed. Pads and gravel without an edge have no mesh.

- `area_shapes.KINDS` = 15 surface kinds with a plain colour each: they need looks. `SEE_THROUGH` = the fence's wire and
  the simple palisade: one flat sheet with UVs in metres, made to be drawn with holes.
- The Blender side must refresh `sync` after a brush stroke (fences) and write only `changed`.

## 5. Measured (4-core web machine, one run each)

| Hilly ground | pad | surface | quay 240 m | fence 640 m | all meshes | move a surface | open |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 300 × 300 m, 0.5 m grid | 30 ms | 50 ms | 112 ms | 22 ms | 84 ms | 108 ms | 63 ms |
| 1,000 × 1,000 m, 1 m grid | 19 ms | 19 ms | 39 ms | 11 ms | 108 ms | 49 ms | 70 ms |

Triangles: surface 80 × 50 m 294 · quay 240 m 7,226 · mesh fence 640 m 12,012.

## 6. Limits

- **The sizes are the usual ones, not taken from a standard** (falls, kerbs, fenders, ladders, posts). Only a quay's top at
  least 1.0 m over the highest water has a source (study 0635, `SOURCES.md` 9). It looks right; it is no design.
- No retaining wall: a pad cut or filled more than 6 m says so and gets a bank. Two overlapping surfaces: `problems` names them.
- A bank ends after 60 m at most, in a step then (said by `problems`).
- A road's end does not join a surface by itself: use `at=` with the road's height there.
- On a cliff in the ground a fence stands in steps, its lower edge following the ground.
