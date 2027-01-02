# 1035 – The whole world: mountains, ways, water, green, and buildings one knows

**Started by:** owner, 31 Dec 2026: "In world generation, we have not looked much at mountains, bridges between all of that, tunnels, underpasses, bike paths, walking paths, mountain roads and all of that throughout the world. Driveway in front of house and all around houses and buildings. Water ways and canals throughout the world. Generating rivers and waterfalls from real-world data. And all kinds of vegetation through all the different types of lands and parks and areas. And different looking water to the real world. Also special buildings like churches different types and how we could generate them to look like the real ones, the same for different types of known buildings and world highlights like the Paris tower, bridges, pyramids and how we can do it without making huge custom models for everything."
**Goes on from:** 0863 (Real place), 1015a, 1020, 1028, 0850 (falls), 0862 (moving water), 0818 (plants), 1018 (buildings), 0904g, i (railway bridges and tunnels).

## What is missing today (read in the code of 1031b, 31 Dec)

| His word | What the app does now | Part |
| --- | --- | --- |
| Mountains | heights every 30 m, so peaks and ridges are round; "rock" is paint from 38° up; no cliff, scree, gully, snow or tree line | **a** |
| Mountain roads | any road, at most 12 % steep, cut into the slope; no hairpin, wall, barrier or gallery | **b** |
| Bike and walking paths, steps | paint on the ground, 1 colour, no edge, no height, no steps | **c** |
| Tunnels, underpasses | a dark mouth for a street; "a footpath" and railways are left out; nothing inside | **d** |
| Bridges | one kind of beam deck, up to 90 m from pier to pier; wider water gets none | **e** |
| Drives, ground round buildings | only the drives the map draws, as paint | **f** |
| Canals, waterways | a canal is a river with a steeper bank; no locks, sheet piles, towpaths, marks | **g** |
| Rivers and falls from data | width and depth by class (a river = 12 m x 4 m); the map's waterfalls and rapids are never asked for; falls up to 10 m, by hand | **h** |
| Different water | one green-brown for all fresh water | **i** |
| Green | 5 plant sets by region, 1020c's fields and woods; no undergrowth, no heights, no season, parks all alike | **j** |
| Special buildings | one plain church; every building one block: the map's `building:part` is never asked for | **k, l, m** |
| World highlights | none | **p, n** |

## How a famous building comes out of small files (decided by the lead, the owner may change it)

Four steps; each is only used where the one before is not enough:
1. **The map's own parts.** Volunteers have drawn many well-known buildings as pieces with height, roof shape, colour and material. That gives the true outline against the sky for nothing (**k**).
2. **The building core dresses those pieces:** walls, windows, buttresses, roof tiles by style and age (**l**, 1018). So a church of the map becomes that church and not any church.
3. **A recipe, a few kB of text,** for what is no house: "four legs that bend inwards, lattice, three platforms"; "a stepped body, 146 m, 51.8°"; "two pylons, main cable, hangers". The recipe names pieces that many share: lattice, arch, cable, dome, column, stepped body, drum, spire. **Twenty pieces, a hundred landmarks** (**n**).
4. **A model of its own** only for sculpture (a statue): left out, or the user's own file at that place.

## Rules for all parts

- **Starts from** `main` when 1031b is on it, else from `origin/task/1031b-real-places` (green); **l** from `origin/task/1018u-styles-in-one` (green).
- **New files only.** `real_place.py`, `place_fit.py`, `place_extras.py`, `real_roads.py`, `real_water.py`, `mapdata.py`, `place_store.py`, `make_place.py`, `ui_real_place.py` belong to others now (1031c, 1020i, k, l, and q here). What a part needs there stands as a list "For z" in its note. **1035z** puts all of them into the app at once.
- **The note first:** `tasks/1035/<part>-API.md` on `main` within the first third (`[skip ci]`): what goes in (plain data as the map gives it), what comes out, units, limits.
- **Read the real thing first:** at least 20 photos opened (links only), sizes from guidelines, drawings or registers with their source or "guess", in `tasks/1035/REF-<part>.md`, early on `main`. How it is **built** decides how it is drawn (`tasks/1034-things-that-look-real.md`, points 1 – 4): wall thickness, joints, edges, what holds what.
- **The map wins over a rule, the user over both.** Each piece has a lasting name, can be changed, moved, deleted, and stays so when the place is made again. A guess is marked as one. The same number gives the same place.
- **Invented places only** in the repository, never the data of a real one.
- **Ends are handed over** as plain data: line, level, width, cross fall, direction, surface. 1020i makes the joint to road and ground.
- **By country and age** where 1020d's tables say so (`core/place_regions/`); what is missing there stands on a list.
- **Cost:** 1 km² of town or mountain with a part on: at most 1.15 x time and memory. Three levels: near (3 m), normal, far.
- **Checked** with 0863a's nasty maps, 20 maps by chance, and 1020a's world check: nothing in a road, in water, in the air, in one another.
- **An agent that did not write it** looks at the pictures beside photos and names what gives them away; that is mended, twice.
- **New test files need a recorded time** before the full run: `python3 tools/ci_status.py --time <the files>`; two chats lost a run to it today.
- **Page** `tasks/1035_page/<part>/` (`tasks/OWNER-PAGES.md`): eye height first, then 30 m, then from above; one grey picture. Every push `[skip ci]`, the last one `[full run]`; `--no-version`, no button. Second AI: "READY FOR THE LEAD: 1035<part>". Claude: "WAITING FOR YOU:" with the page.

| Part | What | Who · model · effort | Starts | His OK |
| --- | --- | --- | --- | --- |
| **p** | Famous and special buildings: what may be shown, what the data gives, which way for each (findings) | second AI · GPT-6.3 Astra · High | **now** | he picks the first twelve |
| **q** | The map is asked for more | second AI · GPT-6.3 Astra · Medium | **now** | – |
| **a** | Mountains | worker · Opus · High | **now** | pictures |
| **b** | Mountain roads | second AI · GPT-6.3 Astra · High | **now** | pictures |
| **c** | Ways on foot and by bike | second AI · GPT-6.3 Astra · High | **now** | pictures |
| **d** | Tunnels and underpasses | second AI · GPT-6.3 Astra · High | **now** | pictures |
| **e** | Great bridges | worker · Opus · High | **now** | pictures |
| **f** | Drives and the ground round every building | second AI · GPT-6.3 Astra · High | 1031c READY | pictures |
| **g** | Canals and waterways | second AI · GPT-6.3 Astra · High | **now** | pictures |
| **h** | Rivers and waterfalls from real data | second AI · GPT-6.3 Astra · High | **now** | pictures |
| **i** | Waters that look different | worker · Opus · High | **now** | pictures |
| **j** | Green of every kind | second AI · GPT-6.3 Astra · High | **now** | pictures |
| **k** | A real building from the map's own parts | second AI · GPT-6.3 Astra · High | **now** | pictures |
| **l** | Churches, mosques, temples | second AI · GPT-6.3 Astra · High | **now**, from 1018u | pictures |
| **m** | Other special buildings: castle, town hall, station hall, stadium, museum, theatre, market hall, airport, power station | – | after l and 1018y3; brief later (lead) | pictures |
| **n** | Landmarks from recipes: the first twelve | – | his pick on p; e, k; brief later (lead) | pictures |
| **z** | All of it in Real place, with ticks; measured on six places | – | a – l; 1020i, k, l; brief later (lead) | pictures |

