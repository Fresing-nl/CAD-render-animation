# 0889 – Self-propelled transporters and heavy yard machines you put together (0889a – f, p)

**Started by:** owner, 25 Dec 2026 · **Replaces:** 0836f4 · **Sister of:** 0883 (trucks), 0884 (trailers), 0887 (vans), 0888 (buses): same frame, same page, same rules
**Order:** **p** now · **a** when p's part 1 is on `main` · **b, c, d, e** when a's note `tasks/0889/SPMT-API.md` is on `main` (c also needs 0884b) · **f** last
**Not:** modules pulled by a truck (0884g) · wind turbine parts on the road (0884n) · forklifts, reach stackers, terminal tractors, building-site machines (0836f1 – f3) · machines on tracks (0868)

## What the owner said

> "I also want different industrial vehicles, like self-propelled trailers for transportation. Also configurable, see picture: different kinds, in all types of sizes."

(Spelling put right by the lead.) **His picture,** in words, because a maker's photo does not go into the repository: a ship's bow section some 15 m high on a yard. Under it two rows of self-propelled modules side by side, about 20 axle lines long, low orange beds with black wheels in pairs, each pair on its own turning, bent arm; a power pack hangs at the end. On the beds long blue steel beams across and along, on those blue stools of different heights, one of them leaning, with timber packed between steel and hull; chains with tensioners from the hull down to the beams. Men in yellow beside it with a remote control and as a guide, a lattice of scaffolding on top, a mobile crane behind.

So it is **not one vehicle but a set:** modules + power packs + beams + stools + lashing + people + the load.

## Rules for every part

1. "Rules for every part" of 0883 hold: real proportions and build, our own badge and colours, links but no picture of a make in the repository or on a page, a module per file, sizes are numbers with a step, one owner per file.
2. **Depth and the four levels:** `tasks/0885-simple-and-detailed-vehicles.md`; the grey picture is on every page he gets. Counted **per axle line**, for these get long: Close-up ≤ 25,000 triangles, Normal ≤ 4,000, Traffic ≤ 300, Far a few boxes. One wheel pair with its arm is **one shared mesh**: 80 lines cost hardly more than 4.
3. Everything that moves is a part with its hinge, limits and plain name: every wheel pair turns, swings and rises.
4. **It looks right and says what it assumes; it is no transport plan.** Loads per line are shown as an estimate with that sentence, as in 0884k.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | Which real ones there are: sizes, steps, what moves, uses | Opus · Medium | **now** | – |
| **a** | The modular transporter: frame and look | Opus · High | p's part 1 on `main` | **pictures** |
| **b** | Other self-propelled carriers: yard, factory, steel works, port | Opus · Medium | a's note, p | pictures |
| **c** | It drives, steers, lifts and levels; load on and off | Opus · High | a's note, 0884b on `main` | clip |
| **d** | Between bed and load: beams, stools, saddles, lashing; "carry my model" | Opus · Medium | a's note | pictures |
| **e** | Straddling machines: boat lift, straddle carrier, gantry on tyres | Opus · Medium | a's note, p | pictures |
| **f** | Random by use, on the page, own set-ups, starter set | Opus · Medium | 0883l, 0883m; b and d | line-up |

---

# 0889p – Which real ones there are

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Area:** `tasks/0889/REF-heavy.md` only (findings, `[skip ci]` pushes to `main`)

Read `tasks/0884/REF-trailers.md` first, "Modules, girder frame …": what stands there is not looked up again. For each number: opened at the maker's (link), from a search only, or an estimate. **Push part by part; 1 first, a waits for it.**

