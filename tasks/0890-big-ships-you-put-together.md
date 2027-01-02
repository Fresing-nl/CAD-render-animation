# 0890 – Big ships you put together (0890a – g, p)

**Started by:** owner, 25 Dec 2026: "I also want more ships, like heavy transport vessels, semi-submersibles, car carriers and more." · **Goes on from:** `tasks/0837-ships-lights-and-paint.md` (round 1 of the boats, now `tasks/0892-boats-you-put-together.md`, up to about 100 m; its frame `tasks/0837/BOAT-API.md` holds here too)
**Order:** **p** now · **a** when p's part 1 is on `main` · **b** when a's note `tasks/0890/SHIP-API.md` is on `main` · **c, d, e** after his OK on b · **f** after b, and 0840b, 0889c · **g** last
**Private vessel:** no. **No cable-lay equipment on any of them, in no form** (CLAUDE.md, section 6). Nothing of the owner's employer or its clients.
**Not:** tugs, multicats, pilot boats, supply vessels, coasters, barges and plain jack-ups (0892c – f) · the ship's cranes' charts (0807, 0858)

**What he wants of every vehicle holds for ships:** like the real ones, detail and depth, freely put together, sizes, a logical random, own set-ups saved, simple and detailed versions.

## The kinds

| | Family | Kinds | Lengths, about |
| --- | --- | --- | --- |
| 1 | **Heavy transport** | **semi-submersible heavy transport ship** (open deck, sinks under its load), house at the bow or on one side, with loose buoyancy towers aft · deck carrier · heavy-lift ship with two or three cranes | 147 – 275 m |
| 2 | **Car carriers and roll-on ships** | **car carrier**, small and large, slab-sided, ramp on the stern quarter and at the side · roll-on ship with open deck · ferry | 129 – 265 m, a sea ferry 195 – 240 |
| 3 | **Semi-submersible platforms** | **crane vessel on two pontoons** with one or two large cranes · drilling platform · living quarters with gangway | 80 – 220 m |
| 4 | **Cargo** | container ship, feeder and large · bulk carrier with and without cranes · tanker · gas carrier with domes or a flat deck · general cargo · inland barge, motor ship and pushed | 60 – 400 m |
| 5 | **Offshore and harbour work** | wind-turbine installation ship on legs · service ship with a gangway that holds still · construction ship with one large crane · dredger: hopper with pipes, cutter, backhoe · production ship with its plant on deck | 80 – 330 m |

Families 1 and 2 are corrected by p's part 1 (25 Dec); the others are a start from general knowledge, **not read at a source**: p corrects them.

## Rules for every part

1. **"Rules for every part" of 0837c hold:** general arrangement drawing first, the scale from one known size, checked on a second; several real ships mixed so nobody can name it; no name, badge, line's colours or reference picture in the repository; links are fine. Closed hull with everything under water, moving things as parts of their own.
2. **Depth:** 0885's rule holds for ships: plates with weld lines and slight waves, frames behind openings, doors and hatches with thickness, rails, pipes, fenders, draught marks, anchor pockets with the anchor in them. Never a smooth box with lines. The grey picture is on every page he gets.
3. **Levels:** Close-up ≤ 400,000 triangles (made only when a picture needs it), Normal ≤ 80,000, Light ≤ 8,000, Far ≤ 400. Repeated things (containers, cars, rails, windows, hatch covers) are shared meshes and do not count one by one; say how many there are.
4. A longer ship gets **more frames, holds, windows and hatches,** never a stretched one. Doors, rails, ladders and people-sized things keep their size: they show how big she is.
5. Lights, paint, wear, name and Random with the words of 0837b and `core/lamps.py`. She floats by her own weight (0839c, 0840), rides the waves and leaves her wake (0838, 0839).

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | Which real ships there are: sizes, shapes, what moves | Opus · Medium | **now** | – |
| **a** | The frame: a boat or a big ship from modules, and what fits | Opus · High | **now** (p is done) | – |
| **b** | The look, proven on two: heavy transport ship, car carrier | Opus · High | a's note | **pictures** |
| **c** | Semi-submersible platforms | Opus · High | his OK on b | pictures |
| **d** | Cargo ships and inland ships | Opus · High | his OK on b | pictures |
| **e** | Offshore and harbour work ships | Opus · High | his OK on b | pictures |
| **f** | What they do: sink and take a load, ramps and cars, legs, gangway, hatches | Opus · High | b; 0840b, 0889c on `main` | clip |
| **g** | Random by use, on the page, ships in the distance, starter set | Opus · Medium | b and two of c – e | line-up |

---

# 0890p – Which real ships there are

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (25 Dec 2026) · **Area:** `tasks/0890/REF-ships.md` only (findings, `[skip ci]` pushes to `main`)

Per kind two or three real ones of different size and age. For each number: opened at the source (link), from a search only, or an estimate. **Push family by family; part 1 = families 1 and 2, a and b wait for it.**

1. **Sizes:** length, beam, depth, usual and deepest draught, deck height and free deck size, weight empty and loaded, speed; the **sizes a kind comes in** (small, middle, large) and how the proportions change with them.
2. **Shape:** bow kind, flat of the side, stern, bilge, where the hull is straight; house: place, floors, bridge wings; funnel; what stands on deck. Links to general arrangement drawings and to photos from the bow quarter, the side, the stern quarter and above, with one known size each for the scale.
3. **What moves and how far:** ballasting down (deepest draught, water over deck, time), towers, ramps (length, width, angle, load), inside decks that lift, cranes, legs, gangway, hatch covers, dredge pipes, doors, propellers, thrusters, rudders.
4. **Loads that belong on them:** what heavy transport ships carry (rigs, jackets, cranes, yachts, ship sections, wind parts) and how it is supported and held; how cars stand and how close.
5. Lights and marks per kind from the rules (COLREG, load line), read at the source.
6. What one sees most in the North Sea, in Rotterdam and Vlissingen, and offshore; what is missing above; what is too rare.

**Not:** cable-laying ships, pictures in the repository, designs, code.

**Report (25 Dec 2026).** `tasks/0890/REF-ships.md`: all five families, lights and marks, what one sees, what is weak.
- **Opened at the source:** owners' and builders' sheets for heavy transport, car carriers, crane vessels, small and large general cargo, feeder, ships on legs, service ships, crane ships, hoppers, a small cutter; COLREG 1972 at the United Nations; the load line marks in the US text. Six drawings measured.
- **From searches or estimates:** drilling and living platforms, most bulk, tanker and gas sizes, large cutters, backhoes, production ships; column places, braces, lashing bridges, derrick and flare heights. Inland light rules were not read.
- **Lengths in the kinds table:** cargo starts at 87 m, inland at 110 m; small cutters are 38 m, so family 5 starts lower than 80 m.
- **For the lead:** d and e are each too much for one session; proposed split d1 / d2 / e1 / e2 in "What one sees". Kinds missing: supply ship, flat cargo barge, rock ship.
- **Hosts:** the owner allowed 17 more in this session; five helped little or not (one refuses, two block programs). No tests run: documents only.
- Opus · Medium was right; the reading took most of the time.

