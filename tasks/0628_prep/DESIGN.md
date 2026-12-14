# Prep 0628 – Surroundings O2: plants and rocks (design)

**Prep session, 11 Dec 2026.** Read: TASKS.md rows 0627–0634 and P0628, study 0571 (picks 10 Dec 22:22: O2 = yes,
O8 = later; its table: "O2 (M2) – plants and rocks, scatter with culling; picker props allowed (`fr_lib` kept) –
`core/scatter.py`, `blender/maker_scatter.py`"), 0571's outdoor prototype (`tasks/0571/outdoor_proto/shapes.py`),
0627a's core (`core/terrain.py`, `tasks/0627/TERRAIN-API.md`), 0627b's branch `claude/zen-pasteur-312gn0`
(`blender/maker_terrain.py`, `ui_maker_outdoor.py`), `blender/asset_use.py` (`use_prop`), `blender/travel_check.py`.

Prototype: branch **`prep/0628-scatter`** (on 0627b's head `c760330d`, never merged). Measuring scripts and numbers:
`tasks/0628_prep/measure_core.py`, `measure_blender.py`, `data/*.json`; one picture `img/site.jpg`.

## In short

- **The user paints where a plant layer grows** with the terrain's own brushes: each layer is one 0627a **channel**
  (`s_<id>`, 0..1). The **plants themselves are worked out** from the channel, the ground's paint layers (trees on
  grass, not on asphalt), the slope and the stamps (no tree on a machine's pad) – never stored one by one.
- **Same project, same plants, every time** (also after save + open, on any PC): one candidate per world cell from a
  counter-based hash, kept when `hash < channel × grows_on × slope × keep × density`. Painting one spot changes only
  the plants of the tiles it touched (2.7–24 ms a dab measured, the whole 260 m site 0.27–0.33 s).
- **Blender:** one point object per layer + one Geometry Nodes group "FR scatter" that puts the layer's shapes on the
  points – **culled to the scene camera** (with a margin and a ring kept round it for shadows), detailed version near,
  light version far. The 3D view shows the light version (or culls too: a tick).
- **Grass is different:** too dense for points (16 cm apart): made by Geometry Nodes on the terrain's tiles **only near
  the camera** (fading out at 15–45 m), from the same channel. 12,300 clumps on 1,800 m², 40 ms after a camera move.
- **Picker props** (0508's Props tab: a rock scan, a CC0 tree) can be a layer's shape: the layer instances the
  appended "FR lib <name>" collection **as it is**, so its `fr_lib` stamp stays and the travel check (0512) lists it.
- 0629 roads, 0630 buildings, 0631 water keep plants off **by one rule they already have to keep**: a stamp's
  `keep(X, Y, reach)` is 0 where nothing may grow (section "Contract").

## Measured (web machine, 4 cores, no graphics card; Blender 5.2.3 as a Python module, Cycles on the processor)

Core (`measure_core.py`, 260 m site = 410,881 points, 5 layers painted as a user would):

| What | Time |
| --- | --- |
| All plants of the site from nothing | 266 ms (trees 112, pines 31, bushes 117, rocks 43, stones 184) |
| One dab + its plants, radius 3 / 8 / 25 m (paint or raise) | 2.7 / 10.4 / 23.8 ms (r 8 m touches 4 tiles) |
| One tile, every layer | 2.7 ms |
| Every layer painted everywhere (the worst project) | 331 ms → trees 1,233, pines 1,001, bushes 11,859, rocks 5,086, stones 38,061 |
| Reopen, 0627a's byte store of the paint | 34 of ~28,500 plants came or went (0 / 1 / 7 / 1 / 25) |
| Reopen, the paint stored exact (float32, this prep's change) | 0 changed; store 1.62 → 1.69 MB (+63 kB) |

Blender (`measure_blender.py`; 960 × 540, 16 samples, no denoise; camera at eye height looking over a 320 m site):

| Instances | Points made | View, all light | Camera move, culled | Seen after culling | Render | Cycles memory | Blender peak |
| --- | --- | --- | --- | --- | --- | --- | --- |
| none | – | – | – | – | 3.0 s | 103 MB | 571 MB |
| 10k trees (24,051 / 2,465 triangles) | 0.14 s | 1.7 ms | 1.2 ms | 2,572 | 30.4 s | 115 MB | 589 MB |
| 100k trees | 0.14 s | 4.9 ms | 2.3 ms | 25,915 | **79.6 s** | **128 MB** | 647 MB |
| 100k trees, **no culling** | 0.16 s | 4.8 ms | – | 99,878 | **99.3 s** | **169 MB** | 765 MB |
| 10k rocks (1,280 / 80) | 0.11 s | 1.9 ms | 1.2 ms | 2,252 | 2.8 s | 105 MB | 561 MB |
| 100k rocks | 0.17 s | 5.9 ms | 2.5 ms | 22,558 | 3.1 s | 116 MB | 612 MB |
| grass 40 / m² on 1,800 m² (96 triangles a clump) | – | 45 ms | 40 ms (made again) | 12,311 | 6.7 s | 110 MB | 798 MB |

| Painting and saving (5 layers) | |
| --- | --- |
| A bush dab in Blender, r 3 / 8 / 25 m (core + point mesh + view update) | 7.9 / 13.8 / 22.0 ms |
| A raise dab with plants on it, r 3 / 8 / 25 m | 8.3 / 14.0 / 22.9 ms |
| Project with every layer everywhere (~57,000 points): points kept / emptied at save | 12.5 MB / 10.4 MB |
| Points made again after opening / point meshes written | 0.34 s / 0.005 s |

What this says:
- **Instancing is cheap in memory, the trees' shading is not:** 100k trees cost Cycles 25 MB more than none. The render
  time is the leaves' alpha cards (a tree is 24k triangles of leaf cards). Culling saved 20 % time and 41 MB here
  (behind the camera are as many trees as in front of it on this site); on a site seen from one side it saves more.
- **Rocks are almost free** (100k rocks: +0.1 s, +13 MB).
- **The view is the risk, not the render:** 100k light trees are 246 M triangles in the 3D view. The evaluation is
  5 ms, but drawing them on a graphics card is not measured here (no card). Two answers in the design: a third
  **very light "view" shape** (a cone / a blob of ≤ 40 triangles) and the tick **Cull in view** (the view uses the
  scene camera's culling). The owner's PC measures it (PC check Heavy line).
- **Grass at 40 / m² is affordable near the camera** (6.7 s render, +7 MB Cycles), but 798 MB Blender peak (the
  terrain tiles are realized once more inside the grass's tree) – watch on big sites (risk R3).
- Rendering the 8-slot terrain material warns in Cycles: **"Maximum number of closures exceeded: 96 > 64"** – 0627b's
  ground material (not this task's; for the lead, see the end).

## How it works

### Data (what is stored, what is worked out)

| Thing | Where | Saved? | `fields.json` kind |
| --- | --- | --- | --- |
| Where a layer grows (painted 0..1) | 0627a's `channels["s_<id>"]` in the terrain store | yes, inside the terrain's store text (bytes, on the 1/255 grid) | (the terrain store's own key – already recorded by 0627b) |
| The layers: id, kind, source, density, size, seed, name | one JSON text on the collection "FR plants": `fr_scatter` (`Scatter.to_data`, `"format": 1`) | yes | **choice** |
| A layer object's tag | `ob["fr_scatter_layer"] = "<id>"` on its point object | yes | **name** |
| The points (x, y, z, yaw, scale, variant, up) | the layer object's mesh: vertices + `fr_yaw`, `fr_scale`, `fr_var` (INT), `fr_up` | **emptied at save** (as the terrain's tiles), made again at open | **derived** |
| The shapes of the built-in kinds | meshes in the excluded collection "FR scatter sources" | yes (small: ~70k triangles all kinds) | **derived** (made again when missing; `fr_scatter_shapes` = a version number → **stamp**) |
| Grass | nothing but the channel and the layer | – | – |

Rule kept: **no plant is stored** – a project stores the painting and the settings; "Keep saved data small".

### The core (`core/scatter.py`, pure Python, prototype done)

```python
FORMAT = 1; PREFIX = "s_"; JITTER = 0.8; MAX_LAYERS = 8

@dataclass(frozen=True)
class Kind:                       # a kind of plant / rock (built-in, KINDS)
    id: str; words: str; group: str          # "broadleaf", "Broadleaf trees", "trees" | "bushes" | "rocks" | "grass"
    cell: float                              # m: one candidate per cell (min distance (1 - JITTER) x cell)
    size: tuple; height: float; lod: float   # scale range, metres high at scale 1, detailed within lod m
    grows: dict                              # ground slot kind -> 0..1 ("grass": 1, "gravel": 0.2, "asphalt": 0 …)
    up_min: float                            # no plant where the ground's normal z < up_min (steep)
    align: float; sink: float                # 0 = upright … 1 = with the ground; sunk by sink x height
    variants: int; reach: float              # shapes; m the crown reaches past the trunk (kept off stamps by this)
    dense: bool = False                      # True = made by Geometry Nodes near the camera (grass), never points
    salt: int = 0

KINDS = {broadleaf, conifer, bush, boulder, stones, grass}

@dataclass
class Layer:
    id: str; kind: str
    source: str = "kind:<kind>"              # or "lib:<asset key>" – a picker prop (its "FR lib" collection)
    density: float = 1.0; size: float = 1.0; seed: int = 0; name: str = ""
    channel -> "s_" + id

def check_layer(ly) -> list[str]             # problems in plain words ("A layer needs a kind: …")
def cell_hash(i, j, seed, salt) -> uint64    # splitmix64 of the cell, NumPy uint64, no float maths
def candidates(kind, seed, rect) -> x, y, u, yaw, scale, var    # rect half-open: tiles never share a candidate
def grows_on(t, kind, X, Y) -> 0..1          # slots added in a FIXED order (no np.sum / dot)
def density_at(t, layer, X, Y) -> 0..1       # channel x grows_on x slope x t.keep(X, Y, kind.reach x size) x density
def points(t, layer, rect) -> dict           # x, y, z, yaw, scale, var, nx, ny, nz
def tile_rect(t, tile) -> rect
class Scatter:
    layers: dict[id, Layer]; tiles: {id: {tile: points}}
    add(t, layer) -> Layer; new_id()
    remove(t, id)                                      # to add in 0628a: drops the channel too (t.drop_channel)
    update(t, tiles=None, only=None) -> set[id]       # the layers whose points changed
    layer_points(id) -> points; count(id)
    to_data() -> dict; from_data(d) -> Scatter        # refuses a newer "format" in words
```

**Determinism** (tested): the same project gives bit-for-bit the same plants; a tile's plants are the part of the whole
inside it; a dab changes only its tiles; after save + open nothing moves. What makes this hold: an integer hash per
world cell, no sums / dot products / trigonometry in what decides a plant (they differ per CPU – CLAUDE.md §8, task
0184), and the terrain's paint stored **exact** (0627a stored it as bytes: 34 of 28,500 plants came or went at reopen).

### Changes to 0627a's core (`core/terrain.py`, shared – small, additive)

1. **Paint stored exact**: the 8 slots as float32 (shuffled planes, zlib) instead of bytes: +63 kB on a 260 m site.
   Channels stay bytes but are **snapped to the 1/255 grid when painted** (`snap_channel`), so what is in memory is
   what is stored (+0.44 MB if they were float32 – not needed). The store's `"format"` goes 1 → 2; a format 1 store is
   still read (only before the baseline anyway). **Best done inside 0627b while it is not merged** (lead).
2. `drop_channel(name)` – a removed layer takes its channel with it (all its tiles dirty).
3. **`keep(X, Y, reach=0.0)`** on every stamp and on `Terrain.keep`: 0 where nothing may grow **including `reach`
   metres round it** (a tree 1.5 m from a machine's pad grew its crown over the machine). `Pad.keep` =
   `smoothstep(0.5 + reach, 1.5 + reach, distance outside the rect)`. 0627a's stamps take the argument; the tests'
   own stamps too (`tests/test_terrain_breakers.py`'s `Follow`).

### Blender (`blender/maker_scatter.py`, prototype done for points; grass prototyped)

- Collection **"FR plants"** (child of the scene, tag `fr_scatter` = the layers JSON) holds one object per layer
  ("FR plants <name>", `fr_scatter_layer`), a mesh of points, modifier "FR scatter" (one shared node group).
- **"FR scatter"** node group, inputs: Detailed, Light (collections), Whole collection (bool – a picker prop instanced
  as one), LOD (m), Reach (m), Ring (30 m), Far (2,000 m), Cull (True), Cull in view (False). Inside: Active Camera →
  Object Info + Camera Info's projection matrix → keep a point when its point ± reach projects inside the frame (×
  1.15), or within Ring of the camera (shadows, reflections); further than Far → gone; Is Viewport → in the 3D view
  every point the light shape unless "Cull in view"; the rotation aligns `fr_up` by `align` then turns by `fr_yaw`;
  `fr_var` picks the variant (Pick Instance).
- `add_layer(scene, kind, source_collection=None, **settings)`, `remove_layer` (0628b), `paint(scene, id, x, y, r, value,
  erase)` (= `t.channel_dab` + `maker_terrain.update`), `write(scene, id)` (vertices + 4 attributes by `foreach_set`).
- **Hooks into 0627b:** `maker_terrain.AFTER_UPDATE.append(on_tiles)` – after every brush / stamp the dirty tiles'
  plants are worked out again and only changed layers' meshes rewritten. Missing in 0627b and needed: the hook must
  also run when tiles are made by `_sync_tiles` on load / undo / a new size (or 0628 adds its own `load_post` /
  `undo_post` after the terrain's: `undo_post` → forget, the next use works everything out again, 0.34 s in the worst
  project measured; the prototype has neither yet). `save_pre` empties the point meshes **after** the terrain's `save_pre` (order of the
  handlers: register after `maker_terrain`), `save_post` refills them.
- Built-in shapes (`core/plant_shapes.py`, from 0571's prototype): trees 24,051 / 2,465, conifer 8,188 / 524, bush
  1,734 / 80, rock 1,280 / 80, grass clump 96 triangles (detailed / light). 0633 makes them realistic later – the
  layer only names a kind, so better shapes change nothing stored.
- **Grass** ("FR grass" group, prototyped): the terrain's collection instanced and realized → Distribute Points on
  Faces (random, **every face keeps its own seed** – a camera move must not make grass shimmer: after a 5 cm move
  12,212 of 12,311 clumps stood exactly where they were; the 99 others are at the fade's edge) with density =
  channel attribute `fr_tc_s_<id>` × the ground slots' weights (`fr_tw0/1` · W0/W1) × fade (Thin from 15 m → Thin to
  45 m) × seen → 3 clump variants. Needs 0627b's tiles to carry the channel as a point attribute (they do:
  `fr_tc_<channel>`).

### Picker props as plants (the `fr_lib` stamp)

- A layer's source `lib:<asset key>`: `asset_use.use_prop` already appends "FR lib <name>" (stamped `fr_lib`,
  `fr_asset_key`, bottom-middle `instance_offset`) and puts an instance empty in "FR Props". The scatter needs the
  **collection only**: factor its first half out as `asset_use.prop_collection(item) -> Collection` (shared file,
  additive), and instance that collection as it is (Whole collection) – **no copy, no realize**, so the stamp stays on
  the datablocks that render.
- **Travel check:** `travel_check.stamped()` lists stamped datablocks in use – the scattered collection is in use (an
  instancer points at it), so it is listed before a project copy (0512 works unchanged; tested in the real task).
  Its **Grey box** answer puts a box where an object stands – wrong for a scattered prop (the source sits hidden at
  the origin). 0628 adds a hook: `travel_check.GREY_HOOKS` (new, additive) – the scatter swaps the layer's source for a
  grey box of the prop's size for the copy and back in `Applied.restore()`. "Leave out" unlinks the collection: the
  layer then draws nothing – fine. The 3D page (O8 = later) needs its own answer then.
- Size: a picker prop has `fr_size`; the layer's scale range is the kind's (a "rock" or "tree" kind chosen by the
  user beside the prop), so a 2 m rock scan is scattered from 0.6 to 1.6 × its own size.

### Contract for 0629 roads, 0630 buildings, 0631 water, 0632 photo grounds, 0633 realism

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

## Files

| File | Owner (piece) | What |
| --- | --- | --- |
| `fresing_render/core/scatter.py` (new) | P0 | the core above (prototype on the prep branch: take it) |
| `fresing_render/core/plant_shapes.py` (new) | P0 | shapes from 0571's prototype (prototype: take it) |
| `fresing_render/core/terrain.py` (0627's, shared) | P0 (or 0627b) | exact paint store, `snap_channel`, `drop_channel`, `keep(reach)` |
| `tests/test_scatter.py` (new) | P0 | 9 tests on the prep branch + the independent tester's |
| `fresing_render/blender/maker_scatter.py` (new) | P1 | layers, points, node groups, grass, hooks, save / load / undo |
| `fresing_render/blender/ops_maker_scatter.py` (new) | P2 | Add layer, Remove, the Plants brush (modal like the terrain's), pick a prop |
| `fresing_render/blender/ui_maker_outdoor.py` (0627b's, shared) | P2 | the step "Plants and rocks" on the Outdoor tab (a list of layers, the item's settings under it) |
| `fresing_render/blender/maker_terrain.py` (0627b's, shared) | P1 | `AFTER_UPDATE` also from `_sync_tiles`; nothing else |
| `fresing_render/blender/asset_use.py` (shared) | P1 | `prop_collection(item)` factored out of `use_prop` |
| `fresing_render/blender/travel_check.py` (shared) | P1 | `GREY_HOOKS` for scattered props |
| `fresing_render/blender/maker_map.py` (0627b's) | P2 | the plants as dots on the Map view (one colour per layer) |
| `props.py`, `core/functions/scene.py`, `core/places.py`, `tour_sets/<outdoor>.py`, `pccheck/lines/scene.py` + `heavy.py`, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, CHANGELOG, versions | worker | the usual |

## The pieces (study 0585: an API piece first, then pieces side by side, one owner per file)

| Piece | Model · effort | Needs | Owns |
| --- | --- | --- | --- |
| **0628a – scatter core** (API piece, no version, like 0627a): `core/scatter.py`, `core/plant_shapes.py`, the `terrain.py` changes (if 0627b did not take them), `tests/test_scatter.py`, an independent tester, `tasks/0628/SCATTER-API.md` | Opus · Medium | 0627a (merged) | core files, its tests |
| **0628b – plants in Blender**: `maker_scatter.py` (points, "FR scatter", grass, save / load / undo, picker props, travel-check hook), the hooks in `maker_terrain.py`, `asset_use.prop_collection`, PC check Full + Heavy lines, a tour stop | Opus · High | 0628a, 0627b merged | `maker_scatter.py`, `maker_terrain.py` hook lines, `asset_use.py`, `travel_check.py` |
| **0628c – the Plants and rocks step on the Outdoor tab**: list of layers, Add (kind or a picker prop), brush (paint / erase), density / size / seed, the Map's dots, the guide chapter and pictures, tooltips, function entries | Opus · Medium (Sonnet for the guide text) | 0628a's API (writes against it), merges after 0628b | `ops_maker_scatter.py`, `ui_maker_outdoor.py`'s new step, `maker_map.py` dots, guide |

0628b and 0628c can run side by side once 0628a is merged (0628c calls `maker_scatter`'s functions as named in
SCATTER-API.md; it merges second). If the lead wants one task instead: 0628a then one worker for b + c (subagents:
the brush and UI as one subagent, the guide pictures as another).

## Risks

- **R1 – the 3D view with many trees** (not measurable here: no graphics card). 100k light trees = 246 M triangles.
  Answer: a "view" shape ≤ 40 triangles per kind, and Cull in view. A Heavy PC-check line measures frames per second
  with 10k / 100k trees on the owner's PC.
- **R2 – Blender's Viewport Transform node** (culling to the 3D view's own eye) did nothing measurable from a script
  under xvfb (the count stayed 10,000 in four view directions). Not used; "Cull in view" uses the scene camera.
- **R3 – grass memory:** the grass's tree realizes the terrain once more (798 MB peak at 260 m). On a 1 km site (~1,000
  tiles) that may be 1 GB+. Answer in 0628b: the grass object instances only the tiles within Thin to + 32 m of the
  camera (a tile list updated by the camera handler), or one grass object per tile near the camera. Measure first.
- **R4 – determinism across PCs:** the hash is integers; `grows_on` adds in a fixed order; the slope is read from 0627a's
  heights (float32 maths in NumPy, element-wise – same bits on every x86-64, CLAUDE.md §8 task 0184 lesson: no
  reductions). A test compares a stored list of plants (a golden file) so a change that moves plants fails.
- **R5 – 0627b's store format** changes if the exact paint goes in after 0627b is merged: then 0628a raises the store
  format to 2 and reads 1 (before the baseline: opening without a crash is enough).
- **R6 – the closures warning** of 0627b's ground material: with trees' leaf materials added a render may drop
  closures (wrong looks). Not 0628's file; flagged.
- **R7 – a dab on a big brush with 8 layers:** r 25 m costs 22–24 ms: fine at 30 fps. A brush of 100 m (the whole site)
  ~0.3 s: the brush stroke should update at its end only above ~40 m (as 0627b does for the terrain, if it does).

## Questions for the owner

1. **Plain plants until 0633?** The shapes now are simple (0571's prototype: round crowns of leaf cards, a cone pine,
   blob bushes, rocks). 0633 makes them look real. Fine to ship 0628 with these, or should 0628 wait for 0633's looks?
   (Recommended: ship – nothing stored changes when the shapes get better.)
2. **Which layers does a new Outdoor area start with?** (Recommended: none – the user adds "Trees", "Bushes",
   "Rocks", "Grass" from a list; a preset in 0634 can bring them.)
3. **The 3D view shows far trees as simple cones** (fast) and the render the full trees – OK? (Recommended: yes; a tick
   "Full plants in the view" for a quick look.)
4. **Grass in renders only near the camera** (it thins out from 15 to 45 m, the ground's own grass colour beyond) – OK?

## For the lead (found on the way)

- 0627b: Cycles warns "Maximum number of closures exceeded: 96 > 64" when rendering its 8-slot ground material (every
  render of this prep). Worth a look before 0627b merges.
- 0627b: `AFTER_UPDATE` is called by `update()` and make / remove, not when `_sync_tiles` makes tiles at load / undo /
  a resize – 0628b needs it there (or its own handlers; design above).
- The exact paint store (change 1 above) fits best into 0627b before its merge (one format, no step).

## From the prep branch (`prep/0628-scatter`)

Take: `core/scatter.py`, `core/plant_shapes.py`, `tests/test_scatter.py`, the `core/terrain.py` diff (store, snap,
drop, keep reach) + `tests/test_terrain_breakers.py`'s one line, `blender/maker_scatter.py` as a start (the node
groups work; no UI, no save hooks, no travel-check hook). Not take: the measuring scripts (they stay in
`tasks/0628_prep/`).
