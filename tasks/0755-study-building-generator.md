# 0755 – Study: buildings of every kind from a generator – houses, offices, shops, farms, industry – outside, and inside when wanted (findings only)

**Who:** worker · **Status:** done – findings (16 Dec 2026) · **Branch:** `task/0755-study-building-generator` or the session's
**Started by:** lead, 16 Dec 2026 (owner 01:15) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0755-*.md`, `tasks/0755/`, `tasks/0755_page/` and this row, each `[skip ci]`.
**Not:** app code on `main`; workshops, halls and the drydock (study 0635 did those); fetching map data (0636 did that); moving a
building and the ground under it (study **0756**, beside you); deciding the open picks of 0635 and 0636.
**Waits for:** nothing

## The owner's words (16 Dec 2026)

> "There I started on a house generator in blender, this could also possibly be used as a base idea for the generator of houses/buildings
> for the world map generation and then place suitable generated building of all kinds. Interior for our work is in most use cases to much,
> but if someone needs to show of an item for house use it can be very useful with a house generator that also does interior generaton
> easily. So the option for interior is included."

## Goal

One plan for how a map area or an invented area gets **suitable buildings of all kinds**, cheap enough for thousands, each one editable, and how
**one** of them can get a furnished inside to show a product in. Outside only is the normal case; the inside is an option that costs
nothing while it is off.

## The owner's own house builder – rules first

The owner has an earlier house builder of his own in a **private** repository. The start sentence names it; this repository does not.

- **Read only.** Never write its name, its project, its file names or its texts in this repository, in a commit message or on a branch.
  In the report it is "the owner's own house builder".
- **Copy nothing from it** – no code, tables, text or pictures – to `main` or to any branch here (every branch is public), **until the lead has
  written in this file that the owner allows it.** Ideas, described in your own words, and numbers you measured are fine.
- Pictures of it go only to the owner, in the chat. Work on it in a folder outside this repository's checkout.
- If the start sentence gives no access, say so in one line and do the rest of the study without it.

What the lead saw (16 Dec, a quick look, one house rendered): a short description ("3 bedrooms, 2 floors, a seed") becomes a room plan, checked
walls, doors and stairs, and furniture that keeps doorways free; four detail levels from a painted box to furnished rooms; changes by hand are
kept at a rebuild. Limits: a fixed grid, rectangular outlines, plain furniture, and walls that look like a pattern, not like real brick. The
lead expects its **rules** to be worth more to us than its shapes. Prove or correct that.

## Background (on `main`)

- **The form a building has today:** one settings dict, `core/workshop.py` (`tasks/0618/WORKSHOP-API.md`); on the ground through
  `core/workshop_site.py` (0630a, `tasks/0630/SITE-API.md`): shed, store, hall, office, all **one storey**. Looks: `core/workshop_looks.py` (0621).
- **0635** (`tasks/0635-study-workshop-generator.md`): kind + size + seed → settings, never meshes; own number maker, one stream per rule
  group; its picks are open.
- **0636** (`tasks/0636-study-real-place.md`): a place from map data gives footprints, a height for 30–70 % and a roof for 0–48 % of the
  buildings; 17,190 buildings at 25 km². Windows and doors are a guess. Its picks are open.
- **0630's finding F6:** thousands of map buildings must not become workshop parts; they need one merged "mass" form, with "Make it a
  workshop" for one of them.
- **The House lane** (0114, `core/house_scene.py`): a house drawn in House Planner comes in through the public format. Work only from the
  public format repository; never attach House Planner itself (CLAUDE.md 6).
- The asset picker (0508 – 0510) has furniture from outside libraries with their licence stamp.
- The owner's bar for this lane: it must look real; pictures for his OK.

## Do

1. **What to take from the house builder.** Run it, measure it (time, shapes, what its checks catch), then a table: rule or idea · take / change /
   leave · why · what it becomes here.
2. **One form for a building.** Compare three ways with a prototype, not only on paper: (a) the workshop dict grows storeys, inside stairs
   and windows per floor; (b) a second kind of building beside it; (c) the mass form only, until one is opened. Which one keeps "always
   editable in the tab", the looks, the doors, saving and old projects whole? What breaks in each?
3. **The kinds**, with what makes each look right and dated sources for the sizes: detached, semi-detached and row houses, flats, farm and
   barn, shop street, office, school or public building, small industry (hand over to 0635's kinds at the right size). At least two regions
   (the Netherlands first), because a house that fits one country looks wrong in the next.
4. **Suitable for its place.** From a map: footprint (any outline, also L, T and inner yards) + height + the map's own words + its neighbours →
   kind, storeys, roof, fronts facing the street. Without a map: plots along a road of 0629. The same place and seed always give the
   same buildings. Say what happens where the map knows nothing.
5. **Thousands of them.** Levels by distance (block, light outside, full outside) and as copies where possible. **Measure 100, 1,000 and
   10,000** buildings: build time, memory, project size, a render and the 3D view; name the machine. Find where it stops being usable.
6. **The inside, as an option for one building.** Rooms, stairs and furniture by rules. Then the owner's real case: **the user's own
   product stands in a room** – find a fitting room and place for it, keep the space round it free, cameras that work inside (a wall cut away, the doll's house view, a
   normal room view), daylight through the windows. Which furniture: made by code, from the picker, or both? When is House Planner the
   better way, and can a house made here go there and back?
7. **Does it look real?** The same house from the street and one room, rendered with today's looks. Judge them honestly beside public reference
   descriptions, and rank what is missing (brick relief, window depth, curtains, wear, roof edge …) with its render cost.

Subagents: at most 3, interfaces first (CLAUDE.md 2). One agent that designed nothing tries to break the generated houses: rooms without a door,
a stair into a wall, a window in a neighbour's wall, a 2 m wide house, an outline with a hole.

## Report

In short (plain words) · the table of 1 · the form chosen and why · the kinds · numbers with the machine named · proposed build tasks in small
pieces (files, model, effort, order, what waits for 0630b / 0629 / 0635's and 0636's picks), **outside first, inside last** · what changes in
0635's G-tasks and 0636's R2 / R5 · **choices for the owner (≤ 6, a ★ each)** in `tasks/0755_page/index.html` (one offline file, Copy bar,
lists and tables as HTML, checked at 390 px). The lead joins them with the open picks of 0635, 0636 and 0756 into **one** pick page.

## Done when

- [x] three kinds × three seeds and one real-shaped outline (invented, not a real address) generated by your own prototype, all passing the checks
- [x] the same seed gives the same building; a change by hand survives "Again"
- [x] the 100 / 1,000 / 10,000 measurements
- [x] one furnished house with an invented product placed in a room, in pictures
- [x] nothing from the private repository in this one (say how you checked)
- [x] report and pick page; this row "done – findings"; pushed `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Done 16 Dec 2026, findings only.** Everything is in `tasks/0755/`: the prototype `proto/` (plain Python plus a Blender
part), its tests `tests/` (107 pass, 1 skipped, ~30 s), the tester's two rounds `BREAK.md`, sizes with sources
`SOURCES.md`, measurements `data/`, pictures `img/`, and the pick page `tasks/0755_page/index.html`.