1. **Self-propelled modules:** two or three makers and the light, normal and wide kind. Lines per module, spacing, width, bed height and stroke; wheel pairs: tyres, how far they turn, swing and rise, which are driven and braked; load per line; power packs: sizes, where they hang, how many for how many lines; how modules are coupled lengthwise and sideways, open or closed gap, one and a half wide; spacers; largest sets seen. The remote and who walks along. How it looks close by: bed, side plates, hoses, valves, lashing eyes, numbers, lamps, marks.
2. **Other self-propelled carriers:** yard transporters for ship sections, with one or two cabs · factory platforms, on tyres and on air cushions, with and without driver · steel works: slabs, coils, ladles and slag pots · port: platform for cassettes and roll trailers · tunnel and bridge-beam carriers · reel and monopile carriers · mining. Each: sizes and steps, loads, cab, steering, what lifts.
3. **Straddling machines:** boat lifts with slings, straddle carriers (containers, industry, concrete elements), gantries on tyres, lift-and-carry frames.
4. **What stands between bed and load:** beams, stools, saddles for tubes, cradles, timber, jacking towers; how loads are lashed; the usual ways to pick a load up (drive under it and lift) and set it down, and onto a barge or ship.
5. **Uses and typical sets, with lines and load:** ship section, monopile, transition piece, jacket, topside, tower, transformer, bridge, refinery column, stadium roof, tunnel machine, cable reel.
6. Rules read at the source: escort, marks, lights, speed. What is missing above that one often sees in yards and ports; what is too rare to make.

**Not:** pictures in the repository, designs, code.

# 0889a – The modular transporter: frame and look

**Who:** worker · **Model:** Opus · effort High · **Status:** running (25 Dec), `claude/tender-hopper-s32pmf`
**Starts from:** `main`; as long as 0883a is not on `main`, merge `claude/gracious-mccarthy-qlbccp` first, and queue only after it
**Area:** new `core/vehicles/spmt.py`, `spmt_frame.py`, folder `heavy_parts/`; `modular.py` only by additions at the end (0884a, 0887a, 0888a add there too: merge their pushes); tests; `tasks/0889/SPMT-API.md`; `tasks/0889_page/a/`

