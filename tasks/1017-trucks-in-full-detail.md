# 1017 – Trucks in full detail: inside, behind the panels, everything under them

**Started by:** owner, 30 Dec 2026, with three screenshots of the app's truck standing in the game BeamNG · **Lead's plan, same day**
**Goes on from:** 0883 (trucks from modules), 0885 (levels, the depth rule), 0896 (engines, axles), 0903 (slots and parts), 0886 (the cab on its springs)

## What the owner said

> "I also want even more detailed trucks. Detailed interior and drivetrain. Fully detailed. It should be made in a way that fits with all the cab sizes, all accessories, all different sizes and attachments. I'm also adding these into a BeamNG mod to test it out (with a different Claude project)."
> "The inside and all small details behind the body panels are not that good."

(Spelling put right by the lead.)

## What is there today (lead, from the code and his pictures)

- **Six cabs in 19 sizes:** `long_round` 3, `long_square` 3, `electric` 4, `site` 3, `town` 4, `old_bonnet` 2.
- **The inside is one function for all of them** (`cab_kit.Cab.inside`): one bar as dashboard, a box with two flat screens as instruments, one kind of seat, a wheel, a box as bunk, a shelf, a flat curtain. No pedals, no levers, no buttons, no belts, no lockers, no lining with seams. It was made to be seen through the windscreen from outside.
- **Behind the panels there is a dark shell** (`JOINT BACK`) so that no light comes through a joint. No inner sheet, no hinges, no latch, no wiring, nothing behind the grille but the cooler.
- **The engine under a closed cab has no upper half** (0896a, `engine_seen="outside"`), on purpose, to save triangles.
- In his second picture daylight shows through the joint under the front hatch, and joints have a bright dotted edge. Is it the shape, or the way over to the game? **a** finds out.

In a film that saves time and nobody sees it. In a game doors open, panels bend and fall off, and one sits inside. So this is a level of its own, not a repair of the levels there are.

## Rules for every part

All rules of 0883, 0885 (depth!) and 0903 hold: built like real ones after photos and makers' sheets, with our own badge, name, patterns and signs; no picture of a make in the repository; every option of every choice as a picture on the page. And:

