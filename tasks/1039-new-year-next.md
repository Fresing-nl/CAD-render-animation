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

### Design 0905f

- The yard in `core/rail_work.py` takes the starting rows, keeps vehicle identities through a split or join and asks the existing planner for each movement. Distances are metres along the track, times in seconds.
- `blender/rail_work.py` and its animation step rebuild the rows from object pointers at Build, share the driving keys and turnout plan, and key the moving parts. Each bar identifies a vehicle even after it changes trains. Stop removes the work poses.
- Independent tester only, scratch files outside Git. Test the public entry point `rail_work.add(scene, action, car, other=None, track="", metre=0, **options)` with vehicle roots and COUPLE, SPLIT (before car), MOVE. Check actual evaluated poses on curves, grades, a reversed train, edited track and older scenes. Compare the pictures twice against the photos.

### Report 0905f · Trains at work

**For the lead** · Branch `task/0905f-trains-at-work`. [Owner page and film](0905/f/README.md) · [Progress](0905/f/PROGRESS.md) · [References and sizes](0905/f/REF.md) · [Layout](layout/0905f.md). Refreshed 1036a at `730614f12`, then main at `1b9665d91` into the task branch. The running row went to main. All work and pictures went to this branch with [skip ci]. No full run, queue or merge to main. The owner sees the film first.

**Model and effort** · The brief specified GPT-6.3 Astra · High. The runtime identified Codex based on GPT-6. The picker variant and effort were unavailable to verify. High was appropriate for the geometry, simultaneous moves and changes of support.

**What changed**

- Train at work is step 24. Ten jobs share the existing row planner, wheel keys and point motors. Each step names the vehicle that matters after a join or split. Build reconstructs the rows in time order. Stop restores the original vehicles. Playback uses Blender's curves, shape keys and constraints.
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
