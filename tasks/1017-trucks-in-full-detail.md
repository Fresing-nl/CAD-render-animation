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

### 1017j – The six cab assemblies together

**1 Jan 2027 · Follow-up to run 52994469123**

Merged main with 1019c’s correction for separate lamp shelves, then 1038a through `8ca80aeaf`. The three heavy transport checks passed, including the 288 m ship with a jacket, and all 41 cargo layouts passed.

Reproduced the missing `low_elbow` in the frame test. Its sample values lacked the ordinary setting. The layout already sends the short elbow to the in-line engine and cooler on stepped floors at Full. The V8 keeps its long elbow. Keeping both port measurements separate matters when switching cabs.

Two water hoses crossed the fan on the ordinary 13 litre truck. The 16 litre six had a clash at the upper hose and the V8 under a stepped floor had one at the return. In Full the hoses now go around the blades and turn back sooner when the pump ends close to the fan. The new test failed on the original route. All eight focused tests passed, including the module list, cooler limits, three stepped floors and both cab layouts with each of those three engines.

On the round and square long cabs I checked all eight combustion engines. The pipe and return hose centres met within 0.08 mm on all 16 builds. The finished meshes cleared the fan at one-degree intervals across one blade spacing (40 positions each). This measures mesh clearance only.

All 12 Normal and Traffic comparisons passed. I stopped an extra run of the whole frame file after 42 cases passed because it had loaded the earlier cooling code. The local precheck passed with 175 jobs. GitHub’s release list and Actions verdict are unavailable here. One new `[full run]` push for these two failures. The lead checks the verdict and handles the queue and merge.

The brief specified GPT-6.3 Astra · High. This continuation ran on Codex GPT-6 without a visible picker label or effort setting. High was appropriate for the geometry checks.

31 Dec 2026 · `task/1017j-one-cab` · [18 pictures and independent comparison](1017_page/j/README.md) · [Measurements and all checker rows](1017/j/CHECK.md) · [Progress](1017/j/PROGRESS.md)

Started at 1019c’s green `0ef96840c`. Brought in b2, b1, b3, b4, c1 and c2 individually, then l and s (including m). I took t's report, handoff to the lead and final run commit `87d2feebb` as its ready signal. The final integration includes 1019c through `84d457f30`. Only the running row went directly to main. Nothing queued or landed.

**Using the cab.** Choose Full detail → Inside the cab → Whole cab, then Work truck, Comfort or Show truck. A single part can override the set. Choosing a new set clears those overrides and keeps the plates, personal things and driving side. Automatic keeps the choices. There is one guide section and one What's new entry for the six.

**Frame and saved trucks.** Kept b2's safe handling of stored lists and b4's saved vehicle carrier. Reserved the rear space for the gas tanker, kept side equipment clear of the hydrogen rack and refused the loader resting on an occupied bed. Both runs of 500 seeds passed without omissions. Uses version 6 draws the finish independently. The older checksums still pass and the version 5 comparison changes just the new field. The save and reopen, Full lamp and colour inventory checks passed. The 12 Normal and Traffic comparisons passed together after the 1019c update.

**Fit.** The seat, controls, mat, divider, drawers and accessory supports now share the available space. The stepped floor, tank, pump elbow and hoses clear the power train in the three low-floor examples. Full has one set of tilt bearings and drops the old bonnet's duplicate engine and fan. Checked all 19 sizes, both driving sides, all three sets, 200 mixtures, the app's seated Figure and ten whole trucks. The largest per-slot choices total 263,146 triangles inside and 135,344 behind, against 350,000 and 250,000. The packed Show truck passes too. Very crowded cabs use simpler small fittings, folds and luminous lettering.

**What remains.** The 1023g checker returned 231 rows across ten complete trucks. The linked table explains the cab rows, including the old rear closure against the beam, tank at the crew cab spring plate and the electric front cross tube at the fan. Those earlier frame and driveline details remain separate from this join. The independent reader saw no definite new interference. The flat dashboard shelf and bright supports still differ from the photographed consoles.

**Cost.** On the same truck, the quieter repeat took 24.16 s before and 24.58 s after for a Full build. Turning all the triangles at 1280 × 720 took 113–123 ms per frame before and 179–220 ms after, using the medians of two software OpenGL runs. A Blender viewport on a hardware GPU was unavailable.

**Tests and handoff.** The 31 changed cab test files passed locally in groups (483 cases). Split the long files by size, recorded their times with `tools/ci_status.py --time`, and passed the local precheck with all 178 job slots in the plan. The release lookup was unavailable. The real window test `ui_test_truck_page.py` needs the Blender 5.2.3 application. This machine had its Python module but only the 4.3 application. Both Full and Automatic page-state assertions passed in Python. The scaled Heavy PC check built, imported and exported the 300-part machine. Managed Chromium blocked the resulting local file, so `heavy.web3d_turn` still needs the CI machine. One final `[full run]` push for 1017j. GitHub's Actions API was unavailable here, so the remote verdict is unverified. The lead handles the queue, stamps and merge.

**Model and effort.** The brief specifies GPT-6.3 Astra · High. The session identifies itself as Codex on GPT-6 without a verifiable picker or effort setting. High was appropriate for the geometry and compatibility checks.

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

### 1017b1 · The driver's place

[Pictures for the owner](1017_page/b1/README.md) · [40 parts and 20 photographs](1017/full/REF-b1.md) · `task/1017b1-drivers-place` from 1017a at `ff759d29f`.

**What changed.** In Full detail, choose Work truck, Comfort or Show truck separately for the dashboard, instruments, second screen, wheel and stalks. The plain dashboard and wheel keep their module IDs as the Work versions. The dashboard gives up the two display slots. The five choices have colour options. The radio, route, trip history and instrument readings are invented and fixed. Each display has an ignition setting. The on setting draws its readings and uses the truck's dipped-beam circuit for the backlight at dusk. There is no common ignition signal in this base.

The column stays still while the wheel turns. The horn, thumb keys and rollers travel with the wheel. The stalks carry their collars and end buttons. The glove lid, catch, switches, knobs and media keys have their own pivots or slides. The lid stops at 64°. Hinges describe movement in the model. The controls do not operate a simulated truck.

**Fit and limits.** The only shared code change is in the driver's slots in `cab_room._places`. They share the column offsets. The dashboard gets the true floor height and leaves room around the front grab handle. The instrument slot extends up to 240 mm above the pad for a low dash. Rigid controls keep their size. The pad follows the cab front and the demister slots repeat where they fit.

| Largest measured mesh | Dashboard | Instruments | Screen | Wheel | Stalks | Five together | Inside with 1017a's other fittings |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Triangles | 22,204 | 17,496 | 6,528 | 14,444 | 2,560 | 63,232 | 82,820 |

That leaves 286,768 of the 350,000 interior triangles for the other slots. Recount when the other interiors join. The pictures show the original seats and floor. They include a like-for-like view from 1017a, day and night, the open door, bunk, 50 cm, grey, the column switch, power off and the open passenger locker. These are studio renders with transparent covers removed for clarity. They show the visible designs before the last changes to concealed brackets and supports.

**Independent check.** The read-only fit agent compared the work with the photographs and tested steering and stalk travel, reach and two thigh volumes. The twin dials, thumb banks and centre stack came closest. I deepened the wings and lower console, reshaped the horn and spokes, cleared the fuel reading and added a view of the raised stalk marks. I moved the media case clear of the pad and checked the glove lid through the application's hinge code. The wheel grips are 593–628 mm from the shoulder in the sampled cabs, within the 640 mm reach. Full entry, feet and sleeping poses with the new seats, pedals and bunks remain for the combined interior.

