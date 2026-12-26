# Prep 0629 – Surroundings O3: roads (design)

*Prep session of 14 Dec 2026 (Claude Code on the web). Prototype on `prep/0629-roads` (never merged). Briefs drafted in
`BRIEF-DRAFT.md` – **draft, lead review**. Measuring scripts and their numbers in this folder (`measure_core.py`,
`measure_blender.py`, `data/`, `img/`).*

Read first: P0629's row, study 0571 round 2 (O3 = yes, `core/roads.py`, Opus · High; the owner: "must look real" –
0633 does the realism), 0311's road prototype (`tasks/0571/outdoor_proto/terrain.py`), `tasks/0627/TERRAIN-API.md`,
`tasks/0628_prep/DESIGN.md` ("Contract for 0629"), `tasks/0598/DRIVE-API.md` (v2: the C2 curve, `from_road`,
`Surface.height` = all a wheel feels).

## In short

- **A road is a stamp of 0627's terrain** (`@T.stamp_kind("road")`), like the pad: its settings are stored in the
  terrain's own store, `remove_stamp` leaves no mark, undo brings it back with the terrain, the plants (0628) keep off
  it through `keep(X, Y, reach)`, and the wheels (0598) read it through `height_fine` – no new store, no new saved
  field, no Blender in what decides a height.
- **Drawn as points; the line is 0598's C2 spline** (chord-length knots, hidden helper points on a long span) in a new
  shared pure module `core/path_c2.py` – the same curve the drive tool will use, so "Drive along this road" is exact.
- **Its height is its own** (levels every ~5 m, fitted to the ground once: smoothed, clipped to the kind's steepest
  grade, rounded at changes of grade, pins exact) and **the banks cut / fill into the ground** (slopes 1 : 2 fill,
  1 : 1.5 cut, as far as they need, at most 40 m). A brush beside the road moves the bank at once, never the road;
  the road follows the brushed ground only at the stroke's end when "Follow the ground" is on.
- **Five kinds** (yard, lane, road, street, gravel track): width, lanes, camber, kerb + pavement or a shoulder,
  surface (a ribbon mesh, or paint into the ground), markings, the tightest bend, the steepest grade.
- **A side road joins** a main one at its end (T-junction): no step (≤ 2 cm, measured), the main road's kerb and edge
  line open at the mouth. A crossing = two T-junctions (design; not prototyped).
