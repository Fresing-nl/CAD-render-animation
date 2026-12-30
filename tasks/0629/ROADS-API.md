# The road core – hand-over note (task 0629a)

For the tasks that build on it: **0629b** (roads in Blender: ribbons, markings, holes in the ground), **0629c** (the
Roads step on the Outdoor tab), **0629d** (crossings and roundabouts), **0629e** (the motorway with interchanges),
**0598 V0** (the drive core's curve) and **V6** (wheels on the ground), **0628** (plants keep off), **0630 / 0631 /
0633**. Written 14 Dec 2026 with the finished core; changes after that go at the bottom.

Two modules, pure Python + NumPy, no Blender: `fresing_render/core/path_c2.py` (the line) and
`fresing_render/core/roads.py` (`import … roads as R` below). Tests: `tests/test_roads.py` (incl. the golden heights
`tests/data/roads_golden.json`), `tests/test_roads_breakers.py` (the independent tester's). The terrain they stamp onto:
`tasks/0627/TERRAIN-API.md` (`T` below).

Units: **metres**, x / y on the floor, z up, grades and cambers as shares (0.06 = 6 %). Every refusal is a
`T.TerrainError` with a plain sentence – show it as it is.

## 1. The line – `core/path_c2.py` (one curve for roads and drives)

The C2 cubic spline with chord-length knots that study 0598 settled for everything that drives (DRIVE-API §7).
**0598 V0's `core/drive_curve.py` wraps this module** (its `Curve(points, start_dir, end_dir, closed)`); never a second
copy. Only + − * / sqrt (no LAPACK, no trig): the same points give the same line bit for bit on any processor.

| Call | What |
| --- | --- |
| `C.Line(points, step=0.25, start_dir=None, end_dir=None, closed=False)` | the dense line through the points |
| `.xy` (n × 2), `.s` (n, m along), `.t` (n × 2 unit tangents), `.k` (n, 1/m, + = turning left) | the dense points |
| `.length`, `.knot_s` (the station of every clicked point – one per point given, helpers left out; a point clicked twice on one spot has the same station as its twin) | |
| `.turns_back()` | does the line reverse anywhere (a cusp – roads refuse it; a drive curve may start so) |
| `.at(s)` → (xy, tangent, curvature) at stations s (clipped to the line) | between dense points |
| `.offset(o)` | the line moved o m to the left (o < 0: right) |
| `.tightest()` | the tightest radius (inf for a straight) |
| `C.helpers(points, closed)` → (P, idx) | the points with hidden helpers (idx −1) on a span > `LONG` (2.5) × its neighbour |
| `C.tangents(P, start_dir, end_dir, closed)` → (D, h) | the spline's first derivatives per metre of chord, the chords |

- Free ends are natural (no bend at the end); `start_dir` / `end_dir` clamp an end to a direction (any length, not
  zero); `closed` makes a loop, C2 at its first point too (≥ 3 different points; the last point is not repeated – a
  loop drawn back onto its first point counts once). A loop has no end directions (refused).
- Points closer than 1 µm to the one before count once; fewer than two different points is a `ValueError` (roads turn
  it into a `TerrainError`). So is a line that turns straight back on a point (out and back along one line, a loop
  through points on one line): it has no direction there.
- A corner comes out tighter than clicked (three clicks on a 6 m radius → 3.6 m at the tightest): warn with
  `tightest()` (the roads' `problems` do).

## 2. A road – the stamp `R.Road` (`@T.stamp_kind("road")`)

A road is a stamp of the terrain: its settings are saved with the terrain's stamps (`T.store_text`), `remove` leaves
no mark, undo brings it back with the terrain, plants keep off it, wheels read it through `t.height_fine`. **No new
saved field anywhere** – the Blender side stores nothing of its own about roads. **Import `core/roads.py` before
`T.from_store`** (else "This terrain has a 'road' that this version of the app does not know").

**Settings (all saved, plain JSON):**

| Field | What |
| --- | --- |
| `id` | the road's name, unique on the terrain ("road 1"); never changes |
| `points` | ((x, y), …) the clicked points, ≥ 2 |
| `kind` | one of `R.KINDS` (below) |
| `width`, `lanes` | carriageway (1–60 m), lanes in all (1–8; 1 = one lane both ways) |
| `camber` | crown fall each way (≤ 20 %) |
| `kerb_h`, `walk` | kerb height (0 = no kerb) and pavement width behind it |
| `shoulder` | shoulder / verge width (no kerb) |
| `surface` | "ribbon" (a mesh of its own on top: 0629b) or "paint" (painted ground only) |
| `markings` | "none", "centre", "edges", "edges_centre" |
| `drive` | **"right" or "left"** – the side driven on (owner 14 Dec: right now, left-hand traffic later); never hard-code a side: `lane_offset` and the markings read this |
| `max_grade`, `fill`, `cut` | steepest grade; bank slopes as metres across per metre up (fill 1 : 2, cut 1 : 1.5) |
| `levels` | the road's own height line, uniform along it (~every 5 m) – worked out by the fit, then the road's |
| `reach` | how far the banks may go past the corridor (3–40 m, set by the fit) |
| `pins` | ((point index, z), …) heights pinned on points (the user's; a joined end's) |
| `follow` | "Follow the ground": refit at a brush stroke's end (owner 14 Dec: on for a new road, off once a height is pinned) |
| `joins`, `ends`, `tier` | per end the road it joins ("" = none), that road's surface there as a plane and how far the mouth reaches past the end (x0, y0, z0, gx, gy, reach: a skewed end's wedge of the main road's kerb comes down to the plane – a dropped kerb) and, since 0629b, that road's edge and band (see "Changes after the first version"), and the tier (1 + the joined roads' highest) |
| `slot`, `shoulder_slot`, `walk_slot`, `middle_slot`, `middle` | paint slots of the carriageway, shoulder, pavement and a middle strip of `middle` m (a farm track's grass); −1 = no paint |

**Worked out, never saved:** `line()` (a `C.Line`, cached by the points), `order` (30 + 0.1 × tier: after the
terrain's other stamps, side roads after their main road, **before the pad (90): the pad stays flat and the road takes
its height there** – owner 14 Dec, Q5), `half`, `edge` (the ribbon's end: half, or half + pavement), `outer` (half the
corridor: + shoulder, or + pavement + 0.6 m verge), `areas()` (one rectangle per 24 m of line: the tiles a change works
out again), `locate(X, Y)` → (s, o, a, near), `section(s, o)`, `z_centre(s)`.

**Kinds (`R.KINDS`, owner 14 Dec, Q1 – six now; the motorway is 0629e's):**

| id | Words | Width | Lanes | Camber | Edge | Surface | Markings | r_min | Steepest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `yard` | Yard / site road | 6.0 | 2 | 1 % | shoulder 0.5 | asphalt ribbon | none | 9 m | 8 % |
| `lane` | Lane | 3.5 | 1 | 2.5 % | shoulder 0.75 | asphalt ribbon | none | 12 m | 10 % |
| `road` | Country road | 7.0 | 2 | 2.5 % | shoulder 1.5 | asphalt ribbon | edges + centre | 40 m | 6 % |
| `street` | Street with kerbs and pavements | 6.5 | 2 | 2.5 % | kerb 12 cm + pavement 1.8 | asphalt ribbon | centre | 15 m | 8 % |
| `track` | Gravel track | 5.0 | 1 | 3 % | shoulder 0.5 | gravel painted | none | 10 m | 12 % |
| `farm` | Farm track | 3.0 | 1 | 2 % | grass verge 0.4 | gravel painted, 0.9 m grass in the middle | none | 8 m | 15 % |

`R.KIND_ORDER` is the list's order; `R.kind_settings(kind)` the settings a new road of it gets (the page's kind
switch passes them to `move`). Markings: white, dashes 3 m in 9 m (drawn by 0629b from the UVs).

## 3. Calls a page makes (each is ONE change of the ground; all or nothing)

| Call | What |
| --- | --- |
| `R.new(kind, points, id, **settings)` → Road | a road of a kind (not on the terrain yet); an unknown kind or setting refused |
| `R.add(t, road)` → road | joins placed, levels fitted, crossings refused, then on the terrain (the same object) |
| `R.move(t, id, refit=None, **settings)` | change settings; `refit` default = its `follow`; joined ends stay on their roads; side roads joined to it follow |
| `R.drag_point(t, id, i, (x, y))` | one point moved (a joined end slides along its main road) |
| `R.insert_point(t, id, i, (x, y))` | a point before point i (i = count: after the last); pins move with their points; a joined end that is no longer the end lets go |
| `R.delete_point(t, id, i)` | a point deleted (two stay); deleting a joined end lets go of the join; deleting a pinned point takes its height with it (refit) |
| `R.join(t, id, end, main_id)` | end 0 (start) or −1 onto `main_id`'s carriageway: a T-junction |
| `R.unjoin(t, id, end)` | let go: the point stays, the join's height goes |
| `R.pin(t, id, i, z)` / `R.unpin(t, id, i)` | pin a height on point i (turns `follow` off) / take it off. A pin pulls the height line in at half the steepest grade and its last correction adds at most 30 % of it, so a pin the road can reach keeps the road within its grade; pins stay exact when points are dragged or inserted with `follow` off |
| `R.remove(t, id)` | take a road off; side roads joined to it let go and refit |
| `R.fit_stale(t)` → [ids] | **after a brush stroke** (0629c's `STROKE_END` hook, inside the stroke's undo step): refit every road with `follow` the stroke met |
| `R.roads(t)` | the roads, in the order added |
| `R.problems(t, road)` → [sentences] | what is wrong, in words – nothing refused: a bend tighter than the kind's or than the road is wide, steeper than its grade (pins need it), a bank cut off at 40 m, outside the area, **across the machine's pad**, joined to a road that is gone, **on top of another road** |
| `R.crossing(t, road)` → sentence or None | why a road may not stand as it is (crosses another road or itself) – `add` / `move` / `join` raise it |
| `R.surface_z(road, x, y)` | the road's own surface (without the pad or another road over it) |

Refused in words (`TerrainError`, nothing changes): a name already used; an impossible setting (width < 1 m, a slot out
of range, an unknown kind / surface / markings / drive …); **a road that crosses another road or itself without a
join** (R3 – "Roads that cross need a crossing, which comes later – end this road on 'x' to join it there"); a join to
itself, to a road that joins it (a cycle), to a road that is gone, at or past the main road's end, from an end more
than 5 m beyond the main road's corridor, or that leaves the side road shorter than 1 m; pinning a joined end; a lane
the road does not have; a value of the wrong kind (a word or a tick box where a number belongs, None …); a road that
turns straight back on itself. **A change that moves side roads is all or nothing:** a main road moved however far
pulls its side roads' ends along (no 5 m limit when following); when a side road cannot stay on it (the main road got
shorter than where it joins, it would cross another road, side roads would go deeper than 32), the whole change is
refused in words and every road is put back as it was, the ground bit for bit.

The heights do not depend on which end a road was drawn from (the grade is clipped both ways and the two passes
averaged).

A brush beside a road: the **banks follow at once** (they are a clamp of the ground so far); the **road's levels
never move by a dab** – with `follow` on, `fit_stale` refits them at the stroke's end (owner 14 Dec, Q2).

## 4. What the Blender side draws (0629b)

| Call | What |
| --- | --- |
| `R.mesh(road, others=R.roads(t), t=t)` → dict or None | the ribbon (None for a painted road): `co` (V × 3, world, draped on `t.height_fine` + 5 mm), `faces` (F × 4), `mat` (F: `MAT_ASPHALT` 0 / `MAT_KERB` 1 / `MAT_WALK` 2), `uv` (V × 2: **u = offset m, + = left of the drawn direction; v = station m**), `mark` (V: 0 at a mouth – no edge line there) |
| `R.hidden_faces(t, R.roads(t), tx, ty)` → (64 × 64) bool | the tile's ground faces wholly under a ribbon (row = y): hide them (a face attribute + one Delete on the tiles) |
| `road.areas()` | the rectangles to compare with written tiles: the ribbons to write again after a tile changed |

A cross-section every 1 m: 5 columns without a kerb, 11 with (pavement, kerb top, kerb face – two columns 0.1 mm apart
–, gutter, carriageway …). At a mouth the main road's kerb and pavement faces are left out (`_gaps`). The markings are
drawn from `uv` + `road.markings` + `road.drive` + `road.lanes` – 0633 replaces the looks, never the meaning of the UVs.

## 5. For the wheels (0598) – from DESIGN.md "For the wheels", word for word

- `Surface.height` = `t.height_fine` – it already holds every road exactly (the kerb's 12 cm step is exact at any
  point, tested); the ribbon lies on the same surface (+5 mm), so wheels and picture agree.
- `Surface.kind` = the painted slot under the wheel (asphalt / gravel / concrete) – 0627's paint.
- "Drive along this road" = `lane_line(road, lane)` → 0598's `reduce_path` → a piece with `from_road = id`. Same
  curve module, so a lane follows the ribbon to millimetres.

Lanes: `R.lane_offset(road, lane)` (m from the centre line, + = left) and `R.lane_line(road, lane)` (the dense line in
its driving direction). Lane 1, 2 … are driven in the drawn direction, −1, −2 … the other way (the line back to
front); with `drive` "right" lane 1 lies right of the drawn direction, with "left" left of it. A one-lane road is
driven down its middle both ways (lane 1 or −1 only).

## 6. Contract for later tasks – from DESIGN.md, word for word

0630 buildings: a building's apron or yard is a road of kind "yard" or a pad. 0631 water: a bridge is not in O3; a road
across water is refused in words ("bridges come later"). 0633 realism: materials, wear, kerb looks, road edges into
the grass – never the stored settings, the line, the levels or the UVs' meaning. Channel prefix `r_` (0628's contract)
if a road ever paints its own channel (not now: it uses the 8 slots).

Plants (0628): `road.keep(X, Y, reach)` is 0 on the corridor, rising to 1 over 1 m from `reach` metres beyond it.

## 7. Room left for 0629d and 0629e (named here, not built)

- **Junction kinds.** Today a join is a **T-junction**: a road's END on another road's carriageway (`joins`, `ends`,
  `tier`). 0629d adds a **crossing** (four arms, no step) and a **roundabout** (an island, its arms, splitter islands)
  as a new stamp kind of its own – proposed `@T.stamp_kind("junction")` with `kind` "crossing" | "roundabout", its
  centre, radius and the arms' road ids – applied after the roads it joins (an order above theirs, below the pad).
  An arm is a road whose end `joins` the junction's id instead of a road's: `_place` then asks the junction for the
  end's point, height and plane (the same three numbers a road gives today). A crossing is **not** two T-junctions
  laid over each other (their kerbs and planes would fight); `crossing()` keeps refusing two roads that cross until a
  junction stands there. A roundabout's ring can be `C.Line(points, closed=True)` or drawn as a circle.
  **Built in 0629d another way: section 9** – an arm is a road with a POINT on the junction's middle, not a join.
- **Decks above the ground (bridges, flyovers – 0629e).** The heightfield cannot carry a road above another one, so a
  stretch of road on a deck is NOT a stamp: proposed a road setting `decks` = ((s0, s1), …) stretches drawn as their own
  objects (deck, piers, abutments – `core/road_decks.py`), where the road's `shape` leaves the ground alone (except
  the abutments' fill) and `crossing()` lets a deck pass over another road. The wheels then read the deck's surface,
  not `t.height_fine` (0598 needs a second surface source there).
- **The motorway section (0629e).** A kind with two carriageways: proposed settings `lanes` per direction (today's
  `lanes` is the total), `reserve` (central reservation width), `barrier` (crash barriers on the reserve / the edges),
  `hard` (hard shoulder width); `section()` gets the two crowns falling outwards from the reserve. Slip roads are side
  roads whose join is a taper along the main road instead of a T – a join `kind` on the end ("t" | "taper").
- **Left-hand traffic.** Already a value (`drive`); the markings (0629b) and the slip roads (0629e) read it.

## 8. Measured (web machine, 4 cores, no graphics card)

`tasks/0629/measure_1km.py`: a 1,116 m road on a 1 km × 1 km site at 0.5 m (4.7 M points, 1,156 tiles), hills 12 m.

| What | Seconds |
| --- | --- |
| Add (fit + stamp, 200 tiles marked) | 0.46 |
| Drag one point (refit + `move_stamp`, 209 tiles) | 0.50 |
| Width changed, no refit | 0.48 |
| Stroke-end refit (`fit_stale`) | 0.49 |
| A side street added / joined | 0.14 / 0.16 |
| The main road dragged with a side road joined (both refit) | 0.72 |
| `t.height_fine` on 1 M points with these roads | 0.84 |
| Without `Stamp.areas` (one bounds box): add / drag / main + side | 1.18 / 2.42 / 3.61 |

Most of a drag is the ground worked out again over the old and the new corridor (both the whole road – the levels are
fitted again along all of it). If 0629c finds a drag of a long road too slow, refit and refresh only the stretch near
the moved point (Risks R7 of DESIGN.md) – measure first.

## 9. Crossings and roundabouts – `core/road_junctions.py` (0629d; `J` below)

One stamp per junction, `J.Junction` (`@T.stamp_kind("junction")`, order 35: after the roads, below the pad).

- **Which roads are on it** is never stored: every road with a point **exactly on `at`** (`J.members(t, j)`). A road that
  passes has two arms, one that ends there has one. A T-junction (0629a's `joins`) is still a join, not a junction.
- **No step at a seam:** the junction is ONE plane (`z`, `gx`, `gy` – `fit_plane`, from the ground along its arms, never
  steeper than its roads may be). `settle(t)` hands it to the roads as `Road.nodes` (derived, not saved): inside the
  junction a road's surface IS that plane, over the next metres it turns into its own cross-section, and its height
  profile is pinned there. Each arm's seam lies at `Arm.m` from the middle. A road with Follow the ground **off** keeps its
  own line in `Road.own` (saved; `z_own`) while junctions hold its `levels`; it comes back when they go.
- **Its banks make way** for the roads and junctions beside it (`Junction._guard`, back over `GUARD` = 3 m). A road that is
  not on it may not run over its kerbs (refused in words); a height pinned inside it is refused, one too close to it to be
  kept is said by `R.problems`.
- **The outline** is exact: straight edges, the ring, and arcs of one radius per corner (`Fillet`; by the kinds, or
  `corner`). `Geo.field(x, y)` = the signed distance to the carriageway + the nearest edge; the ground's shape, its paint
  and the ribbon all read it, so they cannot part.
- **The ribbon** `J.mesh(t, j)`: as `R.mesh` + `tris` / `tri_mat` (slot 3 = the white lines); None = nothing to draw. A road's
  own ribbon stops at the seam.
- **Calls** (all or nothing, a refusal is a sentence): `J.add(t, "crossing" | "roundabout", at, **settings)`,
  `J.move(t, id, **settings)` (`at=` takes the roads' points along; `kind=` turns one into the other), `J.remove(t, id)`;
  `R.add` / `R.move(…, cross=True)` make crossings where the road crosses others (`make_crossings`), without `cross` it is
  refused as before. `R.state(t)` / `R.restore(t, was)` = every road and junction, for a drag worked out from its start.
- **Checked at every change** (`J.check`): each arm long enough, 30° or more between two arms, no two junctions (or a
  junction and a T-junction) within each other, no road through a roundabout past its middle.
- **As in a country** – `core/road_look.py` (no Blender; `L`): `L.COUNTRIES` = one row of plain values per country (`NL`, `DE`,
  `GB`, `FR`, `US`: driving side, give-way teeth / blocks / dashes, zebra, cycle paths, the lorry strip, line colour, signs,
  posts). `J.dress(t, cid)` gives every road and junction that look (`""` = plain again; what has no room is made with less
  and its ids come back), `J.redress(t, id)` one of them, `J.country_of(t)` = the roads' country (None = no road yet). Saved per junction as
  its own choices (`country, cycle, zebra, apron, signs, planting`), per road `country, cycle, drive`. `L.build(geo)` → `Look`:
  raised `decks`, `flats` (paint, red paths), `things` (signs, lamps, flowers with their colours); `J.mesh` lays them into the
  ribbon. **A new country = one row in `COUNTRIES` + one item at the END of `FRMaker.road_country`.**
- **Green islands** are the terrain itself: their ribbon is a kerb and `L.DECK_IN` = 0.95 m of grass, inside it (`Look.open`)
  the ground's own faces show, painted as grass, and `keep` lets plants grow there.
- **Wear** (`blender/maker_roads.py` `_wear`): patches, cracks and worn paint in the world's metres, so a road and its junction
  have the same; the wheels' tracks from the point attribute `fr_road_wear` (0 at every seam) and the ribbon's `fr_road_ring` (a
  ring's lane, m from its middle). Derived, no new setting.
- **For maps of a real place** (the owner's wish of 22 Dec): the place's country code picks the row – `J.dress(t, "DE")` after the
  roads are made; a country without a row takes the nearest one (left-hand traffic → `GB`), a value the maker picks.
- **For 0629e:** a slip road's end is a taper on a road, not a junction; a flyover's deck has to be skipped in
  `make_crossings` (it asks `R`'s own crossing search). An interchange's roundabouts are plain `J.add`s.
- **For the wheels (0598 V6):** `t.height_fine` holds the junction like everything else; the way round a ring is a circle of
  `radius − ring / 2` round `at`.

## Changes after the first version

- **Task 0629b – a skewed T-junction and the mouth.** Found when the ribbons were drawn: a side road joined at a slant
  left its kerb and pavement wedge ~0.5 m into the main carriageway (up to 10 cm high), a strip of ground between the
  two roads' pavements, and the side road's banks lifted the main road's pavement over its ribbon. Now:
  - `ends[k]` holds **`R.JOIN_LEN` (76)** numbers: the plane and reach as before (`[0:6]`), then the way into the main
    road's middle (`[6:8]`), a half-width `span` (`[8]`), the main road's `band` (`[9]`: its kerb, pavement and verge,
    `outer − half`), the main carriageway's edge as a table (`[10:43]`: `EDGE_FIT` = 33 offsets at even steps over
    ±span, read from the main road at the join – a circle or a fitted curve was 2–5 cm off at ±6 m where the spline's
    bend changes) and the height of the main corridor's outer edge at the same steps (`[43:76]`; a plane carried 5 m
    along it was 7 cm off). `R.edge_in(ends[k], X, Y)` = how far points lie past that edge into the main road (within
    2.5 mm on the test roads), `R.band_height(ends[k], X, Y)` the outer edge's height there. Derived, like the plane:
    worked out again at every join / follow.
  - `Road.shape`: the corridor ends ON the main road's carriageway edge – past it the main road's own surface stays
    (`_end_regions` "in_main"), and a skewed end's obtuse corner carries on to the edge ("more"). `_mouth` leaves the
    main carriageway alone. **In the main road's band** (`_main_band`) everything but the side road's carriageway is
    the main road's – its banks no longer lift the main pavement, and its own kerbs and pavements run into the main
    pavement (its kerb face takes the step); over `BAND_RAMP` (2 m) before the band they ramp to the band's outer edge
    height (`band_height` – never to the main road's banks beyond it).
  - `Road.section`: near a joined end the kerb / pavement base follows the plane at its own point (the main road's grade
    across the side road), and `profile` gives a joined end's pin a `LANDING` of 6 m (the end's last metres level with
    the main road, so a drag along it moves no step into the mouth).
  - `R.mesh`: the side road's ribbon is **mitred** onto the main road's edge (`Road.end_mitre`, `Road.place`: its
    carriageway `JOIN_IN` inside the edge, its kerbs and pavements `MITRE_OUT` (1 mm) before it). The main road's kerb
    top and pavement **make way exactly where the side road's ribbon crosses each column** (`R.mouth_gaps`: rows put
    at the crossing, the rows inside fold onto it); its kerb face stays, its top on the side road's surface, and a
    `KERB_LIP` (3 mm) of the kerb top stays under the side road's mitre (13 columns on a street). Rows every 0.2 m
    where the ramp is (`_band_rows`).
  - `R.hidden_faces` asks `Road.cover(X, Y, margin)` (what a ribbon covers, mitre included); at a mouth the main road
    counts its carriageway up to its edge, not the side road's ribbon (`Road.ribbon_at_end`).
  - Measured on the tour's test roads (a 6.5 m street, its side street at ~74°, the crane's pad): the main carriageway
    within 1 mm of its own section round the mouth (was up to +102 mm); the ground drawn at least 2.0 mm under every
    ribbon at 20,000 random points a road (was up to 54 mm above it at the mouth); no ground face hidden without a
    ribbon over it. **The golden file moved** (`tests/data/roads_golden.json`, rewritten): the landing, the pavement on
    the plane and the main band change the heights near joined ends.
- **Task 0629d – crossings and roundabouts** (section 9). `R.add` / `R.move` take `cross=`; `Road.nodes`; `R.state` / `R.restore`;
  `Road.own`; `R.pin` / `unpin` on a point that is a junction's middle pin the junction. The golden heights of 0629a / b did not move.
- **Task 0629e – motorway, bridges, interchanges** (section 10, below).

## 10. Task 0629e: a motorway, a road over another, interchanges

`R` = `core/roads.py`, `J` = `core/road_junctions.py`, `I` = `core/road_interchange.py`, `D` = `core/road_decks.py`, `K` =
`core/road_course.py`; in Blender `MR` = `blender/maker_roads.py`, `OR` = `blender/ops_maker_roads.py`.

- **Motorway** – `R.new("motorway", points)`: an ordinary road with kind `motorway` (26.2 m, 2 + 2 lanes, `STYLE` of its own). No
  road joins it, no crossing or roundabout stands on it: refused in words. `R.lane_offset(r, 1)` = the lane beside the hard
  shoulder (8.0 m), `2` = the fast one (4.4 m), `-1`, `-2` the other way.
- **Bridges** – `Road.over` = the ids of the roads it passes over (saved, a choice); `Road.decks` = `((from, to, height), …)` along
  it, worked out from the roads (`R.bridges`, at every change). `R.on_deck(r, s)`. A deck lies `D.UP` = 6.9 m over the road below
  (5.5 m free + 1.2 m of bridge + camber), level; the road's profile holds it, its banks carry the rest, the ground under it
  is the lower road's. `J.make_crossings` makes a bridge where a motorway is involved, else a crossing;
  `J.to_bridge(t, jid)`, `J.swap_bridge(t, up, down)`, `J.to_crossing(t, up, down)`. Three roads over each other are refused.
- **Driving over and under**: `Road.z_centre(s)` is the deck's height on a bridge. The terrain (`t.height`) is the ground UNDER
  it – what drives over a bridge asks the ribbon (a ray, as the drive tool's `Underfoot` does) or `z_centre`.
- **An interchange is ONE stamp** – `I.Interchange(form, at, turn, speed, …)`; form in `I.SHAPES` (`diamond`, `trumpet`,
  `cloverleaf`), speed 80 / 100 / 120. `I.add(t, form, at, **settings)`: on a motorway (within 25 m of its line) it goes into it –
  the motorway becomes two roads that end on it (`I.remove` makes them one again, with the old id). `I.planned` = the same
  without doing it (it does not refuse for want of ground: `Layout.box` / `I.needs(form, speed, turn, drive)` say how much).
  `I.move(t, id, **settings)`, `I.port_near(t, x, y)`.
- **Grades** – `I.gentle(iv, gx, gy)` = the plane's slope, or as near to it as every road carries: a road's own climb and the plane's
  together stay within its kind (`I.grade_max(strip)`). `check()` and `fit_plane` ask it; a new shape (0629f) needs nothing more.
- **Its ends** – `iv.ports()` → `Port(at, out, motorway, name)`: a road whose first / last point is at a port and whose `joins`
  names the interchange is held there in place, height and direction (`Road.dirs`), and comes along when it moves.
- **Its inside** – `iv.layout()`: `mains`, `slips`, `rings` (the diamond's roundabouts), `strips` = all of them as `D.Strip` (`line`, `of("h", s)`
  the height over the interchange's plane, `of("left" / "right", s)` the edges, `place(s, o)`, `on_deck(s)`), `shapes()` (Map), `outline()`.
  A line to drive on: `strip.place(s, offset)`, its height `iv.plane(x, y) + strip.of("h", s)`. A new shape = a method `_<name>` that
  calls `self.main / self.slip / self.port` + a row in `SHAPES` and `ABOUT`.
- **Mesh** – `D.drawn(t, thing)` = ribbon and bridges as one mesh for a road or an interchange (`MR` draws both the same way).
- **Ground** – `MT.make_room(scene, rect, step=1.0)`: grows the terrain to hold `rect`; one finer than 1 m becomes 1 m. `OR.place_interchange`
  and `OR.change_interchange` call it. On a ground with a point every 2 m a ground face may stand a few mm over a road's edge.
- **For maps of a real place (0863):** use bridges for what crosses at another height (`over`), not the interchanges: a real one has its
  own shape. **For 0834i:** `MR.set_up_interchange(scene, form)` is the tour's scene.

## 11. Task 0629f: thirteen shapes, sizes from rules, what fits

`I` = `core/road_interchange.py`, `Y` = `core/interchange_layout.py`, `Q` = `core/interchange_rules.py`.

- **Shapes**: `I.SHAPES` (id → name), `I.ABOUT` (what for), `I.SIDE_ROAD` / `I.THREE` / `I.ALONE` = with an ordinary road / a motorway that
  ends / beside one motorway; the rest join two motorways.
- **Settings of `Interchange`** beside 0629e's: `size` (1 = the rules), `angle` (30–150), `level` (auto, up, down, half), `top` (second,
  motorway), `below` (road, rail, water), `up` (0 = worked out), `lanes`, `lanes2`, `width2`. All are choices and saved with the stamp;
  `lift` (0 … 1: how much of the difference the upper road climbs) is worked out again.
- **`I.fits(t, at, speed, turn)`** = rows `{form, long, wide, height, bridge, why}`, smallest first, `why` = None or a sentence; at two
  roads that cross it takes their angle, widths and which is on top. **`I.fits_instead(t, iv)`** the same for one that stands.
  `I.trial(iv, **settings)` = how it would be, without the ground.
- **`I.add` on two crossing roads** (one over the other by `Road.over`, or a crossing): both are cut and end on it; `I.remove` makes both
  whole again (with the points that lay inside, `inside`; side roads and junctions further out stay on their piece). `I.lanes(t, road, n)` = a motorway's lanes, through its interchanges.
- **To drive on**: every slip road is a `Strip` in `lay.slips`; its lane's middle is `strip.place(s, max(0, 2.4 - strip.of("right", s)))`
  (it comes out of the lane beside it), the height `iv.plane(x, y) + strip.of("h", s)`. `tests/test_road_interchange_shapes.py`
  `truck_through` drives a tractor with a semi-trailer so.
- **A slip road's edges**: lane 3.6 m from `strip` offset `D.SLIP` (inner) to `D.SLIP - 3.6`; the asphalt's edges are `strip.of("left" | "right", s)`,
  at their widest `lay.wl` / `lay.wr` (`Q.across(country)`).
- **Railway tracks** (0904c's stamp `rails`): `core/interchange_tracks.py` – `piers(t, iv)`, `under(t, iv)`, `problems(t, iv)` (rows with the
  track's id and metre). `iv.meshes(t)` with the terrain, or its columns do not see the tracks.
- **Not made**: bridges of a real place's map (0863d, e). The whole shape lies on ONE plane fitted to the ground.
