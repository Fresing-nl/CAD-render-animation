# 1015 – A real place looks lived in

**Started by:** lead, 30 Dec 2026, 14:4x (the owner, today: "World gen is also a priority"). From 0863c's own list of what still looks wrong on its pictures.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | Bridges, quays, fences and gardens | Opus · Medium | – (from 0863c's finished branch) |
| **b** | Fronts of houses: windows, doors, chimneys | – | **closed, goes on as 1018** |
| **p** | What stands in gardens, on quays and in industrial yards, how tidy or messy, and where sheds and garages can be read from (findings only) | GPT-6.3 Astra · High | **now** |
| **c** | Things for gardens: the objects | Opus · Medium | **now** |
| **d** | Things for quays, ports and industrial yards: the objects | Opus · Medium | **now** |
| **e** | Who lives here: the placing, from very tidy to children playing to a mess; sheds and garages where they really are | GPT-6.3 Astra · High | **now**, core only, from a's branch; its line in the app after a and c are on `main` |
| **f** | Fences, walls and hedges of many kinds | Opus · Medium | **now**, from a's branch; queue after a |

**His answer on a (30 Dec, evening):** "clearly better than the last version" – a goes in after its mends. And: "gardens and sheds and all kinds of objects should exist to place in gardens. Sheds and garages from satellite data. Toys and bikes and other items in the garden, and the placement should be realistic: some have it very messy or kids playing, some are very tidy. Different types of fence and walls and hedges to generate. More item types for the quay and industrial area to be placed and generated. There should be a clean transfer between a bridge and the ground/road around it." The last one is **1020i**.

# 1015a – Bridges, quays, fences and gardens

**Who:** worker · **Status:** open – can start · **Branch:** the session's
**Area:** new `core/place_extras.py` and its tests; one call each in `core/place_fit.py` and `blender/make_place.py`; the reader's lines for fences (`core/mapdata.py`, adds only); guide, tour stop. **Not:** `core/road_decks.py`, `roads.py`, `area_pieces.py` beyond a fault found; the far land (0863d), roofs and ground (0863f), rails (0904g, 0906b)

**Starts from 0863c's finished branch** `claude/exciting-shannon-ssw60e` (green, queued): merge it in first when it is not on `main` yet. Queue only when it **is** on `main`.

Everything exists already and is only not used by a real place: bridges since 0629e (`tasks/0629/ROADS-API.md`), quay walls with bollards, fenders and ladders, and fences with gates since 0860g (`tasks/0860/AREA-API.md`), plants (0818).