1. **A new level "Full" (`full`), above Close-up.** Nothing is left out because it is hidden. Whole truck at most 1,500,000 triangles, cab inside 350,000, behind the panels 250,000 (the lead's start; a measures and may change them). It is only made when somebody asks for it. **Close-up, Normal, Traffic and Far keep their limits;** what is seen through the glass gets better there too, inside the limits of today.
2. **Nothing is drawn for one cab.** A cab measures its own room and says it as numbers; a part takes those numbers. **No part is stretched:** it grows in its plain middle pieces, or a smaller one of the family comes. Buttons, screws, screens, belts and hoses keep their real size in every cab.
3. **A part is a file in a slot,** found by itself, as in 0903. A new cab gets every inside there is without a line of code, and a new part fits every cab.
4. **Everything that comes off or moves on the real one is a piece of its own,** with its zero in its hinge or its fixing, a unique plain name, and both sides drawn: outer sheet, inner sheet, thickness, the edge folded over.
5. **Left-hand and right-hand drive** from the same parts.
6. **Tested over all:** every part in all 19 sizes, both drives, doors, hatch and cab shut, half and open, with every accessory that is there: nothing through anything, nothing in the air, no light through a joint. An independent tester who drew none of it.
7. **Pictures for his OK** (`tasks/OWNER-PAGES.md`): eye of the driver, from the open door, from the bunk, hatch open, each panel taken off, a grey one of each beside links to real ones, and Full beside today's.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | What real ones have inside, behind the panels and on the frame (findings only) | GPT-6.3 Astra · High | **now** | – |
| **a** | The way: the level Full, the cab's room as numbers, slots inside and behind | Opus · High | **now** | – |
| **b** | The inside, first cab (`long_round`, three sizes) | Opus · High | a's note on `main` | pictures |
| **c** | Behind the panels, the same cab | Opus · High | a's note on `main` | pictures |
| **d** | On and under the frame: engine whole, air, brakes, steering, cables | Opus · High | a's note; 0896a and 0896b on `main` (**his OK on both is open**) | pictures |
| **e** | The other five cabs, 16 sizes; split in two when it starts | Opus · High | his OK on b and c | pictures |
| **f** | Accessories inside and outside fixed for real, sets, Random | Opus · Medium | b, c; 0883f and 0903b on `main` | line-up |
| **g** | "For a game": one truck as files another program can take | Opus · High | a's note, and his list of what the BeamNG chat needs | – |

---

# 1017p – What real ones have (findings only)

**Who:** second AI · no test run, no code · **File:** `tasks/1017/REF-inside.md`, pushed to `main` with `[skip ci]` early and again as it grows

For European trucks of today, one of about 1990 and one with a bonnet; long distance, site and town; diesel and electric. Links only, never a picture or a file of a maker. Each number with where it comes from: opened, from a search, worked out from a photo, or a guess.
1. **The inside, piece by piece:** dashboard (its pieces and joints), instruments, second screen, wheel and what sits on it, stalks, switches in their rows, gear and brake levers, pedals, seats with air spring, rail, arm rests and belts, passenger seats that fold or turn, tunnel or flat floor, bunks, fridge, drawers, lockers over the screen and the bunk, lamps, hatch, curtains with their rails, mats, linings, door with its lever, pocket, speaker and window switches. Sizes and where they stand from the driver's hip point.
2. **What changes with the cab size,** and what never changes. Day, sleeper, high, low entry, crew cab. This is the most important table: which piece grows, which is swapped, which goes away.
3. **Behind the panels:** the bare sheet-metal cab, engine-side wall, front hatch open (washer bottle, fluids, filter, fuses, wiper motor and arms, horn), the grille and lamps from behind, bumper beam and its brackets, underrun guard, steps and their frame, door inside (beam, window lift, latch, hinges, check strap), roof with its hatch and deflector struts, cab springs and tilt pump, seals.
4. **On the frame:** order from front to rear: coolers, steering box with rods, brake cylinders, discs or drums, slack adjusters, air dryer, tanks, valves, hoses and pipes in their clips and colours, batteries, fuses, cable trees, exhaust treatment, fuel and heater lines, level valves, sensors at the wheels.
5. **What moves,** about which axis and how far: doors, hatch, flaps, seat, wheel, pedals, stalks, levers, blinds, wipers, mirrors.
6. **What a game such as BeamNG asks of a vehicle's shape,** from its own public documentation: names, parts apart, file kinds, sizes, what is usual for the number of triangles. Said by them, not guessed.

# 1017a – The way

**Who:** worker · **Status:** open – can start · **Branch:** the session's
**Area:** new `core/vehicles/cab_room.py`, new folders `core/vehicles/cab_inside/` and `cab_behind/`; hooks in `cab_kit.py` (`inside`), `slots.py`, `truck_frame.py`, `modular.py` (`LEVELS`), `bake.py`, `blender/vehicles.py`; one row on the vehicle page; tests; `tasks/1017/FULL-API.md`
**Beside it:** 0885a (built, waits for his look) puts a level at the other end of `LEVELS`: look at `claude/determined-turing-n3ysjo` and choose names and order so that both fit. 0903b (built) adds files to `cab_parts/`. 0958 and 0979 (queued) change lamps, doors and wheels; 1006a the versions. Not: engines and axles (0896a, b), nice shapes.

**First, within the first third: `tasks/1017/FULL-API.md` on `main` (`[skip ci]`).** b, c, d and g wait for it.

1. **The level `full`:** made only when asked, kept and shared by module as the others. A project from before opens unchanged. "Quality" on the vehicle page gets it with the warning what it costs, measured.
2. **The room of a cab as numbers,** measured from its own body, never typed twice: floor and its steps, tunnel, walls and roof at each height, screen and windows, door openings, engine-side wall, back wall, the driver's hip point and reach, where the hands and the eye are. All 19 sizes, both drives.
3. **Slots inside:** dashboard, instruments, second screen, wheel, stalks, levers, pedals, driver's seat, passenger's seat, floor, tunnel, linings, roof lining, lockers front and rear, lower and upper bunk, under the bunk, back wall, curtains and blinds, lamps, small things. **Slots behind:** engine-side wall, front (hatch open), behind grille, behind lamps, behind bumper, inside a door, inside the roof, under the steps. What a slot's standard is, today's simple piece, stays the standard at the lower levels.
4. **How a part grows:** plain middle pieces with repeats; the family's next size below a limit; refused in a sentence. Shown with one plain dashboard, one seat and one bunk in all 19 sizes on one sheet.
5. **Panels with two sides:** from the skin that is there, each panel gets a thickness, an inner sheet and a folded edge, and is a piece of its own. The check "no light through a joint" for all cabs, from 40 directions, as a test. **Find out what the light in his second picture is:** the joint under the hatch of `long_round`, and the bright dotted edges.
6. **`with_doors` and Full together:** what stands open shows the real thing behind it, not today's dark shell.
7. **Measured:** time to make, memory, project size and render time of one Full truck beside Close-up; ten different ones that share parts.

**An independent tester** tries to break the room numbers and the growing parts.
**Done when:** the sheet of 19 sizes, the tests, the numbers · nothing at the other levels changed (stored prints) · one `[full run]`, report, queued. No page for the owner: b and c bring the looks.

---

## Report of 1017a (30 Dec 2026)

**Chat / date:** worker, Opus · High, 30 Dec 2026; branch `claude/ecstatic-maxwell-bhkjic`. High was right: what broke was the way over between levels and projects, not the shapes.

**What changed**
- **Quality on the vehicle page:** Automatic (as before) or **Full detail** for one truck, with its cost beside it. Old projects open as they were; nothing new is saved until somebody presses it.
- **Steering wheel** on the left or on the right, from the same parts.
- **The room of a cab as numbers**, 19 sizes, both sides (`core/vehicles/cab_room.py`): floor, engine tunnel, driver's hip, screen, doors, bunk, second row, the skin, the space behind every panel. Measured from the cab, none typed.
- **31 slots**, 23 inside and 8 behind the panels (`cab_inside/`, `cab_behind/`): a part is one file, found by itself, grows by repeats, gives way to a smaller one or says why not. Plain seat (2 widths, 2 slots), dashboard,
  bunk, steering wheel and one part behind the headlamp are the examples; b and c replace them.
- **Panels with two sides** at Full, each a closed piece with a name and its hinge as zero (`cab_kit.panels`); open doors show the cab, the doors keep working as pieces of their own.
- Hand-over: `tasks/1017/FULL-API.md` (on `main`).

**The light in his second picture** – four causes found by simulating what a game draws; an explanation, not proven on his PC:
1. The rubber behind the hatch was drawn twice in one place, front and back. A step on the way over that merges doubled faces leaves one side: light comes through.
2. Thin sheets have one side; Blender draws their backs too, a game does not.
3. The dots along the edges: 1 – 2 % of the triangles at rolled edges are lit from the wrong side.
4. Springs, dampers, hinges and locks under the cab are inside out.

At Full all four are mended for the cab. Axles, frame, body and wheels are not gone through: **1017g calls `kit.true_sides` on every part on the way out and merges no faces.**

**Tested and measured** (4-core cloud machine, no graphics card; truck "long_round" unless said)

| | Automatic | Close-up | Full |
| --- | --- | --- | --- |
| Triangles | 51,400 | 258,200 | 348,700 |
| Project file (compressed) | 25.6 MB (3.5) | 54 MB (9.9) | 66.3 MB (12.4) |
| Memory | 92 MB | 129 MB | 145 MB |
| Picture 640 px, 64 samples | 38 s | 36 s | 35 s |
| Put down, shapes ready | 4.8 s | 5.5 s | 5.7 s |

- First making at Full: 12 – 50 s (busy machine); an equal second truck: 0.01 s and no more file.
- Ten trucks that differ, two cabs between them: 270 MB project, 585 MB memory, 3.4 million triangles. A variant that shares its cab adds 10 – 15 MB, a new cab 31 – 76 s once.
- **Light through the joints at Full: none**, all 19 cabs, 40 directions, doors closed or as pieces.
- **Other levels unchanged:** stored prints of all 19 cabs at the four old levels, against the code before this task: no difference. They hold for one `bake.CODE`; 0979 and 0888d raise it because they
  mean to change shapes, the test then waits until `tests/cab_prints.py --record` is run again (b or c, first thing).
- Sheet of 19 sizes: `~/venv/bin/python tools/cab_inside_sheet.py --out <folder>` (`--drive right`), looked at for both sides.
- Real app: the truck page, 25 checks. PC-check line `scene.vehicles_full` and a tour stop are new. Only the owner can try the graphics card and Windows.

**Independent tester (one subagent, did not write the code)** – about 20 findings. Mended with tests: back to Automatic after opening gave an empty truck; choosing a part in a cab nobody had measured stopped;
the bunk stood in the seat, a seat in the engine tunnel; parts could stand outside the skin unseen; a latch did not go with its door; wrong names were taken silently. The rest is in FULL-API.md. It did not
reach half-open doors, a tilted cab, cranes and tanks at Full.

**Runs:** three `[full run]`s, two more than wanted. 52794023361 red: a new mark on saved lamp shapes was not in the list of saved fields (mine: the list was checked before the mark came). 52803081709 red: the
stored prints of the cabs, taken on a processor with AVX-512, do not hold on GitHub's machines without it; they are taken in one way everywhere now. The third: see the last line of this report. Before them run 52786156410 (`e057b05b1`) ran in full by itself,
because shared files had changed: red for a ship's own choice called "full", older vehicles and vans, three stored lists, the random trucks – all mended.

**Open points for the lead**
- **Older than this task, not touched** (nothing at the other levels was to change): the simple steering wheel of every cab leans the wrong way, its top towards the driver (0979, on the train on 30 Dec, mends it); black notches at the rear edge of
  long_round's roof fairing; two of 500 other random trucks have parts in one place (electric 4x2 sleeper with a gas tank: wheel; old bonnet 4x2 with container and loader crane: crane). `test_truck_frame` draws its 500 trucks
  without the new steering-wheel choice, so they stay the same 500; these two are therefore **not** covered by a test and need a small fix.
- **For b:** the drawn floor ends .13 – .41 m before the front wall and in electric / low_entry the frame comes up to 15 cm through it; under the screen the hatch reaches up to 13 cm into the dashboard's room;
  old_bonnet has only 16 cm for three pedals. All as numbers in FULL-API.md.
- **For g:** above, and the same for the 1.5 million limit: a truck at Full is at 350,000 now, so b, c and d have about 1.1 million left.
- 0885a's levels: Full is no distance and stands outside `LEVELS`, so both fit; whichever lands second runs `test_cab_full` and `test_vehicle_full`.

**Third `[full run]`:** 52816782458 on `efa1d9dbf`, green on its second attempt. On the first no test failed, but three test-suite jobs were stopped at their 19 minutes: 12 (`test_slots`, `test_tour` still going), 50 (`test_transporter_pair` 535 s against
225 s recorded, and this task's `test_cab_full`, which has no recorded time yet) and 79 (all listed tests done, Python waited for a helper process that never ended; none of this task's files in it). Only those three were run again: 10, 16 and 11 minutes.
`test_slots` takes the same 372 s with and without this task (4-core web machine, both at once). **For the lead:** this task's new test files have no recorded time; job 50 came close to its limit again, so record them from a green run.

---

# 1017b – The inside, first cab

**Area:** files in `cab_inside/` only, looks, tests, page `tasks/1017_page/b/`. Everything of p's point 1, for a modern long-distance truck, in **three sets** (plain work truck, comfort, show truck) and each piece to be chosen by itself; colours and materials: cloth, leather, plastic with grain, wood, bare floor or carpet. Screens and gauges are readable, invented, and light up with the ignition; night light inside. Everything that moves has its hinge. People can sit in it (0891d's people). `long_round` in three sizes for his OK; the parts themselves fit all 19 by a.

