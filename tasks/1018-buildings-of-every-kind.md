# 1018 – Buildings of every kind, in many styles

**Started by:** owner, 30 Dec 2026: "Should the building generator be worked on further and different kinds of buildings and a lot of different visual types." The same day: "World gen is also a priority."
**Goes on from:** study 0755 (16 Dec, finished, its build tasks B1 – B9 never started; prototype `tasks/0755/proto/`, 107 tests, page `tasks/0755_page/`). **Takes the place of 1015b.**

## What there is

- **Workshops and halls:** a generator with seven kinds, 23 looks, seven sets (0860, 0820). It stays, and is not part of this.
- **All other buildings:** plain shells made from the workshop's form. A house in a real place (0863c) has walls, a roof and one of a few colours: **no windows, no doors, no chimney.** One storey inside, no hip roof, no roof steeper than 45°.
- **0755's prototype** makes ten kinds (Netherlands, United Kingdom) with windows, doors and dormers, from a map's outline or along a street, and furnished houses of one and two storeys. Judged by the study itself: from the street roughly real, close by a model.

## Decided (the study's ★; the owner may still change them)

A building form of its own beside the workshop · what the map does not say is guessed and marked "guessed" · furniture from the app, each piece replaceable from the picker · the inside of houses of one and two storeys first · the core now. **New against the study:** not two countries but **styles as data**, many of them, because the owner wants many visual types.

## The idea: kind × style × age × number

- **Kind** = what it is and how it is laid out: detached, semi, row, flats, tower, shop with homes above, office, farm, church …
- **Style** = how it looks: windows, doors, balconies, bays, dormers, roof and its edge, cornices, shutters, bands, plinth, chimneys, fences, materials and their colours. A file of data with its own pieces, found by itself. **A new style is a new file, never new code,** and it says for which kinds and places it fits.
- **Age and care** = new, lived in, old, run down, renovated; with what people add: blinds, satellite dishes, air conditioners, washing, plants, solar panels, scaffolding.
- **Number** = the same number always gives the same building. Every choice can be changed by hand and stays when "Again" is pressed.

## Rules for every part

1. Real build and proportions after real buildings and dated sources; **no copy of one existing building**, no name or sign of a real shop. No picture of others in the repository, links only.
2. **Depth, not drawn lines:** windows lie in the wall, frames have a profile, sills and gutters throw a shadow; a grey picture beside every sheet.
3. **Three levels:** block (hundreds of metres), light (street), full (3 m from the camera). A street of 200 at eye height is the test, not one building.
4. **No two alike side by side, unless it is a row that is alike in reality.** One street has one or two styles that belong together, with a stranger now and then.
5. Rooms behind the glass: curtains, lamps, depth, lit at night by the hour, without a real room.
6. Everything the owner sees gets pictures for his OK (`tasks/OWNER-PAGES.md`): eye height first, then from above, day and dusk.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | Styles and kinds: what makes each look right (findings only) | GPT-6.3 Astra · High | **now** | – |
| **a** (B1) | The core: form, kinds, styles as data, checks | Opus · High | **now** | – |
| **b** (B6) | Looks for houses: tiles, slate, render, stone, timber, frames, glass with a room behind | Opus · Medium | **now** | pictures |
| **c** (B2) | Drawing a building at three levels, with the pieces of the first two styles | Opus · High | a's note on `main` | pictures |
| **d** (B4) | Thousands in the project: tiles by distance, the open one by itself | Opus · High | c; 0820c on `main` | – |
| **e** (B3) | Suited to its place: from the map, along a street, in **Real place** in the shells' stead | Opus · High | a, c; 0863c and 0863f on `main` | pictures |
| **f** (B5) | The step **Buildings** on the Outdoor tab: fill a street or an area, change one, Again | Opus · Medium | d, e | – |
| **g1 – g5** | Styles in lots, side by side (below) | Opus · Medium | his OK on c | a page each |
| **h** (B7 – B9) | The inside: rooms, stairs, furniture, a product shown in a room | Opus · High | f | pictures |

