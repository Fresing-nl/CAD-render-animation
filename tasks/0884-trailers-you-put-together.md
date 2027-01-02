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
### Report (0884h, in progress – waits for the owner's OK on the pictures)

**Built, on `claude/magical-brahmagupta-ktdvtw`:** 12 starts (all `offered=False`): boats – motor, sailing, large yacht that pulls out (semi-trailers), yard, slipway, inflatables; cars – open and closed semi-trailer, open behind a truck; machines – three and five axles; trucks and buses in wheel troughs. Tests `tests/test_trailer_bodies_h.py`, notes `tasks/layout/0884h.md` and TRAILER-API "Since 0884h".

**Design:** one file finds the places on a hull (`boat_fit.py`: under side, keel, pairs of arms, pads square to the skin) and works for any hull given as points and triangles, so 0837c's boats and an imported hull go the same way. The boat stands on keel blocks; pads carry the sides. The yard trailer is a U that sinks on its wheel arms, its cross beams swing out so that it drives under the boat. The car transporters are 0894c's deck kit, handed the trailer as if it were a truck.

**Our own estimates, no maker's sheet found:** the yacht semi-trailer (length, 25 t, arm places), the bed for trucks and buses, how far the yard trailer sinks. Boats, bus and excavator are plain stand-ins until 0837c, 0888 and 0884k bring theirs. The transporter's decks go down by one choice ("loading"), as on 0894c's truck; they have no hinge of their own that 0884j could move. In the closed one the decks stay level (no room under the roof): cars drive in over the gate.

**Pictures:** `tasks/0884/img/0884h-on-a-truck.jpg`, `-alone`, `-grey`, `-open`, `-options`, `-lengths-and-under`.

**Waits for:** the owner's OK; then the full run; the train only after 0884a, 0884f, 0894c and 0895a are on `main` (this branch holds their work).

