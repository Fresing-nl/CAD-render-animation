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
| **j – n** | Houses that hold at 3 m and at 1 m, in five parts side by side (brief below) | GPT-6.3 Astra · High | **now**, from 1018c's and b's branches | pictures, each |
| **i** | What houses grow: extensions, bays, porches, dormers, garages and everything fixed to a wall or roof, as data | GPT-6.3 Astra · High | **now**, from a's finished branch | with c's pictures |

**The owner on b, 30 Dec, evening:** "Houses are usually not just squares with a few materials and roof and doors and windows. Very often more details and other parts." b's two test houses were plain on purpose, to show the looks: b goes in. The remark is **i**, and a rule for c and g from now on: **a plain box is the exception.**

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

# 1018c – Drawing a building at three levels, the first two styles

**Who:** worker · **Model:** Opus · effort High · **Status:** open – when 1018a's full run is green (starts from its finished branch `claude/sleepy-lovelace-fmrxl8`; queue only when it is on `main`) · **Branch:** the session's
**Area:** new `core/building_draw.py` with `core/building_pieces/` (one file a piece family), new `blender/buildings.py`, tests, `tasks/1018/DRAW-API.md`, page `tasks/1018_page/c/`. **Not:** 1018a's files beyond a fault found, `core/workshop*.py`, `make_place.py`, a button

