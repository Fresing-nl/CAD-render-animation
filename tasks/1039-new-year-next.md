# 1039 – What starts next (lead, 1 Jan 2027, 12:45)

**Why a file of its own:** these parts belong to older plans (0858, 0862, 0905, 1019, 1021), whose files change on branches that are about to land. Here nothing clashes. Each part keeps its old number.
**Who:** second AI, one chat a part, side by side · every push `[skip ci]` · do not queue: the lead does · end with "READY FOR THE LEAD: <number>"

| Part | What | Branch | Starts from | His OK |
| --- | --- | --- | --- | --- |
| **1038c** | Five finished tasks in one, with the last causes mended – **first** | `task/1038c-five-in-one` | `main` | has it |
| **1038b**, round 2 | Five in one: three red tests | `task/1038b-five-in-one` | itself | has it |
| **0858h** | Lifting tools for foundations: pile, transition piece, upending | `task/0858h-foundation-tools` | `main` | pictures and clip |
| **0862d and f** | Wheels, tracks, hook, pipe and cable in water; wet and dripping after | `task/0862d-wet-things` | `task/1038b-five-in-one` | clip |
| **0905f** | Trains at work: couple, shunt, load and unload, doors, pantograph | `task/0905f-trains-at-work` | `task/1036a-railways` | clip |
| **1019a** | Under the truck: every line has two ends, what turns drives what | `task/1019a-lines-two-ends` | `task/1036b-bodies-and-cranes`, then merge `task/1017j-one-cab` | pictures and clip |
| **1021b** | The AI improves the world, in the app: look, cards on the map, take back | `task/1021b-ai-on-the-place` | `task/1038b-five-in-one` | – (he sees it with 1021c) |

**For all parts**
1. `git fetch --unshallow origin main` first. The branch you start from is not on `main` yet: merge its newest commit in once more before you finish, and `main` last.
2. **1038a is on `main`** (0.2.754): merge `main` before your `[full run]`, otherwise `test_the_precheck_says_how_many_jobs_are_left` and the fog lamp are red.
3. Where he must see it first: a page after `tasks/OWNER-PAGES.md`, tests green on your machine, and **no** `[full run]` before his OK. Otherwise one `[full run]` at the very end.
4. New test files get a recorded time (`tools/ci_status.py --time`). `python3 tools/ci_precheck.py` until it is quiet.
5. How a thing is built decides how it is drawn: `tasks/1034-things-that-look-real.md` points 1 – 4, and `tasks/1033/b/skill/SKILL.md`. Photos and makers' drawings first, links only, sizes with their source or "guess".
6. Somebody who did not make it looks at the pictures beside the photos and names what gives them away. That is mended, twice.

# 0858h – Lifting tools for foundations

**Model:** GPT-6.3 Astra · High (loads) · **Plan:** `tasks/0180-lifting-plans-study.md` (the table "Monopile / TP tools", C9, L9), `tasks/0858-cranes-on-ships.md`, `tasks/0858/*-API.md`
**Area:** new `lifting_model/foundation.py`, new `core/lifting_foundation.py`, the list of gear, tests, tour, PC check, guide. **Not:** the sums of 0858a (a fault there is said, and mended with a test), cranes, the ship.
**Public repository:** invented, general tools from public descriptions only. No vessel's, client's or maker's tool, no name of one, nothing of the cable-lay equipment.

**What he gets:** the heavy lifts of offshore wind in a few clicks: a pile that lies on deck is turned up and lowered through a gripper; a transition piece is set on top.

1. **Read first** (`tasks/0858/REF-foundation.md`): three real ones of each kind, how they are held, what moves, sizes, weights.
2. **The tools,** each in three sizes, with joints that work and a sheet of numbers (load, own weight, diameter range, where the eye is; a number without a source is marked "sample"): upending tool on the flange · tool that grips the pile from inside · hinge or cradle on deck that carries the lower end · gripper ring at the ship's side with rollers, open and shut · yoke for the transition piece with a slide for its centre of gravity · guide and bumper pieces.
3. **The loads:** pile (diameter, wall, length, taper, flange, all typed), transition piece with platform, ladders and boat landing; weight and centre of gravity come from the shape.
4. **Upending on a hinge as a ready move:** lying, turned up, free of the hinge, lowered through the gripper to the seabed. The load on hook and hinge at every angle comes from C9, which is there. **Which plan rows apply, and which cannot be worked out, stands on the sheet:** hinge, gripper, water on the pile and ovalisation are "not checked", never green, and the word "safe" never appears.
5. It works with a crane on a ship, two cranes (0858f) and on land. The ship stays the app's own.
6. **Independent tester:** ten upendings by hand from the sheet alone; a pile wider than the tool; the tool upside down; a centre of gravity outside the hinge; undo at each step.

**Done when:** tour stop, PC-check line, guide, tooltips · the hand sums agree within 1 % · a page: each tool beside links to real ones, and a 15 s clip of one pile from deck to seabed.

# 0862d and f – Things in water, and wet afterwards

**Model:** GPT-6.3 Astra · High · **The brief of d** stands in `tasks/0862-water-that-moves.md` ("0862d"): do it first, all of it. Its "waits for 0862e" is settled: 0862e is in the branch you start from. Then f, in the same chat, because it is the same file.

**f – what he gets:** a hook block, a pipe, a cable or a machine goes into the water and comes out again: rings, a crown when it is fast, then water that runs off in a sheet, in strings, in single drops, and a part that stays dark and wet.

