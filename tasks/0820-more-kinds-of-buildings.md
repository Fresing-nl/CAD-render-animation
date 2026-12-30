# 0820 – More kinds of halls, and many of them on one site without slowing down (0820a – 0820d)

**Started by:** lead, 22 Dec 2026 (owner, on 0624d's pictures: "More types for additional variability? and is it well optimized?")
**Order:** 0624d merged → **0820a** ∥ **0820b** → **0820c** → **0820d**. One owner per file.

## Goal

Ten halls on an estate look like ten different halls, inside and outside, and a site full of them still turns and renders quickly. The same buildings later stand on the outlines of a real map (study 0636).

## Today

- **Roofs:** flat, pitched, mono-pitch, saw-tooth, none. **Roof steel:** none, rafters, one kind of truss. **Mezzanine:** one kind, straight stairs. **Columns:** along the walls or in a grid. **Doors:** five kinds.
- **Looks** (`core/workshop_looks.py`): sandwich panel, trapezoidal and corrugated sheet, brick, concrete panels, block, boards; three ages. A new hall always starts with the same white panel and white lining, and that is why 0624d's pictures look alike.
- **Is it well optimized? For one hall, yes** (4-core test machine): the example's roof, steel, mezzanine and markings are about 3,000 triangles; a change of the mezzanine takes 0.008 s, and 0.17 s in a project of 25,000 objects.
- **Not known:** many halls on one site; how much of the render time inside a hall comes from the hall itself (0624d: about 6.5 minutes for one 1600 x 900 picture without a graphics card, 1.5 minutes outside); any time on a graphics card.

## Rules for every part

1. Invented, never a copy of a maker's system. Sizes and shapes from how such halls are really built, with sources.
2. An older workshop builds exactly as before (parts, triangles, places).
3. New choices are lists, not new sliders; the Simple page gets at most one row more.
4. Every new shape costs about what its neighbour costs today. Give triangles and build time per kind.

---

# 0820a – New shapes: roofs, steel, stairs, fronts (no button)

**Who:** worker · **Model:** Opus · effort High · **Status:** done (branch `claude/clever-faraday-i5pshy`, merge train) · **Area:** `core/workshop.py`, `core/workshop_steel.py`, `core/workshop_mezz.py`, tests

1. **Roofs:** round (barrel), hipped, a raised strip with windows along the ridge, butterfly, pitched with two different slopes; several spans side by side with valley gutters.
2. **Roof steel:** three more trusses (N, W and curved), beams with holes, timber arches, concrete beams. 0623's cranes still find the room under it (`workshop_steel.ceiling`).
3. **Mezzanine:** stairs with a quarter turn, a spiral stair, a cage ladder; grating or concrete deck; walkways along a wall; glass or mesh railing.
4. **Outside:** canopy over a door, loading dock with leveller, band of windows, glass front, outside stairs, a low annex, gutters and downpipes per roof.
5. Walls, doors, roof lights, lamps, cranes and buildings on terrain (0630) work with every new roof. A refusal is a sentence.

**Done when:** [ ] each kind closed (no slit of light), 300 random halls without an error or a hole · [ ] an independent subagent tried extreme sizes and turned rooms · [ ] a picture per kind, inside and outside, owner's OK · [ ] costs in a table · [ ] the usual end, no version

# 0820b – New looks, and sets that belong together

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (branch `claude/optimistic-hawking-172ocz`, merge train) · **Area:** `core/workshop_looks.py`, `blender/maker_looks*.py`, tests

1. **More surfaces:** standing-seam and tiled roofs, green roof, solar panels, perforated and coloured panels, plaster, old painted brick, timber cladding, exposed concrete; floors: worn, stained, patched, tiles, wood blocks; walls inside: bare steel frame with cladding, painted lower half, whitewashed brick.
2. **Sets:** old brick works, 1970s concrete, modern logistics hall, shipyard hall, farm shed, clean assembly hall, timber hall. One click sets walls, roof, floor, steel colour, lamps, doors and age together.
3. **Shuffle:** another colour, age and front within the set, from a number, so the same hall comes back every time.
4. Cost per look at most 1.3 x the plain panel (0621's limit).

**Done when:** [x] a picture per set, inside and outside, owner's OK · [x] costs in a table · [x] the usual end

# 0820c – Many buildings: measure, then make it quick

**Who:** worker · **Model:** Opus · effort High (performance work) · **Status:** open – can start (0820a, 0820b merged) · **Area:** `blender/maker_workshop.py`, `blender/maker_site.py`, new `core/workshop_far.py`

1. **Measure first**, before anything is changed: 1, 20 and 200 buildings (a real estate of 1 km² had 178, study 0636) on a terrain with the Heavy machine: build, one change, turning the view, memory, project size, one render. Then the inside of one hall: what do lamps, glass, roof steel, looks and light bounces each cost?
2. **Repair the largest costs**, in that order. Likely ones, to prove or drop: a light outside version for buildings nobody stands in; shared looks and shared doors and windows; roof steel and lamps left out where no camera can see in; closed halls without light inside; only the building that changed is made again.
3. **Lights inside:** compare lamps as today with light panels and with Cycles' own light choice. Same brightness, less noise.
4. A Heavy line for the owner's PC, as nothing here is measured on a graphics card.

**Done when:** [ ] the table before and after, machine named · [ ] **aims:** 200 buildings turn at most 1.2 x slower than the machine alone; one change under 0.2 s; an inside picture at least 1.5 x faster with the same brightness, or a sentence why not · [ ] pictures before beside after: no difference to see at the switch · [ ] the usual end

# 0820d – In the app: kinds, sets, Shuffle

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – waits: 0820a – c · **Area:** `ui_maker_workshop.py`, `ui_maker_mezz.py`, `maker_simple.py`, the building list in `ops_maker_site.py`, functions, tour, PC check, guide

The new kinds in the lists that exist, a **Set** list with small pictures and **Shuffle** on both pages, and in the Outdoor tab "Add building" with the sets. Tour stops, PC-check lines, guide with pictures.

---

## Design – 0820a (what 0820b – d can call)

Everything is a **choice in the workshop's settings**; a missing one means "as before". No button yet (0820d).

| What | Setting | Values |
| --- | --- | --- |
| Roof | `Room.roof` | + `barrel`, `hipped`, `monitor` (windows along the ridge), `butterfly`, `uneven` (two slopes) |
| Where the ridge of `uneven` lies | `Room.ridge_at` (+ `saw_flip`) | `third`, `quarter` |
| Roofs side by side | `Room.spans` | 1 – 12, for pitched, barrel, hipped, monitor, uneven (`workshop_roofs.SPANNED`) |
| Gutters and downpipes | `Room.gutters` | `standard`, `none`, `round`, `hoppers` |
| Beams under the roof | `Room.steel` | + `truss_n`, `truss_w`, `truss_curved`, `cellular`, `timber`, `concrete` |
| Mezzanine | `deck_kind` · `rail_kind` · `support` | `plate` `grating` `concrete` · `tubes` `glass` `mesh` · `columns` `wall` |
| Its stair | `kind` · `side` | `straight` `quarter` `spiral` `ladder` · `left` `right` |
| Outside a door (`Opening.more`) | `canopy` · `dock` · `steps` | `none` `flat` `glass` · `none` `ramp` `yard` · `none` `front` `left` `right` |
| A window (`Opening.more`) | `style` | `window`, `band`, `front` |

- **Files:** `core/workshop_roofs.py` (the roof's cross-section `Profile`, its faces, gutters), `workshop_steel.py`,
  `workshop_mezz.py`, `core/workshop_outside.py` (parts `canopy` / `dock` / `steps <opening id>`), hooks in
  `workshop.py` (`ADDONS`, `changes`) and `workshop_site.py` (a dock lowers the ground before it).
- **Helpers for 0820d's buttons:** `workshop_mezz.walkway(ws, room, side, stair=)`, `workshop_outside.along(ws, wall,
  "band" | "front")`, `workshop_outside.add_annex(ws, wall, depth, height)`.
- **New surface kinds:** `timber` (0820b's look `glulam`), `concrete` (`precast`), `rubber`, in `workshop_looks.py`.
- **Height under the roof:** `workshop_steel.ceiling(ws, room, x, y)` and `lowest(...)` answer for every new kind; cranes and lamps
  read them.
- To take a canopy, dock or steps away, store `"none"` (do not drop the key): the change then also names the gutters.
- A dock's sunk ramp shows only where the building stands on a terrain (the ground is lowered by the building's stamp).

## Report – 0820a

**Built** (settings only, no button – 0820d; the list is under "Design – 0820a"): five roofs, several spans side by side
with valley gutters, gutters and downpipes in four kinds, six kinds of roof beams, three stairs, decks, railings and
walkways on brackets, canopies, loading docks (ramp or lowered yard, leveller, bumpers, shelter), outside steps, bands of
windows, glass fronts, a low annex. New: `core/workshop_roofs.py`, `core/workshop_outside.py`. Pictures:
`tasks/0820a/1_roofs.jpg` … `4_outside.jpg`, made by `tasks/0820a/pictures.py`. **The owner's OK:
23 Dec 2026 ("Shapes are OK, and close the saw-tooth gap everywhere").**

**Checked** (4-core web machine)
- Older workshops: 107 workshops and 288 mezzanine cases gave the same parts, points, sentences and terrain stamps as
  `main`'s code, bit for bit; the tester compared 150 more. After that **one change on purpose**, the saw-tooth roof's edge
  (below): of the 107, the 22 with a saw-tooth roof differ, in their roof parts only; the 216 mezzanine cases under other
  roofs are still the same.
- Closed: 52 variants and 300 random halls without an error, a bad face or a slit of light; the tester about 2,500 more, from
  2 x 2 m to 200 x 80 m, turned, L / T / U, curved, a room in a room.
- Wrong values in saved data: a sentence, never a crash (21 bad values on every new setting, 360 damaged files).
- Tests: `tests/test_workshop_0820.py` and `tests/test_workshop_0820_independent.py`.

**Costs** (40 x 20 m hall, full detail; build time of the part alone in ms on the yardstick of `tests/steady.py`)

| Kind | Triangles | ms | | Kind | Triangles | ms |
| --- | --- | --- | --- | --- | --- | --- |
| *Roof pitched (today)* | 336 | 1.5 | | *Beams rafters (today)* | 360 | 2.3 |
| *Roof saw-tooth (today)* | 80 | 0.7 | | *Beams trusses (today)* | 1,672 | 3.5 |
| Round | 404 | 1.4 | | N truss | 1,480 | 3.7 |
| Hipped | 652 | 2.0 | | W truss | 1,544 | 3.7 |
| Windows along the ridge | 756 | 1.6 | | Curved truss | 2,216 | 7.6 |
| Butterfly | 224 | 1.0 | | Beams with holes | 2,152 | 5.3 |
| Two slopes | 336 | 1.3 | | Timber arches | 1,000 | 4.9 |
| Pitched, 3 spans | 784 | 2.2 | | Concrete beams | 312 | 2.6 |
| *Mezzanine, straight stair (today)* | 912 | 1.2 | | Deck of grating | 1,718 | 2.7 |
| Quarter turn | 1,174 | 1.5 | | Deck of concrete | 880 | 1.3 |
| Spiral stair | 1,386 | 1.7 | | Glass railing | 852 | 1.3 |
| Cage ladder | 1,148 | 1.4 | | Mesh railing | 2,778 | 3.7 |
| Two docks on one ramp | 536 | 1.7 | | Canopy | 72 | 0.8 |

Dearest beside its neighbour: the mesh railing (3 x the tubes), then the hipped roof and the roof with windows (about 2 x).

**The closer look** (the owner, 23 Dec: "take a closer look and see if you can make more improvements"): 25 close-ups with
coloured steel showed what the small sheets had hidden. Put right: the open side of the spiral stair's landing; a black post
at a quarter stair's turn; columns running up through timber and concrete beams (the beams lie on them now, concrete beams on
concrete columns); open bar ends at the truss joints; a valley gutter that lay on the roof as a closed bar; a glass canopy
without an edge. Added: knee rails and posts on the new stairs, a frame under their landings, a denser ladder cage joined to the
deck's railing, a dock's yellow stripes and wheel guides; a glass front keeps clear of a canopy.

**The saw-tooth roof of task 0624** (the owner's yes, 23 Dec): its edge board ran straight where the roof bends to its level
overhang and left a black wedge at the gable ends. Closed on every saw-tooth roof. A project saved before keeps its drawn roof
until something makes that roof again (nothing is rebuilt when a project opens).

**Sources:** in the docstrings of `workshop_roofs.py`, `workshop_steel.py`, `workshop_mezz.py`, `workshop_outside.py`. This
session's network opened none of the pages: the sizes are read from search summaries. Not found, so chosen by us: the size of a
raised ridge and of valley gutters, the butterfly's slopes, the ladder's rung spacing, the spiral's post, the 3 m depth of a
goods door's canopy.

**Subagents:** one looked up the sources; one that did not write the code tried to break it (rule for new geometry). It found 20
faults, mostly things outside standing in each other. All the high and medium ones are put right, with its tests; one test
(a building turned half round) was rewritten to turn the building as the app does.

**GitHub runs:** lane runs while building; full run 51186385247 red three times, only in `crashstart` (0832's); with
`main` merged in, 51279738322 green – the merge had put two looks called "glulam" side by side (0820b's and this task's), found by
a test before the push and settled; one more `[full run]` for the closer look, stopped by the next push; the last one, with the
saw-tooth edge, 51315236646 green: first red only in the real-app test `tourui`, stopped at its 10 minutes on a machine
about 1.3 x slower from its first step (its job took 9.9 min in the green run before), green when that piece ran again.
`tourui` nearly filled its 10 minutes (task 0867 splits it now).

**Sent back by the merge train** (23 Dec, 14:21; `tests/test_tour_split.py`, three trains): not a fault of the halls.
`tests/test_there_and_back.py` (0852e) loaded the tour set `film_shots` before the tour, so its two stops were registered
twice, and `test_tour_split.py` failed when both ran in one process; this task's new test files changed which files share a
machine. Shown with `main`'s two files alone. Repaired there, with a guard test (`test_no_test_loads_a_set_file_before_the_tour`).
`main` merged in, `TASKS.md` settled; full run 51428210927 green (the first try).

**Left open**
1. Older, not touched (older workshops must stay as they are): rafters and trusses under one pitched roof with a turned ridge
   stick out of the walls (up to tens of metres); a plain mezzanine has two posts in one place at its corners, which show
   black in a picture; truss webs go through a saw-tooth's window at 85 degrees; a building's level change does not name a mezzanine outside its rooms.
2. A downpipe's slanting top piece can cross the corner of a window right under the eaves.
3. A roof with windows along the ridge and a wide overhang shows a 14 cm gap from below the overhang; no light gets in.
4. A dock's sunk ramp shows only on a terrain. A yard drawn over it is refused in words, not cut open.
5. A door with a raised sill stands on its sill only when it has outside steps; without them it is drawn on the floor, as before.
6. `move_building` now turns a ridge set in degrees with the building (it stayed behind before).
7. Looks: timber beams take 0820b's `glulam`; `precast` (concrete beams and columns) and `rubber` (docks) are this task's, in
   `workshop_looks.py`. For 0820d: the lists in `props.py`; store `"none"` to take a canopy, dock or steps away.
8. `tests/test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` fails on this web machine on `main`'s code too.

**Model and effort:** Opus · High was right (new geometry).

## Report – 0820b

**Result:** 23 new looks in the lists that exist, seven sets, Shuffle – as functions and tests; the buttons are 0820d's.
Pictures: yes (22 Dec). Model / effort: Opus · Medium, right (one long session). No subagents (the brief asks for none).

**What there is now**
- **Looks** (`core/workshop_looks.py`; drawn in `blender/maker_looks_more_walls / _roofs / _floors.py`). Walls: smooth panels,
  panels in three shades, perforated, standing seam, larch, plaster, old painted brick, cast concrete. Inside: bare cladding on
  its rails, painted lower half, whitewashed brick, larch, plaster, cast concrete. Roofs: standing seam, tiles (boards under
  them), planted, solar. Floors: worn, stained, patched concrete, tiles, wood blocks. Doors: boards. Laminated timber for a
  frame's choice "glulam" (0820a's timber arches can use it).
- **Two looks bring shapes** (`core/workshop_fittings.py`, an add-on of `workshop.py` like 0624a's): sheeting rails (box
  160 x 60 mm every 1.8 m, broken at doors and windows), solar panels (whole modules 1134 x 1722 mm, clear of edges and roof
  lights, tilted 12° on a flat roof). A roof without room for two modules says so in a sentence.
- **Sets** (`core/workshop_sets.py`): `apply(ws, set, number, rooms)` – in Blender `maker_looks.put_set(scene, set, number,
  rooms)` and `shuffle_set(scene, rooms)`. The front (the outer wall with the largest doors) gets a look of its own. A set
  works on the whole workshop or on one building; that building then has its own age, steel, frame and lamp colour. The Weather
  row takes all buildings back to one age. A room inside a room (an office box) keeps its looks.
- **Shuffle:** 30 – 48 different halls per set; a number gives the same hall on every machine (whole numbers, no random).

**For 0820d:** `workshop_sets.SETS` (id, words, tip), `read(ws, room)` = (set, number), `changed(ws, rooms)` = something was
changed by hand since, `count(set)`. The sets change no shape: `tasks/0820/set_sheet.py` `HALLS` has a hall that suits each.
No function-list entry, tour stop, PC-check line or guide text was made (0820d's, as the brief says).

**An older workshop is the same:** 151 random workshops made only of the old choices (3,638 parts, both details): points, UVs,
kinds and look keys identical before and after (one checksum). The first floors keep their nodes (test).

**Costs** (web machine, 4 cores, no graphics card, Cycles, 480 px, 32 samples, no denoising; plain and looks rendered in turn
after a warm-up, the middle of 4 – single looks: 3; x = looks / plain colours; two equal runs differ by up to 0.1):

| set | outside | inside | triangles | drawn in Python |
| --- | --- | --- | --- | --- |
| Old brick works | 1.11 (4.5 → 5.0 s) | 1.00 (7.7 → 7.7 s) | 3,496 | 7 ms |
| 1970s concrete | 1.28 (3.3 → 4.2 s) | 1.20 (6.8 → 8.2 s) | 2,292 | 4 ms |
| Logistics | 1.15 (3.7 → 4.2 s) | 1.28 (7.5 → 9.6 s) | 5,990 | 11 ms |
| Shipyard | 1.26 (3.2 → 4.0 s) | 1.10 (7.5 → 8.2 s) | 3,504 | 8 ms |
| Farm shed | 1.23 (3.8 → 4.6 s) | 1.13 (7.7 → 8.6 s) | 2,304 | 6 ms |
| Clean assembly | 1.25 (3.7 → 4.6 s) | 1.42 (7.1 → 10.1 s) | 3,814 | 6 ms |
| Timber | 1.26 (3.2 → 4.0 s) | 1.04 (7.5 → 7.9 s) | 2,368 | 7 ms |

| look (on the timber hall, all else standard) | x | | look | x |
| --- | --- | --- | --- | --- |
| wall · today's standard | 1.34 | | lining · plaster | 1.24 |
| wall · cassette | 1.23 | | lining · cast_concrete | 1.14 |
| wall · cassette_mix | 1.21 | | roof · today's standard | 1.26 |
| wall · perforated | 1.21 | | roof · standing_seam | 1.31 |
| wall · standing_seam | 1.22 | | roof · roof_tiles | 1.26 |
| wall · larch | 1.25 | | roof · roof_green | 1.25 |
| wall · plaster | 1.23 | | roof · roof_solar | 1.26 |
| wall · brick_painted | 1.24 | | floor · today's standard | 1.26 |
| wall · cast_concrete | 1.27 | | floor · concrete_worn | 1.23 |
| lining · today's standard | 1.24 | | floor · concrete_stained | 1.23 |
| lining · steel_rails | 1.25 | | floor · concrete_patched | 1.24 |
| lining · half_paint | 1.20 | | floor · floor_tiles | 1.15 |
| lining · brick_white | 1.24 | | floor · wood_blocks | 1.10 |
| lining · larch | 1.15 | | leaf · door_timber | 1.36 |

The new looks cost what today's standard looks cost in the same picture (1.34 wall, 1.24 lining, 1.26 roof, 1.26 floor), most a
little less. **Over the limit:** the clean assembly hall inside, 1.42: no new look, but 0621's epoxy floor in an
all-white hall (with a concrete floor 1.35, with a light grey one 1.53 – so the set has a darker grey). For 0820c, which measures
what the inside of a hall costs.
Shapes: rails +180 triangles, +0.4 ms on a 30 x 18 m hall; solar panels +96 triangles, +0.6 ms there, +468 and +1.8 ms on a flat roof of
48 x 30 m (the hall itself 1,610 / 2,422 triangles, 2.5 / 2.7 ms).

**Tests:** `tests/test_workshop_sets.py` (77), `tests/test_maker_looks_sets.py` (12, in Blender), plus the neighbours of the looks,
workshop, doors and sites (about 1,250 tests) locally. GitHub: one `[full run]`, 51186471655: 169 of 170 jobs green at once; `crashstart` (the restart test of task 0832, not this work) red twice
on slow runners, green at the third try.

**Sources for sizes:** standing seam 25 mm high, trays 430 / 530 / 600 mm
([VMZINC](https://www.vmzinc.com/en-us/standing-seam-on-a-nail-base), [NBS / Elzinc](https://source.thenbs.com/product/standing-seam-roofing-elzinc/gQ5uFoWk44afTH6QUAaSvR/3vTzgzmBJ2Na9uwQGDtibX)); solar module 1722 x 1134 x 30 mm, 6 x 18 half cells
([data sheet](https://cdn.enfsolar.com/z/pp/2023/3/2chz67ir51a6v79djq/GridParity-Datasheet-M108-HC-410Wp-03-2022.pdf)); clay tiles ~200 mm cover, 290 – 360 mm gauge
([Wienerberger](https://www.wienerberger.co.uk/content/dam/wienerberger/united-kingdom/marketing/documents-magazines/product-data-sheets/roof/UK_MKT_DOC_PDS_ROOF_Old_English_Pantile.pdf), [Edilians](https://edilians.eu/media/productattach/t/e/technical-documentation-tile-panne-h2-huguenot.pdf)); side rails 1.8 m apart
([Steel Buildings in Europe, part 8](https://infosteel.be/images/Steel-Buildings-in-Europe/SSB08/41)). No source found for the wood blocks (80 x 140 mm), the cast concrete's
board and tie distances and the perforation: they are my own choice of usual sizes.

**Open**
- A downpipe stands where the roof's bays put it, also in front of a door or window (seen in the pictures; `core/workshop.py`,
  0820a's file).
- On sandwich panels the corner flashings are anthracite whatever the panels' colour (0621a); a set's hall has them in the
  walls' colour, a hall dressed by hand stays as it was.
- Nothing here was measured on a graphics card.

## Report – 0820c

**State 30 Dec 2026, 17:00 UTC: built, waits for the owner's OK on the pictures.** Page: https://claude.ai/artifact/AB22cWLZAmhHjLTXP2sBwU
(private). Still to do after it: the one `[full run]`, the report push, the queue – only when 0863c is on `main` (its commit f3de48c is
merged into this branch).

**What changed.** From 8 buildings on, a building nobody stands in is one object with its doors drawn in place (`blender/maker_far.py`,
`core/workshop_far.py`); a machine or crane in it, or "Open the doors", makes it all parts again. One change makes only that building
again. The lamps: a hall's inside is lit by that hall's lamps only, lamps far from the camera take a cheaper way
(`blender/maker_lamps.py`). PC check, Heavy: "200 halls on the ground round it". Notes: `tasks/layout/0820c.md`.

**Measured** (4-core web machine, no graphics card; test machine of 3,050 objects + 1 km² ground; `tasks/0820c/measure.py`):

| | before | after |
| --- | --- | --- |
| 1 hall: make · change eaves / door / move | 2.6 s · 0.12 / 0.19 / 0.21 s | 3.1 s · 0.14 / 0.18 / 0.21 s |
| 20 halls: make · change | 22.8 s · 11.9 / 11.6 / 10.9 s | 14.3 s · 0.15 / 0.17 / 0.25 s |
| 200 halls: make · change | 209 s · 133 / 139 / 127 s | 35 s · 0.21 / 0.32 / 0.37 s |
| 200 halls: objects (doors too) · file · peak memory | 7,689 · 435 MB · 2,781 MB | 201 · 409 MB · 2,168 MB |
| 200 halls: turning the view, against machine + ground alone | 1.23 x | 1.04 x |
| picture 960 x 540: site from above (32 samples) · a hall's front (24) | 220 s · 227 s | 75 s · 66 s |
| picture inside a hall of 200 (24 samples), two halls | 357 s · 483 s | 23 s · 39 s |
| one hall alone, inside: time for the same grain | 1 | 0.53 (1.9 x faster), 1 % brighter |

**Aims.** Turning: reached. Inside picture: reached. One change under 0.2 s: **not** at 200 halls (0.2 – 0.4 s); the rest is the ground
under the hall written again, a look over the whole site and storing the settings; one hall alone takes about 0.2 s already.
**Same picture:** from outside yes (a Cycles picture of both ways is a test now). **Inside a hall on a big site no: brighter**, two halls
measured 11 % and 45 %. Checked: with the render's clamp off old and new agree (0.9673 / 0.9679); with it on the old way lost 34 %, the
new one 4 %. **Left out:** roof steel and lamps taken away where no camera sees in – measured, it saves nothing. Area lamps: noise like the
new way, but they shine only down.

**Open.** Nothing measured on a graphics card. An old project's looks draw one shade per joined building until its looks are made new.
**Runs so far:** 1 (52777046853, a plain push: 7 failing tests, all from this change, fixed). Subagents: none. Opus · High: right.
