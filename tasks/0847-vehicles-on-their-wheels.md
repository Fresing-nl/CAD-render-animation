# 0847 – Vehicles on their wheels (0847a – f)

**Started by:** owner, 22 Dec 2026 (0598 picks: all ★, V0 – V10; the line is in 0846)
**Beside it:** **0846** = the path and driving · **0836** = what vehicles look like. This task: wheels, steering, springs, ground.

| Part | Study's | Title | Starts |
| --- | --- | --- | --- |
| **a** | V1 | Set up a vehicle: wheels, steering, suspension | **now** |
| **b** | V7 | Presets, and the vehicles the app brings | after a |
| **c** | V5 | Ground and ride: wheels on any surface | after a, 0846c |
| **d** | V6 | On the terrain and along a road; bumps, potholes, ruts | after c, 0800, 0629d |
| **e** | V9 | Tyres that squash; motion blur with one tick | after c |
| **f** | V10 | Trailer, tracked machines, the crane driving onto site | after b, c, 0846b |

**Read first:** `tasks/0598-study-vehicles-round-2.md` (report) · `tasks/0598/DRIVE-API.md` section 18 · the prototype files named per part in `tasks/0598/proto/`.

## Rules for every part

1. Worked out at Build and keyed; no Python while playing or rendering, no live physics.
2. **Names:** `vehicle_rig`, not `vehicles` (0836 has those).
3. A vehicle from 0836's library is ready to drive with **no set-up**: its text says where wheels, axles, steering and coupling are. 0847a writes that note; 0836b follows it.
4. Only the vehicle's own parts are read and written, also in a model of 25,000 parts.
5. Invented vehicles only; real sizes from published data with links, no make.
6. One green `[full run]`, `changes/<part>.md`, report, queued. Parts with pictures: the owner's OK first.

---

# 0847a – Set up a vehicle (V1)

**Who:** worker · **Model:** Opus · effort High (mechanisms) · **Status:** done (23 Dec) · **Branch:** `claude/eager-goodall-x4mxwz`
**Area:** new `core/vehicle_rig.py`, `blender/vehicle_rig.py`, `ops_vehicle_rig.py`, `ui_vehicle_rig.py`; one more flow in `blender/ui_setup.py`; additive: `props.py`, functions, places, tour, PC check, guide
**Not:** paths and driving (0846) · uneven ground (c) · how vehicles look (0836) · `core/linkages.py` stays as it is

1. **Set up a vehicle…** in the Set-up window, like the mill's, one step at a time: the body → the wheels → which axles steer → suspension → Check.
2. **Wheels are proposed:** round parts of about one size that stand on the ground, left and right pairs, twin wheels. He ticks or clicks the others. Any number of axles.
3. **Suspension:** None · Up and down (simple) · From the model: double wishbone, strut, trailing arm, rigid axle – through the app's mechanism solver (`proto/kin.py`). A kind that does not fit the clicked parts says why.
4. The steering wheel turns with the front wheels, by a ratio. Joints are made with the app's own functions, so everything that knows joints (poses, lead motions, clash check, 3D page, model update) knows these.
5. **Try it:** two sliders, Forward and Steer, and one for each wheel up / down. Wheels roll without sliding on flat ground; "moved by …" is shown.
6. A model update keeps the set-up; a wheel that is gone is named. Copying the machine copies it.
7. `tasks/0847/RIG-API.md` early on `main` (`[skip ci]`): what 0836b writes for a library vehicle, what 0846c's hook and c get.
8. Test vehicles: the study's invented Test car and Test truck (`proto/make_vehicles.py`), brought into the app's test models. They are plain on purpose.
9. A subagent tries to break it: three wheels, a wheel made of twenty parts, a wheel turned by a joint of the user's own, wheels not on the ground, a mirrored model.

**Design (worker, 22 Dec).** One text per vehicle (`RIG-API.md`) → `core/vehicle_rig.plan` → ordinary joints; what follows (tie rods,
arms, steering wheel, rack) follows **by table**, so nothing runs while playing. The arms go
through the app's own mechanism solver (`core/linkages.py`, unchanged) as in `proto/kin.py`. `core/vehicle_find.py` reads the shapes; part
names only help (the steering wheel needs its name or a click). Driving by hand moves the vehicle's top and its roll joints.

**Done when:** car and truck set up in the real app with clicks, under 2 minutes each · suspension tables equal the study's (14 / 288 / 6 ms, same angles) · tests, tour stop, green run.

## Report 0847a (23 Dec 2026)

