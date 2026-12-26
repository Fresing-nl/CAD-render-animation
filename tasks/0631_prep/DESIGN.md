# Prep 0631 – Surroundings O5: water (pond, lake, river, the sea's shore) – DESIGN

**Prep session, 14 Dec 2026** (Claude Code on the web, 4-core machine, no graphics card). Draft for the lead: nothing
here changes the order of tasks or the owner's picks. Prototype on `prep/0631-water` (never merged): `core/water.py`
(592 lines) + `tests/test_water.py` (14 tests, all pass with `tests/test_terrain.py`: 54 passed), the Blender sketches
`proto_blender.py` / `proto_shore.py` and `measure_core.py` in this folder.

Read for it: TASKS.md rows 0627–0634 and the Surroundings maker lane; `tasks/0627_prep/`, `tasks/0628_prep/`; the
code of 0627a (`core/terrain.py`) and 0627b (`blender/maker_terrain.py`, `ground_looks.py`, `weather_look.py`);
study 0646 (report + pick page `tasks/0646_page/`, picks still open); 0597's `tasks/0597/shore/INTERFACE-0571.md`;
the sea: `core/sea.py`, `core/sea_types.py`, `blender/surroundings.py` (read only – Sea lane).

## 1. What the owner gets

In the Surroundings maker's **Outdoor** tab, a step **Water**:

- **Pond** – draw an outline on the terrain (clicks, as the workshop's walls), give a water level (default: a little
  under the lowest ground of the outline) and a depth. The ground is dug out with sloped banks; where the ground round
  it is lower than the water, a low berm holds it.
- **Lake** – click a hollow and give its level (or drag it up and down): the water fills the hollow to that level,
  as far as the ground holds it. "Runs off the edge" / "nothing to fill" in plain words when it cannot.
