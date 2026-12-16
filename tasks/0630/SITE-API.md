# Buildings on the ground – hand-over note (task 0630a)

For the tasks that build on it: **0630b** (buildings in the Outdoor tab), **0629** (roads to the doors), **0628**
(plants keep off), **0634** (saved areas), study **0635** A2 and **0636** (real places). Written 15 Dec 2026 with the
first working code; changes after that go at the bottom. Design and numbers: `tasks/0630_prep/DESIGN.md`.

Pure Python, no Blender: `fresing_render/core/workshop.py` (levels, the parts) and `fresing_render/core/workshop_site.py`
(buildings, aprons, yards, the stamps, fit, add / move / remove). Metres, degrees, z up.

## 1. The data – all inside the workshop's ONE dict (no new Blender field)

```
rooms[i].level   float, metres: the floor's top (default 0.0). Every room of one building the same – else check code
                 "levels" (a remark; the BIGGEST room's level is built)
yards            [{"id": "y1", "points": [[x, y], …] (ccw), "surface": "concrete" | "asphalt" | "gravel",
                   "plane": [c, gx, gy]}]       its top z = c + gx·x + gy·y
```

- `FORMAT` stays 1 (additions only). An older app keeps both in `more` and writes them out again; it builds the
  building at 0 and no yard. `to_data` writes `"yards"` only when there is one (an old workshop's dict is unchanged).
- `from_data` refuses in words: yards not a list, a yard without an id, two with one id, fewer than 3 corners, a corner
  or plane that is not numbers, a surface not in `W.YARD_SURFACES`; a room level that is not a number. A level that code
  set to NaN / inf is built at 0 and named by `check` (code "number").
- The terrain's store gets two new stamp kinds, `"building"` and `"yard"`. **Import `core.workshop_site` before a store
  is read** (`maker_terrain`, R3) – else `from_store` refuses the store in words ("a 'building' this version does not
  know"). `workshop.py` imports it lazily as one of its `ADDONS`; any `parts()` / `check()` call loads it too.

## 2. Levels in the core (`core/workshop.py`)

A **building** = rooms that share a wall + a room standing in another (also a room standing in an open-roof yard
room). `_Topo._levels()` works it out once per call: `T.building[id(shape)]` → its key (its first room id, sorted),
`T.blevel[key]`, `T.room_level[rid]`, `T.wall_level[wid]` (a wall of no room: 0), `T.node_level`, `T.level_at(x, y)`.

**Every part is built relative to its floor, then lifted** in ONE place (`_lifted` / `_lift_one` in `_plan`): walls,
flashings, openings at their wall's level, a corner at its walls', `floor` / `roof` / `trim` / `columns <rid>` /
`lamps` / `steel` at their room's; the single columns, markings and mezzanines face by face at the level under each
face's middle. UVs are not changed (a look stands on its floor). Level 0 everywhere = exactly the old build (no wrap).

| Call | Gives (with the level) |
| --- | --- |
| `opening_spec(ws, oid)["level"]` | the floor level of the opening's wall – **0630b: a door's root stands at z = level** (`maker_doors.py`, one line) |
| `lamp_points(ws, rid)` | (x, y, z) with z + level |
| `column_points(ws, rid)` | (x, y, **z of the top**) = height + level (level 0: the height, as before) |
| `room_frames(ws)[rid].level` / `room_frame` | the level every z of that frame stands on – **0630b: 0623's runway adds it** |
| `room_level(ws, rid)` | a room's built level |
| `changes(ws, level=rid)` | every part of rid's BUILDING (all its rooms, walls, openings, aprons, steel, mezzanines, single columns, markings) – call it after `set_level` |
| `changes(ws, yard=yid)` | `{"yard <yid>"}` |
| `changes(…)` of an opening / wall / corner / room | now also `apron <opening id>` of every door whose frame or wall it names |

## 3. Parts

| Name | What | Kinds / choice |
| --- | --- | --- |
| `apron <opening id>` | a slab in front of each door to the outside (door, double, roller, sectional, gate; sill ≤ 5 cm; one side in no roofed room – a walled yard counts as outside). Width = door + `APRON[kind][0]` each side, depth `APRON[kind][1]` (roller / sectional 6 m, gate 4, double 2, door 1.5); top `APRON_TOP` 2 cm under the floor at the wall, falling 2 % (`APRON_FALL`), 15 cm thick | top `floor`, edges `slab`, choice `concrete` |
| `yard <yard id>` | concrete / asphalt yard: a slab on its plane, `YARD_THICK` 12 cm, going round any building standing wholly inside it; gravel = no part (paint) | `floor` + `slab`, choice = the surface (**`asphalt` has no look yet – 0630b F1**) |

Both are at their own heights (`workshop_site.ABSOLUTE`): never lifted again. Detail Simple and Full alike.

## 4. `core/workshop_site.py`

| Call | Gives |
| --- | --- |
| `buildings(ws)` / `building_of(ws, rid)` | `Building(id, name, rooms, walls, polys, level, levels, wall_half, doors, area)`; `.stamp_id` = `"bld <id>"`, `.middle` |
| `Building.doors` | `Door(id, kind, centre (outer face), out (unit, away), width, wall_half)` |
| `aprons(b)` | `Apron(door, origin, out, half_w, depth, z0, z1)`; `.corners()`, `.local(X, Y)`, **`.far` = (x, y, z) the middle of its far edge** |
| `set_level(ws, b, level)` | every room of b (refused in words: not a number, beyond ±1000 m) |
| `fit_level(t, b, own=b.stamp_id)` → `Fit(level, cut, fill, deepest, words)` | cut ≈ fill under the building + its margin; `words` e.g. "Floor at 1.07 m: 33 m³ dug away, 33 m³ filled in."; deeper than `DEEP` 6 m adds "… a retaining wall would be needed." – never refused. **Pass `own`** (R4) |
| `fit_yard(t, poly, grade=0.025, at=None, own=None, ws=None)` → `(c, gx, gy)` | least squares, slope cut back to the grade; through `at`, or with `ws` through `meets(ws, poly)` = the nearest apron's far edge within 0.5 m (else the wall's outer ground) |
| `add_yard(ws, points, surface, plane)` → id, `yard`, `set_yard` (all or nothing), `remove_yard` | |
| `add_building(ws, kind, at, turn, level, name)` → room ids | `RECIPES` shed 4×3 · store 12×8 · hall 30×20 · office 16×10 (invented), no lamps (F8), the roof steel a new room gets (0624 Q2) |
| `move_building(ws, b, dx, dy, turn)` | its corners about its middle, and the single columns, mezzanines, markings standing in it |
| `remove_building(ws, b)` | its walls, rooms, openings, corners no other wall uses, and what stands in it |
| `site_stamps(ws, step)` / `sync(t, ws)` | the stamps the workshop wants / add, move, remove only those that differ → `{"added", "moved", "removed"}` |
| `BuildingStamp` ("building", order 80) | flat at level − `STEP_DOWN` (0.15 m) over the outlines + half the wall + `max(MARGIN 1 m, 2 × t.step)` (R1), blending over 4 m; under each apron its plane − 1 cm; a 0.6 m gravel strip (slot 1); `keep` 0 on it + 1 m and on aprons + 0.3 m |
| `YardStamp` ("yard", order 70) | its plane (− 1 cm under a slab), blending over 3 m; painted with its surface's slot (concrete 4, asphalt 3, gravel 1); `keep` 0 on it + 0.3 m |

**Stamp order:** road 30 (0629) < yard 70 < building 80 < the machine's pad 90.

## 5. For the other tasks

- **0630b:** call `sync(maker_terrain.current(scene), ws)` + `maker_terrain.update` from `maker_workshop.AFTER`; a
  level change = `set_level` + `rebuild(changes(level=rid))`; the machine's building stays at 0 (greyed field,
  `set_level` refused there by the Blender side); `opening_spec["level"]` in `maker_doors.py`; `RoomFrame.level` for
  0623's runway and cranes; an `asphalt` look (F1).
- **0629 roads (F4):** a road to a door starts at `aprons(b)[i].far` (x, y, z = `z1`), direction `Apron.out`. A road
  drawn through a building is flattened by the building's stamp (80 > 30): say it in 0629's own checks.
- **0628 plants (F5):** nothing to do – `t.keep` already multiplies the building's and yard's `keep`.
- **0634 / 0635 A2 / 0636 (F6, F7):** "put this workshop on my terrain" = `fit_level` per building + `sync` + a road
  from an apron. Thousands of map buildings must NOT become workshop parts (F6): a merged "mass" path of their own.

## Changes after the first version

(none yet)
