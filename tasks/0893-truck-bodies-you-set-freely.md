# 0893 – Truck bodies you set freely, and more of them (0893a – c)

**Started by:** owner, 25 Dec 2026, his answer to the pages of 0883g (closed) and 0883h (open, tipping) · **Goes on from:** 0883g, 0883h, which land as they are
**Order:** **a** when 0883g is green · **b** on a's note `tasks/0893/PLACES-API.md` · **c** on a's note, when 0883h is green
**Not:** special bodies (0894) · trailers' bodies (0884e, f; they take over a's way) · cranes (0897) · the page itself (0883m)

## What the owner said

> "Closed truck bodies: now we have curtain side. I also want curtain top. And a closed box for car transport and for a race team. And I want all the different options shown on the pick page. And some of them have side doors: I want to be able to edit the position and number of those easily when configuring the vehicle, and possibly other settings like this if the user wants to."
>
> "Open and tipping: same with adjustments and settings, if there are any that make sense. For the timber with stakes the user should be able to select log type, size and length (but have there be a standard one). I want all the different ones that show here, and also look if there are more to possibly add."

(Spelling put right by the lead.) Read as: all 6 closed and all 11 open bodies stay; nothing is turned down; more kinds, more settings.

## Rules for every part

1. "Rules for every part" of 0883, and the depth rule and levels of 0885 (body ≤ 80,000 / 9,000 / 900 triangles).
2. **Easy first:** a new body looks right with nothing set. Every setting has a standard; the rare ones stand under "More".
3. **Every option is on the page** (owner): beside the large pictures a sheet "All options" with a small picture of each option of each choice, named as in the app. An option that looks no different is said in words.
4. Saved trucks: every `id` and every old choice (`side_door`, `side_doors`, `logs` …) is still read and gives the same truck.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **a** | Doors and other things set where you want them | Opus · High | 0883g's `[full run]` green | pictures |
| **b** | Closed: roof that opens, car box, race team, more kinds | Opus · Medium | a's note | pictures |
| **c** | Open and tipping: timber by kind and size, settings, more kinds | Opus · Medium | a's note, 0883h green | pictures |

---

# 0893a – Doors and other things set where you want them

**Who:** worker · **Model:** Opus · effort High · **Status:** done, on the merge train
**Starts from:** `claude/wonderful-davinci-0nd340` (0883g) · **Area:** new `core/vehicles/body_places.py`; additions to `truck_frame.py`, `truck_space.py`; `bodies/_closed.py`, `box.py`, `reefer.py`, `furniture.py`; tests; `tasks/0893/PLACES-API.md` (**early on `main`, `[skip ci]`**)

Today a side door is "none, left, right, both", at one fixed place.
1. **A wall takes things, each with its own numbers:** what (hinged door, double door, sliding door, roller shutter, hatch, flap that swings up, window, vent, lamp, step, ladder, awning) · which wall (left, right, rear, front, roof) · **place from the front, width, height, height above the floor** · hinge side · open 0 – 100 %. As many as fit.
   First see whether `spec.Several` with choices per item carries this (it holds `["door", {"at": 2.4, "wide": 0.9}]` already); a new sort only if it does not. A page draws it without knowing trucks.
2. **What one can ask and do:** the free stretches of a wall · add at the first good place · move (to the nearest place that is free) · take out · spread evenly · the same on the other side. Posts, ribs, rails, marker lamps and tape make way by themselves; tail lift, cooling unit, wheel arches and side guard are respected; a door above a wheel or tank gets its folding step where there is room. What cannot be is refused with a sentence.
3. **For the page (0883m):** each thing gives its outline in a flat side view, so it is dragged there with the mouse, and a `+` on an empty stretch. The core of that (hit, drag, snap at 5 cm) is here with its tests, the drawing is m's.
4. **A table "body · what can be set"** for all 17 bodies in the note, with the standard of each setting. Fill in the closed three here. Think of: number and place of posts, lashing rails and points, height of the kick plate, inside lamps, partition, second floor, rear frame, roof (closed, light-letting, hatch).
5. Three bodies with it: box, refrigerated, furniture.

**Independent tester (yes, saved projects are touched):** 5,000 random walls: nothing in one another or outside the wall, each refusal a sentence, older texts give the same body.
**Pictures for his OK:** one box with one, two and four side doors at different places; a sliding door; windows and a hatch; the same truck left and right; "All options".

## Report 0893a (25 Dec 2026)