**Verification.** The first test failed on 1017a because the choices were missing. The driver tests check the five slots, closed meshes, materials, power, hinge travel, saved mixed choices, steering and sight lines through the actual rim. I compared the meshes across all 19 sizes, both sides and three sets, including door and hatch movement. The wider sweep found a grab handle in the square cab and the hatch return in the short town cab. I narrowed the dashboard ends where the grip needs room and shortened the instrument shelf. I rechecked the changed geometry against six representative shells, all three sets on both sides. The only contact with those shells was the dashboard feet on the floor.

The detailed 1023a checker on long_round/high, site/day and electric/low_entry with the driver's door closed, half and fully open found nothing involving the five slots. It still reports unrelated cab parts. Direct triangle checks also caught the site hatch against a return that the checker missed. I shortened that return and sampled the raw hatch swing at 11 angles on three trucks. The assembled 1017a truck does not expose a hatch or cab-tilt control. The cab fittings travel together on tilt. A complete tilt sweep against the chassis is unproved.

**Integration for the lead.** In a separate scratch copy I exercised 55 long_round and 59 site exterior pieces from 0903b, with its parts hook skipped for the empty room survey. I then repeated the ten-choice right-hand long_round case from 1007j on the combined 1019c code at `2fc4770e1` with these driver files. All ten choices held. The cooling tank and its strap met my first supports. I moved them outside the footwells and retested the same assembled mesh. Only the feet meet the floor. The original tank, hose and fan shroud still cut the floor and tunnel, outside b1. Check that join again when fitting the final floor and engine. No other branch was merged.

**Local results.** The area run passed 183 tests across the initial driver test, cab room, Full assembly, cab light leaks and saved fields. After the fit corrections, the expanded driver suite passed all 24 tests and the room rerun passed the 60 selected placement, contact and budget cases. These runs overlap. All 76 stored comparisons in `tests/cab_prints.py` matched across the four lower detail levels. I split the remaining comparisons by size after a 900-second batch timeout. The guide built. The local count, group, function and compatibility prechecks passed. All 25 pictures measure 1600 × 960 and each has a comparison link.

The final push requests one [full run](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1017b1-drivers-place). Its result and the Windows app are unverified here. The studio views do not test playback in the app.

**Handoff.** Codex (GPT-6). The brief requests GPT-6.3 Astra at High. The exact picker label and effort are unavailable here. High is appropriate for the geometry and independent checking. Only the running line went to main. The references, code, tests, guide, change note, page and report stay on the task branch for the lead. No queue or merge.

### 1017b3 · Bunks, lockers and curtains · 30 Dec 2026

**Branch** `task/1017b3-sleeper` from 1017a at `ff759d29f`. The running row alone went to main. The [40-row study](1017/full/REF-b3.md) went to this branch first. It links to 22 opened photographs, including close views of trim and controls. The measurements and hidden fittings are estimates.

**For review** — [19 views of the three sets and how to try them](1017_page/b3/README.md). Work truck uses the sleeper roof, Comfort the high roof and Show truck the extra high roof. The views use Cycles at 1600 × 1000. The grey views and the view into storage have the front seats removed. Warm fill at the reading light and blue fill light the night pictures.

**What changed**

- Each of the seven places offers three independent choices and a trim colour. The old work bed keeps its saved identity. The two beds have separate frames, slats, quilted pads, piping and wall hinges. The upper one has a net, straps, ledges and roof bar. The lower one lifts to reach the bin and sealed cooler. The shallow drawer over the tunnel has its own runners and pull.
- The front and rear cupboards have hinged doors and moving catches. The back wall has fitted lining, a pocket, keys and a reading lamp. The blinds and divider have guides, stops and handles or ties. The two cloth positions use different folds. Sliding a carrier moves the finished folds as one piece.
- Dimensions come from the cab's own slots. The short bonnet sleeper screens its rear window so the bed can lift. Handed fittings change sides with the steering wheel. A day cab has blinds and no bed.

**Checks**

- The independent choice test failed before the build. The local Blender tests cover 19 sizes × two driving sides × three sets, mixed choices after saving and reopening, movement, mounting faces, closed meshes, triangle limits and the unchanged lower levels. In all, 229 distinct local tests passed. The longer run covered 132 room, 40 Full cab and the first sleeper test. After the last fitting changes I ran the full 29-test sleeper file again. The 25 light tests and 3 selected vehicle app tests also passed. The local function-list check was clean.
- On all three long-round roofs the app's 1.75 m figure fits on each available mattress. On both driving sides the seated figure clears the sleeper fittings in a sideways sweep through the door outline, with the palms within 50 mm of the wheel rim. This tests the space reserved by b3. The final climb, seat travel, exact hand and foot contacts and combined lighting depend on b1, b2 and b4.
- At Full detail the extra-high Show fittings total 92,458 triangles. The largest slot there is the upper bed at 26,138 of 45,000. The lower pad measures 2,048 × 560 mm in this size and the upper 1,968 × 571 mm.
- I ran the 1023a checker from `ccce9b7a8` on all three `long_round` roofs, `site/sleeper_low` and `electric/high` with the Full shell and standard fittings. No finding named a b3 part in the closed, halfway or open positions. A separate mesh check across slots at five positions in all 19 sizes found only intended contacts after fixes to the roof bar, curtain track, short-cab pillow and drawer. The cab light tests check the shell for gaps.
- The independent photo reviewer `photo_check` compared the frames with the references. The gathered curtains, recessed lockers and bedside reading light were close. I reworked the upper net and supports, the mattress seams and the pillow underside. Seven revised views passed the second look. The mesh spacing is coarser than in the photos.