**For all of e – i (owner, 25 Dec, evening):** doors and other things are placed by 0893a's way (`tasks/0893/PLACES-API.md`, when it is there) · every page shows all options · **e** also makes the **race team's semi-trailer** (two decks, workshop, awning, office, side that slides out; the rigid truck: 0893b) and the **tarpaulin roof and cover that slide together** (0893b's pieces) · **f** takes its timber pile from 0893c · **h** builds its car transporters from 0894c's deck kit (`core/vehicles/car_decks.py`) with its places by `tasks/0895/SLOTS-API.md`; h starts with boats until 0894c is there.

### Report 0884e (25 Dec, state: built, waits for the owner's OK on the pictures; then the `[full run]`)

- **Built:** nine bodies (`curtain`, `box`, `box_step`, `box_low`, `reefer`, `livestock`, `walking`, `cover`, `race`), three frames (`ladder_low` high volume, `coil` with a well, `sunk` = lower deck between the wheels), the thing `lockers`, 13 new starts and three new kinds (`semi_livestock`, `semi_walking`, `semi_race`). The new starts are `offered=False` until his OK; then take that word out of the 13 files in `designs/`.
- **Pictures:** `tasks/0884/img/0884e-1_curtain.jpg` … `-7_race.jpg`: on a truck, on its legs, open, inside, three lengths, close under the bed.
- **Tested (4-core web machine):** `test_trailer_closed.py` (92, new: every state of every start keeps its size, in parts = the whole, every moving part has a name and moves, coils only in an open well, the platform flat at both decks, the ramp on the ground), `test_trailers.py`, `test_trailer_frame.py`, `test_trailer_note.py`: green.
- **Open:** doors stand at fixed places. 0893a's note (`tasks/0893/PLACES-API.md`) came to `main` on 25 Dec while this was being built and its code is not on `main` yet: setting doors freely in trailer walls is a follow-up. · Curtains open as another shape, not about a hinge (0884j cannot move them bit by bit yet). · What lies inside does not count as weight by itself. · The high-volume trailer couples at 0.99 m and is about 2.85 m high inside: the lowest tractor has its fifth wheel at 1.11 m (`height` "low", chosen by itself). Real ones couple at 0.95 m and give 3.00 m: that needs a lower tractor (truck lane). · No animals.

### Report (0884f, in progress – waits for the owner's OK on the pictures)

Built and pushed: 20 starts (all `offered=False`), frames, bodies, loads, tests (`tests/test_trailer_bodies_f.py`), notes. Pictures: `tasks/0884/img/0884f-on-a-truck.jpg`, `-alone`, `-grey`, `-open`, `-options`, `-lengths-and-under`.
Next, after his OK: merge `main`, one `[full run]`, this report in full, queue (0884a must be on `main` first).
- The timber pile is a simple one of my own: 0893c is not there yet, nor are 0893a's places.
- The container chassis that pulls out, the side loader and the inloaders differ a little in length from real ones (king pin to rear at most 12.00 m, the swing of the front 2.04 m); the tippers' ram stays short in the split model until 0884j.

### Report (0884i, in progress – waits for the owner's OK on the pictures)

Built and pushed: 32 starts (all `offered=False`), frames, axles, bodies, two loads, tests (`tests/test_trailer_bodies_i.py`), notes. Pictures: `tasks/0884/img/0884i-behind.jpg`, `-alone`, `-open`, `-options`, `-grey`, `-lengths-and-under`.
Next, after his OK: merge `main`, one `[full run]`, this report in full, queue (0884a, 0884d and 0884f must be on `main` first: this branch holds all three).
- **No car or van has a towing ball yet:** in the pictures the van is only put in front. A vehicle that gives `couplings` `{"ball": (x, 0, .42)}` pulls them. The van behind which they stand is the older draft.
- 0893a's freely placed doors and windows are not in this branch: doors and windows sit where each kind has them, with a few choices of its own.
- Left to others: boats (0837c), cars, motorcycles and more loads (0884k), the moves as clips (0884j). Left out: a car trailer that tilts.
- Putting 0884d and 0884f together gave five test failures, mended here: the bulk frames can be dark now, no tie bar runs through the coil well, the bridge's ribs stay within its width.
- Two parts with a face in the same place render black; a new test finds them (0884d's small ones in the cross members are listed there).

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

### Report (0884n, 25 Dec 2026)

**Result: a wind turbine goes over the road.** Seven starts (`semi_wind_flat`, `_dollies`, `_lifter`, `_tower`, `_base`, `_nacelle`, `_hub`), all put together from 0884a's modules, with loads made from numbers, twelve ready transports with truck and escort cars, and a day's parts for one turbine in one line.

**What there is now**
- **Three blade carriers:** the flat one that pulls out · root on a neck dolly or on the truck, far end on a dolly that steers itself · the lifter on modules (0 – 60°, turned about its axis, leaning 10° to either side). Ring, saddle, length and lines follow the blade.
- **Towers:** two adapters with three arms each that hold the flange, on a jeep dolly or the truck and on 3 – 14 lines; the foot in a deep bed (up to 12.8 m).
- **Loads from numbers:** blade 20 – 115 m, tower pieces 5 – 45 m, machine house, hub, generator, transformer, foundation ring, counterweights, a piece of a boom. Tonnes come from the size; too heavy is refused in a sentence.
- **Your own blade or tower piece:** measured from its mesh however it lies, bent to either side; it then lies in ring and saddle within 7 cm of where ours lies (62 m). Millimetres read as metres, holes in the numbers and other things are answered in words. **There is no window for it yet** (0884c or the page).
- **Whole transports:** `core/vehicles/wind_convoy.py` and `blender/wind_convoy.py`; the truck gets a third or fourth axle when the king pin needs it (new: a heavy 8 x 4 tractor).
- **For j and c:** every moving part has a hinge, limits and a plain name; `tasks/0884/TRAILER-API.md`, "Wind turbine parts".

Pictures: `tasks/0884/img/0884n-1-sides.jpg` … `0884n-6-grey.jpg`, made by `tasks/0884/wind_pictures.py`.

**The independent tester** (a subagent that did not write the code) found twelve kinds of faults; all mended, with tests. The worst: slides that hang on another moving part stayed at rest in Blender; the user's own blade did not reach its saddle; a lifter rested with up to 48 t on the truck; the truck's hose post stood in the neck's front beam (0884a's goose neck and heavy neck too).

**Changed in 0884a's files:** `trailer_frame.py`, `trailer_space.py` (a load held by its round end, two ends that share the weight, bed length a body needs), `fronts.py` (beams clear of the truck's hose post), `blender/vehicles.py`, `bake.py` (`CODE` 3: kept shapes are made again).