# 1017c – Behind the panels, the same cab

**Area:** files in `cab_behind/` only, tests, page `tasks/1017_page/c/`. Everything of p's point 3. Hatch open, doors open, cab tilted, and each panel taken off by itself: always something real behind it, with its brackets, screws, hoses and cables that begin and end somewhere. Used, dusty and clean by the app's own looks.

# 1017d – On and under the frame

Everything of p's point 4, on 0896a's engines and 0896b's axles, for every wheelbase, axle set and accessory: pipes and cables find their own way along the frame, in clips, round what hangs there, and give way when a tank or a crane is added. The engine whole at Full. Wheels with brakes that are seen through the rim. The lead completes this brief when it can start.

# 1017e, f, g

Briefed by the lead when they can start. **g** builds on `tasks/0911/GAME-EXPORT.md` (one file for the shape, one for what moves, couples and weighs) and on the list from his BeamNG chat; it says what is measured and what is a guess (weights!). It makes no mod: that is the other project's.

---

## Reports

### 1017t – Nineteen cab finishes made fine

**31 Dec 2026** · `task/1017t-finishes-fine` from 1017l at `71b8e7fe8` · [19 comparisons](1017_page/t/README.md) · [Sources](1017/full/REF-t.md) · [Checks and blind tests](1017_page/t/CHECKS.md) · [Export limits](1017_page/t/BAKING.md) · [Progress](1017/t/PROGRESS.md)

