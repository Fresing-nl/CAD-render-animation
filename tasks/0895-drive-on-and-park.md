# 0895 – Drive on and park: cars onto a truck, into a car park, onto a ship (0895a – d)

**Started by:** owner, 25 Dec 2026 · **Order:** **a** now · **b, c** on a's note · **d** after b, c and 0890b
**Not:** the decks and trucks themselves (0894c, 0884h) · driving by hand (0846) · reversing a trailer to a dock (0884b, c)

## What the owner said

> "For the car transporter there should be a very easy load mode: select a car and a position to load, and it drives into the different slots of the truck or trailer. The drive path generates by itself, and the order to drive in as well, both still adjustable. This should also work for different vehicles, for parking lots and for car carrier ships."

(Spelling put right by the lead.)

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **a** | The planner: slots, way in, order. No Blender | Opus · High | **now** | – |
| **b** | In the app: Load vehicles… in three clicks | Opus · High | a's note; 0847g, 0894c on `main` | **clip** |
| **c** | Car parks, garages, and slots on the user's own model | Opus · Medium | a's note | pictures |
| **d** | Ships: car carrier and ferry, deck by deck | Opus · High | b, c, 0890b | clip |

---

# 0895a – The planner: slots, way in, order

**Who:** worker · **Model:** Opus · effort High · **Status:** done (25 Dec) · **Starts from:** `main`
**Area:** new `core/park_slots.py`, `core/park_plan.py`, tests, **`tasks/0895/SLOTS-API.md` early on `main`** (`[skip ci]`: 0894c, 0884h, 0890b, 0893b write their places by it). Uses `drive_plan`, `drive_car`, `drive_fit`, `drive_trailer` (`tasks/0846/CORE-API.md`), changes none of them

1. **A slot is data:** place, heading, slope · length, width, height, weight it takes · may be entered forwards, backwards, both · its way in (a gate, ramp or lane) · **states**: a deck stands differently while loading and on the road · which slot must be free or filled first. The same form for a truck deck, a parking bay, a ship's deck, a workshop lift (0899).
2. **The way in, by itself:** from where the vehicle stands to the slot, forwards and backwards with as few changes as needed, within its smallest turning circle. The whole outline with mirrors keeps its distance from posts, walls, kerbs and vehicles already standing. **On ramps:** nose, tail and belly do not touch at the bends, from the vehicle's ground clearance; roof under the deck above. When there is no way: the sentence why, and what would help ("The nose touches at the ramp: a flatter ramp of 3.4 m would do").
3. **The order, by itself:** nobody is locked in or blocks another; decks that must move first are moved in between, as steps of their own. Unloading is the other way round, or only the ones asked for, with the least moving about.
4. **Which car where,** when only cars are chosen: longest, highest and heaviest first where they fit.
5. **Everything can be changed:** another order, another slot, two swapped, a point of the way dragged, forwards or backwards, speed, time between two cars. What the user set is **held**; the rest is worked out again round it, and it is said when that cannot be.
6. **Out:** ordinary pieces of drive for each vehicle, moves of decks and ramps with their times, in one list. Same input, same result.

