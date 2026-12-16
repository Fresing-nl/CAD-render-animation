# Many buildings on one terrain – study 0756 part "Many"

*Written 16 Dec 2026 by a subagent of study 0756's worker. A study: nothing here is on `main` as app code. The prototype
is on the branch `claude/cad-render-animation-0756-c4mk4r`: `fresing_render/core/site_mass.py` (one stamp for every map
building), `tests/test_site_mass_0756.py` (4 tests), `tasks/0756/measure_many.py` (the measurements),
`tasks/0756/many_numbers.json` (every number). Never merge the branch.*

**Measured on the web machine:** 4 cores ("Intel(R) Xeon(R) Processor @ 2.30GHz" in
`/proc/cpuinfo`), 16 GB, Python 3.13, NumPy 2.5, no scipy, pure Python + NumPy (no Blender). One fresh process
per (path, number of buildings). **The terrain:** 2,048 m × 2,048 m at 1 m (4.2 M points, 1,024 tiles – above
`POINT_BUDGET`, so it warns), `hills(amp=8, scale=200)`. **The buildings:** invented rectangles, sides 6–20 m, any
turn, on a jittered grid over 1,960 m (196 / 61 / 19.6 m apart for 100 / 1,000 / 10,000; at 10,000 their blend zones
overlap almost everywhere, a few outlines overlap), ground level = the mean ground at the corners, stamp z = level −
0.15 m.

## In short

- **Today's per-building stamps work while you add them, and break when the project is opened again.** Adding 10,000
  one by one: ~3.5 min (7,772 measured in 150 s). But **opening the project** works every stamp out over the whole
  area at once: **125 s with 100 buildings** (measured), ~21 min with 1,000 and ~4.6 h with 10,000 (1.3–1.7 s per
  building, projected). This is a fault of the terrain core (`Terrain.__post_init__` → `_refresh(_all())`), and it
  bites already at 100 – it needs a fix in the core whatever 0636 does (below, N1).
- **Reading the ground goes over every stamp without a bounds check** (`height_fine`, `keep`): a vehicle's 4 m × 4 m
  at 5 cm costs **3.2 s at 10,000 buildings** (31 ms at 100) – per frame of a drive. Plants' `keep` on 10,000 points
  4.3 s. (N2.)
- **Every map building as a workshop building is out of the question** (SITE-API F6 confirmed): `add_building` slows
  with every building already there – 825 of 1,000 in 3 min, the last ones 0.55 s **each**; 10,000 would take many
  hours (extrapolated). Memory 550 MB for 825 buildings' workshop data.
- **One "mass" stamp holding every map footprint** (`core/site_mass.py`) gives **the same ground bit for bit** (0.000 m
  difference at all 4.2 M points, also where 2.9 M points lie in two or more buildings' blend zones; the gravel paint
  the same) and: opening 10,000 buildings **10.5 s** (instead of ~4.6 h), first heights 6.1 s, a vehicle's ground
  **0.5 ms** (instead of 3.2 s), `keep` 0.38 s (instead of 4.3 s), one building moved 4–15 ms (27–68 ms per-building).

## 1. The numbers

Times in seconds unless marked; "proj." = projected from the measured part, not measured.