**What is there.** 4 Motion > **Vehicles on their wheels** and **Set up a vehicle** in the Set-up window (5 steps: the vehicle, wheels,
steering, suspension, check and try). The app proposes wheels (any number of axles, twin tyres, treads in pieces), the front, the steered axles and
the suspension from the shapes; names only help. Suspension: None, Up and down, double wishbone, strut, trailing arm, rigid axle, with tie
rods, rack, track rod, dampers and the steering wheel. All of it is ordinary joints that follow by table: nothing runs while playing.
**Try it:** Forward, Steer, a slider per wheel, "moved by", Back to start. Copy, Remove and model update keep the set-up; what is gone is
named. `tasks/0847/RIG-API.md` for 0836b, 0846c, 0847b / c.

**Measured (web machine, 4 cores)**

| What | Result |
| --- | --- |
| Set up in the real app, clicks and buttons | car 11 s (8 clicks), truck 11 s (11, one wheel unticked and clicked back) – by a test that clicks fast; a person needs longer, the limit was 2 minutes |
| Suspension tables, app against the study's code on the same machine | double wishbone 12.3 / 14.0 ms, strut 173 / 272 ms, trailing arm 3.6 / 4.5 ms (study's report: 14 / 288 / 6); same angles to 1e-8 rad |
| Making the joints: car (33 joints) / truck (18) | 0.6 / 0.4 s |
| Beside 25,000 other parts (copies of one small part, no window) | set up 3.3 s; Forward ~105 ms a step (a bare move of the car there: ~235 ms); only the vehicle's own chain is posed |
| Slide of the worst wheel at full lock (measured on the parts as they move) | car 0.13 %, truck 0.17 %; before the fix up to 1.3 % (the tester's number) |
| Clash check of both tour animations | 0 rows (72 s for both on the web machine, limit 150) |

**Tests:** `test_vehicle_rig.py` (27, no Blender), `test_vehicle_set_up.py`, `test_vehicle_break.py`, real app `ui_test_vehicle.py` (19 checks), PC check
`motion.vehicles`, tour set "vehicles" (2 stops), 2 guide questions.

**Subagent:** one independent tester that had not written the code. It found 20 faults that my own tests had missed. Fixed, each with a test:
a set-up that stopped half-way left joints behind · Back to start after a pose drove the vehicle away · the copy's wheel joint went under the original · a refused set-up
moved a driven vehicle · two vehicles could share wheels · lost axles, arms or wheels after an update · a user's wheel joint stopped after 10 turns · steered
wheels slid a little · the slider drifted 1.6 mm over 3,000 steps · a model tilted a few degrees lost wheels · a deleted joint was not noticed ·
broken texts and a deleted sub-assembly gave tracebacks. Its worktree branch was never pushed.

**Known, not changed**

- Springs ride along and do not get shorter; the clash check leaves them out.
- The tie rod's inner end stands up to ~9 mm off the rack at full lock on the test car (12 mm with travel): left and right need different rack ways.
- A pose saved while the vehicle stood away and used after Back to start puts it there, with Forward at 0.
- Two vehicles clicked as one, a car lying on its side, and a model scaled to 0.1: the proposal is poor; the user has to click.
- The clash check is slow on a car (~50 s for 2 s of animation): ball joints inside each other are tested point by point. For 0847b / the Clash lane.
- The owner has not tried it on his PC; nothing here was run on Windows or a graphics card by me (GitHub runs the install and the PC check there).

**Runs:** 3 full runs. The first was red: the guide file was not named after its section, a saved list position without a name (it was not
used: dropped), and the Set-up window's two list tests did not know the new set-up – all three mine, missed because I ran the tests of my own area only.
Also red there: `millundo` ("4th axis: the cut and the chips show as before") – nothing of this task; the same code passed 28 / 28 on the web machine and in
the second run: a timing flake.

**Sent back once by the train (23 Dec):** a conflict with `main` in the help text of `tools/guide_screens.py` (another task added a picture mode at the same
place; both kept). `main` merged, no change to the vehicles' code; a third full run (51278030279), green after one job was
run again: "test suite 15" was stopped at GitHub's 15 minutes in `test_gear_rating_0833a_app.py::test_window_list_and_plan_on_random_loads` (in
`core/spool.py`'s drum table, nothing of this task). The second try took 10 minutes (planned 5.3). **For the lead:** that test is slow on `main` too (its first
seeds ran past 100 s on the web machine, branch and `main` alike) and has no time in `tools/ci_times.json`: it will stop other tasks' runs.

**Model and effort:** Opus · High – right for the finder, the geometry and the independent test.

**Next:** 0847b can start. 0847c still waits for 0846c. 0836b reads `tasks/0847/RIG-API.md`.

---

