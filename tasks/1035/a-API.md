# 1035a · Mountains, hand-over to h, j, l and z

Shape and cover below the 30 m of the height data, rock that stands on the steep ground, stones, snow, ice. Local metres, east, north, up.
No download, no saved field, no button. **Same input and `seed` = same land.** Kinds are rows of numbers (`core/mountain_kinds.KINDS`):
`high_alps fjord_wall british_hills south_limestone desert_table volcano tropical wooded_range`.

```python
from fresing_render.core import mountain_kinds as MK, mountain_shape as MS, mountain_walls as MW
which, sure, why = MK.guess(z, 30.0, lat, country="CH", dry=0.4, volcano=False)      # a guess: the user's choice wins
m = MS.Measured(z, x0, y0, 30.0, ice=None)          # rows south to north, m; ice = the map's glacier cells (or None: guessed)
shape = MS.Shape(m, which, lat, month=7.0, seed=1, above_sea=0.0, cliffs=(), ridges=(), peaks=(), strength=1.0, sea=None)
sq = shape.square((x0, y0, x1, y1), 2.0)            # the square on the terrain's grid
```

**Input.** `z` reaches at least 100 m past the square (else refused). `above_sea`: add this to `z` to get the height above the sea (snow and tree
line). `cliffs` [(line, height m or None)] with the high side on the **left** of the way it runs, as the open map draws them; `ridges` lines;
`peaks` [(x, y, height in the measure of `z` or None)] – more than 40 m from the data is left out, with a line in `shape.notes`.
`strength` 0 … 1 = the user's "how rough". `sea`: level of a sea or lake, nothing is raised in it. Broken input: `MS.MountainError`, one sentence.

**Output `sq`:** `h` m; `cover` {rock, scree, turf, soil, snow, ice}, adding up to 1; `wood`, `dwarf` 0 … 1 (**for j**: how dense wood and the belt of
dwarf pine / heather above it may stand; `kind.wood`, `kind.dwarf` name plants as a default); `wet` 0 … 1; `slope` degrees; `wall` 0 … 1 = here
rock pieces stand; `streams` [{id, line (x, y, z), width m, area m², source "guess"}] running downhill all the way (**for g/water**: drop those beside
a stream the map has).

**Promise.** At every measured point at most 2 m off (`MS.missed(shape, sq)`; built for 1.85). Flat ground (under 4°) gets nothing.

**Anywhere, at any fineness (h):** `shape.height(x, y, spacing)` and `shape.cover(x, y, z, gx, gy)` are functions of the place, not of a grid. `spacing` (one number or one
per point) lets fade what is too small. `MW.far(shape, sq)` = all measured land round the square as one mesh, 2 m at the edge to about 60 m; it uses
the square's own points along the edge, so there is no step and no slit. Beyond the measured land: as before (`place_far`).
`shape.tree`, `shape.snow`: tree line and snow line in m above the sea; `MK.tree_line(kind, lat)`, `MK.snow_line(kind, lat, month)` without a shape.

**Pieces** (`core/mountain_walls`, drawn by `blender/mountain_pieces`):

| Call | What | Three levels |
| --- | --- | --- |
| `MW.skin(shape, sq, MW.Fine(...), near=, edits=)` | the walls: layers, cracks, overhangs up to half of `kind.stick` | far: none, the terrain's paint; normal: `Fine()` 3 m; near: `Fine(eyes=[camera], per_m=0.002, least=0.04)`, `near=60` also the ground |
| `MW.stones(shape, sq, eyes=, edits=)` | boulders; near `eyes` the scree's own stones | far: the few largest (`most=`) |
| `MW.glacier(shape, sq, edge)` | ice with crevasses and dirt bands | `edge` 4 / 2 / 1 m |

`skin(...).under` and `glacier(...).under` (m, on the square's grid): lower the drawn terrain by this, else it shows through. The land's own height stays `sq.h`.
`MP.mesh(name, mesh, kind)` and `MP.stones(name, stones, kind)` make the objects; `MP.group(kind)` is the look as a ground of the app's terrain (outputs of `ground_looks`).

**Names and changes.** A wall is `wall/<x>/<y>` (its 128 m tile), a boulder `boulder/<i>/<j>`; both come from the place, so they stay when the square, the
camera or the level changes. `edits` {id: {"delete": True} | {"move": (dx, dy, dz)} | {"size": 1.4} | {"turn": rad}}; a wall takes `delete` and `size` (how far it stands out).

**Guesses:** the kind when nobody chose, everything below 30 m, streams, stones, layers' thickness, snow and tree line by latitude (sources: `REF-a.md`).

## For z
1. After the terrain is fitted and before roads, water and houses: `sq.h` in place of the smooth heights **where the kind's slopes are** (add `sq.h - smooth` to the terrain as its own layer; roads and yards
   then cut through it as they do now). Houses, roads and water keep their height: weight the layer down to 0 within 6 m of them.
2. Ground slots: `rock, scree, snow` from `sq.cover` instead of the 38° rule in `place_fit`; `MP.group(kind)` through one hook in `ground_looks._slot_groups`.
   Attributes `fr_mt_cover`, `fr_mt_white`, `fr_mt_tone` per point.
3. Hand `sq.wood`, `sq.dwarf`, `shape.tree - above_sea` to j (`treeline`), `sq.streams` to the water, `MW.far` to h in place of its bare grid.
4. Leave pieces out where a road, building, water or rail lies (`skin(part=…)`, `edits`); run 1020a's world check with them.
5. One slider for the month (snow here, leaves in j), one choice for the kind, one for `strength`.