**The lots of styles (a start; p proposes, the owner picks):**
- **g1 Homes, north-west Europe:** Dutch terrace of the thirties, seventies and today, canal house, farmhouse; Flemish, German half-timbered and plastered; British terrace and semi; Scandinavian timber.
- **g2 Homes, south and the mountains:** Italian and Spanish old town in coloured plaster with shutters and tiled roofs, Greek island, French village in stone, Alpine chalet.
- **g3 Town:** city blocks of 1900, flats of the sixties, new flats with balconies, towers in glass, offices of three ages, shop streets, hotel, car park, petrol station, supermarket.
- **g4 Country and public:** barns and sheds of several countries, silos, windmill, church and chapel, school, town hall, station, sports hall, hospital, water tower, lighthouse.
- **g5 Port, industry, energy:** port office, warehouses of brick and of sheet, tank farm, substation and transformer house, power plant, control tower; American suburb and strip mall as the first ones outside Europe.

---

# 1018p – Styles and kinds (findings only)

**Who:** second AI · no test run, no code · **File:** `tasks/1018/REF-styles.md`, to `main` with `[skip ci]` early and again as it grows

1. For every style in the lots above, and those you miss: **the ten things that make it recognisable from 30 m**, in order; then the things for 3 m. Sizes: storey height, window width and height and how they line up, wall between, sill and reveal depth, roof pitch and overhang, plot and distance to the street. Each with its source and how sure.
2. **Which kinds, places and ages go with which style,** and which never stand side by side. How a real street mixes them, in shares.
3. **Colours and materials** as a small palette each, with shares ("60 % red brick, 25 % yellow …").
4. **What makes a generated town look generated,** and the cheapest cure for each.
5. A table: style · how often one needs it for backgrounds of offshore, port, industrial and building-site films and for a driving game · how much work · how far it can be shared with another. **Propose the order.**
6. The numbers of 0755's `SOURCES.md` that were only search snippets: checked at the source, or said that they cannot be.

# 1018a – The core

**Who:** worker · **Status:** open – can start · **Branch:** the session's
**Area:** new `core/building.py`, `core/building_kinds.py`, `core/building_gen.py`, new folder `core/building_styles/`, tests, `tasks/1018/BUILDING-API.md`. Pure Python, nothing in the app: `--no-version`. **Not:** `core/workshop*.py`, `real_houses.py` (0863f works there), `blender/`

Read 0755's report whole, then take what is good from `tasks/0755/proto/` and write it clean.
**First, within the first third: `BUILDING-API.md` on `main` (`[skip ci]`).** c, d, e and the lots wait for it.
1. **The form:** any outline (L, T, U, skewed, with a yard), 1 to 40 storeys of their own height each, parts of different height, fronts as rows of letters per storey, roofs: gable, hip, half hip, mansard, mono, flat with parapet, tower, and several on one building. To data and back; small (the study: 1.2 kB).
2. **Kinds** of the study, and: flats with galleries, tower, city block round a yard, hotel, church, school, station, petrol station, car park, barn, silo. Each with its limits.
3. **Styles as data files:** which pieces stand where, by which rule (every window alike, the ground floor another, the middle one with a balcony, corner towers), palettes with shares, for which kinds, places and years. **Prove it with two that have nothing in common:** a Dutch terrace of the thirties and an Italian old-town house. A third one is then written by somebody who did not write the core, only from the note.
4. **Age, care and what people add,** as a layer over any style.
5. **A row, a street, a block:** neighbours share walls, no window in a neighbour's wall, corner houses have two fronts, shops at the corners.
6. Number → the same building in every version of the rules that is kept; changes by hand survive "Again" and are named.
7. Checks in plain sentences: a door that can be reached, a stair that fits, light in every room, a roof without a hole.