# 0847b – Presets, and the vehicles the app brings (V7)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0847a · **Area:** new `core/vehicle_presets.py`; `core/locations.py` (one more kind, at the end), `lifting_model/classes.py` (steering data; after 0848)

1. Save a set-up with its springs and speeds; Mine / Department / Company; in a `.frsetup`. "Use on this model" matches by names and sizes and asks where it is not sure.
2. The test car and truck in the list; the vehicles of 0836 when they are there.
3. **The all-terrain cranes AT-40 – 500:** wheelbase, steered axles and crab steering, from published cranes of the class with links. Legs in, boom down on its rest = "Ready for the road", one click.

---

# 0847c – Ground and ride (V5)

**Who:** worker · **Model:** Opus · effort High · **Status:** done (24 Dec; the owner said OK to the clip) · **Area:** new `core/vehicle_ground.py`, `core/vehicle_ride.py`, `blender/vehicle_ride.py`

0. **Not yours:** the wheels' turning and steering along a path is **0847g** (running beside this one). Write the body's ride through `drive.BAKE_HOOKS`; whoever lands second joins the two.
1. **What the wheels feel:** fine tiles under the way (6.4 m at 5 cm), filled once at Build from any mesh: a deck, a ramp, an imported ground.
2. **The ride:** the body rides on a plane through its wheels' ground, springs and dampers take the rest (`proto/ride_terrain.py`). Nose down when braking, leaning in bends.
3. Three settings: Load, Soft – Firm, Lean. The truck leaned too much in the study: put right with a stabiliser number in its preset.
4. Never trembles standing still, also on a slope. A crest taken fast: the study leaves this out; say what it costs to add.
5. The owner's source (formulas may be used, texts and pictures not): vehicle-fundamentals.prototypeeverything.com – springs and dampers, load per wheel, slow speed.
6. Wheels against the ground: 5 – 95 % within 15 mm, worst 70 mm, as the study; 1 km in 11 s or less.
7. **A clip for the owner's OK:** the car over a ramp and a rough deck, the truck braking.

## Report 0847c (23 Dec 2026)

**What is there.** A vehicle that is set up on its wheels and has a path in 4 Motion > Drive along a path now rides over the ground when you
press Build & play. Each wheel follows what is under it: a floor, a ramp, a deck, an imported ground, the terrain, under a bridge and over it. Its body
swings on its springs, dips its nose when it brakes, leans out of bends, and comes to rest after the drive. Under **On a drive** in 4 Motion >
Vehicles on their wheels: **Load**, **Soft – Firm**, **Lean**. All worked out at Build and keyed; nothing runs while playing. Build says when a wheel leaves the
ground and where, when a step or a hole is too steep to drive over, and why a vehicle rides without springs (scaled, mirrored, one axle, two in one thing).