**Left open**
- A raised blade against the wind and the bend in a road are **not calculated**; the page has to say so.
- The seven starts are not offered in the app before the owner's OK on the pictures.
- Not joined to the self-propelled modules of 0889a.
- On long modules the tyres show corners from close up: they are drawn plainer from five lines on, to stay within the limit of triangles.
- 19 lines of modules are 2 % over the light level's limit of triangles; the modules alone, near, 13 %.
- Tested on the 4-core web machine; not looked at on the owner's PC.

**Model:** Opus · High was right (rules that pull at each other, new shapes). One subagent: the tester. **Runs:** RUNS

# 0884j – Ready moves, for trailers and trucks

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note; lands after two of e – h · **Area:** new `core/vehicle_moves.py`, `blender/vehicle_moves.py`, a step in 6 Animation

1. **A list of what this vehicle can do,** read from its moving parts, each a button and a slider (a lead motion): curtain open, doors, tail lift, ramps, stakes, legs, air springs up and down, lifting axle, tip, neck off and on, pull out, widen, arms and pads, blade up, drum turns, container on and off, hook lift, skip loader, mixer drum, crane of 0883j, outriggers; for vans (0887): sliding door, rear doors to 180° and 270°, tailgate, step, wheelchair ramp and lift.
2. **Ready sequences** made of ordinary steps that can be changed afterwards: couple and drive off · back in, uncouple, drive away · tip and drive on (the heap from 0861's soil where it is on) · open the curtain, unload pallets · low loader: neck off, machine drives on, neck on · container set down by the side loader · **boat: yard trailer drives under, lifts, takes it away; slipway trailer goes into the water until the boat floats (0840b)** · blade round a corner with the root lifted.
3. Drops onto the time line as every step (`steps.OnTimeLine`), stops at limits, says what is in the way (a ramp into the ground, a door into a wall).
4. Works for a street too: "delivery" on a chosen trailer only, the rest stand or drive. Clip for his OK: three sequences.

# 0884k – Loads and lashing; which trailer for my machine?

**Who:** worker · **Model:** Opus · effort Medium · **Status:** built – waits for his OK on the pictures · **Area:** new `core/vehicles/loads.py`, `blender/vehicle_loads.py`

1. Loads that suit the bed, by its size: pallets, crates, coils, pipes, beams, timber, big bags, containers, drums, machines, tower sections, boats, cars; full, half, empty.
2. **The user's own model on a trailer:** pick it, "Put on a trailer": it stands on the bed at the right place, wheels or skids on the floor, load over the axles.
3. **Which trailer?** From length, width, height and weight of the model: three that fit, with why, the size of the whole transport, what is over the legal size and so needs a permit. An estimate for the picture, not a transport plan: the page says so.
4. Lashing by itself: chains and straps from ring to ring over or round the load, with tensioners, corner guards, nets, tarpaulin; overhang boards and flags.

**Report (0884k, 25 Dec 2026)** – built; the pictures wait for his OK. Model and effort as in the brief.

- **Pictures:** `tasks/0884/img/0884k-which-trailer.jpg` (his own model on the three trailers proposed), `0884k-loads.jpg` (16 loads), `0884k-lashing.jpg` (close up), `0884k-half-and-grey.jpg` (full / half / a few, other trailers, the grey ones). The panel: `docs/img/panel_vehicle_loads.png`.
- **4 Motion > On a trailer** (new panel): click a machine → "Which trailer?" → up to three trailers with why, the size of the whole transport and what is over the legal size → "Put it on this one": the trailer goes under it, a truck in front, the weight over the axles as well as the bed allows, tied down. Turn it round · Tied down with · Take it off (back to where it stood) · onto a trailer that stands in the scene already (with Shift). It says that it is an estimate, not a transport plan.
- **Loads that fit themselves to the bed:** pallets (cartons, sacks, paving, drums, tanks), big bags, crates, pipes, beams, timber, plates, bars for concrete, steel coils, cable drums, a vessel on saddles, a pump set; full, half, a few. They are on the trailers' shelf; the page where one picks them is 0884m.
- **Lashing by itself:** straps with ratchet and corner guards, chains with tensioner from corner to ring, net, cover, boards for a wide load, board and flag behind; clear of stakes and of the gap in a pulled-out bed.
- **Not here, other tasks' areas:** containers and logs (0884f), tower sections (0884n), boats and cars (0884h), construction machines (0891).
- **Measured on the 4-core web machine:** "Which trailer?" 0.5 s, put on 2.7 s (test truck).
- **Tests:** `test_vehicle_loads.py` (23), `test_vehicle_loads_app.py` (12), the trailers' own; tour stop "Your own machine on a trailer", PC-check line `motion.vehicle_loads`. No independent tester (the second AI's review after the merge).
- **Good to know:** a machine drawn solid weighs far too much (the test truck 420 t): the page then asks for the real weight. The truck in front is a vehicle of its own: it does not follow when only the trailer is moved.
- **Open:** queue only after 0884a is on `main`.

