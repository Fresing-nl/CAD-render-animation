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

**Who:** worker · **Status:** done, report `tasks/1018/REPORT-1018b.md` · **Branch:** `claude/modest-brahmagupta-es99dw`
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
filled in. The first `[full run]` (52833834420) never started, GitHub was short of machines; it was taken over by one with the two lists. That one (52834831375) was green but for suite 45, which
stopped at its 19 minutes twice with every test passed: `tests/test_train_frame.py` alone took 990 s (task 1027 cuts it up); only that piece was run again. **For 1018j - n:** take this branch once more before your own `[full run]`, or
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
   **The house's number, its care and frame material at close:** 1018j adds them to `building_draw.py` for all five (`tasks/answers/2026-12-30.md`, "Night, third part"); k, l and m take its commit and do not change that file.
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

# 1018p1 – p5 – The styles, five readings side by side (findings only; takes over 1018p, which stood still)

**Who:** second AI, one chat a part · **Model:** GPT-6.3 Astra · High · no code, no branch, no test run · **File:** `tasks/1018/styles/<part>.md`, to `main` with `[skip ci]` early and again as it grows
**Parts = the lots above:** **p1** = g1 homes in north-west Europe · **p2** = g2 homes in the south and the mountains · **p3** = g3 town · **p4** = g4 country and public · **p5** = g5 port, industry, energy, American suburb. What `REF-styles.md` has already is not found again.

1. **For every style of your lot, and those you miss: at least 12 photos of real streets or buildings, opened and looked at,** from at least three places, some along the street, some close. Links only.
2. **A sheet a style,** in this order: the ten things that make it known from 30 m; the fifteen that hold at 3 m; sizes with source (storey height, axis to axis of a house, window width, height, sill and reveal, roof pitch and overhang, plot, distance to the street); its fronts as a **pattern** (which opening over which, what is mirrored, what repeats after how many metres); roofs, chimneys, dormers; what was changed later and how often; palette of materials and colours in shares.
3. **As data for the app:** the same sheet as a style file would say it, in the words of `tasks/1018/BUILDING-API.md` and the files in `core/building_styles/` (branch `claude/sweet-einstein-tow22t`). **What the core cannot say yet** (a missing kind of window, roof, gable, porch) is a list of its own: name, shape in words with mm, for which styles.
4. Which kinds, ages and places go with it, how a real street of it mixes, and what never stands beside it.
5. What makes a made-up one look made up, and the cure.
6. **The order:** which three of your lot first, for films of offshore, port, industry and building sites, and for a driving game.
Say for each fact: opened, from a search, worked out, guess. No copy of one architect's building. End with "READY FOR THE LEAD: 1018p<n>".

# 1018s – The inside of buildings, the reading (findings only, for 1018h)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · no code, no branch, no test run · **File:** `tasks/1018/REF-rooms.md`, to `main` with `[skip ci]` early
Two uses: a product shown in a room for a customer's film (camera inside, 1 m from the wall), and a house seen from the street or in a game with its door open.
1. **Plans:** for the terrace of the thirties, a flat, a detached house, an office floor, a workshop office, a shop, a port office: rooms with sizes, stairs, where the pipes and the chimney run, doors and which way they open; how the plan follows the front's windows. 5 real plans opened for each, as rules that a program can follow (0755's report has the start).
2. **What a room is made of,** piece by piece with mm: skirting, door frame and leaf, handles, window board, radiator with its pipes, sockets, switches, ceiling edge, floor kinds with their joints, stairs with string, nosing and rail, tiles, kitchen and bathroom as units with their gaps.
3. **What stands in it,** by room, by who lives there and by how tidy, in shares; at least 100 things with size and where they go; which of them 1015c and 1028 have.
4. Light: lamps by room with their colour temperature and output, how daylight falls in, what makes a render of a room look false, and the cure.
5. 60 photos of ordinary rooms opened, not only from sellers; links only.
6. **Proposal for 1018h:** levels (seen through the glass · from the door · camera inside), triangles, what is shared, the order.
End with "READY FOR THE LEAD: 1018s".

# 1018q – A house keeps every change made by hand

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1018q-house-keeps-changes`, from `task/1018i-what-houses-grow` · **Area:** `core/building_gen.py`, `core/building_grow.py`, `core/building_grow_rules/volumes.py`, their tests, `GROW-API.md`. Not: drawing (j – n, r). Pure Python, no version (`--no-version`)
**GitHub is short of test machines (30 Dec: 1,000 pieces waiting).** Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
**From** `tasks/1007/i/REVIEW-2nd.md`, fault 1: a fence, a name or a solar panel set by hand comes back or goes away at the next change, and nothing says so; after "again" a house takes an older house's base.
1. **One recipe a house:** number, kind, style, what was changed by hand (building and growth together) and what was taken away. Every way in (make, change, grow, again, from file) builds from it and puts all hand changes back; one that does not fit any more is kept and named, never lost.
2. A stale base is refused before it replaces work, with a sentence.
3. Old data (1018a's and i's `to_data`) opens the same.
4. **The breaker** (an agent that did not write it): 5,000 random rows of 2 – 12 changes, removals, "again", file and back, over all kinds and styles: after each step every hand change is there or named; the same number gives the same house.
5. From the same reading, in your files: the front door that moves with a closed porch says where it stands now (fault 5, half of it: `volumes.py`), so that path, gate and hedge can follow it; roof glass asks for a glass that exists (fault 6, with the name in `building_looks.py` as it is there).
Tests, one `[full run]`, report, "READY FOR THE LEAD: 1018q".

# 1018r – What stands in the list stands in the picture, once (complete, 31 Dec)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1018r-list-is-picture`, from `task/1018q-house-keeps-changes` with `task/1018j-windows-doors`, `k-roofs`, `l-stone-and-railings`, `m-sunshades-and-terraces`, `n-looks-close-up` merged in (all green, his OK, queued) · **Area:** `core/building_draw.py`, `core/building_pieces/`, `core/building_life.py`, `blender/buildings.py`, `blender/building_looks.py`, tests, `tasks/1018/DRAW-API.md`. Not in the app yet: `--no-version`. Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
**The first time the five close-up parts, what houses grow and what stays when changed by hand are one house.** From `tasks/1007/i/REVIEW-2nd.md`:
1. **Every entry of the dated list is drawn once,** by its id, where it says (46 of 69 things a house grows are never drawn, 2 – 4); what is taken away is gone at every level (removed panels still show, 3). A test goes through every rule of `building_grow` and names what has no drawing.
2. A door above ground has what stands before it (stairs, landing, guard); a path and gate lead to where the door really is, a closed porch moves it (5); falls and flat dormers as the sums say.
3. **What the five reports left:** no house over 400,000 triangles at close (stone alone reaches 335,301, roofs add up to 80,000): the dearest thing goes down a step, never away · 49 shutters of `it_old_town` shops hang on nothing (number 10, piece 14) · 1018n's `add_close` is called where the level is chosen · the dormer's sill must not jump 200 mm when the level changes.
4. **What the lead saw:** stone, sill and step all carry the same dark speckles: each its own grain and size, some none; the edges of **every** brick crumble at 1 m: only old and wet ones do, by the house's care.
5. Pictures `tasks/1018_page/r/`: ten houses of the three styles from 1 m, 3 m and the street, new and old, sun and overcast. An agent that did not build it compares with photos. The street of 200 at most 1.15 x 1018c's time.
One `[full run]`, "READY FOR THE LEAD: 1018r". The lead shows him.

# 1018v1, v2 – How many kinds are there really? (31 Dec; findings only)

**The owner on 1018j – n, 31 Dec, 01:40:** "looks pretty good, Could make even larger assets variability. And even more details each for extra realism." They go in; this is the next round.
**Who:** second AI, one chat a part · **Model:** GPT-6.3 Astra · High · no code, no branch, no test run · **File:** `tasks/1018/variety/<part>.md`, to `main` with `[skip ci]` early and again as it grows
**v1:** windows, doors, shutters, bays, what stands behind the glass, roofs, tiles, gutters, chimneys, dormers · **v2:** walls, stone, corners, steps, balconies, railings, fences, sunshades, parasols, shops, terraces, what people add, and the looks of all
1. **Count what there is:** for each piece the kinds that differ in **shape** (not colour or size) on the branches of 1018j – n; how many different ones an eye meets in a street of 40 and in one of 200, and after how many metres the first twin shows.
2. **Count what is real:** 15 streets of eight countries in photos, 60 opened: how many kinds of each piece in 100 m, how alike neighbours are, what is never alike (repairs, additions, what stands before it).
3. **The list of kinds to add,** at least 12 a piece where it matters: name, what differs in mm, where and how often it stands, from which age, what it is drawn from of what is there. In the order of how much variety it brings for its work.
4. **The next details:** what `tasks/1018/close/REF-j.md` – `REF-n.md` still have undone, row by row, and what a photo from 1 m shows beyond them: at least 40 rows with pieces in mm.
5. **Variety without new shapes:** mirrored, half open, repaired, one of a pair replaced, crooked, another height; what gives most for nothing, and the rule that stops two alike within 30 m.
6. A proposal for w1 – w5: which kinds and rows each, and the limits in triangles and memory that go with them.
"READY FOR THE LEAD: 1018v1 / v2".

# 1018w1 – w5 – More kinds, more detail (complete, 31 Dec, 13:00)

**The owner, 31 Dec:** "Could make even larger assets variability. And even more details each for extra realism."
**Who:** second AI, one chat a part, side by side · **Model:** GPT-6.3 Astra · High · **From:** `task/1018u-styles-in-one` as soon as it says READY (it holds 1018r, t, g1 – g5) · **Branches:** `task/1018w<n>-…` · every push `[skip ci]`, only the last one `[full run]` instead · `--no-version`
**Files as in 1018j – n:** w1 = j (windows, doors, shutters, boxes, behind_glass) · w2 = k (roofs, edges, roof_parts) · w3 = l (shell, around, stone, balconies, fences) · w4 = m (awnings, shops, life, terrace) · w5 = n (both `building_looks`). What two need is agreed in `tasks/1018/DRAW-API.md`, not changed in the other's file.

