# Prep 0630 – Surroundings O4: buildings outdoors – DESIGN

**Prep session**, 14 Dec 2026, Claude Code on the web. Prototype on branch `prep/0630-buildings-outdoors` (never merged,
no `[full run]`, no version). On `main`: only this folder and the P0630 row (`[skip ci]`).
**Read:** TASKS.md row P0630 / 0630, study 0571 (picks 10 Dec 22:22: O4 = yes, "buildings = the workshop's shell"),
0311 M4, `tasks/0627/TERRAIN-API.md`, `tasks/0618/WORKSHOP-API.md`, `tasks/0620_prep/DESIGN.md` (§7 contract, Q3),
`tasks/0628_prep/DESIGN.md` (contract for 0629–0633), studies 0635 (§5 "on terrain", A1 / A2) and 0636 (buildings from
map data), the code on `main`: `core/terrain.py`, `core/workshop.py`, `blender/maker_terrain.py`,
`blender/maker_workshop.py`, `blender/ui_maker_outdoor.py`.

## 0. In short

- **A building outdoors is a part of the ONE workshop.** The workshop dict can already hold several separate groups
  of walls; each connected group (rooms that share a wall, a room standing in another) is a **building**. A hall, an
  office block and a store across the yard are drawn, edited, rebuilt in place, saved and copied (0625) exactly as
  today – no list of workshops, no second collection, and 0621's looks, 0622's doors and 0623's cranes work on every
  building with nothing new (Q1).
- **New:** a building has a **floor level** (a room setting, the same for every room of a building; the machine's
  building stays at 0), a **"building" stamp** on the terrain (flat ground 0.15 m under the floor round the walls,
  blending into the hills, a gravel strip along the walls, no plants), an **apron** in front of every door to the
  outside (a concrete slab, 6 m deep for a lorry door, falling 2 % away), and **yards** (an outline, concrete / asphalt
  / gravel, on a plane that follows the ground within 2.5 %).
- **"Fit to the ground"** puts a building's floor where cut ≈ fill (measured: office 33 m³ / 33 m³, store 28 / 28 m³
  on ±4 m hills); a cut or fill deeper than 6 m is said in a sentence, never refused.