# 0884l – The trailer randomizer

**Who:** worker · **Model:** Opus · effort Medium · **Status:** built, waits for his OK on the line-up; lands after 0883l · **Area:** new `core/vehicles/trailer_uses.py`

As 0883l, **from what it is for:** about 25 uses with their kinds, lengths, axles, steering, things, load, paint, wear, how often and where. Alone (parked on its legs, in rows) or **behind a truck that fits:** heavy modules never behind a town truck, a blade with its escort vehicle, long combinations only where allowed. Places as 0883l, plus marina, shipyard, farm. Hold, lock, shuffle, seed; 10,000 random combinations pass a's checks; 60 pictures on a sheet looked at one by one, odd ones mended.

### Report (0884l, 25 Dec 2026)

**Result: Random gives trailers that make sense, alone or behind a truck that fits.** 36 uses (27 can be drawn, 9 wait for their bodies), each with its trailers, lengths, axles, load, things, paint, dirt, how often and where. Hold, lock, shuffle and numbers as for the trucks.

- **Behind a truck:** the trailer is thrown first, then a truck that can pull it. Either one can be locked and the other thrown again. Heavy and wide ones only behind tractors with three axles, never a town truck; long combinations (up to 25.25 m) only when they are asked for; escort cars before and behind wide or long ones (an estimate, no country's rule).
- **Places:** those of the trucks, plus marina and shipyard.
- **10,000 combinations** (4-core web machine, 64 s): all pass 0884a's and 0883a's checks. Most common: curtain side 18 %, containers 8 %, refrigerated 7 %, sand 7 %, parcels 7 %; wind, heavy 1.4 % each.
- **62 pictures looked at one by one** (`tasks/0884_page/l/index.html`). Mended: a long tube went through the cab; empty long trailers drove pulled out; the bale truck carried sand; parked rows were drawn so that one hid the next.

**Changed in other tasks' files** (0883l and 0884a are each green alone, together they were not)
- 0884a `trailer_space.together`: the load is checked against the cab in a bend (that was the tube). 0884n's 62 own tests pass with it.
- 0884a `trailer_chassis/fronts.py`: the heavy neck follows its length – the same lines as in 0884n's branch.
- 0883l `truck_uses.py`: an empty tractor no longer says "carries 0 t" (its trailer was refused); tractors with three axles get a short rear end, their trailers a longer neck. Its version 1 is written again (`tests/data/truck_uses.json`): not on `main` yet, nothing is stored with it.
- 0883g, h `bodies/container, swap, tipper.py`: `trailer_bodies` is called `trailer_walls` since 0884a. `modular.py` `with_design`: 0883l's side of a conflict. `spec.random_spec`: a trailer asked for goes to the new table.

**Left open**
- Rows for `timber, animals, walking_floor, cars, boats, glass, coils, side_loader, yard`: 0884e – i, n fill them (`tasks/0884/USES.md` says how).
- Loads are crates and tubes until 0884k; the flat trailer pulled out has no load over both its beds yet; heavy haulage has no tractor with four axles; small trailers stand alone until a van has a ball.
- Dirt hardly shows on a trailer's walls, also at 0.75: the dirt look itself, not this table.

**Tests:** `tests/test_trailer_uses.py` (50; `--prove 10000`), tool `tools/trailer_line_up.py`. **Model:** Opus · Medium, right for it. No subagent (the second AI reviews after the merge). Nothing to click yet, so no guide, tour or PC-check line (0884m).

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

### Report (0884m, 29 Dec 2026)

**What there is now**
- **Truck and trailer on one page.** With a truck on it, **Add a trailer…** shows all twenty trailers. Each of the two has a row: its name (click = change that one), Random, a lock, Another…, take off. One large picture shows both; the box says how long they are together. The core and the files can hold a third vehicle; no trailer on offer can pull another one yet.
- **What does not fit is grey, with its sentence**, both ways: a trailer behind this truck, and a choice on the trailer that would not go with the truck. Picked anyway, the truck gives way and says so (box → tractor, frame height, axles); the trailer moves its legs back or gets up to 0.5 m shorter rather than going away.
- **The bend from above**, with the tightest circle, the road it takes and whether it goes round the legal ring (25 m across, 7.2 m of road; one semi-trailer by the king-pin rule of (EU) 1230/2012, **written from memory, not opened at the source**). It is a steady circle at 40° of steering, trailer axles that steer are counted as fixed.
- **Random** for one or for both, always two that fit; locks are each vehicle's own. **Truck's paint on both**: one paint, one line from the bumper to the rear.
- **Save as mine…**: the whole combination, or only the one that is changed; Mine / Department / Company as before.
- **One click puts both down, coupled**, on wheels that turn. **Change…** from either of them: another trailer, none, or one more; one Ctrl+Z each. While something drives along a path only paint, dirt and lamps change, said in words.
- **Groups of a trailer** as in the brief (Load and Front are groups of their own now).
- **Starter set:** the twenty of 0836d1 are the pictures under Add a trailer… and Trailers > Designs already, so they are not listed twice; **ten combinations** under Ready-made and in the Assets window.

Pictures: `tasks/0884/img/0884m-page.jpg`, `0884m-trailers.jpg`, `0884m-ten.jpg` (**the ten are for the owner to look at**: each is one entry in `data/ready_vehicles.json`, easy to change or take out).

**Measured on the 4-core web machine**
- another trailer in the large picture: 0.3 – 0.4 s when its shape is there; a combination at random: 0.02 s for one, 0.07 s for both; the bend 7 ms.
- put down: about 1.7 s. **The first time a cab is coupled on a PC its shapes with turning wheels are made: about 33 s in the helper programs** (64 s in the app's test, with other tests running), with the progress in the bar at the bottom. Before that was prepared, the app stood still for 32 s: the old couple button of 0884c still does so at a cab's first time (open).

**Tested:** `tests/test_vehicle_combination.py`, `tests/test_vehicle_trains.py`, one more in `test_vehicle_ahead.py`; real app `truckrow` (15 checks, among them both Ctrl+Z); PC check line, tour stop. Found while testing and mended: choosing 6 x 2 dropped the trailer for 1 cm too much length; Mine said 0 right after a combination was saved while the trailer was the one shown; a choice that is pictures on the truck and a number on the trailer broke the page; and the worst one, seen only in the PC check's picture: **a second pair in the project lost its wheels when its trailer was changed** – an older gap in `joints.py` (a part's own place was noted once per project), mended there with two tests.

**Left open**
- **Moves are not saved with it:** the ready moves are 0884j, not on `main` yet. What is open, tipped or loaded is saved.
- "What is it for?" for trailers comes with 0884l; Random picks trailers without a use until then.
- Coupling with the button of 0884c prepares nothing ahead (the 32 s above): a small follow-up, `when_ready(…, parts=True)` in `ops_vehicle_combos.py`.
- Not looked at on the owner's PC.

**Model:** Opus · Medium was right. No subagents. **Runs:** 2 full runs: the first red in 4 pieces, all from the new tour stop (its title too long, no scene named); the second green (that, and the wheels' repair); a third because `main` had changed `own.py` meanwhile (0974) and the train cannot settle code (one Windows piece of it re-run: Blender itself did not start on that machine).

## Smooth surfaces: what 0910 found here (26 Dec 2026)

The shared kit is mended on `claude/determined-hypatia-0av7vm` (0910, lands after 0891b): **merge it in when it is on `main`**, change nothing in `kit.py` for it. The whole list: `tasks/0910/FOUND.md` there. `tests/test_smooth_kinds.py` then runs on GitHub: the first design of every kind may be 60 uneven at most.

- **0884h (the cars as loads, `stand_ins.car`; the same file as 0894c):** the last line builds each piece anew and loses the kit's mark. Make it `return lit([Part(p.name, p.mat, p.V.copy(), p.T.copy(), p.N.copy(), sheet=p.sheet) for p in got])` with `from .kit import lit`. Tried on 0894c: 349 → 195 places. The two boats as loads: HOUSE and FOREDECK dents of 7° (`trailer_loads/boats.py` `_house`).
- **0884e:** SLIDING COVER (10°), RIM (11°), CHIPS (28°). **0884f:** RIM (11°), SILO SHELL (5°), MANHOLE (7°). **0884i, d:** the rims (up to 12°).