**What changed.** Six woods in matt and lacquer now follow a board cut through a tapered log. Pieces get a stable position along the log. The coat reflects across the pores. Six soft finishes have brushed ends, clipped crowns or tangled fibres. The grip has moulded 1.4 mm diamonds. The 25 accepted graphs matched 1017l. No image maps, new choices or saved fields. The library still needs 1017n and 1017r to put the choices on the cab, so there is no control or user guide change here.

**Pictures.** The same rounded sample before and after at 30 and 10 cm with a 10 mm rule. All 19 sheets are under 300 kB. Headless Chromium opened every selection at 390 and 1360 px. Source photos have rulers, dimensioned views or calibrated companion sections where available. Some close shots have no ruler. Opening lengths and fibre bundles are design estimates. These are shaded marks, without separate hair geometry.

**Independent check.** The read-only blind reviewer named three woods. I changed the figure, colour variation and openings. A fresh reviewer, blind_second, matched all six to the six names and picked microfibre and velour as possible photos. None of the woods passed for a photo at 10 cm. After I changed how individual locks turn, that reviewer confirmed the grids were gone from felt, plush and cut pile. Some marks still line up on plush. No agent wrote files.

**Measured.** On the four-core Linux CPU, the 19-sample rack took 2.000 s against 1.979 s for 1017l (1.011×) in the isolated repeat. The first run of this revision measured 1.143×. All 19 tested at 1600 and 3840 across, at 30 and 10 cm, straight on, at 20° and at 20° above the surface. After registering each 1 mm camera step, the largest shift in any sample’s mean RGB channel was 0.078/255. The clean dye reached the old area averages at 3 m. The largest lit mean channel difference was 4.13/255. The web tile gives 2.56, 5.12 or 10.24 pixels/mm. Mesh export to glTF carries colours only.

