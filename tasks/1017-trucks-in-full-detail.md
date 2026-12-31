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

### 1017b4 · Floor, pedals, levers and linings · second AI

[Pictures for the owner's look](1017_page/b4/README.md) · [Local comparison page](1017_page/b4/index.html) · [40 observations from 21 photos](1017/full/REF-b4.md)

Built on 1017a at `ff759d29f` on `task/1017b4-floor-controls`. Only the running line went to main (`a43f83170`). The reference sheet went to the task branch first, as the owner requested. No queue or merge.

**What changed**

- All eight slots have separate Work, Comfort and Show choices with their own trim colours. Standard gives Work. The floor follows the toe board, with insulation, heel patches and a grooved sill. The engine cover has hollow shoulders, seal, cap and screws. The side trim follows the openings. The headliner follows the crown across and along the roof.
- The two pedals hinge at the floor. The accelerator stays on the driver's right. The selector and park control move to the inboard side of the driver's seat. Travel is 15° on the brake, 12° on the accelerator, 14° on the selector, 13° on the park lever and 5 mm on its release. The dimensions and stops are design estimates.
- Position lamps light the night strips. Cab light runs the diffuser and the two optional reading lights. The passenger tray holds papers or a phone, a pen, and in Show a folded pair of sunglasses. Existing materials carry the app's condition settings. The guide and What's new describe the choices.
- The 1600 × 1000 pictures show the three long rounded cabs in Cycles. Each view has a link to a real example. The comparison uses the same sleeper at Close-up and Full. Day and night use studio fill. Work and Comfort use clean base materials, Show the full shaders. The shots are for visual review. Some predate hidden changes to the stops and pan. The views through the open door were taken again after fitting the sill.

**Independent look and corrections**

The comparison agent opened the real photographs and checked the renders and meshes independently. The tread proportions, mat border and tunnel shoulders read well. The cap, gaiters, lighting fit and sender hardware needed work. Added R N D lettering, opened the gaiter throats, seated the reading lights, moved the buffers clear of the senders and ran the leads from sender to grommet. The agent measured the arm-to-buffer gaps in mm at rest, half and full travel. Brake 10.45 / 5.48 / 0.32, accelerator 8.49 / 4.46 / 0.32. The tests also check the stem stops inside both gaiters.

**Checks**

- The first choice test failed on the missing floor field. Local runs passed using Blender's Python module. The first combined run of `test_cab_trim.py` and `test_cab_room.py` passed 171 cases. The expanded trim suite passed all 49 and the last pan adjustment passed the 18 affected cases again. The 46 cases in `test_cab_light.py` and `test_cab_full.py` passed, including lower-level prints and joint rays. Four targeted `test_vehicle_full.py` cases passed (Full and back, split parts, lamp save and reopen, page selection). Ruff passed on the new Python files. The guide built. Both picture pages were checked for all 28 images, source links and dimensions, and the HTML controls were exercised in Node.
- All 19 sizes, both driving sides and all three sets were checked for fit, materials and travel. The app's standard person reached each pedal and grip separately in all six long-round seating positions, with heel and knee clearances checked. A mixed right-hand specification with a blue carpet edge survived writing and reading. Across the three sets the largest single slot was the headliner at 18,768 triangles (limit 45,000). The eight parts together peaked at 54,452. The extra-high Show interior including the other 1017a parts had 78,188 (limit 350,000).
- 1023a at `ccce9b7a8`, detailed inspection of Show trucks, first closed and then both front doors open with the five controls at their stops. No finding named a b4 part. Other findings, closed / open, were long_round high 48 / 46, site day 11 / 11, electric low_entry 28 / 28 and town day 9 / 9. Examples include brake hoses at chassis rails and lamp cables at rear lamp arms.
- A separate triangle intersection check caught thin contacts. The pan now clears the door pockets and leaves space around the damper and tilt arm. The electric low deck rises over the wheel crown. The underside is open to the inverter and engine under the tunnel. Rechecked the town spring head after extending the opening under the seat.

**For the lead**

The pictures still show 1017a's seats, dashboard, wheel, bed and door fittings. The old bunk box occupies the rear of the tunnel and a curtain touches a side seam in the high cab. Recheck with b1–b3 and c2 together. The original inner shell stays behind the fitted panels to close the reveals. The last roof bay meets that skin. Other bays leave about 11–14 mm behind them in the high cab, and the wall clips reach the room boundary with about 20 mm to the old skin. No hidden backing frame was added. Entry and lying down with the final furniture, every accessory with the cab tilted and hatch open, and wear at every slider setting remain unverified. The lead shows the pictures before queueing.

**After the first full run**

[Run 52860847708](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52860847708) found two cab regressions. The first changed the field list of new Automatic trucks and let a damaged choice reach a dictionary lookup. The eight finish fields now appear at Full and retain saved choices in Automatic. An invalid list or dictionary goes through the normal problem report. Both failing truck tests passed after the change. The 500 seeded trucks in `test_truck_frame.wild` wrote identical specifications to 1017a, checked one by one.

The changed random sample exposed three exterior clashes. Replaying the same exteriors on an untouched `ff759d29f` reproduced all three. For the lead's frame work, the seeds below are from `f3a890b6d`.

| Seed | Truck | Contact |
| --- | --- | --- |
| 17 | Site day 6×4 sweeper, right brush down | Sweep gear and hydrogen pack |
| 66 | Electric sleeper 4×2, XS loader behind the cab, jib in bed position | Loader and swap body |
| 136 | Site day 6×2 steered, axle down, single tyres, propane | Wheels and tank |

**Lamp helper on save.** The owner approved one small change in `fresing_render/blender/vehicle_pieces.py`. In `full_library` each Full shape keeps a reference to its lamp carrier. That is the only change in this file. Before the fix, `test_full_cab_lamps_survive_reopening` saved and reopened the Comfort truck, found the dome, both reading lights and both night lights, then failed because the carrier had gone. Looking up the library recreated it (73 objects became 74 in the existing test). The new test now finds the saved object, checks that the library reuses it and verifies its removal with the truck.

After correction all 151 truck frame tests, all 14 Full vehicle tests and the combined 60 cab trim and truck pieces tests passed locally. The first run also reported a Windows Edge timeout on `web3d.surroundings` after 45 seconds. No web export code changed. The corrective push carries the replacement `[full run]` allowed after a red run. Check the current commit's Actions result before taking it forward.

The brief specified GPT-6.3 Astra · High. The runtime identifies itself as Codex on GPT-6 and does not expose a more precise picker label or effort setting. High was appropriate for the geometry and travel checks.
