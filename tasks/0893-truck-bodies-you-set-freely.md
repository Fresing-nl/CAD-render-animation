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

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0883g's green run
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

# 0893b – Closed bodies: the roof that opens, the car box, the race team, more kinds

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note
**Area:** `bodies/curtain.py`, `beverage.py`, `livestock.py`, new files in `bodies/`, sizes in `tasks/0893/REF-closed-more.md` (links; opened / from a search / estimate)

1. **Curtain on top:** roof fixed · **tarpaulin roof that slides together** to the front, the rear or both · roof that lifts for loading · the **whole cover (sides and roof on hoops) that slides together** over a flat bed. Bows, side rails, rollers, tensioners, folds of the cloth that bunch up; open 0 – 100 %. Together with straps, smooth and drop-side curtains.
2. **Closed car box:** for 1, 2 or 3 cars, also on two decks inside; ramp that is the rear wall, or a full-width lift; winch, wheel tracks, straps, wheel nets, lamps, side door with steps, escape hatch for the driver. Its places for cars are slots by `tasks/0895/SLOTS-API.md` when that note is there.
3. **Race team:** a rigid truck here (the semi-trailer: 0884e). Cars above, workshop below · cupboards, tool walls, tyre rack, bench, compressed air, lamps · tail lift for a whole car · **awning** at the side with its posts and floor · side that slides out · office with windows and a door · generator, flags, roof rail. Closed for the road, half open, fully set up. No real team's look.
4. **More kinds, first looked up, then made in this order until the session's length says stop** (the rest named for a follow-up): horse box with a cabin · market and food truck with its serving flap · show and stage truck whose side opens as roof and floor · mobile office, clinic, library · parcel body one walks through · money transport · airport catering that lifts its box · roll cages · a cooled one with two rooms.
5. Things of a's kind on every one of them.

**Page for his OK** with rule 3.

# 0893c – Open and tipping bodies: timber by kind and size, settings, more kinds

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note and 0883h's green run
**Starts from:** 0883h's branch `claude/sleepy-ritchie-w1pupp`, a merged in · **Area:** 0883h's files in `bodies/`, new `core/vehicles/bodies/_logs.py`, new files, `tasks/0893/REF-open-more.md`

1. **Timber:** wood (spruce, pine, birch, beech, oak, mixed; bark, colour and cut ends with rings of each) · length 2 – 7 m in half metres · thickness from – to · straight to crooked · number of stacks, how full · fresh, dry, snow on it · also peeled poles, sawn beams, boards in packs. **Standard: spruce, 5 m, 20 – 35 cm, full.** The pile is laid so that logs touch and lie within the stakes; no two ends alike. Same seed, same pile. 0884f and 0891e take the pile from here.
2. **Settings that make sense on the other ten,** from a's table, each with its standard: stakes (number, height, taken out), boards per side up or down one by one, front wall, lashing rings and rails, floor, cover, tailgate (hinged above, below, two doors, chute), kind and amount of load, container length 10 – 24 ft, kind and size of skip, ramps' length and width, legs.
3. **More kinds,** looked up first: bricks and blocks with a crane · plasterboard and panels · glass and stone slabs on an A-frame · steel coils in a well · gas bottles · scaffolding · straw and hay bales · trees and plants · portable toilets · side tipper · grain and wood-chip tipper with high sides · body that pushes its load out · hook-lift: flat, tank, workshop, crane and closed containers · concrete parts. Too rare: named, not made.
4. Loads that can be tipped give their shape and amount by `tasks/0898/MATERIAL-API.md` when that note is there; till then as today.

**Page for his OK** with rule 3; the timber with six piles beside each other.

# 0893d – The closed bodies in more detail

**Who:** worker · **Model:** Opus · effort High · **Status:** open – after 0893a is on `main` · **Started by:** owner, 28 Dec 2026, on 0893a's page: "I want all the options and want them to be made more detailed."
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

- **`test_trucks_saved_before_look_the_same` then fails, on purpose of the mend:** it adds up the points, and corners now have a second one for the shine. The shapes are the same (0910 added up the triangles' corners instead: 168 bodies, no difference). Write the file again **after** merging the kit: `PYTHONPATH=. python tests/truck_body_prints.py tests/data/truck_bodies_0883g.json`. Better: add up `p.V[p.T]`, which no such change moves.