- **Cheap:** a building's level or place changed = 0.11 s on the web machine (the workshop's own rebuild ~0.09 s, the
  outdoor part 0.02 s, 2–4 terrain tiles rewritten); the first build of three buildings + yard 1.2 s (most of it the
  looks' materials, made once).
- **Prototype:** `core/workshop_site.py` + 10 tests green, `blender/maker_site.py` (an `AFTER` hook), a scene script and
  a first picture `img/site_proto.jpg` (1280 × 720, 32 samples, 15 s on 4 cores).
- **Pieces:** 0630a core (API, no version) → 0630b in Blender + the Outdoor step "Buildings" (draft brief).
- **7 questions** for the owner (§8), **8 findings** (§7) – F1: an asphalt yard has no look yet (renders white).

## 1. What the owner sees

Outdoor tab, step **5 Buildings** (replaces the greyed "Buildings" line of 0627b's `LATER`; after Plants / Roads /
Water steps where those are merged – its number follows the steps there):

- A list of the buildings (name of its biggest room, size, floor level), the picked one's settings under it:
  **Floor level** (a length field) with **Fit to the ground** beside it (and its line: "Floor at 1.07 m: 33 m³ dug away,
  33 m³ filled in."), **Move** / **Turn** (drag on the terrain, typed angle), **Edit in the Workshop tab** (opens the
  tab with its biggest room picked), **Remove**.
- **Add building ▾** Shed · Store · Hall · Office (invented sizes, `RECIPES`) then a click on the terrain: it stands
  there, fitted to the ground. Simple page: Add building + the list only.
- **Yards:** **Draw yard** (click corners on the terrain, Enter closes; snaps to the buildings' corners and aprons),
  surface Concrete / Asphalt / Gravel, **Fit to the ground** (the plane; "meets the floor of <building>" when it
  touches one), Remove.
- The machine's building (the one round the machine's roots) shows its level greyed: "0 m – the machine stands here".
- Problems on the step's always-drawn state row (CLAUDE.md 6 "the panel stays still"): "Store: its rooms stand at
  different levels …", "Office: the ground is cut up to 6.8 m deep – a retaining wall would be needed".

The Workshop tab is unchanged; it simply shows every building (its view frames them all). A building drawn there
(walls from a layer, by hand) is a building outdoors at once.

## 2. Files

| File | New / shared | Piece | What |
| --- | --- | --- | --- |
| `fresing_render/core/workshop.py` | **shared (0618's core)** | 0630a | `Room.level` (num, default 0.0, `_SETTINGS`), every part, `opening_spec`, `lamp_points`, `column_points` at the level (§3.2); parts `apron <opening id>` and `yard <id>`; `Workshop.yards`; `changes(yard=…)`; `check` code `levels` |
| `fresing_render/core/workshop_site.py` | new | 0630a | buildings, doors to the outside, aprons, the stamps, fit, yards, recipes, move (prototype: take it, minus what moves into `workshop.py`) |
| `tests/test_workshop_site.py` (+ the independent tester's file) | new | 0630a | from `tests/test_workshop_site_proto.py` (10) |
| `tasks/0630/SITE-API.md` | new | 0630a | hand-over note for 0630b, 0629 (road to the door), 0634 (saved areas), 0635 A2, 0636 R3 |
| `fresing_render/blender/maker_site.py` | new | 0630b | the `AFTER` hook: stamps → terrain → dirty tiles; level at load; the machine's building |
| `fresing_render/blender/ops_maker_site.py` | new | 0630b | Add building (click), Move / Turn (modal drag on the terrain ray `t.ray`), Fit, Draw yard (modal, 0565 rule: an undo step per click), Remove |
| `fresing_render/blender/ui_maker_outdoor.py` | 0627b's, shared | 0630b | the step "Buildings"; `LATER` loses its "Buildings" line |
| `fresing_render/blender/maker_terrain.py` | 0627b's, shared | 0630b | one line: import `core.workshop_site` at the top (its stamp kinds must be known before `from_store` – TERRAIN-API §6); `make` / `fit_pad` call `maker_site.sync(scene)` once the terrain stands |
| `fresing_render/blender/maker_workshop.py` | 0620's, shared | 0630b | nothing new in the build (aprons / yards are core parts); `place_machine` keeps the machine's building at level 0 |
| `core/workshop_looks.py` | 0621's | 0630b | a floor look `asphalt` (F1) – or the terrain's `ground:asphalt` node group on a slab (Q5) |
| `props.py`, `core/functions/scene.py`, `core/places.py`, `tour_sets/maker*.py`, `pccheck/lines/scene.py` (+ `heavy.py`), `docs/guide/…/outdoor*.md`, `docs/SEARCH-WORDS.md`, `tests/data/compat/fields.json` (only if a Blender field is added – the level lives in the JSON text), CHANGELOG, versions | the usual | 0630b | |

## 3. Interfaces

### 3.1 The data (all inside the workshop's ONE JSON text – no new saved Blender field)

```
rooms[i].level   float, metres, the floor's top (default 0.0). Every room of one building the same (check "levels").
yards            [{"id": "y1", "points": [[x, y], …] (ccw), "surface": "concrete" | "asphalt" | "gravel",
                   "plane": [c, gx, gy]}]       z = c + gx·x + gy·y is the yard's top
```

Workshop `FORMAT` stays 1: both are additions; an older app keeps them in `more` and writes them out again
(0618 §1) – it draws the building at 0 and no yard. The terrain's store gets two new stamp kinds `"building"` and
`"yard"`; an older app refuses such a store in words (TERRAIN-API §6) – the project still opens, without the terrain.
That is the rule today for any new stamp kind; say it in the release note.

### 3.2 Levels in the core (why not an object offset)

The prototype lifts each workshop object to its building's level (`maker_site.after`, `part_levels`). That works for
the shell and the aprons but **not for what other tasks place from the core's numbers**: 0622's door models
(`opening_spec` centre and hinges), 0623's runway (`column_points`), the lamps' light instancer (`lamp_points`) – all
would stand at 0 under a raised building. So the build puts the level into `core/workshop.py`: `_Topo` keeps
`level[room id]` (per building), every `_build_*` adds it to z (one place: `Part.lift(dz)` called at the end of each
part's builder in `_plan`), `opening_spec` returns `centre` + a new `"level"` key (0622a's `maker_doors` adds it to its
root's place – one line there, named in the brief), `lamp_points` / `column_points` z + level. The single columns
(`columns` part) take the level of the room each stands in. The machine's building is the only one fixed at 0.

### 3.3 `core/workshop_site.py` (the prototype's names)

| Call | Gives |
| --- | --- |
| `buildings(ws)` | `[Building(id, name, rooms, walls, polys, level, levels, wall_half, doors, area)]` – `id` = its first room id (sorted); `polys` = the outlines of its rooms that stand in no other |
| `Building.doors` | `[Door(id, kind, centre (outer face), out (unit, away), width, wall_half)]` – openings (not windows, sill ≤ 5 cm) whose one side is in no roofed room (a door into a walled yard counts as outside) |
| `aprons(b)` | `[Apron(door, origin, out, half_w, depth, z0, z1)]` from `APRON` (roller / sectional +1 m each side × 6 m, gate +0.5 × 4, double +0.5 × 2, door +0.4 × 1.5); top 2 cm under the floor, falling 2 % |
| `fit_level(t, b, own=)` → `Fit(level, cut, fill, deepest, words)` | cut ≈ fill under the building + 1 m; `own` = its own stamp's id, left out of the ground read |
| `fit_yard(t, poly, grade=0.025, at=None, own=)` → `(c, gx, gy)` | least-squares plane, slope cut back to the grade, through `at` = (x, y, z) when it meets a building |
| `BuildingStamp` (`"building"`, order 80) / `YardStamp` (`"yard"`, order 70) | TERRAIN-API §4 stamps: exact `shape` at any points (`height_fine` too), `paint` (gravel strip slot 1; a yard its surface's slot), `keep` 0 on them + 1 m |
| `site_stamps(ws)` / `sync(t, ws)` | the stamps the workshop wants / add, move, remove only those that differ (`{"added", "moved", "removed"}`) |
| `add_building(ws, kind, at, turn, level)`, `move_building(ws, b, dx, dy, turn)`, `set_level`, `add_yard` | the edits the Outdoor step calls (the Blender side wraps them in `maker_workshop.rebuild` with `changes`) |
| `problems(ws)` | moves into `workshop.check` as code `levels` (0630a) |

**Stamp order on the terrain:** road 30 (0629) < yard 70 < building 80 < machine's pad 90 – a yard runs up to a
building's walls and the building's flat ground wins; the machine always stands level.

### 3.4 Blender (`maker_site.py`)

`after(scene, ws, names)` in `maker_workshop.AFTER`: `workshop_site.sync(maker_terrain.current(scene), ws)` then
`maker_terrain.update(scene)`. Nothing else once levels, aprons and yards are core parts. Also: when a terrain is
made after the workshop (`maker_terrain.make`), and at Fit the pad, sync once. The machine's building = the building
whose outline holds the middle of `maker_workshop.machine_roots` (cheap: roots' places only); its level field is
greyed at 0 and `set_level` refuses it in words.

## 4. Pieces (study 0585: an API piece first, one owner per file)

| Piece | Model · effort | Needs | Owns |
| --- | --- | --- | --- |
| **0630a – site core** (API piece, no version, like 0627a / 0628a): levels + aprons + yards in `core/workshop.py`, `core/workshop_site.py`, tests, an independent tester, `tasks/0630/SITE-API.md` | Opus · Medium | 0627a, 0618 (merged) | `core/workshop.py` (the lane's core – no other running task in it: check TASKS.md; 0624 is in prep), `core/workshop_site.py`, its tests |
| **0630b – buildings in the Outdoor tab**: `maker_site.py`, `ops_maker_site.py`, the step, the stamp import in `maker_terrain.py`, the `opening_spec` level line in `maker_doors.py`, the asphalt look, tour stop, PC check (Full + Heavy), guide, function entry, pictures for the owner's OK | Opus · Medium (guide text Sonnet) | 0630a, 0627b, 0620, 0621 merged | the Blender files above |

Two pieces are enough for Medium; one worker may do both in one task (a then b in one branch, one version) if the
lane is quiet – the lead decides.

## 5. Measured (web machine, 4 cores, no graphics card; `numbers.json`, `proto_scene.py`)

| What | Time |
| --- | --- |
| Terrain 160 × 160 m at 0.5 m (148,225 points) made + hills | 0.22 s |
| Workshop: hall 26 × 20 m (level 0) + office 16 × 10 m (fitted 1.07 m) + store 12 × 8 m turned 25° (fitted 0.51 m) + asphalt yard 38 × 15 m, Detail Full, first build | 1.20 s (50 objects; the outdoor hook 0.036 s: 4 stamps, 8 tiles) |
| Store's level +0.5 m (its parts + its stamp moved, 2 tiles) | 0.11 s (hook 0.020 s) |
| Store moved 6 m and turned 10° (4 tiles) | 0.11 s (hook 0.015 s) |
| `sync` + three fits on a 140 m terrain (pure Python, test) | < 0.3 s |
| Picture 1280 × 720, Cycles 32 samples, processor | 15 s |

Not measured: a Heavy model (25k objects) with buildings outdoors – the 0620 prep measured the workshop's rebuild there
(0.25–0.29 s a corner move); the outdoor hook adds only stamps and tiles (no object counts), expected +0.02–0.05 s.
The Heavy line in 0630b measures it.

## 6. Risks

- **R1 the ground under a building at 0.5 m points.** The flat ground reaches 1 m past the walls before it blends, so
  no grid cell between a flat and a blended point lies under a wall; tested: under and round every building the ground
  is within 2 cm of the level − 0.15 m, and never above an apron's top (`test_fit_level…`, `test_aprons…`). With
  `step` = 2 m (a coarse terrain) the margin must be ≥ 2 × step: `building_stamp` takes `max(MARGIN, 2 * t.step)` in
  the build.
- **R2 levels in the core** touch every builder of `workshop.py` (3,228 lines): the guard is 0620's "rebuild = fresh
  build" test plus one new: every part of a building at level L = the same part at 0 lifted by L, vertex for vertex.
- **R3 stamp kinds must be known before a store is read** – `maker_terrain` imports `core.workshop_site`, else every
  project with a building on its terrain loses the terrain ("a 'building' this version does not know").
- **R4 Fit chasing itself:** the ground read for a fit leaves the building's own stamp out (`own=`), or a second Fit
  would read its own flat ground. Tested (`test_a_second_fit_gives_the_same_level`): with `own` the second fit gives
  the same level to 1 mm; without it the office drifted 1.396 → 1.407 m (its aprons were read).
- **R5 undo:** a level / move is one `maker_workshop.rebuild` (the JSON text + meshes in one undo step) followed by
  the terrain's tile writes – both in the same step only if the terrain's undo reads the tiles back (0627b: it does,
  from the tiles' attributes). A real-app test: move a building, Ctrl+Z, the walls and the ground back together.

## 7. Findings

- **F1 An asphalt yard has no look:** 0621's floor choices are concrete and epoxy; the prototype's asphalt yard
  rendered white (`img/site_proto.jpg`). 0630b adds a floor look `asphalt` (code look, a twin for the pack later) or
  uses the terrain's `ground:asphalt` on the slab (Q5).
- **F2** Aprons and yards as **core parts** (not the prototype's hook-made objects with their own tag): one rebuild
  engine, 0621's looks, 0625's presets and `changes()` all just work. (The prototype had to tag them apart, or
  `maker_workshop.build` would take them away as gone parts.)
- **F3** The machine's pad (0627b, order 90) and the hall's building stamp both stand under the machine: no conflict
  (both flat; the pad wins under the machine). Keep the pad: a machine outdoors with no building still needs it.
- **F4 For 0629 roads:** "a road to the door" starts at an apron's far edge: `aprons(b)[i]` origin + out × depth,
  height `z1`. Roads at order 30 are flattened under a building by its stamp (80): a road drawn through a hall is said
  by 0629's checks, not here.
- **F5 For 0628 plants:** `keep` is 0 on a building + 1 m, on aprons + 0.3 m and yards + 0.3 m – the 0628 contract (1).
- **F6 For 0636 (real places):** thousands of map buildings must NOT become workshop parts (17,000 buildings × ~6
  objects); they need a merged-mesh "mass" path, with "Make it a workshop" turning one into a real building – a task
  of its own after 0636's picks.
- **F7 For 0635 A2:** "put this workshop on my terrain" = `fit_level` + `sync` + a road from an apron (F4) – it comes
  almost for free once 0630 and 0629 stand.
- **F8** An outdoor building gets **no lamps** (`add_building`: `lamps = "none"`) – lamps inside a building nobody
  enters cost render time; the user switches them on in the Workshop tab.

## 8. Questions for the owner (★ = the draft brief's default)

- **Q1 Several buildings:** ★ *all in the one workshop* (each group of walls is a building; the Workshop tab edits them
  all; one preset carries them all) · one workshop per building (each its own list entry, own presets – more work, the
  doors / cranes / looks need a list).
- **Q2 A new building's floor:** ★ *fitted to the ground when placed* (cut ≈ fill), the number editable · always at the
  machine's floor (0 m – deep cuts on a hill).
- **Q3 Aprons:** ★ *automatic in front of every door to the outside* (lorry doors 6 m deep) · only where the user adds
  one · none.
- **Q4 A gravel strip along the walls** (0.6 m, as on real halls): ★ *yes* · no (grass up to the plinth).
- **Q5 The asphalt and concrete of yards:** ★ *the same looks as the terrain's ground kinds* (a yard matches a painted
  road) · the workshop's floor looks (a yard matches the hall's floor).
- **Q6 A deep cut or fill:** ★ *said in one sentence, never refused* (owner's rule) · and a retaining wall drawn there
  (later task).
- **Q7 Detail of outdoor buildings:** ★ *the workshop's one Detail for all* (Full) · far buildings Shell by themselves.

## 9. The prototype (branch `prep/0630-buildings-outdoors`)

| File | Take for the build |
| --- | --- |
| `fresing_render/core/workshop_site.py` | yes – rename nothing; move levels / aprons / yards parts into `workshop.py` (§3.2, F2); `problems` → `check` |
| `tests/test_workshop_site_proto.py` (10, pure Python) | yes – rename, keep every check, add R2 / R4 tests |
| `fresing_render/blender/maker_site.py` | the sync part only (the level lift and the own-tag objects go – §3.2, F2) |
| `tasks/0630_prep/proto_scene.py` (on `main` too) | the scene of the tour stop / PC check / guide picture |

Not in the prototype: the operators, the step, the real-app test, levels inside the core, the asphalt look.