| | 100 per-bldg | 100 mass | 1,000 per-bldg | 1,000 mass | 10,000 per-bldg | 10,000 mass |
| --- | --- | --- | --- | --- | --- | --- |
| Put them all on (add) | 0.15 (one by one) | 0.19 | 3.5 (one by one) | 1.65 | 150 for 7,772, the last 22 ms each → ~205 proj. | 6.3 |
| First heights, tile by tile (`refresh_areas` of every tile once) | 0.28 | 0.36 | 2.05 | 1.59 | 19.0 | 6.1 |
| **Open the project** (`from_store`: today's whole-area refresh) | **125** | 2.4 | **~1,265 proj.** (1.26 per bldg) | 4.3 | **~16,700 proj.** (1.67 per bldg) | 10.5 |
| One building moved 3 m / 2 m (ms, 5 buildings) | 1.5–4.2 | 2.0–3.0 | 1.6–7.2 | 1.4–5.4 | 27–68 | 4.3–15.3 |
| Tiles dirty after that move | 12–16 | 12–16 | 9–16 | 9–16 | 8–12 | 8–12 |
| `height_fine` of a vehicle's 4 m × 4 m at 5 cm (6,561 points, ms) | 31 | 0.3 | 292 | 0.6 | **3,195** | 0.5 |
| `keep` (plants, reach 2 m) on 10,000 points over the map (ms) | 45 | 99 | 399 | 267 | **4,255** | 381 |
| Stamp data in memory (tracemalloc, MB) | 0.04 | 0.09 | 0.5 | 1.1 | 5.7 | 6.3 |
| Store text (MB; 14.7 of it is the terrain itself) | 14.7 | 14.7 | 14.8 | 14.8 | 15.8 | 15.7 |
| Peak memory of the process (maxrss, MB) | 1,572 | 1,641 | 1,052\* | 1,660 | 1,115\* | 1,938 |

\* without a real load (it was projected): the load, not the stamps, sets the peak. The terrain alone with its hills is
~810 MB (4.2 M points × ~190 bytes while working); store + load hold two terrains for a moment (~1.6 GB).

Every building as a workshop building (`add_building` into one workshop, then `buildings(ws)` and `site_stamps(ws)`):

| Buildings | `add_building` | the last ones, each | `buildings(ws)` | `site_stamps(ws)` | peak memory |
| --- | --- | --- | --- | --- | --- |
| 100 | 0.64 s | 6.4 ms | 0.01 s | 0.01 s | 44 MB |
| 1,000 (spacing 61 m) | **180 s for 825** (stopped there) | 554 ms | 0.49 s (825) | 0.60 s | 550 MB |
| 10,000 (spacing 19.6 m) | **180 s for 821** (stopped there) | 558 ms | 0.54 s (818: 3 merged with a neighbour) | 0.62 s | 552 MB |

The cost per added building grows faster than the number already there (6.4 ms at ~50, 554 ms at ~775): 1,000 would
take ~5 min, 10,000 many hours (extrapolated, not measured). Then each would still be parts, walls and roofs in
Blender.

The first prototype of the mass (without the distance memo and the bucket ring, below) measured: add 0.3 / 2.5 / 10.2 s,
first heights 0.54 / 2.4 / 10.5 s, a move 3–4 / 2–9 / 7–26 ms – kept in the scratch only; the table has the final one.

## 2. Why per-building stamps get slow – where the time goes

1. **Opening** (`from_store` → `Terrain(...)` → `_refresh(self._all())`): ONE window of all 4.2 M points; every stamp
   whose bounds meet it (all of them) works its `shape` and `paint` out over all 4.2 M points: 1.3–1.7 s per building.
   `refresh_all()` (after an undo, `take_tile`) does the same.
2. **Every tile refresh loops over every stamp** (`sorted(self.stamps)` + `bounds()` of each): at 10,000 stamps ~10 ms per
   tile before any work – one add at 7,700 stamps cost 22 ms, a move 27–68 ms, the first heights 19 s.
3. **A stamp is worked out over the whole tile window** (4,225 points) even when it covers a corner of it.
4. **`height_fine` and `Terrain.keep` have no bounds check at all**: every stamp over every point asked.
5. `add_stamp` / `stamp(id)` search the list (0.35 ms at 10,000 – small).

## 3. The prototype – `core/site_mass.py`

- `@T.stamp_kind("mass") MassStamp(polys, levels, reach=1.15, slope=4, strip=0.75, slot=1, id="map buildings")`,
  order 80 like a building. Settings = the outlines and one ground z per building (plain tuples, saved through
  `T.store_text` as JSON; 10,000 rectangles ≈ +1 MB of store). `check()` builds the arrays: every edge (ax, ay, bx, by),
  each building's box, and a **bucket index** (32 m squares → the buildings whose grown box meets it).
- `shape` / `paint` / `keep` work on **any points** (the grid, or 0598's 5 cm rows – nothing baked into the grid, as
  TERRAIN-API §4 asks): the points are grouped by bucket; per bucket a points × edges distance table (the same + − × ÷
  √ as `workshop_site.poly_dist`, element for element), a min per building (`np.minimum.reduceat`), even-odd inside per
  building (XOR `reduceat`), then the buildings applied **in list order** exactly as one `BuildingStamp` each would be –
  so the result is the per-building stamps' bit for bit (tested, also on overlapping blends and a 5-corner outline).
  Deterministic: no trig / exp / hypot.
- `shape` keeps its distance table for `paint` of the same window (the terrain asks both one after the other; windows up
  to 100,000 points). `keep(reach)` looks in the buckets round the point's (reach ≤ 32 m: the 3 × 3 round it).
- `areas()` = one rectangle per building: adding / removing the mass works out only the tiles with buildings.
- `move_one(t, sid, i, poly=, z=)`: one footprint moved or re-levelled – its edges, box and buckets changed in place
  (another corner count lays the arrays out again), then only its old and new tiles worked out. (`move_stamp` with all
  the outlines would work out every building's tiles.)
- The core needed **no change** for it.
- Tests (`tests/test_site_mass_0756.py`, 4, 2.5 s): mass = per-building stamps (heights, shares, `height_fine` on random
  points, `keep`); one building moved = the same as `move_stamp` of its own stamp, the same dirty tiles, only those
  tiles change, back to its old place = the old ground; store and read back; refusals in words.

## 4. What a map area needs instead

- **M1. A map area = ONE mass stamp per area** (from 0636's map data: outlines + a level each), never workshop buildings
  (F6) and never one `BuildingStamp` each. Workshop buildings (the user's own, a handful) stay as they are; a map
  building the user wants to work on is taken OUT of the mass and becomes a workshop building (`move_one` / a remove-one
  call + `add_building`).
- **M2. Its ground looks the same as a workshop building's** (same rules, bit for bit), so taking one out of the mass
  does not change the ground under it.
- **M3. In Blender the map buildings are ONE mesh per tile or area** (extruded outlines, a roof colour), not objects –
  not measured here (the 0756 move study measured 25,000 objects: a relations change ~1.7 s).
- **N1 (core, needed even without 0636): open a project tile by tile.** `Terrain.__post_init__` / `refresh_all()`
  should refresh per tile (or clip each stamp to its own bounds' sub-window) instead of one whole-area window: 100
  per-building stamps would open in ~0.3 s instead of 125 s (the tile-by-tile number above). Also halves the peak.
- **N2 (core): a bounds check in `height_fine` and `Terrain.keep`** (as `_refresh` has): today a vehicle on a site with
  100 buildings pays 31 ms per ground read, with 1,000 0.3 s.
- **N3 (core, optional): a stamp index** (stamps by tile, kept on add / move / remove) so a tile refresh does not loop
  over every stamp – only matters past ~1,000 stamps; with one mass per area it is not needed.

## 5. Open

- Map buildings' **levels**: here the mean ground at the corners; a real place (0636) may have a floor height in its
  data, or should use `fit_level` (cut ≈ fill) – `fit_level` per building on 10,000 was not measured.
- **No wall thickness** on map data: one `reach` for all (half a 0.3 m wall + 1 m).
- **Removing / adding one** map building inside the mass (only moving one is written); an outline that is not simple
  (holes, a courtyard) is read even-odd, like `BuildingStamp`.
- The whole-area **load** of the mass still takes 10.5 s and ~1.9 GB peak at 10,000 – N1 (tile by tile) would bring it
  near the 6 s of the first heights and lower the peak.
- `keep` of scattered points pays per bucket (99 ms for 10,000 points at 100 buildings, more than the per-building
  stamps' 45 ms there); plants ask it per tile (dense points), where buckets are few – not measured that way.
- The terrain itself: 2 km × 2 km at 1 m is ~810 MB while working and a 14.7 MB store; a real place of that size wants a
  coarser Detail (2 m) away from the machine, or several areas – not part of this measurement.
