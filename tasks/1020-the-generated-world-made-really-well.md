# 1020 – The generated world, made really well

**Started by:** owner, 30 Dec 2026, about 17:00: "What about the normal world generation being made really well. But then also being able to have it be AI assisted." The second half is **1021**.
**Rule above all:** the world is whole **without AI**. What an AI would have to put right in every place is a fault of the generator and is mended here; 1021 is for what only an eye can see.
**Goes on from:** 0863 (Real place), 0860 (yards, quays), 0820 (halls), 1018 (houses), 0629 (roads), 0904 – 0906 (rails), 0818 (plants). Beside it run: 0863d (far land), 0863f (Netherlands), 0820c (many buildings), 1015a (bridges, quays, fences, gardens), 1018a, b, p.

| Part | What | Model · effort | Starts when |
| --- | --- | --- | --- |
| **p** | A whole place judged: twelve invented places, what gives each away, in order (findings only) | GPT-6.3 Astra · High | **now** |
| **a** | The world check: finds by itself what is wrong or looks generated, with place and view | GPT-6.3 Astra · High | **now**, from 0863c's finished branch |
| **b** | Along the street: lamps, signs, parked cars, bins, bicycles, stops, trees in rows, by class of street | GPT-6.3 Astra · High | **now**, core only; its line in the app after 1015a is on `main` |
| **c** | The land between: fields by crop, orchards, woods with an edge, parks, playgrounds, car parks, sports fields | GPT-6.3 Astra · High | **now**, core only; its line in the app after 1015a |
| **d** | Every country its own: markings, signs, lamps, poles, driving side, usual houses and fences by place and year | GPT-6.3 Astra · Medium | **now**, tables only |
| **e** | The ground: edges between grounds, wear where people and cars go, wet and dry | Opus · High | j on `main`, 1018b on `main`; brief below |
| **f** | Put together and measured: 1, 4 and 25 km², eye height to horizon | Opus · High | a – d, 0863d, f, 0820c, 1015a on `main`; brief later (lead) |
| **g** | The far land: which techniques make it look real, tried and shown (findings and pictures) | GPT-6.3 Astra · High | **now**, from 0863d's branch |
| **h** | The far land, round 2: built from g (brief below) | Opus · High | his pick, 0863d on `main` |
| **i** | The seams: a bridge and its road and ground, a quay and its bank, the square and the far land | Opus · High | 0863d, 1015a on `main` |
| **j** | The first three mends of p's list, and two wrong notes | GPT-6.3 Astra · High | **now**, from 0863d's branch |

**The owner, 30 Dec, evening:** on the far land (0863d) "much better, but can be even better and more realistic, and the transfer between the two can be even better, and better objects in the background. Different techniques should be researched" → **g, h, i**. On 1015a "there should be clean transfer between a bridge and the ground/road around it" → **i**.

**For b, c and d:** they place only what the app **has**; what is missing goes on a list "wanted" with a size and a use. No new shapes, no new looks. New files only until their last step; the files that many change (`make_place.py`, `place_fit.py`, `real_place.py`, `ui_real_place.py`) get **one line each, at the end**, when 1015a is on `main`. They hand over plain data: kind, place, turn, size, why, `sure` (from the map) or `guess`.
**For all:** invented places only, never the data of a real one in the repository · the same number gives the same place · everything is an ordinary piece that can be changed, moved, deleted, and stays changed when the place is made again · a tester's "nasty maps" of 0863a must pass · 1 km² of town: all of b and c together at most 1.2 x the time.

---

# 1020p – A whole place judged (findings only)

**Who:** second AI · no code changed, no branch · **File:** `tasks/1020/REF-judged.md`, to `main` with `[skip ci]` early and again as it grows
Take `origin/claude/exciting-shannon-ssw60e` (0863c) with `claude/wizardly-hamilton-edl371` (1015a) in a detached copy.
1. **Make twelve invented places** with `tools/make_test_places.py` and 0863c's maker: Dutch village, terrace suburb, old town centre, port with quay, industrial area, farmland with ditches, river bend, coast with dunes, motorway junction, station, hills with wood, building site at a town's edge. From each ten fixed views: six at eye height in the street, two from 30 m, two from 150 m. Small pictures are enough.
2. **For each view: what gives it away in the first second,** then in ten. Beside links to photos of such places (links only). The same words for the same fault over all views, so that they can be counted.
3. **The list:** fault · in how many of 120 views · how much it spoils · which module makes it (file and line) · who mends it: runs already (task number), b, c, d, e, or new. Mended first = most seen, least work.
4. **Numbers of real places** for what is only felt today: things per 100 m of street by class, share of parked cars by hour, tree distance, how high kerbs and hedges are, how much of a yard is covered. Each with source or "guess".
5. What only an eye can see and a rule never will: that list goes to 1021.

# 1020a – The world check

**Who:** second AI · **Branch:** `task/1020a-world-check`, from 0863c's finished branch · **Area:** new `core/world_check.py`, `blender/world_check.py`, tests, `tasks/1020/CHECK-API.md`. Not in a panel yet: no version, no guide
A function that goes over a made place and gives a list: **what · where (point) · how bad · seen from (eye place and direction) · which piece (its lasting name) · what would mend it.** Nothing is changed. It is used by the tests, by 1020f, by the user ("Look over the place", later) and by the AI of 1021.
1. **Wrong:** something stands in a street, in water, in another thing, in the air, in the ground; a door without a way to it, a gate that leads nowhere, a road that ends in a wall, a step in a road, a tree through a roof, a wire through a house, two surfaces in one plane.
2. **Looks generated:** the same thing in the same pose within sight of itself; the same colour or roof in a row where the style does not say so; a straight empty edge over 40 m; a bare surface over 600 m²; everything at right angles; distances that are all the same; a wood without an edge.
3. **Empty:** at 100 points on streets chosen by number: what is seen within 10, 50 and 200 m, against 1020p's numbers when they are there, else your own marked as guess.
4. Each kind has a limit that can be set, a test place that has the fault and one like it that has not. **Few false ones count more than finding all:** on 0863a's six places at most 5 % false, looked at one by one.
5. 1 km² of town in under 10 s on the 4-core machine, beside 25,000 parts.

## Report 1020a – The world check

**Branch** `task/1020a-world-check`, from 0863c `f3de48ce5` with the brief from main. [How to call it and what each limit means](1020/CHECK-API.md). The lead queues it. No change to the panel, guide, version or task list.