- **In Blender** each ribbon is one small object ("FR road <id>", 3 materials: asphalt with markings from its UVs,
  kerb, pavement), draped on the ground as drawn; the ground faces under a ribbon are deleted by one Geometry Nodes
  modifier on the tiles (else a kerb's 0.5 m ramp shows 10 cm into the carriageway).

![The test site: a street with kerbs and pavements, a side street joined to it, the country road far left](img/roads.jpg)

*`img/roads.jpg` – 1280 × 720, 32 samples, Cycles on the processor, 14.2 s. The ground's look is 0627b's; asphalt, kerb
and pavement are plain prototype materials (0633 makes them real).*

## Measured (web machine, 4 cores, no graphics card; Blender 5.2.3 as a Python module)

260 m site at 0.5 m (410,881 points, 100 tiles), hills amplitude 10 m, the machine's pad 20 × 16 m in the middle.
`data/core.json` (pure Python), `data/ribbon.json`, `data/blender.json`.

| What | Measured |
| --- | --- |
| Add a 262 m road (fit + stamp + its tiles marked) | 0.15 s; 54 levels, banks reach 10.2 m |
| Drag one of its points (fit again + `move_stamp`) | 0.10 s, 56 of 100 tiles marked |
| Width changed, no refit | 0.09 s |
| A brush dab beside the road / far away | 1.5 ms / 0.1 ms (the road's part of a dab) |
| Stroke end with "Follow the ground" (refit) | 0.09 s |
| A diagonal road moved | 1.18 s with one bounds box (all 100 tiles) → **0.15 s** with `Stamp.areas()` (74 tiles; its corridor 44) |
| `height_fine` / `locate` on 1 M points | 1.77 s / 1.59 s (a wheel reads a few hundred a frame) |
| The same calls twice | the same ground bit for bit |
| Store with one road | +1.6 kB (its settings as JSON) |
| Ground (0.5 m grid) over the ribbon, no hiding | country road ≥ 4 mm *below* everywhere; **street with kerbs up to 105–112 mm above** (the kerb's ramp) |
| … with the hidden faces | ≤ −4 mm everywhere (9,820 faces hidden for one street; 21,170 on the test site) |
| Blender: four roads added (core) / their 98 tiles written + the hook | 0.46 s / 0.19 s |
| Blender: all three ribbons written (2.9k + 1.5k + 1.3k vertices) | 62 ms |
| Blender: a street's point dragged (core + tiles + hook + ribbons) | 0.28 s |
| Render 1280 × 720, 32 samples | 14.2 s (8 samples 4.4 s) |

Not measurable here (no graphics card): the 3D view's frame rate with the hole modifier on 100 tiles – expected
nothing (a Delete on a 4,096-face tile, evaluated only when the tile changes). A Heavy PC-check line measures it.

## How it works

### The line (`core/path_c2.py`, new, pure, shared with 0598 V0)

- `helpers(points)`: a span longer than `LONG` (2.5) × its shorter neighbour gets three hidden points at 0.35 / 0.7 /
  1.05 of that neighbour from each end (0598 v2: a long straight between short ones stays straight – bow 9.5 cm left
  on 0598's case, < 0.15 m in the test).
- `tangents(P)`: the C2 cubic spline with chord-length knots, natural ends, a tridiagonal solve (Thomas, no LAPACK –
  0627's rule: only + − * / sqrt floor in what decides a height).
- `Line(points, step=0.25)`: `.xy`, `.t` (unit tangents), `.k` (signed curvature), `.s`, `.length`, `.knot_s` (the
  station of each drawn point), `.offset(o)`, `.tightest()`.
- **0598 V0's `core/drive_curve.py` wraps it** (its own pieces, keys, `at` in point index) – one curve for roads and
  drives. If V0 is built first, roads take its curve instead; the lead decides who owns the file (Risks R5).

### The road (`core/roads.py`, new, pure)

**Settings (saved, with the terrain's stamps – plain JSON through `Stamp.settings` / `to_data`):** `points` (x, y),
`kind`, `width`, `camber`, `kerb_h`, `walk` (pavement width), `shoulder`, `surface` (`ribbon` | `paint`), `markings`
(`none` | `centre` | `edges` | `edges_centre`), `max_grade`, `fill`, `cut` (bank slopes as run : rise), `levels`
(heights every ~5 m – worked out once, then the user's), `reach` (m, the banks' furthest reach), `pins` ((point index,
height)), `follow` (refit after a brush stroke), `joins` (two ids: what each end joins), `ends` (each a plane
(x0, y0, z0, gx, gy) taken from the main road at a join, or ()), `tier` (0 = main; a side road = its main's + 1),
`slot` (3 asphalt), `shoulder_slot` (1 gravel), `walk_slot` (4 concrete), `id`.

**Worked out, never saved:** the line, `order` = 30 + 0.1 × tier (a property – side roads are applied over their main
road; under the pad (90) – see R2), `half`, `edge` (the ribbon's end: half, or half + walk), `outer` (edge + verge /
shoulder), `areas()`.

**Kinds (`KINDS`, `RoadKind`):**

| Kind | Width | Lanes | Camber | Edge | Surface | Markings | Tightest bend | Steepest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Yard / site road | 6.0 | 2 | 1 % | shoulder 0.5 | asphalt ribbon | none | 9 m | 8 % |
| Lane | 3.5 | 1 | 2.5 % | shoulder 0.75 | asphalt ribbon | none | 12 m | 10 % |
| Road (country) | 7.0 | 2 | 2.5 % | shoulder 1.5 | asphalt ribbon | edges + centre dashes | 40 m | 6 % |
| Street | 6.5 | 2 | 2.5 % | kerb 12 cm + pavement 1.8 | asphalt ribbon | centre dashes | 15 m | 8 % |
| Gravel track | 5.0 | 1 | 3 % | shoulder 0.5 | gravel painted into the ground | none | 10 m | 12 % |

**Shape (`shape(X, Y, H)`, the stamp's own):** for every ground point `locate` gives its station s, offset o, the
overshoot a past an end and whether it is near. Inside the corridor: the cross-section (`section(s, o)`) – a crowned
carriageway (camber; at a joined end blended over 10 m into the main road's plane), then the kerb up and the pavement
falling 2 % back to the verge, or the shoulder falling 4 %. Outside: **the bank = the ground clamped between
ze − D / fill and ze + D / cut** (ze = the corridor's edge height, D = the distance from it, past an end too), faded
back to the ground at `reach` – a clamp, so a brush's change shows on the bank at once and the bank never moves the
road. `paint`: the carriageway slot, then the pavement's or the shoulder's. `keep(X, Y, reach)`: 0 on the corridor,
rising to 1 over 1 m from `reach` m beyond it (0628's contract: trees keep 4 m off, grass 0). `base_changed`: a
brush under the corridor marks the road for a refit when `follow` is on (the dab itself changes no level).

**Fit (`fit(t, road)`):** the ground under the line (base + stamps applied before the road – not itself), a 15 m
moving mean, levels every ~5 m, clipped to 0.95 × the steepest grade forwards and backwards, then six rounds of
"round the changes of grade and clip again" (a V of clipped levels made Catmull-Rom overshoot by 4/3: 7.3 % on a 6 %
road before this, 5.7 % after), the pins exact by smooth bumps (12 m), and the reach the banks need (the ground 2 / 8 /
20 m beyond the edges against the edge's height; ≥ 3 m, ≤ 40 m).

**Calls a page makes:** `new(kind, points, id, **settings)`, `add(t, road)` (fit + `add_stamp`), `move(t, id,
refit=None, **settings)` (one `move_stamp`: refit when the points change, unless told), `join(t, id, end, main_id)`
(the end moved to the main road's carriageway edge less 5 cm, its height pinned, the main road's plane stored, tier =
main + 1), `fit_stale(t)` (the stroke-end refit, returns the ids), `roads(t)`, `surface_z(road, x, y)`, `mesh(road,
others, t)`, `hidden_faces(t, roads, tx, ty)`, `lane_line(road, lane)` (a lane's middle for 0598's `from_road`, right-
hand traffic: lane 1 = right of the drawn direction), `problems(t, road)` (plain words, nothing refused: bend tighter
than the kind's, tighter than the road is wide, steeper than the kind's, a bank cut off at 40 m, outside the area).

**The ribbon (`mesh`):** a cross-section every 1 m – 5 columns without a kerb, 11 with (pavement, kerb top, kerb face
– two columns 0.1 mm apart –, gutter, carriageway…). `co`, `faces` (quads), `mat` (0 asphalt / 1 kerb / 2 pavement),
`uv` (u = offset m, v = station m: markings are drawn from it, no texture), `mark` (0 at a mouth: no edge line there).
With the terrain it is **draped on `height_fine` + 5 mm**: the very surface a wheel reads (the pad, a bump or another
road's mouth included). At a mouth the kerb and pavement faces of the main road are left out (`_gaps`).

**Hidden ground faces (`hidden_faces`):** the tile's 64 × 64 faces whose four corners lie 5 cm inside a ribbon road's
edge – but only inside its carriageway at a mouth (the side road covers the rest; else holes, seen in the first
picture of this prep).

### Changes to 0627's core (`core/terrain.py`, shared – small, additive; on the prep branch)

1. `Stamp.areas()` (default: `[self.bounds()]`) and `Terrain.refresh_areas(rects)`: `add_stamp`, `move_stamp` and
   `remove_stamp` refresh only the tiles the stamp's areas meet (a road: a rectangle per 24 m of line). A diagonal road
   1.18 s → 0.15 s. The 530 terrain tests unchanged and green (557 with the breakers).
2. Nothing else. 0628a's `keep(X, Y, reach=0.0)` on every stamp and its paint store change are 0628's – the road's
   `keep` already takes `reach`. **0628a and 0629a both edit `core/terrain.py`**: one after the other (R4).

### Blender (`blender/maker_roads.py`, new; prototype on the prep branch)

- The collection "FR roads" (tag `fr_roads`) inside the terrain's; one object per ribbon road, tag `fr_road` = the
  id, unselectable, `fr_road_style` / `fr_road_half` on the object (read by the asphalt material's Attribute nodes of
  type OBJECT – no driver), the point attribute `fr_road_mark`. Written with `foreach_set` (62 ms for three).
- The asphalt material draws the markings from the UVs (centre dashes 3 m in 9 m, edge lines 0.15 m wide 0.3 m in from
  the edge, off at a mouth): plain math nodes – 0633 replaces the looks, never the UVs or the attributes.
- `on_tiles(scene, ids)` in `maker_terrain.AFTER_UPDATE`: writes `fr_hide` (BOOLEAN, FACE) on the written tiles, puts
  the modifier "FR terrain hole" (Named Attribute → Delete Geometry, one shared node group) on a tile the first time it
  has a hidden face, and writes again the ribbons whose areas meet those tiles (they lie on the ground).
- **Still to do in the build** (not in the prototype): `save_pre` empties the ribbons as the tiles (derived), the
  refill writes them and the holes again – which needs `AFTER_UPDATE` to run from `_sync_tiles` / the refill (lead
  item, also 0628's); `undo_post`: rebuild from the terrain read back; the Map view draws the roads (0627b's
  `maker_map.py`); the travel check / clash check leave the ribbons out (they are ground).
- **No new saved setting** except the derived tags: `fr_road`, `fr_roads`, `fr_road_style`, `fr_road_half` →
  `fields.json` kind **derived**. The road settings are inside `fr_terrain_meta` / `fr_terrain_store` (choice,
  recorded already).

### Drawing (the Roads step on the Outdoor tab)

`ui_maker_outdoor.py`'s `LATER` line "Roads" becomes step 5 "Roads": a list of roads, Add road (kind first), the
picked road's settings under the list (kind, width, kerb, markings, follow the ground, the problems in words). Draw
like 0598 §13 and 0627b's brush: click on the ground → points, the line and its banks show as you go (fit + stamp per
click: 0.1 s), Enter ends; drag a point (one undo step on release), click the line to add one, X deletes; an end
dropped on another road joins it (the end snaps to its edge, the mouth opens). "Pin the height here" on a point
(right-click). One undo step per edit (CLAUDE.md §8, task 0565: `ops_panels.undo_step`). A brush stroke's end calls
the roads' refit before the terrain's undo step – a hook `STROKE_END` in `ops_maker_terrain.py` (shared, one line).

### For the wheels (0598)

- `Surface.height` = `t.height_fine` – it already holds every road exactly (the kerb's 12 cm step is exact at any
  point, tested); the ribbon lies on the same surface (+5 mm), so wheels and picture agree.
- `Surface.kind` = the painted slot under the wheel (asphalt / gravel / concrete) – 0627's paint.
- "Drive along this road" = `lane_line(road, lane)` → 0598's `reduce_path` → a piece with `from_road = id`. Same
  curve module, so a lane follows the ribbon to millimetres.

### Contract for later tasks

0630 buildings: a building's apron or yard is a road of kind "yard" or a pad. 0631 water: a bridge is not in O3; a road
across water is refused in words ("bridges come later"). 0633 realism: materials, wear, kerb looks, road edges into
the grass – never the stored settings, the line, the levels or the UVs' meaning. Channel prefix `r_` (0628's contract)
if a road ever paints its own channel (not now: it uses the 8 slots).

## Files

| File | Owner (piece) | What |
| --- | --- | --- |
| `fresing_render/core/path_c2.py` (new) | 0629a | the C2 line (prototype: take it) – shared with 0598 V0 |
| `fresing_render/core/roads.py` (new) | 0629a | the road stamp, kinds, fit, join, mesh, hidden faces, lanes, problems (prototype: take it) |
| `fresing_render/core/terrain.py` (0627's, **shared**) | 0629a | `Stamp.areas`, `Terrain.refresh_areas` – after 0628a's change merged |
| `tests/test_roads.py` (new) | 0629a | the prototype's 15 + the independent tester's |
| `fresing_render/blender/maker_roads.py` (new) | 0629b | ribbons, materials, holes, hooks, save / load / undo |
| `fresing_render/blender/maker_terrain.py` (0627b's, **shared**) | 0629b | `AFTER_UPDATE` from `_sync_tiles` / refill (if 0628b did not); nothing else |
| `fresing_render/blender/maker_map.py` (0627b's, shared) | 0629c | the roads on the Map view |
| `fresing_render/blender/ops_maker_roads.py` (new) | 0629c | Add road (the draw modal), edit points, join, pin, Remove |
| `fresing_render/blender/ops_maker_terrain.py` (0627b's, **shared**) | 0629c | the `STROKE_END` hook (one line before the undo step) |
| `fresing_render/blender/ui_maker_outdoor.py` (0627b's, **shared** with 0628c) | 0629c | step 5 "Roads" instead of the `LATER` line |
| `core/functions/scene.py`, `core/places.py`, a tour set, `pccheck/lines/scene.py` + `heavy.py`, `docs/guide/…` (the Outdoor chapter), `tests/data/compat/fields.json`, CHANGELOG, versions | 0629b / c (worker) | the usual |

## The pieces (study 0585: an API piece first, then pieces side by side, one owner per file)

| Piece | Model · effort | Needs | Owns |
| --- | --- | --- | --- |
| **0629a – road core** (API piece, no version, like 0627a / 0628a): `path_c2.py`, `roads.py`, the `terrain.py` addition, tests, an independent tester, `tasks/0629/ROADS-API.md` | Opus · High | 0628a merged (terrain.py) | the core files, their tests |
| **0629b – roads in Blender**: `maker_roads.py`, the hook in `maker_terrain.py`, save / load / undo, PC-check Full + Heavy lines, the tour stop | Opus · High | 0629a merged, 0628b merged (`maker_terrain.py`, the hook from sync) | `maker_roads.py`, `maker_terrain.py`'s hook lines |
| **0629c – the Roads step**: draw / edit / join / pin, the list and settings, the Map view's roads, the stroke-end hook, guide chapter + pictures, tooltips, function entries | Opus · Medium (Sonnet for the guide text) | 0629a's API (writes against it); merges after 0629b and after 0628c (`ui_maker_outdoor.py`) | `ops_maker_roads.py`, `ui_maker_outdoor.py`'s new step, `maker_map.py` roads, `ops_maker_terrain.py`'s hook line |

0629b and 0629c run side by side once 0629a is merged (0629c calls `maker_roads`' functions as ROADS-API.md names
them; it merges second). A 0629d for crossings (four-way junctions, roundabouts) only if the owner wants them now
(question 4).

## Risks

- **R1 – the kerb on a 0.5 m grid.** The ground can't hold a 12 cm step: without hiding it shows up to 112 mm into
  the carriageway. Answer: the ribbon covers it and the faces under it are deleted (measured ≤ −4 mm visible).
  The wheels read `height_fine`, exact. A painted road (gravel track) has no kerb.
- **R2 – the pad wins.** The machine's pad (order 90) is applied after the road: a road drawn across the pad takes the
  pad's height there. The ribbon drapes on it, so nothing floats – but the road's own grade breaks. Answer:
  `problems()` says "The road crosses the machine's pad: it is flat there"; or the lead puts roads after the pad
  (order 95) and lets the pad's edge blend – owner/lead choice. Not prototyped.
- **R3 – roads that cross without a join.** Two ribbons at different heights cross: the higher tier wins in the
  ground, the other ribbon drapes – fine visually; but two main roads (tier 0) crossing: undefined which is on top.
  Answer: Add road refuses a crossing that is not a join, in words ("join it, or draw a crossing" – 0629d).
- **R4 – `core/terrain.py` is shared.** 0628a changes its paint store and adds `keep(reach)`; 0629a adds `areas`.
  Order: 0628a first, 0629a merges `main` and adds its two functions (small, additive).
- **R5 – `core/path_c2.py` and 0598 V0.** One curve for both is the point; whoever comes first owns the file, the
  other imports it. If V0's curve differs (other end conditions), roads take V0's and re-run their tests.
- **R6 – the closures warning** of 0627b's ground material ("Maximum number of closures exceeded: 96 > 64") in every
  render of this prep – not 0629's file (0628's prep flagged it too).
- **R7 – long roads.** A 1 km road: fit ~0.5 s, a drag refits the whole road (~0.4 s). If too slow, refit only the
  stretch round the moved point (levels within 60 m) – the build measures first.
- **R8 – determinism.** All arithmetic is element-wise or a written loop (no sums decide a height except the moving
  mean, written as a cumulative sum in a fixed order). Tested bit for bit; a golden heights file in 0629a catches a
  change.

## Questions for the owner

1. **Which kinds of road?** Proposed: yard / site road, lane, country road, street with kerbs and pavements, gravel
   track. More later (motorway, farm track with grass in the middle)? (Recommended: these five.)
2. **Does a road follow the ground when you brush beside it later?** Proposed: the banks follow at once; the road
   itself stays where it is unless "Follow the ground" is ticked (then it is fitted again when you let go of the
   mouse). Default ticked or not? (Recommended: ticked for a new road, unticked once you pin a height.)
3. **Markings:** drive on the right, white lines, dashes 3 m in 9 m (Dutch / German country road style) – OK, or should
   a road kind say left-hand traffic too?
4. **Crossings and roundabouts now, or T-junctions only first?** (Recommended: T-junctions in 0629; a crossing is two
   T-junctions; roundabouts later.)
5. **A road across the machine's pad:** the pad stays flat and the road takes its height there – OK? (Recommended: yes,
   with a warning line under the road.)

## For the lead (found on the way)

- `maker_terrain.AFTER_UPDATE` is not called from `_sync_tiles` / the refill after a save / load / undo (also 0628's
  prep): both 0628b and 0629b need it. Best done once, in whichever task goes first.
- `ops_maker_terrain.py` needs a stroke-end hook (`STROKE_END`, a list of `fn(scene)` called before
  `ops_panels.undo_step("Terrain stroke")`) so the roads refit inside the same undo step.
- `core/path_c2.py` should be one module for roads and 0598 V0's drive curve (R5) – say so in both briefs.
- The pad's order against roads (R2) is a lead / owner choice.

## From the prep branch (`prep/0629-roads`)

Take: `core/path_c2.py`, `core/roads.py`, `tests/test_roads.py`, the `core/terrain.py` diff (`Stamp.areas`,
`Terrain.refresh_areas`, the three stamp calls), `blender/maker_roads.py` as a start (ribbons, materials, holes and
the hook work; no save / load / undo, no UI). Not take: the measuring scripts (they stay in `tasks/0629_prep/`).