1. **Bridges:** `Place.bridges` becomes real decks with piers and railings, joined to their streets at both ends. The free height below by what passes under it. Several beside each other stay apart; one that cannot be built stays a gap and is named. No pier in a street, in water that ships use, or in a railway's way.
2. **Tunnels:** the street goes down between walls and ends at a dark mouth, or stays a gap and is named. The simplest that looks right.
3. **Quays:** where the map says quay or pier, or a harbour's water meets paving, the quay of 0860g with its bollards, fenders and ladders. Otherwise today's bank.
4. **Fences, walls, hedges** of the map at their places, with a gate where a street or path goes through.
5. **Gardens:** behind houses that stand in a row or alone in a village, a lawn, a hedge or low fence, a path to the door, now and then a shed. A guess, and said so. Switched off with one tick; none in an industrial area or a harbour.
6. All of it are ordinary pieces that can be changed or deleted one by one. Make again and "what you changed" know them.
7. **Found by 1011c, mend it here:** a rapid or waterfall the user added is thrown away when the place is made again, and nothing warns (`make_place._stamp` does not know `maker_falls`' choices). It is named like the other things that would go. A test that fails before.
8. 1 km² of town at most 1.3 x the time and memory of 0863c's table.

**Done when:** all points, each with a test · an independent tester with 0863a's ten nasty maps and 20 invented ones by chance: nothing stands in a street · **pictures for the owner's OK** ("WAITING FOR YOU:"): 0863c's village and harbour again, the same cameras, before beside after (`tasks/OWNER-PAGES.md`) · one `[full run]`, report, queue.

## Design (1015a)

- `core/extra_pieces.py`: the new pieces as terrain stamps (bridge, also a jetty on piles; tunnel mouth; hedge / wall / wooden fence;
  garden) and their shapes. The quay and the metal fences are 0860g's own pieces.
- `core/place_extras.py`: `build(t, place, gardens)` after the crossings, before the plants: tunnels, bridges, quays, jetties, fences,
  gardens – each kept clear of what stands already. What cannot be built is named with its reason.
- **An own bridge piece instead of 0629e's decks:** those carry a street of the user's over a street of his; the map's bridges end on
  streets that are drawn already, at given heights, over water or rails, and need a pier plan. `road_decks.py` stays as it was.
- `blender/maker_extras.py`, `ops_extras.py`, `ui_extras.py`: one object per piece, picked, changed or removed one by one.

## Report (1015a)

**Chat / date:** Claude Code on the web, 30 Dec 2026, Opus · Medium.

**What changed:** points 1–7 as asked. Files outside the area, each with one or two lines so that the new pieces are known there:
`ground_cut.py`, `ground_drag.py`, `lifting_around.py`, `web3d_around.py`, `terrain.py`, `real_place.py`, `real_roads.py`,
`ui_real_place.py`.

**Tested and measured** (web machine, 4 cores, no graphics card):
- 1 km² of dense town, 1,150 buildings, both runs side by side, with every check in: 58.2 s and 3.60 GB without, 70.6 s and 3.78 GB
  with the gardens = 1.21 x the time, 1.05 x the memory (allowed 1.3).
- Independent tester (a subagent that did not write the code): the ten nasty maps, 20 maps by chance, 34 worst cases, two more. First
  run: 25 of 66 faulty (quays that dug the other bank away, gates shut across a street, fences through gardens …); now 0 of 66.
- Then 150 more maps by chance: 3 still have a fault: a footbridge's railing in the bend of its own path, a yard lane with some ground
  over it (no piece near), and one of two bridges whose streets lie only 1 m apart (its end reads as a step). Not mended.
- The tests of the area: 235 passed.

**After his OK (30 Dec, "clearly better"), before it lands** – with 0863d's finished branch and `main` merged in:
- The way under a bridge is asked again each time a pier goes and the deck gets deeper, until nothing changes, and once more on the
  bridge as it will be drawn. The second look's case (120 m, 1.15 m over the road) now stays open and is named. A bridge keeps what
  it found under it (`Bridge.free`): **Change…** to a deck that would hang too low is refused in one sentence, nothing changes.
- The picked piece is let go at Make, Undo and Redo, and is known by where it lies, not by its number only.
- A jetty is led on up to 6 m to the finished quay or the land, level with it; one that reaches neither is made and named.
- Quay walls that go on into each other know it (`Quay.meets`): no bank between them, their corners mitred. The heap of sand is gone.
- The coping has the concrete of its wall (no patches).
- The four choices gardens x far land: each made once in Blender, a test.
- The red tests of run 52779860322: a tour title, the search words, a guide picture (594 -> 188 kB), a form's lengths in the units tests.
- On the 4-core web machine: the real app, page Real place, 34 of 34; the tests of the area green.
- Independent tester's 66 cases again: 66 passed (its check now knows that two quays that meet share a face).

**Full runs after his OK:** 52820519459 red: a test of mine had taken the "no Blender here" mark of the test below it (mended), and
suite 45 stopped at its 19 minutes in `test_train_frame.py` (997 s, task 1027). The next one waits for 1027 on `main`, so that it does
not stop at the same place again.

**Subagents:** one, the independent tester. **Model and effort:** right; the geometry of the bridges and quays was at its upper end.

**Open points / follow-up tasks:**
- Railway bridges and tunnels are named as left open.
- Two streets that meet at different heights right at a bridge's end (the map reader's): the bridge stays open and is named.

# 1015p – What stands there (findings only)

**Who:** second AI · no code, no branch, no test run · **File:** `tasks/1015/REF-things.md`, to `main` with `[skip ci]` early and again as it grows