### In short

- **Yes, a generator can give every kind of building, suited to its place, by the thousand.** The prototype makes ten
  kinds in two regions (NL and UK): detached, semi, row, flats, farm, barn, shop, office, school and small industry. It
  works from a map outline with its words, or along a road without a map. The same place and seed always give the
  same building, also in a fresh program. A hand change survives "Again". 600 of 600 generated buildings pass the
  checks.
- **The owner's own house builder is worth more for its rules than for its shapes.** The lead's guess holds. Its rules
  are the hall with the stair, every room on the hall and an outside wall, facades written as letters per floor, hand
  changes kept by name, checks in plain sentences, furniture that keeps doorways and windows free, and a walking check.
  All of these went into the prototype in my own words and code. Its shapes are not worth taking: a 2 m grid,
  rectangles only, 1–2 floors and box furniture.
- **Form:** a building gets **its own settings form beside the workshop**, not a bigger workshop. Every building keeps
  its full settings in the project (1.2 kB each; 10,000 buildings = 0.8 MB compressed). They are drawn as **merged
  tiles by distance**, and only the building you open becomes its own object at full detail. Workshops and halls stay
  0618's form. A small industry unit is handed to 0635's kinds with "Make it a workshop".
- **Thousands:** one object per building at full detail stops being usable at about 10,000. It takes 44 s to build,
  adds 1 GB of memory, needs a 477 MB project, and each later change to the scene's links costs seconds (0498).
  **Merged tiles by distance build 10,000 buildings in 1.9 s, with a 23 MB project and a 3D view as quick as with 100.**