---

# 1035p – Famous and special buildings: the way for each (findings only)

**File:** `tasks/1035/REF-landmarks.md`, to `main` with `[skip ci]`, early and again as it grows · no code, no run
1. **What may be shown in a picture that is sold.** The owner sells renders and films. For the building itself, its lights at night, its name and its logo, by country: NL, BE, DE, FR, IT, ES, GB, NO, DK, US, AE, EG, JP, CN, AU. Law or the owner's own terms **read at the source**, opened or not opened, date. Known already: the operator of the Paris tower calls day pictures free and the lights protected; so what we light at night gets a plain light of our own. Three columns: free · only without its lights or name · leave out or ask. This is a reading, not legal advice; what is unsure says so.
2. **What the data gives.** For 60 buildings (20 famous, 20 churches and mosques of ordinary towns, 20 others: stations, castles, stadiums, bridges) over 15 countries: does the open map hold them as parts, how many, with heights, roof shapes, colours? Does Wikidata give height, year, architect, material, style? Overture, national 3D data (3DBAG, Germany's LoD2, Switzerland, Japan's PLATEAU, New York): which has the true roof, which licence, may a sold picture show it? Numbers in a table; no data in the repository.
3. **The way for each** of the four in "How a famous building comes out of small files". For 100 landmarks of the world: way 1, 2, 3 or 4, which pieces it needs, how large its recipe would be, how near it comes (30 m, 300 m, 3 km).
4. **The pieces that many share,** in order of how many landmarks each opens; what 1018's core, 0904i's bridges and 1035e have already.
5. **Three recipes written out as text,** to see whether the idea holds: a lattice tower, a stepped or smooth pyramid with its real wear, a suspension bridge. Sizes with source.
6. **A pick list for the owner:** 24 landmarks with one line each: known by whom, way, work, may it be shown. He picks the first twelve.
End: "READY FOR THE LEAD: 1035p".

# 1035q – The map is asked for more

**Branch:** `task/1035q-asked-for-more` · **Area:** `core/mapdata.py`, `core/place_store.py` (only `_WAYS`, `_AREAS`, `query`, `expect`), `docs/COMPANY-USE.md` if a word changes, tests, `tasks/1035/q-API.md`. Alone in these files
1. **The note in the first hour:** the names and fields every other part reads. Then build it.
2. **Newly asked and read as `Thing`s:** `building:part` with `min_height`, `height`, `roof:*`, `building:colour`, `:material`, `:levels`, and `type=building` relations; `waterway=waterfall, rapids, weir, dam, lock_gate, sluice_gate`, `lock`, `lock_name`, `height`, `width`, `intermittent`, `tidal`; `whitewater`; `natural=cliff, ridge, arete, peak, saddle, cave_entrance, spring, earth_bank`, `ele`; `man_made=embankment, cutting, tower, chimney, lighthouse, windmill, obelisk, water_tower, communications_tower`; `historic`, `heritage`, `tourism=artwork, attraction`; `bridge:structure`, `bridge:movable`, `tunnel=culvert, building_passage`, `covered`; on ways `segregated`, `foot`, `bicycle`, `cycleway*`, `sidewalk*`, `incline`, `step_count`, `handrail`, `ramp`, `sac_scale`; on trees and woods `genus`, `species`, `leaf_type`, `height`, `circumference`; `wikidata`.
3. **An older kept place still opens** and says that newer details come with "Get it again". A reader that does not know a tag leaves it alone.
4. **Size:** 1 km² of town and 1 km² of mountain: MB and seconds before and after with invented answers of the same size; at most 1.3 x. Nothing that can be as big as a country is asked for whole.
5. The credit and the question before the first request stay true. No new server.
`changes/1035q.md` only if the user sees anything; else `--no-version`. One full run.

# 1035a – Mountains

**Branch:** the session's · **Area:** new `core/mountain_shape.py`, `core/mountain_kinds.py`, `blender/mountain_pieces.py`, looks only for rock, scree and snow, tests, note, page. Read `core/terrain.py`'s head, `core/ground_looks.py`, `core/place_far.py`, `tasks/1020/REF-far.md` (relief, erosion)
1. **At least eight kinds,** by numbers and not by code: high Alps, Norwegian fjord wall, Scottish and Welsh hills, limestone of the south, desert table and canyon, volcano, green tropical mountain, low wooded range. What makes each one known from 5 km, 500 m and 5 m.
2. **Shape below the 30 m of the data:** ridges sharpened, gullies and spurs that run downhill, layers in the rock, a stream in each gully, **true to the measured heights:** at every measured point at most 2 m off, and nothing flat gets hills. The map's cliffs, ridges, peaks (q) and their heights pull it right. A finer source where a country gives one (list with licence, read at the source; not fetched here).
3. **What a height grid cannot do:** cliffs, overhangs, boulders and rock steps are pieces that stand on and in the ground, along the steep lines; broken by the layers of their kind; no two alike in sight.
4. **What lies on it:** scree fans under gullies, block fields, grass on ledges, snow by height, side and month, glacier with its crevasses and dirt; a tree line that thins out (hands j its zones).
5. **The far land takes the same shape:** a hand-over for 1020h, no step at the square's edge.
6. 2 x 2 km with 900 m of height difference: seconds, memory, triangles; view stays smooth.
Page: each kind from the valley, from the slope, from the air, low sun; grey ones.

## Report 1035a (31 December 2026, Opus · High)

**State:** built, waits for the owner's look at `tasks/1035_page/a/`. No full run yet, not queued. After his OK: `[full run]`, then `--queue --task 1035a --no-version`.

**What is there**
- Eight kinds as rows of numbers: high Alps, fjord wall, Scotland / Wales, southern limestone, desert table, volcano, tropical ridges, low wooded range. A kind is guessed from height, slope, place and
  dryness; the guess is marked and the user's choice wins.
- The land below the data's 30 m: ribs, gullies, flat broken faces, steps, scree fans, block fields, sheep steps. Flat ground gets nothing. A map's cliffs, ridges and peaks pull it right.
- Pieces on the steep ground: rock walls with layers, cracks and overhangs, boulders, loose stones near the eye, a glacier with crevasses, dirt bands and rubble at its margin. Each has a lasting name and
  can be taken out, moved, turned or made larger.
- Snow by height, side and month; a tree line that thins out; both handed to j. Far land by the same rule, for h.

**Measured** (4 cores, no graphics card)
- Measured points: at most 1.5 m off in all eight kinds (289 each); also on 20 chance maps and the nasty maps.
- Step between the square and the far land: 0.0 m.
- A full 1 x 1 km town takes 100 s and 1.9 GB; its mountains add 6 s (+ 6 %) and 0.16 GB (+ 9 %). On an almost empty square, which itself takes 6 s, they double the time: the 1.15 of the brief does not hold there.
- 2 x 2 km: high Alps (1,360 m of height) 20 s, 0.64 GB, 1.7 M triangles; limestone (1,230 m) 34 s, 0.9 GB, 3.7 M. Working the scene out again takes under 1 ms.
  Turning the view on a graphics card was not measured.