**An independent tester** with 0755's `BREAK.md` as a start: 20,000 buildings by chance over all kinds, styles and outlines of 0863a's nasty maps.
**Done when:** the tests · 10,000 buildings in under 20 s on the web machine · a drawn sheet (lines, no Blender) of every kind in both styles · one green `[full run]`, report, queued.

# 1018b – Looks for houses

**Who:** worker · **Status:** open – can start · **Branch:** the session's
**Area:** new `core/building_looks.py`, `blender/building_looks.py`, tests, page `tasks/1018_page/b/`. Same way as `core/workshop_looks.py` (0621), whose files are not changed. Nothing in the app yet.

1. **Roofs:** clay tiles of four shapes, concrete tiles, slate, reed, sheet with seams, bitumen; ridge and edge. **Walls:** brick in six colours and three bonds, smooth and rough render, limewash with patches, natural stone, half-timbering, boards upright and lying, tiles, curtain wall. **Frames** in timber, plastic, steel, aluminium; shutters; doors.
2. **Differences by the building's number:** shade, dirt under sills and gutters, moss, sun-bleached side, repairs, damp foot. New, lived in, old, run down.
3. **Glass with a room behind it:** curtains, blinds, plants, a wall with depth that moves with the camera, a lamp by the hour; no real room. Reflections that are not all the same.
4. At most 1.3 x the render time of a plain wall; each measured. No repeating pattern seen from 5 to 200 m.
5. Shown on two simple test houses of its own, at 3, 15 and 100 m, day, low sun, rain and night.

**Page for his OK,** then "WAITING FOR YOU:"; after it one `[full run]`, report, queue.

# 1018c – h

Briefed by the lead when they can start, from 0755's B2 – B9 and a's note.

---

## Reports

### 1018a – the core (30 Dec 2026)

**What there is now.** Pure Python, nothing in the app yet (no button, no version). The note for 1018b – g: `tasks/1018/BUILDING-API.md`.
Drawn sheets, no Blender: [every kind in both styles](1018/sheet-kinds.png), [rows, streets, blocks in three styles](1018/sheet-streets.png).

- **19 kinds** (`core/building_kinds.py`) from a detached house to a silo, each with its limits; **3 styles** as data files (`core/building_styles/`): Dutch thirties,
  Italian old town, and British thirties, **written from the note alone** by a helper who did not read the maker's code.
- **Form** (`core/building.py`): any outline up to 60 corners, with yards; 1 – 40 storeys; parts beside and on top; fronts as rows of letters; roofs flat, gable, hip, half
  hip, mansard, gambrel, one slope, spire, barrel over any shape, each proved to cover its outline once. Saved: 1.2 kB on average.
- **Number → the same building**, kept by 114 stored buildings (`tests/data/building_golden.json`); hand changes survive "Again", are named in words, and what no
  longer fits is said.
- **Rows, streets, blocks**: a terrace alike but each its own door and care, pairs turned to each other, streets round bends with both sides, corner houses with two fronts,
  no window into a neighbour's wall.
- **Age, care, what people add** are worked out from the number, not stored; shop signs are blank boards.
- **The check** says in plain sentences what cannot be (25 or so kinds of fault: a window in a shared wall, no door, no room for a stair, a hole in the roof …).
- More modules than the brief named: `building_shape`, `building_roof`, `building_life`, `building_check`, `building_rows`, and `tools/building_sheet.py`.

**Measured** (the 4-core web machine, one process): 10,000 buildings of all kinds in three styles in 9 – 12 s, 11.4 s with their data written out (the aim was 20 s); the tester measured 6.8 s on
the same kind of machine when nothing else ran. 5,851 houses along streets in 14 s, their neighbours looked at.