- **The inside works for 1–2-storey houses.** It gives rooms, a straight stair, doors, furniture by rules and an
  invented product with space kept free round it. There are three cameras: the room, a cut-away wall and the doll's
  house. It plans in 10–75 ms. NL houses pass 28–30 of 30 (farms 25); UK houses fewer, because shallow houses need a
  stair that turns.
- **Does it look real?** From the street, roughly yes: brick, depth in the windows, dormers, gutters. Up close it is a
  model, because roof tiles, render, slate, window frames and furniture use stand-in looks. Nearly all of what is
  missing costs no render time (looks, not triangles); see the ranking below.

### 1. The owner's own house builder – measured, and what to take

Run read-only, in a folder outside this checkout. **Nothing of it is in this repository** (see "Privacy"). On the web
machine (4 cores Intel Xeon 2.30 GHz, 15 GB, no graphics card):
- Its own tests: 318 pass in 580 s. One house is made in 0.8 s; its full checks take 29 s; all OK.
- 30 seeds per program:
  - 3 bedrooms: 26 different layouts, median 0.09 s.
  - 2 bedrooms: 30 layouts, 0.17 s.
  - 5 bedrooms: 30 layouts, 0.20 s.
  - Office: 30 layouts, 2.2 s (max 5.1 s).
  - Factory: 30 layouts, 3.1 s (max 5.7 s).
  - No failures.
- Its checks answered every break I tried by hand with a sentence.
- Rendered: outside 27 s, rooms 43 s. The pictures went to the owner in the chat only.

| Rule or idea | Take / change / leave | Why | What it becomes here |
| --- | --- | --- | --- |
| A short program ("3 bedrooms, 2 floors") + a seed → a plan | change | our input is a kind + size + place, not a program | `generate(kind, seed, region, outline=…, fixed=…)`; the inside takes its room list from the kind and size |
| Fixed 2 m grid, 3 m storeys | leave | map outlines come in any size and angle | real metres; storey heights per kind and region from `SOURCES.md` |
| Rectangles only | leave | 0636: L, T, skewed outlines and inner yards are common | any outline: right-angled ones are squared and roofed by parts; skewed ones get a flat roof for now |
| A hall as the spine with the stair; every room touches the hall and an outside wall | take | gives believable plans with few rules | `inside.py`: hall + landing, rooms along it, a window for every room |
| Try layouts until the checks pass | take, smaller | a search costs seconds per house; three tries cost 10–75 ms | three layouts (hall at the door, at the near wall, at the far wall); a search later if needed |
| Facade as letters per floor | take | short, readable, easy to edit by hand | `edges[i].lines` per storey: W window, D door, S shop window, R roller door, B balcony, - blank |
| Hand changes by stable names, kept at a rebuild | take | "editable" and "Again" both work | `edit(d, "e0/s0/b1", "D")` + the `edited` flag; survives Again (tested) |
| Checks as plain sentences; drawn even with problems, never exported | take | the owner's own rule for this app too | `checks.py` (never raises) and `inside.check_inside` |
| Furniture rules: against walls, free space before doors, nothing tall under windows, a walking check, optional pieces dropped | take | the main reason rooms look lived-in, not stacked | `inside.py`: 0.9 m in front of doors, a 0.1 m walking raster, a list of what each room must have |
| Four detail levels | change | we need levels by distance AND merged | three levels (block, light, full) in tiles of 100 m; the opened building full |
| A dark room behind each window | take | a cheap way to stop windows looking like painted walls | a dark plane 0.6 m behind the glass (no triangles to speak of) |
| Seasons | leave (for now) | weather and seasons belong to 0633 | — |
| Triangle budget per level | take | thousands of buildings need a limit | measured: block 10–24, light 36–320, full 264–4,032 triangles |
| 1–2 floors, box furniture | change | flats, offices and shops are taller; furniture must look real | outside 1–40 storeys; inside 1–2 storeys first; furniture by code and from the picker |