**Looked at by others.** Two helpers that had not built it judged the pictures beside photos, one after the other. First round (22 pictures): 1 to 6 of 10. Mended: lines like planks, smooth cloth-like faces, bent blocks,
flat grey scree, smooth ice, bare tropics. Second round (25 pictures): 3 to 7 of 10, most 5 or 6, best the wooded range. Mended after it: rounded clay-like edges, one size of block, tropical ridges without grooves, trees in a
line on the crest, spiky table rims, a white rim on the ice, too smooth British slopes, orange volcano. Nobody judged after that second mending but the worker.
On the final pictures the worker found and mended: comb-like teeth on block edges, and a slit in the land where a wall or the ice crosses the square's edge (with a test).

**Open**
- Seen in the final pictures and not mended: the glacier too smooth near its bank, the Alps too green and soft from the air, the volcano's top too blunt, small teeth left on a few block edges.
- Not in Real place: that is 1035z (its list is in `tasks/1035/a-API.md`, "For z").
- Finer height data per country: the list is in `REF-a.md`; none of the twelve licence pages could be opened from this session (its network refuses them), so every licence there comes from
  search results. They must be read at the source before anything is fetched: that part of the brief is not done.
- The early photo search sent the name "FresingRenderStudy" to Wikimedia as the program's name and asked too fast; stopped, then done with a general name. No photo is in the repository.
- The plants are the app's own; up close they are the weakest thing in the tropical pictures (j).

**Runs:** none on GitHub yet, every push `[skip ci]`. The two new test files (47 tests) pass here. **Model and effort:** right; the shape of rock needed it.

# 1035b – Mountain roads