# 0890a – The frame: a boat or a big ship from modules, and what fits

**Who:** worker · **Model:** Opus · effort High · **Status:** built (25 Dec 2026) · **Branch:** `claude/wizardly-fermi-vznbwe`
**Starts from:** `main`; as long as 0837c1 is not on `main`, merge `claude/busy-thompson-jz88r7` first (its `core/boats/`): **its session has ended, this task lands its frame**, the seven boats `offered=False`. For fields and shared parts merge `claude/gracious-mccarthy-qlbccp` (0883a) as long as it is not on `main`, and queue after it
**Area:** new `core/boats/ships.py`, `ship_frame.py`, folder `ship_parts/`; `core/boats/` otherwise only by new functions; tests; `tasks/0890/SHIP-API.md` (**early on `main`**)

1. **The hull from numbers:** length, beam, depth, draught, fullness, length of the straight middle, bow (bulb, straight, axe, turned back, spoon), stern (transom, cruiser, with pods), sheer, deck steps. One closed hull that 0839c weighs; smooth from the side at every size: check with the grey picture, light along the hull. **And a second kind of hull:** pontoons, columns and braces.
2. **Modules on it:** house (place, floors, width, bridge kind, wings) · funnel · deck kind (open, hatches, tanks, car box, cells) · ramps · cranes · towers · legs · helideck · mooring gear, anchors, boats, masts · propellers, pods, thrusters, rudders · load.
3. **What fits:** draught, stability as a plain check (0839c's numbers), cranes and house do not meet, air under a bridge as a number to read; what does not fit is not offered, with its sentence. Sizes are numbers with real ranges per kind (p).
4. Fields, "several at once", what gives way and shared parts as in 0883a's `modular.py`, used and not copied.
5. **One frame from 5 to 400 m** (owner, 25 Dec: the boats get the same treatment; `tasks/0892-…` builds on this note): hull families one hull, two hulls, rubber tube, pontoons with columns. The seven boats of 0837c1 come out of it as **starts**, sizes within 20 mm and the same weight within 5 %, then freely changed. The note says for boats and for big ships how a house, a deck thing and a hull are written. `BOAT-API.md` gets one line at its top that sends readers there.
6. The light level of the crew boats is over its 8,000 triangles (11,400 – 21,200): the frame's thinning brings it under.

**Independent tester (yes, saved projects are touched):** 3,000 random ships: none crashes, each floats upright at the draught it says (within 5 %), nothing inside another part, each refusal a sentence. **Measure:** a 230 m ship at each level: time, project size, a frame.

## Report 0890a (25 Dec 2026)

**Built.** One frame puts boats and big ships from 5 to 400 m together from modules. 24 types are there as **starts**: the seven boats of 0837c1 and 17 ships. A module is one entry in a file of its own in `core/boats/ship_parts/`, found by its name; how to write one: `tasks/0890/SHIP-API.md`.
- **Hull from numbers** (bow, stern, sheer, fullness, steps in the deck), closed; second kind on pontoons, columns and braces. Weight, draught and stability come from 0839c's sums on that very hull.
- **Modules:** houses, funnels, decks (open, hatches, cells, tanker pipes, gas tanks, box for cars), ramps, cranes, towers, legs, helideck, mooring gear, anchors, boats, masts, propellers, pods, thrusters, jets, loads. **They look plain on purpose**: the real looks are 0890b – e and 0892b – f.
- **What fits:** room on deck and in the hull, weight, stability, leaning to one side (ballast levels her as far as she can still carry it), view from the bridge, height over the water. What does not fit is not offered and says why; what gives way is said. Uses `modular.py` of 0883a, not a copy of it.
- **In Blender** (`blender/boat_pieces.py`, `boats.py`): one mesh per shape, repeated things once. No button yet.

**Measured** (container ship of 230 m, 4-core web machine without a graphics card, four measurements side by side):

| Level | New | From disk | One more like her | Project, per ship | Move her one frame | Picture 960 x 540 | Triangles in the picture |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Close-up | 4.2 s | 0.2 s | 0.04 s | 11.3 MB | 0.7 ms | 4.0 s | 1,867,000 |
| Normal | 8.9 s | 0.1 s | 0.05 s | 7.1 MB | 0.7 ms | 2.5 s | 495,000 |
| Light | 5.9 s | 0.1 s | 0.05 s | 3.8 MB | 0.7 ms | 4.2 s | 9,800 |
| Far | 0.1 s | 0.03 s | 0.03 s | 0.4 MB | 0.2 ms | 3.7 s | 400 |

The last column counts every container, rail and window. Without the repeated things she stays within the limits (Normal 80,000, Light 8,000), which a test checks for Light and Far with as much on every type as she takes. The crew boats at Light: 3,900 – 7,100. The seven boats against 0837c1 at Normal: size within 20 mm, weight within 0.5 %.

**Tested.** New: `test_ship_frame.py`, `test_ship_note.py` (the note's examples run), `test_ship_scene.py`. Beside them 628 random ships after the last change of the frame (and 719 just before it): no crash, no fault.

**An independent tester** (a subagent that did not write the code) found 13 kinds of faults while all my tests passed. Mended, most with a test: names torn over gaps in the plating · usual things that vanished without a word · types without a house or load at lengths they allow · **a boat or machine of the user's own on her deck was damaged or deleted when she changed or was removed** · lamps left behind · too many triangles at Light and Far · bollards inside crane posts, rails through houses · things hanging in the air · no check of leaning · sentences with names from the code, or that contradicted themselves by rounding · fractions taken for whole numbers.
**Left as it is:** the work boat's raised foredeck runs through the floor of its wheelhouse, and the house of "wheelhouse forward" stands 0.44 m in the hull (both as 0837c1 drew them; not to be seen from outside) · small lashing eyes stand 0.14 m in the feet of cargo · at a few places of the hull four triangles meet in one edge (7 of 1,500 hulls) · at Light the mast is 4 – 6 % lower or higher.

**Open.**
- Whether she lies level fore and aft is not checked. It is a picture, not a stability calculation: the page has to say so once.
- Floating, sailing and wake with these ships: 0892g and 0890f.
- The first ship of a type takes 4 – 9 s, later ones come from disk. The pages (0892g, 0890g) should show progress.
- 0884a changes `modular.py` too: merging the two gave no conflict on 25 Dec.

**Runs:** one `[full run]`, 51833839457, green (179 jobs, 26.5 min; the merge train ran beside it). **Subagent:** the tester, once. **Opus · High** was right: the hulls and "what fits" are new geometry.

# 0890b – The look, proven on two

**Who:** worker · **Model:** Opus · effort High · **Status:** running (25 Dec 2026) · **Branch:** `claude/zen-fermi-65v24t` · **Area:** `core/boats/designs/` and `ship_parts/` own files, `tasks/0890_page/b/`, `tasks/0890/SHIP-WAY.md`
**Where it runs:** where pictures can be looked at

**The semi-submersible heavy transport ship** first (all structure and open deck), then **the car carrier** (all large side, where a smooth box looks false at once). The way of 0883b points 1 and 6: a camera fitted to photos, ours beside it, ten largest differences, three rounds, the last by a subagent that did not build it.
- Heavy transport ship: bow house with bridge above a clear deck, deck plating with marks and lashing points, loose towers aft, side tanks, boot-top; empty, and with a load of ours (a jack-up of 0892e if there, else a plain jacket) on cribbing with sea fastenings. Two lengths, house at the bow and on the side.
- Car carrier: side of plates with weld lines and slight waves, vents and fan housings in rows on top, pilot doors, the quarter ramp folded up and down with its hinges and wires, side ramp, one look into the lit car deck with 0836's cars, small windows of the bridge across the whole beam. Two sizes.

**After the first ship stop once: "WAITING FOR YOU:"** page: bow quarter from the quay, side, stern quarter, from above, close at the bridge, the anchor and the deck, out of the water, the grey picture, at sea by day and at dusk, a person and a truck beside her for scale, links to the real ones, a tick, a remark, a Copy bar; tables as HTML, checked at 390 px.

## Report 0890b, first half (25 Dec 2026): the heavy transport ship – waits for the owner's answer

**Where it stands.** Built on `claude/zen-fermi-65v24t` (from 0890a's branch). Page: `tasks/0890_page/b/index.html` (https://claude.ai/artifact/SxRDdDzff1xR9eeB1Ssb54). Still to do: the car carrier in two sizes, `changes/0890b.md`, merge `main`, `[full run]`, queue
(0883a and 0890a have to be on `main` first). To go on in a new session: "continue task 0890b from its branch"; `SHIP-WAY.md` has the way and the tools.

**Built.** Two starts: `heavy_transport` (140 – 290 m, house at the bow) and `heavy_transport_open` (220 – 300 m, open from end to end, house outside the side, four towers); a jacket as load on timber and steel beams with sea
fastenings and lashings. Sizes within 4 % of the drawings (`b/measured.json`): length 217.0 / 216.75, beam 43.6 / 43.0, raised bow 39.1 / 38.9, bridge roof 32.4 / 32.6 m over the cargo deck.

**Three rounds** against a photo through a fitted camera (kept outside the repository). The third was a subagent that did not build her; its ten: sea and wash; hazy light; house bare behind the wing; foredeck too empty; deck rust
cloudy; anchor in a neat hole; hull too clean and shiny; painted marks too big; low side bare; windows and openings too bold. All ten were worked on, 3 – 10 in the ship, 1 – 2 in the picture tool. Still less than real: lifeboat and towers
smooth and clean, less small gear than a real one.

**A fault found on the page's own pictures:** at Normal the automatic thinning crumpled the bow and closed the cabin windows. Normal is now drawn plainly from the start (`core/boats/plain.py`), nothing is thinned; a test counts it.
`ship_frame.py` (0890a's) got `Part.normal`, `may()` and a `share()` that counts what is drawn before it makes shapes smaller.

**Triangles** (Close-up / Normal / Light / Far): 217 m 197,494 / 59,958 / 6,346 / 394; with the jacket 224,538 / 71,226 / 5,237 / 394; 173 m 188,840 / 57,159 / 4,688 / 394; 275 m open 185,434 / 53,182 / 6,477 / 400. Repeated units (rails, doors, bollards, window rims: 816 – 1,447 a ship) are not in these.
**Tested** on the 4-core web machine: the five ship test files, 156 passed. The page at 390 and 1,200 px: no sideways scroll, no missing picture, the Copy line right.

**Runs so far:** the first push was meant as a lane run and ran full (51846420051, on the commit before the Normal fix). **Subagents:** the reviewer, once. **Opus · High** was right.

## Report 0890b, second half (28 Dec 2026): his points on the first ship, and the car carrier

Page: https://claude.ai/artifact/SxRDdDzff1xR9eeB1Ssb54 (`tasks/0890_page/b/`). His OK of 28 Dec covers the look; no second stop.

**His points on the heavy transport ship**
- **Ropes** run through the middle of their openings (`core/boats/mooring.py`); a rope that would touch steel is not given. Test: twelve ships of 142 – 299 m, both sides, measured against every triangle of her.
- **Deck crane** (his picture: it lay under the bridge's wing between its stays): new, its boom ends 1.5 m before the wing. `tests/test_ship_cranes.py` lifts it and turns it through its whole range; the same test fails on the old one. Two more things were in its way that nobody had seen: a stair and the crane's own ladder.
- **Lifeboat** and **inside of the bridge**: new, for every ship (`ship_lifeboat.py`, `ship_bridge.py`).
- **Own look round, worst first, all mended:** 1 house walls bare (rain strips, down pipes, lamps, vents, boxes, eyes for the painter's stage) · 2 towers bare (ribs, and a landing half way up the long ladder) · 3 tower doors without step, lamp, rail and fire point · 4 pipes on the towers without valves · 5 no lamps shining along the working deck · 6 anchors not as they are stowed (flukes folded now) · 7 no mooring openings in the closed bow rail and none along the cargo deck's edge · 8 thin black strips under the bridge and at corners (two faces in one plane) · 9 a stair and a ladder in the crane's way · 10 small parts folded together at Normal on the longest ship with the jacket.

**The car carrier** (`car_carrier`, 100 – 270 m; shown at 200 and 148 m). Length, beam, depth and draught equal those of two real ones within 1 % (`b/measured_car.json`); the stern ramp is 33.8 m with its flaps (32.5 m on the real one). Its width, 10 m, is read from a photo.
- Ramps over the quarter and in her side: folded, down on the quay, or none. Down, they lie on the quay at 10 degrees at most. Folded, the big one stands in a niche with frames and ladders; both are `Move`s, and a test turns the folded one down onto the lowered one.
- Behind a lowered ramp the lit car deck: full, half full or empty. The cars are the car park's, through one unit (`car_top._parked_car`): the vehicles' own passenger cars (0836e3) are not on `main` yet.
- **Choices** are `Field`s with a standard: ramps, wires, cars, lifeboat, mooring places, line between the two paints, large name, height of car deck and quay, fan housings, funnel side, windows.
- **Three rounds** against two photos through fitted cameras (outside the repository), the last by a subagent that did not build her. It found, and it is mended: openings in the bow with a plate just behind them (so no rope could pass) · posts in both doorways · bow thruster through the bulb · ramp hung on a flat wall · plates too different from each other · letters that grew together · paint line on the knuckle · small anchor · wings flush with the side · a bare top deck without rails. My own test found cars that overlapped by 7 cm.
- **Left as it is:** the top edge along her side is sharp (real ones are rounded by 2 – 3 m near the bow); the cars are simple from close by; no winches behind the mooring openings.

**Triangles** (Close-up / Normal, limits 400,000 / 80,000): heavy 217 m empty 245,926 / 60,975, with the jacket 272,970 / 72,243, 173 m 232,306 / 56,451, 275 m 207,505 / 53,343; car carrier 200 m 175,190 / 49,905, ramps down and full of cars 179,621 / 52,609, 148 m 161,101 / 44,709. Light at most 6,478, Far at most 400.
**Frame:** a module may say `fine=` (its limit at Close-up) beside `normal=`, and a hull `clearway` (no rope there). `SHIP-WAY.md` and `SHIP-API.md` say so.

**Open**
- Ropes to a quay exist as a function and in the pictures; the app has no choice "moored" yet (0890f or 0892g).
- The wires do not follow a ramp that moves in a film: choose "Wires of the ramp: none" there. 0890f may drive them.
- Own paint and logo (0883k): the hull hands over the places for the logo; the drawing comes with 0883k.
- Paint schemes and parts by 0903a: nothing built beside them.

**Tested** on the 4-core web machine: eight ship test files (`test_ship_*.py`), all green; new: `test_ship_carrier.py`, `test_ship_cranes.py`, `test_ship_ropes.py`.
**Runs:** five full runs. 51846420051 started by itself on the first half (a shared file changed). 52396110736 red: the key `fr_lamp_window` was not in the list of saved fields (mine: the check had been started with the wrong Python and its message not read), one Windows job hung in the checkout, one piece ran over 15 minutes because `test_vehicle_combos_break.py` had no recorded time. ed923bd15: pushed before the CI tests were read, 186 planned jobs against 178 allowed, stopped by the next push. 52405863923: the times of 45 test files recorded and `TARGET_MIN` 8.4 (the same line as on 0870d's branch). Red because `main`'s bus note was ahead of its code (`tests/test_bus_note.py`, corrected on `main` in 708510e61), and suite 8 hung in the checkout. **52413581473** (3c6a3081b, 183 jobs, 124 min, a long queue): every test green; Windows p10 hung 26 min in the checkout before any test, that one job run again: green.
**For the lead:** `test_ship_frame.py` (0890a) took 594 s on GitHub, over the 5 minutes a file may take: it wants cutting in two.
**Subagents:** the reviewer of the car carrier, once. **Opus · High** was right: new hull lines, ramps and ropes.
## Report 0890e1 (28 Dec 2026): three offshore work ships – waits for the owner's answer

**Where it stands.** Built on `claude/cool-faraday-3gc5ht` (from 0890b's branch). Page: `tasks/0890_page/e1/index.html` (https://claude.ai/artifact/RZ5ZNXpnCb5D37CKj2EnNL). After his OK: 0890b on `main` first, then merge `main`, one `[full run]`, report push, queue. New session: "continue task 0890e1 from its branch".

**Built.** `wind_installer` (80 – 175 m; 4 or 6 legs, round or lattice; large crane round one leg), `service_ship` (50 – 135 m; gangway on a tower, work boat, boat landing) and `crane_ship` (110 – 230 m; one large crane on a mast). Each empty or with a load. No cable-lay equipment, no real ship.

**Real sizes.** Five sheets of owners and makers; three have side and top views (139 m, 175 m, 216 m). Measured on them and changed: the crane's foot was a third too thick, its mast too low, two booms the wrong length. `e1/measured.json` has real beside ours. Kept different: legs further apart on the 139 m size (34 for 29 m); the crane ship lies between two real ones (48.8 m wide; they are 43 and 46). No sheet drawing for the service ship.

**Three rounds.** The third by a subagent that did not build them (26 pictures). Changed: mirrored figures on the legs, dark bands under roof edges, stairs into closed platforms, doors in the air, pipes and ladders over windows, no rail and a badly placed lamp at the stern, no rest for the boom, marks across thrusters. **Not changed:** jacking houses with little gear, plain thruster tunnels, cleaner than real.
**The owner's find on a picture (28 Dec):** the boom's ropes of the ship on legs ran straight through the leg, at every length. They pass it on both sides now; `test_nothing_of_the_crane_goes_through_a_leg` measures it. Found with it: raised, the crane fitted only at exactly 90 degrees; now at every turn tried.

**Triangles** (Close-up / Normal / Light / Far): crane ship 180 m 257,616 / 73,245 / 5,043 / 389; service ship 85 m 184,655 / 53,573 / 4,996 / 400; on legs 140 m 325,576 / 79,340 / 5,820 / 400 (Normal is close to the 80,000 limit); other sizes in `e1/numbers.json`, all inside.
**Tested** on the 4-core web machine: the six ship test files: 118 tests on the last state (`test_ship_work.py`, `test_ship_frame.py`), and 66 in the other four files, all passed. Every length from 80 to 175 m tried with each load. The page at 390 and 1,200 px: no sideways scroll, no missing picture, the Copy line right. No GitHub run yet (pushes marked `[skip ci]`); the `[full run]` comes after his OK.
**Subagents:** the reviewer, once. **Opus · High** was right. **Left for later:** 0910's note on the hull's shine (merge 0910 when it is on `main`).

# 0890c – Semi-submersible platforms · 0890d – Cargo and inland ships · 0890e – Offshore and harbour work ships

**Who:** one worker each · **Model:** Opus · effort High · **Status:** wait for his OK on b · **Area:** own files in `core/boats/designs/` and `ship_parts/`

The way of b with `SHIP-WAY.md`, the kinds of families 3, 4 and 5 (the lead splits d and e again when p shows that one session cannot hold them), each in two or three sizes, empty and at work.
- **c:** pontoons and columns with ladders, fenders and draught marks, braces, a deck box with real underside; crane vessel with one or two large cranes, booms down in their rests and up; at transit draught and sunk to working draught.
- **d:** containers in cells and on deck with lashing bridges, stacked by a logical random, not a paint box; hatches; pipes and manifolds of a tanker; gas domes; an inland ship with its car and lowered wheelhouse.
- **e:** legs with their racks and jacking houses, blades and towers on deck (0884n's loads), gangway tower, hopper with pipes and draghead, cutter with ladder and spuds, plant of a production ship made of repeated blocks.

**Lead, 28 Dec – e is two tasks:** **e1** offshore work: wind installation ship on legs · service ship with a gangway · construction ship with a large crane · **e2** dredgers (hopper, cutter, backhoe on a pontoon) and the production ship. **All of c, d, e1, e2 can start:** merge `claude/zen-fermi-65v24t` first, `SHIP-WAY.md`'s first lines, queue after 0890b.
Everything that differs can be chosen (`tasks/answers/2026-12-28.md`, start of the evening part, and section 0890b: what he missed on the first ship, right here at once). In the order given; when the session grows long, stop after a finished ship and name the rest. **Public repository:** invented ships only, no owner's or employer's ship, and **no
cable-laying equipment** on any deck (CLAUDE.md section 6). Page for his OK, then "WAITING FOR YOU:".

## Report 0890e2, first ship (29 Dec 2026): the hopper dredger – his OK on 29 Dec

**Built:** the hopper dredger, any length from 70 to 225 m. **Not built: the cutter dredger, the backhoe dredger on a pontoon and the production ship** – the session had grown long; the brief says to stop after a finished ship. Their sizes, sources and an idea for the shared hull are in `tasks/layout/0890e2.md`. They are task 0890e3 now. Page: https://claude.ai/artifact/GANmuy7A7d38KhYTHhiCaW.

- **What can be chosen:** one or two suction pipes, their length and depth, each on deck, over the side or digging; the hold empty or full to any level, with sand or water and sand; coupling or nozzle at the bow; the crane over the hold; floors, colours, name. Ships from 82 m get the crane by themselves, from 126 m the second pipe.
- **Sizes beside two real ones** (their owners' sheets; the heights of the large one read from photos): 201 m: beam, depth, hold right to 0.5 m; roof of the bridge 33.1 (33.7), mast 43.2 (45), front of the house 27.0 m from the stern (30.7: 3.7 m too far aft). 92.1 m: hold 47.9 (47).
- **She floats by her own weight:** 201 m: 7.4 m empty, 11.1 m with 34,500 t; 92 m: 3.9 and 5.5 m with 4,800 t. Not a stability calculation.
- **Triangles** (limits 400,000 / 80,000 / 8,000 / 400): most 385,169 / 78,190 / 7,003 / 399, over 70, 92, 201 and 225 m.
- **Three rounds** against photos; the third by a subagent that had not built her (one subagent, once). It confirmed no clash at 20 lengths, the depth reached and the triangle limits, and found 14 faults and ten differences from real ones – among them a pipe that could not go over the side without passing through its own frame, stairs through closed decks and a lifeboat with its way blocked. All 14 mended; of the ten differences these stay, and the page says so: one house at the bow instead of two towers, a straight bow pipe, a slim crane post without a boom rest, no rust runs on her side. It did not look at the Normal and Light pictures, dusk or the quay.
- **Crane over the hold:** turns right round without touching anything once its boom is lifted 10 degrees (tried every 10 degrees at 128, 201, 225 m); turned with the boom flat it meets a pipe frame on the 201 m ship.
- **New tests** (`tests/test_ship_dredge.py`): whole at every third metre of length, the pipe's way, stairs, lifeboat, draught, triangles. The tests of the way, stairs and lifeboat fail on the model as it was before the mending.
- **Two shared tests changed, look at them:** `test_ship_ropes.py` asked for 15 cm of slack whatever the rope's length and now asks for 2 – 5 % of it (a 5 m rope has 14 cm); `test_ship_frame.py` counts the opening a part cuts in the hull as that part's room (the hold's walls stand in it).
- **For all ships:** rudders and their brackets are always in underwater paint (`drives.py`).
- **After his OK (review `0976/d`):** the sand's middle of weight was a fixed height: with 15 % in the hold it lay above the sand's own surface. It is now worked out from the sand's shape at every level (`cargo=`, 0890d's way). 192 m, 15 % sand and water: GM 4.38 -> 5.18 m, rolls in 9.7 s, not 10.6; full of sand: GM 4.41 -> 3.61 m, 10.6 s, not 9.6. Draughts and tonnes as before; no clash at 53 lengths, two kinds and three levels, lowest GM 2.27 m. Test: `test_the_sand_counts_where_it_lies` (failed before at all five lengths). A suction pipe counts at its frames on deck whatever it does, as a thing on a hook does; that it hangs a little further out over the side is left out.
- **Runs:** one `[full run]`, green at once (52655530009: 166 jobs, 27 minutes); before it all ship tests on the 4-core web machine with `main` merged in (602, green).
- **Model:** Opus · High, right for this: new geometry, and most of the time went into parts that move past each other. One ship of this kind fills a session.

## Report 0890d (29 Dec 2026): the cargo ships – his OK on 29 Dec

Page: https://claude.ai/artifact/HDV7frFwLZ8gqU3u7CKjje (`tasks/0890_page/d/`)

**Seven kinds, each in several lengths** (`core/boats/designs/`): inland ship 38 – 135 m · container ship 120 – 300 m · large container ship 290 – 400 m · general cargo ship 60 – 150 m · tanker 85 – 335 m · bulk carrier 90 – 300 m · gas ship 95 – 300 m (one long cover, or balls). Not in the menus yet (0890g).
- **Parts:** one hull for all sea-going ones, one for the inland ship; the white house with its funnel on one foot; anchor winches, breakwater, lifeboat on its slide; container cells with lashing bridges; hatches that roll or fold; cranes with hook or grab; tank decks; the inland ship's own. `tasks/layout/0890d.md` says where.
- **Containers** hang together by owner and port of unloading: blocks, not a mix of colours; the front bay and the sides are lower. Part full and empty too.
- **Inland ship:** wheelhouse up and down, car on the roof with its crane, covers that slide over each other, sand, containers, tank pipes. Her lamps follow the Rhine police rules 3.08 (edition of 1 Dec 2026, read at the source).
- **What he missed on the first ship, here at once:** ropes through the middle of their openings, cranes that lift and turn through their whole range, lifeboats with their small parts, bridges with things and people in them, walls that are not bare. The ropes and the cranes have tests.
- **Three rounds** against photos (outside the repository); the last list came from a subagent that did not build her: 25 points, 22 mended, the rest is on the page ("Still less than real").
- **Found by the frame's own tests** (0890a), after the pictures looked right: rooms smaller than what stands in them (deck pipes, ways from house to casing, open windows); vents that would have stood in the goods stowed over them; deck pipes over the edge at a narrow bow; three lengths of the large container ship with a bay too many. All mended. And in the lettering (all ships): the digit 1 lost half its stem. From the page's own pictures: a small ship's name half under water, signs painted across names, and the sign "bulb under the water" that was never painted on any ship (its outline ran the wrong way round: it shows on the ships of 0890b too now); the lifting ram of the inland ship's wheelhouse went through her bottom (now a telescope in two stages, each with its own slider); her name on the stern was in pieces. A gas ship with a narrow machine house could not be drawn at all (found by 0969's fifty random ships). At Light the inland wheelhouse's doors, radars and search lights lost their joints (0969's rule). A crash of the frame when a deck without a breadth (car decks, say) stands between many things.

**Sizes** against real ships and triangles: on the page (`d/numbers.json`). Triangles, the largest: close-up 327,586 (limit 400,000), normal 73,457 (80,000), light 6,706 (8,000), far 399 (400). Every length measured is within 1.4 m of the real one; the coaster of 87 m is 1.6 m narrower than the real ship she was compared with.

**Changed in shared code:** `ship_space.deck` (the crash), `heavy_hull.word` (L before V and the like stand closer), `heavy_hull.bulb_sign`, `ship_form.One` (`tuck`, `corner`: other ships unchanged), `heavy_gear.foremast`, `heavy_hull.lettering` (the 1), `hulls._bitts(fore=)`, `steel_house.columns`, fact `behind`.

**Open**
- The ropes and rams that hold a boom do not stretch when it is lifted with its slider; the choices "Boom lifted" and "Turned" draw them right. 0890f may drive them.
- The booms of the bulk carrier rest on nothing one can see.
- One size of lifeboat.
- Ropes to a quay: as before, a function and in the pictures.
- **For the lead:** 0890c, e1 and e2 change the same shared files (`ship_frame.py`, `ship_space.py`, `heavy_hull.py`, `looks.py`, `tools/ship_pictures.py`); tried on 29 Dec, each conflicts with this branch: whoever lands later settles them by hand, so one after the other, not in one train. `test_ship_frame.py` is cut: texts and refusals stand in `_b`, what fits in `_c`. It and `test_ship_carrier.py` may still be over 5 minutes on GitHub.

**Test files cut** (over 5 minutes each): `test_ship_frame_b.py` and `_c.py` from `test_ship_frame.py`, `test_ship_cargo_cranes.py`, `_ropes.py` and `_names.py` from the new `test_ship_cargo.py`.

**After his OK (review `0976/d`):** what she carries counts, for all seven kinds. A module says `cargo=` (tonnes, where the middle lies; loose or liquid down to its real floor), the layout counts it; new `core/boats/ship_goods.py`, the way in `tasks/0890/SHIP-API.md`, "What it carries" (for 0890c, e1, e2, c: a load on a hook counts at the boom's head).
- 200 m bulk carrier: empty 14,157 t before ballast, rolls in 9.8 s · grain 58,783 t, 11.6 s · ore 66,790 t, 8.3 s. Tanker, gas ship and inland tanker got "In the tanks" (oil or petrol, natural gas or propane, nothing); a container ship has containers in her holds too.
- 259 ships compared before and after (every size of the tests, both ends of every type, 140 random ones): no length, breadth, draught, place or look changed.
- An empty ship is drawn as deep as a full one: her draught is a number one chooses, what is missing is ballast water. An empty ship that floats high by itself would be for 0890g or 0890i.
- Sand in the inland ship lies as high as the ballast water it takes the place of: her weight differs, her roll does not.

**Tested** on the 4-core web machine: all `test_ship_*` files, green; 270 random cargo ships made at every level. New: the cargo ships at 36 sizes and loads (nothing in the same place twice, nothing through the bottom, ropes, cranes, names and signs, the Rhine lamps).
**Runs:** 52515569630 red: joints missing at Light on the inland ship and the narrow gas ship (both ours, against 0969, new on `main`); two pieces stopped at 15 minutes because new test files count as 30 s in the plan (their times are recorded now, the crane test builds only ships with cranes); a speed check on a busy machine (`test_nasty_rails`, 5.12 against 5.0) and a Windows machine that never began – not ours. Second run 52528598067: green, 17.6 minutes. Third, after his OK, with `main` merged and the cargo's weight: 52600290183 green, 43.6 minutes (GitHub was short of machines).
**Subagent:** the reviewer of the pictures, once. **Opus · High** was right: new hull lines, stowage, tanks.

# 0890f – What they do

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for b, and 0840b, 0889c on `main` · **Area:** new `core/ship_moves.py`, `blender/ship_moves.py`, steps in 6 Animation, tour, PC check, guide

Ready moves made of ordinary steps that can be changed afterwards:
- **Float on:** she sinks until the deck is under water, water runs over the deck, tugs bring the load in, she rises, water runs off, the load stands on its cribbing. And off again. **The user's own model can be the load.**
- **Roll on:** the ramp goes down, trailers, 0889's transporters or a row of cars drive on, the ship sinks and is trimmed with ballast.
- Legs down, hull out of the water · gangway reaches out and holds still while the ship moves · hatches open · crane booms up · dredge pipe over the side.

Water over the deck looks right (0862's or the sea's own means; say what was used and what it costs). It is a picture, not a stability calculation: said once on the page. **Independent tester (yes).** **Clip for his OK:** the float-on.

## Report 0890f (29 Dec 2026)

**Built.** 4 Motion > **Big ships**: put a ship down or take one that is there, and press a ready move: float the load on / off, roll on, legs down, gangway out and back, cranes up, hatches open, dredge pipe over the side. Each adds ordinary steps of one new kind (**Big ship**) that can be changed, moved and deleted. How it is built, and which part names other ship tasks have to use: `tasks/0890/MOVES-API.md`.
- **Float on:** any model can be the load. The app finds a way round her house and her towers, places the tugs where they touch nothing, puts timber under the load, and what stands on the load goes along. How deep it floats is a guess (a third of its height) that can be typed.
- **Roll on:** car carriers. Vans, trucks and 0889's transporter; the transporter turns inside her where the ramp lies at an angle. Only what fits is taken, the rest is refused with the number that fits.
- **Dredge pipe:** no ship on `main` has one yet. Tried with 0890e2's hopper dredger in a throw-away copy: both heads stop at the seabed (25.0 m typed, 25.0 m reached). It works by itself once 0890e2 is on `main`.
- Hatch covers are real covers over a hold now. Mended on the way: draught figures on one stern tower were mirrored; gaps in the car carrier's ramp that a wheel fell into.

**The water.** The project's own sea lies over the deck while it is under. As the deck comes up: a thin sheet that runs off as over a weir, falling water along her sides, wet steel that dries. Two meshes under 20,000 faces, two materials, keys only: no simulation, no cache. 0862's particle water was not used. Said once on the guide page: a picture, not a stability calculation.

**Measured (4-core test machine, no graphics card).** The PC-check line's film, one ship, load and four tugs: put down 2.4 s, Build 0.2 s, 1.1 ms a picture.

**Independent tester** (a subagent that did not write the code; 40 checks in `tests/test_ship_does_tester.py`): 12 held, 28 failed, 24 faults. The worst: a transporter drove out through the ship's side; tugs stood in her hull after a float-off; loads went through her house. All 40 pass now. Not changed: parts of a tug stay behind when only its empty is deleted by hand; the two hidden water objects stay in the project after Stop; a `roro` ship is closed behind her ramp, so cars are refused with the reason.

**Not tested:** the real app window with simulated clicks, Windows, a real imported STEP model as the load, a graphics card.

**Clip:** the float-on, 30 s, 800 × 450, in the private clips repository: `0890f/clip.mp4` (`tools/ship_clip.py`; about 7 s a picture on 4 cores).

**Runs:** five. Two were stopped by the next push. 52585854709 was red in 7 jobs: the tour's camera saw only 100 m, a stop's title was too long, the clash check had no two parts, the tour took too long (three van shapes made new; now one shape in three colours), a PC-check line stood in the wrong order; `test_library_keep.py` failed there too, which has nothing to do with this task and passes since. 52591670754 (the tester's faults mended) had three of the same and was stopped. **52600235917: every test green**, commit eb925070.
**Before queueing:** one conflict with `main`, only in the written list `tests/data/tour_dump_0585d3.json` (two tasks each added a tour stop): merge `main` once, `python3 tools/merge_train.py --settle`, and push that merge with `[full run]` (a settled merge gets no catch-up run); green, then queue.
**Model and effort:** Opus · High was right (solver for the way in, water, gangway).

# 0890f, round 2 (owner, 30 Dec 2026; in the same chat)

**His words:** "When the water first comes on the deck it comes through the middle of the deck. It should flow over from the sides. And a ship's hull and other objects should displace water."
1. **Merge `main` first** (six files clash: three lists, `__init__.py`, `blender/boats.py`, `core/boats/ship_parts/car_hull.py`).
2. **Water comes over the lowest edge first,** from outside in: a front with foam that runs over the deck from both sides (or from the stern, when she is trimmed), round the towers, timber and load, and meets in the middle. No water stands on the deck before a front has reached that place, none comes up through it. The sea's own surface is kept out of the space over a dry deck and inside her hull until then. The same backwards when she rises: it runs off to the edges, last from the middle and out of the scuppers.
3. **How fast:** from the height of the sea over the edge (say the rule and its source). At the film's usual speed the front is seen for some seconds.
4. **She pushes water away:** as she sinks, the water at her sides moves (a slow swell outwards, a dip where her deck goes under, eddies at the towers' corners, foam that drifts), as she rises it runs in under her. Tugs, towers and load each have their waterline with a wet band (0864a's, on `main` or its branch `claude/sharp-shannon-675uvx`). What goes further, for every object in the sea, is **1026**: name what you would need from it.
5. **Tests:** at 20 moments of the film, over the whole deck: water only where a front has come; never water inside the hull; the front starts at an edge. One that fails with today's code.
6. Seen by eye from the side, from above and at deck height, at the first second, half way and full; then **a new clip** with all three, to the clips repository under the same name. "WAITING FOR YOU:".

## Report 0890f, round 2 (30 Dec 2026)

**Built.** The sea comes in over her lowest edge as a front with foam, runs over the deck from both sides (from the stern when she is trimmed), round the towers, the timber and a load that stands on the plates, and meets in the middle. Before a front has reached a place the sea is kept under her plates there, and out of her hull. Coming up it is the other way round: off to the edges, the middle last, the rest out of the scuppers. In the example film the front starts at picture 146 and meets in the middle at about 300: 6 s at the film's usual speed.
- **How fast (the rule):** speed = √(g · h), h = the height of the sea over the plates at that place; timber slows it. It is the speed of a long wave in shallow water. The dam-break theory (Ritter 1892) gives twice that for the very tip on a smooth dry bed; measured tips are slower because of friction (Dressler 1952; Lauber and Hager 1998), so the simple long-wave speed was taken. That the height of the sea over the deck edge is the head to use is the usual way for water on ships' decks. **Only search results and summaries were read for this, not the papers' own numbers:** https://people.eng.unimelb.edu.au/imarusic/proceedings/20/720%20Paper.pdf , https://discovery-pp.ucl.ac.uk/10101632/1/Huang_1-s2.0-S0029801820305308-main.pdf , https://eprints.soton.ac.uk/424636 , https://arxiv.org/pdf/1308.0115 .
- **She pushes water away:** long waves run out from her sides as she sinks and in as she rises (worked out at Build on a coarse grid from the volume she pushes aside, at most 0.8 m high), eddies at the towers' corners, foam that drifts.
- **Wet band:** 0864a's now also on the tugs' hulls; the load had it; the ship and her towers have their own.
- **The second AI's points on the first clip:** the towlines go slack before they are let go; each shot says what it shows, also that it is the same moment again; the shots stand in the order of the film; the lift is seen from the side until the timber is out of the water.

**0864a must be on `main` first:** its finished branch (4a8c4a3dbe, green, waits for the owner's OK) is merged into this one, as the brief says.

**Tests:** `tests/test_ship_flood.py`, 9. `test_twenty_moments_of_a_film` looks at the sea as it is drawn at 20 pictures over the whole deck (no water before a front, none in the hull, the front starts at an edge) and, with the flood switched off as before this round, finds water in the deck's middle before any front. One fault found on the way and mended: a sea added after Build was taken metres too low.

**Measured (4-core test machine, no graphics card, the example film of 1571 pictures):** Build 7.7 s; one picture in the view about 125 ms, of which about 70 the flood and about 25 0864a's edge (31 ms with both off); the project 12.8 MB. So playing it in the view is slower than before.

**What 1026 should bring** (for every object in the sea): the outline at the waterline and the volume under it per picture for any object, one shared field of long waves they all push at (here: one per ship), one shared field of foam that drifts, and the sea kept out of any hollow hull. `core/ship_flood.swell` is one ship's version of the first two.

**Not done / not tested:** nobody else has tried this round (no independent tester); real app window; Windows; a graphics card. 0890d's new bulk carrier has hatches that the **Hatches open** step cannot open (it does not name them the way `MOVES-API.md` asks), so What's new says heavy-lift ships only.

**Clip:** `0890f/clip.mp4` in the private clips repository (30 Dec, 37.5 s, 800 × 450, 16 MB): the front from the side, on her deck and from above, then the load, the lift, the water that runs off. Looked through as stills, not as a running film.

**Runs:** two.
- 52825884864 (`[full run]`, ac1f620), red. One fault of this task: nine new hidden values were not marked in `tests/data/compat/fields.json` (mended, 7f852e0). Three pieces ran out of time; after one re-run the tour's piece 1 and the Windows install were green, `test_tour_clash_7[vehicle_ride]` was red again (179 and 170 s of 150).
- `vehicle_ride` is not slower through this task: 155 s here and 155 s on `main`, side by side on the web machine; 149 s with its whole file. On GitHub it took 249 and 277 s here, 102 to 147 s in three other tasks' runs. Probably the neighbour: this task's tour set moves it to another file, whose times are recorded under the old file's name, and in that piece it ran beside `test_video_labels.py`, which uses about 2.7 cores. Not proved. **For the lead:** its box of 150 s has no room left.
- 52847784751 (7f852e0) chose the full mode by itself, without the word in the message: two pieces red, both on time. `test_drag_is_no_slower_with_the_plan` (11.35 of 11.34) was green on the re-run. PC-check line `tour.make_3` stopped at its 10 minutes twice: every step in it took 1.75 x as long as in the run before (358 s there), so a slow machine, but the piece was nearly full and this task's tour set filled it further. Mended: part 2 of the tour's check takes some of part 3's stops (`TOUR_MAKE_ENDS` in `pccheck/lines/workspaces.py`); side by side on the web machine 316 and 343 s, both green, every stop in exactly one part.
- **No green full run yet.** The next one comes after his OK, when 0864a is on `main` and `main` is merged in: that merge needs a run anyway.
**Model and effort:** Opus · High was right (the front, the waves, the sea's own nodes).

# 0890f3 – Our ship beside a real one that goes down and comes up (31 Dec, lead; findings only)

**The owner on round 2 of the clip, 31 Dec:** "We should have chatgpt compare it with a real video of a semi submersible ship going down and up timelapse video."
**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Reads:** `tasks/CLIP-REVIEW.md`, "0890f" and "0890f, round 2" above, our clip `0890f/clip.mp4` in `Fresing-nl/fresing-render-clips` · **Writes:** `0890f/REAL-2nd.md` **there**, pushed alone to its `main` · no code

1. **Real films, at least three:** one from the side, one from above or the bridge, one time lapse of the whole way down and up. Look first where a film may be downloaded: Wikimedia Commons, and the US military's public picture service (heavy-lift ships that took naval ships and a radar platform on deck). Then watch where it stands: https://swzmaritime.nl/?p=14539 , https://www.marinelog.com/news/video-boka-vanguard-transports-carnival-vista-to-grand-bahama-shipyard , https://www.youtube.com/watch?v=e73YueH2Ox4 (seen in a search, not opened by the lead). No way round a page that does not allow downloading. **When you cannot see any film on your machine, say so at once** with "WAITING FOR YOU:" and which film he should attach to the chat; do not write from memory or from single photos.
2. **Which is which:** for each film ship, place, length, real time against film time (from a clock, waves, tugs, or say it cannot be known).
3. **Side by side, step by step,** with the time in both: deck still dry · first water on deck: where, over which edge, how wide a front · deck half under · only towers and bridge out · lowest · deck comes up: where first, how water runs off · dry. In stills, never by watching alone.
4. **What to look for:** level or trimmed and heeled, and how much · metres an hour · foam: where, how long it stays · colour of the water over the deck · eddies and calm water beside and behind her · wet band and dirt on towers and hull · water out of the sides when she pumps · waves on a sunk deck · tugs, lines, small boats, people · light. Which of it one sees at time-lapse speed only.
5. **What ours does otherwise,** at most twelve rows, worst first: time in our clip, time in the real one, what is different, how sure, what would mend it. Then what is right, and what our clip leaves out.
"READY FOR THE LEAD: 0890f3". The lead makes round 3 of it; 0890f lands with 1026d meanwhile only when he says so.

# 0890g – Random by use, on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for b and two of c – e · **Area:** use table for ships, the page (0836g's and 0883m's words; ships beside vehicles), Things around, starter set, tour, PC check, guide

Uses and places as rows: open sea, shipping lane, anchorage, wind farm, container port, car terminal, yard, river. Logical random with locks, own set-ups saved as `.frvehicle` or its ship twin. **Ships in the distance** for any sea background: a number, a seed, each on its own course, lit at night, next to nothing in cost. Twelve ready ships. 3,000 random ones pass a's checks; 40 pictures on one sheet, looked at one by one.

## Smooth surfaces: what 0910 found here (26 Dec 2026)

The shared kit is mended on `claude/determined-hypatia-0av7vm` (0910, lands after 0891b): **merge it in when it is on `main`**, change nothing in `kit.py` for it. The whole list: `tasks/0910/FOUND.md` there. `tests/test_smooth_kinds.py` then runs on GitHub: the first design of every kind may be 60 uneven at most.

- **0890b (and c – e, which use its hull):** the shine of HULL HULL jumps up to 33° (146 places on six ships; where: the list); then RADAR SCANNER (14°), PROPELLER HUB (6°), DOME (9°). Pieces over 20 m² were looked at for shine only, not cut every 20 mm.

---

# 0890e3 – Work ships 2, the rest: cutter dredger, backhoe dredger, production ship (brief 29 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** open – starts when 0890e2 is on `main` · **Branch:** the session's
0890e2's section above holds; sizes, sources and an idea for the shared hull stand in `tasks/layout/0890e2.md`. **One ship fills a session:** build one, page, stop for his look, then the next in a new session ("continue task 0890e3"). Order: cutter dredger, backhoe dredger on a pontoon with legs, production ship. The hopper dredger is the measure for how close one can go. Loads count where they are (0890d's way in `SHIP-API.md`). The four lines of `tasks/OWNER-PAGES.md` say "ONE of the three".

# 0890i – More ships: cargo and inland (owner 29 Dec: "Later more kinds of ships, and different types of inland ships") – brief when it starts (lead)

**Later, after 0890g.** Kinds to pick from, for a page of simple drawings first: **inland** – push boat with 2, 4 and 6 barges, coupled pair, inland tanker, tank ship for gas, container ship of 110 and 135 m, car carrier, self-unloader with belt, river cruise ship, ferry across the river, small canal ship (38 m), bunker boat, floating crane, police and survey boats (as far as 0892 has none) · **sea** – car carrier, roll-on ferry, cruise ship, reefer, cement carrier, livestock carrier, heavy-lift ship with cranes, coaster with one crane, self-unloading bulk carrier, liquid gas with balls or membrane, ice breaker, research ship, training ship.

# 0890e4 – Backhoe dredger · 0890e5 – Offshore production ship (31 Dec, lead; out of 0890e3, so that they need not wait for the cutter)

**Who:** second AI, one chat a ship · **Model:** GPT-6.3 Astra · High · **Branch:** `task/0890e4-backhoe`, `task/0890e5-production-ship`, from `main` with `claude/trusting-clarke-1jattx` (the cutter: her shared pieces and lessons) and `task/1023g-checker-better` (the checker) merged in · **Area:** new files of your own beside the hopper dredger's, your line in the list of ships, tests, `tasks/layout/<task>.md`. Not in the menus (0890g). Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
**Read:** 0890e2's and 0890e3's parts above with the owner's words, `SHIP-API.md`, `tasks/layout/0890e2.md`; **the build list: `tasks/1024/h/REF.md` (e4), `tasks/1024/i/REF.md` (e5).**
1. **First what would stop her working** (the reading's first part), then its ten rows that make her known at once, then the list from the top. Say how many of the rows are done.
2. **e4:** three sizes; three legs that really carry and walk; one scoop of 34 s and one step to the next place as moves with sliders; the barge beside her fills. **e5:** three sets of proportions with what goes together; tower or side balcony for the risers; every pipe of the process goes from somewhere to somewhere; flare, offloading reel, helicopter deck.
3. Loads count where they are; she floats at the line the sums give; limits and levels as the hopper's.
4. The checker at every pose: no row without its reason.
5. **Page** `tasks/0890_page/<e4 or e5>/` with the four lines of `tasks/OWNER-PAGES.md`: whole from three sides, eye height on deck, ten places from 3 m, day and dusk, a photo link below each; an agent that did not build her compares.
One `[full run]`, "READY FOR THE LEAD: 0890e4 / 0890e5". Queued after his OK.