**Verification.** 84 tests passed on materials, sewing, seats and vehicle paint. The final focused repeat passed all 27 material and sewing checks. The local CI precheck passed with the release lookup unavailable. One final push requests the full run. The cloud workspace permits Git but blocks the GitHub API, so the remote verdict is unverified. No queue or merge.

**Model.** The brief specifies GPT-6.3 Astra · High. This session identifies itself as Codex on GPT-6 and does not expose a verifiable picker variant or effort. High was appropriate for the visual checks and the speed limit.

### 1017b2 – Seats and belts

Branch `task/1017b2-seats-and-belts` from 1017a `ff759d29f`. [Pictures and real examples](1017_page/b2/README.md) · [40 details from 23 photos](1017/full/REF-b2.md). Open `1017_page/b2/index.html` locally for the larger views and arrow keys. The brief specifies GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose a more precise model or effort setting. High was appropriate for the geometry and travel checks.

**What changed.** The two sample seats have become separate Work truck, Comfort and Show truck choices. The crew cab has four places with lap belts on a shared frame. Each front seat and the rear row have their own upholstery and belt colours. The front armrest can be added or left off. Standard still chooses work seats. The hip, eye, wheel and heel numbers stay as in 1017a.

The front rails and spring carry the seat, its controls and the reclining back. The head restraint, parked 48 mm shoulder belt and lifting arm move with that back. The passenger cushion tips up. Each crew head restraint and release button has its own travel. The runner travels up to 120 mm for the driver and 100 mm for the passenger, the spring 45 mm and the head restraint 57 mm. These are design estimates. Stops allow for the raised head restraint at the curved back wall and the box projecting under the bunk. Very short sleepers can leave just 2 mm of rearward travel.