**Tests:** 220 (66 the core, 54 the styles, 100 the tester's own with a judge of their own), about a minute together. Beside them, by hand: 3,040 buildings of every kind in every
style, 10,800 "Again" beside a neighbour and the tester's long run (5,000 buildings and what hangs on them), all without a fault.

**Helpers.** *Style writer:* a style that can be recognised in 26 steps, 0 faults; its 14 gaps in the note are filled, and the core learned from it: a part may have looks of
its own, a bay window its own wall look and a small gable, a door may stand back in a porch, floors of a wing lie level with the house, `styles` takes a list.
*Tester:* read the note, wrote its own judge and tried about 18,000 buildings, 30,000 houses in rows, streets and blocks, 3,000 chains of hand changes and 8,000 spoilt
files. **19 findings; 43 of its 100 checks failed** while all of mine passed. The worst: a street along a road that a map draws in short pieces stayed empty; "Again" beside a
neighbour or in a row crashed or made the house wider than its plot; a narrow neighbour on a long wall was not noticed; gable windows and eaves went into the neighbour; a round
house had no door; absurd wishes gave way in silence; a style file with a slip crashed instead of naming it. All 19 are fixed and all 100 checks pass. **One check was changed:**
a round outline of 36 corners is now simplified (no window fits in a piece of 1.4 m), so the check walks along the corners the building has, not along 36.

**Open, for the next parts**
- The styles' sizes and shares are mostly from memory and marked "NOT CHECKED"; 1018p's sources come after this. Until the first release that shows buildings the rules may
  still change and the stored buildings be written again; after it a better rule is a new version beside the old one.
- Not possible yet: bays of different width in one front, half-timbering on one storey only, a bay window running through two storeys as one box (two boxes that meet do it).
- A kind a style does not know (a petrol station in an old town) keeps its own shape and colours on purpose.
- A lorry's gate in a hall is 3 – 4 m high: low for a real one, for the styles of 1018g.
- Nothing was seen in Blender or at a graphics card: drawing is 1018c, looks 1018b.

**Runs:** one `[full run]` (52784556159), green the first time, 21.8 min; no version, no other push before it. **Model:** Opus · High – right for the roofs and the rows; the styles alone would do with Medium.

### 1018i – What houses grow (30 Dec 2026)

**Branch** `task/1018i-what-houses-grow`, from finished 1018a `dfe877cd8`.
[Drawing note and 60 photo links](1018/GROW-API.md) · [two streets of 40](1018/growth.svg).
The Dutch street has 13 new rear rooms, the Italian one 12. Neither has a plain
box or identical neighbours. Only the links to the source pictures are here.

**For 1018c.** Call `building_grow.grow` after 1018a, draw the resulting
building and its dated items, then use `building_grow.things` for life.
69 rules in three families cover rooms, wall pieces and roof work. The core
keeps hand changes and removals through save, reload and Again. It accepts a
single new ground wing per drawing. Shallow projections, a basement or exposed
plinth and small fittings are drawing data. A rear lift uses a broad shed
dormer. Water checks cover the modelled fall, joint, flashing and outlet.
Pass the actual street and neighbour polygons when known. Otherwise only
setback and nearby wall spans are available. Dates, sizes and shares are
estimates. No Blender drawing, app change, version or change to 1018a or 1018c.

**Tests on Linux.** 338 passed in `tests/test_building*.py`. The independent
tester wrote `tests/test_building_grow_break.py` from the interface in a
separate worktree. Its first run found three L wings too close to windows
on a return wall. I added clearance checks along the other walls and a
regression test. The same 20,000 random buildings then passed across all
19 kinds in both styles, including 6,662 restricted sites, 4,440 new parts
and 1,543 removal checks. Seed 101801, four processes. To repeat, run
`python tests/test_building_grow_break.py --count 20000 --workers 4`.
Two more streets of 200 each (number 1018) had no check faults, empty lists
of additions or identical adjacent lists. Rear rooms fitted 60 Dutch and
52 Italian houses. One in three is the chance before space checks.

**Handover.** All pushes including the early note went only to this branch
as requested. No running line or note pushed to main. The lead queues it.
The brief specified GPT-6.3 Astra · High. High suits the geometry and the
independent test. This Codex session identifies itself as GPT-6 and does
not expose the exact picker name or effort.

**CI.** Local precheck passed. One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52818124869)
on `832256fc9` finished red after 97.7 minutes. 160 jobs passed, including
Linux test suites 33 and 34 containing the two new test files. Linux suite
45 with the packaged self-test hit its 19-minute limit. It contains no
building tests. Windows install p8 reported no answer from Edge after 45 s
in `web3d.sail`. GitHub denied the failed-job retry with HTTP 403.
**For the lead**, open the run and choose **Re-run jobs → Re-run failed jobs**
before queueing. The two timeouts still need a green result.