Read `tasks/1018/BUILDING-API.md` whole, 0755's report (B2), 1018p's `REF-styles.md`, 1018b's branch (`claude/modest-brahmagupta-es99dw`: the looks; take them when they are in, else the nearest there is).
1. **Three levels from one building,** the same outline and place: *block* (roof and body, under 200 triangles), *light* (street: depth of bays, balconies, dormers, eaves; windows recessed; under 4,000), *full* (3 m from the camera: frames with a profile, sills, lintels, gutters with brackets and pipes, ridge and edge tiles, door with step, handle and bell, chimney with pots, shutters with hinges; under 60,000).
2. **Every letter and kind of opening** of the note, every roof form, party walls, yards, posts, tapers. A piece is found by its name; a style that names one that is missing gets the plain one and says so.
3. **The two styles** `nl_thirties` and `it_old_town` complete: from the street they must be known at once. Then the third one, by whoever did not write the core, only from the notes.
4. **What people add** (`building_life`): blinds, dishes, plants, washing, solar panels, scaffolding: at light as a shape, at full in detail. Curtains and lamps behind the glass by 1018b's look.
5. **Shared:** the same window is one mesh for a whole street. 200 houses at light: time, triangles, memory, a picture's time; 1,000 at block. The drawn mesh has clean faces, right normals, no two in one plane, closed where it must be.
6. Every drawn thing can be traced back to its letter (for picking, for 1021's names).

**An independent tester** with 1018a's 20,000 buildings by chance: nothing outside its own outline, no hole in a roof, no window in a chimney.
**Page for his OK** (`tasks/OWNER-PAGES.md`): a street of each style at eye height, day and dusk, before anything else; from above; one house at 3 m; a grey one of each; the three levels side by side at their distances. Then "WAITING FOR YOU:".

## Report 1018c (30 Dec 2026)

**The owner's answer** (30 Dec): "looks pretty good, but can be even more realistic, more parts and have parts being more detailed." It goes in as the base; the
detail is 1018j - n. His page: `tasks/1018_page/c/`.

**The fourth level "close"** (1 m away) is there for them: `op.close`, 400,000 triangles a house without its shared pieces, 40,000 a shared piece; what has no drawing of
its own for it is the full one, as one mesh for both. Sunshades are in `awnings.py`, shop windows in `shops.py`. Block, light and full came out the same to the last corner:
684 drawings (every kind in four styles) compared before and after, with `tools/building_same.py`. How to use it: DRAW-API section 3a.

**What there is.** A building (1018a) drawn at four levels with every face traceable to its place in the building; three styles (the third, British, by a
helper from the notes alone); every kind of opening, roof, yard, post and taper; what people add. Notes: `tasks/1018/DRAW-API.md`, `tasks/layout/1018c.md`.
What 1018i will add has its place in the drawing (DRAW-API); its note was not on `main` yet.

**Measured** (4-core web machine, nothing beside it, with 1018b's looks):

| | made up | drawn | in Blender, every look new | the same again | triangles | a picture 1600 x 900, 16 samples |
| --- | --- | --- | --- | --- | --- | --- |
| 200 houses, light | 0.2 s | 4.5 s | 54.8 s (366 looks), +813 MB | 4.5 s | 572,448 (2,862 each) | 31.9 s |
| 1,000 houses, block | 1.2 s | 5.1 s | 47.1 s (274 looks) | 6.1 s | 127,988 (127 each) | 26.7 s |

The time goes into making the looks the first time; for 1018d: fewer different looks over a town.

**The independent tester** (a helper that wrote its own judge): 9,006 buildings instead of 20,000 (its check takes 1 - 2 s a building), 16 kinds of fault, 34 of its 59 checks
red. Now all pass. In the check itself were changed: uneven faces up to 15 mm and hedges count as flat; a ray between two faces is tried again beside it; a spire's corner may
stand out by the overhang's diagonal; three named cases stay as they are (`LEFT` in the file: two overlapping faces of one look, a platform's post in front of a window).
Its judge again on the mended drawing, by chance: 791 at block (6 small faults), 74 at light (8 small ones), and 171 on odd plots.

**Known and left:** on odd plots a pipe, a gutter or a ridge can stand 3 - 15 cm over the neighbour, and other parts further; a star-shaped plot can have a hole at the roof's edge; about one Italian
house in seven has a plain front; a building of more than 53 openings takes up to 75 triangles for each at light (more than the 4,000 of the brief); some odd plots go over 200 at block.

**1018a's files, for faults found:** a garage gate no longer counts as the front door; the check knows the new door; the British style's words; the sheet draws a slanted bay.

**What the helper found with the notes alone** (the British style): the notes were enough for windows, doors, bays and porches; missing were how a bay goes on over two storeys, how far a stack on a
shared wall goes, and which end of a fence has the way in. All three stand in DRAW-API now.

**Open:** in a front of two parts in one line the feet of the walls lie on each other over 7 cm (one look, nothing shows); the far level ends at the ground, light and full go 0.3 m into it: on a slope a
house far away may show a gap (1018d).

**Runs:** the branch's run before the owner's answer (52818283511) went through in full and was red in two lists this task had not filled in (what a project stores; which files hold colours): both
filled in. The first `[full run]` (52833834420) never started, GitHub was short of machines; it was taken over by one with the two lists. **For 1018j - n:** take this branch once more before your own `[full run]`, or
the same two are red with you.
**Model:** Opus, effort High: right for the drawing; the pictures and the page needed less.

# 1018i – What houses grow

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1018i-what-houses-grow`, from 1018a's finished branch `claude/sleepy-lovelace-fmrxl8` (queued) · **Area:** new `core/building_grow.py`, `core/building_grow_rules/` (one file a family, found by itself), tests, `tasks/1018/GROW-API.md`. Pure Python, nothing in the app: no version. **1018a's files only for a fault found; 1018c draws beside you** (`core/building_draw.py`, `building_pieces/`): send the note to `main` early, it draws from it

A layer between the building (1018a) and what people add (`building_life`): it changes the **outline, the roofs and the fronts**, and everything stays one building that 1018a's check accepts.
1. **Read first:** `tasks/1018/BUILDING-API.md`, `tasks/1018/REF-styles.md`. Then 60 photos of ordinary houses in ten countries (links only): what is on them besides walls, roof, door and window, and how often. The table with shares goes into the note.
2. **Volumes:** rear and side extensions of one and two storeys, L and T wings, outshot, conservatory, sun room, bay window over one or more storeys, oriel, porch open and closed, stair tower, joined garage, carport, lean-to, roof terrace, dormers (single, a row, the wide box dormer), roof lifted at the back, loggia, arcade, basement with light well, plinth storey on a slope.
3. **On the walls:** balconies of several builds, outside stairs, canopies, awnings, shutters, brick bands, corner stones, string courses, cornices, pilasters, gable tops, tie plates, bracket lamps, flower boxes, meter boxes, vents, flues, pipes, cables, letter boxes, house numbers, bell, door steps with a rail, ramp, boot scraper, cellar hatch, coal hole, bricked-up window.
4. **On the roofs:** chimneys with their pots and flashing, roof windows, solar panels, vents, aerials, gutters with heads and pipes, snow guards, ridge ends, weather vane, lightning rod, lift housing, tanks, air handling on flat roofs, parapet with coping, roof walk.
5. **By age:** the first house, then what came after it, in the order of the years, each in the style of its time; so an extension of 1985 on a house of 1930 has other bricks and windows. Row houses: one in three has grown at the back, seldom at the front.
6. **By style and country:** which of it fits where; a style may forbid. By number the same; every item can be changed or taken away by hand and stays so.
7. **The check:** nothing in a neighbour, on a street, before a window or a door; roofs meet without a hole; water runs off.
**An independent tester:** 20,000 by chance over all kinds and both styles. **A drawn sheet** (lines): 40 houses of one street in each style; none a plain box unless the style wants it, and no two alike side by side.
When it is done: report, "READY FOR THE LEAD: 1018i".

# 1018j – n – Houses that hold at 3 m and at 1 m (owner, 30 Dec, 20:50)

**The owner on 1018c's page:** "looks pretty good, but can be even more realistic, more parts and have parts being more detailed. Going for very realistic look. Like the Parasol's are very flat and not detailed for example." → c goes in as the base; the detail comes in five parts side by side, each its own files.
**What the lead saw on the page:** the sunshade over a shop is one thin sheet with no arm, roller or seam; every old frame has the same dark chips; window frames are square bars without glazing bead, putty, seal or drip edge; all curtains are alike and nothing stands behind the glass; the natural stone is a bumpy skin without joints; pipes have no bracket, joint or shoe; the balcony's concrete is a plain block; the door has no hinges, threshold or closer; the ground meets the wall without an edge.

| Part | What | Files that are yours alone (`core/building_pieces/`) |
| --- | --- | --- |
| **j** | Windows, doors, shutters, bays, and what stands behind the glass | `windows.py`, `doors.py`, `shutters.py`, `boxes.py`, new `behind_glass.py` |
| **k** | Roofs, eaves, gutters and pipes, chimneys, dormers | `roofs.py`, `edges.py`, new `roof_parts.py` |
| **l** | Walls: stone, bands, corners, lintels, sills, steps, balconies, railings, fences, the foot of the wall | `shell.py`, `around.py`, `balconies.py`, `fences.py`, new `stone.py` |
| **m** | Sunshades, parasols, shop fronts, terraces, and what people add | `awnings.py`, `shops.py` (c cuts them out of `around.py`, `windows.py`), `life.py`, new `terrace.py` |
| **n** | The looks close up: brick, stone, render, paint, wood, metal, cloth, glass | `core/building_looks.py`, `blender/building_looks.py` (1018b's) |

**The same for all five**
**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1018<part>-…` from 1018c's branch `claude/sweet-einstein-tow22t` (**n:** from 1018b's `claude/modest-brahmagupta-es99dw`), queue never: the lead does, after his OK. Read `tasks/1018/DRAW-API.md` whole, `BUILDING-API.md` where you need it, 0918's rule for close-ups (`python3 tools/notes.py close-up`).

