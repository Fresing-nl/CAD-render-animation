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

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Starts from:** `main`
**Area:** new `core/park_slots.py`, `core/park_plan.py`, tests, **`tasks/0895/SLOTS-API.md` early on `main`** (`[skip ci]`: 0894c, 0884h, 0890b, 0893b write their places by it). Uses `drive_plan`, `drive_car`, `drive_fit`, `drive_trailer` (`tasks/0846/CORE-API.md`), changes none of them

1. **A slot is data:** place, heading, slope · length, width, height, weight it takes · may be entered forwards, backwards, both · its way in (a gate, ramp or lane) · **states**: a deck stands differently while loading and on the road · which slot must be free or filled first. The same form for a truck deck, a parking bay, a ship's deck, a workshop lift (0899).
2. **The way in, by itself:** from where the vehicle stands to the slot, forwards and backwards with as few changes as needed, within its smallest turning circle. The whole outline with mirrors keeps its distance from posts, walls, kerbs and vehicles already standing. **On ramps:** nose, tail and belly do not touch at the bends, from the vehicle's ground clearance; roof under the deck above. When there is no way: the sentence why, and what would help ("The nose touches at the ramp: a flatter ramp of 3.4 m would do").
3. **The order, by itself:** nobody is locked in or blocks another; decks that must move first are moved in between, as steps of their own. Unloading is the other way round, or only the ones asked for, with the least moving about.
4. **Which car where,** when only cars are chosen: longest, highest and heaviest first where they fit.
5. **Everything can be changed:** another order, another slot, two swapped, a point of the way dragged, forwards or backwards, speed, time between two cars. What the user set is **held**; the rest is worked out again round it, and it is said when that cannot be.
6. **Out:** ordinary pieces of drive for each vehicle, moves of decks and ramps with their times, in one list. Same input, same result.

**Prove it:** all of it in drawings from above and from the side, as pictures in the report: eight cars onto truck and trailer · 40 bays at 90°, 60° and along a kerb · a van backwards into a garage · a ship's deck with 200 cars in lanes. **Measure** each; aim 5 s, 20 s, 1 s, 60 s on the web machine; say what was reached.
**Independent tester (yes, a solver):** 2,000 random yards: no outline goes through anything (checked by its own code, not a's), every wheel within its steering, no order that blocks, each refusal a sentence, held choices held.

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

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note · **Area:** new `core/car_parks.py`, `blender/maker_car_park.py`, a row in the outdoor pieces of 0860g, tour, PC check, guide

1. **Car park:** outline drawn or by size · bays at 90°, 60°, 45°, along a kerb; for cars, vans, trucks, buses, wheelchairs, charging · lanes one or two ways, islands with trees, lamps, barriers, marks and arrows. Real bay sizes from the Dutch and German rules, links.
2. **Multi-storey:** two to six floors, ramps straight or round, columns between the bays, height bar, lamps.
3. **"Slots here…" on any surface:** the user picks a deck, floor or yard of his own model, says where one comes in, and the lanes are laid.
4. Every bay is a slot of a, so b fills it, by itself or one by one; standing cars at random from 0883l's and 0836e3's rows, near ones detailed, far ones simple.

**Pictures for his OK:** a yard with trucks, a car park half full, a multi-storey from inside.

# 0895d – Ships: car carrier and ferry

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for b, c and his OK on 0890b · **Area:** `core/ship_decks.py`, additions to b · brief to be sharpened by the lead then

Lanes on every deck, ramps between decks, decks that hoist, the quay's marshalling yard with rows of cars · hundreds of cars in groups with their drivers' van · the order deck by deck from the far end · lashing · trucks, trailers with a tug, buses, machines on low trailers · a ferry: in at one end, out at the other. The user's own ship model too, by c point 3. At most what the picture needs is detailed. **Clip for his OK:** the ramp seen from the quay, the deck from inside.
