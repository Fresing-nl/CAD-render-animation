# 0911 – Study: the app's assets, motions, maps and buildings in a game engine (findings only)

**Started by:** owner, 26 Dec 2026 · **Who:** worker · **Model:** Opus · effort Medium · **Status:** done – findings (26 Dec 2026; round 2 the same day: his PC's numbers, springs, boats and sea, things that open)
**Area:** `tasks/0911-*.md`, `tasks/0911/` on `main` (`[skip ci]`); prototype on its own branch, never merged
**Builds on, does not repeat:** 0679 (glTF + "machine file" for joints and functions, `tasks/0679/FORMAT-NOTES.md`) · 0793 (Godot 4.8 runs on the web machine; its kit for the owner's PC waits for his run) · 0680 (real time, controls)

## What the owner said

> "Could these assets and animations/joints be used inside a game? Or be converted? Just curious." · "And the generated maps" · "And buildings"

A game with free roaming is the yardstick: 60 pictures a second, one drives or works the machine oneself, many vehicles in sight. Not a simulator with a PLC (0679, 0680), not a preview window (0793).

## Questions

1. **What goes across as it is, what is baked, what must be made again,** in one table, each tried or named "not tried": vehicles, machines, boats, ships and trains in their levels of detail · joints, cylinders, steering, suspension, tracks and chains, hoses, cables · ready moves and films as clips · lamps, glass, paint schemes, wear · people · workshops and generated buildings with their doors and cranes · terrain, roads, crossings, water, plants · a real place from the map · sea, live ground, carried material, water jets, weather and sun.
2. **Joints a player works himself** against clips that only play. What works out cylinders and links in the game: a small solver from the machine file, or tables? What does it take for wheels that carry the vehicle, and for a trailer?
3. **Speed:** draw calls, materials, triangles per level against what a game wants; pictures of paint and looks baked together (how large, how sharp at 2 m); simple bodies for collisions; which of our five levels fit.
4. **Maps:** how big a square stays quick; terrain as a height map in tiles, roads as meshes, plants as instances; what a map of 1 and of 4 km² weighs. Collision, a way to drive on it.
5. **Buildings:** inside and outside, rooms one can walk into, doors that open, far levels.
6. **Which way:** one export for all (glTF + the machine file) or one per engine (Godot, Unreal, Unity); what each reads by itself.
7. **What may be used where, each at its source with date and link, no legal advice:** the app's own models and generated things · looks and pictures of others in the app (per item: may it be handed on inside a game as a file?) · OpenStreetMap data in a map one hands out (what must be named, what must be shared) · the height, land-cover and Dutch coast sources · the engines' terms, and that no code of the app goes into a game that is not under the GPL.

## Prototype (at most a third of the effort)

One small scene from the app, in Godot 4.8 on the web machine: a truck with trailer or a forklift whose mast one moves oneself · one generated building with a door that opens · one square of invented map (never a real address) · one clip from the app. Measured: sizes, draw calls, loading time; places of the joints against the app. A folder with a start file for the owner's PC, five minutes, numbered clicks. Unreal only on paper, unless 0793's kit has been run by then.

## Report

In short, ten lines · the table of question 1 · what it would take as tasks (S / M / L, order, which part is useful for renders and the 3D page too) · pictures of the scene · at most five choices for the owner, each with a recommendation.

**Not:** a game · app code on `main` · business plans or licence plans of Fresing · anything of the owner's employer or clients.

---

## Findings (26 Dec 2026)

Prototype: branch `claude/nice-cannon-lwnsr6`, `tasks/0911/proto/` (README there; never merged). Measured on the 4-core web machine, which has **no graphics
card**: sizes, counts, loading times and places are real, **pictures per second are not** – those come from your PC (next section).
**Round 2 below is newer than the rest: where the two differ, round 2 counts.**

### In short

1. **Yes.** A forklift, a truck with trailer, a hall with an overhead crane, a film and a whole invented village went from the app into Godot 4.8 and can be played.
2. **Motions work both ways.** The player moves the mast himself, or a clip from the app plays. The forklift's pieces stood within 0.001 mm of the app at 4 positions; the clip within 1.7 mm (its keys are thinned on purpose).
3. **The part list of joints is not enough by itself:** cylinders need an "aims at" line, chains and hoses a "stretches between" line in the machine file. With those, a reader of about 100 lines moves the whole mast.
4. **Buildings go across almost ready.** You drive and walk into the hall, doors open and stop you when shut, the crane runs. Only the rolling curtain needed help.
5. **Maps go across well.** Village (0.6 km²) 11 MB, town (1 km²) 36 MB, countryside (4 km²) 18 MB; loaded in 2 – 4 s on the web machine.
6. **Looks go across simplified:** plain colours are sharp at any distance and cost next to nothing; dirt, wear and fine paint structure stay behind.
7. **Speed: the count of pieces is good, the far levels are missing.** 640 trucks on the road came to 28 million triangles with their shadows: a level far below today's "light" one is needed, for trucks and trees. *(His PC still made 141 pictures a second of it: see round 2.)*
8. **Today's 3D page file does not open in Godot as it is.** It stores its points in a packed form Godot refuses. A small step unpacks it (then a third to a half larger).
9. **One export for all engines** (glTF + the machine file) with a thin reader per engine, Godot first. Unreal and Unity were only looked at on paper.
10. **Rights:** the app's own models, generated buildings and invented maps are the simple case. A real place from OpenStreetMap brings duties; other people's looks differ per source.

| | |
| --- | --- |
| ![](0911/img/yard.jpg) Truck, forklift, hall and the film (yellow crane) on the invented village | ![](0911/img/inside.jpg) Inside: open door, overhead crane, pallets that can be lifted |
| ![](0911/img/street.jpg) A street: road and kerbs as meshes, plain houses, traffic | ![](0911/img/map.jpg) The village from the air (768 m a side) |
| ![](0911/img/two_metres.jpg) From about 2.5 m: colours only, no baked pictures | ![](0911/img/truck.jpg) Truck and trailer, "near" level |

### Round 2 (26 Dec 2026): your PC, springs, boats, things that open

The owner, after the first trial: *"I think we should continue. and to add the updated vehicles and trucks and such. could we also add suspension and ships/ocean to the test. and
animations/control on vehicle, like the back doors on a trailer or crane on a boat."* And he took the advice of choice 1: **only the parts that also help renders and the 3D page**
(far levels for vehicles, lighter trees, "for a game engine" at the 3D export).

**His PC (RTX 3090, Windows, round 1's zip; pictures per second, in brackets the slowest 1 in 100 in ms).** The packed program starts and runs on Windows. Loading: about 1 second a map.

| Map (window) | View | 20 trucks | 160 trucks | 640 trucks |
| --- | --- | --- | --- | --- |
| Village (1920 x 1080) | street | 284 (4.4) | 237 (5.3) | 152 (8.4) |
| | air | 240 (5.4) | 208 (5.9) | 144 (8.6) |
| Town (1920 x 1080) | street | 602 (2.5) | 463 (3.1) | 232 (6.0) |
| | air | 703 (2.1) | 484 (3.0) | 202 (7.8) |
| Countryside (3840 x 2054) | street | 223 (5.5) | 202 (6.2) | 144 (8.8) |
| | air | 230 (5.9) | 202 (6.1) | 141 (8.8) |

60 is the yardstick: the worst case gives 141. **So on this card the far levels are not urgent for speed;** they matter for weaker cards, the 3D page and renders with much traffic.

**New in the trial** (measured on the web machine, no graphics card; pictures per second of round 2 come from his PC again):

| What | How it works in the game | Checked |
| --- | --- | --- |
| Newest vehicles: three tractors, curtain trailer, tipper, low loader, van, bus, forklift of 0891c | the app's shapes | trailers' king pin within 0.01 mm |
| Springs | a spring and a damper at every wheel; the body heaves, nods and leans, wheels and axles stay on the road | standing: 0.00 mm of movement; 9 cm humps at 20 km/h: wheels move 74 – 86 mm against the body, it leans up to 1.9 – 3.7° |
| What opens: cab doors, trailer doors, ramps, tipper body, bus doors | hinge, direction and angle from the app's own table | 114 points on opened parts within 0.02 mm of the app |
| Trailer left on its legs, picked up again | one key | it stays where it stands; coupling works |
| Sea: harbour, North Sea, Atlantic, storm | the app's 64 rows of waves worked out in the engine | water height within 0.003 mm of the app at 160 places and moments |
| Three boats one sails | the app's hull numbers (weight, rolling, speed, turning) | rolling 6.5 s / 2.6 s as in the app; ship 15.1 of 15.5 knots; turning circles as given |
| Crane on the work boat and the supply ship | the app's links and cylinders | hook, jib, cylinder within 0.03 mm at 4 positions each |
| A load lifted | it swings on the rope, pulls the boat over, stands on deck and rides along | the program lifted a crate from quay to deck in a 2 m sea; she leaned 12° |
| Far levels | full to 60 m, outline to 180 m, block beyond | 640 vehicles in the street: **34 → 6.4 million triangles** |
| Lighter trees | a middle level from 75 m | ~330 instead of ~1,400 triangles a tree; looks the same from there on, too coarse nearer |

| Vehicle, triangles | near | light | outline (35 mm) | block (180 mm) |
| --- | --- | --- | --- | --- |
| Tractor (three kinds) | 50,280 – 56,842 | 7,505 – 7,910 | 2,311 – 2,964 | 632 – 841 |
| Trailer (three kinds) | 27,766 – 35,202 | 2,674 – 3,728 | 1,040 – 1,172 | 239 – 268 |
| Van / bus | 57,656 / 23,762 | 9,708 / 2,532 | 2,396 / 1,363 | 1,007 / 541 |
| Work boat / crew boat / supply ship | 64,158 / 69,400 / 80,507 | 8,459 / 5,914 / 8,197 | – | – |

| | |
| --- | --- |
| ![](0911/img/trailer_doors.jpg) Trailer doors swung right round | ![](0911/img/ramps.jpg) Low loader, ramps down; behind it the tipper |
| ![](0911/img/boat_crane.jpg) Work boat with her crane at the quay | ![](0911/img/ship.jpg) Supply ship in a 2 m sea |
| ![](0911/img/wake.jpg) Crew boat turning, with her wake | ![](0911/img/humps.jpg) Humps to try the springs on |

**What the app would have to add for a game:** weight, height of the middle of weight and spring numbers per road vehicle – **I guessed them for this trial.** The boats have theirs already. The van has no doors that open yet.

**Simplified in the trial:** boats do not disturb the water beyond foam and wake, and the quay is only a wall to them; the tipper is empty; other traffic drove through you (changed in round 3); telehandlers and trains are not in it.

**Tasks to brief (his choice).** Prototypes for all three are on the branch.

| Task | What | Prototype | Suggested |
| --- | --- | --- | --- |
| A. Far levels for vehicles | the two levels above for every vehicle, picked by distance in the 3D view, renders and the 3D page. 0885a has a "distant" level already: start from it, add the block | `make_vehicles.py` | Opus · Medium |
| B. Lighter trees and bushes | a level between the full and the far shape; a better shape for near by stays its own question | `lighter_trees.py` | Opus · Medium |
| C. "For a game engine" at the 3D export | what is in the file: [GAME-EXPORT.md](0911/GAME-EXPORT.md) | `unpack.py`, `make_vehicles.py`, `make_boats.py` | Opus · Medium |

A and B can run side by side; C is best after A, as it writes A's levels.

### Round 3 (26 Dec 2026): his second run, wheels that fly, boats that go with the wave, a configurator

The owner, after round 2: *"The ships move, but not the same as the visual waves actually around the ship. There are some visual bugs for the vehicles. and when driving with a car/truck when going
down into a bump the wheels follows them directly on the ground when in real life they would have flown over the ground."* And: *"Could we also get a vehicle configurator and randomizer? for this test."*

**His PC with round 2's zip (RTX 3090, 1920 x 1080; pictures per second, in brackets the slowest 1 in 100 in ms).** Loading about 1 second a map.

| Map | View | 20 | 160 | 640 vehicles | 640, all in full (as in round 1) |
| --- | --- | --- | --- | --- | --- |
| Village | street | 611 (2.5) | 538 (2.7) | 324 (4.4) | 185 (6.2) |
| | air | 566 (2.7) | 519 (2.7) | 344 (3.7) | 181 (6.1) |
| Town | street | 662 (2.2) | 614 (2.5) | 354 (3.9) | 192 (6.2) |
| | air | 721 (2.1) | 640 (2.3) | 379 (3.7) | 198 (6.2) |
| Countryside | street | 529 (2.8) | 513 (2.9) | 355 (4.0) | 182 (6.6) |
| | air | 573 (2.7) | 540 (2.7) | 393 (3.2) | 186 (6.4) |
| Sea, four kinds | beside a boat / air | 249 – 323 / 250 – 254 (4.0 – 4.9) | | | |

**Far levels nearly double the speed with 640 vehicles** (185 → 324). At sea the card itself needs 2.0 – 3.4 ms of the ~4 ms a picture takes.

**What was wrong, and what it does now** (all measured on the web machine, no graphics card)

| He saw | Cause | Now |
| --- | --- | --- |
| Boats not with the waves | **my fault: they rolled the wrong way round.** My checks of round 2 looked at the numbers inside, not at the boat as she is drawn, so they stayed green | checked as drawn, at bow, stern and both sides, against the water there (1 = exactly with the wave): up and down 0.97 – 1.00, bow to stern 0.72 – 0.98, side to side 0.5 – 0.9 for the two smaller boats in waves of 2 m and more, 0.2 once (work boat under way, Atlantic). The 80 m ship lies across several waves and goes less with each, as a long ship does |
| Wheels stuck to the road | wheels had no weight of their own and were simply put on the ground | each wheel has weight, a tyre that only pushes, and a spring with stops. In the air everything falls at 9.81 m/s². Over a 30 cm crest at 80 km/h: van 0.48 s and bus 0.90 s with all wheels in the air, truck and trailer wheels up to 0.67 m up; at 20 km/h no wheel leaves the road by more than 6 cm |
| Visual faults | seen in pictures of every vehicle from close by: rims one could look through, torn shapes far away, axles leaning the wrong way, the low loader's rear wheels steering with the truck, wheels 3 cm over or in the ground, the camera inside houses; I cannot know whether these are the ones he meant | repaired |
| Traffic | it knew nothing of others | brakes, gives way, turns off at crossings. 90 s in the town with 160 vehicles: no jumps, none turning on the spot; at crossings a nose still cuts into another now and then (town 1.6 % of the looks, country 0.3 %, village with 20 vehicles 2 of 900) |

**A find for the app:** the rim of the light truck wheel faces **inwards**. Blender draws both sides of a face, so nobody sees it there; a game or a 3D page that draws only the front looks through the rim. Belongs in task A or C.

**Another one, in the vehicle work not yet on `main`** (branch `claude/blissful-sagan-1mh2iq`, 4b03fad6a): the old bonneted truck with the headlamps "Four square blocks" (`lamp_blocks`) stops with an error (`parts.py` line 92, "'NoneType' object has no attribute 'lamp'"). Left out of the configurator.

**Configurator and randomizer.** Key **B** beside a truck: design, cab, bumper, grille, headlamps, visor, mirrors, axles, body, rims, mudguards, light bar, bull bar, stack, two colours; the same for the trailer.
**N**: a random truck. **M**: twelve random kinds for the traffic. What does not go together gives way, and the panel says so.

- The parts and the rules are the **app's own**: the exporter asks the app for thousands of variants and keeps every part with the choices it depends on. 6 trucks and 10 trailers, from 192 combinations (container trailer) to 12 million (town truck).
- **Proof:** per design 100 vehicles with choices drawn at random, compared part for part with what the app makes: **100 of 100 the same for all 16**.
- In the game a random vehicle is built in 24 ms, the slowest 86 (web machine); the parts are 179 MB, about 34 in the zip.
- Not in it: van, bus, forklifts, boats; and the app's own weight limit, so a combination it would call too heavy can appear (in one proof of the electric truck: 3 of 103).

| | |
| --- | --- |
| ![](0911/img/panel.jpg) The panel (key B) | ![](0911/img/random.jpg) Nine random trucks |
| ![](0911/img/jump.jpg) Over the crest at 80 km/h | ![](0911/img/with_the_wave.jpg) Balls put where the water is calculated: drawn waves, balls and boat agree |

**Still guessed:** weights, springs and tyres of the road vehicles. The boats' rolling is held back more than in the app, so that they go with the wave; they swing out in 4.7 / 3.0 / 7.3 s instead of 4.1 / 2.6 / 6.5 s.

### 1. What goes across

"As it is" = the app's shapes and numbers, no rework by hand. "Baked" = worked out once, then fixed. "Again" = the game needs its own.

| Thing | How | Tried? |
| --- | --- | --- |
| Trucks, trailers, forklift: shapes in levels | as it is, levels "near" and "light"; a much lighter far level **again** | tried |
| Other machines, vans, trains | same route expected (same kit of parts) | not tried |
| Boats and ships | shape the same route; floating worked out in the engine from the app's hull numbers | tried (round 2) |
| Joints (turn, slide), forks that lift a load | as it is, from the machine file; the engine's physics carries the pallet | tried |
| Cylinders | as it is with an "aims at" line; the rod must be drawn long enough to stay inside its barrel | tried |
| Chains, mast hoses, crane rope | straight pieces: stretched between two points | tried |
| Hanging hoses and cables | the still shape goes across; moving **again** (engine's rope) or a table per position | read in, still only; moving not tried |
| Crawler tracks, digging chains | links repeated along the loop from one number, worked out in the engine | not tried |
| Steering, rolling wheels, trailer | as it is: axle places, wheel sizes, coupling point; about 40 lines work out the driving | tried |
| Suspension, tyre grip, weight transfer | **again**, with the engine's vehicle physics | springs tried (rounds 2 and 3, wheels leave the road); tyre grip not |
| Ready moves and films | baked as a clip in the .glb, plays at once | tried (5 s crane film) |
| Paint colour, a scheme, a colour per copy | as it is: all plain looks in one tiny picture; 640 trucks each their own colour in one draw | tried |
| Glass | as it is, see-through | tried |
| Lamps | shape as it is; switching and light beams **again** (few real lights) | not tried |
| Wear, dirt, brushed metal, text on parts | baked into pictures | the hall's and crane's looks tried (the app's own web export); wear on vehicles not tried |
| People | shape as it is; walking needs a skeleton the engine moves, **again** | not tried (the trial's walker has no body) |
| Workshops with doors and overhead crane | as it is through the web export; the rolling curtain **again** (a few lines) | tried |
| Generated houses | as it is, outside only, plain colours | tried (301 and 1,150) |
| Terrain | as it is: one picture of heights + the painted grounds; the blending **again** (one shader) | tried |
| Roads, kerbs, crossings, roundabouts | as it is as meshes in blocks of 128 m; painted lines are in the app's material and stay behind | tried |
| Water | surface as it is; waves and reflections **again** | flat surface tried |
| Trees and bushes | places as it is; the shapes near by **again** (ours are 30,000 – 150,000 triangles each, the far one ~1,400) | tried with the far shapes |
| A real place from the map | same route as the invented maps, plus the duties of section 7 | not tried, on purpose |
| Sea | the app's wave rows worked out in the engine | tried (round 2) |
| Live ground, carried material, water jets | **again**; or a baked clip of it | not tried |
| Weather and sun | sun direction as a number; sky, clouds, rain **again** | plain sky and sun tried |

### 2. Joints the player works

- **Small solver, not tables.** The machine file (0679) holds functions and joints. This study adds two kinds of rows: `aims` (a cylinder's barrel looks at the eye, its rod
  sits on it) and `links` (a chain, rope or straight hose between two points). Everything is worked out anew for each picture; no clip, no table.
- **Tables** are better only for what the app solves with much more work: closed linkages, hanging hoses, cables over wheels. One table per function, 20 – 50 steps. Not tried.
- **Checked by letting the program play** (forklift and pallet, 120 steps/s): forks go in without touching the pallet; lifted 1.2 m, mast 5° back, driven back 6.4 m through a
  bend: the pallet is still on the forks. A shut door stops the forklift, the open one lets it in. The same on foot.
- **Wheels:** the trial sets the vehicle on the ground under its wheels – steady, simple, no bouncing. A real game wants the engine's springs and tyres: the app would add weight, centre of gravity, spring travel.
- **Trailer:** its axles only roll, the coupling pulls it. King pin within 0.03 mm of the coupling; backing up folds it as in reality.

### 3. Speed

| | Triangles | Surfaces (≈ draw calls) | File |
| --- | --- | --- | --- |
| Forklift near / light | 56,792 / 5,764 | 11 / 11 (with one per look: 66 / 37) | 2.6 / 0.3 MB |
| Truck near / light | 46,824 / 4,943 | 11 / 10 | 1.7 / 0.24 MB |
| Trailer near / light | 34,202 / 3,584 | 10 / 10 | 1.4 / 0.22 MB |
| Truck + trailer for traffic, one mesh | 8,527 | 2, for all trucks together | 0.44 MB |
| Hall with crane and doors | 34,255 | 131 | 3.4 MB |

- Whole pictures of the village, shadows counted: **360 – 1,000 draw calls and 1.4 – 2.8 million triangles.** My expectation, not a measurement: comfortable for an RTX 3090.
- **Traffic:** 160 trucks 8 million, 640 trucks 28 million triangles; draw calls hardly rise. Wanted: ~500 triangles from about 80 m, ~50 from about 300 m.
- **Which of our levels fit:** "close" only for a showroom (forklift 198,568 triangles); "near" for the machine you drive; "light" for others within ~80 m; the levels beyond were not tried.
- **Bushes** cost more than all houses and roads together until their full shape stopped at 70 m.
- **Looks, how sharp at 2 m:** worked out, not tried: a screen 2,560 wide shows about 800 points per metre at 2 m. One picture for a whole truck would need 8,000 x 8,000 or more. So: colours in one tiny
  picture (sharp everywhere), a small repeating picture for structure, and one 2,000 x 2,000 picture for dirt, where blur does not matter.
- **Bodies to bump into:** a few boxes per machine; houses and hall used their own triangles, which worked. Boxes for walls would be lighter.

### 4. Maps

| Invented map | Ground | In it | App makes it | Files (zipped) | Loaded |
| --- | --- | --- | --- | --- | --- |
| Village, 0.6 km² | 0.59 M points | 301 houses, 3.7 km road, 6,590 plants | 3 – 10 s | 10.7 MB (4.1) | 1.7 s (with hall and machines) |
| Town, 1 km² | 1.05 M | 1,150 houses, 15 km road, 5,518 plants | 8 – 13 s | 36 MB (11) | 1.9 s |
| Countryside, 4 km² | 4.2 M | 128 houses, 9 km road, 20,393 plants | 97 – 132 s | 18 MB (3.4) | 3.6 s |

- **What weighs is roads, not area:** 15 km of town road is 23 MB, all heights of 4 km² 8 MB. Roads drawn lighter far away would help most.
- Terrain: tiles of 64 m in four levels, drawn from the height picture. Collision: the same heights. Driving on it works by itself.
- **How big stays quick:** up to 4 km² loads in one go. Bigger needs loading in squares while one drives (not tried).
- Writing the town took 147 – 180 s in my script; the app itself needed 13 s of it. A real export would have to be written faster.

### 5. Buildings

- **Hall:** inside and outside are there, one walks and drives in; 5 doors and crane joints came with their limits from the app.
- **Houses of a map** are closed shells: walls and roofs, no rooms. Fine as background. Rooms would come from the workshop tab, building by building.
- **Far levels:** the hall has a simple form in the app (1,303 triangles against 7,047 for the full building without crane); switching between them was not tried.

### 6. One export or one per engine

**One: glTF + the machine file + a map folder** (heights, paint, plant places as plain files). Per engine only a thin reader.

| | Godot 4.8 | Unity (glTFast) | Unreal 5.9 |
| --- | --- | --- | --- |
| Shapes, colours, clips | reads them, also in a finished game (tried) | says it reads them, also in a finished game; clips with limits | an importer exists; what it takes was **not found at the source** |
| Packed points of our web file | **refuses the file** (tried) | reads them | not found for import |
| Our WebP pictures | reads them (tried) | not ticked in its list: save as PNG or JPG | not found |
| Joints from the machine file | own reader, ~100 lines (tried) | own reader | own reader |
| Map folder | own reader (tried) | own terrain tool can take heights | own landscape tool can take heights |

Sources, 26 Dec 2026: Godot's own code for 4.8 ([list of what it accepts](https://raw.githubusercontent.com/godotengine/godot/4.8-stable/modules/gltf/gltf_document.cpp)), Unity's
[feature list](https://github.com/Unity-Technologies/com.unity.cloud.gltfast/blob/main/Packages/com.unity.cloud.gltfast/Documentation~/features.md), Epic's
[glTF page](https://dev.epicgames.com/documentation/unreal-engine/gltf-file-format-support-in-unreal-engine) (describes only writing). The terrain tools of Unity and Unreal are from general knowledge, not looked up.

### 7. What may be used where (no legal advice; "excerpt" = only a search result was readable, not the page)

| What | In a game one hands out | Source |
| --- | --- | --- |
| The app's own machines, halls, invented maps, ground pictures | Fresing's own to decide. In the public repository they stand under the app's GPL, so Fresing would say under which terms they go into a game. The ground pictures are made from numbers, nobody's photo | `THIRD-PARTY-NOTICES.md` 2.3 |
| What a user makes with the app | normally the user's own: a GPL program's licence does not cover its output, unless the output holds copied parts of the program. General knowledge: GNU's page could not be read today | – |
| **Code of the app** | **not in a game that is not under the GPL.** The trial holds none; its readers were written new | `LICENSE` |
| Poly Haven looks and skies | yes, also as a file (CC0) | [licence](https://polyhaven.com/license), read 26 Dec 2026 |
| ambientCG looks | yes: "You can include the raw files in your project, for example a video game" (CC0) | [licence](https://docs.ambientcg.com/license/), read 26 Dec 2026 |
| BlenderKit, royalty-free items | in a game yes, but not easy to take out again: an open .glb beside the game is risky | [FAQ](https://www.blenderkit.com/docs/licenses/licensing-faq/), excerpt 26 Dec 2026 |
| Thor arm, brick press (landing page only) | CC BY-SA: Epic names that licence among those not to combine with Unreal. Leave them out | `THIRD-PARTY-NOTICES.md` 3; [Epic](https://www.unrealengine.com/eula/unreal), excerpt |
| Models from customers or suppliers | only with their permission | – |
| **OpenStreetMap place** | name it where a player sees it ("© OpenStreetMap contributors", ODbL, with the link); offer the map data the place was made from, or the way it was made, free of charge; no copy protection on that data without an open copy beside it. Whether a game map is a "finished work" or still "data" is not settled at a source I could read | [ODbL 1.0, 4.3 – 4.7](https://raw.githubusercontent.com/spdx/license-list-data/main/text/ODbL-1.0.txt), read; [attribution](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines), excerpt, 26 Dec 2026 |
| Heights 30 m (Copernicus) | free, also commercially, with its credit and disclaimer lines | `core/place_store.py`; source not readable today |
| Land cover (ESA WorldCover) | yes with credit (CC BY 4.0) | the same |
| Dutch heights (AHN) | yes (CC0) | [data.overheid.nl](https://data.overheid.nl/dataset/47567-actueel-hoogtebestand-nederland--ahn--dtm), excerpt 26 Dec 2026 |
| Dutch sea bed | yes (CC0) | `tasks/0873/COAST-NL.md` |
| Plant regions | yes with credit (CC BY 4.0) | `THIRD-PARTY-NOTICES.md` |

**Engines.** **Godot:** free, its licence text goes along (MIT; read in 0679). **Unity:** the free version up to 200,000 dollars of revenue and funds in 12 months ([page](https://unity.com/products/pricing-updates), excerpt).
**Unreal:** free to start; the first 1 million dollars per game stays free on condition of a notice to Epic, 5 % above it (0679 and [change log](https://www.unrealengine.com/eula-change-log/unreal), excerpts); not to be combined with
GPL code (excerpt). Whoever decides on Unreal opens that page himself: it refuses automated reading.

### What it would take

| Order | Task | Size | Also good for |
| --- | --- | --- | --- |
| 1 | Machine file built into the app (0679's), with `aims` and `links` | M | simulator, 3D page |
| 2 | "For a game engine" as a choice at the 3D export: ordinary points, colours in one picture, one name per part | S | **3D page: fewer pieces, faster** |
| 3 | Far levels of vehicles (~500 and ~50 triangles) | M | **renders with much traffic, the 3D view, the 3D page** |
| 4 | Trees and bushes for near by, 2,000 – 5,000 triangles | M | **3D view, 3D page** |
| 5 | Map folder: heights, paint, plants, roads lighter far away | M | 3D page of a place |
| 6 | Reader for Godot, tidied up from the trial | M | live view (0793), operator loop (0680) |
| 7 | Readers for Unity, Unreal | M each | only when someone asks |
| 8 | Vehicles on springs, walking people, moving hoses, water, weather | L each | the game itself, not the app |

3 and 4 are worth doing without any game.

### Choices for the owner

1. **Go on?** – **the owner, 26 Dec 2026: a.** a) only the parts that also help renders and the 3D page: rows 3, 4 and 2 · b) all of rows 1 – 6 · c) nothing. **Recommended: a.**
2. **Which engine first, if ever?** Godot · Unreal · Unity. **Recommended: Godot** – free, tried, and 0793 uses it.
3. **How do looks go across?** a) colours + a small repeating structure + one soft dirt picture · b) everything baked in one big picture. **Recommended: a**, sharp close by and small.
4. **Which maps may leave the house?** a) invented ones only · b) real places too, with OpenStreetMap's duties. **Recommended: a**, until a lawyer has looked at b.
5. **Run the trial on your PC?** – **done for rounds 1 and 2**; round 3's impression is his to give.

### The trial on your PC, round 3 (about ten minutes)

`Fresing game trial.zip` (112 MB) was sent in the chat of this task; this version was tried on Linux only. Steps stand in the chat, the keys on the screen.
**1 Play the village**: Tab to the truck, **B** panel, **N** random truck, **M** random traffic; the yellow humps and the long crest lie ahead of it · **2 Play at sea** · **3** and **4** measure; send back `result_village.txt` and `result_sea.txt`.

### About this task

- **Not tried, plainly:** Unreal, Unity, tyre grip, moving hoses, people that walk, trains, lamps, wear on vehicles, loading a map in squares.
- **For 0793:** Godot 4.8 read the WebP pictures inside our .glb here; the points' packing is what stopped the untouched file.
- Three helper agents only read web pages; most licence pages refused them, so I read the texts' copies on GitHub where there were any. No independent tester.
- Round 3: no helper agents, no independent tester; the wrong roll of round 2 is what such a tester would have found. Opus · Medium was right. The prototype took more than the third the brief allowed; the maps and the driving are why.