**Built.** The same read-only check takes a Place, a worked-out place or the current Blender scene. It covers 12 physical faults, eight signs of repetition or emptiness and a street comparison. Each finding names the piece and gives a point, severity, view and remedy. Extra pieces can include 1020b/c's planned solids and wires. The 100 seeded street samples give visible counts by kind within 10, 50 and 200 m. The comparison uses the lower ends of [1020p's estimates](https://github.com/Fresing-nl/CAD-render-animation/blob/12efe6261d15c49c5ad376b2a14f862ef6d43f8d/tasks/1020/REF-judged.md), marked as guesses.

**Individual check.** I looked at all 56 findings, one local plan per finding, with the piece data, lengths, finishes and counts. These were the six invented 0863a maps made with 0863c, 600 street samples in total. Numbers below follow `python tests/world_check_places.py` in the test venv.

| Place | Findings checked in order |
| --- | --- |
| Village | 1 six matching roofs. 2–11 little street furniture even where there are houses. |
| Port | 1–6 long clear edges. 7 bare paving at (445, 276). 8–13 no street items in sight. |
| Industrial | 1–8 clear edges. 9 unmarked parking area. 10 bare paving at (359, 28). 11–18 no street items in sight. |
| River | 1, 2, 4–6 matching roofs. 3 and 7 matching walls. 8–9 clear edges. 10–12 little street furniture. |
| Coast | 1 clear edge along Dune Street. 2 no street items in sight. |
| Farmland | No findings. An unlit country lane can be right. |

I counted port 7 and industrial 10 against the check. Both really are bare, but there may be good reason to keep working space clear. **2 of 56, or 3.6%**, on these examples after tuning. This is a judgement on the six test places. The earlier pass treated bushes around tree trunks as clashes and some farm drives like access to a factory. Both are corrected.

**Tests and time.** 136 local tests passed, including a bad and a near-good case per rule, changed limits, a real Blender edit, and all 110 nasty-map tests with the check also called after each successful make. Local precheck passed. On Linux, Blender 5.2.3 as a Python module, four CPU cores available, `python tests/world_check_places.py --town` gave **2.186 s and 2.043 s** for the check alone, identical results. 1 km², 1,150 buildings, 71 roads, 206 trees, 5,312 bushes and 25,000 additional linked mesh objects, 32,411 objects in all. The added parts all used one cube mesh.

**GitHub.** Two runs. The [first code push](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52802911716) ran broadly with 0863c in the branch. Only the Windows installer job failed, on “Render server on this PC” after 60 s. The [final full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52808041191) on `e82ad7388` passed, including that Windows job. No installer or server changes.

**Limits.** It checks local access, sight lines to representative points, building and object footprints, trunk heights and supplied surfaces. It can miss a way round an obstruction, a crown grazing a roof or detail hidden in a mesh. Suggested eyes can need adjusting. A moved or reshaped footprint changes its geometry key. Incoming plan ids are kept. Real place does not yet make every kind of piece, so paired tests supply the rest.

**Model and effort.** The brief specifies GPT-6.3 Astra · High. This session identifies itself as Codex, GPT-6, without a verifiable picker label or effort setting. High was appropriate for the geometry, timing and false-alarm checks. No subagents.

# 1020b – Along the street

**Who:** second AI · **Branch:** `task/1020b-along-the-street`, from 0863c's finished branch · **Area:** new `core/place_street.py`, `core/place_street_rules.json`, tests, `tasks/1020/STREET-API.md`
From a `Place` (streets with class, width, crossings, houses, stops of the map): lamp posts at their real distances and sides, signs and markings that belong (give way, stop, speed, parking, street names invented), parked cars in bays and at kerbs by hour and quarter, bins, bicycle stands, benches, stops with shelter, cabinets, bollards, manholes and drains, trees in rows with their guards, posters, a skip, a van at work now and then. **Nothing** in a doorway, a crossing's sight triangle, a drive, a swept way (0884b), a dropped kerb. What the map gives wins over the rule.
**Last step, when 1015a is on `main`:** the line in the maker, a tick "Street things" with Few · Usual · Many; then lane tests, one `[full run]`.

# 1020c – The land between

**Who:** second AI · **Branch:** `task/1020c-the-land-between`, from 0863c's finished branch · **Area:** new `core/place_land.py`, its rules file, tests, `tasks/1020/LAND-API.md`
From land use of the map: fields with a direction, tramlines and a headland, crops by country and month; meadow with fence, trough, gate and worn way; orchards and vineyards in rows; woods with shrubs and grass at the edge, rides, felled patches; heath, reed at water; parks with paths, benches and single large trees; playground, sports fields with lines and goals, allotments, cemetery, car parks with bays, lanes and trees, a school yard. Hedges, ditches and rows of trees between fields. Where the map says nothing, what lies round it decides, and it says "guess".
**Last step** as in b, a tick "Land in detail".

# 1020d – Every country its own

**Who:** second AI · **Branch:** `task/1020d-every-country-its-own` · **Area:** new `core/place_region.py` with data files `core/place_regions/<code>.json`, tests, `tasks/1020/REGION-API.md`
A place on the earth gives: driving side, road markings, sign family, lamp and pole kinds, power lines over ground or not, kerb, paving, usual fences and hedges, bins, bus stops, usual plants (0818's regions), house styles by year (names of 1018's styles; missing ones as "wanted"), rail kinds (0904c's countries). First: NL, BE, DE, DK, NO, SE, GB, IE, FR, ES, PT, IT, PL, US, JP, AU, and one plain default. Every line with its source or "guess". A country without a file takes its neighbour's and says so. b and c read it when it is there.

# 1020e – The ground

**Who:** second AI (31 Dec) · **Model:** GPT-6.3 Astra · High · **Starts:** now · **Area:** `core/ground_looks.py`, new `core/ground_wear.py`, `blender/maker_terrain.py`, `blender/maker_scatter.py` after j, tests, page
From 1020p's rows E, W, P, N (edges, unworn ground, lost paths, bare waterline): 55 of 120 views.
1. **An edge is a thing:** grass against paving, gravel against grass, field against ditch, sand against pavement each get their own edge (a raised lip of soil, a frayed line, weeds, grit washed over, a drip line at a wall), by age and care, not a blur between two pictures.
2. **Wear:** where people cut the corner, at gates, bus stops, benches, under swings; where trucks turn, park and brake; wheel tracks on verges and at site entrances; worked out from streets, doors, gates and swept ways.
3. **Wet and dry:** pools where the ground is low, dark damp foot of walls, dried mud with cracks, algae and a wet band at the water, puddles that mirror; one slider, and by the weather.
4. The same places before and beside after, 1020p's twelve maps and cameras (`tasks/1020/REF-judged.md`, "Repeating"). **Page for his OK,** one `[full run]`, queue. At most 1.1 x the render time, no more ground pictures in memory than today (1006h's rule).

# 1020g – The far land: which techniques

**Who:** second AI · findings, small trials and pictures; no app code, no branch, no test run · **File:** `tasks/1020/REF-far.md` with small pictures in `tasks/1020/g/`, to `main` with `[skip ci]` early and again as it grows
Work in a detached copy of `origin/claude/nice-bardeen-0jhuyl` (0863d: `core/place_far.py`, its report and `tasks/layout/0863d.md`). Today: one far mesh of 150,000 triangles for 30 km, coloured by land cover or a satellite picture, blocks for houses, simple crowns for trees.
1. **What gives it away:** six invented places (hills, polder, coast, town's edge, port, mountains) × eye height, 30 m, 150 m × clear, hazy, low sun, overcast. Ranked, beside links to photos of such views.
2. **Techniques, at least ten, tried where it takes under an hour and else judged from sources:** rings of finer and finer ground round the camera; ground shape added below the data's grid (ridges, erosion, ditches, field edges) and only where it can be true; colour and roughness from cover, slope, height, season and a satellite picture together, without its shadows and seams; haze that is right for distance, height and sun; woods as many crowns with light through them, as cards in eight directions, as a volume; towns from real footprints with roofs, chimneys, church towers and lit windows; landmarks and what stands up on the horizon (masts, wind turbines, silos, cranes, water towers, pylons with wires, ships); movement (turbines, cars as lights, smoke, birds); water that mirrors at a flat angle; one picture all round made once from the app's own land, with parallax for the nearest ring; ready skies with land in them and their terms. For each: what it does for the picture, cost in time, memory and work on 1 km² + 30 km, also in the live view, and with a moving camera or a flight.
3. **The transfer from the square to the far land:** why it is seen (sharpness, colour, density, roads and ditches that stop, height steps, light). At least four ways to hide it (a ring of 200 – 500 m in between where things thin out; roads, water and rows of trees that go on; one colour table for both; the edge laid along a real line such as a dyke, a wood, a motorway), tried on two places, shown side by side.
4. **Better objects behind:** which twenty, how large, at which distance which form, how many a km² by kind of land; which the app has.
5. **Your proposal:** what to build first, second, third, with the expected gain and cost, as a brief for h. **Three pictures the owner can choose between,** each of the same two views.
End with "READY FOR THE LEAD: 1020g".

# 1020h – The far land, round 2

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Starts:** now · **Branch:** `task/1020h-far-land-2` · **Area:** `core/place_far.py`, new `core/place_far_town.py`, `core/place_far_marks.py`, `blender/outdoor_looks.py`, tests, page
Read `tasks/1020/REF-far.md` ("Brief for h", the twenty objects, the four ways over the edge) and `tasks/layout/0863d.md`.
**His pick (31 Dec): B now, with C’s haze.** So: B as shown (houses in groups by street and use, room kept for the local outline against the sky, all four ways over the edge), and from C **only the haze**: thicker low down, thinner with height, brighter towards the sun, one calculation together with the weather that is there, no second fog over the whole picture. C’s late-season colours are **not** part of it (1037k, later); leave the month as a number that can be handed in. A clear day stays clear: compare with the photos of the reading.
**End:** page for his look, one `[full run]`, "READY FOR THE LEAD: 1020h"; the lead queues.
1. **One list of what crosses the edge,** made first and shared with **i** (`tasks/1020/EDGE-API.md`, early on `main`): roads, tracks, water, rows of trees, field lines, each with its lasting name, middle line, width, height, surface, where its marks stand, and where it ends in truth. i makes the joint, h what goes on behind it. Corridors are kept free before anything is planted or built.
2. **The district can be read by its horizon:** what the land is used for decides what stands there, not one number of houses for all (port and polder both stop at 2,600 houses today). Real footprints where the map has them; else roofs by street, "guess". Then the objects of the reading in its order: halls, tanks, ships, cranes, church towers, turbines; masts and pylons with wires.
3. **Woods:** crowns on edges and in gaps, a closed roof of leaves inside. No cards that turn with the camera (the reading measured two ghosts).
4. **Light and distance:** colour by month, wetness and height as in the square; haze as in his pick above. Water keeps its mirror.
5. **Limits:** 150,000 triangles, 3 MB of heights, at most 5 % more turning time (Heavy); the seam, a known road and what the user moved are never what is cut. Everything stays the same from every side and through a flight.
6. **Page for his OK:** the two views of the reading and its three worst, before and beside after; a slow flight over the edge both ways. One `[full run]`, queue.

# 1020i – The seams

**Who:** second AI (31 Dec) · **Model:** GPT-6.3 Astra · High · **Starts:** now · **Area:** `core/place_extras.py` (`_end`, `_one_bridge`, quay ends), `core/extra_pieces.py`, `core/place_far.py` (its inner ring), new `core/place_seams.py`, tests, page
1. **Bridge to road:** the road's surface, camber, kerbs, walks, markings and wear run on over the joint without a step in height, width or colour; a movement joint as a real thing; the barrier runs on past the bridge and ends as it does in reality.
2. **Bridge to ground:** abutment with wing walls, a bank of the right slope with grass, stone pitching or concrete under the deck, stairs or a path where there is one, drain and dry strip under it where nothing grows; the bed below goes on. No straight cut in the terrain, no floating end, no road that sinks into the bank.
3. **The same for** tunnel mouths, quays (their ends meet the bank with a return wall or stones), jetties, retaining walls, yards against grass.
4. **The square's edge:** from g, the cheapest good way; h goes on from there.
5. **A test that measures it:** along both sides of every joint: step ≤ 10 mm, slope changes ≤ 1.5 %, no gap, no two faces in one plane, colour the same; on 0863a's nasty maps and 20 by chance.
**Page for his OK:** each seam from eye height and from 10 m, before beside after. Then "WAITING FOR YOU:"; one `[full run]`, queue.

## Design 1020i

The worker owns code, tests, renders and the report on `task/1020i-seams`. An independent agent checks the render pairs against the bridge photos from 1015p and the brief, read only. The worker handles corrections. All distances on the meshes are in metres. The checks use road faces and the last terrain cell at each edge.

## Report 1020i – The seams

31 Dec 2026 · second AI · `task/1020i-seams` · [16 before and after pairs](1020/i/README.md) · [Progress](1020/i/PROGRESS.md)

**What changed.** The bridge reads the finished street across its width, including the two walks, and carries the grade, materials, wear and line phase onto its deck. Steel edges and a recessed seal replace a narrow band of asphalt. The rail turns down past the deck where there is room. Bearing seats, wing walls, pitching, a toe drain and dry gravel meet the bank. The lower road, mapped paths and water bed keep their places. The tunnel carries the street through the opening. Quays turn back, leave a gap in the kerb at the planks and check the whole return against nearby traffic. Retaining walls sit below the low side. A painted gravel verge joins a paved yard to grass.

**Measured.** At both ends of the pictured bridge the largest grade change fell from 5.881 percentage points to less than 0.001. Height and horizontal offsets were 0 mm. The old black band came from the end cap across the road. The final check covered 26 street joins and 46,080 perimeter points on the ten difficult maps and 20 seeded maps. The tests compare the road and structure faces at every matching end, including reversed streets. They check the shared coordinates, 10 mm height limit, 1.5 percentage point grade limit, opposite face directions across the join, material slots and marking phase. The perimeter check reads the last cell and paint on all four sides. Separate tests cover the actual outside mesh after a brush stroke, a landing and its removal, the dry strip, a retaining wall and a yard. Material checks use the inputs to the shader. Shadows can still differ.

**Square.** A 25 cm strip carries the slope and exact ground colours into the far mesh. Water keeps its level. A cliff steeper than 3 in 1 is treated as a break in the ground. The strip takes its triangles out of the distant rings. When combining with 1020h keep the three perimeter rows before the first ring of rays, also in the brush update. The crossing records in [the handover](1020/EDGE-API.md) were still absent from the source of h at `d04bee8a6`. The two branches have not been tested together.

**Checks.** Eight new tests passed in 172 seconds. The existing extra pieces, area, Blender, far land and stress tests passed across the runs and targeted repeats. The fixes included keeping the natural river bank, winding the return correctly, pulling it back from a service street and allowing for the new row in the ring tests. Five local server tests needed permission to bind a socket and passed on repeat. The standalone Blender 5.2.3 executable was absent. Its skipped undo script ran directly in bpy 5.2.3 with 21 checks passed including save and reopen. The guide built. The local precheck passed with the version compared against main because GitHub's release list was unavailable.

**Picture check.** The independent agent `visual_check` compared the bridge views with the 1015p photographs and inspected the 16 pairs. I lit the underside, revised the wings and changed the wall and yard views to show the slope and gravel. A faint stripe remains at 10 m in the far view. The pictures use invented places, app structure and road materials, simplified ground, water and lighting. No agent wrote code or merged changes.

**Assignment.** GPT-6.3 Astra · High was the brief's choice. High was appropriate for the geometry and measurements. The runtime identifies itself as GPT-6 Codex and does not expose a more precise picker label or effort setting.

**Handover.** One final push requests the full run. Its result still needs checking on GitHub. No queue entry or merge. Only the running line went to main.

**WAITING FOR YOU:** Please check [the pictures](1020/i/README.md) before the lead queues 1020i.

# 1020j – The first mends of the judge's list

**Who:** second AI · **Branch:** `task/1020j-first-mends`, **from 0863d's finished branch** `claude/nice-bardeen-0jhuyl` (0863c is in it; both queued) · **Area:** only the lines named in `tasks/1020/REF-judged.md`. Three others change `real_place.py` and `make_place.py` (0863f, 1015a, 0820c): small changes, own functions, no moving of lines
1. **G, grass on paving** (29 of 72 street views): dense grass keeps off the final paved outline, walks and drives; a few weeds in a joint may stay. Both the scatter and the dense way.
2. **P, lost paths:** the middle of a mapped path keeps its own surface at every grid step, its sides soft.
3. **M, two lanes** of a one-way motorway are drawn as two; a single slip road stays single.
4. **B, a mapped bridge over water narrower than 20 m stays a bridge** (canals of 14 and 19.9 m); 1015a builds it, so here it only must stand in `Place.bridges`.
5. **Wrong notes:** heights guessed for bridges are not counted as buildings; a crop the map names is not "guess".
**Shown** with 1020p's own cameras before and after, small. A test each that fails before. Time and memory as before within 2 %. One `[full run]`, `changes/1020j.md`, report, "READY FOR THE LEAD: 1020j".

# 1020k – The planners stand on the finished place (31 Dec, lead)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Starts:** when 1015a, 1020a, 1020b, 1020c and 1020d are on `main` · **Branch:** `task/1020k-planners-fit` · **Area:** `core/place_street.py`, `core/place_land.py`, `core/world_rules.py`, `core/world_check.py`, `core/place_region.py`; in `core/place_fit.py`, `core/real_rails.py`, `core/road_look.py`, `blender/make_place.py` only the lines that hand something over; tests · no button. Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
From `tasks/1007/l/REVIEW-2nd.md` (read it whole first; repeat each fault first): fix rows **5, 6, 7, 9, 14**.
1. **Rails are known to all:** nothing is put on a track, in its clear space or on a level crossing, by planner, AI rule or check; a placed thing keeps the planner off its spot.
2. **Feet on the road that is really drawn,** within 10 mm, left and right, on the hill village too (today up to 2.54 m off).
3. **One owner for an orchard:** its rows take the place of the scattered trees; single trees of the map come first; the tree count said at the end is the count that stands.
4. **Every country its own:** driving side, gauge and markings of 1020d reach the maker of roads and of rails; what the map says goes first; a guess is said. The review's table (Dublin, Tokyo, Madrid, Lisbon, London, Sydney, Amsterdam) is the test.
5. **Asked once:** the map is read once, the finished water, ground and trees are handed on, the check's fixed part is kept.
6. A thing the user moved stays moved; one that cannot stay is said ("left, level crossing"), never dropped in silence.
**Done when:** the review's eight places again: the 21 physical rows gone, none new, all 193 looked at; times before and after; one `[full run]`, `--no-version`, "READY FOR THE LEAD: 1020k".

# 1020l – A town of 4 km² in a third of the time (31 Dec, lead)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Starts:** with 1020k (other files); before 1020f · **Branch:** `task/1020l-quicker-place` · **Area:** `core/terrain.py`, `core/road_junctions.py`, `core/roads.py`, `core/place_crossings.py`, `core/place_extras.py`, `core/scatter.py`; one line in `core/place_fit.py`, `core/world_draw.py`. Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
Same review, "Time and memory" and fix row **13**: 1 km² takes 204 s, 4 km² 1,404 s on four cores; two thirds are crossings, extras and their meshes, and the ground is worked out again and again for places nobody touched.
1. Only the tiles that a crossing, garden or bank really changed are worked out again; a question about the ground is asked once for one state of it.
2. Plants grow once, after everything that keeps them away.
3. More cores where a town can be cut into pieces that do not touch.
4. **The same place to the last corner** as before, on 1007l's eight places and its two towns: a stored fingerprint, not a look.
**Aim:** 4 km² in 470 s, 1 km² in 90 s, memory not more. Each step with its own number before and after; a step that gives under 3 % is left out. One `[full run]`, `changes/1020l.md`, "READY FOR THE LEAD: 1020l".

## Report 1020l – A quicker town

**Branch** `task/1020l-quicker-place` from `6d1a8df86`. Only the running row went to main. The lead queues and merges.

**What changed**  Crossings reuse the same ground, road searches and junction readings for one unchanged terrain. A bank refreshes its affected tiles. Gardens paint their own windows and check only the ground near a hedge. A fence alone needs no height pass. A place made inside `work_out` grows plants after the exclusions and reports the fitted counts. Standalone maps and callers supplying a finished place still work. The early size warning can omit the tree estimate because it precedes growth.

**The ten places**  Run [the comparison](../tests/quicker_place.py) in a fresh Linux process per place. [The stored reference](../tests/data/place/1020l.json) comes from main, with 1007l’s invented inputs, one metre, grass on, NL and an empty edit layer. All 90 comparisons passed, with no rounding or tolerance. The nine groups include ground arrays and stamps, road vertices and faces, extras, houses, plant points, water, street and land plans, both inspections and rail data. The port revealed seven vertices up to 22 cm out where a slanting join extends past its bank. Those joins now keep the whole query. This measures the current main code, including its rail preparation. Network, Blender, rendering and hashing are outside the clock.

| Elapsed seconds, except peak | 1 km² main | branch | 4 km² main | branch |
|---|---:|---:|---:|---:|
| Input through catalogue and edits | 26.3 | 13.7 | 113.4 | 65.6 |
| Crossings and ground | 49.4 | 19.8 | 929.6 | 123.5 |
| Extras | 38.5 | 4.9 | 234.8 | 23.2 |
| Final plants | 15.5 | 2.6 | 65.1 | 17.3 |
| Street and extra meshes | 49.5 | 16.9 | 455.7 | 88.1 |
| Water and houses | 7.0 | 2.2 | 23.8 | 10.0 |
| Plans and both inspections | 26.9 | 7.9 | 46.2 | 39.7 |
| **Total** | 213.1 | 68.0 | 1,868.6 | 367.4 |
| Peak MiB | 610 | 602 | 2,055 | 2,048 |

Python 3.13, Linux, four CPU quota, one BLAS thread, peak process RSS. Main shared the machine with other local work. The branch columns are quiet repeats. In a separate pair alongside the area tests, the branch took 74.1 and 432.7 seconds at 603 and 2,050 MiB. Both runs used the same inputs. Other work affects the comparison, especially the 4 km² crossing time. 1007l recorded 204 / 1,404 seconds and 644 / 2,278 MiB. The two towns still have 1,150 / 5,002 buildings, 651 / 2,758 extras and 1,292 / 4,838 street rows.

**Separate timings**  Two runs each in opposite orders, mean seconds on a 500 m square. Sharing exact grid readings cut the refresh from 4.97 to 2.14. Skipping impossible candidates cut the plant pass from 2.03 to 1.84. Growing once cut total growth from 1.59 to 0.84. On a 700 m square, sharing the stamp order across the seven road readings cut fitting from 0.338 to 0.228. Grouping the house pads at a junction cut its checks from 2.51 to 2.30. The results matched each time. Splitting 26 ribbons, 137 extras and 128 plant tiles across two or four threads took 9.19 or 9.10 seconds against 7.54 with one. Peak rose from 265 to 322 MiB. Left out under the 3% rule.

**1031c memory**  Replayed its village on the 1031b starting code and `abe6ec354` with Blender 5.2.3. Peak rose from 1,858 to 3,158 MiB. Before Blender received the pieces, live memory was already 641 versus 1,462 MiB. The extras added 768,400 versus 9,675,419 vertices. The twelve largest meshes were gardens. Garden 119 alone had 307,362 vertices. Investigate the detailed garden edges in `extra_pieces.py` first. The 92 extra objects cannot explain the earlier rise. No detail removed here.

**Checks**  2,029 passed across 30 files after reruns, including the nasty maps, both interchange suites, world edits, gardens with true roofs, Blender place creation and the save-time check in isolation. Interchange layouts need the plain stamp list when they have no terrain grid. One local skip for real undo, which needs the Blender 5.2.3 executable. Guide built and local precheck passed. The one full run starts with this push. See the [branch checks](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1020l-quicker-place) for the verdict. The brief specified GPT-6.3 Astra · High. This session identifies itself as Codex (GPT-6) and does not expose the exact picker or effort. High suited the geometry checks. No subagents.

---

## Reports

### 1020d – Every country its own

Built on `task/1020d-every-country-its-own` from main `01bd38bc7`. [API and wanted list](1020/REGION-API.md).
Sixteen country tables and one plain table. A country code or site gives the street and plot choices, local 0818
plants, 0904 rail kinds and 1018a house styles and fences by building year. Each choice carries a source or guess.
The reader says which table it borrowed. The caller keeps map facts and edits. Tables only, no panel or saved fields.

**Limits.** The outlines are rough guesses, especially on borders and islands. Give the country when known.
Where no neighbour has a file the stand-in may be distant. Street choices describe today. Only three named
house styles exist in 1018a alongside plain. Other periods return plain and name the wanted style.
No new assets. No changes to the shared maker, task list or queue.

**Checks.** The first test failed on the missing module. Linux, Python 3.13, 305 passed across
`test_place_region`, `test_plant_regions_0818`, `test_nasty_maps` and `test_nasty_coasts`.
In a temporary copy, all 35 street and land tests passed with 1020b `ee4251769` and 1020c `c0ad2ee7a`.
1018a `69c1c62a5` made four row houses with the four returned style IDs, retained their years and reported no faults.

**Model.** The brief assigned GPT-6.3 Astra · Medium. The session identifies itself as GPT-6 Codex and
does not expose the exact picker or effort. Medium suited the tables. No subagents.

**GitHub.** Two successful runs, no retries. [First working tables](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52802522439)
on `332b755fc` and the [final full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52806501210)
on `24821e1b5` (163 passed, 8 skipped). Ready for the lead to queue.

### 1020b – Along the street · core ready for the lead

Built on `task/1020b-along-the-street` from 0863c `f3de48ce5`, bringing in the brief from main. Last code commit `f469757b6`. Pushed only to this branch. No queue or change to the live task list.

- [Street API and wanted list](1020/STREET-API.md). Seeded rows of lamps and trees, bins, cabinets, bollards, signs and approach marks, bays, parked cars, work vans and skips. The planner uses fitted road geometry, local way tags and 1020p's weekday estimates. It reserves access, sight triangles, dropped kerbs, bus stops and supplied 0884b swept paths. Edits and deletions use lasting IDs. The caller retains the edits. No new models or looks.
- **Map limits.** Use the original map answers for tagged nodes. 0863c's parsed map drops stop and furniture nodes and its online query does not request all of them. A house with no door gets a guessed way out. Missing assets, including bus shelters, bicycle stands, road covers and street-name plates, have sizes and uses in the wanted list. A marked need is never drawn as another object.
- **Linux, four cores, Python 3.13.** The new test first failed at import. All 16 street tests passed. All 110 tests in `test_nasty_maps.py` passed with a local wrapper also planning each of the 60 places made, checking finite JSON and unique piece IDs. Task list and test group checks passed. In a separate copy with 1015a `eda81465c` and 1020d `332b755fc`, ran the planner after `place_fit.work_out` on all six invented maps. Village 474, port 703, industrial 671, river 194, coast 99 and farmland 17 pieces. Checked the data, no rendered views.
- **1 km² town.** Three fresh builds of `make_test_places.big("town", 1000)` with 1,150 buildings and 15.19 km of streets. Compared `real_place.make` from parsed data with that same build plus both planners. Street read the original bytes, land used the parsed map. Tested with separate copies of 1020c `bea4f2120` and 1020d `332b755fc`. Median times were 20.32 s for the base, 1.59 s for streets and 1.01 s for land. Combined ratios 1.128, 1.142 and 1.149, under 1.20. The town gave 2,882 street pieces but only one land piece. This measures planning on that town, not Blender or land-heavy scenes. All 16 tests passed again with 1020d present.
- **Next dependency.** 1015a is still awaiting approval on main at `4f2c449bb`. The maker call, Street things tick and Few · Usual · Many controls, guide, lane check of the app and one `[full run]` remain for that step. No full run requested. GitHub Actions results could not be read here under the Git-only repository connection. No Windows or GPU check.
- **Model.** Codex, GPT-6. The brief specified GPT-6.3 Astra · High. The session does not expose the exact picker variant or effort. High was appropriate for the geometry and the map exceptions. No subagents.

### 1020c – The land between · 30 Dec 2026

**Core ready for the lead** on `task/1020c-the-land-between`, from 0863c `f3de48ce5` with the brief from main. [Land API](1020/LAND-API.md) covers the two inputs, editable records and missing pieces. Only this branch was pushed. No queue entry.

- The planner reads the original map alongside the made place. It plans seasonal fields and shared boundaries, grazing land, fruit and vine rows, woods, heath, banks, park and play areas, sports grounds, allotments, cemetery plots, parking and school yards. It flags inferred gaps and distinguishes mapped crops and bearings from guesses. Changes and deletions are reapplied by id.
- Existing assets only. The wanted list gives sizes and uses for troughs, benches, swings, goals, hoops, nets, grave markers, crops and vines. Ground paints stand in for crops and low shrubs for vines. No new shapes, looks or project fields.
- **284 distinct tests passed locally** across `test_place_land` (29), `test_map_to_pieces` (93), `test_nasty_maps`, `test_make_place` and `test_place_parts` (162 together). The planner ran on all ten nasty maps without changing saved data. Checked edits, slopes, holes, plant and paint ids, fence, marking and parking settings. The six invented places produced 365, 1, 61, 43, 38 and 279 records in village, port, industrial, river, coast and farmland order. Local checks of test groups, functions, compatibility, counts, task list and stamps passed.
- **1 km² town on four Linux cores** with 1,150 buildings and 71 roads. One `real_place.make` took 35.17 s. Adding the median of three paired runs of 1020b `f469757b6` and 1020c `f5237e7b1` gave 40.54 s, **1.153×** against the 1.2× limit. Used the same parsed map, NL, 1020d `332b755fc` available, other tests running. This town had 2,882 street pieces and just one land mask. The farmland plan alone took 1.26 s. Core timings exclude drawing.
- **Open for the lead.** 1015a still awaits approval on main (`ffa97c41b`). The shared maker lines, **Land in detail** tick, app checks, guide and What's new follow that dependency. One `[full run]` requested on `f5237e7b1`. Its verdict is unverified here because the Cloud environment permits Git transport only and no workflow reader is available.
- Second AI, Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. The exact picker label and effort were unavailable to verify. High was appropriate for the geometry and repeatability checks. No subagents.

### 1020k – The planners stand on the finished place

[Progress](1020/k/PROGRESS.md) · `task/1020k-planners-fit` · base `9accc9b8d` · for the lead with `--no-version`. Only the running row went to main. No queue, merge, button or saved-project change.

**All 193 findings in [1007l](1007/l/REVIEW-2nd.md#eight-places-every-check-row) accounted for.** Repeated 12 floating feet, seven buried feet and two orchard overlaps. All 21 gone. The other 172 matched in order by check and both piece names, with no new rows. They are 52 pose, 40 empty, 28 edge, 26 spacing, 14 roof row, eight bare and four colour prompts. All 800 pairs of sample eyes and directions stayed fixed between the two inspections.

| Place | Base findings | With plans, review → fixed | Street / land rows | Base check, s | Planning and solids, s | Second check, s | Whole run, s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Village | 9 | 3 → 2 | 486 / 365 | 1.75 → 2.76 | 1.17 → 1.95 | 2.66 → 1.56 | 51.65 → 51.82 |
| Port | 13 | 33 → 33 | 699 / 1 | 0.24 → 0.30 | 1.67 → 1.60 | 0.55 → 1.02 | 21.19 → 23.66 |
| Industrial | 17 | 20 → 20 | 670 / 61 | 0.80 → 0.68 | 1.32 → 1.31 | 1.02 → 0.98 | 35.64 → 31.75 |
| River | 12 | 9 → 9 | 189 / 55 | 1.48 → 1.56 | 2.50 → 3.21 | 1.73 → 0.92 | 39.73 → 40.08 |
| Coast | 2 | 1 → 1 | 91 / 38 | 0.63 → 0.24 | 0.58 → 0.32 | 0.71 → 0.30 | 12.33 → 12.16 |
| Farmland | 0 | 0 → 0 | 19 / 281 | 0.37 → 0.24 | 0.81 → 1.05 | 0.71 → 0.44 | 12.79 → 15.10 |
| Dock | 13 | 29 → 29 | 678 / 1 | 0.66 → 0.11 | 2.87 → 2.77 | 0.44 → 0.50 | 25.04 → 26.09 |
| Hill | 10 | 22 → 2 | 486 / 365 | 1.08 → 3.04 | 1.12 → 1.63 | 3.85 → 1.21 | 71.60 → 75.17 |
| Total | 76 | 117 → 96 | 3,318 / 1,167 | 7.00 → 8.94 | 12.03 → 13.84 | 11.67 → 6.94 | 269.96 → 275.84 |

**How to repeat.** Use the eight invented maps, ground, NL, gardens and rail preparation at 0.15 m from 1007l. Used the review's `place_rails.ready` from `6680103fe` only in the local test, since 0906b is separate. Before, pass bytes to street. After, pass the same Ready and parsed map to both planners. Use street seed 7 at 14 h, land seed 1 in June. Inspect with seed 17 before and after adding `world_check.planned(street + land, terrain)`. Prepare the fixed place once with `world_check.prepare(ready)`. It shares the fitted water, pieces, spatial indices and sample positions. It counts visibility again after adding solids. Prepare again if the place changes.

**Two baselines.** Main already protects the ground beside roads in 0834i. It reproduced five hill height faults and eight hill findings with plans. To reproduce all 22 from the review, repeated the hill with just that protection disabled locally, then repeated the fix on both terrains. The timing columns compare unmodified main with the fix, using one paired run per map in separate Python 3.13 processes on Linux, four cores, one BLAS thread, other tests running. CPU seconds from input generation through the second check, excluding Blender. Total time rose 2.2% in this run. The second check took 41% less.

**What changed and what to pass on**

- **5 · Tracks and edits.** Rules, planners and check use the fitted track footprint and height, with a fallback for map lines. Reserved 2.6 m either side, 0.6 m below and 6.8 m above rail level, and the 20 m crossing square. The two 20 ft containers at (−80, 157) and (300, 163) used to pass both checks. Both are refused now, and forcing them in gives rail findings on t2 and t3. Pass `placed=written.things` from the layer to `place_fit.work_out` or either planner. The accepted tree at (−186.20, 356.22) displaced `City Road/tree/-1/2` and 678 rows became 677. The eight blocked port edits, including turn-only patches, return their ids and “level crossing” in `build()["left"]`. Safe moves and explicit heights survive. The railway index belongs to the live catalogue. Rebuild the catalogue from the place after a reload.
- **6 · Pavement.** Sample the actual triangles of the supporting ribbon, falling back to terrain outside it. A separate vertical ray through 195 hill feet found a maximum error below 0.001 mm on both terrains, down from 2.541 m in the review. The steep-street test used to measure against hidden ground under a road. It now checks both surfaces where drawn. A deliberate 30 mm miss is detected at a 10 mm limit.
- **7 · Trees.** The orchard's paint takes ownership of its blurred coarse scatter, including in the preview. Mapped single trees keep their space. With gardens only, reported and standing counts now agree at 769 in village and hill (was 784), and 1,746 at river (was 1,747). With land detail and street things on, each village had 562 scattered and 550 loose trees. Both reported 1,112. The original fruit tree remained. Its old 0.106 m neighbour was gone. The nearest scattered tree to any fruit tree was 4.62 m away.
- **9 · Country.** On seven 304 m streets I checked driving side, main track type and gauge, and the pattern, side and dimensions of the painted give-way mark. The straight approach now uses the junction maker’s block and double-line dimensions. Dublin left 1,600 mm, Tokyo left 1,067, Madrid and Lisbon right 1,668, London and Sydney left 1,435, Amsterdam right 1,435. A tagged Tokyo street and railway kept right-hand traffic, centre line and 1,435 mm gauge. Guesses appear in the road notes and rail facts.
- **14 · Read once.** The parsed map retains tagged stops, lamps and entrances. A test fails on a second map load or water calculation, and on rebuilding the fixed pieces. Three small handovers beyond the listed files were needed on combined main. `mapdata.py` retains those nodes, `world_names.py` puts railway space on the live book and 1031b's `place_things.py` passes the orchard mask, pavement and approach marking choices to the drawing step.

**Local checks.** 1,022 distinct tests passed across 22 files on Linux, Python 3.13 and Blender 5.2.3. That includes 16 new tests, 110 nasty maps, 135 nasty rail cases and 33 Blender place-making cases. Counted the successful reruns once. Fixed the steep-street reference surface, the live Blender check with no raw map and validation of lowercase railway country ids. Repeated the eight maps on the final code. Both lists of findings and all 3,318 street and 1,167 land records matched the fixed run exactly. Task list, test grouping, compatibility, counts, function list and next-stamp checks passed. The release fragment reminder is for versioned tasks.

**Hand-off.** One final push requests `[full run]`. GitHub Actions status is unverified here. The workflow reader could not authenticate. No Windows or GPU check. The lead handles review, queue and merge.

**Model and effort.** Second AI, Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. This session does not expose the exact picker variant or effort. High was appropriate for the geometry and edit checks. No subagents.
### 1020e – The ground · 31 Dec 2026

**For the owner's OK** · [All 120 pairs and close views](1020/e/README.md) · [Progress](1020/e/PROGRESS.md) · `task/1020e-the-ground` from main `ceeb3dde2`. Only the running line went to main. No queue or merge.

- **Edges.** Soil rises up to 23 mm where grass meets paving in the close render. Gravel breaks into the grass, sand spreads over hard ground and damp banks have a broken green band. The grain, age and bare patches vary in world metres. Where an unkerbed road has its own surface, the ground colour under it now stops inside the road. Compare [Hills E6](1020/e/hills-2.jpg) and [Coast E4](1020/e/coast-1.jpg). The latter still has light points on the shoulder. [Port E1 and E2](1020/e/port-1.jpg) show where stray asphalt was pulled off the concrete apron. Painted parking stays.
- **Use.** The map reader keeps tagged stops, benches, swings, gates and entrances separately from counted features. Footpaths, cut corners, parking and turning wear use an existing type of terrain channel. Doors, aprons, fence gates, painted roads, bends and verges follow the editable pieces. A current swept way contributes its wheel limits to the terrain at render preparation. Changes to the drive invalidate the strip. The road surface itself shows turning and braking wear. No changes to the driving height, grip or swept-way measurements.
- **Water.** The lowest way out over eight directions around a point affects where a puddle can form. [The same hollow dry](1020/e/dry2.jpg) and [after rain](1020/e/wet2.jpg) show cracks giving way to a reflection. Walls darken at the foot and have a broken drip line. The existing **Wet** slider also responds to rain and hail. The bank follows the existing water level.
- **Where.** The ground modules, terrain and scatter maker need the map reader and place builder for the inputs, the road shader for surfaced lanes, ground pieces for the raised edge and the weather shader for reflections. The three new mesh attributes are marked derived in the compatibility list. No new project setting, format version or texture asset. Updated the guide and What's new.
- **Cost.** Linux, Blender 5.2.3 CPU Cycles. The eight 640 × 360 close renders together took 693.25 s on main, 744.03 s here, **1.073× elapsed**. Process CPU was 258.04 s and 270.84 s, **1.050×**. Same 16 ground images before and after in every frame. This measures rendering, excluding place creation. Other jobs shared the machine. The 120 map pairs at 352 × 198 follow [1020p](1020/REF-judged.md) and ran in batches with different loads. They are the visual check. The new attributes take 36 bytes per terrain vertex before any extra copies, plus a float per grid point where map tread is kept.
- **Checks.** 475 distinct local tests passed across the work, including all 12 new tests, 110 tests of 0863a’s nasty maps, 46 coast, 54 ProRail, 135 railway, 33 place, 25 ground look, 23 terrain, 16 water, 18 compatibility and three focused road, grass and weather tests. A pool test first exposed false pooling at open edges. Other checks caught a gap in swept wheel lines and an extra colour mix going into the dry shader. The corrected bank and wall renders changed by at most one level per 8-bit channel after switching the algae tint to a multiplier. The timed close set preceded that equivalent change. Two time-limited railway checks passed with the renderers paused. Four fixture checks passed with localhost available. One standalone water undo and reopen test skipped because only Blender 4.3.2 was installed as an executable. The Python module used for the tests and pictures was 5.2.3. The guide built and the three edits were present in its HTML. The local CI precheck passed using the version on main because it could not list releases.
- **Limits.** Wear, care, the age of an edge, parking bays and the turning circle are estimates. The ground does not simulate traffic or water flow. Marks from map-only features stay at their map coordinates. A stop or swing can leave wear only when its tag is available. The road shoulders show the largest difference in the repeated views. Distant shots and some paths already fixed by 1020j change little. The 55 views in the brief have not been independently rescored.
- **For the lead.** Independent comparison with the linked photographs and the owner's OK are still due. One final push requests the full run. GitHub API access is blocked in this workspace, so the remote verdict needs checking before queueing.
- **Model.** Second AI, Codex (GPT-6). The brief asks for GPT-6.3 Astra · High. I could not verify the picker label or effort here. High was appropriate for the geometry, saved terrain and timing checks. No subagents.
### 1020h – The far land, round 2 · 31 Dec 2026

**For the owner's eye** on `task/1020h-far-land-2` · [Compare the five views and opposite suns](1020/h/README.md) · [Flight in both directions](1020/h/crossing.mp4) · [Harbour turn](1020/h/harbour.mp4) · [Progress](1020/h/PROGRESS.md).

- **B with C’s haze.** The [crossings for i](1020/EDGE-API.md) went to main first. The saved map supplies exits, bends, parcels and usable outlines. Supplied joint values take priority. Lines use the existing ground picture so spending the last triangle cannot erase a known road. Fine grain and paint soften over 340 m. The selected area stays put.
- **Districts.** Keep corridors open before placing crowns, roofs or equipment. Woods keep a roof of leaves and solid crowns by gaps and edges. Group roofs along streets. Use land cover and mapped use to place halls, tanks, silos, stacks, spires, turbines, masts and wired pylons. Check both sides of a long enough harbour bank for the ship and cranes. Guesses are marked in the plan. The grouped display stays fixed through camera moves. No new download, project field or control.
- **Light.** Use the square’s surface colours and damp variation, the existing elevation colours and one clear-air term for height and sun. Keep the sky, weather passes and water reflection. The optional month number has no seasonal effect until 1037k.
- **Counts.** The review harbour used 149,991 triangles and the town used 149,994. Both include the stitched ground. The 150,000 cap applies after closing the last wood edge. The height request is unchanged and the existing checks cover its 3 MB limit.

**For 1020f** · Linux, four CPUs. One fresh process per square and generation with the invented source, no map or photo. Times cover the far maker only. Peak memory is the whole process. These are single measurements.

| Square | Seconds before / after | Peak MiB before / after | Triangles before / after |
| --- | --- | --- | --- |
| 1 km² | 6.27 / 8.07 | 175.9 / 187.1 | 127,340 / 131,070 |
| 4 km² | 6.94 / 7.36 | 176.5 / 191.6 | 142,294 / 137,006 |
| 25 km² | 6.17 / 6.74 | 179.9 / 192.0 | 131,912 / 122,766 |

**Turning Heavy.** Median 2,762 ms without far land and 2,834 ms with it (+2.6%, within 5%) for the two pairs after the other local jobs stopped. Each pass has three warm-up frames, then nine steps of 3°. Reversed the order for the second pair. Large variation (−2.2% and +33.5% individually). Including the pair during the saved-place test gives +9.1%. Excluded the initial pairs with simultaneous rendering and the interrupted pair.

**Repeat without other work.** Ten pairs with alternating order, one warm-up frame and three measured steps per pass. Across all 30 frames each way the medians were 2,529 and 2,336 ms (−7.6%). The spread is too large to claim a speedup. Both unloaded comparisons were inside the 5% allowance.

Built the public Heavy scene and 300 m test place with Blender 5.2.3. Replayed visible mesh triangles and transforms in windowed Blender 4.3.2, the available desktop binary. Used the PC check's timed solid draws, 1,057 × 694, llvmpipe software rendering. Hid only the four far objects. 8,758,838 triangles without them, 8,882,296 with them. A CPU check of geometry. The owner's GPU and the Windows app still need a native comparison.

**Checks.** 88 distinct tests passed locally across the four far-land files, including 11 new ones. The first port trial missed the wire when sheds took a pylon site. Placing the line first fixed it. Reran the five saved-place cases with local server access after four could not bind a socket. Also passed all ten 0863a maps through the maker with a 192 m square on flat town cover and a reduced sheet. All coordinates finite, crossing IDs unique per map, at most 150,000 triangles. The guide built. The local precheck passed including the release comparison. The [first GitHub precheck](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53015676416) then stopped before the suite for a missing test duration. The timing tool ran all 11 again and wrote five seconds. The push-specific timing check now passes locally. [GitHub checks on this branch](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1020h-far-land-2) run on the last push. No queue or merge.

**For the lead.** The views use reconstructed study scenes with a simple foreground and the actual far maker in Cycles. Ground detail and shadow casting still change at the edge. The physical joint and its grade belong to 1020i. Missing ground facts stay unknown. A cut map cannot give a complete route or a true end. Existing terrain edits still drive the edge on refresh. Far pieces remain unselectable and this adds no separate editor for them. The original photograph links were inaccessible here. I used the study's observations. A separate comparison with the photographs and the owner's visual approval remain open.

**Model.** Codex, GPT-6. Assigned GPT-6.3 Astra · High. The exact picker label and effort are unavailable in this session. High fits the geometry and motion checks.