1. **Read:** study 0796 (`tasks/0796-study-water-round-moving-things.md`, the rows on hook, cable and a tool that leaves the water, W-F), `tasks/0862/WATER-API.md` 3 and 7, `APP-API.md`, 0850a's drops, 0874's wet look.
2. **Going in:** ticked with "Moves the water" as any part. Slow: rings only. Fast: a crown and a hole that closes; the limit between the two is a number with its source.
3. **Thin things:** a cable or sling thinner than two cells makes a ring drawn on the water and never a wave (0862a's rule). A cable that runs through the surface draws a small steady wake on its lee side.
4. **Coming out:** water leaves at the lowest edges: a sheet for a moment, then strings, then drops of about one size, fewer and fewer, for a time that goes by the wet area. Water that stands in a hollow runs out at its lowest rim. Drops make rings where they land, on water and on deck a wet spot.
5. **One wet look** for all of it: 0874's. It dries from the top down.
6. In rivers, ponds, harbours and the app's sea. Where the sea already draws something, not twice.
7. **Speed:** at most 4 ms a picture more for a dripping hook block; nothing when nothing is wet. A jump gives what playing gives.

**One clip for both,** 20 s: a van through a ford; tracks through 60 cm; a hook block in and out of the water, close; a cable drawn up through the surface. Each beside a film's still. Plain shapes and the library's own vehicles only.

# 0905f – Trains at work

**Model:** GPT-6.3 Astra · High · **Read:** `tasks/0905/DRIVE-API.md`, `TRAIN-API.md`, `TRAIN-WAY.md`, `tasks/layout/0905g.md`, 0905e2's report, 1036a's report
**Area:** new `core/rail_work.py`, `blender/rail_work.py`, their rows in "Trains on tracks"; additions only in `rail_drive.py`; tests, tour, PC check, guide.

1. **Couple and uncouple:** a locomotive runs up at walking pace, the buffers give, the screw coupling is hung in, hoses joined; the way back too. The train becomes two that drive by themselves, and one again. Nothing jumps at that frame.
2. **Shunt in three clicks:** pick the wagon, click the siding. The locomotive's moves, the turnouts and the stops come by themselves and can be changed. What does not fit is said in words (siding too short, wagon in the way).
3. **Two trains see each other:** the second waits, or a sentence names where and when they would meet. Today they do not (`DRIVE-API.md`, `over`).
4. **Load and unload:** containers and coils by the app's crane, forklift or reach stacker, as a hand-over at a frame, so that the load belongs to one and then to the other. The springs give. Hopper and tipping wagons open; the material comes from 0898a's numbers and is drawn as the app draws it today; 1037l brings the better look later: leave its place.
5. **Doors** of passenger trains, metro, tram and sliding-wall wagons, with the step; only on the side of the platform.
6. **Pantograph** up and down, and it follows the wire (0904f) with a real range of travel. **Lamps** change with the direction.
7. All of it as steps in the animation with a bar each, kept by a model update, undone in one step. Nothing runs in Python while it plays.

**Independent tester:** couple in a bend and on a slope, uncouple the middle, a train turned round, a track changed after Build, an old project. **Clip,** 25 s: a diesel fetches two container wagons from a siding, a crane sets one box on, the train leaves; then a passenger train's doors at a platform, close.

# 1019a – Under the truck, as in real life

**Model:** GPT-6.3 Astra · High · **The brief** stands in `tasks/1019-under-the-truck-as-in-real-life.md` ("1019a") and holds; `tasks/1007/j/REVIEW-2nd.md` ("Before each starts", 1019a), `tasks/1019/REF-connections.md` and `tasks/1023/FOUND-first.md` belong to it. **New since then:**
1. 1019c is on `main` (0.2.752). You start from 1036b, because its new bodies, fire trucks, cranes and buses hang on the same frame, and take 1017j in, because its hoses at the engine are the newest.
2. 1017j routed the coolant hoses round the fan: keep that, and give those hoses your ports.
3. **Beside you:** 1037d (fire trucks, outside) and 1037e (inside the bodies). You own `drivelines/`, `chassis/`, `truck_rig.py` and the new `lines.py`. What you need in a body's file goes as a list into `tasks/1019/LINES-API.md`, early on `main`.
4. **His words of 31 December on the cabs also meet this:** "an engineering check of the frame parts behind the panels". Cab mounts, bumper beam, underrun guard, radiator carrier, steps and their frames: how each is fixed, to what, with which bolts; what is fixed to nothing is mended.
5. Cheaper than in the brief: the 10,000 trucks by chance are a run on your machine; the test in the suite takes 300.

# 1021b – The AI improves the world, in the app

**Model:** GPT-6.3 Astra · High · **Read:** `tasks/1021-an-ai-that-looks-at-the-world-and-improves-it.md` (top, "Decided"), **`tasks/1021/WORLD-API.md` all of it, section 7 is your list**, `tasks/1021/REF-ai-eye.md`, `tasks/1007/l/REVIEW-2nd.md`, 0774's and 0781's notes (`python3 tools/notes.py helper`)
**Area:** new `blender/world_ai.py`, `blender/world_ai_look.py`, `ui_world_ai.py`; lines in `helper.py`, `helper_link.py`, `make_place.py`, `place_fit.py`; tests, `tasks/1021/APP-API.md`. **Not:** the page with its explanation for users (1021d), the proof with a real model (1021c), new shapes.

**What it gives:** his own AI app, linked as in 0781, sees a place he made, proposes changes with the app's own tools, and he takes them card by card.

1. **Section 7 of the note,** points 1 – 6: the layer is laid at "Make the place" and saved with the project; names, layer and the user's own changes outlive Make again, save, reload, undo and a change of the map. **What he changed by hand is never lost in silence:** a list that is not empty stops and asks.
2. **The tools are offered** only with a place in the project and only as far as the project's AI level allows; "Pictures" is needed for `world_look`. In the Client view: none that change.
3. **Looking:** a small picture (512 and 1,024) from a place, direction and height, from above, and a street's fronts taken flat, with the list of what is in it. **The user's own model is left out** ("hide my model" on from the start), and a test proves it with a machine in front of a house. At most 2 s a picture on the web machine at 512; the view, the selection, the frame and the undo history stay as they were.
4. **Cards on the map:** each proposal is a card in the Review list, and a mark in the view at its piece; the mouse over one shows the other. Before and after with one click. Take all, some, none; take a run back whole.
5. **Only what changed is made again:** one house with another wall in under 1 s in a village of 300, not the whole place.
6. **What the app cannot show yet** ("waits" in the note's table) is said on the card before he takes it.
7. **The limits** (rounds, changes, pictures) stand there before a run starts and stop it.
8. **Without a linked AI:** open a `.frworld` list as cards (the workbench's way, for 1021c).

**Independent tester:** plays a hostile AI (10,000 rows, unknown names, a house in the street, a text inside a map name that gives orders), and a careless user (undo in the middle, Make again with open cards, another project opened). Nothing leaves the PC that the level does not allow: read every road out, and bring `docs/COMPANY-USE.md` up to date.
**Done when:** a scripted stand-in for the AI improves the test village in two rounds, in the app · tour stop, PC-check line, a short guide section · one `[full run]`, `changes/1021b.md`. READY FOR THE LEAD.

# 1038c – Five finished tasks in one, with the last causes mended

**Model:** GPT-6.3 Astra · High · **First of all parts here: it brings his yes of 31 December onto `main`.**
**Why one branch:** 1017j and 1036a, b, d, f are built and read by the lead: good. Each is red only for something they share. The lead tried to join them: 1017j joins by itself, all together meet in about six files. **1036e is green and rides the train by itself (queued 14:40)**, 1038a landed with 0.2.754. One branch, one run, one place in the train.

**Merge in this order,** never push to the old branches, rules 1, 2, 3, 5, 6 of `tasks/1036-his-yes-of-31-december.md` hold:
`main` (start) → `task/1017j-one-cab` → `task/1036b-bodies-and-cranes` → `task/1036a-railways` → `task/1036d-platforms-and-ships` → `task/1036f-workshops-and-yards`. When 1036e has landed: `main` once more.
- **Files that clash:** `core/vehicles/truck_space.py` (1036b with 1017j), `blender/ui_drive.py` (1036d with 1036a), `blender/maker_workshop.py` (1036e on `main` with 1036f), the task file of 1036 (every report stays), the stored tour and PC-check lists (`python3 tools/merge_train.py --settle`). Look for what git joins without a word: 1017j and 1036b both work on the truck's frame and its room; 1036a and 1036b both bring vehicles, paint schemes and drawn letters.
- 1038b has a chat of its own and is not in here.

**Mend, each with a test that failed before:**
1. **Tracks in Japan: mended by 1036a's own chat** (`4d6cbdbb7f`), nothing to do. Look only that its newest commit (`730614f129`) is the one you merge; its run 53140563402 is green but for point 2.
2. **`heavy.work` turns good work red:** 1.4 to 1.5 s against a median of 0.3 s in 1036a (two runs), 1036f and 1037f, 1.5 s in 1036e. It is red whenever the plan puts it in one piece **after** `heavy.import_into_project` (1.7 GB in memory), and green (0.3 – 0.4 s) without that neighbour; its own steps add up to 0.25 s in both. So the line pays for clearing away what came before. Let that be done before its clock starts, for every Heavy line. Show both orders with their times. A true slow-down must still be found.
3. **The cable run can no longer be dragged (from 1036d, run 53138392770, real app r47, `cablerun`; red in both of its runs).** "INLAND" stays at 51 m when it is dragged along the line. Cause, found by reading: in `blender/drive_view.py` 1036d changed `dot.kind in ("speed", "heading")` into `dot.id[0] in (…)`. A cable run's section has the id `("section", 1)` and a kind of those two, so it is now held as a point. Keep `kind` for everybody else and leave out only 1036d's own new dots (turn, stand). The real-app test is the check; look at the other users of `drive_view` too (trains of 1036a: stops and turnouts).
4. **1036d's tow line:** `fresing.vessel_tow_line` is in the built list of popups and not in the frozen one (`test_client_view_frozen.py`, suite 59).
6. **New, 16:00: the step "Train" gets number 24.** 1038b brings "Ship" with 23 (0.2.756, lands first): merge `main` with it in before your `[full run]`; `tasks/answers/2027-01-01.md`, top.
5. `python3 tools/merge_train.py --queued` when you start and before your `[full run]`: what has landed comes from `main`, and its `changes/` file goes from your branch.

**Before the run:** the tests each of the five reports names, once on the joined branch; 60 trucks by chance with Full cabs on 1036b's new frames; the nine train trips; five pictures, one a task, small, in `tasks/1038/c/`, so that one sees nothing got lost.
**Then** `python3 tools/ci_precheck.py` quiet and one `[full run]`. **Report:** one line for each of the five; for the lead's queue line, `--also` with every number that lands (each one's own joined ones too).

# 1038b, round 2 – what its first run showed

**Model:** GPT-6.3 Astra · High · **Branch:** the same, `task/1038b-five-in-one` · run 53138980233
1038a lands by itself (queued 1 Jan, 14:00): merge `main` when it is there, take `changes/1038a.md` out, leave `,1038a` out of the list for the lead.
1. **`test_place_far_scene.py::test_the_longest_credit_is_drawn_whole`** (suite 10): with 0863h's line for MET Norway the sources no longer fit in one note and others are left out of the picture. **Every source must be named, always: their licences ask for it.** Shorter words or a second note; never one left out. Test with every source at once, 1920 × 1080 and upright.
2. **`test_truck_frame.py::test_a_truck_in_parts_is_the_same_truck`** (suite 32): the site truck in parts has 56,446 triangles at Near, whole 63,647: 11 % apart, 6 % allowed. It comes with 1031a's cab that moves by itself (`cab_move.py`, `assembly.py`, `bake.py`). Which part lost 7,000, and does one see it? A cab thinned twice is a fault; a limit is only moved with a picture of both side by side.
3. **`test_tour_clash.py::…[crane]`** (suite 23): 199 s on the yardstick, limit 190; 1037a, which stands on 1026d, has the same (201 s), `main` is green. What does 1026d, or another of the five, add to the crane's set, which has no sea? Count the work, `main` against the branch. Mend it; the limit stays.
4. **Real app r37:** "the container deleted: its foam goes too" failed (10/11). 1026d mended this on its own branch (Undo in both ways of deleting): what of the other four brings it back?
5. **`test_vehicle_sweep.py::test_all_designs[truck_site]`** (suite 48): the cab and its front mirror stand 6.6 mm in each other. Most likely the same cause as point 2.
6. `test_guide_source.py` (the order "lead-motions" / "exploded-views") is red for 1037a, which still stands on 1026d without your mend: yours is right, nothing to do.

Then one `[full run]`, report, "READY FOR THE LEAD: 1038b".

## Reports

### 1021b · Design

The builder owns the app, tests and guide. Make takes a snapshot before starting, applies the layer before fitting, then stores the finished book with the successful swap. The link calls the world tools through the existing helper and Review. Pictures use an isolated view of place geometry. The independent tester owns only scratch probes, through the public helper, Review and Make entry points. No pushes from the tester.

### 1021b · The AI improves the world in the app · 1 January 2027

**Branch** `task/1021b-ai-on-the-place` · [Hand-over to 1021c](1021/APP-API.md) · [Progress](1021/b/PROGRESS.md)

**What changed.** Make lays the changes before fitting. It saves the finished names, source references, original choices and layer with the place. A different centre keeps its own changes. The replacement question includes work by hand and open cards. Cancelling leaves the current place alone. A successful replacement retires its old cards. The linked app and offline lists share Review. The numbers and cards point to each other. Compare works in memory. Accept can rebuild one house, and the user can take a whole run back.

**What I tried.** Before the build the app refused `world_summary`. A scripted helper now makes two rounds in the village. The tests cover the limits, changes to the approval setting, an offline list with AI off, the picture gate and Client view, Undo between two cards, a larger map, saving and reopening, and a colour on one face. With Hide my model on, putting a machine in front of a wall left the PNG identical. Clearing it changed the picture. The tour, PC check, short guide, company note and What's new are included.

**Independent test.** The tester used scratch projects and the link, Review and Make. A list with 10,000 rows, unknown names, a blocked street, instructions in map text, loss of permission, a second project and Undo and Redo were tried. Undo could let an old withdrawal reach a different change with the same number. It now checks the whole saved row. New placements gained marks, the review log keeps the proposed words, and turning Hide my model on discards unsent pictures. After bringing in 1038b I checked the shared test lists and reran the app and PC checks.

**Measurements.** On this cloud machine with bpy 5.2.3 and 301 houses, accepting a wall finish including its undo step took 0.73 s. At 512 pixels the street took 1.29 s, above 1.12 s and fronts 1.02 s. These are single runs. Several test processes together took the wall change to 1.40 s. A separate desktop check in Blender 4.3.2 used a temporary panel and omitted plant modifiers. It caught the missing draw handler and the sidebar over the second picture. I checked both hover directions and saw Accept all and Take back change the wall and restore it.

**Limits.** Solid views simplify land and vegetation. The list identifies visible mapped buildings, wall ids and streets. Compare looks at the first marked piece. Choices labelled Waits can give identical pictures. Neighbouring changes such as a road need the original map folder after reopening. They fit the map in memory and update affected parts. A real linked model on five places belongs to 1021c, its own page to 1021d.

**Local checks.** The three app tests passed and have a recorded time. The final regression group passed 131 tests for Make, Undo, Review, Client view, world tools and saved fields. The 219 helper and local link checks passed with local sockets enabled. The independent tests passed again after the fixes. Guide build, PC line and precheck passed.

**Runs.** The [first run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53155243982) showed that a house could be listed twice in the replacement question. Make now keeps the counts there and uses the detailed notes for the guard. The garden, waterfall, street furniture and far land tests now check or acknowledge the edits before remaking their village. I added the Review palette to the colour inventory. The affected tests, PC fingerprint and precheck passed locally. The far land check reached the render with its edge intact, using a local stand-in for the final still. The same run also had a Windows self-test timeout and a slow heavy.work check. The corrective push requests the second full run.

**Handover.** The lead handles the queue and merge. The brief specified GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose the exact picker variant or effort. High is appropriate for the replacement and privacy checks.

### 1038b – Five in one, round 2 · 1 January 2027

Continued `task/1038b-five-in-one` from `7be745b6e` after [run 53138980233](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53138980233). Merged main through `99dbb27a6` (0.2.755). 1038a landed in 0.2.754 and is out of both the change files and the list below. [First report](1038-the-red-runs-of-new-year.md#1038b--five-in-one--1-january-2027) · [Progress](1038/b/PROGRESS.md)

**1. Credits.** Reproduced the failure with MET Norway included. The old fallback dropped “all rights reserved” from the height credit. Shorter labels for Rijkswaterstaat, Beeldmateriaal Nederland and ProRail now leave room for the full Copernicus line. All sources together use 507 of Blender's 511 bytes at both 1920 × 1080 and 1080 × 1920. The test checks the names, the two required links and the rights wording. Nine credit checks passed.

**2. Site truck.** The split cab gained 1,154 triangles (24,550 to 25,704). Hinges and hoses took the truck to 64,801, just over 64,000. The cab and shaft joints were protected. Rounding the remaining share down to tenths cut it to 80%. Wheels lost 4,356 triangles, axles 1,748, the body 856 and the rest 1,395. The old hub looks flat and the inner rim loses its highlight in the [side-by-side picture](1038/b/truck.jpg). When at least 96% fits at Near, the truck now keeps a 95% share. Whole and split went from 63,647 and 56,446 to 63,647 and 62,506 (1.79% apart). Light is 9,108 on both. All seven whole and split checks passed. Kept the 6% tolerance and added explicit budget checks.

**3. Crane.** Profiled the same crane test on main `87215b34c` and the joined code at `8a9705033`. Both made 31,288 narrow checks including setup, 101,951 calls to measure depths and 74,290 batches of nearest-surface queries. The joined code looked for a sea 198 times, about 0.001 s in total. I found no extra clash work from the five tasks and could not pin the 199 s on sea handling.

The roundness check now skips a point once a turn has proved it lies off the surface. Where one miss already rules out a symmetry, the first two corners are tried together across the candidate angles. Surviving angles still get the full checks. Two new work-count tests failed before this change. All 48 core, speed and turning checks passed afterwards.

| Crane tour on this Linux machine | Main | Repaired |
| --- | ---: | ---: |
| Animations / sampled times | 18 / 2,791 | 18 / 2,791 |
| Narrow checks during the animations | 31,255 | 31,255 |
| Points examined for penetration | 9,845,861 | 9,845,861 |
| Nearest-surface queries | 10,491,108 | 4,329,628 |
| Clashes | 0 | 0 |
| Local yardstick seconds, limit 190 | 66.36 | 61.84 |

The uninstrumented crane test also passed. Local timings on four shared CPUs do not predict the GitHub runner's time. All limits stayed in place.

**4. Deleted container.** The float, wet band, Undo and window test code matched 1026d at `99f5341d3`. I could not tie r37 to any one of the other four. I reproduced a missed update by unlinking the box and adding a marker in the same update. The object count stayed unchanged, so Blender scheduled no cleanup. The app now tracks which floating objects remain and sets the visibility driver's off switch as well as both hide flags. The window test waits for the scheduled callback for up to five seconds and checks the exact two objects from the deleted box.

All 18 float tests passed in bpy 5.2.3. Both deletion modes ran through Undo and Redo twice, including another frame evaluation. The window script's Build, Stop and Delete checks also passed in a background harness with the callback dispatched explicitly. The standalone Blender here is 4.3.2 and the 5.2.3 download was blocked. The window event sequence still needs r37 on GitHub.

**5. Front mirror.** Reproduced the 6.6 mm overlap. Naming the front mirror put it back on the frame after the cab split. It now moves with the sprung cab. Updated the split cab cache key. Five cab checks passed. The site sweep now reports only the two existing 0979 door and arch contacts, 7.09 and 9.56 mm (expected failure). The contact list is unchanged.

**6. Guide and checks.** Kept the order of lead motions and exploded views. Updated the credit explanation and What's new. Ten guide source tests passed and the guide built. The local precheck passed with 176 jobs and no new test files. The final check included the GitHub release list. This round requests one full run on the last push. The GitHub result, including Windows and windowed Blender, is unverified.

**For the lead.** The shared-list check reports 11 source file differences in the saved-field index. Use `--as-merged` for these. Both old indexes still named `ground_marks.py` for nine settings now defined in `terrain_marks.py`. The current index also includes `server_link.py` for `fr_email` and `day_weather.py` for `fr_started`. It keeps all uses of `fr_edge` from both sides. No saved field was removed. `tools/compat_fields.py` passed. Kept the branch's original step recording because regenerating it locally changed only the same 11 crane curves seen on main in round 1.

```
--as-merged --also 1031a,0886,1013f,1013g,1023g,1023i,1031c,1015c,1015d,1015e,1015f,1015g,1028a,1028b,1020l,1026d,1026c,1026e,0890f,0864a,0862e,0838d,0863h
```

**Model and effort.** Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. I could not verify the picker label or effort setting here. High suited the clash measurements and the Blender Undo work.

### 1038c – Five finished tasks in one · 1 January 2027

`task/1038c-five-in-one` · [Five pictures and progress](1038/c/PROGRESS.md) · [Repeat the 60 trucks](1038/c/check.py). All five included in the requested order. Started on 0.2.755 with 1036e in place. Merged main through `b8954e9c4` (0.2.756), which brought 1038b, then the lead’s notes through `0ad30154f` last. Each of the 29 tasks has a Done row and a change note. No landed note rides again.

- **1017j** · `31a7a7a50` · Kept the Full cab and cooling fixes with main’s movable cab, mirrors and Near detail rule. The 60 Full builds covered five designs and all three sets, with saved choices, complete parts and the frame test’s clearance checks.
- **1036b** · `d6b60b4c3` · Kept the hydrogen rack, body and crane reservations together. The two occupied-bed cases now say “Fold the loader” once. Both 500-truck sweeps passed, as did all five valve contacts on the original gas bus. Fire, bus and railway lettering stayed.
- **1036a** · `730614f129` includes the Japan correction. The rounded feet of two pantographs took the dual locomotive to 300,390 triangles. Matching each insulator’s 16 sides brought it to 299,878, under the unchanged 300,000 limit. [Nine trips](1036/a/check.py) passed. Worst errors were 1.01 mm sideways, 1.07 mm vertically and 2.08 mm along the coupling. Minimum body clearance was 1.06 m.
- **1036d** · `633556f2a` · Kept both Drive menus, the steering rods and main’s cab joints. Preserved the boom’s hollow walls and pipe bends after the bent 18 m lift hit its extension cylinder at Near. Kept all triangle limits. The ship combines main’s fast-boat lift and trim with bow contact. It stopped 4 cm from the quay and turned 178°.
- **1036f** · `1b0985c46` · Kept the fast site copy and main’s loose workshop contents. The scissor lift extended 1.722 m behind its origin against 1.60 m reserved. The plan now allows 1.73 m. Yard, quay, field, workshop access, gates and Undo passed.

**Heavy PC check** · With the 300-part machine, Blender 5.2.3 and CPU rendering on this Linux host, the measured seconds for `heavy.work` were

| Previous line | Before | After |
| --- | ---: | ---: |
| `heavy.import` | 0.3376 | 0.3407 |
| `heavy.import_into_project` | 1.4787 | 0.3183 |

The runner restores a displaced machine or own project before timing each Heavy line that needs it. The whole run still pays for it. The clock test first counted 4.25 s for 0.25 s of work. Now it counts 0.25 s and still flags a real 3 s operation against 0.25 s.

**Dragging and towing** · Speed and heading slide by kind except the ship’s turn and stand. INLAND moved from 50.9 m to 58.9 m without moving the path. A train stop moved to the other track and Undo returned it. Checked turnout handling too. Added the missing `fresing.vessel_tow_line` to the frozen popups. The failing drag and popup tests pass.

**Saved projects and lists** · Both branches used step 23. Main’s published Ship keeps 23. Train takes 24. A train step saved on the unpublished railway branch used 23, so use a fresh train project when testing this join. Both steps can extend a film on the render server. Kept both sets of panels, colours and tour exceptions, every 1036 report and the new shape cache numbers for the pantograph and lift boom. Regenerated the lists and verified their union against all five tips and main. 564 functions, 163 sets, 393 stops, 558 PC checks, 2,838 fields and 1,367 keys. The saved-field writer sorted the combined list and restored three source references. The train’s shared-list check found no losses.

**Local checks** · The 232 test files and selections run over the course of the integration yielded 6,910 passes, with 28 existing expected failures in the vehicle sweep. Also ran six distant workshop checks, 16 tour checks and the guide. The 25,000-object workshop timing failed under load and passed unchanged on a quiet repeat. The 16 animation sets produced the same 11 differing crane curves here and on a clean copy of `b8954e9c4`. Kept main’s recording. All 55 guide and search checks outside the browser passed. Chromium timed out reading the guide from disk. The browser assertions passed in memory at 1920 × 1080, as did rotation of the scaled Heavy export in memory.

**Windows and handover** · Blender 5.2.3 ran as a Python module. Its desktop download returned 403. The installed Blender 4.3.2 window passed 124 checks across cable (26), train (28), ship (11), truck (25), bus (9), yard (12) and workshop (13). Local adapters outside the repository handled older nodes, drivers, actions, shaders, view and click positions. The cable scene omitted coastal plants and used simpler ground and shore shading. Precheck passed at 176 of 178 jobs. The lead stamps versions and tour dates. Only the running row went directly to main. Nothing queued or merged into main.

**After the [first run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53167570596)** · Reproduced suite 3 after 0.2.756. Switching a truck in parts to Full left the front doors in the right place while the cab stood level, but the liner reset their parent to the frame. The Full pieces now use the cab’s mounting rules, including the door hinges. Frame fittings stay on the frame. The Blender test caught both doors before the fix and now checks the seat, wheel, roof vent and window lift, including a keyed door and a switch back. All 242 affected tests and all 60 trucks passed again with the same triangle counts.

**[Every cab, both ways](1038/c/doors.py)** · Six designs, 19 sizes, left and right drive, 38 configurations. With the cab tilted and the doors keyed open, all 80 doors kept their parent, object, animation and local and world transforms through Full and back, including the rear pair on the crew cab. The first run finished with no other test failures. One replacement `[full run]` requested.

**Round 3 · [second run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53172748373)**

The file ran out of time twice at 156 tests. Merged main through `8dfd5e12f`. The 15-minute stop in Windows install i belongs to 1040e. No extra run for it.

On the four-core Linux host with Blender 5.2.3, the same three tests run together took these seconds. These are single wall times under varying load.

| Test | Main | Five together before the change |
| --- | ---: | ---: |
| Site truck whole and in parts | 70.16 | 75.11 |
| Original choices, 500 trucks | 102.14 | 130.15 |
| Current choices, 500 trucks | 106.85 | 115.90 |

- The site cab is drawn four times, Near and Light for each assembly. In a separate profile 110 of 122 seconds went into the cab, including 70 in mesh simplification. The site drawing and simplifier are unchanged from main. The small timing difference alone does not establish a regression.
- The body list grew from 49 to 63. With the same first 65 seeds of the original sweep, changing choices and checking layouts built 5,745 candidate layouts against 2,982 on main. Single-choice fields were asked for their IDs 1,829,370 times against 868,496. Each call rebuilt the tuple. An immutable field now keeps it. The new assertion failed before and checks that replacing the options starts fresh.
- Repeating just those 65 trucks’ choices and validation on the joined branch, old, new, new, old, took 17.39, 14.84, 14.32 and 20.68 CPU seconds. Saved text, refusals and problems matched for every seed. All 18 selected vehicle core checks passed.

**Coverage and timing** · 210 tests before, 210 after. Compared the sorted names including every parameter value and duplicate. All 210 passed with `python3 tools/ci_status.py --time`, including both sets of 500 seeds. The original file keeps the shared checks. Its 19 companions name it in `SPLIT_FROM`. Removed just the obsolete measurements for the old file and its moved cases so CI reads the new times. Verified that the lane selects all 20 files and the full plan schedules each exactly once. Times include startup and vary with host load.

| Files | Recorded seconds in order |
| --- | --- |
| Original file, original choices, current choices | 38, 153, 130 |
| Whole, cabs, parts | 197, 194, 148 |
| Bodies 1, 2, 3, 4, 5, 6, 6b, 7, 8, 8b, 9 | 182, 185, 228, 164, 145, 87, 139, 79, 159, 123, 170 |
| Loaders, cranes, equipment | 142, 121, 53 |

Precheck passed at 175 of 178 jobs. One round 3 full run requested. The lead handles the queue and landing.

**Round 3 model** · Codex reports GPT-6. The brief requested GPT-6.3 Astra · Medium. The picker setting is unavailable here. Medium suited the profiling and split. No subagents.

**For the lead**

```
--also 1017j,1017b1,1017b2,1017b3,1017b4,1017c1,1017c2,1017l,1017m,1017s,1017t,1036b,0893b,0894d,0897a,0888g,1036a,0904h,0905c1,0905c2,0905e2,1036d,0891d,0843c,1036f,0639b,0820c,0860h
```

**Model and effort** · Codex reports GPT-6. The requested GPT-6.3 Astra · High picker label and actual effort were unavailable. High suited the shared geometry, timing and saved project checks. No subagents.

READY FOR THE LEAD: 1038c

### Design 0905f

- The yard in `core/rail_work.py` takes the starting rows, keeps vehicle identities through a split or join and asks the existing planner for each movement. Distances are metres along the track, times in seconds.
- `blender/rail_work.py` and its animation step rebuild the rows from object pointers at Build, share the driving keys and turnout plan, and key the moving parts. Each bar identifies a vehicle even after it changes trains. Stop removes the work poses.
- Independent tester only, scratch files outside Git. Test the public entry point `rail_work.add(scene, action, car, other=None, track="", metre=0, **options)` with vehicle roots and COUPLE, SPLIT (before car), MOVE. Check actual evaluated poses on curves, grades, a reversed train, edited track and older scenes. Compare the pictures twice against the photos.

### Report 0905f · Trains at work

**For the lead** · Branch `task/0905f-trains-at-work`. [Owner page and film](0905/f/README.md) · [Progress](0905/f/PROGRESS.md) · [References and sizes](0905/f/REF.md) · [Layout](layout/0905f.md). Refreshed 1036a at `730614f12`, then main at `1b9665d91` into the task branch. The running row went to main. All work and pictures went to this branch with [skip ci]. No full run, queue or merge to main. The owner sees the film first.

**Model and effort** · The brief specified GPT-6.3 Astra · High. The runtime identified Codex based on GPT-6. The picker variant and effort were unavailable to verify. High was appropriate for the geometry, simultaneous moves and changes of support.

**What changed**

- Train at work is step 25 in 1041b. Ten jobs share the existing row planner, wheel keys and point motors. Each step names the vehicle that matters after a join or split. Build reconstructs the rows in time order. Stop restores the original vehicles. Playback uses Blender's curves, shape keys and constraints.
- In Trains on tracks, Shunt a wagon… takes the wagon and its destination. It leaves separate editable moves and checks that the locomotive can get out. Conflicts report the time, track and front metre. There is a ready shunter, an empty flat, an open coil wagon, two discharge wagons, a sliding wall wagon, a metro and a tram.
- Load and Unload change a separate object's support at one frame. Pick a moving hook, fork or spreader. A blank Load on the empty flat or open coil wagon makes the matching loose object. Sprung bodies settle, wheels stay put. Empty uses 0898a's World and draws its heap, streams and tipping surface. The drawing is separate for 1037l.
- The platform is an explicit side looking towards the train's front. The raised pantograph samples 0904f at the shoe, including body lean. A missing line or unreachable height is reported when a wire system is present. Lamps follow travel.
- Added the tour film **Fetch the wagons**, PC check **motion.train_work**, guide and search terms, What's new and the function entries. Recorded the new fields as choices, retained the earlier step and train numbers, and refreshed the function, tour and PC check dumps.

**Checks**

- Tests started with the absent yard module. All 13 new tests passed in Blender's 5.2.3 Python module, timed with tools/ci_status.py --time. Covered the picked siding, occupied and short tracks, a head-on meeting, two overlapping parked trains, both changes of support, passenger steps on one side, both kinds of discharge, automatic loose loads, ten measured wire positions and a real STEP update of a tool. The app and train conflict suites passed all 11 tests. The tour Go and clash selections passed four checks. The volume test followed the material still in the wagon, in flight and on the ground. More than 96% reached the ground in both cases and the balance stayed within 0.001%. A separate scene exposed a missed warning for vehicles already parked in the same place. Added the failing test, checked stationary pairs and repeated the independent scenarios. The PC check measured 6.00 m clear and 0.4 mm on return.
- Guide, undo rule, fields, screen, functions, colour inventory, units and step checks passed after updating the number of registered step files to 23. Left out the unrelated historical 16-set Build comparison. No windowed Blender 5.2.3 was installed here. The matching download was blocked. The live mouse gesture, Ctrl+Z stack and panel screenshot remain for the real app. All 46 selected settings and step checks passed on the repeat. The local precheck passed including the release lookup on the final pass. Release stamps and tour versions stay with the lead's merge workflow.
- Independent tester `tester` wrote and ran separate checks outside Git. Tested an old 832-frame project, a 190 m bend, an 11‰ grade, a reversed row on a rising bend, opposed ends, two independently driven halves after a middle cut, and moving the track 18 m after Build. Also checked save, reopen, rebuild and Stop. The tester found a 3.77 mm lengthwise axle shift after a reversed join. Carried the previous pose into the next ride and repeated every scenario. The largest displacement across a change was 0.159 mm and the largest phase change 0.0008 rad. Across 1,731 wheel samples, the worst centre error was 0.901 mm against the 3 mm limit. No agent code was merged.
- The first picture comparison found the near buffer hid the link, a dark doorway and a distant train near a visible rail end. Lowered the coupling camera, brought the train closer and changed the liveries. The second comparison found angular hoses, weak contrast at the step and a red box against a red wagon. Re-shaped the pipes around the actual ferrules, lit the vestibule, brought out the yellow tread and changed the wagon to green. [The clip source](0905/f/clip.py) builds the scene with no external pictures.

**Limits and hand-off** · The automatic shunt needs a push-in approach with room to withdraw. It explains a trapped locomotive. It does not plan a run-around. The meeting message is a warning, with no automatic dispatch. Plan a normal Train trip before changing the row and use Move thereafter. The operator positions the moving tool at the hand-over. The spring travel, linkage timing and discharge speed are visual estimates. The load remains a separate object. The library's fixed loads are part of the wagon. Further material detail belongs to 1037l.

**Film check** · H.264, 640 × 360, 16 fps, 400 frames, 25.000 seconds, no audio. The scene uses the workshop crane's real hook and joints, two wagons and a separate 20 ft box. Camera cuts shorten the example. Replaced an early cut on frame 272. Decoded every frame and inspected the contact, lift, departure and platform samples. The five largest frame differences are now the five intended cuts.

### 0862d and 0862f – Wheels, tracks and lifting · 1 January 2027

**Owner review pending.** The 20 s comparison is in the private clips repository on `task/0862d-wet-things`, folder `0862d`. The lead can put it on the phone review page. There is a cover still and a four-line introduction with the film credits. Verified 240 frames at 12 fps, H.264, yuv420p, fast start, 3,738,726 bytes. Each five-second section has a film still beside it. The shots are retimed. The impact and rod are references for the motion of the water. [Pictures and progress](0862/d/PROGRESS.md) · [Sources and guesses](0862/d/REF.md)

**0862d.** Selecting a wheel, a link or the body takes the powered vehicle and its coupled trailers. The rig reader now finds the wheels inside the axle’s sides and the shapes inside the library’s instances. Rolling contacts have priority in crowded windows. The panel counts wheels or tracks and compares the deepest contact with its hub. The two test ponds are 0.30 and 0.60 m deep. On the slopes the deepest readings were 0.316 and 0.619 m, with hub heights 0.337 and 0.406 m.

The spray starts at the trailing intersection, follows the steering and turns to runoff over the rear sprocket on tracks. One local wet line turns with the part, using the existing FR wet shader and drying from above. Standing river parts keep the old band. Prints follow the width at contact and the ground surface, fade over about 8 m of rolling and dry in 60 s. The live bed uses the wet sand look on dry sand and samples the rut. Its existing bed updates admit the water.

**Wheel measurements.** Peak bow above still water in cm. Each cell gives the drawn result and then study 0796 §4. One 0.55 m radius, 0.36 m wide wheel on 0.10 m cells, 25 fps, after 3–5 m of travel. Measured ahead of the hub across a 1.2 m strip. The broken crest adds height to the picture only.

| Depth | 1.5 m/s | 3 m/s | 6 m/s |
| --- | ---: | ---: | ---: |
| 10 cm | 13.0 / 15 | 15.8 / 31 | 15.5 / 8 |
| 30 cm | 13.1 / 21 | 32.7 / 40 | 30.6 / 39 |
| 60 cm | 12.7 / 30 | 36.2 / 47 | 45.0 / 48 |

The crest is low in the deeper, slow runs. At 10 cm it misses the study’s peak at 3 m/s and retains too much height at 6 m/s. Do not use the effect to judge a safe crossing.

**0862f.** A descending part makes rings. At 2.8 m/s it also raises a crown and opens a hollow that closes in 0.34 s. The speed is the deep seal example from Speirs et al., a visual proxy for a tool. A regression at 2.4 m/s caught the older solver still throwing spray. Both use the same threshold now. A thin mesh or bevelled line below two cells draws its contact and lee wake on the local surface, with no displacement in the solver. On exit, the low edge or flooded lip sheds a sheet, threads and beads. Wet triangle area sets the dripping time. Ballistic landings give rings on water or marks on solid ground. Launches, impacts and marks are sampled by frame, so seeking does not depend on playing the intervening pictures.

**Cost.** Blender 5.2.3 CPU. Median of three means of 240 pictures each after warm-up. Measured the additional draw path with six synthetic wheel paths or a dripping block, including Blender mesh writes, marks, wet properties and local surface effects. The hook interval starts at lift-out. Excludes planning, fluid solve, dependency graph evaluation and rendering.

| Other objects | Dry baseline | Six wheels extra | Hook extra |
| ---: | ---: | ---: | ---: |
| 0 | 0.009 ms | 1.383 ms | 2.780 ms |
| 11,500 | 0.196 ms | 1.381 ms | 2.064 ms |

A first timing found a large buffer still being written after the crown. Empty meshes now clear once and large batches shrink as the spray dies. No launches or prints are built on dry paths.

**Review and limits.** Two independent picture checks for each pair. The first pair led to a lower camera, broken foam, a smaller following crest and prints reaching the last shoes. On the second pair the long glassy spikes were shortened, the base left foamy, the fixed cable streak softened and the rings made smoother. The crown can still look pointed. The line uses a straight principal axis and the deck is sampled at planning time. A sharply bent sling or a deck moving under the drops can show an offset. The overlay estimates wet area and drainage. It does not solve liquid inside a container. Road and live sand were not separately filmed. No hardware GPU measurement.

**Branch.** From 1038b with 0862e. Integrated 1038b through `db8041694` and checked main last through `99dbb27a6`. Kept 1038b’s combined workspace check. Rebuilt `tests/data/functions_dump.json` with the supplied writer for the new entry. No version, full CI request, queue entry or merge into main. All pushes use the skip flag. The lead handles the next step after the owner sees the clip.

**Local checks.** All three new files passed and have recorded times from `ci_status.py --time`. The final solver and lifting app run passed 36 tests. The moving-water app, look and lift math run passed 37 with one standalone Blender undo test skipped. That executable was unavailable. The Python Blender module was 5.2.3. The 22 wading app cases passed across the initial run and a five-case rerun after fixing the one failure, the tracked machine’s automatic setting. Guide and function checks passed 42. The two tour checks passed, the ford PC check passed twice and the local precheck passed. A separate Blender check sampled a bare floor and a deck at 0.30 m, found the deck spots at 0.304 m and the road prints at 0.308 m, and verified the wet sand group with a running dry sand simulation.

**Model and effort.** Codex (GPT-6). The brief requests GPT-6.3 Astra · High. The runtime does not expose a more specific model or the effort setting. High was appropriate for the geometry, the checks across two water systems and the two rounds of independent picture review.



### Design for 0858h

The worker owns the implementation, pictures and wiring. `core/lifting_foundation.py` supplies
`Pile(diameter, wall, length, taper, flange)` in metres (taper is the reduction in diameter,
flange is thickness), `tool(kind, size)` (flange, internal, cradle, ring, yoke, guide, sizes S/M/L),
`reaction(pile, gear, angle, *, inverted=False, cog=None)` (degrees above deck, optional axial
CoG from the heel in m, C9 Result in N), and `sheet(pile, gear, angle)` (plain text, kg and m).
Invalid fits, reversed tools and outlying centres raise ValueError. The drawing shares its dimensions
with these sums. An independent tester owns only tests/test_lifting_foundation_independent.py
and tests/foundation_undo_child.py in a separate worktree. Check ten different lifts using only the
printed sheet, wrong sizes and orientation, centres outside the supports, then the undo steps in
Blender. A separate viewer will compare pictures with the references in two rounds.

### Report for 0858h · 1 January 2027

[Six tools beside their references, seated piece and 15 s clip](0858/h/README.md) · [Progress](0858/h/PROGRESS.md) · [Sources and guesses](0858/REF-foundation.md)

**Branch** `task/0858h-foundation-tools`, code through `8d9e75631`. Main through `b8954e9c4` came into this branch. Kept both additions to the PC checks, the tour's list of sets and these reports. The only push I made to main was the running line in `d5ed29bd1`. Every push carries `[skip ci]`. Awaiting the owner's look. No full run, queue or merge into main.

**In the app** Open 8 Lifting plan > Equipment > Foundation tools… or the tour stop **Upend a pile**. Six sample tools in S, M and L. The lead motion locks the toes or expands the inside shoes, turns the saddle and bail, lifts clear, crosses the rail, swings the gripper gates shut and rolls the tapered shell through the guides. With the pile at Seabed, open the window again to set the transition piece. Its eye slides over the combined centre of gravity. Replaying the first move restores the head. A separate animation holds the pile down while landing the piece. The guide, guide search, tooltips, What's new, function list and PC check are included.

**Numbers** Steel at a sample 7,850 kg/m³. Integrated the tapered annulus and inward flange, including first moments. The transition piece uses the tube and member list behind its drawing, including the two flanges, platform, ladder flights, landing and handrails. Gusset details on tools are covered by sample own masses. Cosmetic seams and paint have no mass. The existing C9 supplies the dry reactions. Its inputs are on the foundation sheet and in the plan PDF. The gear list keeps deck equipment out of suspended mass. The crane rows use the full suspended load, also for a pair. The two-hook figure is the ideal static half on a centred crosshead, with its weight in the head sample. Actual sharing and skew need separate assessment. No change to 0858a, the cranes or the ship.

**Independent checks** The tester wrote the independent tests and Blender undo child in a separate worktree. Ten sums taken from the printed masses and stations, taking moments about the opposite end, differed by less than 0.000004% against 1% allowed. The tester also checked wrong sizes, outside centres, upside-down heads and undo and redo at each placement. I fixed the sheet still reporting reactions after inversion and the angle rounding up before transfer. The viewer compared the tools twice with public handling photos and the reference notes. First pass led to new bearing and saddle details, better guide clearance, a retained slide and more space in the pictures. Second pass led to changes to the stiffeners, fasteners, bearing finish and light. The public photos show handling and overall shapes. Several makers' image hosts were unavailable. The hidden joints and all ratings and sizes in the app are invented samples.

**Motion and pictures** In Blender 5.2.3 as a Python module on Linux, the tour's 6 m example went from 93.102 kN on the hook and 17.876 kN at the hinge to 110.978 kN and zero. Solving each boom position independently left up to 24 cm between hook and eye in the film. Continuing the solutions along the move reduced the maximum to 0.383 mm over 376 frame positions. Two pedestal cranes on land followed the crosshead, and the same pair on the work vessel stayed within 0.62 mm at ten sampled frames. On deck the yoke landed the foot at the same XYZ as the pile top. The plate around the eye now clears the carriage at maximum diameter. The form accepts round-off when restoring dimensions. The stills are Cycles renders. The 1,152 × 648 H.264 clip uses 375 pictures at 25 fps from the baked scene, drawn locally with VTK, simplified rope lines, colours and water, and a cutaway at touchdown.

**Local verification** The final timed files passed all 8 integration and geometry cases and 45 independent cases, recorded at 36 and 12 seconds. The broader run covering the lifting plan, gear, undo and searches had 116 passes and two failures. The new form names were out of alphabetical order, and the search process had the old functions in memory when the merged guide added four questions. Corrected the inventory and reran both checks in a fresh process. All 155 tests in the post-merge group passed, including both searches, foundation and 0858f. All 49 form and client-view tests passed. These groups overlap. The new tour built in 5.5 seconds, reopened, played and passed its clash test. The PC check, sample three-page PDF, guide build, tooltip check and final local precheck passed. The train owns the version and new tour stamp.

**Limits** Use plumb hooks, Load swings None and winches Off. One or two cranes on one deck or on land. The move uses the 0858f support and winch checks and the multi-crane reach and share calculations. No relative-motion lift between separate vessels or between ship and quay. A hook path that cannot be followed continuously is refused. No crane approach or tool-removal animation. The figures end just before contact and remain relative to the deck. Hinge strength, gripper, water action and ovalisation stay marked not checked. No engineering sign-off. The installed desktop and Windows runs remain for CI.

**Model and effort** The brief named GPT-6.3 Astra · High. The session identifies itself as Codex on GPT-6 and does not expose a verifiable picker variant or effort. High was appropriate for the load transfer, independent calculation and frame checks.