### 2. One form for a building – (a), (b) or (c)

Tried with the prototype (`proto/form_a.py`, results in `data/form_a.jsonl`): 30 generated buildings (10 kinds × 3 seeds)
were turned into 0618's workshop dict, then 0618's own `from_data`, `check` and `parts` were run.

- **(a) The workshop dict grows.** It works for one-storey sheds, barns, industry and schools: they convert with
  nothing lost. For houses, too much breaks:
  - 0618 refuses a roof pitch over 45°, and NL houses are 30–60° (`roof_angle` on 8 of 30).
  - 0618 has no hip roof.
  - Storeys have no floors and no inner stair (17 of 30).
  - Chimneys, dormers, porches, shop windows and attic windows are lost (9 attic windows, 7 chimneys, 3 shop windows).
  - Every room is at one level.
  A terrace of three as one workshop works (10 walls, 3 rooms). But to grow 0618 this far, the workshop lane's core
  (0618, 0620–0625: doors, looks, presets) would have to learn house rules while that lane is building.
- **(b) A second form beside it.** It keeps both lanes clean. What it costs:
  - Looks must be shared: 0621's looks plus new surface kinds.
  - "Make it a workshop" must hand a shed over.
  - Its saved fields go into `fields.json`.
  - 0622's moving doors do not apply: a house's doors stand still.
- **(c) The mass form only, until opened.** It is cheapest in the project, but nothing can be edited until a building
  is opened. If only the seed were kept, a later rule change would move every unopened building (a rules lock-in). Keeping
  the full settings costs little (1,176 B a building; 10,000 = 11.8 MB as plain JSON, 0.81 MB compressed in 0.1 s, read
  in 0.35 s), so there is no reason to keep only a seed.

**Chosen: (b)'s form with (c)'s drawing.** Every building keeps its full settings, so it is always editable and survives
a rule change. It is drawn as merged tiles by distance, and the one being edited is drawn on its own at full detail. Old
projects: there is no baseline yet (CLAUDE.md 6), so the new form only adds data.

### 3. The kinds

Ten kinds in NL and UK: `proto/kinds.py`, with `SOURCES.md` for the numbers. **Be warned about the sources:** this
session's proxy reached almost no publisher (only gov.uk opened in full). Most numbers are **search snippets, dated
2013–2025, not checked against the original**. A build task must read rvo.nl, iplo.nl, wetten.overheid.nl and
historicengland.org.uk itself. Germany was not reached.

What makes each kind look right (NL / UK):
- **Detached:** a pitched roof of 40–55°, plain brick or render.
- **Semi:** two halves mirrored as one design. UK: a bay window and a hipped roof.
- **Row:** one design per row.
  - NL: 42 % of NL homes are row houses (CBS 2022); a bay 4.7–5.7 m wide, 8.8 m deep; a 40° roof (RVO reference
    house); a flat-roofed rear extension.
  - UK: sash windows, a chimney on the party wall, a back projection.
- **Flats:** NL porch-access or gallery-access blocks with stacked balconies.
- **Farm:**
  - NL: a very large steep roof over low walls (Het Bildt: body eaves 1.0–2.5 m, pitch 40–70°).
  - UK: a farmhouse beside a long barn.