1. **`SPMT-API.md` early on `main`** (`[skip ci]`, in the style of `tasks/0883/TRUCK-API.md`): four parts wait for it. It says: the bed's grid (line, row, place), heights, where things may stand and be lashed, what turns and rises, how b's and e's machines use the same wheel pair and arm.
2. **Choices:** kind (light, normal, wide) · modules in a train (2 – 8 lines each, freely in a row, from 2 to 100 lines) · trains side by side (1 – 4, one and a half wide; gap 0 – 12 m, not coupled) · spacers · power packs: how many, at which end, or on the bed · bed height · wheels straight, or posed for a bend, crosswise, turning on the spot · lamps, marks, flags · colour (own, or 0883k's when it is there) · clean to dusty and worn.
3. **What fits:** enough power packs for the lines; the bed within its stroke; trains of unlike kinds are not coupled; what does not fit is not offered, with its sentence.
4. **The look, by 0885's depth rule.** Each on the real one's place: bed as a steel frame with cross beams and open holes, side plates, bolted couplings between modules, lashing eyes, hoses and pipes along the middle; under it the turntable, the bent arm with its cylinder, the axle that can lean, two wheels with hub motors on the driven ones, brake lines; power pack with covers, grille, exhaust, tank, on its arms. Way of 0883b points 1 and 6: camera fitted to photos, ours beside it, ten largest differences, three rounds, the last by a subagent that did not build it.
5. **The owner's picture rebuilt as the proof:** two trains of 20 lines, plain beams and stools, a ship's bow section made up by us, seen from the same corner. Beams and stools are plain here; d makes them good.

**Then stop: "WAITING FOR YOU:"** page `tasks/0889_page/a/index.html`: one module alone, a small set (6 lines), the big one with the load; close at a wheel pair, at the coupling, at the power pack; from below; the grey picture; wheels in four positions; bed low and high; 4, 20 and 60 lines in a row; links to the real ones; a tick, a remark, a Copy bar; tables as HTML, checked at 390 px.
**Independent tester (yes, saved projects are touched):** 5,000 random sets: none crashes, nothing inside another part, each refusal a sentence. **Measure:** 4, 40 and 160 lines: time, project size, a frame.

# 0889b – Other self-propelled carriers

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start: from `main` when 0889c is in, else merge `claude/keen-rubin-n6u8za` first (it holds a and c); queues when 0889c is on `main` · **Area:** `core/vehicles/heavy_kinds/<name>.py`, one file per kind, found by itself

With a's wheel pair and arm where the real one has them: **yard transporter** for ship sections (one long bed, cab below at one or both ends, 50 – 1,000 t) · **factory platform** (small, 5 – 100 t, on tyres; one with air cushions; one without driver, with scanners and light strips) · **steel works:** slab, coil, ladle and slag-pot carrier (its fork or yoke moves) · **port:** platform that lifts cassettes, roll trailer with its tug · **bridge-beam carrier** as a pair · **reel carrier** and **tube carrier** with saddles, for his own trade. Each in its real steps of size, two looks. What p calls too rare is left out and named. **Pictures:** every kind once empty and once loaded, one at three sizes.

### Report (0889b, 28 Dec 2026, Claude Code on the web, Opus · effort Medium) – waits for the owner's OK on the pictures

**What is there:** twelve machines, one file each in `core/vehicles/heavy_kinds/`, each in two looks, empty and loaded, four levels of detail. Page with 66 pictures (https://claude.ai/artifact/GYRa4RBb59njkhws5jEqPn): `tasks/0889_page/b/`.
How to use them: `tasks/0889/CARRIER-API.md`. Not offered in the app yet (page, random, tour, PC check, guide: 0889f).

| Machine | Triangles empty: close / near / light | loaded |
| --- | --- | --- |
| yard_transporter | 145,412 / 33,834 / 1,956 | 189,550 / 49,364 / 2,256 |
| steel_table (slabs, coils) | 67,646 / 18,254 / 1,148 | 71,242 / 19,250 / 1,400 |
| beam_carrier (the pair) | 108,732 / 30,254 / 1,652 | 113,376 / 30,930 / 1,696 |
| reel_carrier | 81,890 / 21,696 / 1,280 | 101,586 / 28,496 / 1,488 |
| tube_carrier | 140,734 / 31,304 / 2,168 | 143,502 / 33,672 / 2,384 |
| factory_platform | 31,668 / 9,988 / 520 | 36,528 / 10,648 / 628 |
| factory_robot | 14,764 / 8,732 / 596 | 19,528 / 9,392 / 704 |
| air_platform | 21,304 / 8,460 / 426 | 28,784 / 11,312 / 498 |
| pot_carrier | 37,058 / 14,162 / 1,056 | 40,330 / 16,218 / 1,276 |
| slab_carrier | 38,136 / 14,712 / 1,148 | 39,568 / 14,904 / 1,196 |
| cassette_platform with tug | 62,568 / 17,074 / 1,180 | 65,028 / 19,278 / 1,240 |
| roll_trailer with tug | 65,958 / 18,734 / 1,180 | 74,206 / 26,982 / 2,660 |

**Tested:** `tests/test_carriers.py`, 121 tests (15 s, 4 cores): every choice, three sizes in both looks, 40 random ones a machine, wheels square to one point, the load on what carries it, the hinges (parts moved by
`pose` = the machine drawn whole, within 4 mm). Two searches by hand over all machines: steel faces lying on each other, parts that touch nothing; what could be seen of both is put right.
**Real sizes:** pot carrier (six), air cushions (seven), roll trailer, yard transporter follow makers' tables. **Estimated:** slab carrier, cassette carrier at 40 and 90 t, reel, tube and beam tables, all cabs.

**Left out as too rare, named on the page:** ladle carrier, tunnel supply vehicle, mining cassette carrier, platforms on roller wheels, anode and crucible carriers, rocket and antenna carriers.

**Shared with 0889e** (whichever lands second keeps one copy): `heavy_kinds/__init__`, `_straddle`, `_steel`, `_wheels`, the loader in `vehicles/__init__.py` and `far.py` are 0889e's, unchanged. Added here:
`spmt.Type.solid`, the smooth tyre in `heavy_parts/pairs.py`. 0889e calls `assembly.put_together` with its own `nodes`; here it is 0889c's version with hinges on the pieces, so 0889e has to settle that when it merges.

**Runs:** one `[full run]` (52325398078, 179 jobs, 17 min), green at the first attempt. Then small fixes to shapes: that push ran in full by itself (`far.py` and the loader are shared files; 52328629656),
green on its second attempt: no test failed, one job stood still in the checkout for 15 minutes and was run again. `main` is merged in after his OK, when 0889c is there.
**Model and effort:** Opus · Medium was right for the machines; no subagent.

**Open:** the owner's OK · 0889c on `main` · steering and rolling on a path for these machines (0889c's drive kind knows only the modular transporter) · cylinders do not stretch in parts · when a joint raises the pot's
arms, the pot's own joint has to turn back by as much (0889f could couple them) · no independent tester (the brief asks for none).

# 0889c – It drives, steers, lifts and levels

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for a's note and 0884b on `main`
**Area:** new `core/heavy_drive.py` on 0884b's "every line steers" (not solved again), `blender/` its drive kind (`drive_models.register`), a step in 6 Animation by 0884j's list if it is there, tour, PC check, guide

1. **Steering programs:** ordinary, all lines round a point, crab, sideways, turning on the spot, rear held; several uncoupled trains that act as one. The wheels turn **before** it drives off in another program, as in reality.
2. **The bed:** up and down, leaning lengthwise and sideways; over uneven ground and a ramp each arm finds its height and the load stays level, up to the stroke, else it says where ("line 14 runs out of stroke at 23 m"). Ground from the drive's `Underfoot`, soil of 0861 when it is on.
3. **Ready sequences** of ordinary steps: drive under, lift off the stands, drive away · set down and drive out · **onto a barge or ship over a ramp**, the ship staying level or giving a little · two transporters turn a long load round a corner.
4. The load rides along; joints, hoses and cables on it stay whole.

**Independent tester (yes, a solver):** all wheels roll without sliding within 0.5° in every program; the load never tilts more than asked; random ways and ground. **Clip for his OK:** the ship section driven under, lifted, taken round a corner.

## Design (0889c)

- **Core, no Blender** (`core/heavy_drive.py`, `heavy_bed.py`, `heavy_ride.py`): from the way of the body's middle to every pair's steering angle (rolling by itself:
  square to the turning point of that moment), the bed's plane from the ground under every pair, arm and cylinder. A new program = the body waits while the wheels turn over.
- **One object for all wheels.** Root > bed > wheels; Geometry Nodes read a table (a row a pair, a block a frame), written once at Build. 160 pairs cost one object, and nothing
  runs in Python while playing.
- **Ordinary steps:** Drive (0846c) for the way, the new Bed step (20) for up, down, lean, take, leave. The ready ways only add these.
- **The load** is not re-parented: it gets keys, and its own place comes back at Stop. What stands on the bed from the start rides along without a step.
- **Said, not hidden:** out of stroke (line, metre), nothing under the bed, the load still hangs, a bend tighter than the wheels can.
- **Left to others:** beams, stools, lashing, "carry my model" (0889d); a ship with its own ballast numbers (0890f). Note for them: `tasks/0889/DRIVE-API.md`.

### Report (0889c, 26 Dec 2026, Claude Code on the web, Opus · effort High)

**What changed**
- A modular transporter drives, steers, lifts and levels: 4 Motion > **Heavy transporters** (list, loads, ship, ramp, "Goes along with"), **How it goes** per piece in Drive along a path
  (all lines, rear straight, crab, sideways, round a point, rear held, on the spot), the step **Bed** (number 21) in 6 Animation.
- Ready ways of ordinary steps: Drive under, lift, drive away · Corner left / right · Set down and drive out · Onto the ship. Two transporters under one long load.
- Tour set "transporters" (3 stops), PC-check line `motion.transporters`, guide section, function entry, real-app test `ui_test_transporter.py`, `tasks/0889/DRIVE-API.md` for 0889b, d, e, 0890f.
- Shared code: four hooks in `blender/drive.py` (`NEW`, `NOT_GROUND`, `DRIVEN`, `MADE_FROM`), nothing else of it changed for other kinds.

**Tested and measured** (4-core web machine, bpy module, unless named)
- The clip's film: 5,554 pictures, wheels at most 0.02° off rolling freely, the load level to 0.00°. The three tour films: at most 0.09°, 0 clashes, no warnings.
- 75 tests of the task's own (22 core, 18 app, the tester's 35); real app 6 of 6 with undo and redo all the way, twice.
- **Independent tester (subagent, did not write the code):** 35 checks with sums of its own, 21 red at first = 14 faults, all put right: wheels swinging as it drives off between two
  Drive steps, a small kink between pieces, a barge / ramp / load at any angle, the bed jumping at an edge (45 mm in one picture, now under 8), two beds under one load, tyres on slopes,
  advice that did not help, a 0.6 m block driven through without a word, a renamed transporter, Under pressed twice, deleted wheels, a load listed twice, Shift+D. No other subagent.
