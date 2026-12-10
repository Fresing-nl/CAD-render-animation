# Prep 0627 – Surroundings O1: the terrain (design)

**Prep session:** Claude Code on the web, 10 Dec 2026. Read: study 0571 (report + picks 22:22), study 0311 (its whole
report, branch `task/0311-study-surroundings-maker`), 0571's outdoor prototype (`tasks/0571/outdoor_proto/terrain.py`),
0619's window (branch `claude/upbeat-tesla-q359a8`, not merged: `maker_window.py`, `ui_maker.py`, its props), 0618's
`tasks/0618/WORKSHOP-API.md`, 0598's interface note ("For the lead" on `tasks/0598_page/`, `DRIVE-API.md` §9), the app's
`surroundings.py` (its tag and `clear`), `weather_look.py`, `assets_registry.py`, `units.py`.
**Prototype:** branch `prep/0627-terrain` – `fresing_render/core/terrain.py` (the core, nearly finished, 18 tests in
`tests/test_terrain.py`), `fresing_render/blender/maker_terrain.py` (tiles, writes, read-back, the 8-slot material –
a sketch), `tasks/0627_prep/measure_blender.py`, `measure_save.py`. Numbers: `data/*.json`. Pictures: `img/`.
**Machine for every number:** the web machine, 4 cores, no graphics card; Blender 5.2.3 as a Python module unless
"real Blender" is said; Cycles on the processor. Nothing was measured on the owner's PC.

## 1 · In short

- **The core works as one dense array cut into 32 m tiles** (64 × 64 cells at 0.5 m; a tile's mesh has 65 × 65
  points and shares its border points with its neighbours *exactly*, normals included – no cracks, no shading seams).
  A 260 m site (410,881 points, 100 tiles) is made with hills and strokes in 0.23 s.
- **A dab costs 1–11 ms** including writing its tiles' meshes and Blender's scene update (raise r = 3 / 8 / 25 m: 1.0 /
  3.9 / 6.1 ms; paint: 1.9 / 4.3 / 11.4 ms). 0311's whole-mesh prototype took 160–200 ms a dab (with plants). Only the
  touched tiles are written: one tile 0.44 ms.
