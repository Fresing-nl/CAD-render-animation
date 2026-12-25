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

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note and p · **Area:** `core/vehicles/heavy_kinds/<name>.py`, one file per kind, found by itself

With a's wheel pair and arm where the real one has them: **yard transporter** for ship sections (one long bed, cab below at one or both ends, 50 – 1,000 t) · **factory platform** (small, 5 – 100 t, on tyres; one with air cushions; one without driver, with scanners and light strips) · **steel works:** slab, coil, ladle and slag-pot carrier (its fork or yoke moves) · **port:** platform that lifts cassettes, roll trailer with its tug · **bridge-beam carrier** as a pair · **reel carrier** and **tube carrier** with saddles, for his own trade. Each in its real steps of size, two looks. What p calls too rare is left out and named. **Pictures:** every kind once empty and once loaded, one at three sizes.

# 0889c – It drives, steers, lifts and levels

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for a's note and 0884b on `main`
**Area:** new `core/heavy_drive.py` on 0884b's "every line steers" (not solved again), `blender/` its drive kind (`drive_models.register`), a step in 6 Animation by 0884j's list if it is there, tour, PC check, guide

1. **Steering programs:** ordinary, all lines round a point, crab, sideways, turning on the spot, rear held; several uncoupled trains that act as one. The wheels turn **before** it drives off in another program, as in reality.
2. **The bed:** up and down, leaning lengthwise and sideways; over uneven ground and a ramp each arm finds its height and the load stays level, up to the stroke, else it says where ("line 14 runs out of stroke at 23 m"). Ground from the drive's `Underfoot`, soil of 0861 when it is on.
3. **Ready sequences** of ordinary steps: drive under, lift off the stands, drive away · set down and drive out · **onto a barge or ship over a ramp**, the ship staying level or giving a little · two transporters turn a long load round a corner.
4. The load rides along; joints, hoses and cables on it stay whole.

**Independent tester (yes, a solver):** all wheels roll without sliding within 0.5° in every program; the load never tilts more than asked; random ways and ground. **Clip for his OK:** the ship section driven under, lifted, taken round a corner.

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