**There now.** A box, refrigerated and furniture body takes up to 16 things in its walls and roof: 12 sorts, each with its own wall, place, width, height, height above the floor, hinge side and 0 – 100 % open.
`spec.Several` with choices per thing carries it (`body_places`); no new sort of choice. What is not said is worked out. The quick choices of before (`body_side_door` …) still work and give the same truck.
- **Ask and do** (`body_places.Board`, `V.board(sp)`): free stretches, add, move, resize, take out, spread evenly, the same on the other side, one whole side as the other. For the page: outline, marks, "+" places, hit, drag on 5 cm.
- **Makes way:** posts, ribs, rails, rivets, scuff plates, tape, the sticker. **Kept free:** corner posts, cab, cooling unit, a tail lift that stands against the rear, wheels. Steps come by themselves: two treads, one above a tank or side guard, none above a wheel.
- **Changed later** (shorter body, tail lift …): a thing in the way moves to the nearest free place, else it goes, each with a sentence.
- **Also:** closed rear wall, number of posts, rear frame in three metals, a roof that lets light in, lashing rails and points, kick plate, lamps inside (they go on with the cab light), partition (closed, with a door), second floor (half, whole).
- **Note:** `tasks/0893/PLACES-API.md`, on `main` since 25 Dec, with the table of all 17 bodies. Sizes: `tasks/0893/REF-places.md` (read through search extracts; door, step and inside sizes are estimates).
- **The page for his OK:** `tasks/0893_page/a/index.html`, 11 points, 91 pictures, every option of the three bodies. **His OK on all options, 28 Dec**; more detail is 0893d. (The pictures were made before 0915: with the first cabs and without the tape's corners.)
- **Buttons after all:** the vehicle window (0836g) landed first and draws `body_places` by itself: choose a truck, open Body, **Add…** beside **Doors and windows**. Each setting of a door has a row of its own.

**A fault of 0883g put right:** the side doors turned **inwards** through the wall when open. They swing out now; only trucks with an open side door look different.

**Tested and measured** (4-core web machine).
- `tests/test_body_places.py` (42) and the independent `tests/test_body_places_break.py` (116).
- 168 bodies of the old quick choices, as numbers from 0883g's code: all the same (`tests/data/truck_bodies_quick.json`).
- Triangles with 16 things: within 80,000 / 9,000 / 900. Working out a wall takes about 0.2 ms, one mouse step 0.14 ms, a change of the truck 1.6 ms.

**Independent tester** (one subagent, did not write the code). 5,000 random walls held. It found 13 faults; all are fixed. The worst: two things in the way for the same reason, or "side doors open" with no door, reset the whole truck; many things at medium distance had their openings closed by the thinning; open leaves stood in one another; a quick choice took hand-set things away without a word.

**Left open.**
- Setting things with the mouse on a drawing of the wall (outline, drag, spread, the same on the other side): 0883m. In the window now: add, change, take out.
- No tour stop and PC-check line of its own: the function list points at those of the vehicle window, which show no door. For 0883m or 0893d.
- A truck looks different from 0883g in one more way: when a body is thinned, its wall sheets are left whole and other parts get lighter.
- A second floor runs past a side door; a hatch can sit over a refrigerated body's evaporator. Both are allowed.
- Changing the wheelbase can still turn a closed body into a tractor; what was set goes with it, now with a sentence.

**Landing on 28 Dec** (merge of `main` 0.2.705, after 0915, 0883k, 0836g).
- The reflecting tape has corners on `main` now: they make way for a door or window in the side; on a closed rear wall the tape is cut round what stands there (new test).
- The bodies of the quick choices are compared with `main`'s now (`tests/data/truck_bodies_quick.json`): all 168 the same. "milk" lies in `looks/light_roof.py`.
- Found by trying the vehicle window: after **Add… > Awning** every further change was refused, and "how far open" was lost. Mended, with a test through the page.

**Runs:** `[full run]` 51845425663 on 25 Dec, green (one piece run again: its machine hung while fetching the code); on 28 Dec after the merge of `main` 52382549157, red in one piece: far off, the cloth of an awning that is out was left out as too thin (`test_truck_frame` found the empty part). Mended, with a test that opens every sort at every distance; a second `[full run]` 52386201259, green (one piece run again: its machine hung while fetching the code).

**Queued with `--as-merged`:** `--queue` said that the merge of `main` (a66007f93) lost the file lists of 18 saved keys in `tests/data/compat/fields.json`. Nothing is lost: git's merge of
that file hung for over 4 minutes (two merge bases), so `main`'s file was taken whole. Checked: it is `main`'s file to the letter, and the branch had no key, setting or file name there that
`main` lacks. This task stores no new field. (Seen beside it, on `main` too: `fr_vehicle_part` still names `ground_drag.py`, which no longer uses it; the next `--record` takes it out.)

**Model and effort:** Opus · High, right: the giving way and the shapes in five walls needed it.

# 0893b – Closed bodies: the roof that opens, the car box, the race team, more kinds

**Who:** worker · **Model:** Opus · effort Medium · **Status:** can start (30 Dec), from 0893d's finished branch: `tasks/answers/2026-12-30.md`
**Area:** `bodies/curtain.py`, `beverage.py`, `livestock.py`, new files in `bodies/`, sizes in `tasks/0893/REF-closed-more.md` (links; opened / from a search / estimate)

1. **Curtain on top:** roof fixed · **tarpaulin roof that slides together** to the front, the rear or both · roof that lifts for loading · the **whole cover (sides and roof on hoops) that slides together** over a flat bed. Bows, side rails, rollers, tensioners, folds of the cloth that bunch up; open 0 – 100 %. Together with straps, smooth and drop-side curtains.
2. **Closed car box:** for 1, 2 or 3 cars, also on two decks inside; ramp that is the rear wall, or a full-width lift; winch, wheel tracks, straps, wheel nets, lamps, side door with steps, escape hatch for the driver. Its places for cars are slots by `tasks/0895/SLOTS-API.md` when that note is there.
3. **Race team:** a rigid truck here (the semi-trailer: 0884e). Cars above, workshop below · cupboards, tool walls, tyre rack, bench, compressed air, lamps · tail lift for a whole car · **awning** at the side with its posts and floor · side that slides out · office with windows and a door · generator, flags, roof rail. Closed for the road, half open, fully set up. No real team's look.
4. **More kinds, first looked up, then made in this order until the session's length says stop** (the rest named for a follow-up): horse box with a cabin · market and food truck with its serving flap · show and stage truck whose side opens as roof and floor · mobile office, clinic, library · parcel body one walks through · money transport · airport catering that lifts its box · roll cages · a cooled one with two rooms.
5. Things of a's kind on every one of them.

**Page for his OK** with rule 3.

## Report 0893b (30 Dec 2026)

**What changed.** Nine new closed bodies and more settings for four that were there. Every part of the brief's list is made; nothing had to be left for a follow-up kind.
- **Curtain:** roof that slides together (front, rear, both), lifts 0.50 m, or a whole cover that slides away; posts and where they slide, side boards 0 – 4, each opening 0 – 100 %.
- **Beverage:** 2 – 6 bays and their widths, each open 0 – 100 %, middle wall yes / no. **Livestock:** decks, gates, air slats per row, ramp length, closed front part. **Refrigerated:** two rooms, rails with hooks. **Roll cages** as a load.
- **New:** closed car box, race team, horse box, food truck / market stall, stage, mobile office / clinic / library, parcel body, money transport, airport catering. All take doors, windows and hatches (0893a).
- **Saved trucks:** 90 shapes of the old choices of curtain, beverage and livestock, compared part by part with the code before: the same in size and place, but for the livestock's gates (they have posts now) and its ramp springs (they were in the air). `box`, `reefer`, `furniture`: the 168 stored prints pass unchanged.
- Curtain, beverage and livestock are `version=3` (1006a gives them 2). The new bodies have `weight=0`: no random truck gets one yet.

**Two things said plainly.**
- A workshop of 2.05 m under cars of 1.40 m does not fit below 4 m on a rigid truck. On the road the cars' deck lies over a low workshop; set up, the empty deck goes up under the roof.
- The car planner cannot carry a car on a deck that moves. For it, the lift lies down as a ramp.

**Found on the pictures, not by the tests:**
- The wall was still whole behind the side that slides out (race team, mobile room).
- At normal distance the race team's tyres came out crumpled: that body asked for 12,800 of its 9,000 triangles and was thinned hard. It now asks for less itself.
- "Two cars" did nothing on the race team truck: two never fit behind the office on 9.6 m. The choice is gone; the semi-trailer (0884e) has the room.

The first two have a test now. After the third, every choice of the 14 bodies on the page was compared with its neighbours at close-up detail: no choice of a new body leaves the truck as it was.

**Tested** (4-core web machine). New `tests/test_closed_more.py` (83): every choice of 13 bodies, shut and open, at three levels: within 80,000 / 9,000 / 900 triangles, inside the size it says, no loose piece, or refused with a sentence; on a truck at least, usual and greatest length; the car box's slots in five versions and one car loaded by the planner. The nine truck and body test files together: 554 passed (four parts side by side, 5 – 6 min each).

**Sizes:** `tasks/0893/REF-closed-more.md`. None was read on the page itself: they come from search results or are estimates, and the list says which.

**Page for his OK:** `tasks/0893_page/b/index.html`, 14 points.

**Left open.**
- A window that slides (0893d's question).
- The new bodies are in no "What is it for?" list and come in no random truck: `truck_uses.py` was not touched.
- No independent tester has tried to break them.
- Horses, people and goods with a brand are left out on purpose.

**Runs:** one lane run so far, green (17.8 min). The `[full run]` comes after his OK.

**Model and effort:** Opus · Medium. Right for the bodies along the pattern; the car box's ramp and slots took several rounds.

## Report 0893b, round 2 (30 Dec 2026)

His words: "More realistic parts in the interiors of the storage and such." Done after `tasks/1024/e/REF.md`: first what cannot work, then its ten first rows, then its list.

**What could not work, mended:**
- **Catering:** the platform went through the cab at every lift below about 1.4 m. It now stands upright before the front wall and comes down only above the cab; the window says how far to lift.
- **Beverage:** the side swung through the roof and the load. It folds now.
- **Stage:** everything opened at once, through each other. New number "Set up so far": roof, floor, leaf.
- **Car lift** without guides, **ramps** steeper than 20 degrees and ending in the air, a **counter** too high for the guests, loads standing in the wall between two cold rooms and in the curtain's posts.

**Rows done of the reading:** the ten first ones (01 – 06, 17, 24, 29, 32) and 07, 09 – 11, 14 – 16, 18, 20 – 23, 25 – 28, 30, 33, 36 – 40, 42, 46, 48 – 52, 55 – 59, 61, 62, 66.
**Partly:** 12 (stairs yes, no lift for the clinic), 19, 31 (the rails stop at the wall between the rooms, no crossheads), 35 (grilles, no light lines), 45 (halters, no blankets), 47 (chocks and nets, no short rolled tail), 53, 60.
**Not done:** 08 (platform at the livestock's rear), 13 (posts showing inside plain boxes: that is 0893d's shell), 34 (fans), 41 (covers over the shutters' drums), 43 (gutter and waste tank), 44 (shoes of the stall walls), 54 (cables of the stage lamps), 63 – 65 (drains, stops on the meat rails), 67, 68 (joints in the floor, inspection lids).

**The checker (1023a) over the same 83 states of the 14 bodies:** 1,510 findings before, **0** after. A list of our own, pairs of shapes with a common solid deeper than 6 mm: 8,525 before, **0** after. The second pair of numbers is not measured quite alike: the list of joints that are let into each other on purpose (a buffer in its sill, a screw in its leg) grew while working.

**Saved trucks:** beverage, curtain and livestock are `version=4`, refrigerated `version=3`. Refrigerated bodies open at the rear have a strip curtain and an air guard now; `tests/data/truck_bodies_quick.json` was written again for those 24 of 168, the other 144 are the same. Roll cages in the plain box look different (they are new in this task, no saved truck has them).

**Tests:** new `tests/test_closed_works.py` (33): platform against the cab at eight lifts, the side at eleven positions, the stage's order and its legs, ramps, loads against posts and walls, the guests' height. All 554 truck tests and the 33 new ones pass (4-core web machine).
**New setting:** stage "Set up so far"; food truck "platform for the guests". **Bench of the race team truck** is at its limit of triangles (86,000 drawn, thinned to 80,000 by the app).

**Model and effort:** Opus · Medium. Enough, but this round was long: two context windows.

# 0893c – Open and tipping bodies: timber by kind and size, settings, more kinds

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note and 0883h's green run
**Starts from:** 0883h's branch `claude/sleepy-ritchie-w1pupp`, a merged in · **Area:** 0883h's files in `bodies/`, new `core/vehicles/bodies/_logs.py`, new files, `tasks/0893/REF-open-more.md`

1. **Timber:** wood (spruce, pine, birch, beech, oak, mixed; bark, colour and cut ends with rings of each) · length 2 – 7 m in half metres · thickness from – to · straight to crooked · number of stacks, how full · fresh, dry, snow on it · also peeled poles, sawn beams, boards in packs. **Standard: spruce, 5 m, 20 – 35 cm, full.** The pile is laid so that logs touch and lie within the stakes; no two ends alike. Same seed, same pile. 0884f and 0891e take the pile from here.
2. **Settings that make sense on the other ten,** from a's table, each with its standard: stakes (number, height, taken out), boards per side up or down one by one, front wall, lashing rings and rails, floor, cover, tailgate (hinged above, below, two doors, chute), kind and amount of load, container length 10 – 24 ft, kind and size of skip, ramps' length and width, legs.
3. **More kinds,** looked up first: bricks and blocks with a crane · plasterboard and panels · glass and stone slabs on an A-frame · steel coils in a well · gas bottles · scaffolding · straw and hay bales · trees and plants · portable toilets · side tipper · grain and wood-chip tipper with high sides · body that pushes its load out · hook-lift: flat, tank, workshop, crane and closed containers · concrete parts. Too rare: named, not made.
4. Loads that can be tipped give their shape and amount by `tasks/0898/MATERIAL-API.md` when that note is there; till then as today.

**Page for his OK** with rule 3; the timber with six piles beside each other.

# 0893d – The closed bodies in more detail

**Who:** worker · **Model:** Opus · effort High · **Status:** done, his OK on the pictures 29 Dec · **Started by:** owner, 28 Dec 2026, on 0893a's page: "I want all the options and want them to be made more detailed."
**Area:** `bodies/_closed.py`, `box.py`, `reefer.py`, `furniture.py`, the shapes of `body_places.py`'s things. **Not:** what can be set and its rules (0893a's, all of it stays), new kinds (0893b, c)

The way of 0883b, points 1 and 6 (`tasks/0883/CAB-WAY.md`) and `tasks/0894/BODY-WAY.md` when it is there: real ones first, a camera fitted to photos, ours beside it, ten largest differences, three rounds, the last by a subagent that did not build it.
1. **Every thing in a wall, close by:** door leaf with frame, rubber, hinges with pins, locking bars with cams and keepers, handle that folds, lock · sliding door with rail and rollers · roller shutter of real slats with its drum and strap · hatch and flap with gas springs · window with rubber
   and sliding part · vent with slats · lamp with its cable · step that folds, ladder with treads · awning with arms and cloth. Open and shut.
2. **The body:** panels with joints and rivets, corner posts and castings, rear frame with its lamps, buffers and drain, roof edge with gutter, underside with cross beams, mudguards, body mounts on the frame; cooling unit with grille, fans and pipes; tail lift with arms, cylinders and platform edge.
3. **Inside,** as an open door shows it: plywood with scuffs, lashing rails with holes, kick plate, floor with its grain, lamps, evaporator with fans.
4. Dirt and wear by 0921's numbers, new at 0. Close-up ≤ 80,000 triangles, Normal ≤ 9,000, Traffic ≤ 900; what is small goes first.
5. Saved trucks keep every choice; only the look changes.

**Page for his OK:** each of the twelve sorts of things shut and open from 1.5 m, the three bodies from both corners and the rear, before and after; a tick, a remark, a Copy bar; checked at 390 px. Then "WAITING FOR YOU:".

## Smooth surfaces: what 0910 found here (26 Dec 2026)

The shared kit is mended on `claude/determined-hypatia-0av7vm` (0910, lands after 0891b): merge it in when it is on `main`.

- **`test_trucks_saved_before_look_the_same` then fails, on purpose of the mend:** it adds up the points, and corners now have a second one for the shine. The shapes are the same (0910 added up the triangles' corners instead: 168 bodies, no difference). Write the file again **after** merging the kit: `PYTHONPATH=. python tests/truck_body_prints.py tests/data/truck_bodies_quick.json`. Better: add up `p.V[p.T]`, which no such change moves.

## Report 0893d (29 Dec 2026)

**What changed.** Every one of the twelve things, the three bodies and their inside are drawn again from photos and catalogue sizes (`tasks/0893/REF-detail.md`). Nothing one can set has changed; saved trucks keep every choice.
- **Things in a wall:** hinges with pins, lock bars with bearings, cams and darker cast keepers, handles that fold, pans, aluminium edges with rubber lips, gas springs, rollers and rail, a shutter with drum and strap, slats, lamp cable, awning arms and cloth, steps that hang clear of the side guard.
- **Bodies:** wall joints, rivets, posts with cast corners, gutter, cross beams, rubber blocks at the rear, drain, cooling unit with grille and pipes; tail lift with arms, rams, pump and an extruded platform.
- **Inside:** plywood with grain, lashing rails with holes and slots, kick plate, rings, lamps; the refrigerated body has a flat white roof, a ribbed aluminium floor with a foot strip and drains, an evaporator with fans.

**Triangles** (nothing set; limits 80,000 / 9,000 / 900):

| Body | Close-up before → after | Normal | Traffic |
| --- | --- | --- | --- |
| Box | 20,548 → 34,500 | 3,464 → 4,100 | 572 → 572 |
| Refrigerated | 26,636 → 47,028 | 5,092 → 5,180 | 628 → 628 |
| Furniture | 24,728 → 48,700 | 4,728 → 5,678 | 608 → 608 |
| Curtain | 29,944 → 39,332 | 5,248 → 4,588 | 604 → 588 |
| Beverage | 20,908 → 38,028 | 4,620 → 4,992 | 828 → 828 |
| Livestock | 22,636 → 19,376 | 3,820 → 3,380 | 716 → 716 |

The fullest ones: 78,712 at Close-up (beverage, open), 8,648 at Normal (curtain side, boards, loaded).

**Three rounds.** 1 and 2 by the worker, 3 by a subagent that did not build it and looked at 33 pictures. Its ten largest differences are all worked on; the worst were a tail-lift platform with a black side, tape corners that did not close, steps that went through the side guard, and a refrigerated body that looked like a dry one inside.
A sweep of random bodies (about 460) found what no picture had shown: loose brackets, rivets, stays and lamps. It is now a test (20 bodies a run).

**Tests.** New: `tests/test_body_detail.py` (52). Changed on purpose, because the look changed:
- `tests/data/truck_bodies_quick.json` is written again; it sums the triangles' corners now (0910).
- `test_body_places_break.py`: `test_older_texts_give_the_same_body` compares places and size, no longer the number of triangles, and its size margin is 35 mm.
- `core/vehicles/contour.py`: the red tape's corners close; that shows on every body and trailer with contour tape.

**After his OK: the width (`0976/b`).** The door holders stood 102 mm outside the 2.55 m that was said, hinges 51 mm, a grab handle 97 mm, a double door's lock 108 mm, a sliding door 88 mm.
- The law (Regulation (EU) 2021/535, annex XIII, read at its source) leaves out lamps, tyres and customs seals, not hinges, handles or holders. So the width that is said stays 2.55 m (refrigerated 2.60 m) and is now over everything, shut: the shell is 25.5 mm a side narrower, all six closed bodies.
- The holders and the grab handle fold flat for the road and come out with the door; the double door's lock and the sliding door are flatter. The insulated side wall is 10 mm thinner, so two pallets still fit beside each other.
- Saved things in a wall stay where they were. No new pictures for him: the change is 2.5 cm a side.
- New: 19 tests of the width at all three levels, all red before (71 in `test_body_detail.py` now). `test_older_texts_give_the_same_body` expects the hinges 2.55 cm further in.
- The fullest bodies are 78,712 and 8,648 triangles, as before.

**After the merge of `main`:** two of this task's metals got names of their own (`bar_zinc`, `bar_cast`): `main` has a "zinc" for machines by now.

**GitHub.** The first lane run was red: `test_slots_random` found the outer lock bar over the middle of the red tape. Moved 7 cm out, its pictures made again. The second lane run was green. After his OK: one `[full run]`, 52602732478: green the first time, 79 minutes, nothing run again. Three runs in all: two lane runs and this one.

**Left open.**
- **Dirt, scuffs and wear:** 0921's wear is not on `main` yet; the bodies are clean until 0921b brings it.
- **Close-up** cannot be chosen in the app before 0885b; until then it shows Normal.
- **A window that slides:** 0893a has "tilts" and "fixed" only, and adding a choice is not this task. Asked on the page; he has not answered it: for the lead (0893b?).
- **Mudguards** belong to the axles (0883), not to the body; not changed here.
- **Tour stop and PC-check line** for the doors: still none (0893a left it to 0883m or this task); better with 0883m's page.
- The new tail lift and hinge sizes are partly estimates: two makers' pages could not be opened from here.

**Model and effort:** Opus · High: right (new geometry, tight triangle limits).