- **Runs:** one `[full run]` (51945043870, 174 jobs), green on its second attempt: no test failed on the first, but four jobs hung before any test began (three in the checkout's
  `git fetch`, one Windows job stood still for 25 minutes); "re-run failed jobs" turned them green. Before it four pushes while building, which ran full because shared files changed; their
  reds: tour titles over 32 characters, the PC-check dump, the older step test's number, an array assigned with `[]`, too many jobs, `test_parts_kinds.py` packed too full.
  Real app `liftingmulti` (17 mm off) was red once and `test_local_run` once; neither came back.
- Clip sent 26 Dec; the owner then asked for the task to be finished and queued.

**Onto `main` after 0915 (27 Dec 2026; with 0889a, `--also`)**
- Wheel pairs that steer now use `main`'s own way of turned pieces (`Row.rot`, `lean`); the three looks stand in `core/vehicles/looks/transporters.py`; the family is found by its file.
- The step Bed is number **21**: 0869b's Ground took 20 first. No released project has a Bed step.
- `main`'s company letters and logos (0883k) are handed over to a transporter that drives; a new test compares it with one that stands there. So far a transporter has no room for a logo.
- Checked here again: the task's own 76 tests, 0889a's 84 and the note's, 40 test files of the vehicles, drives and lists, the real app 6 of 6 (wheels at most 0.09° off), the three tour stops and their
  clash check, a rendered picture of standing and driving ones side by side.
