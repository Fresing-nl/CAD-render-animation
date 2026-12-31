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
