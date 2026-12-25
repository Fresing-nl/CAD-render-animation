# 0884 – Trailers you put together, that steer and move (0884a – n, p)

**Started by:** owner, 25 Dec 2026, his answer to 0836d1's twenty trailers · **Sister of:** `tasks/0883-trucks-you-put-together.md` (same frame, same page, same rules)
**Order:** **b** and **p** now · **a** when `tasks/0883/TRUCK-API.md` is on `main` · **d, e, f, g, h, i, j, k, l, n** when a's note `tasks/0884/TRAILER-API.md` is on `main` · **c** after b · **m** last
**Not:** trucks (0883) · self-propelled modules (0889, they use b's steering) · the shapes of boats (0837c)

## What the owner said

> "I want all the designs. And more designs, like boat transportation trailers. More realistic. Resizable configurations. And also very much configurable, a wide set. And this should be multiple tasks. And everything should work with a trailer randomizer and be logical, and let the user make their own configurations and also save them. Think of the different things I said for the trucks. And animated, and trailer steering for the configurations that fit this. And other animations. Vehicles should have simple and detailed versions. Think of close in view, traffic vehicles and such (the same for other vehicles)."

(Spelling put right by the lead, nothing else.)

| Wish | Part |
| --- | --- |
| All twenty | 0836d1 lands them as they are; e – h make them freely sizeable |
| More kinds, boats | g, h, i; what exists: p |
| More realistic | d (everything under the bed), e – i |
| Resizable, configurable | a |
| Trailer steering | b (how), c (in the app) |
| Other animations | j |
| Loads | k |
| Randomizer | l |
| Own configurations, saved | m |
| Simple and detailed | **0885**, for every vehicle |

## Where it stands today (lead, from the code)

- 0836d1: ten kinds, two designs each, each at one length; the choices are legs, container, tipped, ramps, pulled out. Good base: right sizes from makers' sheets, moving parts already named with their hinge.
- `core/drive_trailer.py`: a semi, a drawbar trailer, a centre-axle trailer and a car trailer follow rightly, one or two behind each other, and say when they fold. **But every axle of a trailer is set to "does not steer"** (`units`, `steer=0.0`): a pole trailer or a heavy module cuts a bend as if its wheels were stiff.
- Nothing couples a trailer in the app yet (0847f, point 1, comes here as c).

## Rules for every part

1. The rules of 0883 ("Rules for every part") and of 0836 hold: sizes from real ones with links, our own badge and lamps, a module per file, sizes are numbers with a step, never a stretched mesh.
2. **Four levels of detail** by 0885's table: Close-up, Normal, Traffic, Far.
3. Whatever moves in reality is a part with its hinge, its limits and a plain name, so j can move it and the user can too.
4. Over the legal size only with "Wide or long load", which brings its boards, flags and beacons.
5. **Depth** (owner, 25 Dec) by the rule in `tasks/0885-simple-and-detailed-vehicles.md`: posts, rails, frames, locks, boards and lamps are pieces with their own thickness in front of and behind each other; under the bed one sees springs, axles, tanks and pipes.
6. Pictures for his OK before the `[full run]`: each kind once on a truck that suits it, once alone on its legs, one at three lengths, one close-up under the bed.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | Which real trailers there are: sizes, ranges, steering | Opus · Medium | **now** | – |
| **b** | Trailer steering, the core | Opus · High | **now** | – |
| **a** | The frame: a trailer from modules, and what fits | Opus · High | 0883a's note on `main` | – |
| **c** | In the app: couple, drive, steer, reverse | Opus · High | b (0847b, 0847g: from their finished branches) | clip |
| **d** | Chassis, axles, legs, hoses, lamps in detail | Opus · Medium | a's note | pictures |
| **e** | Bodies 1: closed | Opus · Medium | a's note, p | pictures |
| **f** | Bodies 2: flat, containers, tippers, tanks | Opus · Medium | a's note, p | pictures |
| **g** | Heavy and long: low loaders, extendable, modules, blades, cable drums | Opus · High | a's note, p | pictures |
| **n** | **Wind turbines on the road: blades, towers, nacelle, hub** (split from g, owner 25 Dec) | Opus · High | a's note, p | pictures |
| **h** | Boats and vehicles as the load | Opus · Medium | a's note, p | pictures |
| **i** | Drawbar trailers, and small ones behind cars and vans (0836d2) | Opus · Medium | a's note, p | pictures |
| **j** | Ready moves: doors, ramps, tipping, uncoupling … for trailers and trucks | Opus · Medium | a's note; lands after two of e – h | clip |
| **k** | Loads and lashing; "which trailer for my machine?" | Opus · Medium | a's note | pictures |
| **l** | The trailer randomizer, alone and behind a truck that fits | Opus · Medium | a's note; lands after 0883l | line-up |
| **m** | On the page: put a combination together, save it as mine | Opus · Medium | 0883m | screenshots |

---

# 0884p – Which real trailers there are

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Area:** `tasks/0884/REF-trailers.md` only (findings, `[skip ci]` pushes to `main`)

For every kind named under e – i: two or three real ones with a link to the maker's sheet; length, width, bed height, axle count, wheelbase and spacing **with the range and steps they are sold in**; king pin place, coupling height, swing at the front; what moves and how far; which axles steer, how, how many degrees; what they carry and which truck pulls them. Say for each number: opened, or only from a search.
Also: what is missing in e – i that one sees often on European roads, quays, yards and wind or cable sites; which of them are too rare to make. One table per part, so each worker reads only his own. **Early on `main`,** part by part: g and h first.
**Not:** pictures in the repository, our designs, code.

# 0884b – Trailer steering, the core

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start
**Area:** `core/drive_trailer.py`, `core/drive_car.py` only by additions, tests, a section in `tasks/0846/CORE-API.md`. No Blender.

1. **Kinds of steering,** each with its limits and what it does in reverse:
   - **stiff**, as today;
   - **follows by itself** (the last axle turns like a castor; locked in reverse and above a speed);
   - **led by the king pin** (rods or hydraulics: the axles turn with the angle to the truck, a ratio per axle, so all wheels roll about one point);
   - **turning bogie** (pole and blade trailers: the whole rear group turns under the load);
   - **every line steers** (heavy modules: each line its own angle about one point; crab where it is made for it);
   - **by hand** (the rear steered from outside or by remote, a curve over the way, on top of the others).
2. A drawbar trailer's front axle stays as it is; its rear axles may steer too. One or two trailers, a jeep dolly in between.
3. **Out:** the angle and rolling of every wheel (`wheels`), the swept width of the whole train, how far the tail swings out, whether it folds or jams; the sentence when a bend is too tight, and what would help.
4. **Reversing on purpose:** a way given for the **trailer** (its rear goes to the dock) → what the truck must do, within its steering; "cannot be done from here, start 6 m further back" in words. One trailer on a fifth wheel and one centre-axle trailer; two behind each other: said that it is not offered.
5. **Older drives stay to the bit:** today's trailers without a steering kind give the same tracks.

**Prove it:** all wheels roll without sliding for "led" and "every line" within 0.5° in a steady bend; the EU turning ring (12.50 / 5.30 m) with a steered and a stiff semi-trailer; one published swept path of a steered trailer, with its link, or say that none was found; random drives by an **independent tester** (yes: a solver, wrong results are hard to see).

# 0884a – The frame: a trailer from modules, and what fits

**Who:** worker · **Model:** Opus · effort High · **Status:** done (25 Dec), full run green
**Starts from:** 0883a's branch, 0836d1's when it is not on `main` yet · **Area:** `core/vehicles/semis.py` → `trailer_frame.py`, `trailer_space.py`, additions to `spec.py` agreed with 0883a's note, tests, `tasks/0884/TRAILER-API.md` (**early, `[skip ci]`**: nine tasks wait for it)

1. **Modules:** coupling (king pin, drawbar, ball, eye; heights) · front (straight, goose neck, detachable neck) · frame (length, bed height, one or two steps, extendable by 1 – 3 pulls, widening) · axles (1 to 20 lines, spacing, twin or wide tyres, lifting, **steering kind of b**) · legs · body or bed · things on it (pallet box, spare wheel, skirts, ramps, tail lift, winch, headboard, stakes) · load · lamps · paint.
2. **What belongs together:** load and length give the number of axles; king pin, axles and bed stay where real ones have them; the neck clears the truck's frame and its swing the cab; a second trailer needs a hook or a fifth wheel; **the whole combination** with 0883a's truck: length, turning, height. Also the long Dutch combinations up to 25.25 m (rules read at the source, RDW) as a tick of its own.
3. **Shared parts,** as 0883a: one wheel, one axle, one post, repeated; a trailer twice as long costs hardly more.
4. The twenty of 0836d1 come in as **starting set-ups of this frame:** each must come out as it is today from the module choices (sizes within 10 mm), and then be freely changed.
5. Moving parts keep their names in every length; steering axles are ready for 0847's rig with a second leader for the rear (RIG-API section 5).

**Independent tester (yes):** 10,000 random texts: nothing inside another part, each refusal a sentence, saved ones read back the same.

### Report (0884a, 25 Dec 2026)

**Result: a trailer is put together from modules, and the app says what fits.** Coupling (king pin, turning drawbar, stiff drawbar, ball), 7 fronts, 14 frames, 1 – 20 lines of axles (four kinds of axle, 6 ways of steering), 7 kinds of legs, 17 things on it, bodies, loads and lamps; every size is a number with a step. The frame and the note `TRAILER-API.md` are what 0884d – l and n build on (on `main` since the afternoon).

**What there is now**
- **The twenty of 0836d1 are starting set-ups** of this frame. 49 states of them (all twenty; pulled out, tipped, legs up …) against 0836d1's own numbers: length, width, height, king pin and axles all within 10 mm (`tests/data/trailers_0836d1.json`). Two new starts, not offered yet: a link trailer and a dolly.
- **What belongs together is worked out:** load and length give the axles (a heavier load adds lines), legs, wheels, neck and boxes keep their room, a refusal is a sentence, and what gives way is said. A permit is never ticked for weight, and goes off again with the frame that brought it.
- **Behind a truck and behind another trailer:** height of the coupling, the front's swing against the cab or the first body, the rear end against legs and neck, 0.80 m at a drawbar, what rests on the truck, the dolly and the link trailer. All starts that go behind the long-distance tractor, a town truck, a dolly and a link trailer were laid in the bend at 0, ±35 and 60°: nothing deeper than 5 cm in anything, but for the pole trailer's neck behind an open link trailer (9 cm in a lamp's arm).
- **Long combinations** up to 25.25 m, 60 t and three vehicles are a tick of their own.
- **Shared parts:** wheels, axles, mudguards and stakes are one shape, repeated. Measured on the heavy modules: 16 axle lines (over 11 m longer) need at most one shape more than 8 lines, and less than 1.35 x the triangles.
- **Moving parts keep their names** in every length (legs, dolly with its whole axle, ramps, tail lift, doors, tailgate, tipping body, turning beams, neck that comes off). Steering lines are given as `core/drive_trailer.py` asks (0884b).

Pictures: `tasks/0884/img/0884a-on-a-truck.jpg`, `-alone.jpg`, `-lengths-and-under.jpg`, `-combinations.jpg`.

**Changed in 0883a's files** (its tests pass): `modular.py` (`Frame.drawn`, `stays`, `keep_long`, what gave way unsaid is said, answers are copies), `spec.py` (whole numbers for steps of 1, long combinations, a trailer's own faults count behind a truck, a missing coupling is named), `truck_space.py` (a put-together trailer gives its own swing and gap), `truck_frame.py`, `assembly.py`, `bake.py`, `blender/vehicles.py`, `blender/vehicle_pieces.py`.

**The independent tester** (a subagent that did not write the code) tried 8,888 random texts by clicks, 19,482 damaged texts and 2,208 trailers part against part, and found 17 kinds of faults. The worst: no drawbar trailer could go behind any truck; a link trailer's box covered its own fifth wheel; a truck with a permit took a trailer without a coupling; some loads would have tipped the trailer back. Its 42 tests all failed then and pass now (`tests/test_trailer_tester.py`). I changed three of them (08b, 08c, 08d), because they took an automatic weight for a load: **an automatic weight is what a trailer may carry; only a load or a chosen weight is held against the truck and the 60 t.**

**The 10,000 random texts of the brief**, after these repairs, on the 4-core web machine:
- choices, refusals, saving and reading back: **28,801** new texts (108,000 choices taken, 36,000 refused with a sentence): no crash, none with a fault left in it, every one read back the same;
- part against part: **7,461**, not 10,000 (it is slow), at the light level: wheels, legs, load and what hangs on it against the rest, over 3 cm. Three faults came out and two are repaired (a spare wheel under a container frame; the cooler's tank under a narrow bed). Left: the two in the list below, one container lock in a tyre (1 of 7,461) and a hook in the middle beam of the heavy modules (2).

**Left open**
- **The rules of the long Dutch combinations were not read at the source:** RDW's and the Staatscourant's pages could not be opened from here; 25.25 m, 60 t and three vehicles come from a search's extracts.
- All tractors so far have two axles and carry 8 – 10.5 t; heavy and deep trailers go behind them empty. Loaded they are refused until 0883c's heavy tractors are there.
- A 40 ft container's front rail lies in the frame's neck (it needs the tunnel in the container's floor: 0884f); a ram pulled up goes into the goose neck's arm (0884d).
- Pulling out is a choice, not a hinge: tubes that slide in one another are 0884g's.
- **For the lead, a fault in the merge tools (not repaired here):** a merge of `main` hung for 6 minutes at full load until I stopped it. `tests/data/compat/fields.json` + two common ancestors: git first merges the ancestors, that gives a file with both texts in it, and `merge_files` in `tools/merge_train.py` never ends on it. Way round: `echo "tests/data/compat/fields.json -merge" > .git/info/attributes`, merge, take that file out again, settle the list with `shared_lists.merge_fields` from one real ancestor, check with `tools/compat_fields.py`. The train could hang on it too.
- Tested on the 4-core web machine; not looked at on the owner's PC.

**Model:** Opus · High was right (many rules that pull at each other). One subagent: the tester. **Runs:** three short runs while building (each stopped by my next push), one `[full run]`, green at the first try (51820110574, 179 jobs, 16.3 min).

# 0884c – In the app: couple, drive, steer, reverse

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for b · **Takes over point 1 of 0847f** · **Area:** new `core/vehicle_combos.py`, `blender/vehicle_combos.py`, rows in 4 Motion > Drive along a path

1. **Couple** with a click, or by driving under it: heights are checked, legs go up, hoses and cables hang between truck and trailer and follow without cutting through the cab. **Uncouple** leaves it standing on its legs. Works for the app's own vehicles and for an imported model with a coupling set (RIG-API).
2. On a path the trailer comes along by itself: every wheel turns and steers as b says, on the ground and over bumps as the truck does (0847c, d).
3. **Rear steering by hand:** a curve on the time line, or live while driving with keys or controller.
4. **Back it in:** draw the way for the trailer's rear, or click a dock; the truck's way is worked out, with the word when it cannot be.
5. **Show the room it needs:** the swept area as a coloured band on the ground, wheels and overhang apart, red where it meets something. Useful for a real transport check; says that it is no approval.
6. Nothing in Python while playing. Clip for his OK: a pole trailer round a tight corner, stiff and steered beside each other, then a semi-trailer backed to a dock.

# 0884d – Under the bed: chassis, axles, legs, hoses, lamps

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note · **Area:** `core/vehicles/trailer_parts.py`, `trailer_chassis/`

What one sees close by and in low camera angles: beams with cut-outs and welds, cross members, king pin plate, landing legs with crank, gearbox and feet, axles with air bellows, arms, dampers, brake cylinders, discs or drums; steering rods, turntables and hydraulics for the steered kinds; valves, pipes, cable loops, coupling heads with their covers; underrun bar, side guards, mud flaps, lashing rings and rails, marker boards, reflecting tape, plates, tool and pallet boxes, wheel chocks, spare wheel winch. Pictures: a low camera under three trailers.

# 0884e, f – Bodies · 0884g – Heavy and long · 0884h – Boats and vehicles · 0884i – Drawbar and small

**Who:** one worker each · **Status:** wait for a's note and p's table · **Area:** `core/vehicles/trailer_bodies/<name>.py`, one file per body, found by itself; per part one file of shared tools

Each kind: the lengths, heights and widths it is sold in, two or three looks (new, older, another country), open and closed, empty and loaded, inside when it opens. **The twenty of 0836d1 are made freely sizeable here,** each by the part it belongs to.

| Part | Kinds |
| --- | --- |
| **e** closed | curtain side: standard, high volume, with drop boards, sliding roof, coil well · box: smooth, ribbed, double deck, furniture · refrigerated: 1 – 3 axles, one or two rooms, tail lift · livestock · walking floor |
| **f** open and bulk | flat bed with stakes, with a low deck · containers 20 – 45 ft, extendable, swap bodies, **side loader with its own cranes** · tippers: round, box, three-way · tanks: fuel, food, chemicals, gas · silo lying, silo that tips · timber · steel coils · glass and concrete walls carried upright inside |
| **g** heavy and long | low loader with ramps, with detachable neck, with wells for wheels and boom, widening · deep bed · extendable flat 1 – 3 pulls · pole trailer · modules from 4 to 20 lines, two side by side, with deep bed or girder frame · jeep dolly · **cable-drum trailer**, one to three drums that turn · pipe and pile carrier. **Everything for wind turbines is part n** (25 Dec) |
| **h** boats and vehicles | **boats:** road trailer with adjustable arms and pads for motor boats, with a keel well for sailing boats, extendable for large yachts, **yard trailer with hydraulic arms** that lowers itself and drives under the boat, slipway trailer that goes into the water, RIB and work-boat trailer · cars: open transporter on two decks as truck + trailer and as semi-trailer, closed one · trucks and buses, machines on a machine trailer |
| **i** drawbar, small | two- and three-axle drawbar and centre-axle trailers with e's and f's bodies for a truck · behind cars and vans: open box, flat, closed box, car trailer, small excavator, boat 4 – 9 m, motorcycles, horses, cable drum, generator, light tower, compressor, site hut, caravan · farm: tipper, bale, tank |

**g and h, exactly:** the arms, pads and adapters fit the load by themselves: 0837c's boats, a hull the user imported, a blade or a tube of a given size. A boat stands on its keel, the pads carry its sides.

### Report (0884g, 25 Dec 2026)

**Result: heavy and long trailers, nineteen starts, every size free within what is really built.** They wait for the owner's OK on the pictures and are not offered in the app before that.

**What there is now**
- **Low loaders (5):** with a well for a digger's arm and folding ramps · with its wheels in the floor · a deep bed that pulls out, with a neck that comes off · the same with a bogie before the bed · open at the sides for diggers.
- **Long (4):** a flat bed that pulls out one to three times (13.6 to about 40 m; the tubes slide in one another and still overlap at every length) · a dolly that steers itself with nothing between, for poles and for a concrete beam · a flat bed for pipes and piles.
- **Heavy modules (6):** 2 – 20 lines, one row or two side by side · with a tank, a deep bed or a long beam between two groups · the load between two girders · a jeep dolly, behind which another trailer goes.
- **Cable drums (4):** one drum on arms that lower it to the ground (two sizes) · three drums on a low loader · two between modules. Drums turn.
- **The load decides:** saddles, arms, girders and the gap between two groups fit the load that is chosen; more tonnes give more lines; too much is refused with the reason.
- **Looks:** most frames in a new and an older way of building, the low loaders also as in America.
- **For j, h and c:** every moving part has a hinge, limits and a plain name; `tasks/0884/TRAILER-API.md`, "Heavy and long".

Pictures: `tasks/0884/img/0884g-1-low.jpg` … `0884g-7-grey.jpg`, made by `tasks/0884/heavy_pictures.py`. Sizes: `tasks/0884/REF-trailers.md`, part g (makers' sheets).

**The independent tester** (a subagent that did not write the code) wrote 101 tests and found eighteen kinds of faults, all mended but one small one of 0884a's (a well in the frame can change the number of axles without saying so); its tests stay (`tests/test_trailer_heavy_tester.py`). The worst: girders without front lines crashed; a long tube reached into the truck's cab; the jeep dolly did not fit before the trailers it is made for; loads stood in the air between the cross bars (the bars now lie under the load's feet); a narrow drum hung beside its arms; first wheels under the neck of a short low loader. What cannot be is now refused in a sentence.

**Changed in 0884a's files:** `trailer_frame.py`, `trailer_space.py` (lines side by side, a load that is the frame, a load on a shaft), `axles.py` (plainer wheels where there are many), and the lines 0884n changed too, copied as they are there (`fronts.py`, `kit.py`, `parts.py`, `assembly.py`, `bake.py`, `truck_space.py`, `blender/vehicles.py`, its 8 x 4 tractor). Where 0884n went on after that, whoever lands second settles a few lines in `axles.py`, `trailer_frame.py` and `trailer_space.py`: both sides' lines stay.

**Left open**
- Modules one and a half rows wide are not made (rare).
- Up to 14 lines at each end of a girder frame; the largest real ones have 20.
- Wheels and frames are drawn, not calculated: tonnes per axle are, bending and tipping over are not.
- No page and no driving yet (0884b, c, j).
- Tested on the 4-core web machine; not looked at on the owner's PC.

**Model:** Opus · High was right (new shapes, rules that pull at each other). One subagent: the independent tester. **Runs on GitHub:** so far only runs while building; the one `[full run]` comes after the owner's OK.

**For all of e – i (owner, 25 Dec, evening):** doors and other things are placed by 0893a's way (`tasks/0893/PLACES-API.md`, when it is there) · every page shows all options · **e** also makes the **race team's semi-trailer** (two decks, workshop, awning, office, side that slides out; the rigid truck: 0893b) and the **tarpaulin roof and cover that slide together** (0893b's pieces) · **f** takes its timber pile from 0893c · **h** builds its car transporters from 0894c's deck kit (`core/vehicles/car_decks.py`) with its places by `tasks/0895/SLOTS-API.md`; h starts with boats until 0894c is there.

# 0884n – Wind turbines on the road

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for a's note · **Area:** `core/vehicles/trailer_bodies/wind_<name>.py`, new `core/vehicles/wind_loads.py`; sizes: `tasks/0884/REF-trailers.md`, "Pole, blade and tower"
**Owner, 25 Dec:** "Also special trailers for windmill transportation and windmill blades." Split from g, so it gets a session of its own.

1. **Three blade carriers, all quite different, all made:** the **flat one that pulls out** (4 – 5 pulls, for blades to about 85 m) · **root on a neck dolly, tip on a self-steering dolly**, the blade itself is the beam · the **blade lifter** on modules, root clamped, blade raised up to 60° and turned about its own axis, for villages and bends. Behind a truck, the lifter also on 0889's self-propelled modules.
2. **Towers:** a pair of adapters that clamp the flanges, front one on the truck or a jeep dolly, rear one on modules, the tube is the frame; also a tower section low on a deep bed. Adapters fit flanges by the numbers in REF.
3. **Nacelle, hub, generator, transformer, foundation ring:** on low loaders and modules of g with their own frames; crane counterweights and boom parts that come along to a wind farm.
4. **The loads, made from numbers:** blade (length 40 – 115 m, root, widest place, bend and twist; lightning tip, root bolts, covers), tower sections (length, two diameters, flanges, door, ladder inside), nacelle, hub with and without its cover. Our own shapes, no maker's. **The user's own blade or tube fits too:** root and flange are found, length and pulls follow.
5. **A whole transport as one choice:** truck, carrier, load, boards, flags, beacons, escort cars front and rear; a convoy with a day's parts for one turbine.
6. Moving parts named for j: pull out, lift, turn the blade, lean, adapters open, rear steered by hand; c drives it. Limits: raised blade against the wind and the bend are not calculated; the page says so.

**Pictures for his OK:** each carrier with its load from the side and the front corner, close at the root clamp and at the tip dolly, the lifter at 0°, 30° and 60°, three blade lengths under each other, one convoy, the grey picture.

# 0884j – Ready moves, for trailers and trucks

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note; lands after two of e – h · **Area:** new `core/vehicle_moves.py`, `blender/vehicle_moves.py`, a step in 6 Animation

1. **A list of what this vehicle can do,** read from its moving parts, each a button and a slider (a lead motion): curtain open, doors, tail lift, ramps, stakes, legs, air springs up and down, lifting axle, tip, neck off and on, pull out, widen, arms and pads, blade up, drum turns, container on and off, hook lift, skip loader, mixer drum, crane of 0883j, outriggers; for vans (0887): sliding door, rear doors to 180° and 270°, tailgate, step, wheelchair ramp and lift.
2. **Ready sequences** made of ordinary steps that can be changed afterwards: couple and drive off · back in, uncouple, drive away · tip and drive on (the heap from 0861's soil where it is on) · open the curtain, unload pallets · low loader: neck off, machine drives on, neck on · container set down by the side loader · **boat: yard trailer drives under, lifts, takes it away; slipway trailer goes into the water until the boat floats (0840b)** · blade round a corner with the root lifted.
3. Drops onto the time line as every step (`steps.OnTimeLine`), stops at limits, says what is in the way (a ramp into the ground, a door into a wall).
4. Works for a street too: "delivery" on a chosen trailer only, the rest stand or drive. Clip for his OK: three sequences.

# 0884k – Loads and lashing; which trailer for my machine?

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note · **Area:** new `core/vehicles/loads.py`, `blender/vehicle_loads.py`

1. Loads that suit the bed, by its size: pallets, crates, coils, pipes, beams, timber, big bags, containers, drums, machines, tower sections, boats, cars; full, half, empty.
2. **The user's own model on a trailer:** pick it, "Put on a trailer": it stands on the bed at the right place, wheels or skids on the floor, load over the axles.
3. **Which trailer?** From length, width, height and weight of the model: three that fit, with why, the size of the whole transport, what is over the legal size and so needs a permit. An estimate for the picture, not a transport plan: the page says so.
4. Lashing by itself: chains and straps from ring to ring over or round the load, with tensioners, corner guards, nets, tarpaulin; overhang boards and flags.

# 0884l – The trailer randomizer

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note; lands after 0883l · **Area:** new `core/vehicles/trailer_uses.py`

As 0883l, **from what it is for:** about 25 uses with their kinds, lengths, axles, steering, things, load, paint, wear, how often and where. Alone (parked on its legs, in rows) or **behind a truck that fits:** heavy modules never behind a town truck, a blade with its escort vehicle, long combinations only where allowed. Places as 0883l, plus marina, shipyard, farm. Hold, lock, shuffle, seed; 10,000 random combinations pass a's checks; 60 pictures on a sheet looked at one by one, odd ones mended.

# 0884m – On the page: put a combination together, save it as mine

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for 0883m · **Area:** additions to 0883m's page and `.frvehicle`

Groups for a trailer: Kind · Length and bed · Axles and steering · Front · Things · Load · Paint · Condition. **Truck and trailer side by side as one combination:** add, swap or take off a trailer; what does not fit is grey with its sentence. The bend it needs is drawn from above in a small picture. Random for the truck, the trailer or both, with locks. **Save as mine** for a trailer or the whole combination, with loads and moves; Mine / Department / Company. Starter set: twenty from 0836d1 and ten combinations he approves.