**Prove it:** all of it in drawings from above and from the side, as pictures in the report: eight cars onto truck and trailer · 40 bays at 90°, 60° and along a kerb · a van backwards into a garage · a ship's deck with 200 cars in lanes. **Measure** each; aim 5 s, 20 s, 1 s, 60 s on the web machine; say what was reached.
**Independent tester (yes, a solver):** 2,000 random yards: no outline goes through anything (checked by its own code, not a's), every wheel within its steering, no order that blocks, each refusal a sentence, held choices held.

## Report 0895a

**Chat / date:** Claude Code on the web, 25 Dec 2026 · Opus · High

**What there is now** (three modules without Blender, nothing in the app yet – that is 0895b):
- `core/park_slots.py` – places as data: slot, lane, deck that stands differently, thing in the way, floor, vehicle. One form for a truck, a bay, a ship and a lift.
- `core/park_ways.py` – the way into a place: forwards or backwards, few changes, within the turning circle; body, mirrors and wheels apart; on ramps nose, tail, belly and roof.
- `core/park_plan.py` – who goes where, in what order, with deck moves in between, times, unloading (all, or only those asked for), what the user set held, a sentence for whoever cannot be parked.
- **For the tasks that write places:** `tasks/0895/SLOTS-API.md` (on `main`), with an example a test runs. `drive_plan`, `drive_car`, `drive_fit`, `drive_trailer` are unchanged.

**Measured** (web machine, 4 cores, one used; more when it was busy with other tests):

| Example | Aim | Reached |
| --- | --- | --- |
| Eight cars onto truck and trailer (4 moves of decks and ramps, film 235 s) | 5 s | **1.1 s** |
| 40 bays at 90°, 60° and along a kerb | 20 s | **4.6 – 6 s** (all backwards 6.5 – 8 s) |
| A van into a garage: as it finds best / backwards / through a point the user dragged | 1 s | **0.1 – 0.3 s** |
| A ship's deck, 200 cars in eight lanes over one ramp | 60 s | **18 – 28 s** |

![Truck and trailer](0895/truck.jpg)
![Car park](0895/park.jpg)
![Garage](0895/garage.jpg)
![Ship](0895/ship.jpg)

**Independent tester** (a subagent that did not write the planner; own code for what touches what, `tests/park_yards.py`): its first 690 yards had a fault in 245.
Found and put right, all by the session itself: lines as driven that bent tighter than the vehicle can turn (up to 2 m off, 18 real collisions) · a deck that
came down on a car standing wholly under it · with overlapping starts, one parked in the way of another that still drove · no way out beside a painted one-way lane · unloading refused
where the car had just driven in · places that must be empty for each other · a height bar over a painted lane · a result that changed with where the site lies · 38 kinds of
nonsense input that crashed or were taken. Later rounds found three more: a deck a few cm higher than its ramp, a held way in that did not choose the place,
another order when worked out again with nothing changed. **The finished planner: 2,000 of 2,000 yards without a fault** (7,078 vehicles, 4,306 parked, the others refused with a sentence, mostly too big for every place or all places taken; half of the yards within 0.2 s, 95 % within 7 s, the slowest 38 s). Its judge was changed in three places: it takes the decks as the plan before left them; two cars the yard itself put on
top of each other are no wrong refusal; nor is a car that cannot come back because the one asked for has driven onto its place.
The normal test run looks at 120 small yards (about 1 min on one core); `FRESING_PARK_YARDS=2000` at all of them.

**Tests:** `test_park_slots.py`, `test_park_ways.py`, `test_park_plan.py`, `test_park_yards.py`: 120, all green. GitHub: three runs – one lane run; a first full run (green after one job was run again: its machine hung while fetching the code); a second full run (green at once), because the last round of yards had found the fault "worked out again". No version.

**Open points:**
- Small, crammed yards where several cannot get anywhere are slow: up to about 40 s for eight vehicles (the slowest of 2,000). 0895b should use `Planner`, which works in steps and can be stopped.
- The line as driven keeps at least two thirds of the 0.15 m; less only where the place leaves less.
- One lane at a time over several floors; two that wait for each other half-way are not planned; trailers are 0884b, c.
- What looks usual for height, weight, clearance and mirrors of each class is our own choice (`park_slots.USUAL`), no make.
- 0895b: the notes and refusals are plain sentences, ready to show.

**Model and effort:** Opus · High was right: the search and the tester's faults needed it.

# 0895b – In the app: Load vehicles…

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for a's note; 0847g and 0894c on `main` · **Area:** new `blender/park.py`, `ops_park.py`, `ui_park.py`; `props.py` by additions; tour, PC check, guide

1. **Three clicks:** click the transporter (car park, deck) → **Load vehicles…** → its slots appear in the 3D view and in a small drawing from above and from the side. **Click a car** (one in the scene, or from the picker) **and click a slot.** Done: the way is drawn, the car knows its turn. **Fill** takes a number and a mix, by itself.
2. **Numbers on the cars show the order;** drag in a short list to change it. Drag a point of a way; right-click a slot: forwards / backwards, empty it, swap. Red with its sentence when something does not fit.
3. **Make the animation:** ordinary Drive steps, deck moves, brake lights, doors if wanted; wheels turn and steer, the body moves on its springs. **Unload** as well. Changed afterwards → only what depends on it is worked out again.
4. Or without animation: **Just put them there.**
5. Loaded cars ride along with the truck and are lashed (0884k's straps when there).
6. Works for the app's vehicles and for the user's own model with wheels set up (0847a). Nothing in Python while playing.

**Clip for his OK:** a car transporter loaded with three vehicles, deck moves in between, then driving off; and the clicks to get there as pictures.

# 0895c – Car parks, garages, slots on the user's own model

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (25 Dec), waits for the train · **Area:** new `core/car_parks.py`, `blender/maker_car_park.py`, a row in the outdoor pieces of 0860g, tour, PC check, guide

1. **Car park:** outline drawn or by size · bays at 90°, 60°, 45°, along a kerb; for cars, vans, trucks, buses, wheelchairs, charging · lanes one or two ways, islands with trees, lamps, barriers, marks and arrows. Real bay sizes from the Dutch and German rules, links.
2. **Multi-storey:** two to six floors, ramps straight or round, columns between the bays, height bar, lamps.
3. **"Slots here…" on any surface:** the user picks a deck, floor or yard of his own model, says where one comes in, and the lanes are laid.
4. Every bay is a slot of a, so b fills it, by itself or one by one; standing cars at random from 0883l's and 0836e3's rows, near ones detailed, far ones simple.

**Pictures for his OK:** a yard with trucks, a car park half full, a multi-storey from inside.

## Report 0895c

**Chat / date:** Claude Code on the web, 25 Dec 2026 · Opus · Medium

**What there is now** – Fresing > Surroundings maker…, Outdoor, new step **9 Car parks** (also without a terrain):
- **Add car park ▾** Car park, Lorry yard, Multi-storey; **Draw…** an outline; size, place, turn, bays 90° / 60° / 45° / along, for cars, vans, lorries, buses, Filled 0 – 100 %, Shuffle; with More wheelchair and charging bays, trees, lamps, barriers, arrows, asphalt or concrete, Move the way in. Square bays have lanes both ways, slanted ones one way.
- **Multi-storey:** 2 – 6 floors, 1 – 4 lanes side by side, straight or round ramps, columns, height bar 2.1 m, lamps that give light.
- **Slots here…:** click a flat surface of the model, then where one comes in. Bays go round what stands there, ride along with the part, and lie on the new part after a model update (part gone: they stay, and it is said).
- Every bay is a slot of 0895a: `maker_car_park.site(scene, id)`; hand-over note `tasks/0895/CARPARK-API.md`.

**Pictures for your OK:** `tasks/0895/c_car_park.jpg` (half full), `c_lorries.jpg`, `c_multi_storey.jpg` (inside).

**Tested:** 75 checks without Blender (bays on nothing else, the planner drives cars into far bays, up straight and round ramps to the roof, a lorry into its bay; 40 random outlines give a car park or a sentence), 10 in Blender (moved machine, model update, save and reopen, terrain given back), 13 in the real app (`tools/ui_test_maker_car_park.py`) with clicks and Ctrl+Z / redo; tour set "car_parks", PC check `scene.car_parks`.
**Measured** (4-core web machine, no graphics card): the example (deck, 77-bay car park, 215-bay multi-storey) made in 5.4 s, most of it the first time the tree shapes are grown; one alone 1.1 – 1.2 s without that.

**To know – not as the brief says, or open:**
1. **The vehicles are simple stand-ins of no make.** 0883l's and 0836e3's designs are not on `main`. They plug in at two named places (hand-over note). Near ones have ~1,500 faces, far ones ~500.
2. **The bay sizes were read only in a search engine's summaries;** the pages did not open from the test machine. Links and what is not certain are at the top of `core/car_parks.py`. CROW's tables and NEN 2443 are not free and were not read. No rule was found for van, lorry and bus bays: those sizes are the app's own choice. The guide says it is for a picture, not a design.
3. **Slots here… takes the flat piece of one part.** A deck of several plates is several surfaces. Bays are not hidden together with their part.
4. Vehicles and trees do not go along to the web 3D page (Export says so); the ground, lines and building do.
5. **Changed in 0895a's `core/park_plan.py`:** leaving the painted lanes over open ground costs more. Before, far bays of a large car park were refused or reached across islands. 0895a's own tests pass.
6. 0895b takes over the driving: `take(scene, id, [bays])` keeps bays free for driven vehicles.

**Runs:** four full runs. The first (51853012162) was red on two mistakes of mine – the tour title longer than 32 letters, the guide text in a file of its own under a level-4 heading –, and one Windows piece hung in GitHub's own fetch. The second (51859147649) is green: 182 jobs, 19.4 min. **26 Dec:** the train sent the branch back while `main` had lost files for a minute (0914); `main` merged, the lists written again (`--settle`), nothing else changed; third full run 51945069997: red on two things that are not the car parks – a sentence of `CLAUDE.md` wrapped differently on `main`, which `tests/test_merge_train.py` compared with its line breaks (it now compares the words), and piece 23 past its 15 minutes on a slow machine. The fourth, 51948423586, is green: 171 jobs; one piece hung in GitHub's own fetch and was run again alone.
**Model and effort:** right for this task. No subagent; the independent check is the second AI's after the merge.

# 0895d – Ships: car carrier and ferry

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for b, c and his OK on 0890b · **Area:** `core/ship_decks.py`, additions to b · brief to be sharpened by the lead then

Lanes on every deck, ramps between decks, decks that hoist, the quay's marshalling yard with rows of cars · hundreds of cars in groups with their drivers' van · the order deck by deck from the far end · lashing · trucks, trailers with a tug, buses, machines on low trailers · a ferry: in at one end, out at the other. The user's own ship model too, by c point 3. At most what the picture needs is detailed. **Clip for his OK:** the ramp seen from the quay, the deck from inside.