- Runs of this round: one `[full run]` (52178127962), green on its second attempt: no test failed; one Windows job stood still in the checkout for 26 minutes and was run again.
- Queued with `--as-merged`: the stop `transporter_long` is called "Two transporters under one tank" on purpose ("… one long tank" was 36 characters, the panel's limit is 32); it was
  shortened in the merge of 26 Dec, so the check for lost lines names it. It names nothing else.

**Sent back 28 Dec, merged again with 0.2.697 (trailers 0884c, camera moves 0854e, chain hoists 0626b)**
- The reason was only `main` moving on: conflicts in `drive.py`, `test_tour.py`, `colour_inventory.py`; no test was red. Both kinds of hooks for "is no ground" stay (`NOT_GROUND`, `MOVES`).
- Two faults the merge would have hidden, each with a test that fails without the fix: a trailer looking for what is in its way stopped with an error at a transporter that stands with
  turned wheels; one that drives had an empty box, so a truck went through it and a load dragged onto its bed fell to the floor.
- Checked here again: the task's own 78 tests, 0889a's 84 and the note's, 60 test files of vehicles, trailers, drives, ground, wading and lists, the real app 6 of 6, the tour stops of transporters
  and trailers with their clash check. The Drive panel's new "In the sea" (0874) works on a transporter's drive and builds without a warning; its own look when wet was not judged, and the
  deck line says "none found" until the bed is picked.
- Runs: three `[full run]`s. 52319816548 went green on its second attempt (two jobs had hung in the checkout), but `main` had moved with a new conflict meanwhile (0.2.698), so the merge with 0.2.699 needed
  its own: 52329616589, red in one real-app piece, `cameradoors`. Not chance: the test before it in that piece, `more_rows`, left its high time line in the settings, and
  the picture menu then opened under the mouse. `more_rows` puts its setting back now (red before, green after, in that order). A third `[full run]`, 52337876405, was needed for it: green on its second attempt (three jobs had hung in GitHub's checkout, no test failed).

**Open points**
- Not tried: a graphics card; a transporter on a ship that moves with the waves; walls higher than the bed across the way (only steps up to about 1.1 m are seen and said).
- "So tight" bends are said, not mended: the wheels near the point it turns round slide there.
- Whether the clash check looks at things without a CAD model was not checked.
- For the lead: `tests/test_tour_go_7.py` takes 429 s on GitHub (93 s were recorded) and `tests/test_parts_kinds.py` 356 – 648 s (45 s recorded): recorded here.
- Model and effort: right (a solver, and the tester's faults were hard ones).

# 0889d – Between bed and load

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note · **Area:** new `core/vehicles/heavy_supports.py`, `blender/vehicle_supports.py`; lashing shared with 0884k (whoever is first makes it, the other uses it)

- **Parts:** beams along and across (height and length from the load), stools straight and leaning, with timber or rubber on top, saddles and cradles for tubes, trestles that stay behind on the ground, stairs, jacking towers. Chains, wire and straps with tensioners from eye to eye.
- **"Carry my model":** pick the user's machine or part: it is set over the bed, its lowest faces are found, stools of the right height stand under strong-looking flat or curved places, beams under the stools, lines and trains enough for its weight and length, lashing on. Each piece can be moved, removed, added by a click. Estimated load per line, the centre of gravity seen from above, and rule 4's sentence.
- **Loads of our own to show it:** ship section, monopile, transition piece, jacket foot, transformer, column, bridge beam, tunnel-machine head: each plain but real, sizes as numbers.
- **Pictures:** four different loads, one of them a test machine of the app, close at a stool and at a chain.

# 0889e – Straddling machines

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note and p · **Area:** `core/vehicles/heavy_kinds/` own files, their moves

**Boat lift** with slings (25 – 1,000 t; the slings follow the hull of 0837's boats or the user's) · **straddle carrier** for containers, one over two and one over three, and one for beams and concrete · **gantry on tyres** for containers and for a yard. Wheels turn, spreader and slings go up and down, crab runs along. Sizes as numbers in real steps. Ready moves: boat lifted out of the water and driven off; container picked and stacked. **Pictures** and a short clip.

### Report (0889e, 25 Dec 2026)

**Made:** boat lift 25 – 1,000 t (motor or sailing boat, 2 – 16 slings, 4 – 32 wheels, cab or radio), straddle carrier for containers (over one, two, three), straddle carrier for
yards (20 – 100 t, girder or container in chains, beams that rise on masts), gantry on tyres (5 – 10 rows, one over 3 – 6, spreader or hook). Each a file in `core/vehicles/heavy_kinds/`;
note for 0889b, c, f and 0900: `tasks/0889/STRADDLE-API.md`. Pictures and clip: `tasks/0889_page/e`.
**Slings** follow any hull (`slings.py`): checked on 40 random hulls, never more than 12 mm into the shape, no shorter way round exists. `straddle.carry` = the same on a boat of the user's.
**Moves:** ordinary joints and joint steps; `boat_out`, `stack` (a carrier or a gantry).
**Triangles:** Close-up 44,000 – 142,000, Normal 14,000 – 42,000, light 700 – 3,700; the 1,000 t boat lift (32 wheels, 16 slings) 270,000 / 56,000 / 6,100.
**Found by the tests and fixed:** the container carrier's lower sheaves ran into the upper ones at the top of the lift; a container taken straight across went through the stack between
(`over=` now, refused when it cannot be); sizes said less than the shapes took; a picked thing was read before it had a place.
**Assumed:** boat lifts between the two sheets (35 t, 1,100 t) are worked out, not measured; number of slings by size is our estimate.
**Left open:** not offered in the app (0889f: page, sets, tour, PC check, guide). Wheels roll right straight ahead and crosswise only; bends are 0889c's. No independent tester: the brief asked for
none; the sling tests are written from the geometry, not from the code. The second AI's review follows after the merge.
**Runs / effort:** RUNS. Opus · Medium was right.

# 0889f – Random by use, on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for 0883l, 0883m on `main`, b and d · **Area:** rows in 0883l's use table, groups on 0883m's page, starter set, tour, PC check, guide

Uses from p's part 5 as rows: load, kind, lines, supports, people, place (yard, port, steel works, factory, wind harbour, refinery, building site). A logical random, locks, own set-ups saved as for trucks. Twelve ready sets, among them the owner's picture. **Prove it** as 0883l: 5,000 random ones pass a's checks; 48 pictures on one sheet, looked at one by one.

## Smooth surfaces: what 0910 found here (26 Dec 2026)

The shared kit is mended on `claude/determined-hypatia-0av7vm` (0910, lands after 0891b): **merge it in when it is on `main`**, change nothing in `kit.py` for it. The whole list: `tasks/0910/FOUND.md` there. `tests/test_smooth_kinds.py` then runs on GitHub: the first design of every kind may be 60 uneven at most.

- **0889a:** on longer beds the GIRDER's bend is drawn in straight pieces (5 – 7° each, all along; close by): give that corner a few more. **0889e:** clean.