- **River** – draw its line (clicks), width and depth; the app lays its level falling downhill along the ground
  (never climbing), carves the channel, lifts a low bank where the ground beside it is lower than the water, and the
  water flows (the sea's waves carried by its current, at a speed from its slope).
- **The sea's shore** – where the terrain meets the drawn sea (background Open sea / Quay / Deck), the sea's own level,
  a wet band on the ground as high as the sea's waves run up (Stockdon), and the data the Sea lane needs to draw
  breaking water on the beach (0597 E1–E3).

All water is drawn with **the sea's own water material** fed with the body's own small waves (one material code, one
look; 0646 "one sea"). See-through by depth (0646 W3) and the light net come with the Sea lane's build of those picks;
0631 has a small depth tint of its own until then, so **either pick fits** (section 6).

## 2. Files

| File | Who | What |
| --- | --- | --- |
| `fresing_render/core/water.py` | **new**, 0631a | the stamps `Pond`, `Lake`, `River` (terrain stamps, saved in the terrain's store), `fit_river`, `flood`, `sync` → `Water` / `Body`, `surface_mesh`, `bank_height`, `fetch`, `spec_of`, `runup`, `shore` → `Shore` |
| `tests/test_water.py` | new, 0631a | from the prototype (14) + the independent tester's |
| `tasks/0631/WATER-API.md` | new, 0631a | the hand-over note (as 0618's WORKSHOP-API.md) |
| `fresing_render/blender/maker_water.py` | **new**, 0631b | the water in the scene: objects in "FR terrain water" (tag `fr_terrain_water`), meshes from `surface_mesh`, the material (the sea's + depth layer), the tiles' `fr_wb`, `AFTER_UPDATE` hook, save / undo / open |
| `fresing_render/blender/ops_maker_water.py`, `ui_maker_water.py` | **new**, 0631c | the Water step: Draw a pond / river (modal, one undo step per change), Fill a lake (click + level), the list, the page fields (get / set) |
| `fresing_render/blender/ground_looks.py` | **shared (0627b's)** – 0631b additive | the wet band read inside each look group (`fr_wb` → darker, smoother) – **not** as an extra mix (closures, section 5) |
| `fresing_render/blender/maker_terrain.py` | shared – 0631b additive | one line: import `core.water` before a store is read (stamp kinds), `fr_wb` written with the tile (or by the hook) |
| `fresing_render/core/terrain.py` | shared – none, unless 0629 makes a shared polyline helper (lead item L2) | |
| `props.py` | shared – 0631c additive | `FRMaker` fields of the picked body (get / set, never `update=`) |
| `core/functions/<family>.py`, `core/places.py`, `blender/tour_sets/outdoor.py` (or the terrain's set), `pccheck/lines/scene.py`, `docs/guide/…`, `tests/data/compat/fields.json` | shared lists – 0631d | entries, stop, line, guide section, fields |
| `blender/surroundings.py`, `world.py` | **Sea lane – never by 0631** (lane rule) | 0631 calls `_water_material` / `sea_spec` / `waterline` as other modules already call its private helpers; hooks it needs are Sea-lane questions (S1–S3) |

## 3. Interfaces (prototype = the proposal)

### 3.1 Stamps (saved; `core/terrain.py`'s stamp kinds)

All three are `@T.stamp_kind` dataclasses with `order = 80` (lower runs first: after roads 30 and bumps 40, before
the machine's pad 90 – a pad on a bank wins, the machine stays level). Saved settings
only (`to_data`); `_`-names are derived and not saved.

| Kind | Settings (saved) | `fields.json` kind |
| --- | --- | --- |
| `pond` | `id` str, `outline` [[x, y] …] m, `level` m, `depth` m (1.4), `bank` m run per m drop (3), `berm` m (2) | choice (all); `id` name |
| `lake` | `id`, `seed` [x, y] m, `level` m | choice; `id` name |
| `river` | `id`, `points` [[x, y] …], `levels` [m …] one per point, never rising (checked), `width` m (6), `depth` m (1), `bank` (2) | choice; `id` name |

The terrain's store is one JSON text (0627a), so the water adds **one entry per body** to it (the 260 m site with all
three: 1,455 kB store, the same as without water ± the few hundred bytes of settings) – no new saved datablock, no
new `fr_` key. **Derived, never saved:** the flood masks, surface meshes, `fr_wb`, the Spec of a body, the shore.

What a stamp does:
- `Pond.shape`: inside the outline the bed `level − min(depth, d / bank)` (d = distance in from the outline); outside, a
  berm `level + FREEBOARD` (0.15 m) reached over 1 m, blended out over `2 × berm` – only where the ground is lower.
  Removing the stamp gives the ground back bit for bit (test).
- `Lake`: no shape – a lake is water on the ground as it is (`keep` only). Its box comes from the flood (`sync`).
- `River.shape`: a parabola channel `depth` deep at the middle, banks `1 : bank`, the channel never raises ground; a
  levee up to `level + FREEBOARD` within `LEVEE` (2 m) beside it where the ground is lower than the water.
- `keep(X, Y)` (0628's contract): 0 on water and `BANK_REACH` (1 m) round it – no plants in the water. (0628a's final
  signature `keep(X, Y, reach)` – take it as merged.)

### 3.2 Derived water (`sync`)

```
fit_river(t, points, width, depth, bank, below=0.4, rid) -> River    # levels from the ground: smoothed over ~5 widths,
                                                                     # least-squares non-rising fit, `below` under it
flood(mask, seeds) -> bool grid                                     # 4-connected fill by row / column runs
sync(t, cache=None) -> Water(bodies, version, step)                 # cached by t.version; 0 ms when nothing changed
Body(id, kind, win, wet, surface, warnings)                          # win = the grid window; wet bool, surface m
surface_mesh(t, body) -> (V float32 (n,3), quads int32 (m,4), {"fr_depth": float32 (n,)})
bank_height(t, water, sea_level=None, reach=3.0) -> float32 grid     # height above the nearest water (m; < 0 under it;
                                                                     # 99 far away) = the tiles' `fr_wb`
fetch(body, toward_deg, step) -> m                                   # open water up-wind
spec_of(body, stamp, bft, toward_deg, step) -> sea.Spec              # the body's own small waves (wind_sea(bft, fetch));
                                                                     # river: current = (Manning speed, its direction)
runup(hs, tp, beta) -> (R2, set-up, swash)                           # Stockdon 2006
shore(t, level, spec) -> Shore(sea, dry_below, band, line, slope, r2, setup, swash, offshore_depth, warnings)
```

Warnings are plain words for the page: "the lake's point is outside the ground", "nothing to fill at this level",
"the water runs off the edge of the ground", "N m² of ground lie below the sea but are dry (no way in from the sea)",
"the ground's edge is shallower than the waves feel".

### 3.3 Blender side (0631b)

- Collection **"FR terrain water"**, one object per body (tag `fr_terrain_water` = body id), mesh from
  `surface_mesh` (`foreach_set`), attribute `fr_depth` (POINT). Left out of `logic.Tree`, the clash check, Place the
  machine and the sorting, like the tiles (a test like `test_the_walks_leave_the_tiles_out`).
- Rebuilt from `maker_terrain.AFTER_UPDATE` (`fn(scene, tiles)`) **only when** the tiles changed meet a body's box or a
  water stamp changed; at a stroke's end, not per dab (section 4).
- Material: `surroundings._water_material(scene, "WIND", …, own=rows, spec_key=…, spec=spec)` with the body's
  `spec_of` rows (16 rows; 64 cost 3.8 s to build, section 4), copied per body, plus a **depth layer** owned by 0631
  (`fr_depth` → a brown-green tint, or see-through) until the Sea lane's W3 lands (section 6).
- The tiles' `fr_wb` from `bank_height` (with the sea's `waterline` when the background has a sea) – written with the
  tile, read by the ground looks: wet = darker colour, lower roughness, from under the water up to the band (still
  water `STILL_BAND` 0.12 m; the sea: set-up + R2 of its own Hs / Tp).
- Save: like the tiles, the water meshes are emptied in `save_pre` and rebuilt on open (derived).

### 3.4 The sea's shore → the Sea lane (0597 E1–E3)

0631 hands the Sea lane `water.shore(t, waterline, sea_spec)` – everything 0597's INTERFACE-0571 asks of O5: the sea
mask (connected to the area's edge below the still level), the band (depth < half the longest row's wavelength, plus
the run-up zone), the shoreline cells, the beach slope per cell, R2 / set-up / swash, the depth at the offshore edge,
the warnings; the still-water datum is the sea's one z (`fr_waterline_z`) – 0631 keeps **no sea level of its own**.
The static wet band on the terrain (set-up + R2) is 0631's; the moving water in the band (swash, breaking foam) is the
Sea lane's (0597 E2 / 0646 W1-A).

## 4. Measured (web machine, 4 cores, bpy module 5.2.3 / Cycles CPU)

Core on 0627's 260 m site at 0.4 m (410,881 points; `core_numbers.json`, best of several):

| | ms |
| --- | --- |
| add a lake / a pond / a river (stamp only) | 0.04 / 0.8 / 10.3 |
| `fit_river` (5 points) | 0.4 |
| `sync` all three from nothing | 23.8 (of it the lake's whole-grid flood 12.9) |
| `sync` with nothing changed | 0.0 |
| a brush dab with its tiles, then `sync` | 25.9 |
| `bank_height` / the three meshes | 1.9 / 1.0 |
| mesh points lake / pond / river | 1,523 / 1,695 / 7,845 |

River speed 1.05 m/s (Manning n 0.035 on its fitted slope); the lake's fetch 23 m → Bft 4 gives Hs 0.014 m, Tp 0.5 s
(the floor of `sea.TP_RANGE`).

**A dab + sync (26 ms) is over a dab's ~15 ms budget** (0627) → 0631b re-syncs at a stroke's end, or during a stroke
only when the dab's tiles meet a body's box (most dabs: 0 ms).

Renders (160 m sketch, 960 × 540, 16 samples, `data/render_times.json`):

| Variant | s | × no water |
| --- | --- | --- |
| no water | 4.61 | 1.00 |
| water, depth tint | 5.19 | 1.13 |
| + wet band (as an extra mix) | 6.52 | 1.41 |
| see-through + wet band | 6.32 | 1.37 |
| water with 64 rows | 6.60 | 1.43 (and 3.8 s to build the material instead of 0.3) |

The band as an extra mix shader costs most of the 1.4 ×: inside the look groups (a colour / roughness change, no
extra closure) it should cost next to nothing – to be measured by 0631b. Pictures 1280 × 720, 48 samples: no water
26.2 s, tinted 32.8 s, see-through 33.9 s.

The sea's shore (`proto_shore.py`, the app's Open sea, Hs 1.0 / Tp 5.5, a 1 : 14 beach): slope read 0.074, R2 0.52 m,
set-up 0.18 m, swash 0.58 m; wave band 14,424 m²; the band render 24.8 s vs 22.5 s without (32 samples).

Pictures (`img/`): `water_none.jpg`, `water_opaque.jpg` (depth tint), `water_clear.jpg` (see-through) – pond, lake and
river on hills; `shore_today.jpg`, `shore_band.jpg` – the sea's shore today and with the wet band.

## 5. What the pictures showed (to fix in the build)

1. **The pond's far edge is a stair of 0.5 m cells** where its outline cuts the grid: the bank needs a soft shoulder
   (blend the dig over a cell or two by the outline's true distance) and the water mesh its own outline edge (cut
   along the outline, not along cells).
2. **The river looks cut, like a canal** through the hills: banks 1 : 2 everywhere and a deep carve. A river should
   follow a valley – `fit_river` should keep the carve shallow (below ≤ 0.4 m) and widen the banks where it cuts deep
   (bank grows with the cut), and the page should say "this river cuts N m into the ground at …".
3. **Cycles' closures**: the terrain material already gives "96 > 64" (0627b, noted by 0628); the wet band as an extra
   Principled mix made it 108. The band goes **inside each look group** (colour × wet darkening, roughness down) –
   lead item L1 (0627b / 0633 own `ground_looks.py`).
4. **See-through vs tint** hardly differs at a low view across the water; it shows looking down (a pond from a crane).
   That is 0646 W3's question – the owner's pick.
5. **The wet band on grass is faint** (`shore_band.jpg`): right for grass, too weak for sand – the beach look (0597
   E3 / 0633) should darken sand more.
6. **The sea fills every hollow below its level** (today's sea is one flat plane): a hollow behind a dune shows sea
   water. `shore()` finds such ground (`dry_below` + a warning) – the Sea lane decides whether the sea is cut there
   (question S2).
7. `bank_height(sea_level=…)` counts the sea everywhere below its level, so a dry hollow behind a dune reads "wet":
   0631b should pass the `Shore.sea` mask instead of a level.

## 6. Either pick of 0646 fits

| 0646 pick | If yes | If no / later |
| --- | --- | --- |
| W3 see-through by depth (1.7–2.3 ×, needs the owner's yes) | the Sea lane's W3 reads `fr_depth` on 0631's water (the same attribute name the sea's depth uses – S1); 0631's depth layer is dropped | 0631's own depth tint stays (1.13 ×) |
| W1 wet band (A moving / B fixed / none) | 0631's static `fr_wb` band on the ground is the "fixed" part for lakes and ponds either way; A adds the Sea lane's moving band at the sea's shore | none: 0631 keeps only the still-water film (0.12 m), switchable |
| Light net from the Spec | the Sea lane's net on lakes too (a lake has its own Spec) | none |
| W2 reflected waves at a wall | for canal walls (0631 has none yet – a river with a wall bank is later) | – |
| Shore look E+ into 0597 E2 / E3 | 0631 hands `shore()`; the Sea lane draws the band | the static wet band alone |

## 7. Pieces (one owner per file)

| Piece | Files | Waits for | Model · effort |
| --- | --- | --- | --- |
| **0631a** core | `core/water.py`, `tests/test_water.py`, `tasks/0631/WATER-API.md` | 0627a (merged) – **can start now**, no version (API piece) | Opus · High |
| **0631b** water in the scene | `blender/maker_water.py`, its tests, the additive lines in `maker_terrain.py` / `ground_looks.py` | 0631a + 0627b merged | Opus · High |
| **0631c** the Water step | `ops_maker_water.py`, `ui_maker_water.py`, additive `props.py`, real-app test | 0631a + 0627b; runs beside 0631b (it calls `maker_water` names from the API note) | Opus · Medium |
| **0631d** visible bits + the shore hand-over | function entries, tour stop, PC-check line, guide section, `fields.json`, a 2-line hand-over note to the Sea lane (`shore()`) | 0631b + 0631c | Sonnet · Medium |

0631b and 0631c can run side by side (two files each, one owner each); 0631d is short and can go to the last of the two.

## 8. Risks

- **Two stamps on one place** (a river into a lake, a pond on a river): the prototype simply applies them in order;
  the lake's flood then sees the river's channel. Needs a rule (lead item L3): a river that ends in a lake ends at the
  lake's level; overlapping ponds are refused.
- **Lake level vs a later brush stroke**: a stroke that opens the hollow's rim makes the lake run off – the page must
  show the warning at once, not empty the lake silently.
- **Loading order**: an unknown stamp kind refuses the whole terrain store (0627a): `core.water` must be imported
  wherever a store is read (the add-on's register, the background queue, the PC check).
- **The sea's private helpers**: 0631b calls `surroundings._water_material`; a change there by the Sea lane breaks
  0631's water silently → a test in 0631b that builds a pond's material (the Sea lane runs it too, it names
  `surroundings`).
- **River bends**: the sea's waves move along one direction; a river with bends gets one mean current (the waves
  flow across the bank in a sharp bend). A flow direction per point (`fr_flow`) needs the Sea lane's shader (S3).

## 9. Questions for the owner

1. **Water level by number or by dragging?** Proposed: both – the field, and dragging the water's edge up and down in
   the view with the ground shown under the water.
2. **May a pond / river change the ground** (dig the bed, a berm or bank where the ground is lower)? Proposed: yes,
   with "Leave the ground as it is" on the page for a pond (then only the hollow fills, like a lake).
3. **Rivers: a flowing look only, or also a waterfall / weir where the ground drops?** Proposed: flowing only now; a
   step in the level becomes a short steep reach, drawn as fast water (a weir later).
4. **The sea in hollows behind a dune** – should those stay dry ground (the sea cut away there) or show sea water as
   today? (Sea lane decides how; the owner says what he wants.)

## 10. Items for the lead

- **L1** The wet band goes inside `ground_looks.py`'s groups (0627b's file; 0633 changes looks too): who owns that
  edit – 0631b additive, or a line in 0633's brief?
- **L2** `_seg_dist` (distance to a polyline with its parameter and side) is also what 0629 roads need: put it in a
  shared `core/polyline.py` in whichever task merges first, or keep two copies.
- **L3** Overlap rule for bodies (section 8).
- **L4** Sea-lane questions to pass on (they touch `surroundings.py`): **S1** one depth attribute name for W3 on both
  the sea and fresh water (`fr_depth`); **S2** the sea cut in dry hollows below its level (`Shore.dry_below`); **S3** a
  flow direction per point for rivers' waves.
- **L5** 0628a's `keep(X, Y, reach)`: the water's stamps follow it when it is merged; until then `keep(X, Y)`.
- **L6** A "Make the sea here" button (background Open sea at a picked level) on the Water step – or does the sea stay
  only in Background & surroundings? Proposed: a line on the Water step that says where the sea is and opens that panel.
