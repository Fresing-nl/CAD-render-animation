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

**Who:** worker · **Model:** Opus · effort High · **Status:** done (25 Dec 2026)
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

## Report 0884b (25 Dec 2026)

**Core only, no Blender: nothing to see in the app yet** – 0884c puts it there. Hand-over note: `tasks/0846/CORE-API.md`, "Trailers that
steer"; module notes: `tasks/layout/0884b.md`. No version.

**What there is**
- Steering kinds: follows by itself, led by the king pin, turning bogie, every line (with crab), by hand; stiff as before. Also a trailer's
  rear axles behind a drawbar, a jeep dolly, a dolly between two semi-trailers, heavy modules on a bar.
- `drive_car.wheels` gives angle and rolling of every wheel; new `core/drive_swept.py` = the strip the whole train needs, the strip under the
  wheels, how far each tail swings; sentences for folding, axles at their end, a bend too tight and what would help.
- New `core/drive_back.py`: a dock or a drawn way for the trailer's rear → the truck's drive, driven with its own steering; "start N m further
  back"; two trailers and drawbar trailers refused in a sentence.

**Proof** (4-core web machine)

| What | Result |
| --- | --- |
| Wheels roll in a steady bend, led and every line | within 0.5° at every wheel (into and out of a bend up to 1 – 3°) |
| EU ring 12.50 / 5.30 m, stiff · last axle follows · led | fits; strip 7.16 · 6.47 · 5.59 m |
| Published, [Jujnovich and Cebon 2002](https://hvttforum.org/wp-content/uploads/2019/11/Comparative-Performance-Of-Semi-Trailer-Steering-Systems-Jujnovich.pdf), corner of 11.25 m: fixed · self-steer · led | theirs 5.2 · 4.9 · 4.6 m, ours 5.3 · 5.0 · 4.7 m; full circle theirs 6.3 · 5.9 · 5.0, ours 6.4 · 5.8 · 5.2 |
| – turning bogie, full circle | 3.8 m both (without the tail outside the front wheels' path) |
| A real 40 t truck in the ring, [measured 2008](https://hvttforum.org/wp-content/uploads/2019/11/IMPLEMENTATION-OF-ACTIVE-REAR-STEERING-OF-A-TRACTOR-SEMI-TRAILER-Jujnovich.pdf), led | theirs 5.45 m, ours 5.48 m. The truck's own sizes are not in the paper: worked out from another of its numbers |
| Trailers without steering against `main` | the same to the bit (the tester: 2,551 random runs) |
| Reversing to a dock | the tester: 407 of 434 random docks accepted, all within 10 cm and 1° when played at 24, 25 or 60 frames a second |

**Independent tester** (subagent, own no-slip solver, 1000 steps a second, ground painted in squares): ten points, its tests are
`tests/test_drive_trailer_steer_break.py`. Repaired: a landing between two frames dropped in silence · the strip metres too wide after 3/4 of a ring ·
led axles flipping when the hitch lies too far ahead (refused now) · a line beside the stiff axles (refused) · a crash of `swept` · 22 wrong
inputs without a sentence · a drawn way measured beside the wrong line. By my own tests: heavy modules jammed far from the origin.

**Left open**
- "No way was found": the search tries smooth ways only. Close beside a dock at 70 – 90° a driver who first swings wide can still do it
  (4 of 60 random docks got this answer; the tester found a way in the six it searched); "N m further back" is sometimes a few metres more than needed.
- An edited reversing stretch cannot be told from a good one: 0884c works the reversing out again after each change of it.
- An axle that follows by itself cannot be steered by hand; real ones with a reversing cylinder (REF-trailers.md) can, up to 10 km/h.
- A bogie that turns freely, not led by the king pin, swings its tail less (published 0.68 m, ours 1.2 m).
- hvttforum.org was added to the environment "CAD-render-animation" (owner's OK on the card) to read the two papers.

**Model:** Opus · High was right (new solver, two of its parts done twice). **Runs:** one full run
(51807243986, 179 of 180 jobs green at the first try; one runner hung on fetching the repository before any test, that job run again).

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

**Who:** worker · **Model:** Opus · effort High · **Status:** done (26 Dec 2026) · **Takes over point 1 of 0847f** · **Area:** new `core/vehicle_combos.py`, `blender/vehicle_combos.py`, rows in 4 Motion > Drive along a path

1. **Couple** with a click, or by driving under it: heights are checked, legs go up, hoses and cables hang between truck and trailer and follow without cutting through the cab. **Uncouple** leaves it standing on its legs. Works for the app's own vehicles and for an imported model with a coupling set (RIG-API).
2. On a path the trailer comes along by itself: every wheel turns and steers as b says, on the ground and over bumps as the truck does (0847c, d).
3. **Rear steering by hand:** a curve on the time line, or live while driving with keys or controller.
4. **Back it in:** draw the way for the trailer's rear, or click a dock; the truck's way is worked out, with the word when it cannot be.
5. **Show the room it needs:** the swept area as a coloured band on the ground, wheels and overhang apart, red where it meets something. Useful for a real transport check; says that it is no approval.
6. Nothing in Python while playing. Clip for his OK: a pole trailer round a tight corner, stiff and steered beside each other, then a semi-trailer backed to a dock.

### Report (0884c, 26 Dec 2026)

**Clip approved by the owner, 26 Dec:** `tasks/0884/trailer_clip.mp4` (35 s; made by `tasks/0884/make_trailer_clip.py`). Hand-over note: `tasks/0884/COMBO-API.md`;
modules: `tasks/layout/0884c.md`; what a vehicle's text got more: `tasks/0847/RIG-API.md`, `tasks/0846/APP-API.md`.

**What the owner sees** (4 Motion > Drive along a path > Trailer): Couple by a click or by driving under it, legs up, hoses that hang and follow; Uncouple; fetch a
trailer; what a path does where it ends (stays on, put down, couple one); axles as built / straight / led / by hand (points in the panel, Q and E while driving);
Back it in (dock clicked or way drawn, else a sentence); the strip of room, red where it meets something, "no approval". App vehicles and imported ones.

**Measured** (4-core web machine, no graphics card)

| What | Result |
| --- | --- |
| 16 m pole trailer, 11 m bend: axles straight · steered | 8.57 m, meets a post · 6.83 m, meets nothing |
| Backed to a dock | 9 cm in front of the wall, 0 cm beside the middle, 0.0° |
| King pin on the coupling, every picture | within 0.01 mm |
| Build of the three films | 0.7 – 2.7 s; the way back worked out in 0.2 – 0.4 s |
| Driving live, truck and an eight-axle trailer with all wheels turning (27 Dec) | 6.3 ms a picture; nothing in Python while playing |
| – its wheels live against the film, after 27 m with a bend | rolled within 0.5 %, steering within 0.01°, king pin within 1 mm |

**Independent tester** (subagent, did not write the code): 18 faults, all repaired, its 27 tests are `tests/test_vehicle_combos_break.py`. The worst: coupling read
a list row that had moved in memory (could stop Blender) · cargo and place in the project lost when a vehicle was made into moving parts · two trucks' overlapping
paths judged by which began first · driving again from the middle lost the hand steering · hoses of a hidden or deleted vehicle stayed · broken text stopped Build.
Tests of the task: 31 + 27, the real app 18 checks, PC-check line `motion.trailers`, tour set "trailers" (3 stops, 0 clashes).

**Left open**
- Steering by hand is points in the panel, not a curve to drag.
- Two trailers behind each other cannot be backed in (0884b's limit; said in a sentence). Pole trailers up to 16 m.
- A drawbar's eye is not tilted to the hook: about 9 cm lower. A van has no tow ball by itself.
- A project with only the app's own vehicles shows no section 4 Motion (an older rule: it needs an imported model).
- Not tried: two scenes in one file, a changed STEP of a coupled imported trailer beyond carry-over, the terrain maker's ground.

**Runs:** three full runs. The first (51950577892) was red in three pieces: a tour title too long and a set without a model of its own · an array written into a
dict the wrong way by our rule · `main`'s own `CLAUDE.md` line, mended there meanwhile. The second (51954224337, 3411774) is green; its precheck had hung once
while fetching the repository and was run again.

**After the merge of `main` (27 Dec, 0915 and 0916b in it):** 0916b moves a truck's wheels and springs while it is driven. So: the king pin follows the sprung truck · a
trailer's wheels turn and steer live too, also in the drawn stand-in of big projects (there the app's own vehicles had lost their wheel groups through this task's
`solid`) · coupling a trailer that was not on its wheels yet made the project's lists longer under 0916b's hands (could have stopped Blender): looked up again. Four
new tests. `tests/test_module_props.py` (undo) fails on a web machine on plain `main` too: the bare Blender has no `manifold3d`, which `core/vehicles` now imports. Checked again after the merge: the task's 31 + 27
tests, `main`'s live-drive tests, the real app 18 / 18, PC-check line `motion.trailers`, tour clash 0. Third full run: 52178387716 (9617dbd, after the merge), green;
its precheck hung while fetching the repository, that job was run again.

**Model:** Opus · High was right (many states in time, live and built).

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

## Report 0884j (25 Dec 2026)

**State (28 Dec): second lot mended; waits for his OK on the clip `0884j/clip.mp4` in `Fresing-nl/fresing-render-clips`, then the train.** Branch `claude/laughing-bell-q8tga1`; 0884a and
0884c are on `main`; it still lands after two of 0884e – h.

**The second lot (`tasks/answers/2026-12-28.md`), point by point:**
1. *The trailer rolled forward with its lift down, the plate sank.* The trailer does not move any more once it is parked: lift down, up again, doors closed, lift folded, legs down, and only then the truck
   goes (the 0.4 m creep is gone). The plate had gone 67 mm **into** the ground: a coupled trailer hangs 0.56° tail down and the old sum took it for level. Now it stops 17 mm over the real road
   under it, by slider and in the film, also with the air springs low. A drive that would drag a tail lift, ramps, outriggers or legs is left out with one line that says what to put away
   first – as a step and by hand.
2. *Uncoupling moves the tractor, not the trailer.* The legs come down while the truck still stands, then the truck goes: the trailer moves 0.00 mm (only its springs settle by 2 mm in the half second after it stopped).
3. *The empty yard.* Tipping and loading end while the vehicle is still in the picture, unloading as the tractor leaves it.

Also since the first round: **the trucks' own tail lift** (0883g) works as a ready move, with arms that swing along; chosen "at the floor" or "on the ground" it is drawn lying and has no slider.
Air springs set **High**: the lift stops up to 15 cm over the ground (its way is made for a level vehicle).

**What he gets: 4 Motion > Ready moves.** Click one of the app's trucks, trailers or vans, press **Find its moves**: every part that moves has a slider, ▶ and a + that puts it in the
animation; the list is read from the vehicle's own parts. **Is anything in the way?** names what a door or ramp meets, where it stands or in the built film. Ready sequences, made of ordinary
steps: couple and drive off · back in, unload, drive away · tip and drive on · ramps down, a machine drives on · neck off, a machine drives on, neck on · open and close.

**Measured (web machine, 4 cores, no graphics card).** Giving a vehicle its moves 0.1 – 0.4 s; a sequence set up 0.2 – 1.8 s, Build 0.1 – 2.0 s. The digger stays on its place on the moving
bed within 2 mm; the tipping ram's head stays within 20 mm of its pin over the whole way (limits of the tests); what is not asked for does not move. The three tour animations: 0 clashes.

**Made on the way, in others' files (please look when merging):**
- `trailer_bodies/tipping.py` (0884f works there): the ram is parts of its own that come out stage by stage, drawn by `core/vehicles/rams.py`. If 0884f replaces that body, one call
  `rams.draw(…)` keeps it; 0883h draws the rams of its truck bodies in a way of its own; whether they follow in
  Ready moves was not looked at (its branch is not in this one).
- `trailer_extras/things.py`: the tail lift has arms that carry the plate down (it floated). `bake.CODE` 2 → 4: shapes kept on disk are made again once.
- `vehicle_combos.py` (0884c): a trailer put down where a path ends followed the truck when the truck's next path began at once; repaired, with a test. Two faults GitHub's full run
  found there are put right too: the tour title "Trailer round a tight corner" (was 54 letters, 32 fit) and a line `tests/test_idprops.py` refuses. **0884c's own branch still has both.**
- `tests/test_trailers.py`: the list of what moves takes rams and arms as parts that follow another part.
- `drive.GROUNDS`, `combo_back_in(then=)`: `tasks/0884/MOVES-API.md`.

**Not there yet, and why:**
- **Curtain, unloading pallets, side loader with a container, boat on a slipway, blade round a corner:** the shapes come with 0884e, f, h, k, n. Their moves appear by themselves when the parts
  carry the names in `core/vehicle_moves.TABLE`; each of these sequences is then one function in `vehicle_scenes.py` – a follow-up after those tasks.
- **The heap when tipping:** 0861b (soil in the app) is not on `main`. Until then the body tips empty.
- **The vans of 0887:** the large van has no moving doors any more (its doors are drawn as chosen, closed or open), so Ready moves finds nothing on it. The other new vans were not looked at one by one.
- The neck slides along the bed, which leans 0.2°: 11 m ahead it is 4 cm higher than on the truck.
- When a machine is wider than the bed the app says so, but goes on.

**Second round (28 Dec):** clip made again and stepped through: `0884j/clip.mp4` in the clips repository (70 s). `test_vehicle_moves` 44, neighbours (drive, trailers, combinations, lead motions, truck
bodies) 295 + 350 green here. Full run 52402080690: one red piece, my own – the guide text stood in a file of its own as a sub-section (`test_guide_source`). It is part of `089-trailers.md` now; second full run after merging `main` once more, 52412648865: green, every piece (29 Dec).
**When it queues after his OK:** if `--queue` names the tour stop `moves_deliver`, add `--as-merged`: its "see" text was changed on purpose.

**Tests:** a full run of the branch before his OK (51844166884): 172 jobs green, two red (`test_tour`, `test_idprops`), both repaired and green here since: 0884c's two faults above, and
`tests/test_tour.py` now knows that the sets `trailers` and `vehicle_moves` are made of the app's own vehicles, without a STEP file. `tests/test_vehicle_moves.py` (44), the tour set `vehicle_moves` with three stops, PC check `motion.vehicle_moves`. No subagent; the second AI's review after the merge is the
independent check. **Model and effort:** Opus · Medium, right.

## Smooth surfaces: what 0910 found here (26 Dec 2026)

The shared kit is mended on `claude/determined-hypatia-0av7vm` (0910, lands after 0891b): **merge it in when it is on `main`**, change nothing in `kit.py` for it. The whole list: `tasks/0910/FOUND.md` there. `tests/test_smooth_kinds.py` then runs on GitHub: the first design of every kind may be 60 uneven at most.

- **0884h (the cars as loads, `stand_ins.car`; the same file as 0894c):** the last line builds each piece anew and loses the kit's mark. Make it `return lit([Part(p.name, p.mat, p.V.copy(), p.T.copy(), p.N.copy(), sheet=p.sheet) for p in got])` with `from .kit import lit`. Tried on 0894c: 349 → 195 places. The two boats as loads: HOUSE and FOREDECK dents of 7° (`trailer_loads/boats.py` `_house`).
- **0884e:** SLIDING COVER (10°), RIM (11°), CHIPS (28°). **0884f:** RIM (11°), SILO SHELL (5°), MANHOLE (7°). **0884i, d:** the rims (up to 12°).