- **Shop:** a shop front under a fascia, homes above with their own side door.
- **Office:** 3.2–3.5 m floor to floor, a regular grid of windows, a flat roof.
- **School:** 1–2 storeys, large windows.
- **Small industry:** eaves 5–6 m, an overhead door about 4 m high. **Hand-over to 0635:** below about 100 m² and 6 m
  eaves a unit behaves like a workshop.

Rules from regulation in the prototype:
- Stair: rise ≤ 0.188 m (NL) / 0.22 m (UK), going ≥ 0.22 m, width ≥ 0.8 m (NL).
- Doors 0.85 × 2.3 m (NL).
- UK room sizes after the NDSS (single bedroom 7.5 m², double 11.5 m²).
- No window within 2 m of a neighbour's building (from memory of the NL civil code 5:50: **to check**).

### 4. Suitable for its place

- **From a map** (`gen.from_map(outline, tags, roads, neighbours)`):
  - The outline is turned to its own frame at its exact main angle and snapped square within 3°.
  - Kind: from the map's words (`building=`, `shop=`, `amenity=`; table `MAP_WORDS`).
  - Storeys: from `building:levels` or `height`.
  - Roof: from `roof:shape` when given.
  - The front faces the nearest road. Walls shared with a neighbour become party walls.
  - Every choice says where it came from (`generated["came"]`: map words / map levels / map height / guessed).
  - The three invented outlines (an L corner house, a block of flats with a yard, a skewed shop) pass the checks
    (`img/map_outlines.jpg`).
- **Where the map knows nothing** (no words, no height): the kind is guessed from size, width and neighbours. Storeys
  come from the kind's range and the roof from the kind's own choice, all marked "guessed". A test proves that nothing
  is then marked as coming from the map. A skewed outline gets a flat roof (a hip roof over any outline is a later
  piece).
- **Without a map** (`gen.street(road, side, region, mix, seed)`):
  - Plots go along a road's centre line (0629's path).
  - Rows and semis come in their groups, sharing one design: storey height, roof, pitch, tiles.
  - Every second house is mirrored. Front gardens follow the kind.
  - A group that would stand on the road or on another building, or bends into itself on a curve, is left out whole.
  - Side walls near a neighbour get no windows.
  - 300 m of street both sides, 3 seeds: 37–44 buildings a side, 0 check problems with neighbours.
  - A shop street: 38 (NL) / 33 (UK) shops.
- **Same place + seed = same buildings:**
  - Each rule group draws from its own number stream: SplitMix64 seeded by FNV-1a, as 0635.
  - It is tested in a fresh program with two hash seeds.
  - Golden hashes are kept per rules version (`RULES` = 3).

### 5. Thousands – measured

All on the web machine (4 cores Intel Xeon 2.30 GHz, 15 GB, no graphics card):
- Blender 5.2.3 as a module for the builds.
- Renders: Cycles on the processor, 960 × 540, 16 samples.
- 3D view: the real Blender 5.2.3 under xvfb with software drawing (llvmpipe), a 1600 × 1000 window, solid, everything
  in view. Software drawing has a floor of about 56 ms a redraw, so the view times only compare the ways against each
  other. A graphics card is much faster.
- The ways compared:
  - full / light: one object per building at that level.
  - tiles: 100 m tiles merged.
  - mixed: full < 60 m, light < 400 m, block beyond.
  - instances: 12 shapes per kind and width class, as copies.

All the numbers are in `data/scale.json`.

