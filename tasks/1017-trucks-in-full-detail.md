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
| **b1 – b4** | The inside, in four parts side by side (brief at the end) | GPT-6.3 Astra · High | **now**, from a's branch | pictures, each |
| **c1, c2** | Behind the panels, in two parts | GPT-6.3 Astra · High | **now**, from a's branch | pictures, each |
| **d** | On and under the frame: engine whole, air, brakes, steering, cables | Opus · High | 1019c, then 1019a on `main` | pictures |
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

# 1017b1 – b4, c1, c2 – Inside and behind the panels, in six parts side by side (30 Dec, night; in place of one long b and c)

**Who:** second AI, one chat a part · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1017<part>-…`, from 1017a's finished branch `claude/ecstatic-maxwell-bhkjic` · **queued never by you:** the lead shows him the pictures first
**GitHub is short of test machines (30 Dec: 1,000 pieces waiting).** Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.

| Part | What | Slots (files of your own in `core/vehicles/cab_inside/` or `cab_behind/`) |
| --- | --- | --- |
| **b1** | The driver's place: dashboard, instruments, screens, wheel, stalks | `in_dashboard`, `in_instruments`, `in_screen`, `in_wheel`, `in_stalks` |
| **b2** | Seats and belts, for driver, passenger and crew | `in_driver_seat`, `in_passenger_seat`, `in_rear_seats` (you alone may change `cab_room.DRIVER`) |
| **b3** | Where one sleeps and stows: bunks, lockers, fridge, back wall, curtains | `in_bunk_low`, `in_bunk_high`, `in_under_bunk`, `in_lockers_front`, `in_lockers_rear`, `in_back_wall`, `in_curtains` |
| **b4** | Floor, tunnel, pedals, levers, linings, roof lining, lamps, the small things of a driver | `in_floor`, `in_tunnel`, `in_pedals`, `in_levers`, `in_linings`, `in_roof`, `in_lamps`, `in_things` |
| **c1** | Behind the front: engine-side wall, hatch open, grille, lamps, bumper | `behind_engine_wall`, `behind_hatch`, `behind_grille`, `behind_lamps`, `behind_bumper` |
| **c2** | Behind doors, roof and steps | `behind_door`, `behind_roof`, `behind_steps` |

**Read:** `tasks/1017/FULL-API.md` on the branch, whole · `tasks/1017/REF-inside.md`, your part · `tasks/1007/j/REVIEW-2nd.md`, "Before each starts", 1017b or c.
1. **Look first:** 20 photos of real ones, opened, with close ones, of at least four makers; `tasks/1017/full/REF-<part>.md`, to `main` with `[skip ci]` early: 40 rows in the order one sees them, pieces in mm, how fixed, material, wear, source. Links only.
2. **Build from the top of your list,** for a modern long-distance truck, in **three sets** (work truck, comfort, show truck) and every piece to be chosen by itself. First `long_round` in its three sizes, then all 19 cabs by a's rules, left and right drive: nothing is stretched, a button keeps its size.
3. **It holds at 50 cm:** gaps, seams, folded edges, screws, thickness; cloth that sags and creases where one sits; grain; dirt and shine where hands and feet go. New to worn by the app's own sliders. Colours as choices.
4. **It works:** what moves is a piece with its hinge and its true stop (seat on its rail and air spring, arm rest, bunk up, locker lid, pedal, lever, stalk, wheel, latch, window lift, wiper arm). **It is fixed to something:** hoses, cables and rods begin and end in a named part (c: the washer hose goes from bottle to jet).
5. **Everybody fits:** the app's driver sits, reaches the wheel, pedals and levers, gets in through the door, lies on the bunk; knees and heels go through nothing.
6. **Screens and gauges** (b1) are readable, invented, lit with the ignition; night light inside (b4).
7. Limits: a slot 45,000 triangles, all inside 350,000, all behind 250,000 (count the others' share as a's table says); nothing changes at the other levels (`tests/cab_prints.py`).
8. The checker (1023a's branch) on `long_round`, `site` and `electric`: nothing in each other, nothing in the air, no light through a joint.
9. **Pictures** in `tasks/1017_page/<part>/`, 1600 wide: driver's eye, from the open door, from the bunk (c: hatch or door open, each panel taken off), 50 cm close, day and night, one grey, each set; below each a link to a photo of a real one. An agent that did not build it says what is the photo's equal and what is not; that is mended first.
10. Tests, `changes/<part>.md`, one `[full run]`, report below, "READY FOR THE LEAD: 1017<part>".
Beside you the others work in the same folders: only your own files; a shared number (`cab_room._places`, `FAMILIES`) only in your slots' lines.

# 1017j – The cab's six parts made one (31 Dec, lead)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1017j-one-cab`, from 1019c's finished branch `task/1019c-trucks-in-one` (1017a, 0896a, 0896b, 0903b) · **Starts:** when 1019c's run is green (his OK is there, 31 Dec); page "Truck cab in full detail" (https://claude.ai/artifact/4eTXJUXDM6dnpBRFv8U1TZ) · `changes/1017j.md` in place of the six
**Merge in:** `task/1017b1-drivers-place`, `task/1017b2-seats-and-belts`, `task/1017b3-sleeper`, `task/1017b4-floor-controls`, `task/1017c1-behind-front`, `task/1017c2-door-roof-steps`. Their chats do not go on after what stands in `tasks/answers/2026-12-31.md`. Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
1. **One fault stood in all six runs** (52860836157, 52861162267, 52860847708, 52859576138): `cab_room.fields` looks a stored list up in a table (`unhashable type: 'list'`, `test_truck_frame::test_nonsense_never_crashes`). b2 has mended it: its way is taken once.
2. **More choices drew other trucks by chance** (`test_no_two_things_stand_in_one_place`: wheel in the gas tank, sweeper in the hydrogen tanks, loader in the container; b2 shows it on 1017a without any new choice). They are real clashes: mend them at the frame, do not leave seeds out. New choices also change which truck a number draws: the table of uses gets a new version, old numbers keep their truck (1019c's reds). b4's `test_saved_and_opened` (one object too many after opening), b2's `test_nothing_changed_below` (fog lamp's rim, wheel).
3. **All six in one cab,** all 19 sizes, both sides, each set and 200 mixtures by chance: seat through its whole way against pedals, console, bunk box; knees and hands of the app's person at wheel, pedals, levers; bunk down and up; door, hatch and tilt with everything in; door lining (b4) on the door's frame (c2); tunnel cover against bunk box; floor against engine and tank of 0896a. The checker (1023g's) on ten whole trucks: no row of the cab without its reason.
4. **Limits:** inside 350,000, behind 250,000 triangles, counted with all six; times to make a truck at Full and to turn the view, before and after; lower levels unchanged.
5. **One set of choices for a user:** "Work truck", "Comfort", "Show truck" for the whole cab in one click, then piece by piece; one guide section; names the same in all six.
6. **His answer (31 Dec):** good, goes in; "have everything fit together" is this task's first duty. More types, materials and accessories are l – r, not here. **b1's red run besides:** `test_vehicle_full::test_a_lamp_only_full_has`, the PC check `heavy.web3d_turn`; **b4's:** the vehicle page's real-app test (`ui_test_truck_page.py`).
7. **Pictures of the whole cab,** `tasks/1017_page/j/`: driver's eye, through each door, from the bunk, hatch open, tilted, day and night, three sets, 50 cm at eight places; an agent that did not build it compares with photos. The lead shows him.
8. **Added 31 Dec, 13:00: 1017l and 1017m are finished too and come in last,** each as one merge of its own, so that either can stay out if he says no: `task/1017l-cab-materials` (from b2; it lacks a row for its files in `tools/colour_inventory.py`; its other red is b2's), `task/1017m-things-in-the-cab` (from b4; `test_cab_full::test_nothing_changed_below`, and suite 79 stopped at its 19 minutes: look whether `test_cab_things.py` is too long). m's places against the real seats, dash and bunk of b1 – b3: m tried them with the older ones only. Materials go on the pieces in n and r, not here.
9. **Not here:** what the three readings k1 – k3 found (n, o, q). Only what would make two of your six parts stand in each other is mended now: the two tilt bearings, chassis against cab, one of them in the low cab's seat rail (k3, row 1); the added cooler through the old bonnet's fan ring (k2, row 1).
One `[full run]`, report, "READY FOR THE LEAD: 1017j". The lead queues it with `--also` for 1019c's and the six numbers as needed.

# His answer to the cab's six parts (31 Dec, 01:40)

"looks pretty good, want even more options, much customization and options for materials and different types and have everything fit together. And better materials and detailed objects. And accessories and personalisation parts and accessories. Also name tags to place in windshield for driver and passengers. Want to be able to have stock interior to fully detailed and redone interiors in all kinds of parts materials and colours. And the technical space in hood should be more realistic and accurate. And check the engineering details for the frame parts behind the panels"
→ The six go in as the base, joined by **1017j** ("everything fits together"). Then:

| Part | What | Starts |
| --- | --- | --- |
| **k1** | Reading: interiors from stock to fully redone, types, materials, accessories, name plates | **now** |
| **k2** | Reading: the technical space under the front hatch, as it really is | **now** |
| **k3** | Reading: the engineering of what lies behind the panels | **now** |
| **l** | Materials of a cab: leather, cloth, wood, metal, lacquer, with stitching and patterns | **now**, from b2's branch |
| **m** | Accessories, personal things and name plates | **now**, from b4's branch |
| **n1, n2** | More types of every piece inside (n1 driver's place and seats, n2 bunks, lockers, floor, roof) | j, k1 |
| **o** | The technical space built again | j, k2 |
| **q** | The frame behind the panels, mended | j, k3 |
| **r** | From stock to fully redone: whole interiors in one click, at random, saved as his own | j, l, m, n |

# 1017k1, k2, k3 – Three readings (findings only)

**Who:** second AI, one chat a part · **Model:** GPT-6.3 Astra · High · no code, no branch, no test run · **File:** `tasks/1017/full/REF-<part>.md`, to `main` with `[skip ci]` early and again as it grows · links only, no pictures of others, no maker's name or badge in what is proposed for the app
**k1 – Interiors, stock to redone.** 60 photos opened: stock cabs of seven makers, owner-driver trucks, show trucks (Dutch, Scandinavian, Italian, British, American style). 1. Every piece one can choose or change: how many real **types** that differ in shape (wheels, dashboards, seats, consoles, floors, headliners, beds, lockers, curtains, tables, fridges), each with what differs in mm. 2. **Materials:** which on which piece, stitch and pattern (diamonds, pipes, buttons, perforated), piping, wood, carbon, brushed and polished metal, paint; how each wears. 3. **Accessories and personal things:** at least 80, with size, where and how they are held, how often: table over the dash, coffee maker, microwave, television, extra lamps and light strips, cups, trays, phone and tablet holders, radio set with its hand piece, mascots, pennants, fringe, curtains in the screen, mats, cushions, helmets and vests, papers, bottles, shoes. 4. **Name plates in the windscreen** for driver and passengers: sizes, forms, plates with lamps, where they stand, how they are held, lettering kinds, what the driver's view must keep free. 5. **Five steps** from stock to fully redone, and ten whole interiors that belong together.
**k2 – Under the hatch.** On cab-over trucks with the front hatch open, at least six makers, service sheets where one can open them: what is really there and what is not (coolant and washer filler, oil filler and dipstick, clutch and steering fluid, wiper motor and linkage, heater intake and filter, condenser or cooler, horns, fuse and relay boxes, bus connectors, hatch stays and lock, cab lift pump), each with size in mm, place, bracket, hose and cable from where to where, what differs between makers, sizes and electric trucks; and for `old_bonnet` the whole engine bay. Then **row by row against 1017c1's branch** (`task/1017c1-behind-front`): right, wrong, missing, in the wrong place, too neat. A drawing with sizes for three cabs (`long_round`, `site`, `electric`). Known already: the cooler sits where it gets no air, the fuse board looks into the weather, everything is arranged too evenly.
**k3 – Behind the panels, as an engineer.** The structure of c1, c2 and 1017a (branches `task/1017c1-behind-front`, `task/1017c2-door-roof-steps`), against how cabs are really built: sections and thickness of pillars, sills, roof bows and door beams, how each load gets from hinge, lock, step, seat belt, bunk, mirror and cab mount into the next part, flanges, spot welds, bolts, holes for paint and water, crash and roll-over parts, cab mounts, tilt hinge and lock. For each part: what carries what · is it held at all its ends · could it be pressed, welded and put together in some order · gaps for tools and movement · sizes against a source or "guess". With 1023g's checker (`task/1023g-checker-better`) and by hand on three cabs. Worst first: would fall off or tear · could not be built · could not move · looks wrong. Fix rows: file, part, mm, size of the work.
"READY FOR THE LEAD: 1017k1 / k2 / k3".

# 1017l – The materials of a cab

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1017l-cab-materials`, from `task/1017b2-seats-and-belts` · **Area:** new `core/vehicles/looks/cab_*.py`, new helper `core/vehicles/cab_inside/_sewn.py`, tests, `tasks/1017/MATERIAL-API.md`. Not the six parts themselves: r and n put them on. Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
1. **At least 40,** in families: leather (smooth, grained, perforated, old), imitation leather, velour and plush, woven cloth in six patterns, suede kind, rubber and sprayed skin, hard plastics in four grains, felt and carpet, wood (six kinds, matt and lacquered), carbon, brushed, polished and painted metal, piano lacquer, clear plastic. Each true at 30 cm: grain in mm, gloss, how light runs over folds, how it wears **where** it is touched.
2. **Sewn work as shape:** seam, double seam, piping, diamonds, pipes, buttons, that bulge and follow the piece; stitch length and thread colour as choices.
3. **One way for a piece to say "what may I be made of"** (a list of families, a standard) and for a user to choose material, pattern and up to three colours; what is stored is small and lasts.
4. New to worn and clean to dirty by the app's own sliders. No picture files of others; picture memory of a cab at most 1.5 x today's.
5. Sheet and pictures `tasks/1017_page/l/`: every material on the same seat and panel, 30 cm and 1 m, day and lamp; ten seats and wheels made with them; photo links; an agent that did not build it compares.
One `[full run]`, "READY FOR THE LEAD: 1017l". The lead shows him.

# 1017m – Accessories, personal things and name plates

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1017m-things-in-the-cab`, from `task/1017b4-floor-controls` · **Area:** new `core/vehicles/cab_things.py` (the places), new folder `core/vehicles/cab_things_list/` (one file a thing, found by itself), their looks, in `cab_room.py` and `modular.py` only the call; tests, `tasks/1017/THINGS-API.md`, `changes/1017m.md`, guide text in the report (1017j joins the guide). Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
1. **Places, not one slot:** on the dash (several), foot of the windscreen left, middle and right, sun visor, over the screen, mirror pillar, console, door pocket, back wall, bunk shelf, under the roof, floor. Each place says how much room there is and what a thing is held by. **As many things as fit;** what does not fit is said in a sentence; nothing in the driver's view, at pedals, wheel, lever, airbag, door or bunk's way.
2. **Name plates first (his wish):** for driver and up to three passengers, own text typed in, at the foot of the windscreen, readable from outside; at least eight forms (number-plate kind, engraved metal, wood, lacquer, lit from behind, neon kind, small flag plate, cloth pennant), six letterings from the app's own fonts, colours, size; long names get smaller letters, never cut off; accents and other scripts work or are said. The names are the user's own words: stored in his project only, never in a report or a file for support (`python3 tools/notes.py report`), not on trucks made at random (those take invented first names).
3. **At least 40 things** in the first round: table over the dash, coffee maker, cup and holder, phone and tablet holder, radio set with hand piece, television, light strips, extra switches panel, trays, tissues, bottle, papers and clip board, lunch box, cushions, blanket, mats, slippers, helmet, vest, gloves, sunglasses, fringe and short curtains in the screen, pennants, a small tree with scent, dice, invented mascots, a model truck of our own, photo frame with an invented picture. Own shapes; no brand, no known figure.
4. They stand true: cable to a socket, foot or pad, sag, small crookedness by number. Detailed at 30 cm. What swings or lights is a move or a lamp.
5. **Tidy to lived in:** one choice "nothing · a few · lived in · full", by number, that belongs together; every thing also by hand.
6. All cabs of 1017a, both sides; inside with everything ≤ 350,000 triangles; a new saved field follows `docs/dev/project-format.md`.
7. Pictures `tasks/1017_page/m/`: name plates from outside, day and night, and from the driver's eye; four cabs from empty to full; twelve things at 30 cm; photo links.
One `[full run]`, "READY FOR THE LEAD: 1017m". The lead shows him.

# 1017n1, n2, o, q, r – The next round (complete, 31 Dec, 13:00; all wait for 1017j, "READY" on its branch is enough)

**His words:** "want even more options, much customization and options for materials and different types and have everything fit together … stock interior to fully detailed and redone interiors in all kinds of parts materials and colours … the technical space in hood should be more realistic and accurate. And check the engineering details for the frame parts behind the panels."
**All:** second AI, one chat a part · **Model:** GPT-6.3 Astra · High · from `task/1017j-one-cab` · every push `[skip ci]`, only the last one `[full run]` instead · no maker's name or badge · all 19 sizes, both sides, or a sentence why a size cannot have it · 1023g's checker without a new row · inside 350,000, behind 250,000 triangles · lower levels unchanged · saved trucks unchanged · pictures `tasks/1017_page/<part>/` with photo links, an agent that did not build it compares · the lead shows him · "READY FOR THE LEAD: 1017<part>"
**Order: q first** (it moves what the others are fixed to: floor, posts, hinges); **o, n1, n2 can run beside it** and take q's branch in once before their run; r last.

## 1017q – The frame behind the panels, mended

**Branch** `task/1017q-frame-that-holds` · **Area:** `cab_kit.py`, `truck_space.py`, `chassis/rails.py`, `cab_room.py` (floor, mounts), `cab_behind/_mounts.py`, `door.py`, `roof.py`, `impact.py`, `steps.py`
`tasks/1017/full/REF-k3.md`: its ten fix rows in their order (row 8 with o, row 10 is 1031a's). **Rows 1 – 5 are the task:** 1. one tilt pivot a side for chassis and cab, no second bearing in the low cab's seat rail, pin axes together through the whole tilt; 2. a closed ring of posts and sills with a floor that carries both rows of seat bolts; 3. springs, rear locks and tilt cylinder that hold without a jump, true stroke and stop; 4. door hinges whose pins stand still in the cab (they wander up to 74 mm today), check strap, lock that meets its keeper; 5. steps, guard and towing eyes with steel all the way to the rails. Then 6, 7, 9.
Each row: k3's own measurement before and after for `long_round`, `site`, `electric`, and a test over all 19. The door through 0 – 100 %, the cab through its tilt, 25 steps each: nothing in each other. Drawing only: no claim of strength.
**Pictures:** the bare frame of three cabs from four sides, grey and in primer; door open, cab tilted, steps from below; a cut through sill, post and roof.

## 1017o – The technical space, built again

**Branch** `task/1017o-under-the-hatch` · **Area:** `cab_behind/service.py`, `bulkhead.py`, `cooling.py`, `lights.py`, `cabs/old_bonnet.py`, new files in `cab_behind/`
`tasks/1017/full/REF-k2.md`: its three layouts with sizes ("Three dimensioned layouts"), the 40 rows, the six fix rows. **What the driver reaches is one thing, what holds the fluid another:** fillers and dipstick where a hand comes, tanks behind and below them with a true volume (the washer tank holds 0.6 l today), the cooler pack on the frame, where air gets to it; the wiper drive on both feet, a full sweep with every pin fastened; fuses dry; every hose and cable from a thing to a thing, clipped, with slack where the cab tilts; hatch stays, lock, striker, seals, drain. Electric trucks have what they really have there. `old_bonnet`: the whole engine bay, engine one piece from above and below. Not laid out too evenly.
**Pictures:** hatch shut, half, open on `long_round`, `site`, `electric` at 3 m, 1 m, 50 cm; bonnet open from both sides; new, used, old.

## 1017n1 – More types: driver's place, seats, floor · 1017n2 – More types: bunks, lockers, roof, tables

**Branches** `task/1017n1-types-in-front`, `task/1017n2-types-behind` · **Area:** `cab_inside/`, a file a type
`tasks/1017/full/REF-k1.md`, "Shapes worth separating", each with its sizes and its "check at the edges". **n1:** steering wheels 6, columns 3, dashboards 6, instruments 4, seats 6, bases 4 and arm rests 3, gear controls 5, consoles 5, floors 6, door linings 4. **n2:** roof linings 5, lower beds 6, upper beds 3, lockers 7, curtains and pelmets 6, tables 6, cold storage 5. What b1 – b4 have counts; a colour or a size is no type.
1. A type stands only in a cab where it fits with the others chosen (seat through its way, door shelf, hatch, bunk down, knees, view); what does not fit is grey **with its reason**, and what would have to change is named.
2. Each says what it may be made of (`tasks/1017/MATERIAL-API.md`, 1017l), with a standard; sewn work from l's helper follows the piece.
3. The app's person sits, reaches wheel, lever and pedals, lies in each bed.
4. Pictures: every type at 50 cm on a sheet; ten cabs that mix them; three from the driver's eye.

## 1017s – The personal things and the letters, drawn as they are (starts now, does not wait for j)

**Branch** `task/1017s-things-drawn-true`, from `task/1017m-things-in-the-cab` · **Area:** `cab_things_list/`, `cab_things.py` only for the letters · one `[full run]`
The lead on m's pictures (31 Dec): the places, the amounts and the rules work, but at 30 cm most of the 43 things look like toys: thick, round, one colour, spotless, no writing, no wear. And the letters on the plates are made of blocks and dots.
1. **Letters first.** Real outlines from the fonts the app already ships or may use (`THIRD-PARTY-NOTICES.md`; a new one only after its licence is read at its source): a number-plate kind, a round sans, a serif, a script, a narrow one, a stencil. Engraved is cut in, neon is a bent tube with its ends and holders, wood is routed, lacquer is raised, the pennant is stitched. Accents, long names and what a font lacks as m made it.
2. **All 43 against photos** (`tasks/1017/full/REF-k1.md`, "Personal kit and accessories": sizes and pictures): true thickness and edges, the parts one knows a thing by (hinge, seam, cable with its plug, screw, label without a brand, dial, stitching), materials from 1017l where it is cloth, leather or wood, a true colour range in place of one accent for all.
3. **Used:** by the cab's own wear and dirt: rubbed edges, a stain, a cable that hangs, papers that curl; new when the cab is new.
4. **Ten more** that k1 found often and m lacks, by k1's own order of how often.
5. Limits as in m; far away a thing is as light as today; names, places and saved choices of m stay.
**Pictures** `tasks/1017_page/s/`: each thing before beside after at 30 cm, eight plates by day and night from the road and from 50 cm, the cab at "Lived in". "READY FOR THE LEAD: 1017s". It goes into 1017j when that is still open, otherwise after it.

## The owner on 1017l and 1017m (31 Dec, afternoon)

- **1017m, not yet:** "Not yet happy with all the personal things and nameplates. These should be more realistic not just plain simple models." → **1034** (first the way, on six things built twice; then all things by it). 1017s has the letters of the plates right; it goes into 1017j in m's place, so that names, places and sizes are there.
- **1017l:** "Looks ok, dubbele check that all of them have a good resolution and if they do I accept." The lead looked at all 44 at 30 cm by day. They are worked out by sums, not taken from picture files, so they do not get blocky from close by. **25 are good. 19 are not:** velour, plush, suede, microfibre, felt and cut pile are a smear without a fibre; the six woods, plain and lacquered (12), show the same drawn wavy lines, no pores, no rays, no board; the rubber grip shows no pattern. → **1017t**. The 25 are accepted.

## 1017t – Nineteen finishes made fine (starts now, beside 1017j)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch** `task/1017t-finishes-fine`, from `task/1017l-cab-materials` · **Area:** `core/vehicles/looks/cab_surface.py`, `cab_materials.py`, `tests/test_cab_materials.py`, page. The other 25 stay to the number. Every push `[skip ci]`, the last one `[full run]`
1. **Photos first:** each of the 19 at arm's length and as close as one finds it, with a scale in the picture; what is seen at 1 m, 30 cm, 10 cm, in mm. Links in `tasks/1017/full/REF-t.md`.
2. **Woods:** growth rings cut as a board is cut (flames in the middle, straight at the side), pores of the length and width of that wood, rays in oak and maple, colour between boards; veneer on trim has one figure, not a repeat. Six woods that a joiner tells apart without the name. Lacquer lies over it with a depth.
3. **Pile and nap:** single tufts or fibres at 10 cm, light and dark where a hand went over it, edges where it wraps round the seat. Felt is matted fibre, not cloud.
4. **Grip:** its real pattern (diamond, dot, rib) in mm.
5. **Sharp at every distance:** 30 cm and 10 cm at 1600 and 3840 wide, straight and at 20°; nothing that flickers when the camera moves 1 mm; from 3 m the same colour as today. Say too what happens where the look is baked to a picture (3D web page, game): how many pixels per mm, and which of the 44 suffer.
6. Render time at most 1.15 x today's; numbers.
7. **Page** `tasks/1017_page/t/`: before, after and a photo link, at 30 cm and 10 cm; a fresh subagent names the wood without the title and says which it takes for a photo.
"READY FOR THE LEAD: 1017t". Goes into 1017j when that is open, otherwise after it.

## 1017r – From stock to fully redone, in one click

**Branch** `task/1017r-whole-interiors` · **Starts:** n1, n2 READY · **Area:** new `core/vehicles/cab_sets.py`, the vehicle page, guide, lesson, tour, PC check · `changes/1017r.md`
1. **Five steps** (k1 "Five degrees of refit"): As delivered · Set up for work · Retrimmed · Built in · Fully redone. A slider or five pictures; each step keeps what he chose by hand.
2. **Ten whole interiors** (k1 "Ten whole interiors"), named by what they are, never by a maker or a real truck; each as a picture; every piece still changeable after it; what a cab cannot take is replaced by the nearest and said.
3. **Materials and colours:** main, second and accent for the whole cab at once, then piece by piece; stitch, pattern, thread.
4. **Accessories** (1017m) with their own amount, tidy to lived in; wear and dirt apart from both.
5. **Random that keeps a style**; "Save as mine", in other trucks and projects too; names never go along (1017m's rule).
6. Simple first: he sees step, interior, three colours. All else behind "More".
**Pictures:** one cab in five steps from the same eye; the ten; two in detail at 30 cm; day and night. **He judges here whether his wish is met.**

---

## Reports