**Branch:** `task/1035b-mountain-roads` · **Area:** new `core/road_mountain.py`, `core/road_edges.py`, tests, note, page. Uses `core/roads.py` as it is
1. **The line fits the slope:** from the map's line and the ground a road that climbs as real ones do: grade by class (6 – 14 %), at most the real one in a bend, half in cut and half on fill, wider in the hairpin, cross fall inwards; the map's line kept within 3 m. Without a map: from A to B up a slope by itself, with as many hairpins as it needs.
2. **Hairpins** as one piece: inner radius by class and age, widened lane, crown turned over, wall inside and outside, drain, number sign.
3. **What holds the road:** dry stone, mortared, concrete, gabion, anchored walls by height, age and country; rock cut with drill marks, nets, bolts, catch fence; bank with grass; culverts under every gully.
4. **The edge:** steel rail, wood on steel, stone blocks, low wall, posts, snow poles, reflectors; which one where, by drop and country. Lay-bys, passing places on narrow lanes, view points.
5. **Avalanche gallery** with its columns, roof that carries the slope on, and drains. (Tunnels: d.)
6. Gravel and forest roads and farm tracks with wheel ruts, water bars and grass in the middle.
Checks: no step over 10 mm, no lane narrower than its class, a truck of 12 m gets round every hairpin of a main road (0884b's swept way). Page: one pass with 12 hairpins, four countries.

# 1035c – Ways on foot and by bike

**Branch:** `task/1035c-foot-and-bike` · **Area:** new `core/ways_small.py`, `core/way_steps.py`, tests, note, page
1. **Real surfaces with an edge and a height,** not paint: asphalt red and black, concrete slabs, pavers in their bonds, clinker, gravel, shells, wood chips, boardwalk, forest floor, mountain trail with stones and roots, sand, trodden grass. Kerb, board, steel strip or a frayed verge; cross fall; a few puddles; root heaves.
2. **Bike ways as each country has them:** lane on the road, raised track, own path, bike street, two ways on one side; width, colour, line, symbol, separation from walkers; NL, BE, DE, DK, GB, FR, NO, ES, US first. On through crossings, stops, drives and bridges without a gap (`core/road_look.py` has the roundabouts).
3. **Pavements** along streets with dropped kerbs, tactile paving, tree pits; where the map or the country says there is none, none.
4. **Steps** from the map's count or the slope: stone, concrete, wood in the bank, steel; landings, rail, bike ramp, side walls.
5. **Trails:** worn wider at corners, two beside each other where it is wet, stepping stones, small plank bridges and fords over streams, waymarks, gates and stiles (1028b).
6. **Small bridges for them:** wood, steel, concrete, rope; up to 60 m. Larger: e.
7. **Joined up:** the net has no loose end inside the square that the map does not have; everything meets road, square, door and drive in height.
Page: a Dutch street, a park, a wood, a mountain trail, a promenade.

# 1035d – Tunnels and underpasses

**Branch:** `task/1035d-tunnels` · **Area:** new `core/tunnel_ways.py`, `core/tunnel_kinds.py`, tests, note, page. Takes 1015a's `TunnelMouth` along; railway tunnels are 0904i's (`claude/kind-babbage-qirxht`): its mouths and rings are used, not drawn again
1. **Mouths** of ten kinds: rock without a wall, stone arch, concrete slab, bell mouth, slanted, with a gallery, twin tubes, city underpass with ramps, canal tunnel, animal passage under a road.
2. **Inside, so that a camera drives through:** round, horseshoe, box; lining, joints, water stains; lamps denser at the mouths, signs, emergency bays and doors, fans, cable trays, kerb, drains; light that falls in from the end.
3. **The ground above stays whole:** the tunnel lies under the terrain and is seen only at its mouths; the hole in the ground fits the mouth without a slit. Least cover is checked; not enough: cut and cover, or refused with a sentence.
4. **Underpasses** for people and bikes under roads and railways: ramps and steps, tiles, wall art (invented), mirrors, lamps, drain at the low point; NL and DK wide and bright, older ones narrow. Culverts for streams and ditches.
5. **From the map:** `tunnel`, `layer`, `covered`, `building_passage`; two levels crossing keep 1015a's free heights.
6. A drive through 600 m with a bend and 5 % slope as proof: pictures at six places; no light leak.

# 1035e – Great bridges

**Branch:** the session's · **Area:** new `core/bridge_kinds/` (one file a kind, found by itself), `core/bridge_plan.py`, `blender/bridge_pieces.py`, tests, note, page. **Not:** beam bridges to 90 m (1015a), railway kinds (0904i: read its branch `claude/kind-babbage-qirxht` first and take its members, rivets and bearings)
1. **Twelve kinds:** box girder in cantilever, steel arch over and under the road, concrete arch, stone viaduct and aqueduct, truss, cable stayed (fan, harp, one or two pylons, leaning), suspension, bascule, lift, swing, Dutch draw bridge, long low causeway. Spans 40 to 2,000 m.
2. **One is proposed by itself** from what it crosses, width, height, class of road, age and country, and by the map's `bridge:structure`; every one can be chosen, and every number typed.
3. **It could stand:** cable in its true curve, hangers upright, deck depth to span, pylon height to span by the usual ratios; refused with a sentence when it cannot. No proof of strength, and it says so.
4. **Built as it is built:** plates, stiffeners, bolts or rivets by age, saddles, anchor blocks, dampers, expansion joints, inspection cradle, lamps, wind shields, ship's radar marks, fenders round piers in water.
5. **Movable ones move:** one slider 0 – 100 %, barriers and lamps along with it, as an ordinary joint of the app.
6. **Water and road traffic pass:** clear height and width by the waterway's class; no pier in the fairway.
7. A 1,400 m bridge: under 400,000 triangles near, 20,000 far.
**These members are the landmarks' too** (n): each is called with plain numbers and no road is needed.
Page: each kind from the bank, from the deck and from a boat; grey ones.

## Report of 1035e (31 Dec 2026, Opus · High; the right choice: shapes that must fit each other)

**What changed:** twelve kinds of great bridge, one file a kind (`core/bridge_kinds/`), the choice and its numbers (`core/bridge_plan.py`), the members the landmarks can take too
(`core/bridge_members.py`), deck, piers, abutments, signals and marks (`core/bridge_deck.py`), the mesh at three levels (`core/bridge_build.py`), the great bridges of a Real place
(`core/bridge_place.py`), objects, looks and joints (`blender/bridge_pieces.py`, `blender/bridge_looks.py`). Only new files. Hand-over: `tasks/1035/e-API.md` with "For z"; sources:
`tasks/1035/REF-e.md`; page: `tasks/1035_page/e/`. No button in the app, no new saved field.

**Tested and measured** (web machine, 4 cores, no graphics card)
- 1,400 m suspension bridge: 385,000 triangles near, 20,000 far (limits 400,000 and 20,000).
- 1 km² place without the bridges 14 s and +1.7 GB; a bridge on it 0.04 s to plan, 1.0 s for the first (with its materials), 0.2 s after that, no memory that could be measured: far inside 1.15x.
- The free way for ships is measured on the finished shapes, open and closed; nothing that moves touches what stands at 30, 45, 60, 80 and 100 % open; every level is a sound mesh.
- The nasty maps and 20 maps by chance through the world check: no fault. 281 random inputs: 225 refused with a sentence, none crashed.
- Two looks by an agent that did not write it, beside photos: 25 points each. After the first: sloping end posts, laced members, bearings, dressed stones, period lamps, calm concrete.
  After the second: signals on posts of their own, level barriers, truss feet and shoes, the lift's wheel beams and winch room, hinges and braces of the draw bridge, bigger tower feet, the canal's railing.
  Not mended: dirt and repairs on the road, rows of small rivets on every joint plate, rust that starts at the joints only, plants in the stone.

**Runs:** none on GitHub (every push `[skip ci]`); the one `[full run]` comes after the owner's OK. `main` (0.2.752, with 1031b) is merged in; the tests ran again on that.

**Open:** ratios without a source are marked as a guess in the plan. Railway kinds are 0904i's. The window with kind, numbers and slider, and the fit to real roads, are 1035z's ("For z").

# 1035f – Drives and the ground round every building

**Starts:** now (1 Jan; 1031c's one red test is about the far land and is mended in 1038b) · **Branch:** `task/1035f-drives`, from `origin/task/1031c-gardens-and-streets` · **Area:** new `core/place_forecourt.py`, tests, note, page
# 1035f – Drives and the ground round every building

**Starts:** when 1031c says READY (its gardens and drives are the base) · **Branch:** `task/1035f-drives`, from 1031c's · **Area:** new `core/place_forecourt.py`, tests, note, page
1. **No house without a way to it:** street → drive or path → door, garage, bike shed. One car, two, along the side, shared, a farm's, a U in front of a villa; from the map's own drives, else a guess by kind, plot and country.
2. **How it is laid:** clinker, slabs with grass between, gravel in a steel edge, asphalt, printed concrete, two strips, sand; dropped kerb and gutter at the street, slope that a car can take (≤ 15 %, no scraping), drain at the garage.
3. **Round every other building:** apron and turning space at halls and docks, delivery yard behind shops, school yard, church path and square, forecourt of an office, hospital drop-off, petrol station, farm yard; bays with lines, islands with planting, fire lane, bin place, bike stands.
4. **The foot of the wall:** a strip of gravel or slabs, door mats, ramps, cellar lights, down pipes' ends.
5. Wear where wheels turn, oil under the parked car, moss on the shady side (hands 1020e its marks).
Nothing on a neighbour's plot; a truck gets to every dock. Page: ten plots of five countries, two halls, a school, a church.

# 1035g – Canals and waterways

**Branch:** `task/1035g-waterways` · **Area:** new `core/waterway_banks.py`, `core/waterway_things/`, `core/locks.py`, tests, note, page. Quays: 0860g and 1015a, used as they are
1. **Cross sections** by class and country: Dutch ring canal and polder ditch, town canal with brick walls, ship canal with sheet piles and a cap, English narrow canal with towpath, French one with plane trees, Venetian walls with steps and algae, concrete drain, irrigation canal, rice terraces.
2. **Banks:** reed, willow mat, stone pitching, sheet pile, timber boards, concrete, gabion; the wet and green band; a bank that crumbles.
3. **Locks** of four sizes with gates that open (one slider: gates, paddles, level), chamber walls, ladders, bollards, lights, keeper's house; weirs beside them; sluices, pumping station, siphon, flood gate. The water stands at the right level on both sides.
4. **What marks a waterway:** buoys, posts, day marks and lights, signs, kilometre stones, groynes, training walls, dolphins, landing stages, houseboats' berths, ferries' ramps.
5. **From the map:** canals and rivers by class (CEMT where it is given), width and depth; bridges over them get their free height (e, 1015a).
6. Water levels: a canal is level from lock to lock.
Page: eight waterways at eye height and from a boat.

# 1035h – Rivers and waterfalls from real data

**Branch:** `task/1035h-real-rivers` · **Area:** new `core/river_shape.py`, `core/river_data.py`, `core/falls_from_map.py`, tests, note, page. Uses `core/water.py`, `core/falls.py`, `core/moving_water*.py` as they are
1. **How much water:** discharge from open data by reach (HydroRIVERS says it may be used commercially: read its licence whole, also redistribution and credit; and what else there is), from the rain area in the heights as the way out. **No request is built here;** what would be asked, how many MB and of whom stands in the note for z. From discharge and slope: width, depth, speed, in agreement with the map's outline.
2. **A river has a shape:** pool and riffle, deep outside and gravel bank inside of a bend, islands, side arms, braided gravel rivers, dry beds of the south, delta, estuary with tide; high and low water as a slider.
3. **What lies in it:** boulders, gravel, sand by slope; driftwood; undercut bank with roots.
4. **Waterfalls and rapids where they really are:** the map's `waterfall`, `rapids`, `weir`, `dam` and steep steps in the heights together; height from the map, else from the ground on both sides, marked. The ground gets its step there (30 m data has none), the pool below it, the wet rock beside.
5. **Falls higher than 10 m** (0850a's end): thin veil, horse tail, steps, block fall, wide curtain, up to 300 m; water that tears into mist, spray below, wind. How it can be done with 0850's drops, tried and measured; at most 2 x the render time.
6. A stream from its spring to the lake without a break: one level line, never uphill, no seam.
Page: a mountain brook, a gravel river, a lowland river, four falls.

# 1035i – Waters that look different

**Branch:** the session's · **Area:** new `core/water_kinds.py`, `blender/water_look.py`; in `core/water.py` and the water's shader only the place where `FRESH` is read; tests, note, page. Read `core/sea.py`, `core/sea_types.py`, `core/moving_water_look.py`, `core/underwater.py`
1. **At least sixteen waters,** from measured values where there are any (absorption, scatter, clarity as Secchi depth; sources): mountain spring, glacier milk, alpine lake, peat brown, lowland river, flood brown, Dutch canal, duckweed ditch, algae pond, harbour, estuary, North Sea, Norwegian fjord, Mediterranean, coral lagoon, open ocean, salt lake, swimming pool.
2. **From physics, not from a colour:** what is dissolved and what floats in it gives colour by depth, how far one sees the bed, the shine under a low sun. Bed colour counts: white sand turns shallow water turquoise by itself.
3. **On the surface:** foam that fits the water, duckweed, leaves, pollen, oil film, ice thin and thick; ripple by wind and by shelter.
4. **Two that meet mix:** a brown river into a blue sea, over tens of metres, no line. Along one river from clear to dark.
5. **Chosen by itself** from place, kind, slope, ground and month (the rule in `core/water_kinds.py`), said as a guess; the user picks another and types the clarity in metres.
6. **The same water** above and below the surface, near and far, in Cycles and EEVEE, with 0862's moving water, falls and wakes. Today's projects look as before until one is picked.
7. At most 1.1 x the render time.
Page: all of them over the same bed with a scale at 0.5, 2 and 6 m; then six in their own land beside a photo.

# 1035j – Green of every kind

**Branch:** `task/1035j-green` · **Area:** new `core/green_kinds.py`, `core/green_plan.py`, plant rows in new files of `core/plant_sets/`, tests, note, page. Read `tasks/0818/PLANT-API.md`, `tasks/1020/LAND-API.md` (on 1031b's branch); `core/place_land.py` stays as it is and calls this later
1. **What grows is a layer cake:** ground, herbs, shrubs, young trees, trees, dead wood; for at least 30 kinds of land: beech, oak, spruce, birch and mixed wood, plantation in rows, river wood, swamp, heath, moor, dune, salt marsh, reed bed, hay meadow with flowers, pasture, verge, waste ground, scrub of the south, olive terrace, savanna, steppe, half desert, rain forest, mangrove, alpine meadow, dwarf shrubs, tundra, and more. Kinds, shares, heights and plants per 100 m², with source.
2. **Parks have a style:** English landscape, French garden with cut hedges, town park of 1900, seventies estate green, pocket park, Japanese garden, botanic garden, cemetery with yews; beds, lawns mown and wild, avenues, ponds, single old trees.
3. **By height and side:** zones up a mountain (with a), wetter in the gully, drier on the south side, wind-bent at the coast.
4. **By month:** green in spring, flowers, dry in August, autumn colours, bare in winter (0818 kept `autumn` and `bare` free for this); one slider for the whole place.
5. **Edges are the most seen:** wood to field, reed to water, hedge foot, foot of a wall; nettles at the ditch.
6. **It hangs together:** young trees near old ones, clumps, gaps where one fell, paths kept free, none under a bridge.
7. Missing plants: at most 25 new rows, in the ways of growing there are; the rest on a list.
Within 0818's limits; 1 km² of wood at most 1.2 x today's. Page: 12 kinds of land and four parks at eye height, one place through four seasons.

# 1035k – A real building from the map's own parts

**Branch:** `task/1035k-real-parts` · **Area:** new `core/real_parts.py`, `core/parts_roofs.py`, tests, note, page. Reads tags as q names them. Not: `real_houses.py`
1. **From an outline and its parts to one building:** height, `min_height`, levels; gaps closed, parts that lie in one another cut, what floats is carried by a guess or left out and named. The outline alone is drawn where no part covers it.
2. **All roof shapes the map knows:** flat, gabled, hipped, half-hipped, gambrel, mansard, skillion, pyramid, round, dome, onion, cone, saltbox, sawtooth, and spires; direction and angle; on skewed and many-cornered outlines, water-tight.
3. **Colours and materials** of the map become looks of the app; missing ones follow the neighbours and the use.
4. **What each part is** worked out: nave, aisle, tower, choir, dome, porch, wing, stair tower, chimney, with how sure. So that l and 1018 can dress it: handed over as 1018's building (`tasks/1018/BUILDING-API.md`), with that part's walls, windows and roof style.
5. **Broken data is usual:** heights missing, in feet, in the wrong part, parts outside, 900 parts for one tower: a list of 25 nasty ones, invented.
6. **Judged:** 12 invented buildings in the way real ones are drawn (village church, cathedral, mosque, castle, station, town hall, tower block, stadium …): plain block, then parts, then dressed.
One building ≤ 0.1 s; 200 in a place ≤ 5 s. Also useful with 3DBAG's roofs (say how).

# 1035l – Churches, mosques, temples

**Starts from** `origin/task/1018u-styles-in-one` · **Branch:** `task/1035l-worship` · **Area:** new files in `core/building_styles/` and `core/building_pieces/` (`tower_tops.py`, `church_windows.py`, `buttress.py`, `domes.py`), new `core/building_kinds_worship.py`; in `building_kinds.py` one line; tests, note, page. Read `tasks/1018/styles/p4.md` sheets 5 and 8, `tasks/1018/types/y2.md` (church towers) when it is there. Not: what 1018w1 – w5 change
1. **At least sixteen types** as data, each from three real ones with sizes and source: north German and Dutch brick village church, Romanesque, Gothic town church and cathedral, English parish church with square tower, Norwegian white timber and stave church, Alpine onion tower, Baroque front, Mediterranean whitewashed with bell wall, Greek cross with dome, Russian domes, American white steeple, a modern concrete one, chapel; mosque with one dome and with many, minarets of three lands; pagoda and temple hall; Hindu temple tower; synagogue.
2. **What the core cannot say yet:** aisles with their own roofs, transept, apse with many sides, buttress and flying buttress, tower in stages with setbacks, belfry, tower tops (needle, broach, onion, helm, lantern, battlement), pointed and round windows with tracery and coloured glass, rose window, portal in steps, dome on drum, minaret, clock, cross or crescent, weather vane.
3. **It works on a given outline and on k's parts,** so that the tower stands where the real one stands, with its real height.
4. **What stands round it:** church yard with wall, yews, graves (no names), lime trees, path, lych gate; forecourt with fountain.
5. **With respect:** shapes and usual signs only; no writing that means something, no copy of a protected new building.
6. Three levels as 1018c; glass lit from inside at night by our own light.
Page: each type from the street, 3 m close, and four in their village.

---

## Reports

### 1035j · Design

The worker owns green_kinds (stand recipes and calendar), green_plan (terrain masks and visible plants),
the eight new plant rows, tests, pictures and report. The independent observer reads only, comparing two
successive picture sets to the reference photos and reporting faults. No shared maker changes.

### 1035j · Report · 31 Dec 2026

[Pictures for the owner](1035_page/j/README.md) · [Progress](1035/j/PROGRESS.md) · [How to connect it](1035/j-API.md) · [Photographs, sizes, densities and missing plants](1035/REF-j.md)

Built on 1031b at 7fcb2ac4c, branch `task/1035j-green`. No version, queue, merge, button or saved fields.
The task row requested GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not
expose the exact picker setting. High was appropriate for the geometry, window boundaries and measurement.

* 32 land recipes and eight park layouts. Ground paint and up to five planting layers share a mask.
  A visible window gives individual plants with lasting names. Edits win over tags, then regional guesses.
  One month changes leaves, grass and flowering without reseeding. The fitted grid, water, mapped paths,
  bridge spans and extra exclusions decide where plants may stand. A local tree line and wind mask can override site guesses.
* Eight new 0818 rows. Across all four variants the largest meshes were 88,210 triangles near,
  27,599 light, 1,390 far and 26 in the view. No new growing method. Dead wood is a standing snag.
* The independent observer compared two sets against the photos. After the first I filled out the grass and
  undergrowth, gave the ground relief and moved the camera between rows. After the second I restored the
  missing side of the garden, took the path round the pool, darkened trunk feet and refined the flowers.
  The pictures are Cycles on CPU in Blender 5.2.3. Angular leaves and the finite plots are still visible.
* Local checks passed. 13 new tests, 28 shape checks on the new plants, 170 regional, land and world checks,
  and eight Blender region tests including brightness and coverage across levels. The 1020a check used
  all ten 0863a maps with an invented wood added (central 100 m square) and 20 random maps, at far detail.
  It found one young stem in an older one during development. A clearance check across window boundaries fixed it.
  The test file carries its time from main's ci_status --time, which 1031b predates. Local precheck passed.
* One final push requests a full run. The Cloud connection permits Git over HTTPS for selected repositories.
  The Actions API is unavailable here. The lead should verify the verdict before taking the branch.

#### Cost on the four-core Linux Cloud machine

[Repeat the measurement](1035_page/j/measure.py). Invented 1 km² plots, 1 m grid, NL profile. Median CPU seconds
of five warm plans after one start, and peak process MiB including the place, each case in a fresh process.
The comparison replaces 1020c's compact land plan with this compact planting plan. It excludes drawing, expanding
visible windows and unrelated land furniture. The first wood measurement loaded the world atlas separately
and used 321 MiB. The planner now accepts the maker's region and can use a supplied country directly.

| Place | 1020c seconds → 1035j | Time ratio | Peak MiB | Memory ratio |
| --- | --- | --- | --- | --- |
| Wood | 0.1867 → 0.1043 | 0.56 | 213 → 210 | 0.99 |
| Mountain | 0.1645 → 0.1137 | 0.69 | 288 → 288 | 1.00 |
| Town and park | 0.8665 → 0.9700 | 1.12 | 257 → 257 | 1.00 |

For 1035z, share parcel ownership and replace coarse vegetation once. Pass the fitted region, exclusions, water
and height information. Add one month slider, retain edits on remaking and measure the complete maker.
The pictures still need the owner's OK.
### 1035h · Rivers and waterfalls · 31 December 2026

[Review page](1035_page/h/README.md) · [For z](1035/h-API.md) · [35 references](1035/REF-h.md) · [Progress](1035/h/PROGRESS.md)

* Built on `task/1035h-real-rivers` from 1031b at `7fcb2ac4c`. New core files only. The lead has the owner check and the train. No version, button, request or real place data. The starting row and two notes went to main. The 1031b base predates this brief, so keep the other parts' reports when bringing the files together.
* One downhill surface through the mapped drops to the receiving level. Matched discharge rows or a catchment and runoff estimate, map widths, speed and depth estimates, changing stage and tide, bend scour, bars, braids, islands, dry channels, delta mouths and bank pieces. Mapped waterfall, rapids, dam and weir or estimated terrain steps. Five fall styles to 300 m with 0850 drops, splash, blown mist and wet rock. The ground and surface share stations. User edits are inputs keyed by lasting names.
* HydroSHEDS v1 licence read through both exhibits. Commercial use has conditions. No redistributable reach database assumed. See the note for credit, size, terms, alternatives and the local fallback.
* Local Linux, four CPU cores, test venv, Blender 5.2.3. 334 passed across test_real_rivers, test_water_drop, test_water, test_falls, test_falls_real_place, test_world_check and test_nasty_maps. Includes 20 seeded maps with 1020a, stream cases from 0863a, actual 0850 point trajectories and all five 300 m profiles. The 1031b tool predates --time. Ran main's timing tool and yardstick with the branch code and tests in scratch and brought back the recorded time.
* Normal detail, 1 km², 1025² heights, one process before and after adding the plans, elapsed seconds and peak MiB. Mountain with 14 streams 2.825 → 3.006 (1.064×), 263.1 → 263.1. Town with 3 streams 19.252 → 19.303 (1.003×), 270.0 → 271.3. The first mountain attempt exceeded budget. Reduced normal and far noise and scatter. Repeat with `tasks/1035_page/h/measure.py mountain` or `town`. These measure place generation plus river plans, before Blender expansion.
* Cycles CPU 384 × 240, 3 samples, same geometry and camera, plain sheet then 0850 effects on, two pairs. 10 m 5.33 → 6.53 s and 3.21 → 3.66 s. 300 m 6.86 → 7.78 s and 5.19 → 8.35 s. Worst 1.61×. Repeat with `draw.py <output-folder> 384 3 ten bench`. No GPU or Windows measurement.
* Independent picture reader `eyes` twice. Round one found a dark seam, uniform shelves, few brook stones and repeated banks. Mended station spacing, shelves, boulders and bar profiles. Round two still saw dark gaps at impact, projecting wall stones, glare and pale banks. Limited overlapping mist cards, kept strands to impact, moved rubble to the foot, changed light, trees and bank edges. The demonstration cliffs still look regular.
* For 1035z, pass directed, clipped map lines and matched data. Apply the bed and end joints, keep structures clear, connect the controls and replay edits. A dam marks the water drop only. Runoff, inferred falls, bed material, shapes and tide response are drawing estimates. The terrain fallback misses drainage outside the supplied heights. No live service or saved-place integration tested.
* Codex (GPT-6 family). Task table requested GPT-6.3 Astra · High. The exact picker label and effort are unavailable here. High was appropriate for the geometry and measurements. Local precheck passed (release lookup unavailable). One final full run requested on the branch. Verify its verdict before queueing.
### 1035i – Waters that look different (Opus · High; 31 Dec 2026, pictures for his OK)

**What is there.** Nineteen waters, each made of five numbers (algae, mud, glacier flour, peat brown, red salt life); colour, clarity and
what a metre takes away are worked out from measured curves, and so is what the bed gives. Foam, duckweed, leaves, pollen, oil, floating
algae, thin and thick ice lie on any of them; wind roughens a water, banks and woods calm it. Waters that meet are mixed with billows
over tens of metres; a river can change along its way. The app guesses the water from the map, the country, the ground, the height and
the month, and says so; the user picks another or types the clarity in metres. How to use it, and the list "For z": `tasks/1035/i-API.md`;
sources and photographs: `tasks/1035/REF-i.md`.

**Measured** (16–24 samples, 640 x 400, Cycles on the 4-core web machine, today's water = 1): lake 1.06, ditch 0.99, river in flood 1.02,
moor brook 1.11, a sea one looks into 1.14 (today's sea lets no light through). **Two of five are a little over the 1.1 asked for.** Memory: no new geometry.

**Looked at twice** by an agent that did not write it, beside the photographs. Mended: orange mud, purple peat, a North Sea too clear,
foam like torn paper and in bars, oil like a map, equal ripples everywhere, a shore like mist, duckweed like paint, algae like smoke.
EEVEE was tried in the real Blender (moor and spring basins, small, no graphics card): the bed was grey, now it has the water's colour;
on a graphics card nobody has seen it yet. Left: the sea's edge has no foam or wet sand; very clear waters look alike over 2 m of water (so they do outside).

**Not as the brief says**
* Four files changed in more places than where `FRESH` is read: `surroundings.py` and `underwater.py` (the sea and the under-water view take
  the picked water), `moving_water_look.py` (two outputs), `maker_water.py` (the pick on a body). Each only acts once a water is picked.
* A picked water has no dark wet rim on its bank: today's rim draws a white line round every pond (a fault of its own, for the lead).
* A river cannot end in the sea today, only in a lake; the page shows the lake. The brown fan in the sea works.
* From under the surface: the sea and the quay only. A lake or a river has no under-water view yet.
* 1020a's world check looks at pieces that stand wrong; this part adds no pieces, so there is nothing for it to look at. The nasty maps
  and twenty maps by chance run through the new rule.

**Tests.** The new files and all tests that name the changed files pass on the web machine. The `[full run]`, the queue and `--no-version`
come after his OK. **Effort:** High was right (physics and shader in one); no run on GitHub so far.
### 1035b · Mountain roads · 31 Dec 2026

[Pictures](1035_page/b/README.md) · [31 references](1035/REF-b.md) · [For z](1035/b-API.md) · `task/1035b-mountain-roads` from 1031b at `7fcb2ac4c`.

- Built the two new core files. A mapped way uses the existing roads spline with a 3 m corridor check. A climb between two points solves for the number of returns, fits their tangents and pins both end heights. Grades by class, widening, crown reversal, cut and fill, numbered returns, walls, rails, bays, gallery, drainage and loose tracks share the same sections. Three detail levels, named pieces, replay of changes and plain end data.
- **Checked locally** on 4 Linux CPU cores. 44 new tests and 220 from roads, nasty maps, world check and steering passed. 0863a’s ten maps gave 74 usable lines and five explicit refusals (three too tight, one missing height, one beyond 100 km). 20 seeded layouts checked post feet and clearance with 1020a in the finished shoulder datum. All 25 paved stretches meet within 10 mm at all three levels. A 12 × 2.55 m rigid body with 9 m ahead of the rear reference and 3 m behind clears all twelve main-road returns in 0884b by at least 1.86 m on the centre line, using both lanes. This is a visual check only.
- **Picture checks** in Blender 5.2.3 CPU. One independent agent, photo_review, twice. First round exposed a cropped turn, dark sky, sharp repetitive hills, cloudy asphalt and open parapet ends. Reframed the pass, varied traverses and bays, smoothed and relit the hill, refined paving, stone joints and signs. Second round confirmed the visible twelve and found a bare gallery edge, stripes on the wall and interrupted track bars. Added a sill and pipe brackets, varied individual stones and followed the ruts across the whole track. The climb is still regular and ends in open ground.
- **Limits** · Single slope, no route search round buildings or water. Unsafe lines are handed back for ordinary treatment. Wall dimensions, truck proportions and regional choices missing in 1020d are scenic estimates. The 20 layouts exercise generated supports in isolation. End joins belong to 1020i, terrain clipping, exclusions, edit storage and the app to 1035z. No version, button, queue or merge.
- **Run** · One final [full run] requested. Actions API unavailable with Git-only access here, so the lead needs the remote verdict. Timing recorded with main’s 1022 tool and the 1031b modules (the branch predates that command). Assignment GPT-6.3 Astra · High. Runtime identifies itself as GPT-6 Codex without a verifiable picker label or effort. High was appropriate for the geometry.
- **Cost** · `~/venv/bin/python tasks/1035_page/b/pass_views.py --cost` on this Linux machine, after rendering finished. Build the 1 km² test town, retain it and add the separate twelve-return climb at normal detail. 16.122 → 16.354 s (1.014×), peak process memory 225600 → 225600 KiB (1.000×). The town’s earlier peak covers the extra 9.63 MB of mesh arrays. Near, normal and far have 825876, 284956 and 53308 triangles respectively. This measures the core only. Measure the combined scene again in z.
### 1035c · Ways on foot and by bike · 31 Dec 2026

**For the lead** — `task/1035c-foot-and-bike` from 1031b at `7fcb2ac4c`. [Five places and a grey view](1035_page/c/README.md) · [progress](1035/c/PROGRESS.md) · [API and For z](1035/c-API.md) · [29 photo references](1035/REF-c.md). No version, button, queue or merge. Owner picture approval remains open.

- Built two offline core modules. Fitted lines become solid walking and cycling surfaces with edges and cross fall. Nine country profiles use 1020d plus named guesses. Includes road sides, dropped and tactile crossings, tree pits, stair flights, worn trails, stream crossings and four bridge constructions through 60 m. Names, edits, mesh face ranges for replacing trail objects and actual end cuts pass to z.
- The first test failed on the missing maker. **76 new tests passed**, including 20 seeded layouts with the 1020a checker and a failing-placement control. Another **183 passed** in test_nasty_maps, test_world_check and test_place_region. The base predates `--time`, so main's timing tool ran against the branch tests and recorded the time. No CI tools changed.
- `~/venv/bin/python tasks/1035_page/c/check.py` adds a fitted walk and a cycle path to each of 0863a's ten maps, which lack their own. No new wrong findings on 280 sections. The deliberately misplaced control on the decks map still triggers the road rule. This checks sampled feet and outlines, not every triangle or arbitrary imported networks.
- With `cost` on that script, Linux cloud CPU, 4-core quota, 1 km² invented town, 1,150 buildings, 154 road rows, 347 extra pieces in normal detail. Real place 12.420 s, extra build 0.090 s, **1.007×**. Peak process RSS 237,264 KiB before and after, **1.000×**. Peak RSS can hide allocations below the earlier high-water mark. Excludes Blender drawing, ground fitting and later integration.
- `pictures.py` made the 16 Cycles views in Blender 5.2.3. Independent agent `photo_review` compared both passes with the photos. Mended the crossing, shade, path bends, stair bank and deck joints first. Then fixed the dividing kerb, wet edges, fence, hillside planting and quay paving. No other writers. The wet patch, rail fittings and buildings are simplified.
- **Limits** — The map caller must supply fitted heights, contact stations and split nodes. A shared cut handles two arms and a straight T. Complex mouths, terrain cuts and trimming road lanes belong to 1020i. z connects these to Real place, saved edits and 1028b assets. The sizes are visual estimates. Tunnels go to d and longer spans to e.
- **Run** — One final `[full run]` push requested. Git over HTTPS is available here, the Actions API is blocked by the selected-repository policy. Check the verdict before queueing. The 1031b base lacks this brief, so the task file here is main's text with this section appended. Retain the other reports when combining branches.
- **Model** — Codex GPT-6. The brief names GPT-6.3 Astra · High. The exact picker label and effort are unavailable in this session. High is appropriate for the geometry and independently checked joins.
### 1035f · Drives and the ground round every building · 1 Jan 2027

[Pictures for the owner](1035_page/f/README.md) · [Progress](1035/f/PROGRESS.md) · [For z](1035/f-API.md) · [28 photographs and estimates](1035/REF-f.md)

- **Built on** `task/1035f-drives` from 1031c at `4f8d89a8d`. The timing, running row and dependencies follow the 1 Jan brief on main. The running row and both notes alone went to main. No queue, merge, button or version. Lead review and owner picture approval still needed.
- **Access** — Mapped drives, shared and individual access, side drives, a farm and a villa loop. Paths reach doors and sheds and can go around obstacles. The whole width must fit. One fall across the plot eases in and out. Reject a car route above 15% or with a change above 8 percentage points per metre. Seven finishes, low kerbs and gutters, garage drains, wall strips, mats, ramps, grated lights and pipe shoes. Three distances, repeatable names and edits. The caller retains the edits.
- **Larger sites** — Both halls leave a straight 4 m reverse and a 24 m turning circle for each of the three loading doors. These are allowances for one rigid truck at a time. The rear shop shutter and parking aisles stay clear. Separate school, church, office, hospital, fuel and farm layouts. Wear marks go to 1020e, openings and levels to 1020i. No vehicle simulation. A bad fit is reported, including an impossible dock. Give fitted outlines and obstacles, one street edge per parcel, up to 500 m. Local sizes and missing finishes are estimates.
- **Checks** — The first test failed on the missing module. Then 53 passed in `tests/test_place_forecourt.py` with time recorded by `tools/ci_status.py --time`. Includes all 18 examples, 0863a house outlines, 20 seeded plots with water and rotated streets checked with 1020a, grade transitions, deleted map ways, diagonal mouths, blocked docks and reordered door ids. Another 200 passed in test_nasty_maps, test_world_check, test_garden_life and test_place_region. Ruff and local precheck passed. One [full run on the branch](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1035f-drives) requested in this final push. The brief flags the inherited far-land test for 1038b.
- **Cost** — Linux cloud worker, four CPU cores, 1 km² invented grid, 720 houses. With the normal plans for all plots retained, 11,520 pieces. The first run exceeded the budget. Fewer grate faces and simpler margins at normal distance brought the final run from 25.70 to 27.14 seconds (1.056×), 1,123 to 1,185 MiB peak RSS (1.055×). Repeat with `~/venv/bin/python tasks/1035/f/measure.py`. This measures place_fit plus planning and meshes. App installation, scene assembly and rendering cost remain for 1035z.
- **Pictures** — Blender 5.2.3 CPU. One independent agent, photo_review, compared two rounds against the photos. Fixed gravel through grilles, edge courses, grass at the kerb, missing kerb joints, blank loading aprons and repeated tyre dashes. Simple buildings, street continuation, vegetation and wear display are picture context. 1035z connects actual fitted land, garden reservations and the edit layer. See the rendering script beside the progress note.
- **Effort** — The brief assigns GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose the picker setting for verification. High was appropriate for the geometry, collision tests and memory work.
### 1035l – Churches, mosques, temples · 31 Dec 2026

[Owner's pictures](1035_page/l/README.md) · [Progress](1035/l/PROGRESS.md) · [Map handoff](1035/l-API.md) · [Sizes and sources](1035/REF-l.md)

**For the lead.** The 23 exteriors are ready for a look on `task/1035l-worship`, based on 1018u at `f1dd1c527`. Please show the pictures for the owner's OK before queueing. The base predates this shared brief. Keep the current brief and append this report if other reports have arrived. No queue, merge, button or version change here.

**What changed.** The catalogue covers the northern brick church through to the wayside chapel, four mosque variants with three minaret traditions, the pagoda, temple hall, South Indian tower and synagogue. Each has three comparisons in the reference note. A further North German check was [Suurhusen](https://en.wikipedia.org/wiki/Leaning_Tower_of_Suurhusen), original width 9.35 m and brick tower height 27.37 m ([photograph](https://commons.wikimedia.org/wiki/File:Suurhusen_kirche.jpg)). The shared northern type uses a 9.6 m wide hall and a 22 m saddle tower. The catalogue dimensions are estimates. No surveyed site, copied building, inscription or external picture is in the scenes.

The single import in the kinds module exposes `worship.draw`. It returns 1018c geometry, piece names and notices about estimates. The drawing includes separate aisle roofs, crossings and polygonal apses, stepped piers and flying arches, staged towers, belfries, domes, clocks and finials. Recessed doors, tracery and coloured glass appear up close. The glass uses our own emission after dark. Optional grounds include a low wall, yews, limes, unmarked graves, gate and path, or a fountain forecourt. Reuse the edit dictionary with the same source names to keep moves, changes of appearance and deletions.

**Pictures.** The 56 Cycles views include all 23 pairs from the street and about 3 m away, four village settings, 30 m, overhead, grey, lit glass and a comparison of two tower placements. The independent `photo_review` agent compared pictures with references twice and wrote no code. After the first pass I corrected brick direction, framing, tower proportions and the saddle roof. After the second I closed aisle ends, repaired the plinth, added corner piers, strengthened the stave roof and porch, and added posts and rails to the pagoda. A final close view caught a panel over the door after a formatting tool changed the arch loop. I fixed it and added sight-line checks for pointed, round and square heads. No agent branch was merged.

**Local checks.**

- 40 new tests passed, including a rebuild with edits, rotated and clockwise plots, mapped roofs, hidden wall bays, night materials, blocked ground and detail limits. Used main's timing tool against this checkout because 1018u predates the option. The recorded time is 9 seconds. Another 270 passed across building styles, building drawing and the 0863a maps. The local plan, function list, compatibility, next steps, PC-check counts and task table checks passed.
- Largest default building at each distance measured 158, 3,891 and 57,579 triangles against 200, 4,000 and 60,000. Extra site detail and arbitrary mapped parts vary with the input.
- With 1035k at `8e70b27ee`, checked the brick church, cathedral and mosque against seven roof shapes at three distances. In all 63 cases the tower tip stayed over the supplied footprint at 37 m. Deleting its source left the hall at 8 m. The two pictured plans use invented part dictionaries. The separate compatibility check used k's actual building and solid functions.
- Used 1020a's world check from `fd4dd76d1` on all ten 0863a maps, finding clear 14 × 28 m sites at the terrain level and fitting the drawings there. On 20 seeded invented maps with houses, road and pond, checked the envelope of each inserted building and yard. No wrong finding involved those sites. These checks cover plot clearance. Terrain cutting and the path joint remain with 1020i.
- A 1 km² invented town with ten streets, 536 houses and a plain church plot took 5.597 CPU seconds. Adding one full brick church with grounds took the total to 5.888 seconds (1.052×). Peak resident memory stayed at 221,416 KiB (1.000×) in that process. This measures building generation, excluding rendering.

**For 1035z.** Select the type only for a known place of worship. Pass `parts=b, solid=rp.solid` to keep k's resolved shell, heights, door bays and blank joints. Apply the local frame once and call `apply_glass` on the resulting Blender mesh. Clear sites before adding grounds, keep edit keys with the source building and pass the gate end to 1020i. The region tables lack worship periods, temple traditions and minaret forms. The fallback is an estimate. A rectangle can change the proportions of the guessed building. An irregular single outline keeps a simpler roof and walls. Doors repeat, foliage is simplified and adjoining roof volumes can overlap internally. These are exterior views.

**Run and effort.** One final `[full run]` push requested. The GitHub Actions verdict is unverified here because this workspace provides Git access to the selected repository without the Actions API. The assignment calls for GPT-6.3 Astra · High. The session identifies itself as Codex on GPT-6 and does not expose a picker or effort setting. High effort suits the geometry, map checks and two comparison rounds.