| Buildings · way | Objects | Triangles | Build | Memory | Project | Render street / above | Redraw / orbit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 100 · any way | 8–100 | 1.4–43 k | 0.2–0.4 s | 5–16 MB | 2.4–6.9 MB | 5 / 3.5 s | 56–61 / 93–104 ms |
| 1,000 · full objects | 1,000 | 501 k | 3.2 s | 116 MB | 50 MB | 8.5 / 4.6 s | 82 / 158 ms |
| 1,000 · tiles mixed | 28 | 70 k | 1.0 s | 65 MB | 10.7 MB | 8.1 / 4.2 s | 74 / 109 ms |
| 1,000 · copies | 1,000 (120 meshes) | 511 k | 1.5 s | 66 MB | 17.7 MB | 8.6 / 4.5 s | 76 / 142 ms |
| 10,000 · full objects | 10,000 | 5.3 M | **43.8 s** | **997 MB** (peak 3.8 GB) | **477 MB** | 14.5 / 10.6 s | 103 / 233 ms |
| 10,000 · light objects | 10,000 | 514 k | 16.9 s | 634 MB | 98 MB | 10.8 / 9.3 s | 83 / 155 ms |
| 10,000 · tiles light | 210 | 514 k | 3.1 s | 402 MB | 46.9 MB | 8.1 / 6.9 s | 57 / 102 ms |
| 10,000 · tiles mixed | 221 | 210 k | **1.9 s** | **225 MB** | **23.4 MB** | 8.0 / 6.7 s | **60 / 100 ms** |
| 10,000 · copies | 10,000 (413 meshes) | 5.4 M | 6.5 s | 452 MB | 87 MB | 9.9 / 9.5 s | 68 / 107 ms |

Measured earlier on the same machine: opening the project takes ~5 s empty and 15 s with 10,000 full objects.
Generating 10,000 settings takes 1.25 s, and drawing them 0.13–0.5 ms a building in Python.

**Where it stops:** with one object per building, between 1,000 and 10,000. At 10,000 it takes 44 s and 477 MB, and
every change to the scene's links costs seconds (0498: 1.7 s at 25k objects). Merged tiles by distance stay quick.
Copies are a fallback for the near ring: fast to build, but still 10,000 objects.

Note: the measurements ran on the prototype before the tester's fixes. The fixes changed checks and plans, not the
amount drawn (a few faces less on party walls).

### 6. The inside of one building

`proto/inside.py`, drawn by `proto/inside_mesh.py`, pictures `img/inside_nl_detached_2_*.jpg`: an NL detached house,
2 storeys, an invented air purifier in the living room.
- **Rooms and stair:**
  - The hall at the front door holds the straight stair plus a 0.9 m walkway beside it.
  - Ground floor: toilet and kitchen at the front, the living room at the back.
  - Upstairs: a landing, bedrooms (the main bedroom at least 2.7 m wide), a bathroom and a cupboard.
  - No room is reached through a toilet, bathroom or cupboard.
  - Every door sits on a wall both rooms share, and the walking check reaches every door.
- **If the hall must move to a side wall,** the front door moves with it. That changes the outside, so the plan
  returns it as edits plus a sentence: 6 of 30 NL semis, 12 of 30 NL detached.
- **Furniture by rules:**
  - Against walls, nothing tall under a window, 0.9 m free in front of doors, tables with 0.6 m round them.
  - The coffee table goes before the sofa, the dining table near the kitchen door, the TV across from the sofa.
  - Every room must have its essentials (bed, kitchen run, toilet …), otherwise it is a problem.
- **The product:**
  - Its room by what it is (here living room, then main bedroom).
  - A wall spot near daylight, with 0.8 m free in front and 0.3 m at its sides; the furniture keeps out of that space.
- **Cameras:**
  - room view: from the far corner, 1.5 m up, a wide lens, +1.3 stops for indoors.
  - cut-away: outside the wall away from the product, that wall and its furniture left out.
  - doll's house: from above at 55°, the floor above and the roof left out.
  - Daylight: the sun through the windows.
  - Render times at 1280 × 800: room 75 s, cut-away 46 s, doll's house 32 s.