- **What the user makes is kept apart from what other things impose on the ground.** `base` (brushes, Hills) and
  `paint` (8 slots) are the user's work; **stamps** – the machine's pad here, later roads, bumps, building footprints,
  water beds – are applied on top and can be moved or edited without leaving a mark (test: moving the pad away gives
  back the user's ground bit for bit). This is the extension point for 0628–0631 and 0598.
- **Saving: the tile meshes must not go into the project.** With them the 260 m site's project is **62.6 MB**
  (10.8 MB compressed). The user's work alone is **1.5 MB** (heights float32 + shares as bytes, zlib). Emptying the tiles
  for the save and keeping the work as one string: **3.2 MB** project (an empty one is 0.49 MB); the meshes are made
  again in 0.18 s (+0.3 s to unpack). A bytes ID property is cut at the first zero byte in Blender 5.2.3 – the store is
  base85 text (300 rewrites of changing length: no crash, in the module and real Blender).
- **Undo works as for any mesh** (real Blender, background): push after a stroke 2.8 ms (small scene), undo 12.6 ms, the
  tile comes back exactly and the core reads the old terrain back from the tiles.
- **One material, 8 slots, Cycles skips the slots that are not there:** all 8 looks in the tree but only grass painted
  renders in 6.80 s against 6.21 s for grass alone (+9.5 %); the painted site with all 8 kinds in view 8.24 s (+33 %,
  960 × 540, 32 samples). The looks are deliberately plain – realism is 0633's (pictures for the owner).
- **Reading for the Vehicles lane** (0598): `height` 63 ns a point (1 M points 63 ms), `height_fine` (stamps worked out
  at the points: a 70 mm bump exact on 5 mm rows, the 0.5 m grid misses it by > 10 mm) 94 ns, `normal`, `shares_at`,
  `kind_at`, `grip_at`; the ray for the brush 0.37 ms.
- **The Map view** comes from the same arrays: layer colours, hill shading, height lines every 1 m, the pad's outline
  – 80 ms for the whole 260 m site (`img/map_260.jpg`).
- **Pieces:** **0627a** the core + its hand-over note (can start now: no shared file, no Blender) → **0627b** the
  Outdoor tab (after 0619 is merged): the terrain in the scene, the tab and the brush tool, the Map view – one worker,
  three subagents with one file set each. Six questions for the owner (§7), six items for the lead (§8).

## 2 · Measured (web machine; `data/build.json`, `undo.json`, `render.json`, `save.json`)

| What | Number |
| --- | --- |
| Make a 260 m site (410,881 points, 100 tiles) + pad + hills + 7 painted patches + a raise stroke (core) | 0.23 s |
| … 512 m at 0.5 m (1,050,625 points, 256 tiles) / 1,000 m at 1 m (same points) | 0.62 / 0.65 s |
| Make the tile objects (new collection, linked once): 100 / 256 tiles | 0.21 / 0.42–0.44 s |
| One dab + its tiles written + `view_layer.update()`: raise r 3 / 8 / 25 m | 1.0 / 3.9 / 6.1 ms |
| … paint r 3 / 8 / 25 m (edge noise on) | 1.9 / 4.3 / 11.4 ms |
| Core alone: raise r 8 m / smooth r 8 / paint r 6 / raise r 25 / paint r 25 | 0.05 / 0.07 / 0.28 / 0.35 / 3.6 ms |
| One tile's arrays / one tile's mesh written | 0.34 / 0.44 ms |
| Whole 410,881-point mesh, positions only (0311's way, for comparison – without normals or attributes) | 0.46 ms |
| Ray from the view onto the terrain | 0.37 ms |
| `height` / `height_fine` for 1,000,000 points | 63 / 94 ms |
| Map picture, whole 260 m site | 80 ms |
| Project with the tiles as meshes (positions, normals, 5 attributes, quads): uncompressed / compressed | 62.6 / 10.8 MB |
| The work as a store: heights float32 + shares uint8, zlib (paint error ≤ 0.002) | 1.50 MB (pack 0.07 s, unpack 0.30 s) |
| Project with the tiles emptied + the store (base85) – an empty project is 0.49 MB | 3.2 MB |
| Empty 100 tiles / make them again | 0.001 / 0.18 s |
| Read the work back from the 100 tiles' attributes (after an undo) | 0.13 s |
| Undo push after a stroke / undo (real Blender `-b`, small scene) | 2.8 ms / 12.6 ms; tile exact |
| Render 960 × 540, 32 samples, CPU: grass only, 1 slot / 8 slots in the tree, all grass / painted site, 8 kinds | 6.21 / 6.80 / 8.24 s |
| Border normals of two neighbour tiles in the saved meshes | equal, bit for bit |

Not measured: anything on the RTX 3090 (Live preview of a dab, GPU render), a big model in the scene at the same time
(Blender's floor of ~15 ms per scene update at 11k parts – 0326 – adds to every dab; the 25k / 100k relations floor –
0498 – is paid once when the tiles are made), the brush modal in the real app (designed, not built).

## 3 · The design

### 3.1 Files

| File | New / shared | Piece | What |
| --- | --- | --- | --- |
| `core/terrain.py` | new | **0627a** | the terrain (§3.2); `map_window` (the Map picture of a window) still to add |
| `tests/test_terrain.py` | new | 0627a | 18 tests today (§3.2) |
| `tasks/0627/TERRAIN-API.md` | new | 0627a | the hand-over note for 0628, 0629, 0631, 0632, 0630, 0598 (§5) – pushed early |
| `core/ground_looks.py` | new | 0627b-P1 | the 8 code looks' settings (no Blender), ids `ground:<kind>` |
| `blender/ground_looks.py` | new | 0627b-P1 | a look → a node group with a BSDF output; the terrain's material mixes them |
| `blender/maker_terrain.py` | new | 0627b-P1 | tiles, writes, the store, the handlers (§3.4), the pad follows the models |
| `blender/ops_maker_terrain.py` | new | 0627b-P2 | Make terrain, Remove, Hills…, Fit the pad, the brush tool (modal) |
| `blender/ui_maker_outdoor.py` | new | 0627b-P2 | the Outdoor tab's page (§3.6) |
| `blender/maker_map.py` | new | 0627b-P3 | the Map view: a picture drawn over the terrain in the maker window's view |
| `blender/ui_maker.py` (0619) | shared, one line | worker | `if mk.tab == "OUTDOOR": ui_maker_outdoor.draw(col, context)` instead of "comes later" |
| `blender/props.py` | shared, add only | worker | `FRTerrainSlot`, `FRMakerOutdoor` (pointer on 0619's `FRMaker`) |
| `blender/__init__.py`, registration | shared, add only | worker | the new modules |
| `core/assets_registry.py` | shared (Assets lane), add only | worker | a reader for the kind `ground` (`core/ground_looks.IDS`) |
| `blender/weather_look.py` | shared (Scene & Render lane), add only | worker | the terrain's material gets the "FR weather" group (snow, wet) |
| `tour.py`, `pccheck/checks.py` + `heavy.py`, `core/functions.py`, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json` | shared, append | worker | §6 |

**Never:** `blender/surroundings.py`, `world.py` (Backgrounds / Sea lanes), 0618's `core/workshop*.py`, 0619's files
beyond the one line in `ui_maker.py`.

### 3.2 The core (`core/terrain.py`, on the prep branch)

- `Terrain(step, tiles, slots, stamps, seed, channels, base, paint)`; `Terrain.new(width, depth, step, centre)` covers
  at least the size in whole tiles. Tile numbers are anchored at the world origin and kept when the area grows
  (`grow`). `step` ∈ `STEPS` = 0.25 / 0.5 / 1 / 2 m ("Detail"), fixed once made.
- Arrays (float32, `[row = y, col = x]`): `base`, `paint` (8 × …, adds up to 1, slot 0 = the rest), `channels[name]`
  (0628 …), and the derived `h`, `shares` (with the stamps). ~76 bytes a point while working (`BYTES_PER_POINT`);
  `warning()` says so in words above `POINT_BUDGET` (4 M points) and **never blocks** (the owner's rule for 0636 too).
- Brushes: `dab(brush, x, y, radius, amount, target, hardness)` with `BRUSHES` = raise, lower, smooth, flatten,
  roughen, reset; `paint_dab(slot, …, edge_noise)` (Erase = slot 0); `channel_dab(name, …)`; `hills(…)`.
  `Stroke(dab, radius, spacing)` places dabs every quarter brush along the mouse's path – the dabs depend on the path
  only, not on how many mouse events came (tested).
- **Deterministic:** the same strokes give the same arrays bit for bit (tested); no `hypot` / `exp` / trig in what a
  brush writes (libm's last bit differs per processor – CLAUDE.md 8, task 0184); noise only from a seed.
- **Stamps** (`Stamp`: `bounds`, `shape(X, Y, H)`, `paint(X, Y, W)`, `keep(X, Y)`, `base_changed(rect)`, `order`;
  `@stamp_kind("…")` registers a kind from any module; `to_data` / `stamp_from_data`). Here: `Pad` (flat at z over
  the models' boxes + margin, a slope, painted with a slot, no plants) and `Bump` (O9 / 0598's speed bump – a kind for
  the Vehicles lane to start from). `add_stamp`, `move_stamp`, `remove_stamp`: only the old and new bounds are worked
  out again. `keep(X, Y)` = how much scatter the stamps allow (0628 multiplies by it).
- **Dirty tiles:** every change marks the tiles of its window; `take_dirty()` gives them once (tested: a dab inside a
  tile → that tile; on a tile corner → the four).
- **Reading (any points, vectorised):** `height`, `height_fine` (stamps at the points – exact for the fine tiles),
  `normal`, `shares_at`, `kind_at`, `grip_at`, `ray(origin, direction)` (terrain only: a brush under the machine still
  lands on the ground), `circle(x, y, r)` (the brush's ring lying on the ground).
- **Tiles:** `tile_arrays(tx, ty)` = positions relative to the tile's corner (32-bit numbers stay good far out),
  normals from the dense array, `base`, `w0`/`w1` (shares as drawn, slots 0–3 / 4–7 as RGBA), `p0`/`p1` (the painted
  shares), channels; `take_tile(...)` back; `tile_faces()` (quads, the same for every tile).
- **Kinds** (`KINDS`): grass, gravel, sand, asphalt, concrete, rock, mud, snow – each with `grip`, `bump_h` / `bump_l`
  (the unevenness the fine tiles add), `dust`, `spray`, the Map colour (0598's interface note). The grip numbers are
  typical textbook values, marked to be checked at a source by the Vehicles lane (V5) before it uses them.
- **Slots** (`Slot(kind, look, name)`): 8 of them; the look id defaults to `ground:<kind>`; 0632 puts a picker
  material's id there. The kind stays when the look changes (grip and "what grows here" follow the kind).
- **Saving:** `to_data()` → (settings dict, arrays); `from_data(meta, arrays)` refuses a newer `FORMAT` in words.
- `map_picture(t)` (whole area; 0627a adds `map_window(t, win)` so a stroke redraws only its window), `pad_rect(boxes)`.

### 3.3 The terrain in the scene (0627b-P1, `blender/maker_terrain.py`; sketch on the branch)

- **One object per tile**, "FR terrain <tx>,<ty>", in a collection "FR terrain" (one terrain per Blender scene; the
  collection carries the scene's name in the real task), standing at its tile's corner. All tiles are made at once in
  a new collection that is linked into the scene at the end (0551c: one relations change). A dab rewrites only its dirty
  tiles **in place** (positions + attributes, same point count): no new objects, no relations change (0498).
- **Its own tag, never `fr_env`:** `surroundings.clear()` removes every `fr_env` object – picking another background
  would delete the terrain. Tiles carry `fr_terrain_tile = (tx, ty)`, the collection `fr_terrain`. The real task checks
  every walk that treats `fr_env` objects specially (13 files grep it) and decides for the tiles: left out of the
  clash check, the part tree / Structure, hidden-inside, model updates, the web 3D page (O8 later); unselectable
  (`hide_select`) so a click in the view never picks a tile; locked in the Client view.
- **Mesh contents** (memory): positions (heights as drawn), `custom_normal` (from the dense array – no seams), `fr_tw0`
  / `fr_tw1` (FLOAT_COLOR: the shares as drawn, the material reads them), and the work for undo: `fr_tb` (base),
  `fr_tp0` / `fr_tp1` (the painted shares), `fr_tc_<name>` (channels).
- **The material** "FR terrain": per slot a node group from its look (a BSDF output), mixed as S_k = mix(S_{k−1},
  slot k, w_k / (w_0 + … + w_k)). A share of 0 → mix factor 0 → Cycles skips that slot's whole tree (measured, §2).
  The "FR weather" group goes after it (snow, wet – `weather_look.py`, additive). EEVEE: one Attribute node per four
  slots, cheap.
- **The pad follows the models:** `pad_rect` of the model roots' `fr_min` / `fr_max` (no walk over parts – 0468) when
  the terrain is made, when the maker's Place the machine (0620) moves a model, and by "Fit the pad to the machine"
  (the tab's state says "The machine has moved off its pad" when it has).

### 3.4 Saving, opening, undo

The rule (CLAUDE.md 6): the project keeps the choices and the work; whatever can be made again is made again.

| Moment | What happens | Cost (260 m site) |
| --- | --- | --- |
| a stroke ends | the brush tool pushes ONE undo step (0565: a modal that changes the project pushes a step after every change, and has no UNDO flag of its own) | 2.8 ms + Blender's floor for the scene's size |
| `save_pre` | the work → one store string (zlib, base85) on the terrain's collection (`fr_terrain_store`, deleted first, then set) + the settings (`fr_terrain`, JSON); every tile's geometry emptied (`clear_geometry`: no relations change) | 0.07 s pack + 0.12 s write + 0.001 s |
| `save_post` | the tiles made again from the core in memory | 0.18 s |
| `load_post` | the store → the core → the tiles (the tiles are empty in the file) | 0.30 + 0.18 s |
| `undo_post` / `redo_post` | the core reads the work back from the tiles' attributes (undo replaced the meshes) | 0.13 s |

- The project: **3.2 MB** for the 260 m site instead of 62.6 MB. Blender's own autosave writes the memory as it is
  (no `save_pre`): an autosave file is bigger, nothing is lost. The app's backups and project copies go through the
  same save, so they get the light file.
- A `save_post` that never comes (a failed save): a one-shot timer started in `save_pre` makes any empty tile again.
- The store holds the paint as bytes (error ≤ 0.002 of a share – invisible) and the heights as float32 (exact).
- **Saved fields** (record with `tools/compat_fields.py`, before the claim): `FRMakerOutdoor` (area, detail, the tool
  settings), `FRTerrainSlot` × 8 (kind, look, name) – kind *choice*; `fr_terrain` (settings JSON) and
  `fr_terrain_store` – kind *choice* (the user's work); the tile meshes and their attributes – *derived*.
  `core/compat.FAMILY_DATA`: the family "surroundings maker" stores choices – the test project gets a terrain
  (`COMPAT_SETS`).
- Settings that change often use plain properties or `get=` / `set=`, never `update=` (0498: an `update=` property
  makes Blender evaluate the whole scene at every set: ~150 ms at 25k objects).

### 3.5 The brush tool (0627b-P2, `ops_maker_terrain.py`)

- A modal started from the page; it works in **the maker window's 3D view** (0619's window: the page on the left,
  the view beside it) and, with "View: Through the camera", in the same view locked to the scene camera.
- Per mouse move: `Terrain.ray` from the view's ray (`view3d_utils`), `Stroke.to(x, y, pressure)` (pen pressure from
  `event.pressure`), `maker_terrain.update` writes the dirty tiles, a redraw. The ring under the mouse is
  `Terrain.circle` drawn by its own POST_VIEW handler (like `hover.py`); the help line uses 0619's `maker_window.say`.
- Press = a stroke; release = its undo step. **Esc** ends the tool; **right-click** too (0600's rule: never hold the
  mouse, `GRAB_CURSOR` never). Ctrl + drag = Lower while Raise is on; Shift + drag = Smooth (as Blender's sculpt does –
  More shows the keys). [ and ] change the size; the wheel passes to the view (zoom).
- Flatten takes the height under the press (or a typed height in More).
- Numbers through `core/units.py` ("distance"): size, flatten height, the area.

### 3.6 The Outdoor tab (0627b-P2, `ui_maker_outdoor.py`)

Steps top to bottom (CLAUDE.md 6: choices above their button, one blue button per section, a state in every title):

1. **Ground area** – state "260 × 260 m · 0.5 m" or "none yet". Simple: Size Small 120 m / Medium 250 m / Large 500 m,
   **Make terrain** (blue). More: width / depth typed, Detail (0.25 / 0.5 / 1 / 2 m), the warning line for a large
   one (never a block), Grow…, Remove.
2. **Shape** – Hills… (a form window: height, spacing, seed, "keep flat round the machine"), the brushes as a row of
   icons (Simple: Raise, Lower, Smooth, Flatten; More: + Roughen, Reset), Size, Strength; More: hardness, spacing,
   pressure on / off. The machine's pad: its margin and slope (More), Fit the pad to the machine.
3. **Ground** – the 8 swatches (name + colour of the look), Paint / Erase; More: per slot its kind and its look (the
   asset picker comes with 0632 – today the app's 8 looks).
4. **View** – 3D · Map · Through the camera.
5. Greyed lines for what comes next: Plants and rocks (0628), Roads (0629), Water (0631), Buildings (0630).

### 3.7 The Map view (0627b-P3, `maker_map.py`)

`core.terrain.map_window` → a `gpu.types.GPUTexture` per terrain (rewritten per stroke for its window only), drawn
as a textured quad over the area by a POST_VIEW handler in the maker window's view only; "View: Map" turns that view to
top orthographic and back. Nothing in `bpy.data` (no image to save), nothing in a render.

## 4 · The pieces (study 0585's split: an API piece first, then pieces with one owner per file)

| Piece | Files | Waits for | Model · effort |
| --- | --- | --- | --- |
| **0627a** P0 – the core + `TERRAIN-API.md` | `core/terrain.py`, `tests/test_terrain.py`, `tasks/0627/TERRAIN-API.md` | nothing – can start now | Opus · Medium |
| **0627b** – the Outdoor tab: P1 scene ∥ P2 tab + brush ∥ P3 Map view, then the worker's shared files (§3.1), tour, PC check, guide, version | §3.1 | 0627a merged, **0619 merged** | Opus · High |

Take from the prep branch: `core/terrain.py` and `tests/test_terrain.py` whole (0627a reviews them as someone else's
code); `blender/maker_terrain.py` as a sketch (P1 rewrites it with the store and the handlers); the measure scripts
for the report's before / after.

## 5 · What the later tasks take from it (for `TERRAIN-API.md`)

| Task | Takes | How |
| --- | --- | --- |
| **0628** plants and rocks | a channel per scatter kind (`channel_dab`, saved with the terrain), `shares` × a "grows on" table per kind × `keep()` (stamps clear the pad, roads …), `height` / `normal` for the points | channels need no change to `terrain.py`; the "grows on" table lives in 0628's `core/scatter.py` (0311's `GROWS_ON` is the starting point) |
| **0629** roads | a stamp kind "road" in `core/roads.py`: `shape` = cut / fill to its smoothed profile, `paint` = asphalt + gravel shoulders, `keep` = the corridor clear, `base_changed` = its whole bounds (its profile follows the ground along its length); the centre line on the drive curve (0598) | `@stamp_kind("road")` |
| **0631** water | a stamp kind "water" (pond / lake level + flood fill from a point: 0311's `flood`; river bed), `depth()` for the shore band and 0312 / 0597's breaking waves; the sea shore reads the sea as drawn (`core/sea.Drawn`) | `@stamp_kind("water")` |
| **0632** photo grounds | `Slot.look` = the picker material's id; the material builder turns its node tree into a slot group | `blender/ground_looks.py` |
| **0630** buildings | a stamp kind "footprint" (flat + concrete apron + no plants) under each building | `@stamp_kind("footprint")` |
| **0598 V6** vehicles | `height_fine` / `normal` / `shares_at` / `kind_at` / `grip_at` / `KINDS` (grip, bump_h, bump_l, dust, spray) for the fine tiles (`core/vehicle_ground.py` is the Vehicles lane's); bumps and potholes as stamps (`Bump`); a road's drawn points (0629) | read-only; `take_dirty` / a terrain version tells when a stroke changed ground under a drive |
| **0633** realistic outdoors | the 8 code looks (`core/ground_looks.py`), the mix (height-blend edges: each look's height decides which wins where two meet – a later change inside the material only) | same ids |
| **0634** saved areas | `to_data()` + the store (the same string as the project's) in a `.json` + `.npz` in the Locations kind "Surroundings" | – |
| **0636** a real place | `Terrain.new(..., step=1 or 2)`, `base` from map heights, stamps for roads / water / buildings, `warning()` | – |
| **0644** building site | a preset made with the maker's own pieces | – |

## 6 · Tests, tour, PC check, guide (0627b)

- Pure Python: `tests/test_terrain.py` (0627a). bpy module: tiles written in place, the store round trip (save →
  reopen → arrays equal, tiles made again), `save_pre` / `save_post` leave the scene as it was, an undo after a stroke
  (real Blender `-b` – as `measure_blender.py undo`), the pad follows a moved model, `surroundings.clear()` leaves the
  terrain, the clash check / Structure ignore the tiles.
- Real app (`tools/ui_test_maker_terrain.py`, in `TESTS` + `MIN_CHECKS`): open the maker, Outdoor, Make terrain,
  a Raise stroke and a Paint stroke by simulated drags, Esc, Ctrl+Z, Map view, save + reopen.
- **Tour stop** `outdoor_terrain` in a new set "outdoor" (the test crane on a made terrain: hills, gravel pad,
  painted patches) – a check number = the terrain's points and the height at three spots; 0 clashes (the tiles are
  left out). **PC check** Full `maker.terrain` (make, stroke, paint, a small picture, save + reopen equal) and Heavy
  `heavy.terrain` (1 km at 1 m: make, a 20-dab stroke's time, project size, reopen time; `heavy.sizes()` for the small
  form). Function entries (terrain, brushes, ground paint, Map view), guide section "The ground round the machine"
  with pictures of the window at 1920 × 1080.

## 7 · Questions for the owner

1. **Size and detail by default:** Medium = 250 × 250 m at 0.5 m between points (a 0.9 m speed bump needs the stamps
   anyway)? Small 120 m and Large 500 m beside it; any size typed in More.
2. **The project stays small:** the terrain's shape is made again each time the project opens (about half a second for
   a 250 m site), so the project grows by ~3 MB instead of ~60 MB. Agree? (Recommended.)
3. **The machine's pad:** it follows the machine when the maker places it, and a button "Fit the pad to the machine"
   when the machine was moved another way (the tab says so). Or should it always follow by itself?
4. **Beyond the edge of the terrain:** the background's own ground goes on flat to the horizon and the terrain's last
   ~10 m blends down to it, so the join does not show. (Needs a small change in the backgrounds – the lead plans it.)
5. **Brushes in Simple:** Raise, Lower, Smooth, Flatten + Paint / Erase; Roughen, Reset, hardness and pen pressure in
   More. Enough?
6. **The first ground looks are plain** (grass, gravel, sand, asphalt, concrete, rock, mud, snow as app-made looks);
   "must look real" comes with 0633 (pictures for your OK) and photo grounds with 0632. OK to ship O1 that way?

## 8 · For the lead

1. **One ground-look module with 0638** ("a ground to the horizon"): the horizon's grass should be the terrain's
   grass. Proposed: `core/ground_looks.py` + `blender/ground_looks.py` made by whichever runs first, the other uses it.
2. **The hole in the background's ground** (question 4): the background's ground must leave out the terrain's area –
   a small additive change in `blender/surroundings.py` (Backgrounds lane, 0638?) reading the terrain's rect. Without
   it the background's flat ground at z = 0 shows through wherever the user lowered the terrain.
3. **`weather_look.py`** (Scene & Render lane): the terrain's material joins the "FR weather" group like the outdoor
   ground does – additive.
4. **`core/assets_registry.py`** (Assets lane): a reader for the kind `ground` – additive; the pack's ground looks later
   twin these ids.
5. **0619's props use `update=`** on the plan's settings (fine for those); the terrain's tool settings must not (0498).
6. **0627a can start now** (no shared file; its hand-over note helps 0628 / 0629 / 0631 / 0598 plan); 0627b after 0619
   is merged (its window and `ui_maker.py`). 0627a raises no version (`--claim --no-version`): nothing imports the core
   yet.

## 9 · Risks

- **Seams on tile borders** if a later change computes normals per tile (Blender's own): keep the dense-array normals
  (`custom_normal`); a test compares neighbour borders in the saved meshes.
- **The save handlers** must cover every save path (the app's Save, backups, the queue's background copy, project
  copies, `compat.blocked()` projects never write). A failed save leaves empty tiles in memory → the timer of §3.4.
- **Memory on a large terrain**: ~76 bytes a point while working + the tile meshes (~150 bytes a point in Blender) –
  a 1 km site at 0.5 m (4 M points) is ~0.9 GB. The warning says so; 0636 picks 1–2 m.
- **A big model in the scene:** every dab pays Blender's scene-update floor (~15 ms at 11k parts, 0326); a stroke's
  undo push pays the memfile floor (~50 ms stress, ~0.5 s at 100k – 0553bd). Measure on the stress model in 0627b (the
  Heavy line).
- **Painted edges look like stamps** in the plain looks (`img/render_8slots_960.jpg`): 0311's "edge noise twice" is
  in the paint; the material's own edge noise / height blend is 0633's.
- **Live preview** on the 3090: each written tile is a new BVH for Cycles' viewport – expected fine at 4,225 points a
  tile, not measured.