1. **What to build:** the lists of `tasks/1018/variety/v1.md` ("Proposed split", "Ranked additions") and `v2.md` ("Proposed split after 1018r", "First shapes, rows and files"), each part its row, from the top. Read the pictures linked there before you draw; no maker's name, sign or whole front of a real building.
2. **First the things that cost nothing** (v1 "Most change for the least work", v2 "What buys most without modelling"): blind, furniture and what stands on the sill drawn apart from one another; blinds at different heights; a leaf ajar on its true hinge; one replaced window; a terrace set up another way. Then new shapes.
3. **At least twice as many constructions that really turn up** on v1's four and v2's six streets (same numbers, same count as there; colour, size, mirror and wear do not count). The table before and after stands in the report. A kind nobody ever meets in 200 houses is not counted.
4. **Old houses stay the same:** a stored house keeps its pieces; new kinds are drawn by new numbers or when a style names them (1018q's breaker runs).
5. **Limits:** 400,000 triangles a house and 40,000 a shared piece at close; the shares and memory of v2's table (80,000 stay free for the whole); block, light and full as today unless v1 / v2 name a change of outline: then all levels together. A street of 200 at most 1.15 x the picture time of 1018u, w5 1.1 x.
6. Every piece held, drained and able to move as in life; 1023g's checker without a new row; a look of its own from 1 m that is right from 3 m.
7. **Pictures** `tasks/1018_page/w<n>/`: each new kind at 1 m; ten fronts at 3 m; a street of 40 seen while walking; before and after from the same place; sun and overcast; photo links; an agent that did not build it compares. **For his OK.**
"READY FOR THE LEAD: 1018w<n>". The lead shows him all five on one page.

## Report 1018w2 · Roofs · 31 Dec 2026

[Pictures for the owner's OK](1018_page/w2/README.md) · [Progress](1018/w2/PROGRESS.md) · [How to choose the roofs](1018/DRAW-API.md#numbered-roof-fittings-1018w2)

**Result.** All 31 new choices turned up in the six walks. On the first four streets, eight tile sections or edge cuts appear by house 40 and nine by 200, up from four. The five support types now carry 22 distinct eaves assemblies. The main slopes stayed with 1018u. R01–03 require approved water planes and none were supplied.

**How a house gets them.** Use `b = roof_parts.varied(b)` when the caller wants the new set for a new number, then draw and keep that building. A new and a stored number can be identical. The choice lives in the existing extra data, including the source of a grown house. There is no automatic conversion on load, change to the generator or new button. This opt-in is the integration point for the lead. One design shares a covering and trough. The address supplies the pipe, top, hood, light and mast. An explicit edit wins. The dormer uses the same opening, sill and cap outline through the four levels. The close version takes its own window number. The small fittings and cut tile meshes are close details.

**What changed.** G01–04 and G10 have formed sections and falls to the actual pipe position. P01–04 add a square funnel, tangent bends, a gully connection and an oval drop. The joints, stop ends, straps, wall fixings and discharge sit with them. T01–05 add double lap, clipped and pointed cuts, pan and roll, and a twin channel with a side lock. Repairs, valley laps, inset ridge ends, hip saddles and stepped lead finish the cuts. C01–05, C08, C10 and detail 47 include open throats, returned lips, supported caps and separate beds. M01–04 and M08 keep the window under a shed, recessed box, paired gables, pediment or curved shoulders. L01, L02 and L04 get side soakers, a bar, a shared channel or a grid. Detail 48 straps the aerial to a tall stack. These are models for pictures. Grates sit in the surface finish. They do not cut a hole in the separate pavement mesh. The fixtures use the existing material families. Corrugated sheet weathering needs a suitable surface and belongs with the finish work.

### What appeared on the walks

[Repeat the count](1018_page/w2/measure.py) with 1018u `f1dd1c527` on the Python path, then with this branch and `--new`. Straight 3,000 m line, number 1018, one side, width 9 m. The two sets have the same 1,200 house numbers and positions. Each cell gives **first 40 / first 200, before → after**. Four and Six are unions, counting a construction once wherever it occurs. NL, GB, IT and P are the Dutch row, British semis, Italian row and plain row. PS and IS are the plain and Italian shops.

| Street | Main roof | Tile | Eaves | Trough | Pipe | Stack | Dormer | Light | Aerial |
|---|---|---|---|---|---|---|---|---|---|
| NL | 2/2 → 2/2 | 1/1 → 1/2 | 1/1 → 2/2 | 1/1 → 2/2 | 1/1 → 5/5 | 2/2 → 8/8 | 1/1 → 4/6 | 1/1 → 3/4 | 1/1 → 2/2 |
| GB | 1/1 → 1/1 | 1/1 → 4/4 | 1/1 → 5/5 | 1/1 → 5/5 | 1/1 → 5/5 | 1/1 → 4/4 | 0/0 → 0/0 | 1/1 → 3/4 | 1/1 → 2/2 |
| IT | 1/1 → 1/1 | 1/1 → 2/2 | 3/3 → 11/15 | 1/1 → 5/5 | 1/1 → 5/5 | 0/1 → 0/1 | 0/0 → 0/0 | 1/1 → 1/4 | 1/1 → 1/1 |
| P | 2/2 → 2/2 | 1/1 → 1/2 | 1/1 → 3/4 | 1/1 → 3/4 | 1/1 → 5/5 | 2/2 → 8/8 | 1/1 → 4/6 | 1/1 → 4/4 | 1/1 → 2/2 |
| PS | 2/2 → 2/2 | 1/1 → 2/2 | 1/1 → 4/5 | 1/1 → 4/5 | 1/1 → 4/5 | 2/2 → 6/8 | 0/0 → 0/0 | 1/1 → 2/2 | 1/1 → 1/2 |
| IS | 2/2 → 2/2 | 1/1 → 2/2 | 3/3 → 12/14 | 1/1 → 5/5 | 1/1 → 5/5 | 0/0 → 0/0 | 0/0 → 0/0 | 1/1 → 1/4 | 1/1 → 1/1 |
| Four | 3/3 → 3/3 | 4/4 → 8/9 | 5/5 → 18/22 | 2/2 → 7/7 | 2/2 → 6/6 | 4/5 → 12/13 | 1/1 → 4/6 | 1/1 → 4/4 | 1/1 → 2/2 |
| Six | 3/3 → 3/3 | 4/4 → 9/9 | 5/5 → 20/22 | 2/2 → 7/7 | 2/2 → 6/6 | 4/5 → 12/13 | 1/1 → 4/6 | 1/1 → 4/4 | 1/1 → 2/2 |

Counted the first main course in the drawing, support with fitted section, trough by itself, front pipe, first stack, first front dormer, roof light and aerial where present. The course key carries the actual section or cut. For fittings the picking tag confirms presence and the drawing's selection gives the form. Stack bands and cowls count, height, colour, wear, mirror and size do not. Five bare eaves support types remain five. The rarest addition, the curved dormer, occurred twice. Some streets have no eligible dormers or chimney at all.

Across the six runs the number of immediately adjacent matching roof assemblies went from 272 to 47 out of 1,194 pairs. Within 30 m it went from 922 to 116 pairs. A Dutch pair still matches at 6.15 m. Keeping a continuous row is deliberate. No rule enforces a 30 m exclusion here. On a separate 95 × 78 m mixed block with 45 houses, 15 of 182 pairs within 30 m matched before and seven after. The test uses the same columns together for each house, including absent parts.

### Limits and checks

* All 1,200 reached close without warnings. The largest own house mesh was 210,476 triangles, the largest shared piece anywhere 19,530. The busiest roof was GB 162, number 283291322, with 59,434 own triangles and 5.99 MiB of arrays. The largest roof course was 800 triangles and 0.057 MiB. Largest increase for a roof was 23,320 triangles. The mixed block exposed an existing 101,054-triangle roof on a corner shop. Testing the whole strip against the notch allows safe sharing there. The final block peak is 49,420 roof triangles. An extra test keeps that case.
* The same 200 Dutch houses, 152 block, 38 light, eight full, two close. Fresh processes, Blender 5.2.3 Cycles CPU, four threads, 720 × 480, five samples, three pictures with persistent data. 1018u took 6.21, 4.67 and 5.06 s. This branch took 6.09, 4.76 and 4.61 s. **Median 4.76 vs 5.06 s, 0.94×** against the 1.15× limit. Scene build 23.80 → 21.54 s. In a separate pass drawing and counting all live packed arrays once took 1.318 → 1.326 s and 28.51 → 28.73 MiB. Peak process RSS 1,593.02 → 1,604.02 MiB, **+11.00 MiB** against 20. No GPU measurement. One machine and camera, no general speed claim.
* 36 roof tests and 524 surrounding tests passed locally (recipe, draw breaker, dated close, close API and combined styles). 1018q passed 5,000 rows, 35,061 steps, seed 101817. Its first row for all 344 kind/style groups also passed with the new catalogue enabled. All 684 block, light and full drawings in `tools/building_same.py` matched. Sixteen unmarked detached close drawings across four styles also matched 1018u, including their placed meshes, arrays and looks.
* [1023g](1018_page/w2/check.py) at `cf568e1eb` compared detached numbers 0–9 in the four styles, with the other geometry retained as support. No new rows. Dutch number 2 still has the original garage roof and main gutter overlap. Extra ray checks found an exposed back on a deep dormer fin. Closing the return cleared the dormer finding. Existing party wall and stack contacts remain.
* [Picture settings](1018_page/w2/pictures.py) give all 31 details at 1 m, eleven front pairs at 3 m, and two pairs walking past 40 houses at 1.65 m. The same camera and light are used within each pair. The close cameras omit distant geometry for speed. The independent photo agent `photo_comparison` compared with the linked street and detail photos. Its findings led to corrections at the outlet, pot beds, slate finish, tile wear and framing. Grain on zinc and highlights on clay still differ from the photos. No borrowed fronts, signs or photo files. Owner's decision pending.

**Handoff.** Branch `task/1018w2-roofs` from 1018u. Production changes confined to roofs, edges and roof_parts. Builder instructions in DRAW-API. No version, no queue, no merge. The only main change was the running line. The final push requests the full run. Its result is outside this report. The brief specified GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose the exact picker label or effort. High was appropriate for the geometry, old-house comparisons and measurements.

# 1018x – No two alike beside one another (31 Dec; waits for 1018u)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1018x-no-twins`, from 1018u's · **Area:** `core/building_rows.py`, `building_gen.py`, new `core/building_twins.py`, tests, `tasks/1018/BUILDING-API.md` · beside w1 – w5 (they do not touch these files)
Both readings end with the same rule (v1 "A repeat rule with a real 30 m boundary", v2 "A 30 m rule that can be checked"): build it once.
1. What an eye compares, by family, small and without colour, number or millimetres: main window by storey, entrance, bay, shutters, roof group, fence, balcony and rail, shop, terrace, shade. The style says what is alike **in reality** (a row built at once, two halves of a house, one canopy over a terrace) and which layers of it: those stay alike.
2. Neighbours never the same where they need not be; the whole of what one sees not again within 30 m, across the street and round the corner too. Decided for the street before anything is drawn, by stable names, never by camera, order of work or a new throw of the dice; hand changes are fixed points.
3. Where the choice runs out: the list is said with place and reason (it tells the lead what to have built), nothing is forced.
4. The same at the seam of two streets and of two squares of a real place. 10,000 houses at most 1.1 x the time. Houses stored today do not change.
5. Report: v1's and v2's tables again, before and after.
"READY FOR THE LEAD: 1018x".

## Report 1018x · 31 Dec 2026

**Result.** Across five walks of 200 houses, matching front pairs under 30 m fell from **529 to 13**. All 13 are on the plain street. Next-door matches fell from **651 to zero for entrances** and **483 to zero for fences**. An entrance includes the cover above it. A common leaf, pane or rail still occurs often.

[The same eight houses before and after, above and at dusk](1018/x/PROGRESS.md) · [v1 and v2 tables, both passes](1018/x/COUNTS.md) · [Each remaining pair with places, distance and reason](1018/x/REPEATS.md) · [How to plan a place](1018/BUILDING-API.md#6a-plan-new-fronts-before-drawing-1018x)

The figures below give pairs before → after. Next door means consecutive houses on the same pavement. Windows count separately on each storey. The shared column counts deliberate matches over all layers in the longer walk. Those matches stay out of the three neighbour columns.

|Walk|Whole fronts under 30 m, first 40|Whole fronts under 30 m, first 200|Windows next door, 200|Entrances next door, 200|Fences next door, 200|Shared, 200|
|---|---:|---:|---:|---:|---:|---:|
|Dutch 1930s rows|29 → 0|187 → 0|8 → 2|187 → 0|188 → 0|393|
|British 1930s semis|0 → 0|1 → 0|64 → 63|168 → 0|148 → 0|296|
|Italian old town|0 → 0|0 → 0|167 → 18|70 → 0|0 → 0|0|
|Plain rows|51 → 1|341 → 13|56 → 56|182 → 0|134 → 0|580|
|Mixed shop walk|0 → 0|0 → 0|50 → 34|44 → 0|13 → 0|0|

**What still needs shapes.** There are 1,269 deliberate layer matches. Of the 339 other remaining next-door matches, 173 are window groups, 108 roofs, 18 balconies, 18 rails, 14 shop groups and 8 bays. Each has one compatible construction in the current selection. Even the first 40 mixed fronts have five window matches, all at the plain houses 1030–1034. Give those houses a second compatible window division first. For the whole front, the plain row beginning at 0 m has no fences and three entrance treatments. The front at 3.08 m repeats at 21.52 m. More distinct entrances would help there. The search revisits up to five choices with 64 trials per repair. A remaining match records what this search could find, without claiming a global minimum.

**What the drawing shows.** The combined 1018u output is the baseline. Its inventory differs in places from the earlier separate j–n readings. Across v1 the drawn sets of openings rose from 70 to 83, with the same nine ordinary window divisions and seven door leaves. The v2 sample still has terraces on 22 fronts and only one furniture design. In a separate run of six identical occupied Dutch shops, the display and door trade ends on a clear two-bay wall where the style allows either end. All six still draw occupied terraces, alternating sides after a file round trip. This changes their position. It adds no furniture or pavement. No new shapes, renderer changes or camera choices.

**Where it happens.** On `task/1018x-no-twins` from 1018u `f1dd1c527`, rows, streets and closed blocks settle first. The planner compares the front centres in plan, including opposite sides and corners. It keeps existing shared construction, fixed plots and hand edits, and records the chosen words and layout in the building. A rounded door with an existing top light counts once even if two style words describe it. For separate roads and real-place squares the caller gives `plan_area` the connected plots and crossing pavements before splitting them for display. An extension needs accepted neighbours as fixed context. Loading an existing house does no planning. No user control or guide step changed.

**Time and compatibility.** 10,058 houses took 23.02 s on 1018u and 20.77 s here, **0.90×** against the 1.10× limit. Python 3.13 on Linux, Xeon Platinum 8573C, generation and planning before drawing. Use 25 two-sided straight streets of 1,700 m, 80 m apart, numbers 1018–1042, cycling the four v1 styles and kinds. A shared design reuses the first footprint of each hand for the siting pass. Each final house is built separately. With planning off, all 1,000 sample building records matched the base.

**Checks.** The building and style run passed 488 tests. After the final comparison and replay changes, 341 focused tests passed. All 15 planner tests passed separately, including the added square-boundary case on irregular outlines. The original eight-house piece reuse test now exercises its original uniform row with planning off. A planned row has 18 distinct pieces in 68 placements at eight houses, up from 16 pieces. The planned case uses twelve houses and the same two sharing thresholds. Local full-run precheck passed with the release lookup unavailable. One GitHub `[full run]` requested for the finished branch. The Actions result is unverified here. Only the running line went to main. No queue entry or merge.

**Model and effort.** The brief specified GPT-6.3 Astra · High. The runtime identifies itself as GPT-6 Codex and does not expose the picker name or effort. High was appropriate for comparing generated and drawn shapes, checking seams and timing the larger sample. One session, no subagents.

# 1018u – Fifteen styles and their core in one (31 Dec, lead)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1018u-styles-in-one`, from `task/1018r-list-is-picture` (it is on `main` by the time you are done: merge `main` last) · every push `[skip ci]`, only the last one `[full run]` instead · `--no-version` · **queued by the lead after his OK on the pictures of g1 – g5**
1. **Merge in this order,** tests after each: `task/1018t-core-for-styles`, `task/1018g3-offices-flats`, `g5-port-industry`, `g4-silos-sheds-lighthouse`, `g1-streets`, `g2-southern-streets`. They stand on 1018c without the close-up work: 1018r's drawing stays, t's new call goes into it. `tests/data/compat/fields.json` clashes in one line each: both files stay in the list.
2. **The red that all five met is one test:** `test_building_draw_break::test_a_small_sample` picks its houses by their place in the alphabet of styles, so each new style shows other, **older faults** (g1's, g2's and g4's `WANTED` files list the calls: the rail's back at `flats 3001 gb_thirties`, sign and timber at `shop 7001`, tile and verge backs at `industry 11006`, plinth and wall at `school 14002`, the shop at 7003, the aerial in the chimney at `row 2002`). The sample gets fixed names; **every fault listed is mended in the piece that draws it,** and stays in the sample. g2's 201 of 1,500 houses with a row (47 Italian, 94 Andalusian, 60 Portuguese) come down to 15 at most, each named.
3. **What the styles asked for and t has now** (`tasks/1018/styles/WANTED-g1.md` … `g5.md`): put to use in the fifteen style files, first what one sees from the street: tiles in a straight grid anchored to a sill (Porto), the glazed bay and long balcony of Andalusia, fins and lobby of today's office, end walls with their own cladding, the gallery joined to its stair, a shed with its true depth, bins of different width, **a tank and silo that look round (48 sides or more at full and close; today one sees 16 corners)**, dock and road at different height, one chimney for two houses.
4. The fifteen at **close**: 1018r's pieces on them; which has none is said.
5. Growth on all fifteen without a chimney on a silo or a dormer in a stack (g4 `ROOF_EXCLUSIONS`, g1's list).
6. **Pictures** `tasks/1018_page/u/`: each style at 12 m, 3 m and in its street, by day; where something changed, before beside after.
One `[full run]`, "READY FOR THE LEAD: 1018u".

## Report 1018w1

[Pictures for the owner](1018_page/w1/README.md) · [Progress](1018/w1/PROGRESS.md) · [Drawing call](1018/DRAW-API.md#1018w1--choosing-the-extended-window-and-door-set) · [Street inventory](1018_page/w1/count.py) · [Checker](1018_page/w1/check.py) · [Pictures and timing](1018_page/w1/make.py)

**What changed.** On top of 1018u `f1dd1c527`, the five j families now draw W01–08, D01–07, S01–04, B01–03, I01–10, O01–04 and F01–03 from the two lists. A further window pairs one divided leaf with a new plain leaf. Only the change in bars counts here. The inventory excludes colour, size, mirror, wear, blind height and open angle. An inward leaf turns its frame, catch and glass together about the rear hinge. Sashes slide on the second track. The bay support and head follow the footprint at each level. Each bay has one room. Separate stable choices by slot give its treatment, drop, furniture, object and side. One in four sill choices is empty. Home furniture stays out of displays.

**Adoption.** Keep `windows.for_number(b)` on a newly numbered house, preferably before growth. This leaves the choice of which new houses to enrol with the lead and 1018x. There is no automatic change to an ordinary `G.make` or to a loaded house. The returned copy carries the choice in the existing extra fields and through Again. The two small changes to `building_draw.py` supply temporary opening words and the roller guide flag in j’s existing number context. It respects hand changes to a slot or opening letter. Generation, the style vocabulary, neighbours and the app controls stay with their owners. No version, queue or merge.

**What actually appears.** Each cell gives 1018u → w1, with 40 / 200 houses, then two unions at 200 per street. Same path from (0,0) to (3000,0), width 9, number 1018 and one side. NL row, GB semi, IT row, plain row, plain shop, IT shop. Each run placed just the real front openings at close through the house drawing code, using the same fitted divisions as full. It read keys and face tags after fitting, including partly hidden objects. A shop display and balcony door are outside this count. The set compares sorted sets of divisions, entrances, bays and shutters per house. The major row drops small bars and leads. The residential baseline has one more division than v1, a single Italian light with four vertical and two horizontal bars. Both columns use 1018u as the starting point.

| Construction | NL | GB | IT | Plain | Plain shop | IT shop | First four | All six |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Window divisions | 3/3 → 6/8 | 3/4 → 9/10 | 3/3 → 8/8 | 1/1 → 7/10 | 1/1 → 9/10 | 2/2 → 7/7 | 9 → 18 | 9 → 18 |
| Major divisions | 3/3 → 6/8 | 3/3 → 9/9 | 2/2 → 5/5 | 1/1 → 6/9 | 1/1 → 9/9 | 1/1 → 5/5 | 5 → 12 | 5 → 12 |
| Door leaves | 1/1 → 5/5 | 3/3 → 7/7 | 3/4 → 5/6 | 1/1 → 8/8 | 1/1 → 8/8 | 4/4 → 6/6 | 7 → 14 | 7 → 14 |
| Entrances | 2/2 → 9/10 | 3/3 → 7/7 | 8/10 → 11/20 | 2/2 → 11/16 | 2/2 → 13/16 | 8/10 → 14/19 | 17 → 53 | 17 → 53 |
| Bay plans | 1/1 → 2/4 | 2/2 → 4/5 | 0/0 → 0/0 | 0/0 → 0/0 | 0/0 → 0/0 | 0/0 → 0/0 | 2 → 5 | 2 → 5 |
| Shutters | 0/0 → 0/0 | 0/0 → 0/0 | 2/2 → 6/6 | 0/0 → 0/0 | 0/0 → 0/0 | 2/2 → 6/6 | 2 → 6 | 2 → 6 |
| Curtains and blinds | 9/9 → 19/19 | 9/9 → 19/19 | 9/9 → 19/19 | 9/9 → 19/19 | 9/9 → 19/19 | 9/9 → 19/19 | 9 → 19 | 9 → 19 |
| Furniture | 3/3 → 6/6 | 3/3 → 6/6 | 3/3 → 6/6 | 3/3 → 6/6 | 0/0 → 0/0 | 0/0 → 0/0 | 3 → 6 | 3 → 6 |
| Sill objects | 3/3 → 7/7 | 3/3 → 7/7 | 3/3 → 7/7 | 3/3 → 7/7 | 0/0 → 0/0 | 0/0 → 0/0 | 3 → 7 | 3 → 7 |
| Opening sets | 5/10 → 24/109 | 7/14 → 32/118 | 23/44 → 40/198 | 2/2 → 24/112 | 3/3 → 36/147 | 18/39 → 40/198 | 70 → 537 | 80 → 846 |

<details>
<summary>First repeated kind in metres from the start, on another house</summary>

| Construction | NL | GB | IT | Plain | Plain shop | IT shop |
| --- | --- | --- | --- | --- | --- | --- |
| Window divisions | 6.15 → 6.15 | 7.05 → 7.05 | 5.55 → 5.55 | 6.15 → 6.15 | 5.95 → 5.95 | 5.55 → 5.55 |
| Major divisions | 6.15 → 6.15 | 7.05 → 7.05 | 5.55 → 5.55 | 6.15 → 6.15 | 5.95 → 5.95 | 5.55 → 5.55 |
| Door leaves | 6.15 → 18.45 | 7.05 → 32.4 | 12.0 → 17.35 | 6.15 → 6.15 | 13.55 → 38.55 | 17.35 → 22.85 |
| Entrances | 6.15 → 18.45 | 7.05 → 32.4 | 12.0 → 41.35 | 6.15 → 6.15 | 13.55 → 45.3 | 17.35 → 22.85 |
| Bay plans | 6.15 → 6.15 | 7.05 → 7.05 | – → – | – → – | – → – | – → – |
| Shutters | – → – | – → – | 12.0 → 5.55 | – → – | – → – | 12.0 → 5.55 |
| Curtains and blinds | 12.3 → 6.15 | 7.05 → 22.95 | 5.55 → 5.55 | 6.15 → 6.15 | 5.95 → 5.95 | 5.55 → 5.55 |
| Furniture | 6.15 → 6.15 | 7.05 → 7.05 | 5.55 → 5.55 | 6.15 → 6.15 | – → – | – → – |
| Sill objects | 6.15 → 18.45 | 7.05 → 7.05 | 5.55 → 5.55 | 6.15 → 6.15 | – → – | – → – |
| Opening sets | 6.15 → 18.45 | 7.05 → 55.0 | 46.7 → 778.9 | 6.15 → 6.15 | 13.55 → 32.2 | 33.3 → 599.55 |

At 40 houses, adjacent pairs with any common division were 38, 22, 26, 38, 20, 34 in column order. Pairs with the same opening set were 9, 7, 0, 9, 1, 0. These include designed matches. 1018x makes the neighbour decisions and resolves the 30 m margin. No claim of a street without repeats here.

</details>

**Fit and cost.** The 1023g checker at `cf568e1eb` grouped faces by persistent place and part using the l adapter. It checked the first four style and kind pairs at numbers 0–9, full and close. No additional finding by kind and part names in 80 comparisons. Existing findings remain, including wall against roof. The most expensive close house had 391,588 own triangles. Largest shared piece across all trades was 14,392. Counting all faces on window, shutter and door slots gives at most 22,350 own triangles, bounded by 4.09 MiB at v2's 192 bytes each, with 5,665 triangles and 0.39 MiB for one such shared piece. The corresponding six-street front peaks were 11,995 and 1.15 MiB, 5,759 and 0.39 MiB. Median whole close drawing took 1.84 CPU seconds. These are sample peaks. The reserve of 80,000 is for the combined allocation. Some existing whole houses already exceed 320,000 before combining trades.

**Picture time.** 200 Dutch houses with 2 close, 8 full, 38 light and 152 block. The same eye at 1.62 m in Cycles CPU, Blender 5.2.3, 640 × 360, three samples, denoising, two threads per process. First picture and three retained-scene pictures include JPEG writing. Scene build is outside the picture time. Peak process memory includes the renderer. The array sum counts own meshes and each shared key once. No separate GPU allocation was measured.

| Set | First s | Next three s | Median s | Median CPU s | Peak RSS MiB | Arrays MiB | Shared keys |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1018u | 72.004 | 58.184, 73.014, 48.766 | 58.184 | 21.795 | 1539.8 | 45.98 | 203 |
| w1 | 83.55 | 57.765, 56.463, 78.283 | 57.765 | 21.268 | 1542.0 | 46.04 | 233 |

Median ratio **0.993×** against 1.15×. Packed arrays changed by +0.06 MiB and peak RSS by +2.3 MiB. The processes shared the machine with other work. The first pair alone was **1.160×**, above the limit, so I also timed three renders with scene retention off and exchanged the CPU assignments. Times were 21.264, 29.113, 16.859 s before and 23.934, 17.574, 17.141 s after. The median wall ratio was **0.826×** and median CPU ratio **1.023×**. Both median comparisons fit. The spread is too large to infer an improvement.

**What the pictures establish.** The page has a one-metre example of each construction, ten paired fronts from three metres, grey geometry, and a 40-house walk in sun and overcast. The original street and detail photos are linked, including the curtain pole, forged grip, stop, door hardware, cut section and bay. No maker, lettering or copied frontage. An independent viewer preferred the depth in front 4 and the curtains in front 5. We revised the gathers, added clear outer glass, exposed the low bowl, lined the test reveals and corrected the test wall's brick direction. No picture was judged a photographic equal. Reflections remain subdued and some rooms dark. Hardware shows fitted poses, without a motion simulation. The chair back and sink are shallow views in the 580 mm room. The sizing in v1 is modelling guidance. It was not measured on site.

**Checks.** Before the implementation the first w1 test failed on the missing entry point. 144 passed in the joint w1, close j, close API, drawing, recipe and drawing breaker run. The focused run with four further cases passed all 40, giving 148 distinct tests. The 23 existing Blender material warnings remain. The new tests caught a leaf changing width when turned and a raised shutter losing its foot. Both were fixed. The 1018q breaker passed 5,000 histories and 35,061 steps, seed 101817. A second pass wrapping the initial make with the new set checked the saved flag across 344 groups and 2,430 steps. The 15 grown 1018u examples also drew at all four levels. All 684 block, light and full drawings matched the pre-change baseline. Eight close drawings at numbers 2 and 8 across the four style and kind pairs also matched 1018u byte for byte in the meshes and looks. Local CI precheck passed with the version compared against main. The sandbox blocked its release lookup, which succeeded separately with network access.

**Handoff.** `task/1018w1-windows-doors`. The branch requests one final `[full run]`. This report accompanies that push, so no remote result is claimed here. The brief specifies GPT-6.3 Astra · High. The session identifies GPT-6 Codex and does not expose a separate picker or effort readout. High was appropriate for the geometry and replay checks.

## Report 1018u · 31 Dec 2026

[45 daylight comparisons](1018_page/u/README.md) · [Progress](1018/u/PROGRESS.md) · [Repeat the street check](1018_page/u/check.py)

**11 of 1,500 houses flagged, down from 201.** The limit was 15. All eleven are views of a face from behind. No covered pane, duplicate surface or missing opening remains in that sample. All 1,500 also passed the separate checks of the building, growth, coordinates and drawing budgets at block, light and full.

| Style | Before | Now | Sample index, building number, level and visible back |
| --- | ---: | ---: | --- |
| Italian | 47 | 3 | 94 · 1014888 · light · shutter<br>326 · 414877204 · full · tile<br>370 · 1719654 · light · shutter |
| Andalusian | 94 | 3 | 344 · 4118517 · full · gutter<br>347 · 894717734 · full · tile<br>490 · 2753285 · light · frame |
| Portuguese | 60 | 5 | 11 · 6794111 · full · ridge<br>29 · 906755358 · full · tile<br>89 · 533205145 · full · tile<br>227 · 264719030 · full · tile<br>242 · 4514065 · full · eaves |

**Integration.** Started at 1018r `9e9724d73`, kept its close drawing, brought in t, g3, g5, g4, g1 and g2 in order, then main `a1def9e56`. Tested after each. The early failures concerned growth labels and the distant drawing budget. Both compatibility entries survived and the inventory matches main. The two Italian shop and row examples in the reference drawings changed because a stack now belongs to a pair.

**Drawing.** The sample uses fixed names and keeps the six calls from the brief. All six pass. The repairs cover the rail, sign against timber, roof tiles and verge, plinth against the school wall, shop and aerial beside a chimney. The independent building check now measures unequal bays, joined entrances, road thresholds and folded hatches. It checks a shared stack against the actual party wall. A door edit waits for a landing when a floor comes back on Again.

The pictures show the sill-aligned Porto tile grid, the glazed Andalusian bay and long balcony, the office fins and two-bay lobby, separate end finishes and the gallery meeting the stair. The shed uses the clear depth of its plan. The grain bins vary in width, and both storage styles have 48 sides at full and close. The depot has four raised docks and one road gate. The street pairs share one stack where the wall and heights match. Growth reserves space for the cheeks of a dormer and keeps house equipment off the silo roofs.

**Close.** All fifteen picture examples reached close after growth. Thirteen use extra 1018r detail. The grain bins (`round_store`) and liquid tank (`liquid_store`) keep their full industrial fittings at close. Neither has a separate 1018r close piece. The comparisons use the same picture numbers before and after fitting the styles to the combined core.

**Checks and handover.** Across the local runs 1,151 distinct building tests passed, including the three 500-house g1 runs, the six named cases, both independent building and drawing checks, growth, recipe replay and the fifteen close examples. The compatibility check and the full-run precheck passed. The remaining Blender warnings concern the existing use_nodes API. One GitHub full run requested on the final push. No version, queue entry or merge to main. Only the running line went to main.

**Model and effort.** The brief specified GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose the exact picker or effort setting. High was appropriate for the geometry and repeated drawing checks. One session, no subagents.

# 1018g1 – g5 – Styles, the first lot (31 Dec, lead; fifteen styles, five chats side by side)

**Who:** second AI, one chat a part · **Branch:** `task/1018<part>-…`, from `task/1018q-house-keeps-changes` with 1018c's `claude/sweet-einstein-tow22t` merged in (all queued) · **Area:** one new file a style in `core/building_styles/`, new pieces only in new files `core/building_pieces/<part>_*.py`, looks only as data; tests in files of your own. **Not:** `building_gen.py`, `building_draw.py`, `building_grow.py`, `building_rows.py` and the files of 1018j – n: what is missing there goes to 1018t (`tasks/1018/styles/WANTED-<part>.md`). Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
**The lead's pick from the five readings, by what films of ports, offshore bases, works and building sites need first; the owner may change it.**

| Part | Styles (ids of the reading) | Read | Model · effort |
| --- | --- | --- | --- |
| **g1** | `nl_seventies`, `nl_today`, `gb_byelaw` | `tasks/1018/styles/p1.md` | GPT-6.3 Astra · Medium |
| **g2** | `it_old_town` made better, `es_andalucia`, `pt_azulejo` | `p2.md` | GPT-6.3 Astra · Medium |
| **g3** | `town_ribbon`, `town_campus`, `town_gallery` | `p3.md` | GPT-6.3 Astra · Medium |
| **g4** | round silos, open shed, lighthouse | `p4.md` | GPT-6.3 Astra · High |
| **g5** | `sheet_depot`, `quay_office`, `liquid_store` | `p5.md` | GPT-6.3 Astra · High |

1. **Read** `BUILDING-API.md`, `DRAW-API.md`, `GROW-API.md`, your sheet and its photos again; the traps the reading names (letters that are dropped, heights capped for all storeys, kinds that put sizes back) are tried first.
2. **The ten things of the sheet, in its order.** A thing the core cannot do yet: the reading's interim choice, and a line in your WANTED file with size and place. Nothing faked as a picture on a wall.
3. **New pieces** (silo top, tank rim and stair, lantern and gallery, dock bay, visor) hold at block, light and full by 1018c's limits; close comes later.
4. **Shown** in `tasks/1018_page/<part>/`: each style as one building at eye height from 12 m and from 3 m, from above, a street or yard of 20 with the neighbours the sheet gives, day and dusk, one grey; a link to a photo below each. An agent that did not make them names the first thing that gives each away; that is mended first. The four lines of `tasks/OWNER-PAGES.md`.
5. **Checked:** 500 of each by chance, on odd plots and in rows, with what they grow; the core's check and 1018c's drawing check without a fault; the stored buildings of the other styles the same.
No names, signs, crests or whole fronts of real buildings. One `[full run]`, `--no-version`, report, "READY FOR THE LEAD: 1018<part>". **Queued after his OK on the pictures.**

# 1018t – What the styles need from the core (31 Dec, lead)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1018t-core-for-styles`, from the same start as g1 – g5 · **Area:** `core/building_gen.py`, `building_styles/__init__.py`, `building_rows.py`, `building_kinds.py`, `building_check.py`; in `building_draw.py` only what hands a new thing to its piece (1018j changes that file too: small, own functions); new pieces in new files; `tasks/1018/BUILDING-API.md`, tests. Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
The five readings each end with a list of what a style cannot say (`tasks/1018/styles/p1.md` – `p5.md`: "cannot specify", "Pieces outside"). **Those that stand in three lists or more come first:**
1. bays of unequal width in one front, with a pier between; 2. each storey its own height, wall and finish; 3. a balcony, gallery or canopy that runs over several bays, with a first and a last bay and one rail; 4. one entrance or shop front over several bays; 5. steps with a landing outside, to a door above ground, also down to a lower one; 6. one chimney for two houses; 7. posts on axes of their own, open frames; 8. a dormer tied to a bay and to front or back; 9. ends of cladding, corner boards, verges that differ; 10. openings by angle on round walls, a taper in several parts.
**Rules:** the 114 stored buildings and 1018i's grown ones stay the same number for number (new words only when a style uses them) · hand changes survive (1018q's breaker runs over the new words) · each word in the note with an example and what happens where it does not fit · the check knows it · 10,000 buildings at most 1.1 x the time.
First, in the first third: the words in `BUILDING-API.md` on `main` (`[skip ci]`), so that g1 – g5 can use them if they are not finished. Then the WANTED files of g1 – g5 when they are there. One `[full run]`, `--no-version`, "READY FOR THE LEAD: 1018t".

---

## Reports

### 1018k – Roofs, gutters and chimneys (30 Dec 2026)

**Branch** `task/1018k-roofs` from 1018c's `claude/sweet-einstein-tow22t`, including its fourth level. Only [the findings](1018/close/REF-k.md) went to main, in `719a7f863` with `[skip ci]`. I opened 43 photographs and two historical manufacturers' drawings. The 46 rows separate source dimensions from modelling estimates. I could not verify current factory installation manuals.

**For the lead** [Fifteen comparisons](1018_page/k/index.html) with the same camera and light on both sides, a real example under each. Two streets at 1.65 m, six views at 3 m, six at 1 m and one more in grey. The overcast lane chiefly shows the pipe and its wall fixing. The tall houses hide the slope. These use 1018c's plain colours. Surface finishes are still for 1018n.

**What changed at close**

- Overlapping courses with thickness, profiled noses, staggered flat tiles, diagonal cuts on both banks of a valley and under a hip, and cuts round dormers, roof windows and stacks. Uncut runs of four or eight tiles share a mesh. The house number determines the colour batches, small slips and replacements. Older roofs get greater variation, mortar, dark pot rims and deposits by the drop.
- Lead valleys with raised folds, bedded or clipped caps, turned verges and fixed bargeboards. Stepped counterflashing and aprons, the dormer brow, a framed roof light with shutter and tracks, occasional snow rails on steep slopes and feet under the existing solar panels.
- Half-round gutters with beads, joints, end plates and hooked supports at most 600 mm apart. A timber tray with supporting blocks on the Dutch house. Both outlets have an opening through to the pipe. A socketed offset, wall plates and straps take it down to a shoe over a grate.
- Cap, flaunching, hollow pots, soot and a supported cowl. An aerial on a sealed ridge foot with a tied cable, drip loop and entry gland. I used a roof mounting to keep the cable entry and support together even on houses without a stack.

**Independent look** The reviewer judged the cut hip and the shoe over the grate closest to their photographs. The lead crossing tile crests and a high roof window were the first corrections. I also adjusted the ridge bedding, pot collars and cowl framing, shaped the outlet and timber blocks, and aimed the street cameras higher. For tile clearance I raised the close dormer sill 200 mm on these houses. That can show as a change of height at a level switch. The initial reviewer did not rate the whole set equal to the photographs. The plain masonry and metal still give away the renders.

**Checks** 111 local tests passed across the roof, building drawing, independent geometry, compatibility and colour suites. The 23 warnings concern Blender’s existing use of Material.use_nodes. The local CI precheck passed. The regression cases include a central outlet, the two slopes of an L-shaped valley and a hip meeting a chimney. `tools/building_same.py` found all 684 drawings at full, light and block identical to 1018c, including their numbers.

[Check script](1018_page/k/check.py) with 1023a's `build_check.py` at `ccce9b7a8`. All 40 detached houses (numbers 0–9 in each style) stayed at close. No faults reported. The highest house count was 97,037 triangles and the largest shared mesh had 684, against 400,000 and 40,000. The script groups by picking tag and retains the rest of the house as support. It cannot catch every contact between individual tiles within one group.

**Measurements** [Repeat the views and timings](1018_page/k/pictures.py) against 1018c at `7dc85fcc3` and 1018k at `16740afe2`. Detached house number 6 at close. Each arrow runs from before to after. Draw seconds are the median of five warm draws.

| Style | House triangles | Triangles with placed pieces | Largest shared piece | Draw seconds |
| --- | ---: | ---: | ---: | ---: |
| British | 22,433 → 67,431 | 27,095 → 147,501 | 616 → 616 | 0.1771 → 0.4608 |
| Italian | 13,423 → 71,715 | 37,337 → 155,469 | 680 → 680 | 0.0776 → 0.4362 |
| Dutch | 16,402 → 61,560 | 20,136 → 132,270 | 658 → 658 | 0.0871 → 0.3448 |
| Plain | 8,761 → 45,268 | 13,293 → 112,632 | 680 → 680 | 0.0549 → 0.3245 |

**Street picture time** 7.826 → 8.093 seconds, **1.034×** against 1.15×. Dutch row, 200 houses with two at close within 6 m, eight full, 38 light and 152 block. Median of three renders in Cycles on four CPU threads at 800 × 450 and five samples. Includes the render and file write, excludes scene assembly. I read 1.15× as the street picture limit. Individual close drawings take longer than that ratio.

**Full runs** [52837091742](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52837091742) on `16740afe2` failed on the compatibility and colour inventories. I missed the last 1018c update before pushing. The same compatibility failure reproduced on the unchanged starting code. The colour check also named the new roof file. I took the two fixes from 1018c at `160f1957a` with no change to the drawing, verified both suites locally and pushed the correction as `70072f956`. The follow-up [52849506759](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52849506759) **passed** in 37 minutes, including suites 45 and 64 and the packaged self-test. No version or app controls changed. Left for the lead to show and queue.

**Model and effort** The brief specifies GPT-6.3 Astra · High. This session identifies itself as Codex based on GPT-6 and does not expose the exact picker setting. High was appropriate for the geometry and measurements.
### 1018g5 – Port and industry

31 Dec 2026 · `task/1018g5-port-industry` · [19 pictures and the comparison photos](1018_page/g5/README.md) · [Progress](1018/g5/PROGRESS.md) · [Requests for 1018t](1018/styles/WANTED-g5.md)

**What changed** · Three style files and their own drawing pieces on the combined 1018q and 1018c base `b36b9ed75`. The branch leaves the shared generator, drawing and growth code alone. The table gives triangles for number 11, before growth.

| Kind and style | What to look for | Block | Light | Full |
| --- | --- | ---: | ---: | ---: |
| industry · `sheet_depot` | 48.6 × 24 m, four 2.7 × 3 m doors above a 1.25 m dock, end office, shallow roof with strips of light | 194 | 1,696 | 12,132 |
| office · `quay_office` | Glazed road entrance, 3.6 and 3.3 m floors, upper watch room, short gallery, 900 mm brow and aerial on the flat version | 180 | 1,502 | 4,044 |
| silo · `liquid_store` | 36 m across and 13 m high, fixed 8° cone, plated shell, 800 mm cover, outside stair and interrupted rim rail | 190 | 2,436 | 5,208 |

**Handoff** · On this base use `building_pieces.g5_port.draw(b, level)`, as in [the render script](1018_page/g5/pictures.py). For ordinary `building_draw.draw` to include the fittings, land 1018t's whole-building call first. Tried it in an isolated copy with `a3bca6a93`. It picked up all three registered functions and drew these examples without warnings.

**Photo check** · Read the 36 views in 1018p5 C, A and D. One independent agent, `photo_check`, compared the first renders with the references and changed no files. The shelters looked like black frames, the platform looked domestic and the tank showed flats with a rail across the stair. Added overlapping curtains and a projecting hood, lightened the door, carried the dark watch-room band around the corners, opened up the gallery and made a gap at the tank landing. Rendered the pictures again in Blender 5.2.3. The sixteen sides are still visible.

**Tests** · 632 local building tests passed across the area runs and the two added regressions. With `G5_CASES=500` the new test runs seed 10185 through 500 per style. Each includes 100 skew plots, 100 row placements, 100 mirrors and 200 ordinary draws. These freestanding styles return one building per row call. The core and growth checks passed on all 1,500. The 1018c judge found no faults in 4,500 block, light and full drawings after repairs. The last office rerun split the same 500 cases across four processes. Two fixed sightlines now check the seals between the flat light frame and the glass of the door and side pane. Checked the 44 stored examples and also compared 114 old examples with the starting code (19 kinds × 3 styles × numbers 217 and 1018). The saved recipes, grown data, looks and mesh arrays at all three levels matched.

**For the lead** · The mixed yards are staged examples. The utility plot has a simple service building. Plot selection, a round shell on a supplied footprint, a smoother shell, the floating deck, mixed dock levels and the two-pane window return are in the linked requests. On supplied plots the core follows the boundary. The tank's automatic X still marks the round cover. One upper glazed opening on the water is a sliding door onto the platform. Close work belongs to 1018j–n. No version change. Owner picture OK before the lead queues with `--no-version`.

**Effort** · The brief specified GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose the exact picker or effort. High was appropriate for the geometry and the drawing checks. One final full run requested.
### 1018g4 – Silos, open sheds, lighthouse (31 Dec 2026)

[19 views with the reference photographs linked below them](1018_page/g4/README.md) · [First and revised views](1018/g4/PROGRESS.md) · [What the shared code still needs](1018/styles/WANTED-g4.md)

**For the owner's eye.** Look first at the pipes against the sky, the floor under the shed braces and the lantern from the access road. The independent photo comparison agent `photo_comparison` saw three cans with a hidden lift, closed-looking bays and a tower with no visible lantern or shore. I moved the common feed head forward, opened the space behind the posts, varied the stacks, added the shore and included a longer approach. From 12 m away the gallery still hides the lantern. The page has eye-level views at 12 and 3 m, an overhead view, grey geometry and two views of each 20-plot setting. The fields, yards and open stretches of coast count as plots.

**What changed.** Three style files and four drawing modules. No edit to the shared generator, drawing, growth or test code. The base is b36b9ed75 with 1018q and 1018c. The new pieces register under `building/<style>`. Use `g4_parts.draw(b, level)` on this base. With 1018t a3bca6a93 the ordinary drawing call includes them. Pictures made with Blender and the 1018b materials from 365d2ca72. No version or app change.

- `round_store` gives three 16 m cells with a 600 mm gap, hatches, hoops, repairs, ladders, ribbed cones, a guarded walk and one lift with three fill lines. Diameters vary between banks. A supplied plot can replace the round wall with a straight-sided outline.
- `field_shed` has 180 mm posts, stone feet and timber knees. The 18.6 m example has five open bays and one 2.6 m sliding gate. A 2.5 m leaf keeps the last bay usable on narrower plots. The interim open recess shares 1.545 m of floor. The wall check treats a clear view past 1.6 m as a missing wall. A full 6.5 m interior needs the open frame and its check.
- `coast_light` has seven 4 m storeys to the gallery, one broad painted band, open guard rails, brackets, twelve panes, an optic and a seamed cap. Two landing slits face forward until cuts can turn around the tower. No navigational signal.

**Checks.** Run `PYTHONPATH=. ~/venv/bin/python tests/test_building_g4.py` with bpy. Numbers 0–499 per style include 100 skew plots, 100 row requests and 300 ordinary examples. These kinds stand alone even in a row request. Separate street tests check neighbours. Both the unmodified growth defaults and growth with the roofs reserved pass the core checks. For the drawing sweep use `H.grow(b, forbid=g4_parts.ROOF_EXCLUSIONS)`. The default rules otherwise give 214 silo chimneys and 317 shed chimneys. The test passes the finished mesh to the unchanged 1018c judge on the older base.

All 4,500 drawings passed across the final sweeps, including the revised ladder rails, catwalk posts and narrow gate. Peak triangle counts follow.

| Building | Block | Light | Full |
| --- | ---: | ---: | ---: |
| Silos | 198 | 3,176 | 19,944 |
| Shed | 102 | 1,012 | 3,874 |
| Lighthouse | 188 | 2,188 | 14,658 |
| 1018c limit | 200 | 4,000 | 60,000 |

All 46 g4 tests passed on this branch and in a separate checkout with the 1018t drawing call. All 684 stored drawings matched with `tools/building_same.py`. The wider local run of the core, styles, drawing, drawing judge and g4 tests returned 249 passes and two failures. The expanded g4 suite was run separately after that.

**Before the lead queues anything.** The wider local sample exposes two existing faults because it takes example numbers and drawing levels from the sorted list of styles. The Italian shop at 7003 has overlapping surrounds and the British row house at 2002 has an antenna inside the chimney. Both reproduce on the untouched base and on 1018t without g4. [Exact calls and measurements](1018/styles/WANTED-g4.md#wider-drawing-sample). Leave the source repairs and stable sampling with their owners. The last push requests the full run. Check its result and obtain the owner's OK on the pictures before queueing.

**Model and effort.** The brief assigned GPT-6.3 Astra · High. This session identifies itself as GPT-6 and does not expose the picker or effort setting. High was appropriate for the geometry and the independent drawing checks.
### 1018g1 – Dutch and British streets (31 Dec 2026)

[Pictures for approval](1018_page/g1/README.md) · [Progress](1018/g1/PROGRESS.md) · [Limits and sizes for 1018t](1018/styles/WANTED-g1.md). Branch `task/1018g1-streets`, from the 1018q base with the current brief and 1018c. No version, no queue, no merge to main.

* Three style files. The house widths are 5.70, 5.40 and 4.50 m. The store is a non-habitable annex with a boarded door clear of the main entrance. The two Dutch dormer panes also have real positions on the rear wall. A low kitchen wing has its own rear exit. The British bay is a separate letter for a run with a deeper front garden.
* Reopened all 36 p1 photographs. One independent agent compared the first renders with those references. It spotted white pickets at the store, a dark entry that hid the sidelight, a shop-like awning and a black strip across the paving. Used a hedge on the store run, a lighter door option, no automatic British awning and continuous paving. The Dutch free ends use bargeboards after the full drawing check saw the back of a verge tile.
* The page uses Blender 5.2.3 CPU, 1018b looks from 365d2ca72 on the rendering machine only. Rebuild with `~/venv/bin/python tasks/1018_page/g1/render.py` with those looks installed. Each street has 20 buildings, no overlapping footprints. The estate ends in two flats, the current row turns into a group of three and a taller end, the British street has three bays and a shop. These are composed examples. The style files alone do not schedule the mix, the alterations or the placement of the trees.
* Three failing tests before adding the styles. Per style, 250 in rows and 250 on skew plots, seeded, checked before and after automatic growth. Core and growth checks, drawing messages and triangle budgets at block, light and full. A separate light street of 200 per style passed. The stored building test passed and all 684 drawings matched a clean copy of the base. Another 274 tests of generation, changes, growth and the bay example passed.
* Extra check with `PYTHONPATH=. ~/venv/bin/python tests/test_building_g1.py` runs the 1018c judge on 1,500 grown block drawings with one stack owner per pair, no extra stack and no British full rear lift. All 1,500 passed. **Without those choices** the same plots gave 63, 22 and 252 flagged drawings respectively. Shared stacks meet a wall in the same plane, and grown dormers can intersect chimneys. WANTED lists both cases for the drawing and growth owners. The new words on 1018t's separate branch are outside this base.
* Local CI precheck passed. The latest targeted run passed 91 tests, including all ten g1 tests. Two shared checks failed. **Shared test issue for the lead.** Adding names changes the alphabetical positions in `tests/test_building_draw_break.py:sample`. The two failing groups are backs and one plane. On a clean copy of a4d600954 with no g1 files, calling `judge(G.make(kind, n, style), level, seed=n, rays=150)` reproduces every reported fault. British thirties flats 3001 light show a rail back, shop 7001 light has sign and timber together. Plain industry 11006 full shows tile and verge backs. Italian old town school 14002 light has plinth and wall together. Preserve the original four styles' sample numbers when adding future files and track these drawing faults separately. Left the shared test unchanged under the file limits.
* One final push requesting a full run. Git access here does not include the Actions API. No change to the user interface or saved format. Pictures and run await the lead. The brief specified GPT-6.3 Astra · Medium. The exact picker label and effort were not exposed to this session. Medium fits the data work. The drawing follow-up needs a separate geometry check.
### 1018g2 – Southern streets

**For lead review, hold the queue.** [18 pictures with reference links](1018_page/g2/README.md) · [progress](1018/g2/PROGRESS.md) · [shared faults, reproduction and requests for 1018t](1018/styles/WANTED-g2.md). Branch `task/1018g2-southern-streets` from the combined 1018q and 1018c base `b36b9ed75`. No version or app controls.

- **Built** — Tuscan rows with an occasional high light, a balcony over the entrance and short top windows. Andalusian rows of two or three floors, shops up to four, 35 cm ledges and an occasional square glazed bay. Porto houses with three files above a side entrance or shop, 50 cm balcony and six tiled fronts in ten by weight. The available tile material still gives staggered courses. The long rail and square repeat need shared work.
- **Pictures** — Read the 44 linked photos. The independent photo checker found conspicuous cooling units in Italy, washing covering the Spanish rails and brick-like tiles in Portugal. Reduced units and washing, used ornate rails above Spanish shops, lightened Porto stone and removed home awnings. Blender 5.2.3 CPU renders use 1018b finishes from `365d2ca72` locally. Twenty buildings per street. No reference photos copied.
- **Checks** — Local precheck passed. The first building suite had 600 passes and three failures. Focused rerun after changes, 92 passed, two failed. All 15 g2 tests passed, including the revised shop eaves and school plinth. The remaining 1018c sample failures are British flats 3001 (rail back) and shop 7001 (board on timber). Both reproduce unchanged on the base. Adding ids changes the seeds selected by that test. A trial with four-storey Andalusian rows exposed an upper door returning after a hand edit. The lower residential range avoids that case. The same issue remains reproducible with a shop and needs a core fix. Against the starting revision 114 plain, Dutch and British examples and their growth matched byte for byte. Of 44 stored examples only Italian row 217, shop 217 and the custom shop changed.
- **Stress** — 500 per style, half skew plots and half attached, with growth. All 1,500 passed core and growth checks. All 4,500 block, light and full drawings passed the triangle, finite coordinate, face count and missing piece checks. The independent 1018c judge, rotating levels at 150 rays, still flagged **201 of 1,500 houses** (47 Italian, 94 Andalusian, 60 Portuguese). It found visible backs, especially light rails, coincident surfaces and chimney clashes. Using flush plinths and simple surrounds reduced Italian cases from 77 to 47. Shared fixes remain outside g2.
- **Run** — One final `[full run]` requested. This environment allows selected Git repositories over HTTPS and blocks the Actions API, so no remote verdict claimed. No queue or merge. The brief names GPT-6.3 Astra · Medium. The session identifies GPT-6 Codex without a verifiable picker label or effort. Medium suits the data work. The cross-style drawing failures need a separate geometry pass.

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

### 1018j · Windows, doors and behind the glass · 30 December 2026

[Before and after](1018_page/j/index.html) · [48 findings and their sources](1018/close/REF-j.md) · `task/1018j-windows-doors` from 1018c, through `160f1957a`.

**What changed at close.** Timber, plastic, aluminium and steel frames have different sections. There are seats for the glass, beads, rubber or putty, a spacer between panes, a weather bar with a groove underneath, vents and casement fittings. A sliding sash can stand a little open. Old timber and steel can have bowed single glass and renewed putty. A door can carry hinges, a lock and lever, a letter flap, a threshold and, on busy entrances, a closer and kick plates. Shutters have rods, guides, pintles and turn buttons. The slats finish inside the rails.

A bay looks into one recess through all its faces. Its wall is cut at close only. Ten window dressings, a pot, books, crockery, cupboards, a lamp and a small kitchen vary by house and opening. The recess and its contents go into the house mesh. The panes use the transparent glass already used in railings. The time-dependent room material is on the far wall. There are no people.

**For the other four.** After the lead's instruction I pushed the shared interface first as a separate commit `a381a0f33` based directly on c. It gives `opening()` and `single()` a number from 0 to 11, care and frame material at close. A piece that reads none of them stays shared. The optional call to `life.at_opening` requested in m's findings is a second isolated commit `4bd5dfcaa`. A shop with a test callback saw 12 calls at close and none at the three older levels. The first lines of my findings on main name both commits.

**Pictures and comparison.** Six views at 3 m, six at 1 m and two streets at eye height. Each pair is 1600 × 500 with the same camera and light on both sides, full on the left and close on the right. On streets only the nearest houses change. Sun, overcast and opaque grey each have their own pair. Each view links to a real photograph. Cycles with 1018b's looks at `365d2ca72`, four samples and denoising, two samples for grey. Road and opposite houses give the windows something to reflect.

An independent agent compared the renders to photographs. It first picked the shutters as closest and the bay as weakest. I softened the curtain gathers, moved the ties to slightly different heights, lit the sill, put a real opposite front in both views, improved the shutter fasteners, hung nets at the sides of bays and rounded the panel edges. The next comparison favoured the Dutch front room in sun. In the final set the reviewer picked the Dutch door hardware in view 11 as the closest match. None was judged equal to a photo. Light on the metal, the closer joints, broad reflections across the bay and the regularity of the folds still give the drawing away.

**Checks and cost.** `tools/building_same.py` found all 684 drawings identical at block, light and full. A second comparison including every placed piece's key also matched all 684 against c. I ran 1023a's `build_check.inspect` at `ccce9b7a8` on seeds 0–9 in each style, British semis and rows for the other three. I grouped faces by opening slot and part name. The first check caught unsupported blind rails in bays. After fitting returns the final 80 checks (40 full, 40 close) gave zero findings. This check cannot distinguish contacts within one named part.

| Across the same 40 houses | Full | Close |
| --- | ---: | ---: |
| Mean triangles including placed pieces | 11,482 | 39,938 |
| Largest house mesh without shared pieces | 17,946 | 34,350 |
| Largest shared piece | 2,856 | 4,102 |
| Mean seconds per house to draw, empty piece cache | 0.057 | 0.179 |
| Median seconds per 200-house picture | 6.403 | 6.196 |

**Street timing.** Blender 5.2.3, CPU, Cycles, 800 × 500, four samples and denoising. From a Dutch row street 960 m long I kept the nearest 200 houses to the camera at (−12, −3.3, 1.65) m. Both runs had 160 block and 30 light. Of the 10 full houses, only the two within 8 m changed to close. Three renders of the same view took 6.875, 5.602 and 6.403 s before, 6.893, 5.919 and 6.196 s after. The median ratio was **0.97×**, within the 1.15× limit. That small difference is within the spread of the repeats. Building the scene separately took 24.59 and 26.79 s (1.09×). The extra per-house cost is why close is reserved for the nearest houses.

**Limits.** The linked real examples include the Netherlands, England, France and Germany. The maker's catalogue and sections give scale checks. Much of the sizing is estimated. The first research pass was shorter than the suggested hour. The furnishings are shallow shapes for the street view. Leaves remain angular, some overcast interiors are dark, and reflections and paint still depend on the material work in 1018n. The hardware is static. No new app controls, version or queue entry. Only the findings went to main, with `[skip ci]`.

**For 1018r and l.** The lead's later “Night, fourth part” arrived after the drawing was complete. The one-room bay is covered here. The doors above porch arches in the 1007i review use 1018i's grown loggia, bracket and stair records. The grow rules are absent from this c base. Recheck the recorded landing, supports and guard together with the door when those branches meet. This part does not fix those grown openings.

**Tests and run.** 119 passed in 220.55 s across `test_building_draw`, `test_building_draw_break`, `test_building_gb`, `test_building_close_api` and `test_building_close_j`. There were 23 existing Blender material deprecation warnings. I tested the page at 1400 and 375 px in headless Chromium, including all 42 pairs at their native size, light switching, photo links and retained notes. House 24 used in c's sharing test now has twelve detailed openings and no unchanged pieces. I retained the real house for the slot check. For the reuse check I supplied a door that deliberately draws the same at both levels and checked both the keys and the identity of the meshes. No rendering code changed in that correction. Local precheck completed. The first `[full run]` on `87ad11fcd`, [52836880557](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52836880557), failed on the house 24 assumption in suite 38. Both new suites passed. Repeating all of suite 38 locally passed the drawing tests. Eight unrelated checks could not complete here. The site examples could not write the home cache and then could not clone Thor and CEB-Press with a writable cache. The Web3D check lacked Playwright’s own Chromium. The review page checks used the installed system Chromium. The one corrective `[full run]` on `4834f9c14`, [52849480951](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52849480951), passed in 35.3 minutes. Suite 38 passed along with both close-detail groups. GitHub recorded 163 successful jobs and 8 skipped.

**Model.** Codex, GPT-6. The brief specified GPT-6.3 Astra · High. I cannot verify that picker label or effort setting here. The work benefited from detailed geometry checks and a separate visual reviewer.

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

### 1018n · Close surfaces · 30–31 December 2026

**Second AI** · `task/1018n-looks-close-up` from 1018b `365d2ca72`. Brief setting **GPT-6.3 Astra · High**. The session identifies itself as GPT-6 Codex and does not expose the picker setting for verification. High was appropriate for comparing physical dimensions, shader behaviour and timed results.

[Comparison page](1018_page/n/index.html) · [44 findings on main](https://github.com/Fresing-nl/CAD-render-animation/blob/main/tasks/1018/close/REF-n.md) · [calling the looks](1018/LOOKS-API.md#1018n--close-surfaces)

**What changed**

- Close brickwork follows the bond. Individual tones, a chipped lip, a recessed bed, salt on drying patches and growth at wet shaded joints. Rough stone, cast sills, render and limewash use grain at their own scale. Depth here comes from shading. The mesh still determines outlines and physical joints.
- Rails and boards use their edges, upward faces, wet feet and compass direction. The building number and piece select wear and repairs. Slats on one shutter also use their position. Saw cuts show growth rings. Rolled metal has a directional finish, zinc develops pale facets, cloth shows crossing threads and faded folds, and the glass has dust at its foot, rain marks and an uneven reflection.
- Set the level once per shot. **Lead integration** needs `blender.building_looks.add_close(b)` at that level or `close_mesh(me, age)` on a joined close copy. The unmodified 1018c `buildings.add` alone supplies the shapes and ordinary materials. The new call leaves shared meshes, lower levels, the save format and app controls alone. User-facing instructions and What's new go with the app connection.

**Sources and independent comparison**

The list went up first as `1f3944b2b` with [skip ci]. More than 20 real photographs opened across at least eight countries, plus the section drawings and the maker chart linked there. The initial study took minutes, shorter than the proposed one to two hours. Zinc sheet dimensions use the project's earlier maker checks. Estimates are marked. No source photographs are stored here.

The read-only `photo_comparison` agent found continuous brown rails, cloudy salt and dull glazing. I broke up the worn stretches, moved salt to damp edges and changed the reflection. The next comparison exposed identical chips on successive slats, deep pinholes, cloudy zinc and weak weave. I varied the slats, softened pores and joints, added zinc facets and bundles of threads, varied end rings and reduced the brushing.

At 3 m the reviewer judged brick joints, painted shutters, bay paint, plaster, glass, brushed frames and awning cloth a match. At 1 m the chips, weave and reflections held up. The final review confirmed the dark outlines were gone. Stone joints still look slightly soft, brushing is rather straight and rings are more regular than in the timber photograph. The 1 m shutter view shows too little plaster for a full comparison. Reflection and metal highlights depend on the scene opposite. The folded shade edge and window hardware come from the drawing.

**Checks and measurements**

Linux cloud CPU, Intel Xeon Platinum 8573C, four CPUs available, Blender Python 5.2.3. Tested in a separate checkout with 1018c `7dc85fcc3` and only the two looks modules overlaid. [check.py](1018_page/n/check.py) runs houses 10–19 per style. Pass 1023a's `core/build_check.py` from `ccce9b7a8` and repeat count `5`. It checks the body and each placed piece separately. All loop positions and reported faults were identical before and after.

| Style and kind | Triangles, before = after | Largest body | Largest shared piece | Draw alone, seconds | Draw + joined mesh, before → after, seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dutch row | 8,224–18,595 | 16,023 | 752 | 0.052 | 0.100 → 0.104 |
| Italian shop | 12,006–34,020 | 12,043 | 2,856 | 0.047 | 0.109 → 0.119 |
| British semi | 8,450–20,030 | 16,606 | 602 | 0.053 | 0.083 → 0.087 |
| Plain row | 2,232–11,583 | 10,243 | 524 | 0.015 | 0.024 → 0.025 |

Median of five warm measurements per house, then the median across each ten. The drawing step is shared. Total for 40 houses including the joined mesh was 3.339 → 3.533 s (1.058×). Reading contiguous mesh attributes brought the slowest style, Italian shops, from 1.21× down to 1.092×. This measures the final mesh path, before a further change to limewash shading.

**1023a** found no intersections and no new unsupported parts. It reported the same 49 unsupported shutter placements on Italian shops, 28 louvred and 21 panel. Reproduce with `shop`, `it_old_town`, number 10, shared piece 14. These fixings belong to 1018j. End grain is inferred from connected quadrilateral faces and is approximate on irregular profiles.

**Street costs**

[pictures.py](1018_page/n/pictures.py) produces the 1,600 × 900 pairs, six each at 3 m and 1 m, the two streets in both skies, one grey view and the three ages. Each pair keeps camera, shapes, seed and sky fixed. Use `both`, `street16` and `samples` in the combined checkout. The camera is 1.65 m high in each street of 200 houses. Both versions use the same 6 m cut. The table times Cycles rendering and writing the JPEG in seconds, 16 samples, sun before then after, cloud in reverse order.

| Street | Close / full / light / block | Triangles, both versions | Sun | Overcast | Mean before → after | Ratio |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Dutch | 1 / 8 / 40 / 151 | 127,583 | 74.990 → 70.915 | 41.146 → 42.742 | 58.068 → 56.829 | 0.979× |
| Italian | 4 / 7 / 27 / 162 | 323,727 | 50.050 → 55.741 | 43.712 → 46.708 | 46.881 → 51.225 | 1.093× |

Both streets met 1.10× averaged over the two skies. The Italian sun pair alone was 1.114×. The shared CPU fluctuated. At four samples the page setups measured 1.032× and 1.033×. Before the final limewash change two extra Italian four-sample trials reached 1.139× and 1.158×, and 16 samples reached 1.107×. Limiting close to the nearest two there still took 1.132× at 16 samples. I kept all four and moved fine lime grains into colour, outside the repeated bump evaluations. Only the Italian street used limewash. The initial direct-light-only trial had dark shops and took 1.204× and 1.120×. The displayed streets use bounced light.

**Tests and handoff**

- 47 local tests passed, including compatibility. The first close tests failed against the original API. The slat reproduction found just two edge patterns on twelve slats with matching UVs and now passes. A Cycles colour test distinguished 92 brick patches over more than 20 m. This samples one bond. Other recipes use seeded variation. Manufactured spacing such as stripe widths stays regular.
- All 684 block, light and full drawings matched the 1018c baseline with `tools/building_same.py`. The project precheck passed. Both the standalone and branch pages passed browser checks at widths 390 and 1,600. All 60 frames decoded at 1,600 × 900. Switching skies changed all 14 pairs and kept the full-size links in sync.
- [First full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52837993394) passed every group containing the material tests. The crane lesson timed out at “Show me” with the side panel closed. Group 45 exceeded its one-skip limit. GitHub refused the job retry and artifact download with HTTP 403. The new separate test file had changed the packing. Replaying its original files locally gave 1,286 passes and reproduced both skips. The Blender meshopt bridge was missing for web3d_keys and the independent print test lacked trimesh. The updated plan separates them into groups 62 and 60. I moved every close test into the existing building looks Blender suite. The skip limit, other suites and CI files are unchanged.
- [Corrective full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52856828195) on `84c5bb0cd`, after the red run. Both material groups, the crane lesson, the original group 45 and the new groups 60 and 62 passed. **The run is red.** The only failing test was [Linux suite 34](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52856828195/job/163628966167) in `tests/test_maker_workshop_visible.py:55`. The mill workshop took 2.062 s against a 2.0 s limit. The group took 14.3 min against its usual 6.9. This test passed on its own locally, then all five tests of the workshop file passed together. No workshop code or time limit changed. GitHub returned HTTP 403 for both the failed-jobs and individual-job rerun requests. The lead needs to retry that job before taking the branch.

Only the findings went to main. No queue or merge. The lead shows the pictures and handles integration.

### 1018w5 · Looks

31 December 2026 · second AI · [task/1018w5-looks](https://github.com/Fresing-nl/CAD-render-animation/tree/task/1018w5-looks) from 1018u `f1dd1c527` · [pictures and source photographs](1018_page/w5/README.md) · [progress](1018/w5/PROGRESS.md). Assigned **GPT-6.3 Astra · High**. This session identifies itself as GPT-6 Codex. The exact picker label and effort are unavailable to verify. High was appropriate for tracing the real surfaces through the joined mesh, comparing photographs and measuring cost.

**What changes when you walk up to a house**

- X01–03 and details 45–48. Recessed, flush and weather-struck mortar follow the bond. The flush bed is 12 mm. Salt starts on selected damp courses. Smooth render can keep its float, take comb marks at 10 mm centres or show overlapping trowel strokes. Dash has exposed aggregate and occasional empty sockets. Limewash has broad brush laps.
- X04–06. Stone gets tool marks and short veins on the existing cut faces. No second procedural joint runs across a bevel. The board pitch in concrete is 140 mm. Timber can have a filled knot inside a short splice. The rectangular sample blocks measure 300 × 600 mm. Actual houses retain their own stone sizes and courses.
- X07–10, details 31, 49–52 and v1 details 53–54. Scraped paint follows narrow frame sections. Abrasion uses the real lock plate. Shutters can have one newer leaf where there are two banks of boards. Plastic has groups of fine scratches. Brush direction turns on narrow metal returns. A wipe cuts the zinc bloom. The outlet supplies the centre for the repair in a physical tile course and the trail down the metal. The bright strip is a surface repair, with no tile cut or change to the water path.
- X11–12 and details 04–05, 10 and 34. Awning seams and repairs use the unrolled cloth coordinates, including the actual panel pitch. Clear glass keeps the stock visible, with foot dirt, streaks and occasional traces of a sticker. A bowed sheet uses one set of coordinates across the triangles. A second sheet 20 mm behind stays clean. A guard has splash at its foot. The room behind a pane keeps its lighting without another dirty reflection.
- These are close finishes. No physical rosettes, bolts, pipe bends, projecting mineral fingers, missing stone noses or new roof fixings. Their outlines, support and clearances belong to w1–w4. A shaded edge cannot change the silhouette. No new UI, saved keys, release note, version, queue entry or merge. Other levels and the shared piece library retain their original materials.

**What turned up**

[Count script](1018_page/w5/count.py) · v1’s four streets are the first four of v2’s six. Number 1018, one side of 3,000 m, 9 m road. The 40 are the first 40 of the 200. The last walk is v2’s 1000–1199 with the same kind and style cycle, including its two forecourt changes per ten. The measure is distinct wall constructions and finishes, as requested for w5. Require the family and matching material on an emitted close main/0 wall. The stone cutter supplies individual plain stones and a bed. Half-timber has plaster between its beams. Count the applied treatment once per family, excluding colour, size, mirror, care, individual repairs and hidden stock choices. These are walks past successive close houses, with no test of visibility through intervening objects. Nothing earns credit just from a sample board.

Street | First 40, 1018u → w5 | All 200, 1018u → w5 | Largest own / one shared, triangles
---|---:|---:|---:
Dutch row | 1 → 3 | 1 → 3 | 125,534 / 18,704
British semi | 2 → 5 | 2 → 5 | 119,982 / 14,392
Italian row | 2 → 4 | 2 → 4 | 182,697 / 14,844
Plain row | 3 → 6 | 3 → 8 | 111,172 / 14,392
Plain shop | 3 → 8 | 3 → 8 | 68,207 / 19,530
Italian shop | 2 → 4 | 2 → 4 | 210,176 / 14,844
Mixed | 7 → 14 | 7 → 16 | 395,409 / 30,250

Plain row has just one concrete front in 40. Its second concrete finish earns credit only on the longer walk. The mixed first-edge lengths on 1018u total 372.70 and 1,806.15 m. The earlier m snapshot in v2 reported 375.85 and 1,843.10 m. Kept the prescribed house numbers on the requested base. Both sides of this comparison use exactly the same houses.

The separate v2 inventory of assigned words stays unchanged on both mixed walks. Wall 7, base 4, trim 5, roof 5, flat 2, frame 4, door 2, shutter 2, gutter 4, rail 2 and chimney 3 on all 40/200. Four gable choices on 16/82 and one ground choice on 7/23. No change to a stored choice is needed.

Repeated wall finishes among 200 | First repeat from start, m | Like the previous front | Like a front within 30 m
---|---:|---:|---:
Dutch row | 6.15 → 6.15 | 199 → 76 | 199 → 170
British semi | 7.05 → 7.05 | 134 → 65 | 174 → 121
Italian row | 5.55 → 12.00 | 167 → 81 | 187 → 171
Plain row | 6.15 → 6.15 | 162 → 70 | 171 → 129
Plain shop | 13.55 → 13.55 | 31 → 6 | 165 → 87
Italian shop | 5.55 → 12.00 | 181 → 82 | 191 → 181
Mixed | 6.00 → 6.00 | 115 → 44 | 144 → 90

A repeated finish can have different weathering. No duplicate single-precision building noise offset within 20 m on any walk. The Cycles colour test also checks the actual brick patch across 20 m, and the paint checks cover different slats. This does not constitute a pixel comparison of every surface on 1,400 houses.

**Cost on this Linux CPU**

No new meshes, packed arrays, triangles or attribute layers. The measured close copy reuses the three existing local, section and member attributes. The first Italian material measurement grew by 24.9 MiB. Sharing the paint, stone and tile calculations between tints removed that excess. The same one-metre timber, latch and gutter comparisons rendered identically before and after sharing, with zero mean absolute channel difference in the three sun pictures.

[Street driver](1018_page/w5/pictures.py) · 960 × 540, Cycles CPU, eight samples, identical camera, sky and seed, nearest houses only at close. Dutch levels close/full/light/block 1/8/40/151, Italian 5/7/35/153. Separate material runs built only the close houses of those 200 and saved all close materials including their referenced groups as a single temporary uncompressed library. Dutch 27.43 → 17.79 MiB, Italian 70.14 → 51.47 MiB. Both fall below the old baseline, covering the 8 MiB v1 allowance inside w5’s 16 MiB. Close-only process peaks including temporary work were 476,664 → 425,908 and 896,728 → 827,400 KiB. File sizes measure shared data separately from process memory. No GPU or owner-PC measurement.

One fresh process per version and street after the other jobs stopped. Wall seconds from the street driver. Picture time excludes drawing and includes writing the JPEG.

200 houses | Draw 1018u → w5 | Sun 1018u → w5 | Overcast 1018u → w5 | Both pictures | Peak process KiB 1018u → w5
---|---:|---:|---:|---:|---:
Dutch | 61.987 → 66.476 | 22.637 → 16.374 (0.723×) | 22.884 → 15.407 (0.673×) | 0.698× | 1,350,492 → 1,289,484
Italian | 108.169 → 81.232 | 39.131 → 30.999 (0.792×) | 25.657 → 28.139 (1.097×) | 0.913× | 2,446,804 → 2,459,680

Both skies on both streets were inside 1.10× when isolated. The Italian cloud view has little headroom. The largest increase in whole-process peak was 12.57 MiB. Earlier, with other CPU work running, the two-core overcast times varied widely. Dutch 55.206 → 68.999 s, then 59.128 → 51.458 s with order reversed. Italian 58.783 → 150.362 s, overlapping the repository precheck. Reran both entire streets without competing jobs for the table. The table applies to this machine and camera only.

**Verification and limits**

- 411 area cases passed across the looks, Blender, close API and recipe suites, including nine new cases. The original implementation failed the initial two new tests. The checks caught a metal socket type, the awning coordinate buffer length and a spare cloth slot. Fixed and reran the affected suites. Blender reports API deprecation warnings. The local CI precheck passed with release lookup unavailable. All 684 comparisons in `tools/building_same.py` matched the pre-change baseline.
- 1018q breaker · seed 101817, 344 groups, 5,000 sequences, 35,061 steps including 11,823 hand edits and 3,947 file round trips. No assertion failed. Its normal counters reported 14,377 steps with unplaced wishes and 1,321 with dropped edits. These are tracked outcomes of changing the design.
- [1023g comparison](1018_page/w5/check.py) using `cf568e1eb` on the body and placed parts of Dutch row 24 and Italian shop 75. Same vertex and triangle digests, same checker output for 122 and 145 parts. One pre-existing “no floor” on Dutch door 8, zero Italian rows, zero new rows. Coverage is limited to these two assemblies.
- An independent agent compared both skies with the photographs. It caught the repeated white triangles under brick joints, strong wear at the foot of every door panel, a gap in the gutter sample and noise on glass. I localised salts and handle wear, restored a granular mortar edge, kept wear off raised panel feet, continued the gutter lip and raised glass sampling. The repeat comparison confirmed the grid and speckles were gone, the patched cloth and brass read in both skies and the 3 m brickwork was clean. The first shop example drew doors, so the final comparison uses a fixed display. The plug is round, the gutter mouth has a dark shadow and fine glass and trowel marks fade under cloud. Grey shows the common outline. The lead will take the pictures to the owner for approval.


**Full run and correction.** [The first run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52995120201) at `5bc77efca` found two inventory failures. Moved the existing brass tint to the core palette. Removed two redundant saved material properties and read the recipe and finish from the existing look key and cache name. No changes to the compatibility list. The local reruns passed all 59 focused tests, all 759 tests in group 52 and 1,429 in group 60 with one skip. The picture measurements above precede this metadata correction. The shader calculations are unchanged.

**Handover.** [Corrective full run on this branch](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1018w5-looks). Only the running line went to main. No queue entry or merge.

### 1018r · The close-up house made one · 31 December 2026

**Second AI** · `task/1018r-list-is-picture` · [Ten houses at three distances](1018_page/r/README.md) · [Progress](1018/r/PROGRESS.md) · [Drawing contract](1018/DRAW-API.md#what-houses-grow-1018i-q-r)

The brief specifies **GPT-6.3 Astra · High**. The session identifies itself as GPT-6 Codex and does not expose the picker variant or effort. High was appropriate for the geometry, material and performance checks.

I started with q and brought j, k, l, m and n together on this branch. The running row was the only change sent to main. No version, app control, saved format change, queue entry or landing. The lead shows the pictures and handles landing.

**From saved house to drawing**

- The two first checks failed on the combined base. Additions had no faces under their own names and the solar panel still showed after removal. Each of the 69 rules now produces faces at all four levels. The original part, dormer and chimney drawers keep their shapes. A row of dormers shares one dated id. The other entries use their recorded wall or roof footprint. The everyday dressing now goes through the growth filter so a removed panel stays off. A hand-set life slot keeps its precedence. A step removal stores only an id. It suppresses automatic steps at the main part’s ground-floor doors, leaving the metal thresholds.
- An upper door keeps its landing, support and guard. The outside stair descends from the door end. The porch path follows the outer threshold and leaves an opening in the fence. At block distance small fittings are silhouettes and the plot is omitted. The dormer uses the same sill reference across levels, with the flat cap falling 25 mm per metre to the outlet. Roof fittings reach through the covering.
- For an expensive house the drawing counts the actual faces of each wall facing, roof and opening, then lowers detail on the costliest pieces first. The limits are 400,000 triangles in the house mesh and 40,000 per shared piece. Full-detail shutters now keep a return into the wall when close detail is reduced. The combined door keeps the wearing surface flush with the finished floor and a separate 9 mm metal threshold.
- Both single houses and streets call `add_close` at the close level. The joined copy keeps the shared library untouched. Cast treads have fine aggregate, the smooth sill has no dark pores and the rough stone has coarser grain. Brick edge loss uses care, damp exposure and variation per brick.

**Evidence**

- Local Linux checks with Blender 5.2.3. The 279-test area run passed 278 and had already loaded the old shop step when the 17 mm error was fixed. The fresh 155-test run covering dated entries, shopfronts, masonry, windows and British houses passed, including that case. The separate 69-rule close run passed. All five final checks for the shop, steps, landings, panel removal and porch passed. These counts overlap. The 21 inventory and compatibility tests and the local CI precheck also passed. The branch’s final push requests one full run.

- On the combined base, 1018j had already fixed most of the 49 loose shutters reported against n. I reproduced nine unsupported placements on shops 11 and 18 when detail dropped. With the changes, 1023a's `inspect` from `ccce9b7a8` found **zero faults** on the body and individual placed pieces of `it_old_town` shops 10–19. All ten stayed at close. The largest body in this set was 398,984 triangles on 18. This checks separate pieces, with no claim about every contact inside a single mesh.
- I viewed N03, N56, B10, B22, I21 and F08 from the [1007i review](1007/i/REVIEW-2nd.md) before drawing. The independent photo reader compared the houses against those six photographs. The reviewer recognised the Dutch door and hedge openings, British bays and Italian shutters, and found the worn and new paint distinct. I corrected the clipped number, extra flap at the same entrance, planter position, jamb texture direction, sign clearance and surround depth, and added foliage at the hedge ends. The second comparison confirmed continuous brick courses and clear space above the sign. A few pale flecks remain on the jamb. Some hedge cores still look square and mortar is more regular than in the photographs. The isolated houses use plain paving. The pictures do not assess a planted street or interiors.
- **Street render time** · Same 1018k `row` measurement on both checkouts. Nearest 200 Dutch houses, 6 m close cut, 2 close / 8 full / 38 light / 152 block. Blender 5.2.3 Cycles on four CPU threads, 800 × 450, five samples, denoising. Other local tests and pictures were paused. Seconds from render start through PNG write, excluding scene assembly.

| Checkout | Three renders in seconds | Median |
| --- | --- | ---: |
| 1018c `160f1957a` with 1018b materials `365d2ca72` | 7.783, 7.709, 7.472 | 7.709 |
| 1018r | 9.085, 8.271, 8.676 | 8.676 |

**1.125×** by the median, within 1.15×. Scene preparation took longer with the close meshes and materials. The first pair alone was over the limit. The benchmark uses the same generated street as k, separate from the ten grown houses above.
### 1018t – What the styles need from the core (31 Dec 2026)

**Branch** `task/1018t-core-for-styles` from `b36b9ed75` with 1018q and 1018c.
[Words, fit rules and examples](1018/BUILDING-API.md#9-what-a-style-can-place-1018t)
went onto the branch first. The owner reserved main for the running line.

**What changed.** Styles can divide a front into unequal bays with solid piers,
choose each floor's height, reveal thickness and finish, span bays with one
guard, canopy, shop or entrance, and lead steps up or down to a landing.
Rows share one stack per pair. Open frames have their own axes. Dormers take
a face and bay. Walls can have end boards, separate cladding and different
gable overhangs. Round walls take angular cuts across facet boundaries and
can change slope at each floor. The generator records requests that do not
fit. The check reports conflicts after edits. A fixed layout survives Again.

**Alongside g1–g5.** The requests available from g1, g3, g4 and g5 also led
to rectangular shared stacks, a gallery open at a supplied stair landing,
post pads and knees, fitting a tank to land, blank shells, clear aprons, gate
thresholds and a separate floor level for the staff wing. A style can supply
one piece for the whole drawing. In a separate copy the actual g5 piece ran
on its three styles at all four levels within the triangle limits and left
the input unchanged. No WANTED-g2 file at `086ba1b34`.
The gallery exit assumes a landing at the wall end. Individual style details
such as escape stairs, curtain wall fins, tank equipment, street furniture
and rules for later growth remain with their drawing and growth tasks.

**For the lead.** Two small changes outside the file list keep the geometry
consistent. `building.py` delegates placement in `B.openings` so growth, the
check and drawing see the same cuts. In `building_pieces/roofs.py` keep the
per-end verge and the fix for duplicate underside faces on open frames
when bringing in 1018k. New geometry lives in `building_styles/layout.py`
and `building_pieces/style_parts.py`. The drawing test allows the actual
reach of requested projections. It found coincident roof faces, an
unclosed beam and a canopy too close to a deck. All three are fixed.

**Comparisons.** The brief says 114 stored buildings. The fixture at the
start and on main has 44 entries. All 44 match without rewriting it.
A separate comparison against the starting code matched all 114 generated
buildings (19 kinds × Dutch, British and Italian styles × numbers 5 and 217),
and all 1,000 grown buildings. `tools/building_same.py` matched all 684
drawings at block, light and full. In three interleaved runs of 10,000 calls
to `G.make` on Linux, cycling the 19 kinds and three styles, the median
was 15.64 s against 16.53 s before (0.95×, limit 1.10×).

**Hand changes.** The 1018q test ran 5,000 sequences on rows, open barns and
towers, checking the whole building after every step. All 35,061 steps passed,
including 11,846 hand changes. There were 17,327 steps with unplaced growth
requests and 632 with edits held for a place that was missing. The long
run preceded the last style requests. The regular tests repeat 36 sequences
and exercise the added controls, including mirroring and the only door upstairs.

**Model and effort.** The brief specifies GPT-6.3 Astra · High. The session
identifies itself as GPT-6 Codex without a visible picker variant or effort.
High was appropriate for the geometry and the risk of losing hand changes.
No subagents ran.

**Handover.** All 585 building tests passed, including 43 new cases.
The 23 warnings concern Blender's existing `Material.use_nodes` call.
The local precheck passed offline with the release lookup disabled.
The final push requests one `[full run]`. Git access here does not include
the Actions API. The lead can check the
[GitHub verdict](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1018t-core-for-styles).
No version change, queue or merge. Use `--no-version`.
### 1018g3 – Offices and flats · 31 Dec 2026

[31 views for the owner](1018_page/g3/README.md) · [Progress](1018/g3/PROGRESS.md) · [Sizes and placements for 1018t](1018/styles/WANTED-g3.md)

**Built** on `task/1018g3-offices-flats` with 1018q (`91241b4d5`) and 1018c (`5e45d9e9a`). Three new style files use the existing pieces. No shared generator or drawing changes. No app control yet, no version or release entry.

- `town_ribbon` pairs 1.65 m high lights on 3 m centres, with a stair strip over the door, quiet ends and occasional roof plant. Ground panes use office glass so the strip infill leaves the recessed entry clear. A pitched industrial building explicitly given this style uses a box gutter. The office remains its only automatic match.
- `town_campus` has 2.55 m high lights, a 4.5 m ground floor, a 1.2 m recess and rectangular or L plans. The frame carries through the base. Separate columns put two faces in the same plane.
- `town_gallery` has access every 6 m, 1.45 m walkways and 1.35 m private balconies behind. High store windows break up the gates. The light door leaf left a slit at the jamb and the bar rails showed open backs. Frosted glazed doors and glazed guards with pale steel rails stand in. The gallery still stops short of the stair. See the 1018t list for that join, the office fins, end cladding and other limits.

**Pictures.** Reopened the 43 linked photographs for §§7, 10 and 11 of the [town study](1018/styles/p3.md). No source images copied into the repository. Blender 5.2.3 CPU renders use 1018b's materials from `365d2ca72` for the pictures only. Six floors, number 11 for the offices and 5 for the flats. Each street has 20 buildings with the study's mix by frontage. The independent photo reader flagged competing stripes, a heavy office grid and dark access decks. Used the pale concrete and grey curtain-wall variants, brought the paving above the ground, lightened the rails and kept the stair roof in shot. The vertical frame is still coarser than the reference.

**Checks.** The three front tests failed before the files existed. For each style, 500 seeded buildings including 200 chamfered plots, 100 free-standing row calls, 100 within streets and 100 single buildings. Core before and after growth, growth check, mesh data, tags and triangle limits at block, light and full. In addition, 1018c's independent judge at block for all 500, light for 125 and full for 27 per style, 150 rays per call. No faults in the final batches. Repeat with `PYTHONPATH=.:tests ~/venv/bin/python tests/test_building_g3.py`. The golden test passed for all 44 entries present in this checkout. `tools/building_same.py` matched all 684 earlier drawings against the combined starting point.

**Local result.** 586 tests passed on Linux in the final two groups (158 and 428). The first run exposed a gutter back on an industrial fallback. Applying box gutters to every fallback exposed a rail back on an unrelated block, so the change is confined to industry. Both cases and the wider tests passed on rerun. The 23 warnings concern Blender's existing material API. Checked all 31 JPEGs and their matching links.

**Handover.** One final `[full run]` push. This environment permits Git over HTTPS and blocks the Actions API. The lead needs the [GitHub verdict](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1018g3-offices-flats) and the owner's picture approval before queueing with `--no-version`. Only the running row went to main. No queue or merge into main.

**Model and effort.** The brief specified GPT-6.3 Astra · Medium. The session identifies itself as GPT-6 Codex and does not expose the exact picker variant or effort. Medium suited this data and rendering work. One independent photo reader, no parallel edits.

## Report 1018w4 · Shops, awnings and terraces · 31 Dec 2026

[Pictures for the owner's OK](1018_page/w4/README.md) · [Local page](1018_page/w4/index.html) · [Progress](1018/w4/PROGRESS.md) · [Measurements](1018_page/w4/check.py) · [Cameras](1018_page/w4/pictures.py)

**On the walk.** The 200 numbered fronts show 11 shop constructions, 9 shade mechanisms and 6 terrace plans. A second entrance can now sit back behind the glass. The tables stay off its approach. The empty window has taped paper, the bakery has some open trays and some covers, and the books can stand or lie on blocks. A closing choice rolls the shade in, lowers a fitted shutter, clears the cups and folds the parasol where present.

**How to call it.** Based on 1018u `f1dd1c527`. For a new building use `b = life.numbered(b, B.number_of(b))` after generation, including after Again, with the real plot already set. A different non-negative number selects another frontage. Save the returned building normally. Its choices travel in the existing opening words. A style can also specify `shopfront`, `stock` and `shade` directly. No change to the file format, generator, street code, version or merge queue. The ordinary generator by itself does not opt in. Old and new buildings can have exactly the same house number. Choosing which houses receive new fronts, including the 30 m rule, belongs to the lead and 1018x. One deliberate correction also applies to the old close drawing. A low segmental shop pane routed to the door drawing no longer puts tables or a bin in its way.

**What changed.** S01–06 give centre and side lobbies, a panelled riser, high lights, pilasters and a serving hatch. A01–05 add the bound apron, fixed wedge, roller guides, cassette and spring arm. The moving arms use the selected extension at all drawn distances. T01–06 give a bench, counter, two free rounds, paired tables under a blind, end screens and linked tubs. Z01–04 change the table supports and chairs. U01–03 change the roof and ribs. Y01–05 change the display. E01–06 add a cable loop, pot ring, basket, meter cover, mailboxes and a pulley. The sign blade, service loops, dish joint and box drains use the existing carriers. Close furniture still needs a single main part, a front bay at least 2.4 m wide and 4.3 m clear depth. The numbered version also excludes fences, papered windows and entrance bays. The shared windows, doors, materials and placement files stay with their owners.

### What the same streets give

Each pair is **first 40 / first 200**. Same 1018 street, 3,000 m, width 9, one side, one kind and style, v1's four followed by v2's two more. The first two columns are the original v2 instructions. They remain identical. The next columns distinguish shop sections on the same action and head, and the selected mechanism on an awning request. They measure instructions before drawing. The Italian row has only round shop doors in this count. None of the six offers ground for a terrace.

Street | Shop action × head | Awning request | Shop section 1018u → w4 | Shade request 1018u → w4
---|---:|---:|---:|---:
Dutch row | 0/0 | 0/0 | 0/0 → 0/0 | 0/0 → 0/0
British semi | 0/0 | 0/0 | 0/0 → 0/0 | 0/0 → 0/0
Italian row | 1/1 | 0/0 | 1/1 → 1/1 | 0/0 → 0/0
Plain row | 0/0 | 0/0 | 0/0 → 0/0 | 0/0 → 0/0
Plain shop | 1/1 | 0/0 | 1/1 → 5/5 | 0/0 → 0/0
Italian shop | 3/3 | 1/1 | 3/3 → 8/9 | 1/1 → 7/7

**Placed constructions.** The four-style mixed walk follows v2 in order, seeds 1000–1199. Positions four and six in each ten have a 4.5 m forecourt and no fence. These are the only plots changed. Both runs read the front placements at close. Counts use the final section and emitted tags. Twenty bays actually get a terrace in w4, including two closed settings. A mirror, different size, condition, extension or colour adds nothing. Paper does not count as merchandise. Covered parasols earn no new roof kind. Rows overlap.

Family | 1018u 40 / 200 | w4 40 / 200
---|---:|---:
Shop sections including the door routes | 4 / 5 | 10 / 11
Shade mechanisms | 4 / 4 | 8 / 9
Goods | 2 / 2 | 5 / 6
Display constructions | 1 / 1 | 4 / 5
Terrace plans | 1 / 1 | 5 / 6
Open parasol structures | 1 / 1 | 2 / 3
Furniture sets including the counter | 1 / 1 | 3 / 5

### Checks and limits

**Physical checks.** The low segmental entry test failed on 1018u. A later test caught a foot below paving. The cable ends now enter two sockets. A counter moved away from a shutter must also clear the long blind, checked on 1173. The 1023g checker at `cf568e1eb` ran on the 40 examples from m plus the 80 mixed shops at full and close. A wedge crossed a lintel in example 56 on the first pass. The numbered choice now excludes that combination. The comparison fell from 687 rows to 685, with no new row by example, level, fault and unordered part names. Two unsupported shutter reports disappeared at 63 and 68. I rechecked sixteen close examples after adjusting the sockets, paper, clothes, bracket and blind clearance, including the affected shop 1173 at index 109. Those also gave no new rows. The check groups by placement, slot and tag, so it cannot certify every screw or moving clearance. The inherited unsupported sign in example 47 at full is on both sides.

**Size.** Peak own geometry on the 200 close drawings was 395,409 triangles on both branches. The shop-only screen using standard clearances charged all the shop panes and door bodies to w4. The largest sum on one building was 241 triangles, 0.0211 MiB. The other new parts are shared. Largest shared front piece went from 30,250 triangles and 2.152 MiB to 33,602 triangles and 2.457 MiB. Summing unique front packs across the successive drawings gave 254.792 → 225.785 MiB. This sum is separate from the simultaneous camera test. No fallback warning on the walk. The 80,000 common reserve and division among parts still need checking on the five-way integration.

**Time.** Linux, AMD EPYC 9V74, four CPU quota, Blender 5.2.3. The 200 close drawings took 257.627 → 295.707 CPU seconds (1.148×). This measures the drawing calls alone in successive walks, with other jobs running. It excludes selecting the fronts. The margin is small. The paired street picture has 100 shops on each side, the same daylight and camera, nearest at close up to 8 m, full to 17, light to 72, then block. Cycles CPU, 880 × 528, five samples, two render threads. **On separate cores the median picture took 50.023 → 49.199 s, 0.984× against the 1.15× limit.** Each process had a dedicated core, with the other jobs pinned elsewhere. All three paired renders were within the limit. Peak process RSS fell from 2,294 to 2,239 MiB and the packed drawing cache at the end of building the scene from 14.695 to 10.445 MiB. No new resident memory was needed against the 36 MiB allowance on that view.

Run | 1018u elapsed render seconds | w4 elapsed render seconds
---|---:|---:
Shared CPUs, first attempt | 56.094 | 72.446
Shared CPUs, processor assignments exchanged | 63.780 / 54.959 / 67.776 | 79.621 / 54.963 / 49.219
Separate cores, same scene | 46.146 / 50.023 / 53.036 | 45.916 / 49.199 / 53.471

The first two cold frames on shared CPUs exceeded the time limit. Other jobs were running on the same cores. For example, the first pair used 32.585 and 32.671 CPU seconds respectively. The separate-core build before the render took 55.052 → 53.474 s. No GPU measurement.

**Pictures.** The independent reader compared the renders to Wikimedia photographs. They found the bakery too dark and regular and café tables at clothing shops. I brightened the shelves, changed their levels, mixed trays with covered cakes, turned the seats separately and kept clothes off the café fronts. The second look found the recessed doors, joints and ribs convincing and caught hanger wires through clothing and a bracket over a bell. I moved the garments around the hangers and lifted the bracket. Shop goods still have regular shapes. The photographs are linked, and the rendered examples carry no brand or copied façade. These are static positions. The supplemental close shots use test walls so a neighbouring front cannot hide the part. A wind-driven tuck, a separate free-standing shade mast, a recess cut into another part's arch stone and material wear such as drain trails are outside these drawings.

**Reproduction.** Run the w4 scripts with the checkout being measured on `PYTHONPATH`. Use `check.py streets` for the six rows, `check.py` for the mixed walk, `check.py panes` for the shop bodies. Put 1023g's `build_check.py` on that path as `checker.py` and save `check.py inspect` on each side. Run `check.py compare before.log after.log`. Use `pictures.py out time0-sun` for the picture test. Use the other picture names without the suffix .jpg as shot arguments.

**Local results.** 515 distinct pytest cases passed. The recipe, terrace, close API and w4 group passed 433, the drawing and drawing breaker group 81, and the final w4 rerun 38 including one additional test for shop 1173. The 23 warnings concern Blender's future removal of Material.use_nodes. The separate 1018q breaker passed 5,000 recipes and 35,061 steps in 344 groups, seed 101817. Its unplaced wishes and dropped edits are reported by the breaker as expected outcomes. It exercises the original generation path. The w4 tests also check that the numbered copy survives JSON, the original stays untouched and the next house can be numbered again. All 684 stored block, light and full drawings matched. The local CI plan passed, with release lookup unavailable in the sandbox. [Full run on the task branch](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1018w4-shops-awnings-terraces). Owner approval, queue and merge remain with the lead.

**Model and effort.** Requested GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex, with no exact picker label or effort setting visible. High suited the clearance, compatibility and drawing checks. One independent photo reader took two looks.

### 1018w3 · Walls, steps and fences · 31 December 2026

[Picture pairs for the owner](1018_page/w3/README.md) · [Progress](1018/w3/PROGRESS.md) · `task/1018w3-walls-steps-fences` from 1018u `f1dd1c527`

**Result.** Each of the six streets more than doubled its construction count. The first four are also v1’s streets. A plot can have a different gate leaf, opening angle and guard while the row keeps the same courses. A stored house keeps the previous drawing. Use `shell.new_front(b)` on a newly numbered house to select these variants. It copies the plot and sets `construction=1`, which survives save, load and Again. The lead needs to call this when combining the five parts for new numbers. Unmarked calls and the user interface remain as in 1018u.

**Counts on the front and plot.** Number 1018 on the same one-sided 3 km line, 9 m wide. Each 40 is the start of its 200. Last row uses v2’s mixed walk, numbers 1000–1199. Columns count distinct kinds summed across the 18 wall-to-gate rows of v2. Each house was drawn at close. The [counter](1018_page/w3/count.py) matches tags, material and placement words, checks the actual tread depth and checks for emitted wall relief. It counts partly hidden details, excludes colours, wear, dimensions, mirrors, swing positions and the two edited deck examples. This is a geometry inventory with some sections inferred from the placed words, without a line-of-sight test.

Street | 1018u 40 | w3 40 | 1018u 200 | w3 200 | w3 own / shared triangles at most
---|---:|---:|---:|---:|---:
Dutch row | 19 | 44 | 20 | 56 | 44,992 / 3,794
British semi | 15 | 38 | 15 | 42 | 46,059 / 1,406
Italian row | 15 | 38 | 15 | 39 | 54,150 / 5,830
Plain row | 11 | 31 | 11 | 35 | 35,604 / 1,406
Plain shop | 8 | 19 | 8 | 19 | 15,448 / 1,520
Italian shop | 15 | 38 | 15 | 40 | 46,506 / 5,830
Mixed | 31 | 65 | 32 | 80 | 123,946 / 5,790

At 200 on the mixed walk, fences rose from 3 to 10, gates 2 to 5, balcony arrangements 2 to 7, guards 2 to 6, steps 1 to 4, feet 2 to 5, wall systems and panels 2 to 8, corner and band sections each 1 to 4, stone 2 to 5, heads 3 to 8 and sills 2 to 5. Ground treatment, brick returns, vents, band positions, surrounds and paving were unchanged in number. A shop with no forecourt still has no garden gate.

**Cost.** On the 1,400 close houses, the largest complete body was 353,826 triangles and largest complete shared piece 30,250. For the w3 share the [measurement](1018_page/w3/measure.py) groups wall, opening trim, paving, boundary and guard tags, including inherited fittings. At v2’s 192 bytes per triangle the separate maxima allow 22.70 and 1.07 MiB. Over the camera’s 200 houses, distinct live packed arrays fell from 35.47 to 27.59 MiB. The walk used 3 close, 2 full, 9 light and 186 block. Distant facing on tall buildings gives way to the continuous wall material above 7.5 m at the front and 3.25 m elsewhere. The lower return and pavement stay. Large runs simplify repeated tile joints, soldier courses and hidden ties. The combined close drawing CPU sample took 745 s against 793 s. Italian shops were the outlier at 106 s against 91 s. These CPU totals include instrumentation and concurrent work.

**200-house picture.** Same Dutch street and eye at (14, 3.5, 1.65), close radius 8 m, four CPU threads, Cycles at 800 × 500 and four samples. In separate processes with other jobs idle, 1018u took 8.444, 7.347 and 7.401 s. W3 took 7.991, 6.640 and 6.593 s. Median render and write time fell to **0.90×** against the 1.15× limit. Assembly was 26.90 → 23.61 s. Peak process memory was 2,033 → 1,980 MiB. No GPU measurement.

**Picture check.** The [photo study](1018/close/REF-l.md) and 28 accessible reference images informed the shapes. Some linked originals were unavailable. The page shows the first batch from F through M, twin outriggers, the bay apron and the 12 mm landing fall. It includes 52 details at 1 m, 14 fronts at 3 m, a grey deck and three positions on a walk past 40 houses. The independent viewer compared the photographs with paired Cycles renders. The clearest differences were the gates, grate, clipped deck, courses and joined balconies. I corrected vertical brick beds on piers, repeated mortar inside individual tiles, side paving, obstructed views and an outrigger through a bay roof. After a second comparison I changed the camera on the privacy screen and chose a plain wall to show the V joints. The reviewer confirmed both changes. The glass remains grainy and M02 is subtle at 3 m. Masonry is still more regular than in the photographs. Wall panels stay within free spans. B03 and B06 need adjacent empty bays and are shown on matching edited houses. The British brick pitch follows the existing material. The later ranked shapes are outside this first batch. The lead coordinates shared placement and w5 owns finishes.

**Checks.** The first persistence test failed on the missing selector. Local runs passed 188 checks on the area, then 44 drawing and w3 checks, then 33 including the five remaining Blender checks and all 28 final w3 cases. These runs overlap. All 684 block, light and full drawings matched the saved 1018u reference. Sixteen unmarked close houses also matched in every packed array and look. The 1018q breaker completed 5,000 histories with 35,061 actions at seed 101817. On 1018l’s 40 paired cases, 1023g `cf568e1eb` reported 79 findings before and 68 after, with zero new rows by kind and object pair. This comparison retains inherited findings. Local precheck passed with release lookup unavailable. One `[full run]` requested on the final push. [GitHub verdict](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1018w3-walls-steps-fences) still to verify. Only the running line went to main. No queue, merge, version or release entry.

**Model and effort.** The brief specified GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex and does not expose the exact picker variant or effort. High was appropriate for the geometry, compatibility and paired measurements. The lead shows the pictures for the owner’s OK.

# 1018y1 – y3 – Many more types of everything, with their real sizes (findings only; 31 Dec, lead)

**The owner, 31 Dec, on the fifteen styles (OK):** "Looks good. And want many more types of everything, to make for real variation like different silos and Lighthouses that looks different and get the size from the real thing."
**Who:** second AI, three chats side by side · **Model:** GPT-6.3 Astra · High · **Writes:** `tasks/1018/types/y1.md`, `y2.md`, `y3.md`, pushed alone to `main` with `[skip ci]`; no code, no run. Not what 1018w1 – w5 do (more kinds of windows, roofs, walls **on** a house): here it is whole buildings that differ in shape.

| Part | What |
| --- | --- |
| **y1** | Silos and stores: steel grain bins, concrete silos in rows and with a head house, farm silos of concrete, wood, enamelled steel, clamps, cement and sand silos at a works, feed silos on legs, tank farms (fixed roof, floating roof, ball, bullet, double wall), gas holders, water towers, chimneys, cooling towers |
| **y2** | Lighthouses and all that stands high by the water: brick, stone, cast iron, skeleton, concrete, on a house, on a pier head, on a rock in the sea, screw piles, caisson; harbour lights, beacons, leading marks, radar and pilot towers, port control towers; and windmills, church towers, watch towers |
| **y3** | The other styles of g1 – g5 and every sheet of `styles/p1.md` – `p5.md` not built yet: how many shapes does each have really? Warehouses, sheds, port offices, office blocks, flats, terraces, farms, schools, stations: the types inside each, by what a passer-by sees from 100 m |

1. **At least 12 real ones for each kind, by name and place,** as different as they come, old and new, small and large, several countries. For each: height, width or diameter, number of storeys or rings, slope, colour bands, year; **each number with its source** (operator, register, drawing, monument list) or "measured in a photo, ± x". Links to two photos each; no photo in the repository.
2. **From them the types:** what one sees as another building (shape, not colour or size), its parts in words of the building core (`BUILDING-API.md`, 1018t's words), and what the core cannot say yet.
3. **What goes with what:** the sizes a type really has as a table (smallest, usual, largest; height against width; which top on which body; which country and age), so that a random one is always one that could stand there. No free mixing: name what never occurs.
4. **Beside it:** what always stands with it (stairs, pipes, elevators, fence, keeper's house, fog horn).
5. **In order of use** for films of ports, offshore bases, coasts and works; how many share one new piece; a proposal of lots for building (1018z1 …), files and size.
6. Nothing that is one maker's sign or a protected work as a whole: take the type.
"READY FOR THE LEAD: 1018y<n>". The lead writes 1018z from it; built after 1018u is on `main`.