- **How often it works:**

  | Region | Row | Semi | Detached | Farm |
  | --- | --- | --- | --- | --- |
  | NL | 30/30 | 30/30 | 28/30 | 25/30 |
  | UK | 26/30 | 17/30 | 22/30 | 0/30 |

  - UK failures: shallow houses (under about 7.5 m inside) need a quarter-turn stair, and some back bedrooms are too
    narrow.
  - 3 storeys (16 of 30 NL row seeds) need a stair that turns, and flats and offices have no inside planner yet. All of
    these are refused with a sentence, never drawn wrong.
- **Furniture: both.**
  - Simple furniture made by code: always there, no licence, and the rules know its size.
  - The picker's furniture (0508–0510, with its licence stamp) can replace a piece; the rules then use the picked size.
  - The product is the user's own model, placed by the same rule.
- **When House Planner is better:** for a real house drawn to exact measurements, many detailed rooms, or the user's
  own furniture plan. The generator is better for a believable stand-in in seconds.
- **There and back:** the public house format carries meshes and a metadata block. A generated house can go there as
  meshes (one way, cheap). Coming back it is a fixed house of the House lane, and its settings are lost unless the
  format gets an optional field for them. That would be a minor version of the format, and both leads review it.

### 7. Does it look real?

Rendered with today's looks (0621) and stand-ins where no look exists:
- `img/street_nl_1_eye.jpg`, `street_nl_1_above.jpg`: 26 houses, eye 27 s, above 24 s at 1280 × 720.
- `img/house_nl_row_3.jpg`, `img/sheet_nl.jpg`: 3 kinds × 3 seeds.
- the inside pictures.

From the street at eye height the row houses read as Dutch streets: brick, deep window reveals, door canopies,
dormers. From above and up close they read as a model: same-coloured roofs, flat stand-in tiles, empty gardens. The
rooms read as a show house without the little things: walls are bare and the furniture is boxes.

What is missing, cheapest to render first (looks cost no triangles):

