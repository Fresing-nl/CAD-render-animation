# The scatter core – hand-over note (task 0628a)

For the tasks that build on it: **0628b** (plants in Blender), **0628c** (the "Plants and rocks" step on the Outdoor
tab), **0629** roads, **0630** buildings, **0631** water, **0632** photo grounds, **0633** realism, **0644** building
site. Written 14 Dec 2026 with the finished core; changes after that go at the bottom.

Two modules, pure Python + NumPy, no Blender: `fresing_render/core/scatter.py` (`import … scatter as S` below) and
`fresing_render/core/plant_shapes.py` (`PS`). Tests: `tests/test_scatter.py` (the author's, with the golden list
`tests/data/scatter_golden.json`), `tests/test_scatter_breakers.py` (the independent tester's). Design and measurements:
`tasks/0628_prep/DESIGN.md`. The terrain's side (store format 2, `keep(reach)`, `drop_channel`, `snap_channel`):
`tasks/0627/TERRAIN-API.md`, last section.

Units: **metres**, radians; x / y on the floor, z up. Every refusal is an `S.ScatterError` (a `ValueError`) with a plain
sentence; the terrain's own refusals stay `T.TerrainError`.

## 1. What is stored, what is worked out

| Thing | Where | Saved |
| --- | --- | --- |
| Where a layer grows (painted 0 … 1) | the terrain's channel `"s_<layer id>"` (`layer.channel`) – inside the terrain's store | yes (bytes on the 1/255 grid; `channel_dab` keeps it there) |
| The layers | `sc.to_data()` – ONE plain JSON-ready dict (0628b: the text `fr_scatter` on the collection "FR plants") | yes – `fields.json` kind **choice** |
| The plants (points) | `sc.tiles[layer id][(tx, ty)]` – worked out by `sc.update(t, …)` | **never** (derived: made again after open / undo) |

```
{"format": 1,
 "layers": [{"id": "l1", "kind": "broadleaf", "source": "kind:broadleaf", "density": 1.0, "size": null,
             "seed": 1, "name": "Broadleaf trees"}, …]}          at most S.MAX_LAYERS = 8
```

`S.Scatter.from_data(d)` takes it back (no points yet: call `update`); a newer `"format"` or damaged data is refused in
words. **Same project, same plants, on any PC, after save + open** – tested bit for bit, and pinned by the golden list.

## 2. Kinds (`S.KINDS`, built in, never stored – a layer names its kind's id)

| id | words | group | cell m | size (scale) | height m | lod m | reach m | up_min | grows on (ground slot kind → share; missing = 0) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `broadleaf` | Broadleaf trees | plant | 9.0 | 0.75–1.25 | 12 | 70 | 7.0 | 0.82 | grass 1, mud 0.5, sand 0.2 |
| `conifer` | Conifers | plant | 10.0 | 0.8–1.2 | 14 | 70 | 4.0 | 0.77 | grass 1, mud 0.4, sand 0.3, rock 0.3 |
| `bush` | Bushes | plant | 2.9 | 0.6–1.4 | 1.4 | 35 | 1.0 | 0.71 | grass 1, mud 0.4, sand 0.3, gravel 0.1 |
| `boulder` | Boulders | rock | 3.5 | 0.3–1.6 | 1.0 | 30 | 0.8 | – | grass 0.6, gravel 1, sand 0.8, rock 1, mud 0.6, snow 0.5 |
| `stones` | Stones | rock | 0.9 | 0.15–0.45 | 1.0 | 20 | 0.2 | – | grass 0.3, gravel 1, sand 0.6, rock 1, mud 0.4 |
| `grass` | Grass | plant | 0.16 | 0.7–1.3 | 0.3 | – | 0 | 0.5 | grass 1, mud 0.25, sand 0.1, gravel 0.05 – **dense**: never points |

`S.Kind` fields: `id, words, group ("plant" | "rock"), cell, size, height, lod, grows, up_min, align (0 upright … 1 with
the ground), sink (share of the height pushed into the ground), variants (3 each), reach, dense, salt`. At most ONE
candidate per `cell` × `cell` square (so at full paint on full ground ≤ 1 / cell² per m²; two candidates of a kind are
at least `(1 - S.JITTER) · cell` = 0.2 · cell apart). A **dense** kind (grass) gives no points: 0628b makes it near the
camera with Geometry Nodes from the tiles' channel attribute `fr_tc_s_<id>`.

## 3. Layers

```python
ly = S.Layer(id="l1", kind="bush", source="", density=1.0, size=None, seed=1, name="")
```
- `id`: small letters, digits and _, at most 22 (`sc.new_id()` gives "l1", "l2" …); `ly.channel` = `"s_" + id`.
- `kind`: an id of `S.KINDS` – its rules (where it grows, cells, reach, sink, align).
- `source`: `"kind:<id>"` = an app-made shape (default: its own kind's) or `"lib:<picker key>"` = a picker prop (0628b
  instances its "FR lib" collection as it is, so its `fr_lib` stamp stays).
- `density` 0 … 1 (share of the kind's full density where the paint is 1); `size` None = the kind's, or (min, max) with
  0 < min ≤ max ≤ `S.SIZE_MAX` (20); `seed` 0 … 2³¹ − 1 (a new seed = "shuffle"); `name` ≤ 64 characters (default the
  kind's words).
- `ly.sizes` = (min, max) in use; `ly.reach` = the kind's reach × max size (how far stamps keep it off).
- A wrong value is refused in words when the layer is made (`S.check_layer`).

## 4. The live scatter (`S.Scatter`) – what 0628b / 0628c call

| Call | What | Cost (web machine, 4 cores) |
| --- | --- | --- |
| `sc = S.Scatter()` / `S.Scatter.from_data(d)` | empty / the saved layers (no points yet) | – |
| `sc.add(t, layer)` | adds a layer and makes its (empty) channel on the terrain – every tile dirty there; ≤ 8 | ms |
| `sc.remove(t, lid) -> bool` | takes a layer off **with its channel** (`t.drop_channel`: every tile dirty) and its points | ms |
| `sc.change(t, lid, density=…, size=…, seed=…, kind=…, source=…, name=…) -> bool` | new settings (all or none: refused in words); the layer's points worked out again; True when they moved | a whole layer: ≤ 0.2 s on 260 m |
| `sc.update(t, tiles=None, only=None) -> set[str]` | works out the plants of `tiles` again (the terrain's `take_dirty()` after a dab; None = every tile) – **plus the tiles near a stamp that came, went or changed** since the last update (a stamp keeps plants off `reach` m round it, past the tiles the terrain marks). Returns the layer ids whose points changed: rewrite only those layers' point meshes | a dab r 3 / 8 / 25 m: 4.5 / 4.7 / 38 ms; the whole 260 m site 0.43 s (5 layers painted at 0.5: ~28,700 plants) |
| `sc.layer_points(lid) -> dict` | the layer's points in tile order (the same order every time) | ms |
| `sc.count(lid)` | number of points | – |
| `sc.layer(lid)`, `sc.layers` (a list, in the user's order), `sc.version` (counts changes) | | |
| `sc.to_data()` | the dict of §1 | – |

**Order of calls after a brush** (0628b's `maker_terrain.AFTER_UPDATE` hook): the terrain brush or `channel_dab` →
`dirty = t.take_dirty()` (the terrain side writes its tiles) → `changed = sc.update(t, dirty)` → rewrite the point
objects of `changed`. Both sides must see the same dirty list: take it once, hand it to both. After open / undo
(terrain read back): `sc.update(t)` once (0.3–0.5 s in the worst projects measured).

**Painting a layer:** `t.channel_dab(ly.channel, x, y, radius, value, erase=False)` – the terrain's own brush; nothing
else writes a channel (code that writes one itself: `T.snap_channel` it, then `t.touch(rect)`).

## 5. Points (one dict of NumPy arrays, all the same length)

| key | what |
| --- | --- |
| `x`, `y`, `z` | where it stands (m, world); `z` = the ground's height, sunk by `sink × height × scale` |
| `yaw` | turn about its up direction, radians 0 … 2π |
| `scale` | × the source's own size (from the layer's sizes) |
| `var` | int32 0 … variants − 1: which app-made shape |
| `nx`, `ny`, `nz` | its up direction (unit; upright mixed with the ground's normal by `align`; `nz` > 0) |

`S.points(t, layer, rect=None)` gives them for any half-open rect `[x0, x1) × [y0, y1)` (None = the whole area): a
rect's points are exactly the part of the whole inside it. `S.tile_rect(t, tx, ty)`, `S.join(parts)`, `S.EMPTY`.
Lower level, also public: `S.candidates(kind, seed, rect)`, `S.cell_hash(i, j, seed, salt)` (splitmix64, integers
only), `S.grows_on(t, kind, x, y)`, `S.up_z(t, x, y)`, `S.density_at(t, layer, x, y)`.

**What decides a plant** (and so must never change, or every project's plants move – the golden test fails):
candidate = one per world cell from `cell_hash(cell, seed, kind.salt)`; it grows when `u < channel × grows_on × (up_z ≥
up_min) × t.keep(x, y, layer.reach) × density`. Only element-by-element IEEE operations in a fixed order – no `np.sum`,
dot products or trigonometry (CLAUDE.md §8, task 0184).

## 6. Shapes (`core/plant_shapes.py`)

`PS.shape(kind, variant=0, lod="DETAILED") -> MeshBuf` (metres, standing on z = 0, `buf.verts()`, `buf.f` faces,
`buf.m` a material name per face: `bark`, `leaf`, `leaf_crown`, `needles`, `leaf_bush`, `rock`, `grass_blade`;
`buf.tris`). `PS.LODS = ("DETAILED", "LIGHT", "VIEW")`: detailed near the camera (within the kind's `lod` m), light
beyond, **view** in the 3D view (≤ `PS.VIEW_MAX` = 40 triangles: 100k trees must still draw). Triangles (variant 0):

| kind | DETAILED | LIGHT | VIEW |
| --- | --- | --- | --- |
| broadleaf | 24,051 | 2,465 | 26 |
| conifer | 8,188 | 524 | 16 |
| bush | 1,734 | 80 | 20 |
| boulder, stones | 1,280 | 80 | 20 |
| grass clump | 96 | 36 | 24 |

Plain on purpose (owner 14 Dec: ship the simple shapes now, 0633 makes them real) – better shapes change nothing stored.

## 7. Contract (DESIGN.md "Contract", word for word)

1. **Stamps keep plants off.** A road corridor, a building's footprint, water and its bank are 0627a stamps (or act
   like them) whose `keep(X, Y, reach)` is 0 on them and `reach` m round them, and they mark their tiles dirty
   (`t.touch(bounds)` / `refresh`) – then the plants go, with nothing in 0628 to change. A road's verge where grass may
   grow but trees not: `reach` does it (a tree's reach 4 m, grass 0).
2. **The channel prefix `s_` is the scatter's.** Another task's channels use their own prefix (0629 `r_`, 0631 `w_`).
3. **The ground's slot kinds** (`grass`, `gravel`, `asphalt`, `concrete`, `soil`, `sand`, `rock`, `photo` …) decide
   `grows_on`: a new kind (0632's photo ground) says what grows on it in `Kind.grows` (default 0 – nothing grows on an
   unknown kind; 0632 sets `photo: 1` for a meadow photo, its own choice).
4. **Water (0631)** may later want reeds by depth: `density_at` takes an optional `wet(X, Y)` from 0631 – not now.
5. **0633** only changes shapes and materials (`plant_shapes.py`, the sources) – never the hash, the cells or the
   layer JSON (or every project's plants move). A new kind is added at the end of `KINDS` with its own `salt`.
6. **0598 wheels on terrain** and the vehicles' tracks: plants are not obstacles (no collision) – a vehicle path that
   should clear them is a stamp (rule 1).


## 8. Not in the core (who does it)

| What | Who |
| --- | --- |
| point objects, the "FR scatter" / "FR grass" node groups, culling, save / load / undo hooks, picker props (`asset_use.prop_collection`), the travel check's grey box | 0628b |
| the "Plants and rocks" step, the Plants brush, the Map's dots | 0628c |
| better shapes and materials | 0633 |
| reeds by water depth (`wet(x, y)`) | 0631, later |

## Changes after the first version

**Task 0628b – the Blender side, `blender/maker_scatter.py` (what 0628c's tab and brush call):**

| Call | What it does |
| --- | --- |
| `add_layer(scene, kind, source_collection=None, **settings)` → `Layer` | a new layer (empty channel), its object "FR plants <name>" (tag `fr_scatter_layer` = the id) in the collection "FR plants" (its JSON in `fr_scatter`); refusals as `S.ScatterError` in words |
| `add_prop_layer(scene, item, kind="boulder")` | a picker prop scattered (`asset_use.prop_collection(item)` – appended once, stamped `fr_lib`) |
| `remove_layer(scene, lid)` → bool / `change_layer(scene, lid, **settings)` → bool | channel and object go / settings changed (a dense ↔ non-dense kind switch is refused: add a new layer) |
| `paint(scene, lid, x, y, radius, value=1.0, erase=False)` → number of tiles written | one dab on the layer's channel (`Terrain.channel_dab`), then `maker_terrain.update` – the AFTER_UPDATE hook writes only that layer's points |
| `layers(scene)`, `count(scene, lid)`, `layer_points(scene, lid)`, `layer_object(scene, lid)`, `problem(scene)` | what the tab shows |
| `view_settings(scene)` / `set_view(scene, cull_in_view=, full_in_view=)` | the two view ticks on the "FR scatter" modifiers: Cull in view (default on), Full plants in the view (default off: far trees as simple view shapes) |
| `grass_clumps(scene)` | the grass object's clump collection (`FR grass` group: tiles' channel, 15–45 m thinning) |
| operators `fresing.plants_add(kind=)`, `fresing.plants_remove(layer=)` (`ops_maker_scatter.py`) | the two buttons for the step (no panel draws them yet) |

Hooks: `maker_terrain.AFTER_UPDATE` gets `maker_scatter.on_tiles`; `maker_terrain.current()` (a read-back after open /
undo) and `_refill` / `refill_empty` call `_after(scene, t.tile_ids())`. `travel_check.GREY_HOOKS` (new list) gets
`maker_scatter.grey_hook`. The terrain's META is written again on add / remove (`maker_terrain._put_meta`), so an
undo's read-back keeps the channel.

**Task 0814 / 0818a – more shapes, a far version, regions, variety** (the kinds' table and section 6 above show the first
version; `S.KINDS` and `tasks/0818/PLANT-API.md` are up to date):

- `LODS` = DETAILED, LIGHT, VIEW, **FAR** (≤ 1,500 triangles); `Kind.far` = from how many m (35 mm lens, a picture 1,280
  points wide, the kind's own height). The node group measures by the size in the picture.
- `points(t, layer, rect, mix=None, heights=None)` also gives `wide` (width × the scale, below 0 = mirrored), `age` (0 … 1)
  and `tall` (height / the kind's). **x, y, yaw and scale are what they were**; `var` now goes by the cell, so that
  no two neighbours share a shape – the plant's sort (oak, birch …) stayed.
- `Layer.place` and `Layer.mix`, `Scatter.region`: written to the project only when set. `Scatter.set_region(t, region)`;
  in Blender `maker_scatter.set_region(scene, region)` / `region(scene)` and `change_layer(scene, lid, place=, mix=)`.
- `maker_scatter.HEIGHTS`: functions `scene -> None or heights(x, y)` in m (NaN or 0 = not known there).