1. **Gardens.** From at least 60 photos over ten countries (links only; gardens as seen from the street, a bridge, the air; no person, no name or number in the file): what stands in them, how often, how large, where (against the house, at the fence, on the lawn), in which season. **At least eight ways people keep a garden,** each with its own things, numbers and order: very tidy, garden lover, small children, teenagers, handyman, animals, paved and empty, neglected, half finished, holiday home. Their shares by country and kind of house, and how neighbours differ.
2. **What belongs together:** a trampoline with worn grass round it, a bike against a wall and not in the middle of the lawn, a ball where it rolled, wheelie bins at the gate on one day, a hose from its tap, chairs round a table and one a metre off. As rules that can be built: thing · next to what · how far · how turned · how many.
3. **Front gardens, drives, carports, balconies** the same way.
4. **Quays, ports and industrial yards:** by kind of work (containers, bulk, timber, steel, fish, offshore base, shipyard, scrap, builders' merchant, transport firm, factory, workshop, farm yard): which things, how many a hectare, in rows or heaps, what lies along the fence, where people walk, park, smoke. At least 80 things, those the app has marked (`core/props_detail.py`, `core/surroundings.py` PROPS, 0860's pieces, `core/workshop_*`).
5. **Sheds and garages where they really are.** Which open data holds them, how completely, how old, and under which terms (may a sold picture show what was made from it?): the map's own `building=` words, national building registers (the Netherlands' BAG and 3DBAG: from which size?), Overture, Microsoft's and Google's open footprints, open aerial pictures by country (the Netherlands: PDOK). Read each licence at its source; the maps and pictures of Google, Bing and Esri only if their terms allow reading things off them. Then: **can they be found in an open aerial picture by a program on the user's PC,** without a cloud and without a trained model of others whose licence forbids it? What it would find, what it would get wrong, how much work. Say what you would do.
6. The list for c and d: thing · sizes · how it is made · materials and colours · worn or new · how often · Close-up or only from afar. In the order of how much each adds to a picture.

# 1015c – Things for gardens

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** the session's, from `main`
**Area:** new `core/garden_things/` (one file a family, found by itself), `blender/garden_things.py`, tests, `tasks/1015/THINGS-API.md`, page `tasks/1015_page/c/`. Read `tasks/0918/CLOSE-API.md` (the rule for close-up), `core/props_detail.py`, `python3 tools/notes.py --area looks`. **Not:** `core/place_extras.py`, `extra_pieces.py`; the vehicles; plants (0818)