**Local checks.** Before the build the three choices were missing. The first combined travel check found the raised head restraint 18 mm through the bonnet day cab's rear wall. Measuring both edges up to the extended height fixed it. The tests cover all 19 cab sizes on both sides, three sets and three positions. In all three long_round sizes the app's 1.75 m figure reaches the wheel, heel locations and lever position on both hands. The tests check soles, knees, room across the pedals, door opening and lower bunk dimensions. A full climb-in and lie-down sequence with the final fittings still needs the other inside branches.

| Triangles in the town crew cab | Driver | Passenger | Four rear places | All fitted inside slots on this branch |
| --- | ---: | ---: | ---: | ---: |
| Work truck | 21,004 | 21,316 | 24,436 | 70,044 |
| Comfort | 23,642 | 23,954 | 25,516 | 76,400 |
| Show truck | 26,184 | 26,496 | 27,556 | 83,524 |

**Independent look.** The separate seat_check agent compared the pictures with real seats. It found a bright gap, crowded buckle hardware and issues at the crew frame and under-bunk box. I closed the gap, moved the fittings, adjusted the seat stops, curved the shoulder and cushion edges and cut the slot in the belt tongue. The second look confirmed the joint and all 60 box checks. The cloth pattern, shoulder contours and wear folds remain simpler than in the photos. The pictures show clean finishes with preview lighting. In the app the new finishes use the vehicle grain, age and dirt controls.

**1023a** at `ccce9b7a8`. Both checks on the seats alone were clean. No seat touched another cab fitting in the sampled door and seat sweeps on long_round high, site short day, electric low entry, town crew and old_bonnet day. On the combined models the checker also reports a rear beam against the tunnel (67 mm on long_round), doors with no floor, an unsupported plug board hoop on electric and a loose air pipe end on town. Those parts belong to other work. The parked belts do not route themselves around a person. The lead still needs to check the assembled cab with 1017b1, b3 and b4 and collect the owner's comments.

**Separate frame finding for the lead.** Giving the random frame generator three new seat choices changed which 500 trucks it drew. Seed 357 then gave a loader against a container (60 × 80 × 420 mm intersection of the test boxes). I replayed the same saved specification without any seat choices on the original `ff759d29f` and got the same collision. To repeat, use long_round high, 4x2, 20-foot container, XS loader behind the cab in bed pose, remote, hook, no jib, automatic legs, wide twins, 315/70 R22.5. The frame fixture now leaves the three seat fields out alongside the steering side to keep all 500 original combinations. All collision assertions stand. The seat test separately compares the pieces, positions and directions outside Full with and without the choices. The loader clearance needs its own fix.