### 1018q – Design

The builder owns building_gen.py, building_grow.py, growth volumes.py,
tests/test_building_recipe.py and GROW-API.md. Use the existing Building and
file interface. Check the source against the current house before using it.
Apply building changes to that source, grow from its saved options and retry
hand edits to added parts. Keep unplaced choices in dropped or left_out.
Both change and again functions, grow and a JSON round trip must agree.

The independent tester owns tests/test_building_recipe_break.py in a separate
worktree. Track choices independently across 5,000 random sequences of 2–12
steps over all kinds and styles. Check each result and repeatability.

### 1018q – Report

**Branch** `task/1018q-house-keeps-changes` from 1018i at `56f44450e`.
[How to use it](1018/GROW-API.md#keeping-changes-together-1018q).

Both edit paths and both Again calls use the same source and growth choices.
A mismatch stops the change with a sentence and leaves the house intact.
The source keeps a request even when its part or bay disappears. The result
names pending edits in `dropped` and unplaced additions in `left_out`.
Fences, names, life slots and removals survive the next change and a file
round trip. A neighbour can block an extension even beyond window range.

**For drawing (1018r).** Read the closed porch's outer door slot and
`detail.front_door` endpoints for the path and gate. Route the conservatory's
`glass glass_home` to the glass field. I checked the request with
`building_looks.resolve` from 1018n at `166faf7b7`. It returned `glass_home`
with no warning. Drawing and the rendered result remain outside 1018q.

**Compatibility.** I saved 50 houses with the original 1018i code, including
25 closed porches and 24 conservatories. All 50 opened with the same data,
passed the growth check and accepted a name change followed by a removal.
The 1018a file interface and format are unchanged.

**Tests on Linux.** 441 passed on the final code, 338 existing building
tests and 103 new ones. The first 22 focused checks failed before the
fix. The independent tester wrote `tests/test_building_recipe_break.py`
in a separate worktree. Its short sample failed on 74 of 76 combinations
before the fix. Its separate probes also caught automatic chimneys and
dormers returning to cleared lists, and an awning left on a blank bay.
Both have regression tests. I ran the example in the API note as well.

**Independent breaker.** Seed 101817, 5,000 sequences of 2–12 actions,
19 kinds × 4 styles including plain. All 35,061 steps passed the hand
choice checks and a same-number comparison of the whole house. They
included 3,976 JSON round trips, 3,901 removals and 3,871 Again calls.
13,783 steps had unplaced growth requests and 1,314 had pending edits.
The long run used the first implementation. The final 441 checks include
the 76-sequence sample and focused tests for the later roof, awning
and neighbour fixes.

**Handover.** Local precheck passed offline, with the release lookup
disabled. One `[full run]` requested on the final push. This environment
allows Git over HTTPS but blocks the Actions API, so the lead still needs
the [GitHub verdict](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1018q-house-keeps-changes).
Only the running line went to main. No version, queue or merge.

**Model and effort.** The brief specified GPT-6.3 Astra · High. This
session identifies itself as GPT-6 Codex and does not expose the exact
picker variant or effort. High was appropriate for the risk of losing
an edit silently across two generators and a file round trip.