**Measured (web machine, 4 cores; the study's terrain for the gaps)**

| What | Result | Asked |
| --- | --- | --- |
| Wheels against the ground, 5 – 95 % | car -10.6 to 10.9 mm, truck -10.2 to 10.6 mm (road); -8 to 8 mm (track) | within 15 |
| Worst wheel | 45 mm (car, track); road 23 and 27 mm | 70 |
| 1 km of drive | 6 – 8 s | 11 s |
| Build of the test car over the deck, 11 s of film | 0.5 s | – |
| The same beside 25,000 parts | about 0.8 s more than without the ride (one run each); no other part written | – |
| Standing still, also on 50 % slopes | moves less than 0.001 mm | never trembles |

**The crest** (point 4): counting it costs no measurable time (0.79 s with, 0.78 s without), so it is in: a car over a 2 m hill leaves the ground at 50 km/h, not at 29 km/h.
**The truck** leans 5° per g with a stabiliser of 0.5 in its class (a vehicle's text or preset can set its own).

**The owner's source** was read last (its site was not allowed on the network before). Only used to check: its damping (0.3 – 0.5 of critical), its
vehicles' swings a second (1.3 – 1.65 worked out from its springs; ours 1.3 car, 1.9 truck) and its box truck's lean (about 4° per g worked out) fit
ours; it holds turns below 80 % of where a vehicle tips, ours stop leaning at 75 %. Nothing was copied.

**The independent test** (a subagent that did not write the code) found ten faults, all fixed or ruled out: the worst were a vehicle that tipped over and went on spinning on flat ground
(long, loaded or Lean at 3), one thrown metres up by a box or a hole, tyres pressed 50 mm into the ground by a load, a loaded one falling too slowly, a
one-axle vehicle that stopped with an error, two vehicles in one thing that lost their springs without a word. Its cases are in `tests/test_vehicle_ride.py`.

**Tests:** `test_vehicle_ride.py` (49: the sums), `test_vehicle_ride_app.py` (10: Blender's keys against the sums, Stop, Build twice, two drives in a row, settings),
tour set "Wheels on any surface" (2 stops, 0 clashes), PC check `motion.vehicle_ride`.

**Clip:** `tasks/0847/ride_clip.mp4` (16 s), made by `tasks/0847/make_ride_clip.py`. The wheels' rolling in it is keyed by that script: in the app that is **0847g**.

**Left open**
- Until 0847g is in, the wheels go up and down on a drive but do not turn. It only has to key Steer and the rolls; `ride.rolled` has the metres (RIG-API section 4).
- Load full, softest springs and Lean 3 together on a 50 % side slope: one wheel can hang 30 cm over the ground. Usual settings stay within 21 mm there.
- A box higher than about 0.5 m in the way at 4 m/s still throws a vehicle about its own height; Build says to lead the path round it.
- Not tested: a deck lying on the terrain, another step on a wheel's own travel joint during a drive.

**Runs:** five full runs pushed. 1: cancelled by 2 a few minutes in (the tour's cameras did not show the vehicles stopping). 2: two red pieces of ~165: a list item used after its list changed in the new tour set (fixed), and the real-app test `startupdate`, stopped at its 10 minutes. 3: only `startupdate` red again: the outer limit was raised, the test's own 600 s was not (my miss) – it makes ~90 tour projects, 7.4 – 10.7 min on that evening's runners for every task; now 13 min inside, 14 outside. 4: with that and `main` merged, `startupdate` green; one piece red for a speed check of task 0860a (`test_workshop_gen::test_quick`: 0.083 s of the 0.2 s allowed, but the yardstick shrank the limit to 0.065 s on that runner; 3 of 3 green on the web machine), only that piece run again: green. **For the lead:** `startupdate` and `tourui` grow with every tour set and must be split.
5 (24 Dec, after the owner's OK on the clip): `main` merged by hand – others had changed the same lines (`CLAUDE.md`, now in `tasks/layout/0847c.md`; `LONG_MIN`), and 0868a had taken the same numbers in the function list and the tour: run 51621028531 (this row is queued only when it is green).

**Model and effort:** Opus · High – right for the solver and the independent test.

**Next:** 0847d and 0847e can start.

---

# 0847d – On the terrain and along a road (V6)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** built · **Area:** new `blender/vehicle_terrain.py`; `core/terrain.py` (new stamps only), the picker's props (additive)

1. Heights, slope and kind of ground from the terrain; mud is rougher than asphalt; grip slows bends. Fine ground under a drive is **drawn** too, so no wheel floats or sinks in the picture.
2. **Drive along this road:** right click on a road → a path in its lane, on the side its country drives on; it follows when the road changes. Crossings and roundabouts: which way, by a click.
3. **Bumps, both ways** (his pick): speed bumps and kerbs as props that wheels feel; potholes and ruts as brush strokes with their real depth in mm.
4. Water on a ford: the wheels go through it, the depth is said; splashes are not here.
5. Pictures and a clip for the owner's OK: road with a hump, muddy track with ruts, potholed yard.

## Report 0847d (25 Dec 2026)

**What is there.** *Drive along this road* (right click on a road, or **Along a road…** in Drive along a path): the vehicle keeps to its lane, on the side
that country drives on; the way out of a crossing or roundabout is a click; the path moves along when the road is moved, until a point of the path is
dragged by hand. Surroundings maker > Outdoor, step **9 Bumps and ruts**: potholes and ruts brushed in with their depth in mm, Fill up. **Speed bump here** on
a road (one per lane), props **Speed bump** and **Kerb stones**. Kinds of ground feel different (asphalt flat, mud roughest) and mud slows bends. The ground
under a drive and under every mark is drawn in 5 or 10 cm squares with the heights the wheels feel. Through water the wheels stand on the bottom;
Build says how deep. All worked out at Build and keyed.

**Measured (web machine, 4 cores)**

| What | Result |
| --- | --- |
| Wheels against the ground **as it is drawn** (rays from above) | street -4 to 5 mm, yard with 90 mm potholes -3 to 5 mm, truck in 120 mm ruts and a ford -13 to 23 mm |
| Springs move | street 36 mm, yard 55 mm, track 85 mm |
| A 1.3 km drive along a road, Build | 9 s |
| Beside 25,000 other parts | a brush stroke 0.8 – 1.1 s, Build of a drive 3.2 – 3.8 s |

**Found on the way and fixed:** a turn at a crossing cut over its raised islands (a wheel in the air): turns now stay clear of kerbs and islands; a gap of 21 mm between
felt and drawn ground at tile borders; fine ground left behind empty after Fill up.

**Tests:** `test_ground_marks.py`, `test_road_way.py` (no Blender), `test_vehicle_terrain.py` (drawn = felt, save and open, a road moved, refusals, ford), real app
`ui_test_vehicle_road.py` (12 checks), tour set "On the terrain and along a road" (3 stops, 0 clashes), PC check `motion.vehicle_road`.
No independent-check subagent ran (the brief names none).

**Clip:** `tasks/0847/road_clip.mp4`, made by `make_road_clip.py`. Its wheels are turned by that script: in the app that is **0847g**.

**Left open**
- `test_terrain_save_breakers::test_real_undo_and_redo…` and `test_maker_water::test_real_undo_redo…` fail on this web machine, on `main` as well (same lines); see Runs for GitHub.
- The clash check of the test car's animations takes 35 – 50 s each (in 0847c's set too): its steering parts, not the ground.
- Potholes and ruts cannot go into a paved yard or a building's floor (said in words). No splashes (0862d).
- Not tried: a graphics card, the owner's PC.

**Runs:** 1 (51689990995, slow: GitHub short of runners): 9 of 171 jobs red, five causes, all mine and fixed: the water's depth counted as a warning (it is now a note
of Build: `info["notes"]`, `k.notes`), a tour title too long, a guide file without a heading of its own, and the step before a save that asked for a look-only
project too early (the safety copy of a newer project was not made). 2 (51695266814): with the fixes; still going when this was written.

**Model and effort:** Opus · Medium – right.

---

# 0847e – Tyres that squash, motion blur (V9)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0847c · **Area:** new `blender/vehicle_tyres.py`, the Drive step's box

1. A flat where the tyre stands and a bulge above it, by the load the ride gives per frame. Prototype "FR soft ground": branch `task/0300-study-soft-parts` (0.15 – 0.20 ms a tyre). Tyre pressure: Hard · Normal · Soft.
2. Twin wheels, tracks left alone, a tyre made of several parts. Clash check and 3D page say what they do with it.
3. **"Motion blur for this drive"**, one tick, off, with the reason beside it: at 25 pictures a second a five-spoke rim seems to turn backwards from 20 km/h. It says what it costs, measured.

---

# 0847f – Trailer, tracked machines, the crane driving onto site (V10)

**Who:** worker · **Model:** Opus · effort High · **Status:** open – waits: 0847b, 0847c, 0846b · **Area:** new `core/vehicle_combos.py`, `blender/vehicle_combos.py`

1. **Trailer:** coupled with a click, comes along by itself, its hoses follow. Reversing that folds too far says so.
2. **Tracked:** moved to **0868a** (23 Dec).
3. **The crane drives in:** drive, stop, legs out, boom up, as one ready animation made of ordinary steps that can be changed.
4. The forklift when 0836f1 has one.
5. A clip of the crane for the owner's OK.

---

# 0847g – The wheels turn when it drives (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `blender/vehicle_drive.py`; additive in `drive.py` (through `MODELS`, `BAKE_HOOKS`, `joint_keys` only), one row in `ui_drive.py`, tests, tour, PC check, guide. **Not:** the ground under the wheels and the body's ride (0847c), keys by hand (0846d)

0846c drives a thing along a path and 0847a gives a vehicle its wheels, but nothing joins them: today a car glides with still wheels.

1. A vehicle set up with 0847a that is put on a path **drives as itself**: its own wheelbase, axles and largest steering angle (`drive_car.from_rig`), chosen by itself, shown in "Drives as".
2. Build keys its top object, Steer and every wheel's rolling (`tasks/0847/RIG-API.md` section 3). Crab and all-wheel steering, tracks and a trailer behind as far as 0846b's models give them; what is not joined yet says so.
3. Backwards, a stop, a start from standing, two drives one after another: the wheels go on from where they stood. A wheel never slips: rim travel against way within 1 mm in 100 m, straight and in bends; what a tandem is dragged sideways is allowed and known.
4. "Try it" and a saved pose before a drive: Build starts from the drawn place (`back_to_start`), Stop puts everything back.
5. A lead motion or a step that also moves Steer: Build says which two.
6. Copy, model update, Save As, the 3D page, the queue, motion blur of a turning wheel: each tried.
7. Time of Build for 1 km with the test truck, alone and beside the stress model.

**For 0847c:** leave it a hook for the body's height and lean per picture; one line in RIG-API section 4.
**Done when:** the test car and the test truck drive a figure of eight with 0 clashes and no slip · a tour stop · one green `[full run]`, `changes/0847g.md`, report, queued.