1. **First the note** (`THINGS-API.md`, to `main` with `[skip ci]` in the first hour): how a thing is asked for (kind, size, colour, wear, number), its outline and height, what it stands on, which side goes to a wall, its levels. 1015d uses the same way, 1015e places by it.
2. **Buildings of a garden:** sheds in wood, metal, plastic and brick with lean-to, gable, mono and flat roof, 1.2 to 6 m, door open or shut, things to be seen inside when open; garages of one and two cars in brick, concrete, sheet and wood, joined or alone, door kinds; carports; greenhouse; summer house; pergola; playhouse; chicken run; rabbit hutch; log store.
3. **Children:** trampoline with net, swing, slide, sandpit, paddling pool, football goal, scooter, balance bike, tricycle, pedal car, balls, bucket and spade, chalk on the paving, see-saw, tree house as a frame.
4. **Bikes** of six kinds (town, child's, sport, cargo, electric, old), standing, leaning, lying; racks and a bike shelter.
5. **To live in:** tables, chairs and benches of several styles, lounge set, parasol, awning, barbecue, fire bowl, hammock, deck chair, hot tub, pool above and in the ground, washing lines with washing, pots, raised beds, compost bin, water butt, hose reel, wheelbarrow, mower, tools, ladder, garden lamps, bird house, gnomes and an ornament or two, dog house.
6. **What nobody shows:** heap of sand, stones on a pallet, rubble bag, old washing machine, tyres, planks under a sheet, broken chair, skip, boat or caravan under a cover, moss, leaves; wheelie bins (three kinds, by country's colours).
7. Close-up, Normal and Far; new to old by 0921a's sliders; each thing one mesh used many times; 2,000 of them in a place cost next to nothing. The limits per level in the note.
**Page for his OK** (`tasks/OWNER-PAGES.md`): each family together at eye height, one garden put together by hand as proof (a tidy one and one with children), a grey picture, 3 m close. Then "WAITING FOR YOU:". After it one `[full run]`, report, queue.

## The owner on 1015c (31 Dec): not yet

"Still a bit plain, there should be very realistic parts that can fit into the scene of close up shots. Look at real pictures and 2d drawings to make more accurate. And think of how these objects are actually built." → **1034**: first six things built twice to find the way, then the garden things by it. 1015c's branch goes on only through 1015g: names, places, sizes and choices stay, the drawing is replaced.

# 1015d – Things for quays, ports and industrial yards

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** the session's, from `main`
**Area:** new `core/yard_things/`, `blender/yard_things.py`, tests, page `tasks/1015_page/d/`. The way of asking is 1015c's `THINGS-API.md`: when it is not on `main` yet, write yours the same as `core/props_detail.py` does and move over when it is. **Not:** 0860's files, `core/surroundings.py` beyond adding rows

What the app has already (containers, pallets, drums, crane, reels, …) is looked up first and not made twice; what looks poor from 3 m is made again under the same name.
1. **Quay:** bollards of five forms, mooring ropes in loops and coils, fenders waiting, ladders, life ring posts, shore power boxes, water and fuel posts, gangway on wheels, rail stops, hose reels, nets, fish boxes, crab pots, anchors, chains in a heap, buoys, warping capstan, lamp masts, a small office box, warning signs.
2. **Port and offshore base:** reels large and small, pipe racks and pipe bundles, baskets and skips for lifting, gas racks, tank containers, half-height containers, sea fastening pieces, spreader beams on stands, grillages, chain stoppers, big bags, bulk heaps with walls of blocks, conveyor, hopper, grabs, dunnage.
3. **Industrial yard:** racks with beams and plate, steel coils, scaffold in stacks, concrete pipes and blocks, formwork, cable drums, IBCs, gas cage, silos, tanks in a bund, generator, compressor, transformer box, site huts one on two, waste skips by kind, pallets in stacks and broken ones, weighbridge, truck wash, barriers and height gate, smoking shelter, bike shed, picnic table, loading ramp, jersey barriers, cones.
4. **What makes it real:** marks of oil and tyres, weeds in the joints, a pool, sand in the corner, a cloth, loose straps, stickers and stencilled numbers (invented).
5. The same levels, wear, limits and page as 1015c: a quay, a base and a yard put together by hand.

# 1015e – Who lives here: the placing

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1015e-who-lives-here`, from 1015a's finished branch `claude/wizardly-hamilton-edl371` · **Area:** new `core/garden_life.py`, `core/garden_life_rules.json`, new `core/yard_life.py`, tests, `tasks/1015/LIFE-API.md`. **Core only,** no Blender. 1015p runs beside you and fills `tasks/1015/REF-things.md` on `main`: build on your own first numbers, marked guess, and take its ways, rules and shares over before you finish; the files of others get one line each at the very end, when 1015a and 1015c are on `main`

1. **Every household is somebody:** from house, plot, country and number: who (p's eight ways and their mixes), how tidy (0 to 1), how much money, how old the garden; neighbours differ, one street has its own spread. One slider for the whole place: Tidy · Usual · Messy, one for how much stands there.
2. **The garden is laid out** from its real outline: terrace at the back door, path to the gate, lawn, beds along the fence, shed in a far corner or at the side, drive and garage at the street. No garden in the shape of another one beside it.
3. **Sheds and garages:** where the map or a register has one, that one, with its true outline and turned as it is; else by share. Garages at a drive that leads to a street.
4. **Things by p's rules** (next to what, how far, how turned): bikes lean on something, toys lie where children were, chairs stand round their table, worn grass under a swing. Things may touch, never stand in each other, never block door, gate or path; round things roll to the low side.
5. **Quays and yards** (`yard_life.py`) the same way by kind of work: rows with aisles a forklift can drive, heaps against walls, a place where things have been forgotten; swept ways and the crane's rails stay free.
6. It hands over plain data (thing by 1015c's and d's names, place, turn, size, wear, number, why, `sure` or `guess`); a name that is not there yet gets the nearest one and stands on the list "wanted".
7. Same number, same garden; what the user moved or deleted stays so when the place is made again. 1,000 gardens in under 5 s.
**An independent tester** with 0863a's nasty maps and plots of 20 m² to 5,000 m². **A drawn sheet from above** (lines, no Blender): 40 gardens of one street, and three yards: a person must be able to say who lives where.
When it is done: report, "READY FOR THE LEAD: 1015e".

## Design (1015e)

- One caller per plot. `core/garden_life.py` owns the shared footprint checks, deterministic household, garden and handover. `core/garden_life_rules.json` holds the editable guesses. `core/yard_life.py` lays out working yards. No saved fields or Blender changes.
- The builder owns those files, the sheet, API note and garden and yard tests. The independent tester owns only `tests/test_life_break.py`, checking nasty maps and plots from 20 to 5,000 m² against the public contract in [LIFE-API](1015/LIFE-API.md).

## Report (1015e)

30 Dec 2026 · second AI · `task/1015e-who-lives-here` from 1015a at `eda81465c`. Requested model and effort were GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex and does not expose the exact picker label or effort. High was appropriate for the geometry and independent checks.

- [Plan sheet](1015/life.svg) · [API, inputs and repeat commands](1015/LIFE-API.md). All ten 1015p patterns appear on the same invented street. The three yards handle containers, steel and bulk. The core accepts place-wide order and amount, keeps registered outlines, reserves routes and replays edits supplied by the caller. The shares and dimensions are picture estimates.
- On the Linux cloud machine (4 CPU quota, AMD EPYC 9V74), 51 new tests and 34 existing 1015a tests passed. I also ran those four test files in a separate copy of 1015a at `3d2ca86dc` with 1015e added. All 90 tests passed there, including five added by 1015a.
- The speed check kept 1,000 plans in memory, 12 m wide by 16–18 m deep, angled routes, shared street, supplied frontage, usual amount. Offline 13,912 objects in 2.85 s. With 1015c's catalogue 13,644 objects in 4.09 s. A separate rectangular test with that catalogue took 11.52 s before caching and 3.94 s after. No rendering included.
- One independent tester wrote 16 tests, including a house in each of 0863a's ten nasty maps, notched plots from 20 to 5,000 m² and a diagonal crane rail. Its extra probes found a gate over a real shed, disconnected paving, collisions with 1015a roofs, a sideways garage, lost swing clearance and missing chairs after moves, balls inside trampoline clearance and widely separated bins. Corrected on this branch. In a separate stress check the builder found a ball corner past a sloping edge, changed the tolerance to a distance and checked 15,591 objects on 1,000 rotated plots. No other agents or merged work.
- Final [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52825940467) on `77342f994`. Eight tests failed in five suites. All eight test names and errors match the [1015a base run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52779860322) after ignoring a memory address. They cover the tour label, unit fields and tooltips, the guide image size, guide search and app search. The [lead assigned these to 1015a](https://github.com/Fresing-nl/CAD-render-animation/blob/main/tasks/answers/2026-12-30.md#1015a--before-it-lands). No new failures.
- Four requests including three superseded before a verdict after local failures with 1015d substitutions, rotated corners and the 1015c speed target. Stage pushes also started lane runs.
- Live checks on separate catalogue branches. All 14 work types against 1015d (through `2bdf1c2d7`), each on a 1 ha yard. Fixed wrong spelling matches and empty rows with fixed-size substitutes. Checked 570 objects on 40 plots against 1015c (`1cc11d982`, catalogue unchanged at `6a6d0c7df`). **Before bringing c and d together**, resolve their duplicate `hose_reel` ID. It stops the combined catalogue loading. Reproduction in LIFE-API.
- The app call waits for 1015a and 1015c on main as specified. No Blender, saved-project, shared app files, guide or release changes. The caller supplies permitted, projected records and keeps edits. No imagery recognition or network lookup.
- Pushed only this branch. The lead owns the queue. When combining with main, keep main's newer 1015 brief and the 1015a and 1015e reports.

# 1015f – Fences, walls and hedges of many kinds

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** the session's, **merge 1015a's branch in first** (`claude/wizardly-hamilton-edl371`), queue when that is on `main`
**Area:** new `core/barrier_kinds/` (one file a kind, found by itself), `core/extra_pieces.py` only where `Barrier` asks for a kind, tests, page `tasks/1015_page/f/`. 1015a's chat mends wall ends in `area_pieces.py`: keep off that file

Today there are five: hedge, brick, stone, concrete, wood, each one swept shape. "One swept profile with small offsets" is what 1020p sees first on them.
1. **Fences, at least 16:** close boards upright and lying, woven panels between posts, picket, ranch rails, split rails, post and wire, sheep mesh, welded mesh panels, chain link, palisade, wrought iron on a low wall, bamboo and reed, corrugated sheet, site fence on feet, snow fence, crash barrier in wood.
2. **Walls, at least 10:** brick in three bonds with piers and copings, dry stone, rubble in mortar, rendered, concrete panels between posts, gabions, blocks, sleepers, a retaining wall with a step in the ground.
3. **Hedges, at least 8:** clipped box, privet, beech (brown in winter), conifer, laurel, hawthorn in the field, loose flowering, ivy on wire; with a top that is not level, thin places, a hole at the foot, new shoots, leaves on the ground.
4. **Gates and ends** of each, posts at corners and slopes (stepped or following), gaps, a leaning post, a board off, repairs in another colour, moss, plants growing through. New to neglected by one number.
5. **By country and place:** a table "which kinds where" that 1020d and 1015e read.
6. Close-up, Normal and Far; a kilometre of each at Normal measured.
**Page for his OK:** every kind at eye height and close, new and old, a street with six different neighbours; a grey picture. Then "WAITING FOR YOU:". After it one `[full run]`, report, queue.

# 1015g – Gardens, yards and fences fit together (core)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1015g-gardens-fit-together`, from `task/1015e-who-lives-here`, then merge `claude/lucid-planck-w4062d` (c), `claude/bold-planck-75ps5z` (d), `claude/gracious-lovelace-wxykr0` (f) · **Area:** `core/garden_life.py`, `core/garden_life_rules.json`, `core/yard_life.py`, `core/garden_things/__init__.py`, `bikes.py`, `mess.py`, `core/yard_things/__init__.py`, `core/barrier_kinds/` only its list of names and countries, tests. **No other shape changes:** c, d and f wait for his look at their pictures
**GitHub is short of test machines (30 Dec: 1,000 pieces waiting).** Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
**From** `tasks/1007/i/REVIEW-2nd.md`, faults 2, 7 – 11 and "What merges" (how each clash is settled stands there). Repeat each first.
1. **Two shelves, two doors:** gardens find garden things, yards find yard things; both can be loaded together; the reel that is there twice gets two names.
2. **Bikes** lean once and stand on their tyres, at the wall, not in it.
3. **A fence is handed over as what it is:** kind, the side that is free, its thickness, gates, season, a number that stays. Things stand against its inner face, not on its middle line. One word for the same fence on both sides; an unknown word is said, never "none".
4. **A guessed shed stands before no window and no door;** a mapped one stays where it is. Its wood, roof and door differ from garden to garden, and stay with the garden.
5. **Bins by country** (Netherlands, Britain, Italy have their own streams and colours; others the nearest, said so), by household.
6. **The number of a garden comes from the place on the map,** not from the scene's origin: moved 100 m the same garden is the same.
7. A street of 40 with gardens and backs, made whole by one call, drawn once with c's, d's and f's pieces; times; pictures at eye height on your branch, 1600 wide, `tasks/1015_page/g/`.
Tests that failed before, one `[full run]`, report, "READY FOR THE LEAD: 1015g". Lands after c, d, e and f.

## Report (1015g)

30 Dec 2026 · second AI · `task/1015g-gardens-fit-together`. Requested GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex and does not expose the picker variant or effort. High suited the geometry and the checks across four branches. No subagents.

- Started at 1015e `a74e7e294`, incorporated c `6a6d0c7df`, d `2bdf1c2d7` and f `988ee016e` on this branch. Kept both workspace exceptions (limit below 207), rail and Real place tour entries, both sets of guide questions and search words, the two object notes and a/e reports. Only the running row went to main.
- Repeated 1007i 2 and 7–11. The duplicate reel stopped discovery and all 75 yard entries failed both garden readers. The bike reached 0.335 m against a 0.310 m plane even before the second tilt. A bin reached 0.18 m into the hedge. A Barrier raised TypeError. Both British boundary words returned an empty string. The Italian shed was at (2.14, 14.24), 0.24 m off the wall. All three bin samples used Dutch residual waste. A 100 m move changed the table number from 309826189 to 927782576 and lost the shed.
- [Inputs and handover](1015/LIFE-API.md) · [four eye-height pictures, 1600 × 900](1015_page/g/README.md). Separate readers and reel IDs. One lean pose with both tyres grounded, checked across six types, three forms and three levels. Each shared line has one owner, with support faces and openings for each garden. Unknown words raise a named error. Guessed sheds keep clear of doors and windows. A surveyed shed stays in place even across an entrance, with an obstruction note. Finishes and household waste streams repeat. Supply the scene origin in projected map metres, or a persistent number for an isolated garden.
- Measurements on the four-core Linux cloud machine, AMD EPYC 9V74, Blender 5.2.3 CPU. One call planned 40 addresses, 80 gardens, 164 fences and a container yard in 1.65 s. Building the one scene took 55.85 s. Tests ran alongside the pictures. The 1015e benchmark with the other jobs paused kept 1,000 gardens in memory in 3.98 s offline (12,795 objects) and 3.62 s with c (12,518 objects). An earlier isolated run took 3.47 and 4.31 s. With other tests running the catalogue took 5.91 s before caching rectangles and reusing offsets, and 5.014 s in a later run. The five-second test needs the machine to itself.
- The first nine regression cases all failed before the changes. Now 66 planning tests pass across test_gardens_fit, test_garden_life, test_yard_life and test_life_break. A final check caught different recycling streams on two plots of one address. They now use one household selection. I compared the complete drawing inputs for the pictured street again after that fix. They stayed identical.
- The combined branches lacked six 1015c fields in the test inventory. Recorded the existing keys and added individual and batched examples alongside the yard examples in the crane fixture generator, `tools/make_compat_project.py`. All 18 compatibility field tests passed. The 970 KB crane sample exercised all four JSON choices and reopened with the same summary and picture. Blender warned about the existing `rail_kind` enum.
- Wider run of garden and yard objects, barriers, place extras and Blender tests. 911 passed, one skipped, one failed to start. Both exceptions need the standalone Blender 5.2.3 executable, missing here. The official download site returned HTTP 403. In fresh processes using the Blender 5.2.3 Python module, the skipped selection test passed and the unchanged extras_undo_child.py passed all 21 checks, including undo, redo, save and reopen. Standalone launch remains unverified.
- Local checks of counts, functions, groups, compatibility, the task list and upcoming stamps returned no errors. Tour and version stamps remain for landing. One final push requests `[full run]`. This environment permits Git access to the repository but blocks the Actions API, so I could not verify the remote run.
- Limits. Bin colours are illustrative local schemes. Unsupported countries get an estimate in the notes. Fence clearance uses the stated thickness, so foliage and projecting details can extend past it. Plot lines must match to share an edge. The pictures use invented, flat ground and 1015c's repeated picture walls. No changes to app controls, the saved format or shapes outside the bike. The lead handles landing after c, d, e and f. No queue or merge to main.

### 31 December follow-up (1015g)

- The lead reported two failures in [run 52860213320](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52860213320). Brought 1015a through `4519fe790` into this branch. Kept the Dutch roof and aerial photo questions alongside the fence questions, and retained the garden API and reports.
- Reproduced the missing colour entries on `8014d32ca`. All ten files supply materials for renders. Listed the seven garden files and three yard files individually in `tools/colour_inventory.py`. The strict scan passes. No changes to the colours or the app theme.
- 112 local tests passed across the inventory, guide search, planning, compatibility fields, Dutch roofs with gardens and two maker cases. The selection test now runs. Only the standalone Blender test skipped because its executable is absent. The undo script also passed all 21 checks separately with the Blender 5.2.3 Python module.
- One new `[full run]` requested on the task branch. The lead takes 1015c, d and e with 1015g. Owner feedback on c, d and f comes here too. No queue or landing.

# 1015b – Fronts of houses (when 0820c and 0863f are on `main`)

Windows, doors, sills, gutters, chimneys and house numbers on the plain buildings of a place, by kind, age and country, from a number so that it stays the same. Near: real depth; far: a picture. Ten looks for the owner to pick from first. The lead completes this brief when it can start.