| # | What | Render cost |
| --- | --- | --- |
| 1 | Real looks for roof tiles, slate, render, plaster, timber / PVC window frames, wooden floors (0621 has none of these yet) | none (shaders) |
| 2 | Colour and wear differences per house: brick shade, dirt under sills, moss on roofs | none (shader on a per-building number) |
| 3 | Curtains, blinds and lit rooms behind the glass (an "interior" picture in the glass instead of a dark plane) | about none |
| 4 | Roof edges: ridge tiles, bargeboards, downpipes; gutters are there | +2–5 % triangles |
| 5 | Front gardens, hedges, fences, bins, cars, street lamps (0628's scatter, copies) | small (copies) |
| 6 | Brick relief as a normal map (real displacement only close up) | small; displacement large |
| 7 | Inside: skirting boards, door leaves, lamps, rugs, kitchen detail, picker furniture | only the one building |

### Proposed build tasks (outside first, inside last)

| # | What | Files (new unless said) | Model · effort | After |
| --- | --- | --- | --- | --- |
| B1 | The building form + generator core: settings, `from_data` / `to_data`, checks in sentences, kinds per region, `generate` / `edit` / `again` / `fixed`, rules version + golden hashes; the number maker shared with 0635 G1 | `core/building.py`, `core/building_kinds.py`, `core/building_gen.py`, `core/gen_rng.py` (shared with G1), tests | Opus · High | nothing (pure Python); takes from `tasks/0755/proto/` gen, kinds, checks, geom |
| B2 | Drawing a building: three levels (block, light, full), parts with surface kinds like 0618's | `core/building_mesh.py` | Opus · High | B1 |
| B3 | Suited to its place: from a map outline + words (0636 R2's pieces), plots along a road (0629a's path), "came from" per choice | `core/building_place.py` | Opus · High | B1; R2's reader for the map side, 0629a for roads |
| B4 | Buildings in Blender: merged 100 m tiles by distance, the opened building as its own object, only changed tiles rebuilt, settings compressed in the project, saved fields in `fields.json` | `blender/maker_buildings.py` | Opus · High | B2, 0630b |
| B5 | The Buildings step on the Outdoor tab: fill a street / an area, open one, Again / Back, edit its fields, Make it a workshop (0630 F6); guide, tour stop, PC-check line, function entry | `ops_maker_buildings.py`, `ui_maker_buildings.py` | Opus · Medium | B3, B4, 0630b, 0629c |
| B6 | Looks for houses: roof tiles, slate, render, plaster, window frames, wooden floor | additive to `core/workshop_looks.py` or `core/building_looks.py` | Opus · Medium | beside 0621 |
| B7 | The inside core: rooms, straight stair, doors, furniture rules, the product, cameras; then a turning stair for 3 storeys and shallow houses | `core/building_inside.py` | Opus · High | B1 (can be built early, shown after B4) |
| B8 | The inside drawn: walls, floors, stair, code furniture; picker furniture by size | `core/building_inside_mesh.py`, the prop registry (asset lane's rules) | Opus · Medium | B7, 0508–0510 |
| B9 | "Show a product in a room": pick a building, switch its inside on, place the product, the three cameras, render | `blender/maker_inside.py`, `ops_`/`ui_` | Opus · Medium | B8, B5 |

Waits for the owner's picks of 0635 and 0636: none of B1–B2 do. B3's map side waits for R2. The street side waits for
0629a.

### What changes in 0635 and 0636

- **0635:**
  - G1 and B1 share one number maker (`core/gen_rng.py`) and the rules-version + golden-hash pattern; whichever starts
    first writes it.
  - 0635's kinds stay workshops. B1's small industry hands over to them (below ~100 m², 6 m eaves).
  - G2's "Generate…" behaviour (Again / Back / fixed / ask before Again) is the same in B5.
  - G4's prop registry also carries B8's furniture.
  - 0618's 45° limit and missing hip roof stay right for workshops; houses do not use them.
- **0636 R2:** besides lines and outlines, it hands over each building's words, levels, height and roof shape, with
  "came from". B3 reads exactly that. R8 (3DBAG roof shapes and heights) fills B1's `fixed`.
- **0636 R5:** Make → buildings through B4 (merged tiles), never 17,190 workshop parts (0630 F6).
- **0636 R11:** "Update from the map" keeps a building's hand changes by its `edited` flag. The prototype proves that a
  hand change survives Again and that Again on a map building keeps its outline and place.

### The independent tester

A subagent that designed nothing tried to break the generated houses in two rounds (`BREAK.md`; tests
`tests/test_break.py`, `test_break2.py`).
- **Round 1: 21 faults**, among them:
  - 98 of 100 rotated map rectangles failed;
  - a living room could not be reached past the stair;
  - windows wider than their bay;
  - the rear extension on the street side;
  - hand changes that broke a building still passed;
  - crashes instead of sentences.
- **Round 2: 21 failing tests in 11 kinds of fault**, among them:
  - the front door opening into the kitchen;
  - empty shop streets;
  - a terrace overlapping itself on a bend;
  - thin wings passing;
  - roof parts on top of each other;
  - unchecked porches and dormers.
- Every fault of both rounds was fixed, and every one of its tests now passes. The worker changed one round-1 test: a wrong number of
  storeys is now refused by `edit` itself.

### Subagents

- One read sources: the web, `SOURCES.md`.
- One was the independent tester, in two rounds.
- The prototype, the measurements, the pictures and this report are the worker's.

### Privacy (how it was checked)

The private builder was cloned outside this checkout and read only (its `git status` stayed clean). My scripts for it
and its pictures stayed in the session's scratch folder; the pictures went to the owner in the chat. Before each push,
every added file, every commit message and the branch name were searched for:
- the private repository's name and owner;
- its folder and file names;
- its own words: every identifier and every distinct text of 8 or more characters in its files that is not plain
  English and not in this repository's `main`.

Nothing was found (the search script is not committed, since it lists those words).

### Runs

No GitHub run: every push is `[skip ci]` and touches only `tasks/0755*` and the TASKS.md row. The progress note in the
claude.ai project was not reachable from here: the lead adds the entry.