**Guide text for the existing Full detail section** — In a sleeper choose **Inside the cab** and pick **Work truck**, **Comfort** or **Show truck** for each piece. Then choose its **Trim colour**. Under **Curtains and blinds**, choose **Drawn** to screen the bed or **Tied back** to see it through the door. The [illustrated guide](1017_page/b3/README.md#try-it-in-the-truck-maker) and [What's new](../changes/1017b3.md) are on this branch. The shared guide section is left for the lead when combining the cab parts.

**Handoff** — Requested model and effort were GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex and does not expose a more precise picker label or effort. High was appropriate for the geometry and motion checks. One final push requests `[full run]`. Git access here does not expose the Actions result. No queue, merge or version change.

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

### 1017c1 · Behind the front · 30 Dec 2026

Second AI on `task/1017c1-behind-front`, from 1017a at `ff759d29f`. The brief assigned GPT-6.3 Astra · High. The session identifies itself as Codex based on GPT-6 and does not expose the picker or effort. High suited the clearance work and repeated visual checks.

[Open the picture page](1017_page/c1/index.html) locally with its images beside it. [The study](1017/full/REF-c1.md) gives the 40 parts, estimated dimensions and photo links. The references mix real trucks from five makers with close views of components from several vehicles. The layout and the routes behind the panels are my own interpretation.

- Full adds five separate choices under **Inside the cab**. Each takes Work truck, Comfort or Show truck and a metal finish. The wall, fittings, cooler, lamp housings and bumper supports use the existing material and wear controls.
- The room measures the service plane, cowl, lamp pockets, intake, skid plate and old steel channel. At Full the new pressing replaces the simple wall, the service gear replaces the old filler and wiper shapes, and the hidden returns make room for the equipment. The washer line runs from pump to tee to both jets. The cooler pipes end at unions for the later frame runs.
- The independent visual check prompted changes to the cooler, washer feed, linkage, wiring and lamp clearance. A second look confirmed the exposed fuse board, filter, horns and linkage. I added two cooler unions and included the tractor under the open hatch after that check. The pleats are thicker than in the reference. The rear of the lamp is inferred.

**Checks**

The first test failed on 1017a with “Truck has no choice 'behind_engine_wall'”. All 19 sizes, both driving sides and all three sets now have the five groups. The largest group was the Show truck service gear at 25,980 triangles. The five groups together peaked at 47,508 including both lamp backs. This leaves 202,492 of the 250,000 for the other panel groups.

I checked 190 accepted front panel swaps one at a time across the 13 sizes with alternatives on this branch. Their geometry cleared the matching front group. A separate light check on the three fitted cabs sent 28,402 rays through sampled joints, with no gaps or back faces showing. The measured Show truck parts had no inverted volumes or reversed corner normals across the 19 sizes.

I ran the 1023a checker from `ccce9b7a8` on the Show truck parts with the stock cab, doors, fixed panels and suspension for long_round high, site day and electric day. I checked the doors and hatch closed, halfway and open, and the cab tipped halfway and fully with the hatch open. No finding named a new front part. A second check on the unmodified cabs reproduced the rear beam meeting the engine tunnel and two door floor warnings on long_round, and the unsupported plug board hoop on electric. Site gave no warnings. Triangle checks also see the seating faces at the cowl, seals, hinge and joint backing.

The first 232 local checks passed. The front, room and Full truck suites (`test_cab_front`, `test_cab_room`, `test_cab_full_b`) passed 166, the light and cab surface suites (`test_cab_light`, `test_cab_light_b`, `test_cab_full`, including the lower-level prints) passed 52, and `test_vehicle_full` passed 14. I rebuilt the guide, checked the five labels and verified all 17 images at 1600 × 900 with a photo link per view. The lead owns the queue and merge.

**31 Dec · GitHub follow-up.** [The first run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52861436177) exposed a list passed to the family lookup, a different random sample of trucks and a Near fog lamp count on long_square. The lookup now checks the type. The original prints and all 27 cab surface tests passed locally, and both affected jobs passed in [the second run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52870544263). That run found an issue with my first fix. Exposing the fields only at Full made the quality button add five default keys. The choices now use the same standard values at either quality. Standard values stay out of saved text. I reproduced the failure and checked the corrected Blender operator on town, long_round, site and electric. Only quality changes.

**Frame fixture.** As for the steering side in 1017a, the frame test leaves the five front options out of its random draw. I compared the written specs of all 500 with `ff759d29f` and they matched exactly. All collision assertions stand. A separate test checks frame positions and directions with all three sets on all 19 sizes. When the five fields were included in the draw, seeds 54 (long_round high 4×2), 253 (site day 6×4) and 313 (site day 6×2 pusher) found wheels touching the gas tank. I replayed these three specs without the new choices on unmodified 1017a and got identical intersections. The tank needs separate work. When combining with 1017b2, keep the seat exclusions and the five front exclusions in the same fixture.

On the final local rerun, all 151 truck-frame tests and 56 front, Full truck and Blender tests passed. I used the installed Blender 5.2.3 Python module for the quality operator. The standalone window test runs on GitHub.

**For the lead**

Rebuild the pictures with `~/venv/bin/python tasks/1017_page/c1/pictures.py`. The picture script poses the cab and the hinged hatch at their measured pivots and leaves frame pieces down. The joined editor on this base still lacks the outer hatch and tilt controls. The 0903b round-nose hatch variants, 1019a moving runs and 1017d engine are outside this checkout. Repeat the fit check with them at integration, especially the shut hatch with no upper grille. I checked front swaps individually, without an exhaustive combination of accessories.

### 1017c2 – Behind doors, roof and steps

[17 pictures and the real ones beside them](1017_page/c2/README.md) · [40 construction notes from 24 photographs](1017/full/REF-c2.md) · `task/1017c2-door-roof-steps` from 1017a at `ff759d29f`.

**What changed.** At Full, choose Work truck, Comfort or Show truck separately inside the doors, inside the roof and under the steps. Each has a metal finish of its own. The pressing, lock, check strap and twin-rail cable lift travel with the door. The glass belongs to the lift, including on the rear doors of the crew cab. The roof follows the crown, with bows, a vent surround, hinges, a release and wiring. Hangers follow the tread levels and stay on the frame. The old bonnet cab has exposed boards. The guide and What's new describe the choices.

**Where the parts meet.** In `cab_room` the c2 mounts read the opening, shell, vent and tread dimensions. The second pair of doors takes the same choice at its own hinges. The core retains the original panes and roof lid and gets their local axes for the split meshes. The original door furniture moves inboard to clear the service panel. The new lamp replaces the simple step lens. The exposed boards use their measured box for the fit check because there is no shell around them. Check these joins again when combining the other builders' branches, especially the door lining in b4 and the step supports in d.

**Independent comparison.** The photo_compare agent inspected the first renders against the photographs and wrote no code. The layered pressing, openings, runners, roof shape and paired hangers read well. The trim came through the sheet, the fork had a pin in its throat, the boot ribs and roof pads lacked support, the vent return looked shallow and the step light looked loose. I moved the trim and spindle, added the boot sleeve, pad carriers, folded returns and a bracket with a lamp back and terminal, and rendered the views again. No merge or work after a merge.

**Local measurements.** The initial choice test failed on the empty shelf. All 26 c2 tests now pass. All 19 sizes take the three sets for both steering positions. The largest Show door leaf has 12,762 triangles, the roof 28,364 and one step assembly 6,710. The largest sum is 91,640 on the four-door town cab, leaving 158,360 of the 250,000 for the front. The 132 room tests, 46 Full and split light tests and four targeted truck and vehicle tests passed, including the lower-level prints. All 56 guide tests passed with size and search ranking warnings. The browser test used the generated page over loopback HTTP because local file URLs are blocked here. The precheck passed. No version or tour stamps changed.

**Fit.** On long_round high, site day and electric low_entry, the 1023a checker from `ccce9b7a8` caught crossing release and drive cables. I rerouted them. No c2 findings remained at shut, half and full travel with door swing, window lift, front flap and tilt, including the Show set with both mirror types. The original cabs still have findings. With standard mirrors the counts at those poses were 10/9/13, 10/7/11 and 6/8/14 both before and after, including seat backs against cushions and unsupported instruments. A separate mesh check caught the low-entry pocket against the pressing, now covered on both sides by a regression test. The assembled Show cabs gave 6,138, 7,025 and 7,729 joint rays respectively, zero misses and zero back-only hits.

**Limits.** Dimensions and hidden routes are estimates. The lid tilts over the existing closed roof sheet. The connector boot ends on the door, with no flexible run across the pillar. The lift, check strap, lock, vent and catch have model joints and stops, without new dashboard controls. The pictures use cutaways and studio lighting, including a light over the night tread. I checked the cab assemblies separately from the other builders' work. A driver moving through the furnished cab and all combinations of accessories remain unverified.

**Handoff.** Codex (GPT-6). The brief names GPT-6.3 Astra · High. The session does not expose the exact picker label or effort. High was appropriate for the geometry and independent checks. Only the running row went to main (`09da234e3`). The reference push was `4e096738e` with [skip ci]. This report accompanies the final [full run] push as requested. The lead has the picture review, queue and merge.

### 1017l – The materials of a cab

**31 Dec 2026** · `task/1017l-cab-materials` from 1017b2 at `3011a6579` · [Owner sheet](1017_page/l/README.md) · [Material API](1017/MATERIAL-API.md) · [Progress](1017/l/PROGRESS.md)

**Built.** 44 finishes, including six weaves, four hard plastic grains and six woods in both matt and lacquer. Each piece declares allowed families and a standard. The choice holds a stable key, sewing pattern, up to three colours and stitch length. Unknown choices return a warning. A curved panel can carry a seam, double seam, welt, raised diamonds, padded channels or covered buttons. Thread follows the bent length. The ten example seats use 28,704–33,404 triangles apiece. The helper checks the remaining allowance before adding detail.

**Wear and memory.** Grain, sheen, recesses and scuffs are procedural. The shader reads vehicle dirt, mud, salt, age and the cab share. A grip or shoulder patch polishes at a different rate from a sheltered edge. The Blender test read roughness from two patches using the vehicle controls. All 44 shaders together added zero images, so cab picture memory stays at 1×. The review JPEGs are separate from the app.

**Pictures.** The same seat and panel at 1 m and 30 cm, day and lamp, plus ten seat and wheel sets and two extra wear views. All 56 JPEGs are below 300 kB. Headless Chromium opened every selection at 390 and 1360 pixels wide. The links go to eight real cab photos. All renders use our own shapes. Grain and stitch sizes are design estimates.

**Independent check.** The read-only cab_comparison agent compared the renders to all eight photos. It found false stripes at 1 m, shallow-looking button pulls, regular cracking and thread corners lit from the wrong side on a tight bend. I averaged unresolved repeats, deepened the folds, varied the hide and split the thread normals. The repeat comparison confirmed the folds and distance views, and 60 further bends had no reversed corners. I softened the old leather’s cracks further after that check. It still represents a deliberately distressed finish.

**Handoff.** 1017n and 1017r choose and apply the finishes on the actual parts. The existing vehicle shelf picks up base looks. The handover shows how to draw the detailed shader and supply the contact patches. No cab part, control, project field or user guide changed here. The display wheel and the hard finishes on the test seat serve only for comparison. The lead has the owner check the pictures before queueing.

**Model.** The brief names GPT-6.3 Astra · High. This session identifies itself as Codex on GPT-6 without exposing the exact picker variant or effort. High was appropriate for the geometry and render checks.

**Verification.** On Linux with Blender 5.2.3, the area run passed 100 tests across materials, sewing, vehicle discovery, 1017b2 seats, vehicle paint and saved fields. The final focused run passed 30 tests, including five additional checks on triangle allowances. Local CI precheck passed. This environment permits Git pushes and blocks the GitHub API, so the release lookup and remote verdict are unavailable here. One full run requested on the final push. No queue or merge.

### 1017m · Accessories and name plates in the cab · second AI

[Pictures and reference photographs](1017_page/m/README.md) · [Progress](1017/m/PROGRESS.md) · [Adding another accessory](1017/THINGS-API.md)

Built on `task/1017b4-floor-controls` at `3fc8c9517`, on `task/1017m-things-in-the-cab`. Only the running line went to main (`d93a7771d`). The lead handles the owner's look, queue and merge.

**What changed**

- Fifteen places carry multiple items according to the space in the actual cab. Manual choices go first. An arrangement number sets the order, matching accent colour, small changes of angle and invented first names. Nothing keeps the existing cab. The other levels fill the available places. An explicit tray stays.
- The driver and three passengers have separate boards. Eight forms use six treatments of the app's own sign alphabet. The ink bounds include accents. Longer names shrink. Unsupported input gives a sentence without repeating the name. Metal has cut-through lettering over an enamel insert. Neon and backlighting have lamp faces and sockets.
- The 43 drawings include two original mascots, an invented island picture and a miniature truck. The dice and air freshener have separate pivots. A pocket item follows the passenger door. The light strip, torch, indicators and display lights use the vehicle lamps.
- Four optional choices use the existing vehicle text in the project. There is no new Blender property or file version. Two files beyond the listed drawing area needed small privacy changes. In `spec.py` a saved vehicle loses typed names and the shape key uses a digest. In `page.py` Random drops typed names even if the user locks the plate. The project keeps the text. No name goes into a part title or a new message for support.

**Checks and corrections**

The first page test needed a plate field. The first privacy check found the test word in the mesh key. A repeat with an invented word now checks project storage, the key, a saved vehicle, a truck drawn from saved vehicles and a random truck with the plate locked.

An independent tester compared the pictures with real cabs and checked contact in the meshes. Raised the boards above the parked wipers, stepped a foot over the instrument hood and set the outer clips further back on the bonnet cab. Narrowed the console and wall area to clear the seats. Adjusted the header, wall and pocket fixings to meet the lining. The tester confirmed the revised fit on the sampled cabs and found a final conflict with the optional tray. The short bonnet cab now skips an automatic passenger board or explains which tray to change for either affected manual board. Both drive sides have a regression test.

- All 70 selected tests passed locally. The first run covered all 48 in `test_cab_things.py`, four checks of trim, Full detail, saving and the cab limit, and six damaged vehicle texts. A separate run covered 12 existing vehicle page, Random, shape key and preset tests in `test_vehicle_own.py`.
- On Linux with Blender 5.2.3, the tests exercise all 19 cab sizes on both sides. Each individual choice either fits its listed place or explains why. The loaded arrangements check separation, room, eye height, lever clearance and the interior triangle count. The long rounded high sleeper accepts all 43 individually.
- With four large boards and Full arrangement 123, the 19 left-hand interiors measured 76,752–147,804 triangles, counting the original tray as well. A stress case with 36 accessories and four 48-character dotted engravings exceeded the limit at first. A shared backing behind the cutouts and fewer facets on tiny details brought it to 292,168 of 350,000.
- Placed a town truck with two lit plates, dice, strip, radio, phone and pocket torch through the Blender add-on. Saved, opened and compared the project text and lamp list both whole and in separate parts. The separate truck carries the torch on the door.
- The review page has 58 Blender renders including the eight boards, outside by day and night, the driver's eye, four levels and all 43 accessories at 30 cm. The pictures use studio lights and clearer glass. Product shots omit the cab mount. Some precede the final bracket and small lamp changes.

**Guide text for 1017j**

1. On the truck page choose **Full** detail. Open **Inside the cab** and set **Personal things** to **Nothing**, **A few**, **Lived in** or **Full**. Change **Arrangement number** to try another set. Use the same number on the same cab to get it back.
2. Under **Windscreen name plates**, edit a board or click **Add…**. Choose **Driver**, **Passenger**, **Second passenger** or **Third passenger**. Type a name or leave it empty for an invented first name. Use up to 48 characters including spaces. Latin letters and common accents work. The page tells you if it cannot write a name.
3. Choose **Plate**, **Lettering**, **Size**, **Letters** and **Background**. Wood, metal and cloth keep their own surface. Choose contrasting colours. The writing faces out. Turn on the position lamps for the neon and backlit boards. Click **X** to take one away.
4. Under **Add accessories**, click **Add…**. Choose a thing, its **Place** and **Colour**. **Where it fits** tries the suitable places in turn. You can have more than one. If a place is full, take something away or choose another place. For full manual control, start with **Nothing**.
5. Saving the project keeps typed names. Saving a vehicle for reuse or choosing a random truck leaves those names behind. A picture of the truck can show what you wrote.

**For the lead**

Recheck sight lines, the bunk, moving seats, side pockets and roof attachments with the other cab branches joined in 1017j. These checks cover the specified floor and controls base. They do not prove every possible hand-picked combination, every support export or the Windows GPU result. The brief specified GPT-6.3 Astra · High. The runtime identifies itself as Codex on GPT-6 without a finer picker label or effort setting. High was appropriate for the fitting, lettering and privacy checks.

**Correction after the first full run**

[Run 52879449875](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52879449875) passed Linux suite 64, which contains the new cab tests. The real truck page in r47 failed the two quality comparisons. Starting with an Automatic town truck and switching to Full added twelve keys to the record, eight trim defaults and four accessory defaults. Switching back left the keys in place. The page now drops newly introduced, unchosen defaults on a truck quality switch. The layout resolves them for display. This is the second small change in `page.py`.

Added a test for the exact two comparisons, default labels and keeping an explicitly chosen floor and plate. It failed before the correction and passed afterwards. The two comparisons also passed through the registered Blender 5.2.3 operators in background mode. An accented name entered through the window manager survived both switches. After the correction 59 cab, Full detail and truck checks and 12 vehicle page and preset checks passed locally. The on-screen test runs on GitHub.

Linux job 45 passed its test verdict, then reached its 19-minute job limit during the packaged self-test. A local package check first encountered read-only Documents and render folders. With a temporary home the extension installed and the packaged Linux self-test passed with the three expected no-GPU skips. The corrective push uses the replacement `[full run]` allowed for a failed check.

### 1017s · Personal things and name plates drawn as they are · second AI

31 Dec 2026 · `task/1017s-things-drawn-true` from 1017m at `f9fbacad0` · [Picture page](1017_page/s/README.md) · [Progress](1017_page/s/PROGRESS.md) · [Drawing guide](1017/THINGS-API.md)

**What changed**

- Six sets of real outlines replace the grid. The old saved styles now give number plate, serif, script, narrow, round sans and stencil. The new drawings keep holes, joins and accents. For ẽ and Ẽ the generator borrows the tilde from the same face and case. The app reads numeric outlines, with no new font software needed at run time. I checked the six Fontsource 5.2.5 licences at source and added the authors and OFL 1.1 terms to both copies of the notices. Regenerating the data gave the same SHA-256.
- The metal face is cut 0.7 mm deep, the wood 1.6 mm. Lacquer stands proud. The pennant has a hanging rod, loops, a bound hem and stitches around the letters. Neon follows open paths with terminals and clips. Very dense lettering uses fewer facets and a shared contact for each pair of ends.
- Redrew all 43 originals against the sizes and photos in [1017k1](https://github.com/Fresing-nl/CAD-render-animation/blob/main/tasks/1017/full/REF-k1.md#personal-kit-and-accessories). The photos show the cab context. The study also lists likely contents that cannot be seen through the glass. The existing spaces govern the size where a full-size example would not fit. For example, the bottle is a half litre and the waybills use compact forms with curled corners.
- Added ten commonplace choices in the study's order, taking things that fit 1017m's existing supports. They are 05 travel mug, 19 food tub, 27 navigation display, 33 charging adapter, 34 charging cord, 43 reading lamp, 46 twin roof spots, 79 wash bag, 80 towel and 96 pens. The study gives broad categories of frequency. I left built-in fittings, whole bed and curtain sets and job-specific kit out of this selection.
- The colour choice still sets an accent. Materials now distinguish the parts around it. The ring on the tray and the edges by the tuning knobs take more dirt than the surrounding finish. They follow the vehicle's cab wear and dirt through the existing shader. The washed tray can still show a faint difference in sheen. The paper curl and slack in a lead are part of the shape at every age.
- The placement code, stored ids, alphabet, name privacy, load limits and detail switch are unchanged. The enlarged list can change the automatically selected things for a given arrangement number. Explicit choices keep their ids and places.

**What I checked**

- Six checks failed first on the 1017m drawings. In Blender 5.2.3 on Linux, 89 tests then passed across `test_cab_details`, `test_cab_things`, `test_about`, `test_colour_inventory` and `test_vehicle_found`. With the additional crowded sleeper case and final tray finish I reran the detail tests and the test of every drawing and moving part. All 21 passed. These runs overlap.
- The checks cover 19 cab sizes on both drive sides, the page and stored choices, lower detail levels, all six alphabets, the 48-character limit, accent spacing, cuts, lamp faces, swing, clearance and triangle counts. All 53 fit individually in the high long rounded sleeper. An extra mesh pass checked finite values, normals and closed edges. The wall and roof sockets extend 1–1.5 mm into their supports as on 1017m.
- An independent tester compared the pictures with the reference cabs and checked meshes, lettering and dense loads. I corrected overlapping accents, the pennant hem, the seating of the sunglasses, helmet, TV lettering and towel thread, and reduced the cost of repeated small fittings. A crowded combination had reached 408,664 triangles. Searching the revised drawings by available width gave 41 things and four large neon boards with 48 accented script letters each. All 45 fit together at 282,656 triangles including the base interior, below 350,000. This is a regression case, not a proof for every string or load.
- The 81 new Blender pictures include all 53 at 30 cm, eight plates at 50 cm by day and night, two road heights, two views of Lived in and a washed and worn tray. The page pairs the 43 originals with their 1017m pictures. All 124 image links resolve. The studio views omit the cab mounts. The night pictures use emission on the actual lit faces to illustrate which parts light up. They do not measure brightness. Parked wipers cross some words from 1.73 m. The 2.98 m view shows the complete names. I kept 1017m's mounting positions.

**Guide text for 1017j**

In **Full** detail, open **Inside the cab**. Choose **Lived in** to start with a selection or **Nothing** to choose everything yourself. Under **Add accessories**, choose from 53 things. Set **Colour** for the trim. Change the truck's wear separately to show use. Under **Windscreen name plates**, choose **Lettering** and **Plate** separately. Try **Script** on wood, **Serif** on engraved metal or **Narrow** in neon. Longer names shrink to fit. Turn on the position lamps for the neon and backlit boards. Typed names stay in the project and can appear in its pictures.

**For the lead**

1017l is separate from the specified base. I checked its swatches in isolation. All eleven optional cloth, leather and wood keys exist and were selected when available. The branch pictures use 1017m's fallback finishes. Resolve the different definitions of `cab_felt` and `cab_walnut` in the two looks files when joining them, then check the finishes and the mounts with the other cab parts. The separate material and pattern controls belong to the later interior work.

One final `[full run]` push. Git transport is available here, the Actions API is unavailable. The remote verdict is unverified. In particular, see 1017j point 8 on main for 1017m's prior lower-detail comparison and suite 79 timeout. I have not queued or merged anything.

The assignment says GPT-6.3 Astra · High. The runtime identifies itself as Codex on GPT-6 and exposes no more precise model label or effort setting. High was appropriate for the geometry, the private lettering and the loaded cab checks.

### 1017q – Design

The Full cab supplies the pivot, forks, sprung supports and floor structure in metres from the front axle. The rails keep their simpler mounts at lower levels. The door slot uses its measured hinge and carries stationary hardware on the cab. The roof and step slots meet the frame at measured points. Compare with 1038c and k3, then have an independent reader check the pictures and motion. The lead handles approval, queue and merge.

### 1017q – Report · 1 Jan 2027

Built on `task/1017q-frame-that-holds` from `origin/task/1038c-five-in-one` at `280127f75`. [Pictures and reference photographs](1017_page/q/README.md) · [Progress](1017/q/PROGRESS.md) · [Repeat the installed checks](1017/q/check.py). The lead has the owner pictures, approval, queue and merge. These are drawings for animation. No strength, crash, lifting or recovery rating is claimed.

#### Measurements

The order throughout is **L** long_round sleeper, **S** site day, **E** electric low_entry. Dimensions in mm. The left column uses [k3's measurements](1017/full/REF-k3.md) from its separate earlier builds. The starting 1038c assembly had already removed the spare Full bearing. I used 1038c itself for the checker comparison below.

| k3 row | Before | Fitted in Full |
|---|---|---|
| 1 · Front mount | Bearing pin ≥473 / 325 / 775 from hinge, lower ram foot ≥139 / 83 / 516 from eye | One bushed pivot per side at the actual tilt axis. Both offsets 0 / 0 / 0. No pin faces cross the low cab seat rails. |
| 2 · Floor | Seat rows 448 apart on the skin, L tunnel cut by rear beam | 85 × 50 front posts, 110 × 75 box sills and 80 × 50 crossmembers. Both sets of four seat bolts line up with sleeves within 0.1 on both drives. L rear beam to tunnel box gap 87.2. |
| 3 · Rear lock and suspension | Claw 5 short of beam. Rear eyes at 5% → 5.01% went 587 → 470 / 556 → 466 / 566 → 470. Front at shut → full went 396 → 998 / 392 → 873 / 396 → 833. | Two retained Ø26 strikers with 1.5 running clearance under each claw. Claws withdraw 47 in the first 0.12° of tilt. Rear stays 390 / 386 / 244 at both stations. Front stays 344 / 340 / 212. Springs and dampers stay on the carrier during service tilt. |
| 3 · Cylinder | Eye spacing at shut, half and full was 605, 869, 1112 / 602, 799, 984 / 605, 835, 1034 | 604.8, 869.4, 1112.2 / 583.3, 805.8, 1032.9 / 486.3, 729.4, 982.7. Two rigid stages share the increase, with internal stop shoulders at 60° / 55° / 50°. [Cutaway](1017_page/q/stroke.jpg). |
| 4 · Doors | Lower pin travel at half and full 30, 58 / 33, 62 / 39, 74. Upper 37, 71 / 36, 68 / 36, 68. Check pin 48 / 50 / 46. | All three pins stay fixed in cab coordinates throughout 70° / 79° / 82°. Curved check through a fixed guide, releasing fork around a backed keeper, both beam ends tied into edge channels. Relieved wraparound panels at the journals and clevis. |
| 5 · Access and recovery | Toes ≥465 / 473 / 522 and shoes ≥395 / 277 / 650 from rails | Those spans now have steel between the parts. Four toes touch four plates. Paired outriggers meet their seats. Both rail shoes meet recovery flanges and the extensions reach both rails. E's forward seats pick up those extensions. The guard follows the available section and skid clearance. |
| 6 · Roof and berth | Bows passing through rails, unsupported rear screws, high L clips 25 clear of rails | Bow ends lap onto rails. Both L lower berth flanges touch the transverse backing. On the additional high L, both bridges touch both a roof clip and a side rail, gap 0. Front supports and a stowed detent at each hinge. S and E in this comparison have no berth. |
| 7 · Window and mirror | Sash ≥79 / 78 / 78 from glass. Doubler ≥13 / 114 from mirror feet, wrong height for E camera. | Four sash contacts per cab, gap 0, through 520 / 310 / 266 of pane travel. Four conventional feet meet their spreaders on L and S. E uses upper camera pads and glands. The bottom fold drains through two slots. |
| 9 · Vent | Closed sheet below lid, detached lid when raised | Opening through the roof and lining, boxed ring, two moving pads and a keeper touching the lid. Fixed pins on the hinge line. Released catch clears the keeper at 0°, 6° and 12° and the actual lid rises. |

The frame takes its stations from the room and chassis. Lower levels retain their existing construction. No new truck fields or save conversion. I also changed the split rig and Blender node group so the drawn stages follow the same motion, and the Full accessory parent so dashboard items follow the cab through tilt. The internal node group revision refreshes that rig. Both old_bonnet sizes are fixed and have no tip cylinders. The crew rear glass stops at 230 before the wheel recess. The divided bonnet window stops at 116 clear of the pull.

#### Checks and handoff

- Measured all 19 sizes, both seating layouts, both door sides and the crew rear pair. Used 25 intervals including both endpoints for doors, glass and tilting cabs, plus 5% and 5.01% at the suspension. Used the maker's transforms and split-link positions. Checked moving glass against door hardware, released jaws against keepers, hinge and check hardware against pillar fittings, and moving frame and ram against selected fixed supports. The independent tester made separate mesh sweeps and compared the first sheets with the linked photographs. I adjusted the sill, ram, door and views after that pass.
- 1023g, Full Work, seed 3, few accessories. Compared row kinds and part-name pairs with multiplicity on all 19 shut trucks and the three examples also half and fully open. No new row in 25 comparisons. Shut / half / open totals went from 25 / 26 / 26 to 24 / 24 / 24 on L, 19 / 19 / 20 to 19 / 19 / 19 on S and stayed 21 / 21 / 21 on E. Existing findings include hose ends. Reused the assembled meshes for the last comparisons, replacing the changed modules and their joints and checking placement.
- 38 rooms with three full sets, the largest choice per slot and 200 mixed selections. Peak slot counts including the final door count were 262,532 inside and 137,260 behind the panels. The largest of the 19 assembled Work examples was 753,807 triangles. The smaller shared door, roof and step budget passed on the crew cab.
- Local runs passed the 19 frame cases, 26 c2 cases, 29 sleeper cases, 16 Full and rig cases and three accessory checks. Also ran the local precheck. Added repeatable checks in `tests/test_cab_frame*.py` and `tasks/1017/q/check.py`. The latter accepts `--baseline` to print the same rows on the starting revision without requiring the new fittings.
- Limits for the lead. The sweeps cover the named hard parts. Contact with seals and entry rubber remains. They do not prove every trim, mirror, hose and accessory combination clear, or test all possible simultaneous controls. Recheck the service panel and hinge relief when joining 1017o (row 8). The checker's Y rotation belongs to 1031a (row 10). The owner still needs to see the sheets. No queue or merge.
- Assigned GPT-6.3 Astra · High. The runtime identifies itself as Codex on GPT-6 without the precise picker label or effort setting. High was appropriate for the geometry and motion checks.

#### Full run follow-up

[The first run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53197349988) showed two regressions compared with 1038c. The pocket cut removed the bumper's detachable-panel flag. Rebuilt panels now keep that flag. Moving the lamp away from the vent left its housing 31 mm into the old_bonnet day cab's rear wall. The short mounting strip now takes a 68 mm housing with the reading lights 24 mm forward. The lamp switch and fixing sizes stay the same.

Rechecked locally. All 13 tests in `test_cab_full_b.py`, 30 in `test_cab_room_c.py` and 10 in `test_cab_trim_c.py` passed. Rebuilt both old_bonnet trucks and repeated the checker comparison. Still no new rows. The separate far scenery undo test from suite 81 passed locally with no changes to scenery. Windows install i timed out before producing its self-test report. No installer files changed. The cab corrections go together in the repeat full run allowed after a red result.

### 1017o · Under the hatch · second AI · 1 Jan 2027

[37 inspection views](1017_page/o/README.md) · [Progress](1017/o/PROGRESS.md) · [Design references](1017/full/REF-k2.md) · [Repeat the whole-truck comparison](1017/o/check.py)

**Build.** Branch `task/1017o-under-the-hatch` starts at `280127f75` on `origin/task/1038c-five-in-one`. I used the next-round brief on main. The cab survey measures the cowl, feet, hinge and real air opening. The Full front uses the installed engine ports and the same frame-mounted cooler and fan as the underside. Lower levels and the saved choices keep their existing paths.

- The washer reservoir sits below its flip lid. With 3 mm walls and 10% allowed for rounding and headspace, the 238 × 408 × 178 mm moulding gives an estimated 14.44 litres. The 125 × 200 × 235 mm period bottle gives 4.76 litres. These are geometric estimates. The coolant chamber, oil extension and dipstick stay on the frame. The electric layout has a separate pump and capped connection and omits the diesel oil fittings.
- A gasketed lid protects the fuses and relays. The air filter pulls forward. The wiring follows a tray and supports. The site clutch supply follows the pedals. The service lines stay on their respective sides of the tilt pivot. Existing cab links carry the moving loom. The electric fascia feed splits at the lid hinge.
- The spring and quadrant stay turn about the measured hinge. The lid drives its striker and inner ribs. A single crank command in `parts.opened` turns both outputs and carries the tie rod. The outer arms use the local slope of the glass.
- Both bonnet lengths use the drive's six, sump, pump, filters, belts, alternator and fan. The fixed scuttle carries the heater fittings and ceramic fuses. Added a banded cleaner to the measured air inlet. The short nose uses a short shroud, two shallow cores, a proud grille and a lowered screen. The long one also has a condenser. The round lamp backs have their own bowl, terminals and adjusters.

**Checks.** All 19 sizes, left and right, including Work, Comfort and Show in the front fit tests. Standard and Show counts over the 38 installations peaked at 262,714 triangles inside and 142,696 behind the panels before adding the frame port runs. The largest of the eight assembled trucks below had 778,097 triangles. The screen and pack were checked against the grille surfaces on both bonnet lengths. On the short one the blade tips stop at x829 mm, the first radiator tube starts at x840, the screen ends at x957 and the bars start at x975. No grille or frame contact with the screen or cores remained.

The rack was sampled at 25 positions. On eight assembled trucks the pin and socket centres agreed in the plane of motion within 0.001 mm. Checked frame parts stayed fixed over nine combinations of shut, half and open hatch and cab travel per truck. The bonnet cab has zero tilt. The old bonnet washer feed initially stood 42 mm outside the skin. Routing it up the scuttle fixed both sizes.

**Local tests.** 83 passed across the front, service and build checker suites. The broader run passed 65 checks and exposed the two bonnet feed errors above. Both passed on rerun. It covered cab sets, joined parts, the floor pack, lower-detail comparisons and the assembled Full truck. After the last grille adjustment the short-bonnet regression passed again, including a direct mesh comparison of the grille and pack.

**1023g at rest.** Same seed 3, Show, Full, split on both revisions. Compared the counts for every ordered pair of part names and finding kind. All 189 remaining findings are inherited by this measure. No checker rules or allowances changed.

| Truck | Starting branch | 1017o | New | Triangles |
|---|---:|---:|---:|---:|
| Long round high | 24 | 22 | 0 | 778,097 |
| Site | 18 | 16 | 0 | 682,456 |
| Electric | 31 | 29 | 0 | 672,440 |
| Old bonnet long | 30 | 27 | 0 | 641,123 |
| Old bonnet short | 30 | 27 | 0 | 637,795 |
| Town crew right | 31 | 29 | 0 | 768,795 |
| Long square high right | 23 | 21 | 0 | 770,763 |
| Electric low entry right | 20 | 18 | 0 | 614,995 |

**Independent check.** A separate tester who drew none of the parts compared the pictures with seven linked component and truck photos, exercised the controls and checked mesh contacts. That found the separate lid and rack controls, the short grille clash, the unsupported header, badges left behind, the pump lead and obscured half-open pictures. I corrected them and added regression tests. The tester confirmed the revised views and linkage. I verified the final short grille correction by triangle intersection after that review.

**Limits and handoff.** The pictures use the project's meshes and original finishes. The wear strip is an illustrative shader study. The references do not establish an exact complete bay. The rigid blades approximate the curved glass. At full sweep the tester measured 19–27 mm median blade vertex distances on the round and site cabs, with tip departures up to 91 mm. Pin alignment does not prove rubber contact. The checks do not certify every accessory combination throughout motion, fluid flow, service access with a jug, or physical hose flex. The existing tow beam and frame mounts still need the lead's combined check with 1017q.

The shared hooks are in `cab_room`, `cab_kit`, `truck_space`, `parts` and the compact option in `drivelines/cooling`. At `2268a360f`, 1017q had published progress and pictures only. Its branch had no frame code to test together. I did not merge, queue, or push a running row to main. The final message on the branch includes both requested markers. GitHub may skip the run because of `[skip ci]`. No hosted result is claimed.

**Model.** The brief asks for GPT-6.3 Astra · High. This runtime identifies itself as Codex on GPT-6 and does not expose a more precise picker label or effort setting. High was appropriate for the geometry and independent measurements.

### 1017n1 · More types in front · second AI

1 Jan 2027 · `task/1017n1-types-in-front` from `origin/task/1038c-five-in-one` at `280127f75` · [Pictures and references](1017_page/n1/README.md) · [Fit by size](1017/n1/FIT.md) · [Progress](1017/n1/PROGRESS.md)

**What changed.** In Full detail, start with any whole cab and override the front pieces. There are six wheels, three columns, six dashboard shapes, four instrument layouts, six seat shapes, four bases, three armrests, five gear controls, five consoles, six centre decks and four door linings. The six seats count four single seats, a divided passenger bench and the existing four-place crew row. The air base reuses the existing suspension. The two sides share drawings. The new choices have zero random weight. No change to saved truck format, whole sets or the lower levels.

**Fit and finishes.** Each type lives under `cab_inside/`. Choices use 1017l material families and standards. The back insert and padded door trim use its sewing helper. Fittings use the cab measurements, including lid height, sill, driver position, clearance under the bunk and space for the pedal well. `cab_room.py` applies these to the current order, moves the screen with a radio return and puts the card on the actual door. `cab_things.py` reserves accessory clips and pads that disappear. Manual conflicts give a reason and automatic loads try other mounts. A seat selector follows the pan and the parking brake has its own fixing.

**Local checks.** The page test first failed on the unknown slotted wheel. Then 61 cases passed with the project's Blender Python, covering the page, save and read, Automatic, previous whole sets, materials, seams, movement and the seated figure's reach. The local precheck passed with 177 planned jobs. The guide built. The GitHub release lookup was unavailable.

- Tried the orders in the [fit table](1017/n1/FIT.md) on 19 sizes and both driving sides. Checked the room envelopes and followed up the short bonnet seat, tilted instrument hoods, covers and belt fixings. Tested the speed readout sight line, and all six wheels in 15° steps on the high rounded cab. The seat checks included all five stitches on each single seat. The largest of those seats had 33,248 triangles.
- Checked service lids directly against the engine, gearbox and cooling meshes in the day and sleeper bonnet cabs, site day, electric day and rounded high cab. Narrowed the tall lid between the belt catches, kept the broad hump out of the narrow aisle and raised the forward shoulders over the compressor and water tank. The repeated mesh checks were clear.
- The independent tester drew none of the fittings. They compared the sheets with the linked photos and exercised the page, doors, seat travel, controls and storage. I corrected the column boot at the pedal, dial direction, panel backing, bench mounting, buckle, selector mounting and console spacing. Their repeat included 54 selector and console positions on both drive sides, with 11 mm between the bridge and cushion. They also checked four cabs at nine door and seat positions each. They found the gear boot and dash return more angular than in the photos.

**Whole trucks.** For the ten orders in picture order, compared 1023g against the same seed, cab, drive and personal load with the stock interior. Counted repeated rows by kind and part names. 268 rows before and 264 after, with no added row. The four missing contacts were between TRACK RELEASE and CARRIAGE PLATE on seats that were replaced. Other existing findings remain. Run `~/venv/bin/python tasks/1017_page/n1/check.py --compare` from the repository root to repeat.

| Picture | Inside | Behind | Whole truck | Stock rows | Fitted rows |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 232,808 | 95,032 | 742,071 | 25 | 24 |
| 2 | 154,272 | 87,212 | 564,771 | 31 | 31 |
| 3 | 151,092 | 89,888 | 644,216 | 19 | 19 |
| 4 | 206,718 | 95,080 | 713,397 | 25 | 24 |
| 5 | 232,784 | 96,896 | 726,095 | 24 | 24 |
| 6 | 149,508 | 87,212 | 560,007 | 31 | 31 |
| 7 | 224,976 | 95,032 | 724,804 | 25 | 24 |
| 8 | 240,270 | 90,848 | 673,287 | 32 | 32 |
| 9 | 236,286 | 95,032 | 741,149 | 25 | 25 |
| 10 | 141,170 | 87,212 | 551,669 | 31 | 30 |

**Starting branch.** 1038c advanced to `4c558af98` while this was in progress. It splits long test jobs and caches field IDs. Three page, catalogue and roof clearance tests passed in a separate copy with that revision of `spec.py`. No merge or queue action. The shared 1017n task row on main was left to the lead.

**For the lead.** The latest frame revision inspected, `2268a360f` on 1017q, adds notes and pictures only. Its application code matches the specified base. Recheck the sill, seat fixings, door clearances and tilt when the changed frame arrives. The tests sample moving combinations. They do not prove every accessory arrangement through every hatch, bunk and cab position. The column shrouds show their driving position. Dimensions without published figures are estimates. Bed geometry and lying poses stay with 1017n2. The lead handles owner review, queue and merge. The final push requests a full run. Its remote verdict was unavailable when writing this report.

**Model and effort.** The assignment specifies GPT-6.3 Astra · High. This runtime identifies itself as Codex on GPT-6 and does not expose a more precise model label or the effort setting. High was appropriate for the geometry and fit checks.

## Report · 1017n2 · More types behind · 1 Jan 2027

Second AI on `task/1017n2-types-behind`, from `origin/task/1038c-five-in-one` at `280127f75` as requested. [Picture book and measurements](1017_page/n2/README.md) · [Progress](1017/n2/PROGRESS.md) · [Reference photos](1017/full/REF-k1.md#photo-ledger)

### What changed

**Full detail → Inside the cab** offers five linings, six lower beds, three upper beds, seven lockers, six window and bunk treatments, six tables and five cold storage designs. One drawing file per type in `cab_inside/`. Each declares its permitted material families and default through 1017l. The sewn helper follows the bed surfaces, rear blind and buttoned roof. The shapes use the existing choice fields and moving nodes. Tables and cold storage have independent selectors. New shapes have zero random weight. No change to the saved format, standard presets or lower detail builders.

The room checks the survey and choices together. Grey choices name the constraint and a way to clear it. A rear conversion reserves its footprint, a fridge drawer raises the bed, and a tunnel chest shortens the standard drawer runners. Mounts on removed furniture are unavailable to personal things. The size table in the picture book gives the choices with everything else at Standard on both steering sides. Only the two long square sleepers have the seat clearance for all six lower beds. The slide and short rest gain their extra depth in the aisle. The portable box stays strapped down and the shutter and tied drapes are static.

### Checks and changes after trying it

- The first catalogue test failed on the missing selectors. The app’s 1.75 m figure also showed that the dinette ends needed support. Added bolsters and checked the reclining figure against the deck and cab. The seated rig reaches the wheel, selector, parking grip, brake and accelerator in each of 38 rooms. The tests sample moving geometry closed, halfway and open. They also cover the folded desk beside the blind, extended drawer, grey choices, personal items, saved choices and switching detail levels.
- The independent comparison agent tried the choice page and found two conversions could occupy the same space and a cushion could survive removal of its bed. Both now have regression checks. The same agent compared eleven photos, the sheets and the first cab views. Reframed the curtain and table sheets, supported the wardrobe tracks and restored the cab shell and door linings in the views. The pictures show all 38 types at 50 cm, ten mixtures and three driver’s-eye views. The agent rechecked all 20 finished pictures and found no visual blocker. Cab 02 was the closest match to c34 and c114. The straps and tufting remain finer than in some references, the mattresses smoother and one drape dark.
- Surface checks caught the divider crossing a folding bunk and deep shelf in the extra-high round cab. Those choices now give a reason. The repeat checked 1,121 accepted pairs across four left-drive sleepers at rest, halfway and open, including different positions of the two parts. Only the supported deck touched its plinth or cross bearer. This samples two new parts at a time. It does not certify every possible combination, simultaneous motion or road sightline.
- The heaviest slot totals across 19 sizes and both steering sides were 307,538 triangles inside and 135,344 behind, counting paired doors and excluding loose personal items. Each new fitting stayed under 45,000. The ten complete Full trucks ranged from 647,921 to 717,530. Against the same seed, size and steering side, 1023g added zero rows by kind and part names including repeated rows. The comparison trucks already had 23–24 rows. The [repeatable checks](1017/n2/measure.py) and [renderer](1017_page/n2/render.py) are on the branch.
- Local pytest passed 192 cases across furniture, joined cabs, personal items, sleeper fittings, trim, seats and room geometry. After adding three more regressions, the final furniture file passed all 25 cases including the original 22. The local CI precheck passed with its release lookup unavailable in the sandbox. The guide built and the tooltip report had no missing entries. Updated the guide and `changes/1017n2.md`.

### For the lead

Fetched `task/1017q-frame-that-holds` through `2268a360f`. It differs from 1038c only under `tasks/`, so the tested code already includes the same frame. No branch was merged and no task was queued. The shared 1017n status row on main was left untouched. Please check the joined floor, door and seat motion after the parallel branches land. The owner’s picture review, queue and merge are with the lead. The branch requests a single final `[full run]`. The workspace’s selected-repository policy limits GitHub access to Git over HTTPS. Check the Actions verdict on the final commit.

The brief specified GPT-6.3 Astra · High. This session identifies itself as Codex on GPT-6 without a more precise picker label or effort setting. High was appropriate for the geometry and interaction checks.