**Verification and handoff.** All 197 cab room, Full and light checks passed across the local runs, including the stored comparisons at the other levels. The final 38 also ran in parallel so I stopped the serial repeat when it reached them. All 26 seat tests, six vehicle discovery tests, 14 Full vehicle tests and the original 500-frame sample passed. The guide built. The local CI checks for groups, functions, counts and pending entries returned no problems. I checked the gallery with all 12 pictures in memory at widths of 1360 and 390 pixels. The final push requests the full GitHub run. No queue or merge.

**Correction after [run 52860836157](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52860836157).** With multiple seat families, a saved list in place of a seat name reached the family lookup before validation. I reproduced the crash in `test_nonsense_never_crashes`. Only strings now go to the lookup. The layout reports a bad value and uses Standard. A new test covers lists and objects in all three slots. All 27 seat and 151 truck-frame tests passed locally after the change. The same run reported a different Near fog lamp rim count for long_square (108 triangles against 92). The exact check passed again locally on this branch and on the unchanged 1017a base. I left the lamp and stored prints alone. One corrective full run requested.

### 1017l – The materials of a cab

**31 Dec 2026** · `task/1017l-cab-materials` from 1017b2 at `3011a6579` · [Owner sheet](1017_page/l/README.md) · [Material API](1017/MATERIAL-API.md) · [Progress](1017/l/PROGRESS.md)

**Built.** 44 finishes, including six weaves, four hard plastic grains and six woods in both matt and lacquer. Each piece declares allowed families and a standard. The choice holds a stable key, sewing pattern, up to three colours and stitch length. Unknown choices return a warning. A curved panel can carry a seam, double seam, welt, raised diamonds, padded channels or covered buttons. Thread follows the bent length. The ten example seats use 28,704–33,404 triangles apiece. The helper checks the remaining allowance before adding detail.

**Wear and memory.** Grain, sheen, recesses and scuffs are procedural. The shader reads vehicle dirt, mud, salt, age and the cab share. A grip or shoulder patch polishes at a different rate from a sheltered edge. The Blender test read roughness from two patches using the vehicle controls. All 44 shaders together added zero images, so cab picture memory stays at 1×. The review JPEGs are separate from the app.

**Pictures.** The same seat and panel at 1 m and 30 cm, day and lamp, plus ten seat and wheel sets and two extra wear views. All 56 JPEGs are below 300 kB. Headless Chromium opened every selection at 390 and 1360 pixels wide. The links go to eight real cab photos. All renders use our own shapes. Grain and stitch sizes are design estimates.

**Independent check.** The read-only cab_comparison agent compared the renders to all eight photos. It found false stripes at 1 m, shallow-looking button pulls, regular cracking and thread corners lit from the wrong side on a tight bend. I averaged unresolved repeats, deepened the folds, varied the hide and split the thread normals. The repeat comparison confirmed the folds and distance views, and 60 further bends had no reversed corners. I softened the old leather’s cracks further after that check. It still represents a deliberately distressed finish.

**Handoff.** 1017n and 1017r choose and apply the finishes on the actual parts. The existing vehicle shelf picks up base looks. The handover shows how to draw the detailed shader and supply the contact patches. No cab part, control, project field or user guide changed here. The display wheel and the hard finishes on the test seat serve only for comparison. The lead has the owner check the pictures before queueing.

**Model.** The brief names GPT-6.3 Astra · High. This session identifies itself as Codex on GPT-6 without exposing the exact picker variant or effort. High was appropriate for the geometry and render checks.

**Verification.** On Linux with Blender 5.2.3, the area run passed 100 tests across materials, sewing, vehicle discovery, 1017b2 seats, vehicle paint and saved fields. The final focused run passed 30 tests, including five additional checks on triangle allowances. Local CI precheck passed. This environment permits Git pushes and blocks the GitHub API, so the release lookup and remote verdict are unavailable here. One full run requested on the final push. No queue or merge.