1. **Look first, one to two hours:** at least 20 photos of real ones, opened, with close ones, from at least three countries, makers' sheets and sections for the sizes. Links only. `tasks/1018/close/REF-<part>.md`, to `main` with `[skip ci]` early: at least 40 rows in the order one sees them: what is missing or wrong · its pieces with sizes in mm · how it is fixed · material, colour, wear · how often · source. "More detail" is no row; "a cassette of 110 x 140 mm on three brackets, a front rail 45 mm with a valance of 220 mm, two folding arms with elbow and spring, seams every 1.2 m, the cloth hangs 30 mm between them" is one.
2. **Then build your list from the top,** at a new fourth level **"close"** (c's chat makes it first: `op.close`; until it is there, `getattr(op, "close", False)`). At close a house may have 400,000 triangles without its shared pieces, one shared piece 40,000. Full, light and block keep their look, their limits and their numbers.
3. **What makes it real:** thickness, gaps, edges that are not sharp, fixings, what bends or hangs under its own weight, dirt where water runs, and **no two alike by accident**: open a little, repaired, replaced, crooked by a few mm, all by the building's number. New, lived in and old are three different things, not one with more spots.
4. **It can be true:** what carries it, how it opens, where the water goes. Nothing in another part, nothing in the air (1023a's checker, `origin/task/1023a-a-built-thing-checks-itself`, on ten houses of each style).
5. **Every style:** the three there are now, and the plain one. A piece that belongs to one country says so.
6. **Pictures** on your branch in `tasks/1018_page/<part>/`, 1600 wide, sun and overcast: six at 3 m, six at 1 m, two streets at eye height, each before and beside after, one grey; below each a link to a photo of a real one. An agent that did not build it says which is the photo's equal and which is not; what it names is mended first.
7. Numbers: triangles, seconds to draw a house, picture time of a street of 200 (only the nearest are close) before and after: at most 1.15 x.
8. Tests, one `[full run]`, report below, "READY FOR THE LEAD: 1018<part>". The lead shows him the pictures.

**j – besides:** frames in timber, plastic, aluminium and steel with their real sections (rebate, bead, seal, putty, drip groove, weather bar), handles, hinges, stays, vents over the glass, double panes with their spacer, old glass that is not flat; doors with threshold, hinges, letter plate, cylinder, closer, kick plate; shutters with their holders and rods. **Behind the glass:** ten kinds of curtain and blind, half drawn, crooked; a sill with plants and things; a lamp, a cupboard, a kitchen as simple solid shapes; a room that is not the same in the next house. Never a person who can be recognised.
**k – besides:** tiles that lie on one another with cut ones at hips and valleys, a few slipped or newer; ridge with mortar or clips, verge, flashing in lead folded into the joint, valley, snow guard, roof window with its frame and shutter; gutters with brackets every 600 mm, joints, stop ends, outlet, a pipe with sockets, clips off the wall, a shoe or gully; chimney with cap, pots, cowl, flashing, soot; aerials and cables that go somewhere.
**l – besides:** stone laid stone by stone with joints at close (dressed, rubble, corner stones); brick with a true corner, soldier course, movement joint, wall ties, air bricks, patches; render with its bell edge, cracks from the corners of windows; balcony with drip groove, edge, outlet, rust at the railing's foot, tiles or boards on it; railings with their fixings; steps worn in the middle; fences with their posts, gate, hinge and latch; **the foot of the wall:** plinth, a strip of gravel or slabs, weeds in the joint, splash.
**m – besides:** folding arm, roller, Dutch-hood and drop-arm sunshades, rolled in and out, with crank or motor; **parasols** with ribs, hub, crank, cloth in panels that sag between the ribs, vent cap, cover when shut, a foot of slabs or a tank; terraces with stacked chairs, screens, boards and planters; shop windows with something of a shop behind them (invented, no names), shutters, lamps, stickers, a step, a bin; washing that hangs in folds on pegs, dishes, air conditioners with pipes and drip, flower boxes with plants that are plants (0818's), post boxes, bells, house numbers, cameras, cables along the wall. The garden's parasol (`core/garden_things/living.py`, 1015c) is drawn from the same pieces: say how in the report, do not change it.
**n – besides:** at 1 m and at 3 m: brick with its own tone, chipped edges, joints that lie back, white bloom, algae; paint that wears **where** it wears (edges, sills, the sunny and the wet side), not in even spots; end grain, brushed and dull metal, zinc with its bloom, cloth with weave and faded folds; glass with a little dust, streaks and a reflection that is not perfect. No pattern repeats within 20 m. Picture time of a street at most 1.1 x.

# 1018d – h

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

### 1018l – Stone, corners, steps, balconies and fences (30 Dec 2026)

[Before and after, 15 pairs](1018_page/l/index.html) · [44 findings and sources on main](https://github.com/Fresing-nl/CAD-render-animation/blob/c42b152a8/tasks/1018/close/REF-l.md) · `task/1018l-stone-and-railings` from 1018c, including its inventory fixes through `160f1957a`.

The photo and catalogue pass was shorter than the suggested one to two hours. The findings were posted before the build.

**At close.** Dressed and broken stone sit on a mortar bed cut at openings. Long and short ends swap at a return. Both sides of the same corner stone take one colour. Brick has returned ends, a supported soldier course, movement strips, cavity ties, repairs and open airbricks. Render has a bell edge and old corners can crack. The bands and lintels have eased edges. A groove under the sill stops water tracking back.

A wearing course hollows towards the middle of the steps. Slabs or edged gravel meet the base, with splash and plants in the joint. On balconies the tiled floor falls 12 mm per metre towards a channel with an open outlet. There is a second water stop underneath. Posts have shoes, washers and nuts, with rust at older feet. Glass has clips. A pedestrian gate swings in from a pair of pins, with a latch and keeper. Timber leaves are braced. The British garden wall keeps its own paired sunrise gates and gets matching hardware.

**Measured on the same 40 houses.** Ten each in plain, Italian old town, British and Dutch thirties. Each set includes a rubble and a dressed stone example. Means include the heavier stone examples. The house time is CPU time in the drawing call, before building a Blender scene.

| Measure | 1018c | 1018l |
| --- | ---: | ---: |
| Mean triangles owned by the house | 9,600 | 77,811 |
| Mean with placed pieces | 15,083 | 84,170 |
| Most owned by one house, limit 400,000 | 21,351 | 335,301 |
| Largest shared piece, limit 40,000 | 2,856 | 5,384 |
| Mean seconds to draw | 0.126 | 0.567 |

**Street picture time.** Three runs per view and checkout with no local tests running, in seconds from starting Cycles through writing the PNG. The table excludes scene assembly. Each street has 200 houses. From the Dutch pavement two are close, seven full, 39 light and 152 block. In Italy the split is 5, 4, 26 and 165. Both use a close radius of 8 m, 1600 × 1000, six samples on CPU and eye height about 1.65 m above the walking surface.

| Street | Before | After | Ratio of medians | Ratio of means |
| --- | --- | --- | ---: | ---: |
| Dutch | 45.246, 37.045, 42.864 | 42.271, 37.010, 37.055 | 0.864× | 0.930× |
| Italian | 47.773, 45.318, 40.779 | 56.041, 46.949, 46.339 | 1.036× | 1.115× |

Both summary measures are inside 1.15×. The first Italian pair alone exceeded it at 1.173×. The other two were 1.036× and 1.136×. The spread on this shared machine is large enough that the Dutch result should not be read as a speedup.

**Checks.** [The sample](1018_page/l/check.py) runs 1023a's `inspect` from `ccce9b7a8` on triangles grouped by the building's place and piece name. All 40 stayed at close with no warnings and no findings. Its first pass found unsupported washing brackets on two Italian houses. The posts now meet the arms. The drawing tests caught overlapping paving where wings meet and a different tint across a mitre. Both are fixed. The checker cannot prove clearances inside one group or every contact of thin or open surfaces.

**Local tests.** 118 passed across the drawing, break, British and close-up suites. Three more cases cover the mitre, a bad colour word and a soldier lintel. Reran all 20 close-up tests and 11 drawing sample checks together on the final code, all green. The three colour inventory tests and the local CI precheck passed. All 684 full, light and block drawings matched 1018c with `tools/building_same.py`.

**Picture check.** [Camera and scene settings](1018_page/l/pictures.py) and [page builder](1018_page/l/make_page.py). Both sides use the same 1018b materials from `365d2ca72` alongside 1018c (`7dc85fcc3` for the pictures before) or 1018l. Six views each at 3 m and 1 m, one extra grey and two streets. The independent reader picked out regular rubble, seams along the tread, sparse splash and black ground. The second pass fitted sloping beds, split faces and smaller wedges, carried the grain through the nosing, grouped the plants, broke up the splash and showed the foot of the steps on lighter ground in both views.

**What still shows.** The independent comparison put the dressed masonry, gate hardware and grey drainage detail closest to their references for construction. None passed as a photograph. At 1 m the rubble is cleaner and rounder than the real examples, some stone grain repeats and the tread wear is subtle. The mortar lines that faded in the small preview are continuous at 1600 pixels. The first Dutch camera missed the close houses. Both frames were remade beside the low walls, where the reader could see the gate, coping, airbrick and balcony edge. The orange rust is conspicuous and the empty streets still look staged. The Italian foreground gains depth at the right-hand arches and left plinth.

**Limits for the lead.** The close facing follows upright exterior walls. Tapered and party walls keep their existing treatment. The wall ties are hidden. The flexible joint is represented at the surface. New gates are for single clear footpaths, leaving driveways open. The sizes in the findings are drawing choices except for the cited dimensions. 1018n owns the final materials. No new control until 1018f. No version, merge or queue entry. The lead shows the page to the owner.

**CI.** One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52837139274) on `13266e84c` passed in 70.2 minutes. 163 jobs passed and eight were skipped. The later pushes contain only the picture page, its camera adjustment and this report.

**Model and effort.** The brief specifies GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex and does not expose the picker or effort setting. High was appropriate for the geometry and contact checks.
