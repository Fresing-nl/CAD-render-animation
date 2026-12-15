# The water core – hand-over note (task 0631a)

For the tasks that build on it: **0631b** (water in the scene: objects, the sea's material, the wet band), **0631c** (the
Water step on the Outdoor tab), **0631d** (lists, tour, PC check, guide), **0631e** (waterfalls and weirs), the **Sea
lane** (0597 E1–E3: the breaking shore) and **0628** (plants keep off the water). Written 14 Dec 2026 with the finished
core; changes after that are listed at the bottom.

One module, pure Python + NumPy, no Blender: `fresing_render/core/water.py` (`import … water as W` below), on 0627a's
terrain (`core/terrain.py`, `T`; read `tasks/0627/TERRAIN-API.md` first). Tests: `tests/test_water.py`,
`tests/test_water_independent.py` (the independent tester's). Measurements: `tasks/0631/measure_core.py` →
`tasks/0631/core_numbers.json`.

Units everywhere: **metres**, seconds, degrees (from +x, counter-clockwise); x / y on the floor, z up – the terrain's
frame is the sea's world frame. Every refusal is a `W.WaterError` (a `T.TerrainError`, a `ValueError`) with a plain
sentence. Nothing here formats a number for the page except the warnings (one decimal).

## 1. What is saved: three stamp kinds

The water bodies are **terrain stamps** (`@T.stamp_kind`), so they live in the terrain's ONE store text
(`T.store_text` / `T.from_store`) – no new datablock, no new `fr_` key, nothing in `fields.json`. Only the settings
below are saved; every `_`-name on a stamp is derived. **`core.water` must be imported before a store holding water is
read** (an unknown stamp kind refuses the whole store, 0627a): 0631b imports it in `maker_terrain.py` (the add-on's
register, the background queue, the PC check all go through it).

| Kind | Class | Saved settings (default) | `order` |
| --- | --- | --- | --- |
| `"pond"` | `W.Pond` | `id` ("pond 1"), `outline` ((x, y) … – a closed polygon, ≥ 3 points, ≥ 1 m², never crossing itself; a point clicked twice counts once), `level` m (-0.4), `depth` m (1.4), `bank` (3.0: 1 : 3), `berm` m (2.0), `dig` (True) | 80 |
| `"lake"` | `W.Lake` | `id` ("lake 1"), `seed` (x, y) – the point it fills round, `level` m (-0.5) | 80 |
| `"river"` | `W.River` | `id` ("river 1"), `points` ((x, y) … downstream; a point clicked twice is kept – a step there is a fall), `levels` (m, one per point, never rising – refused otherwise: the river's **own** water as drawn), `width` m (6), `depth` m (1, in the middle), `bank` (2.0), `into` ("" or the id of the lake / pond it ends in), `meets` (None, or that lake's / pond's level – kept by `move_body`) | 81 |

`order` 80 / 81: after roads (30) and bumps (40), before the machine's pad (90) – a pad on a bank wins, the machine
stands level; rivers (81) after ponds, so a pond's berm never dams a river's channel (the river carves last). For
`fields.json` (0631d): every setting is a *choice*, `id` and `into` are *names*, `meets` is *derived* (its lake's
level, written by `move_body`).

Limits (refused in words): a level within ±`LEVEL_MAX` (10,000 m); `depth`, `bank`, `berm` ≤ `SIZE_MAX` (100); a river's
`width` ≤ `WIDTH_MAX` (1,000 m). A number typed as text ("1.4") is taken as that number and saved as a number.

**A river's water** is `River.water_levels()` = its `levels` backed up to `meets` (never under it): the surface the
scene draws, `falls` and `speed` read. Its own `levels` never change when its lake moves – a lake dragged up and back
down (owner Q1) gives the river back exactly.

What each does to the ground (`shape`):

- **Pond, `dig` True:** inside the outline the bed falls at 1 : `bank` from the outline to `depth` under `level`;
  outside, ground higher than the water is cut back to a bank that **starts at the water's edge on the outline**
  (1 : `bank` for the first `RISE1` = 1 m, then 1 : (`bank` × `WIDEN` 1.5) up to `MAX_RISE` = 4 m, blended back into
  the ground over `BLEND` = 2 m); ground lower than the water is lifted by a berm to `level + FREEBOARD` (0.15 m)
  within 1 m, back to the ground at 2 × `berm`. So the shore lies on the outline (measured: the ground at the outline
  within 0.05 m of the level on hills), never on the grid's cells. Never raises the bed.
- **Pond, `dig` False** ("Leave the ground as it is", owner's answer Q2): no shape; the ground's own hollows inside the
  outline fill to `level`. Where the ground at the outline is lower than the water, `sync` warns that it would run out.
- **Lake:** no shape – the hollow round `seed` fills to `level` (`flood`).
- **River:** the channel is a parabola `depth` deep across `width`, the banks the same profile as the pond's (a deep cut
  gets a wider bank – a valley, not a canal), a low levee up to `level + FREEBOARD` within `LEVEE` (2 m) where the
  ground beside it is lower than its water. Never raises the channel, and never lifts ground under the level of the
  water it flows into (`meets`): no levee or dam inside its lake or pond, the lake's point never covered (the
  independent tester's finding). Round ends at its first and last point.

Removing any stamp gives the ground back bit for bit (tested for all three).

## 2. Making and changing bodies – use these, not `t.add_stamp` directly

```
W.new_id(t, "pond" | "lake" | "river") -> "pond 2" …           the next free name
W.pond_level(t, outline) -> m                                  a new pond's level: POND_UNDER (0.2 m) under the
                                                               lowest ground along the outline
W.spill_level(t, x, y) -> (lowest, highest) m                  a lake at (x, y): the ground there, and the highest
                                                               level that does not run off the ground's edge
                                                               (bisection, ~20 floods: 0.3 s on the 260 m site –
                                                               once per click, never per mouse move)
W.fit_river(t, points, width=6, depth=1, bank=2, below=0.4, rid=None, into=None, water=None) -> River
                                                               "Draw a river": levels from the ground (smoothed
                                                               over ~10 widths, padded at its ends by the ground's
                                                               own trend, fitted never rising – pool adjacent
                                                               violators – `below` under it); backs up to a lake's /
                                                               pond's level when its last point is in its water.
                                                               Not yet on the terrain. Refuses an id already there
                                                               (take the old river off first to redraw it).
W.add_body(t, st, water=None) -> st                            checks + overlap rule + join, then t.add_stamp; a new
                                                               lake / pond takes the rivers already drawn whose last
                                                               point lies in its water (their `into`, `meets`)
W.move_body(t, sid, **settings)                                t.move_stamp with the rules (all or nothing); an
                                                               unknown setting or `id` is refused in words
W.remove_body(t, sid)                                          rivers that ended in it now flow into nothing (their
                                                               own levels again)
W.join_river(t, r, into=None, water=None) -> r                 the join below, on a river not yet added
```

The rules (lead item L3):

- **Overlapping ponds are refused** in words ("'pond 2' overlaps 'pond 1' (or comes within 1 m of it): move it away, or
  draw them as one pond") – in `add_body` and `move_body` (the old settings stay). Outlines must stay `POND_GAP` (1 m)
  apart; one inside the other counts as overlapping. A store from before the rule loads and `sync` warns.
- **A river that ends in a lake or pond ends at its level:** `into` names it, `meets` holds its level; the river's
  water is never under it (the lake backs the river up – `water_levels()`). A river whose own water ends higher falls
  into it at its last point (a `Fall`, §3). `move_body` of the lake's / pond's `level` carries to `meets` of every
  river with that `into`; the river's own `levels` stay. `sync` warns when a river's `meets` is off its lake's level (a
  store edited elsewhere) or its lake is gone.
- **One water on one spot:** where a river and the lake / pond it flows into are both wet, the still water keeps the
  points where the river's surface is at most `FREEBOARD` above its level (the backed-up reach is the lake), the river
  those where it runs higher – `sync` hands out the points (`Body.wet` never overlaps), so 0631b draws each spot once.
- Lake levels by field or by dragging the edge (owner's answer Q1) are 0631c's: both end in `move_body(t, id,
  level=…)`; the height under the mouse is `t.height(x, y)`.

## 3. Derived: `sync`

```
water = W.sync(t, cache)            cache = a dict the caller keeps (0631b: one per terrain collection)
water.bodies                        [W.Body, …] in the terrain's stamp order
water.body(id) -> Body | None
water.warnings                      every body's words + those between bodies (overlaps, a river's lake)
water.falls                         every river's falls
water.version, water.step
```

- **Cached:** with `t.version` unchanged it returns the same `Water` object (0 ms). After a change only the bodies
  whose settings, or the heights that decide them, changed are worked out again: a pond / river by the heights in its
  wet box, a lake by the heights round its water (+1 point), a river's words also by the ground (`t.base`) along its
  path. A brush dab away from every body reuses every `Body` object (tested with `is`). A different terrain object
  (undo, a store read) starts the cache afresh.
- `W.Body`: `id`, `kind`, `win` (rows, columns of the terrain grid), `wet` (bool, the window's points under water),
  `surface` (float64 m, the water's height at each point of the window), `warnings` (plain words), `level` (lake /
  pond, else None), `outline` (pond: the outline, else None), `falls` (river).
- **Warnings** (each starts with the body's id): "its point lies outside the ground", "the ground at its point is
  above its water level – nothing to fill", "the water runs off the edge of the ground – lower its level or raise the
  edge", "the ground is above its water everywhere – no water shows", "the ground at its edge is lower than its water,
  so the water would run out – let it dig the ground, or lower its level" (a pond without `dig`), and for a river:
  "its path climbs 3.2 m over a hill at (12, -40) – water cannot run uphill, so its channel cuts through there; draw
  it round the hill to keep it shallow", "it cuts 3.6 m into the ground at (x, y)" (more than `CUT_WARN` 1.5 m), "its
  water stands 0.8 m above the ground at (x, y) – a bank holds it" (more than `ABOVE_WARN` 0.5 m), "its banks end in a
  steep step where it cuts more than 4 m deep". A river's words read the ground as the user drew it (`t.base`); the
  reach backed up by its lake is left out. A lake opened by a later brush says "runs off the edge" at once (never an
  empty lake in silence). Show them on a row that is always there (the panel stays still).
- **`W.Fall`** (owner's answer Q3, for 0631e): `river`, `s` (m along it), `x`, `y` (the steepest point), `top`,
  `bottom`, `height` (m), `width` (the river's), `length` (of the steep reach), `toward` (degrees). A fall = a run of
  the river's straight reaches steeper than `FALL_SLOPE` (1 : 6.7) that drops at least `FALL_MIN` (0.3 m). The user
  makes one with two points close together (or one point clicked twice) and a step in their levels; a river whose own
  water ends `FALL_MIN` or more above its lake's level falls into it at its last point (`length` 0, `bottom` = the
  lake's level). `W.falls(t, river)` gives one river's.
- **`keep(X, Y, reach=0.0)`** on every water stamp (0628's contract, lead item L5): 0 on the water and `BANK_REACH`
  (1 m) + `reach` (at most `KEEP_REACH_MAX`, 8 m) round it, 1 elsewhere – as the last `sync` found it (None before the
  first: plants everywhere). The distance is measured to the water's **true edge** – where the depth (surface −
  ground) crosses 0 between two grid points – not to the wet grid points (a whole step inside it at a coarse Detail:
  the independent tester found plants in a pond at 2 m), by a jump flood of the edge's places cut off at 9 m, worked
  out at the first `keep` after a body changed (~12 ms a body on the 260 m site); a point is on the water where the
  bilinear depth is above 0. Tested at every Detail (0.25–2 m). `T.Terrain.keep(X, Y)` multiplies every stamp's
  – today it passes no reach; 0628a's `keep(X, Y, reach)` works unchanged. **Call `sync` before the plants are worked
  out** (0631b's hook does).

## 4. For the scene (0631b)

```
V, F, A = W.surface_mesh(t, body)
  V  float32 (n, 3)   points at the water's surface
  F  int32 (m, 3)     triangles, counter-clockwise seen from above (normals up)
  A  {"fr_depth": float32 (n,)  m, surface − ground, ≥ 0 – the colour / see-through (0646 W3 reads the same name, S1)
      "fr_flow":  float32 (n, 2) river only: (s along it from its first point, n across, left +)}
```

The grid's cells that touch a wet point. A lake's and a river's shore is where the water goes under the ground (the
cells past it are hidden by the ground). **A pond's is cut along its outline** (`EDGE_OVER` = 0.05 m past it, under
its bank): measured, every rim point within 0.1 m of the outline. Write it with `foreach_set` (`vertices.co`,
`loop_triangles` or polygons of 3); a POINT attribute `fr_depth`.

```
wb = W.bank_height(t, water, shore=None, reach=3.0) -> float32 (rows, cols)   the tiles' `fr_wb`
```

Per grid point the height above the nearest water's surface (m; negative = under water by that much), `FAR` (99) more
than `reach` sideways from any water. With a `Shore` (§6) the sea counts **where its mask says** (DESIGN 5.7: a dry
hollow behind a dune stays dry), never everywhere under its level; and dry ground lower than a water beside it (past a
pond's berm on a hillside) reads `FAR` – dry stays dry. Wet = `wb` below the band: `STILL_BAND` (0.12 m)
for still water, the sea's `setup + r2` at its shore. ~3 ms on the 260 m site.

```
spec = W.spec_of(body, stamp, bft, toward_deg, step) -> sea.Spec
f = W.fetch(body, toward_deg, step) -> m
```

The body's own sea – **one sea**: the same `core/sea.Spec` the app's water shader draws (`surroundings._water_material`
with its `sines` rows – 16 rows a body measured 0.3 s to build, 64 rows 3.8 s). A lake / pond: the wind sea at
Beaufort `bft` over its fetch (open water along the wind, at least 5 m; `sea.wind_sea`); a river: the same over its
width, with its Manning speed (`River.speed()`, 0.05–3 m/s) as the current along its mean direction
(`River.toward()`). Fresh water's colours `FRESH`, no white caps (`foam` 0), `wind_bft` = `bft`. A river with bends
gets one mean current – a flow direction per point needs the Sea lane's shader (S3; `fr_flow` is on the mesh for it).

## 5. Units and sizes measured (web machine, 4 cores; 0627's 260 m site at 0.5 m, 410,881 points)

| | ms |
| --- | --- |
| `sync` with a lake, a pond and a river, from nothing | 11.8 |
| `sync`, nothing changed | 0.0 |
| a brush dab away from every body + `sync` | 0.2 (the dab alone 0.1) |
| a dab in the lake + `sync` / in the pond + `sync` | 1.2 / 0.4 |
| add a lake / a pond / a river | 0.05 / 2.8 / 15.6 |
| `fit_river` (5 points) | 1.8 |
| the meshes (lake / pond / river) | 0.5 / 1.6 / 4.0 |
| `bank_height` | 2.6 |
| the first `keep` of the three after a `sync` (the true edge) | 36.9 |
| `spill_level` | 338 |
| `shore` (a 260 m area) | 40 |

The independent tester measured on its own site (260 m, 0.5 m, hills, a lake, a pond and a river): `sync` from
nothing 6.0 ms, unchanged 0.000 ms, after a dab away from water 0.23 ms.

The lake floods a window round its point, grown 4 × while the water reaches a side of it (the same answer as a flood
of the whole ground: 16–20 ms; tested against a cell-by-cell flood).

## 6. The sea's shore – for the Sea lane (0597 E1–E3)

```
sh = W.shore(t, level, spec) -> W.Shore          level = the sea's one still z (scene["fr_waterline_z"]),
                                                 spec = the drawn sea's Spec (surroundings.spec_sea)
```

0631 keeps **no sea level of its own** (INTERFACE-0571 §2). On the terrain's grid (bool masks unless said):

| Field | What (INTERFACE-0571) |
| --- | --- |
| `level` | the still level it was given |
| `sea` | points under the level connected to the ground's edge – the open sea (§3) |
| `dry_below` | points under the level the sea cannot reach (a hollow behind a dune; today's flat sea draws water there – Sea-lane question S2; the owner's answer Q4: they stay dry ground) |
| `band` | the sea's points shallower than half the longest row's wavelength (at least `BAND_L0` 20 m / 2), plus the run-up zone: dry ground up to `setup + r2` above the level, reached from the sea (§3) |
| `offshore` | the band's seaward edge – where the maps start (§3): band points next to deeper water; when the ground's edge is shallower than the waves feel, the band's points on the edge with at least ¾ of its deepest water (never the side edges up to the waterline) |
| `line` | the shoreline: sea points next to dry ones |
| `slope` | the beach slope (tan) at each `line` point, in the order of `np.nonzero(line)`; `beta` = their median (§3) |
| `r2`, `setup`, `swash` | Stockdon et al. 2006 (`W.runup(hs, tp, beta)`) on `beta`, m |
| `hs`, `tp` | what they used: the whole sea's Hs (`sea.hs_total`, swells too) and the strongest system's Tp |
| `offshore_depth` | the band's deepest water, m |
| `long_wave` | the longest row's wavelength, m |
| `warnings` | the dry hollow's m², "the ground's edge is shallower than the waves feel", "the sea does not reach the ground" |

Checked: on a 1 : 12 beach with the North Sea type, `beta` = 1/12 within 2 % and R2 / set-up / swash within 0.03 m of
0646's 0.94 / 0.34 / 1.04 scaled by √(Hs_total / Hs_wind) (0646 read the wind sea's 1.95 m; with its swell the sea's
Hs is 2.04 m: ~2 % higher). The tiles' change stamp per tile (§6 of the interface) is 0627's `t.version` / dirty
tiles. The static wet band (set-up + R2) is 0631's (`bank_height`); the moving water in the band, breaking and foam
are the Sea lane's.

## 7. Questions passed on (lead items, DESIGN §10)

- **S1** one depth attribute name for 0646 W3 on the sea and on fresh water: `fr_depth` here.
- **S2** the sea cut in dry hollows below its level: `Shore.dry_below` (owner Q4: they stay dry).
- **S3** a flow direction per point for rivers' waves: `fr_flow` on the river's mesh.
- **L2** `_seg_dist` is 0631's own copy (0629 has its own).

## Changes after 14 Dec 2026

### 15 Dec – 0631b: the water in the scene (`blender/maker_water.py`) – for 0631c, 0631d, 0631e

**Change water through these, never `t.add_stamp` + `maker_terrain.update` alone** (they keep the settings, the
tiles, the water and its material in step; one undo step is the caller's, `ops_panels.undo_step`):

```
MW.add(scene, body)                          a W.Pond / W.Lake / W.River (core §2 checks it; WaterError = a refusal
                                             in plain words, nothing changed)
MW.move(scene, bid, **changes)               level=, depth=, outline=, points=, width=, seed=, banks= … (core move_body)
MW.remove(scene, bid)                        its object, mesh and material go too
MW.bodies(scene) -> [stamp …]                the water stamps in order (copies; for the page's list)
MW.water(scene) -> W.Water | None            the worked-out bodies (cached; ``body(bid)`` = levels, wet, win)
MW.warnings(scene) -> [str]                  the core's warnings in plain words ("river 1: its path climbs …")
MW.objects(scene) -> {bid: Object}           tag ``fr_terrain_water`` = bid; collection "FR terrain water" (tag
                                             ``fr_terrain_waters``), a child of the terrain's collection
MW.refresh(scene, new=True) -> n             draw what changed; ``new`` False (load / undo): no datablock is made
MW.wind(scene) -> (bft, toward°)             the weather's wind, or Beaufort 2 when the weather is off
MW.wetness(t, water, shore) -> float32 grid  0 dry … 1 wet; ``MW.shore(scene, t)`` = core shore() of the drawn sea
MW.set_up_test(scene) -> t                   lake 1, pond 1, river 1 on maker_terrain.set_up_test's site
```

- **One object per body**, at the world origin, its mesh = `W.surface_mesh` in world coordinates (the sea's shader
  reads Object coordinates), rewritten in place. Never in the walks, the clash check, Place the machine, the sorting,
  the web 3D model or the part count (they look under model roots; the water is under the terrain's collection).
- **Material** "FR water · <id>" (tag `fr_water_body` = id, `fr_water_key` = its waves' key): the sea's
  `_water_material` with the body's own 16 rows from `spec_of` at `wind()`, taken over (no `fr_env` tag – the sea never
  reuses it) + the depth layer (Attribute `fr_depth` → the bed's colour where shallower than 0.6 m). Made again only
  when its waves change (a lake's fetch, the wind); 0.14–0.2 s.
- **When it is drawn:** `maker_terrain.AFTER_UPDATE` (any terrain change: drawn at once) – **except while a brush
  stroke runs** (`ops_maker_terrain._TOOL["stroking"]`): then only a note when the tiles meet water (or the sea), and
  the water is drawn by `ops_maker_terrain.STROKE_END` (a list of `fn(scene)` run at the stroke's end, before its undo
  step – 0629c's roads may use it too). Measured on the test site (web machine): a dab far from water 2.33 ms with the
  hook, 2.29 ms without; the end of that stroke 1.2 ms (nothing written); the end of a stroke in the lake 3.2 ms.
- **The wet band:** the terrain tiles' POINT attribute **`fr_wet`** (0 … 1; a dry tile has none), read inside the
  ground's look groups (`ground_looks.wet_band`: Attribute "FR wet band" → Base Color × 0.5, Roughness → 0.2; no
  closure added – Cycles' count 96 with and without). Not `fr_wb` as the brief said: an Attribute node reads 0 where a
  tile has no attribute, and 0 m above the water would be wet – a 0 … 1 wetness reads 0 = dry. The band:
  `STILL_BAND` above still water, the sea's `setup + r2` up its beach (the sea's mask from `shore()`; reached at most
  `SEA_REACH` 30 m sideways), faded over 0.1 m.
- **Save / open / undo:** the water meshes are emptied while a file is written (derived) and filled again; on open and
  after undo they are read back from the terrain without making a datablock (CLAUDE.md §8, task 0682).
- **Not yet:** a change of the weather's wind or of the sea (background, water level) redraws nothing by itself – the
  next terrain or water change does, or `MW.refresh(scene)`. 0631c's page may call `refresh` after such a change.
