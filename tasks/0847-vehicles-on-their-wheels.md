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

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, on the train · **Area:** new `core/vehicle_presets.py`; `core/locations.py` (one more kind, at the end), `lifting_model/classes.py` (steering data; after 0848)

1. Save a set-up with its springs and speeds; Mine / Department / Company; in a `.frsetup`. "Use on this model" matches by names and sizes and asks where it is not sure.
2. The test car and truck in the list; the vehicles of 0836 when they are there.
3. **The all-terrain cranes AT-40 – 500:** wheelbase, steered axles and crab steering, from published cranes of the class with links. Legs in, boom down on its rest = "Ready for the road", one click.

## Report 0847b (25 Dec 2026)

**What is there.**
- 4 Motion > Vehicles on their wheels: **Save as preset…** (a `.frvehicle` file: wheels, steering, suspension, springs, speeds; Mine / Department / Company, the new kind
  Vehicles in Locations, so it goes into a `.frsetup` too) and **Use a preset**. Parts are found by name, size and place, in any of four quarter turns; a longer wheelbase or a
  version behind the name does not matter. Where the app is not sure a window asks which part it is, with the candidates. A preset that does not fit changes nothing.
- The test car and the test truck are in the list (`fresing_render/data/vehicles/`, made by `tools/make_vehicle_presets.py`). A new file there is in the list by itself.
- 8 Lifting plan > Equipment > **Ready for the road**: an all-terrain crane's legs in, boom down on its rest, hook up, and on its own wheels. **On the road** = the front axles
  steer (2 / 3 / 3 / 4), 85 km/h; **On site** = all axles, 20 km/h, and **crab** steering. Cranes from Make a crane… take the same path, but that was not tried.
- **On a drive** has the vehicle's own speeds; `drive_car.from_rig` (0846b, used by 0847g) takes them and the crab angle.

**Measured (web machine, 4 cores).** Wheels against the sums: under 0.1 mm (car, truck), under 0.2 mm (AT-40, 100, 250, 500). One crab or steer angle alone: no slip; both at
once: the wheels stand a few degrees off their way (under 6° in the case tested). Use a preset on the test truck 0.4 s, Ready for the road on the AT-40 0.25 s.

**The published numbers.** Steered axles, the 85 km/h and the turning radii come from makers' and dealers' pages, listed in `tasks/0847/CRANE-SOURCES.md` (the app names no maker). **They were read through
search results: the pages themselves could not be opened from the session.** With a 38° lock the outer front wheel of the AT-500 turns at 15.01 m (published 15.02), the AT-250 at
13.5 m (13.1). Axle distances are the app's own (0807b); none were found published. The 38°, the crab angle of 20°, 20 km/h on site, 7 km/h backwards and ±10 cm of axle travel are choices, not data.

**Left open, for the lead.**
1. **The cranes' tyres go into the chassis frame of the model** when they steer far: free up to 8° (AT-40) and 6° (AT-250), touching at 12° and 8°. The frame has no wheel wells. Also a
   steered rim touches its brake drum, which the model has in one part with the axle. The clash check names both; the guide says so. For 0847f a change in `mobile_carrier.py` is needed (outside this task's area).
2. The tour's crane stop is therefore a still picture at 6°; the clash check of an animated crane was also too slow for a tour set (the set took 148 s with it, about 15 s without).
3. 0836's own vehicles are not in the list: only drafts exist, and they carry their own text.
4. A drive along a path does not key the crab joint: that is the drive's side (0847g / 0847f), `tasks/0847/RIG-API.md` section 5.
5. **Found on the way, older than this task:** just after a project is opened the app closes question windows of the project before
   (`form_window._on_load`); on a slow machine it can also close one opened within a second or so after the load. Seen on GitHub in the new test only; the test now waits. A small task.
6. No independent tester; the second AI's review after the merge is the check, as the rule says.

**Tests.** `test_vehicle_presets.py` (32), `test_vehicle_presets_app.py` (11), real app `vehicle` 25 checks (6 new), PC check `motion.vehicle_presets`, tour stops `vehicle_preset` and
`crane_road`.
**Runs:** two full runs. The first was red by my faults: maker names in a source comment, the crane stop's title too long and without its model, a test's stand-in layout
without menus, the real-app step of point 5. The second (51691139652) is green; one piece (Lifting gear window opened in 10.24 s, limit 10) was re-run by itself and passed: a slow
runner, that window was not touched.
**Sent back by the train (25 Dec)** for a conflict with `main` in `core/drive_car.py` (0866g's fifth wheel) and `tools/guide_screens.py`: merged, both sides kept. Run 51846259203 on
the merge is green; one piece was stopped at 15 minutes in `tests/test_parts_kinds.py` (the parts library's, not this task's: over 5 minutes there) and passed when re-run by itself. One run before it
was replaced after a minute: `tools/guide_screens.py` would have conflicted with the train then riding. **For the lead:** that file's list of picture modes conflicts for every task that adds a picture.
**Model:** Opus · Medium was right for the features; the crab sums and the match were its hard end.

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
dragged by hand. Surroundings maker > Outdoor, step **10 Bumps and ruts**: potholes and ruts brushed in with their depth in mm, Fill up. **Speed bump here** on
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

**Tests:** `test_terrain_marks.py`, `test_road_way.py` (no Blender), `test_vehicle_terrain.py` (drawn = felt, save and open, a road moved, refusals, ford), real app
`ui_test_vehicle_road.py` (12 checks), tour set "On the terrain and along a road" (3 stops, 0 clashes), PC check `motion.vehicle_road`.
No independent-check subagent ran (the brief names none).

**Clip:** `0847d/clip.mp4` in the private repository `Fresing-nl/fresing-render-clips`, made by `make_road_clip.py`; the wheels are turned by the app itself (0847g).

**Left open**
- `test_terrain_save_breakers::test_real_undo_and_redo…` and `test_maker_water::test_real_undo_redo…` fail on this web machine, on `main` as well (same lines); see Runs for GitHub.
- The clash check of the test car's animations takes 35 – 50 s each (in 0847c's set too): its steering parts, not the ground.
- Potholes and ruts cannot go into a paved yard or a building's floor (said in words). No splashes (0862d).
- Not tried: a graphics card, the owner's PC.

**Runs:** 1 (51689990995, slow: GitHub short of runners): 9 of 171 jobs red, five causes, all mine and fixed: the water's depth counted as a warning (it is now a note
of Build: `info["notes"]`, `k.notes`), a tour title too long, a guide file without a heading of its own, and the step before a save that asked for a look-only
project too early (the safety copy of a newer project was not made). 2 (51695266814): with the fixes: green, every job.

**Model and effort:** Opus · Medium – right.

### Second lot (28 Dec 2026, after the second AI's look at the clip)

1. **The car drove on the red cycle strip.** Cause: a road's lane was half of its whole width, with no thought for the cycle lanes on it. Now the lanes share the part
   between the strips, and the drive knows how wide its vehicle is (`route["wide"]`): it moves towards the middle as far as it must to keep off the red. A street of
   6.5 m with two strips has 3.0 m of grey: the test car fits, its left side then stands a little over the middle, as cars drive on such streets. A truck
   too wide for the grey drives near the middle and still touches the red. One rule for everything that asks for a lane (`roads.lane_middle`), so the
   vehicle sets (0836g) get it too. The speed bumps still reach over the strips.
   Tests: one strip on the left, one on the right, two, none; driving on the right and on the left; four road widths; and whole ways through a crossing. The app's roads
   have two strips or none; one strip is tested in the rule itself only. A drive along a road made before gets the new lane when its road changes or it is made again.
2. **The car's rear was cut off in the yard:** the camera stands further back and aims at the middle of the car. The truck on the
   muddy track touched the picture's edge the same way: mended too.

3. **Braking for a corner is a note now, no warning,** on a drive along a road. From a lane nearer the middle the left turn at the crossing is tighter: the car goes
   round it at about 8 km/h, and Build counted that as a warning.

Merging `main` (0869b had taken the name `ground_marks` for something else): the potholes and ruts are `terrain_marks` now, and the page's step is **10**, after Car parks.

**Runs of the second lot:** 1 (52396595001): red – the corner counted as a warning, "traffic on the road" at place 4 in the search, the clash test of the three drives
over its time (their wheels turn since 0847g; the whole drives checked by hand: 0 clashes, GitHub now looks at the start, the bump or the deepest holes and the
tightest bend), and one job that hung in `git fetch`. 2 (52409630980): one red test from a note on `main` (`test_bus_note`), mended there. 3 (52416267493): **green**, with that `main`; its 16 Windows jobs
first stopped because GitHub refused their question whether the installer was built (403), re-run without a new push. Waits for the owner's OK on the clip.

---

# 0847e – Tyres that squash, motion blur (V9)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, queued · **Branch:** `claude/gracious-brahmagupta-y7rnz2` · **Area:** new `blender/vehicle_tyres.py`, the Drive step's box

1. A flat where the tyre stands and a bulge above it, by the load the ride gives per frame. Prototype "FR soft ground": branch `task/0300-study-soft-parts` (0.15 – 0.20 ms a tyre). Tyre pressure: Hard · Normal · Soft.
2. Twin wheels, tracks left alone, a tyre made of several parts. Clash check and 3D page say what they do with it.
3. **"Motion blur for this drive"**, one tick, off, with the reason beside it: at 25 pictures a second a five-spoke rim seems to turn backwards from 20 km/h. It says what it costs, measured.

## Report 0847e (26 Dec 2026)

**What changed**
- **4 Motion > Vehicles on their wheels > Tyres:** Round · Hard · Normal · Soft. After Build & play each tyre stands on a flat and its walls bulge beside the ground, by
  the weight the ride gives that wheel at that picture. The vehicle stands that much lower, and rides harder or softer. **Round is the start value** (as before),
  so no existing film changes its look by itself – say so if new vehicles should start with Normal.
- **Drive step > Motion blur for this drive**, off. On only for the pictures of that drive, in the film and in Render image; Stop puts Blender's settings back. The text
  beside it gives this vehicle's own speed ("from 20 km/h" for the test car, 29 for the test truck) and what it costs.
- Twin tyres bulge without touching; a tyre of several parts and a wheel of one part work (tried on the test car with its wheels joined into one part, not on a library vehicle); wheels in a track stay round and Build says so. The clash
  check uses a tyre cut to its smallest radius (0 rows on the ground); the 3D page takes the tyres round and says that.
- New: `core/vehicle_tyres.py`, `blender/vehicle_tyres.py`, `blender/vehicle_blur.py`, `blender/ops_vehicle_tyres.py`; tour stop "Soft tyres", PC check line
  "A truck on soft tyres", two function entries, guide text and pictures, two guide questions. Hand-over: `tasks/0847/RIG-API.md` section 4.

**Measured** (web machine, 4 cores, no graphics card)
| What | Number |
| --- | --- |
| Normal tyres, standing still | test car gives 2 cm; test truck's soft tyres stand on flats of 38 – 45 cm |
| Tyre against the ground, read back from Blender (what the tests hold it to) | 3 mm on a floor, 4 mm on slopes (18 % along, 12 % across), 6 mm in a bend |
| The nodes against the sums (test limit) | 0.1 mm |
| Playing | about 1 ms a tyre and picture (6 ms for the truck's six) – more than the study's 0.15 – 0.20 ms: a CAD tyre's wall is one strip high and is cut finer first, and its shading goes along |
| Build, truck, 1 km (2,082 pictures) | 7.2 s round, 7.9 s with tyres |
| Motion blur, test car, 960 × 540, Preview, processor | 23.1 s → 31.4 s a picture: about a third longer; the time said before a film counts it |

**Left open**
- What motion blur costs on the graphics card: only the owner's PC can say; the PC check line times it on the processor only.
- In sunlight that just grazes a tyre's wall, short faint stripes can show above the flat (test truck, soft).
- The 3D page's tyres reach a little way into the ground. Tyres squash on a drive only, not under "Try it" or in a pose.
- The ground itself is not pressed in (0847d's ruts are a different thing).

**Runs, model:** One `[full run]`, green at the first try (run 51949856411, 15 min). Opus · Medium was right. No subagents. Locally: the tests of vehicles, drives, estimate, 3D page, guide and the lists.

---

# 0847f – Trailer, tracked machines, the crane driving onto site (V10)

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for the owner's OK on the clip · **Branch:** `claude/wizardly-euler-syo9k8` · **Area:** `core/crane_arrival.py`, `blender/crane_arrival.py`

1. **Trailer:** moved to **0884c** (25 Dec), with steering axles.
2. **Tracked:** moved to **0868a** (23 Dec).
3. **The crane drives in:** drive, stop, legs out, boom up, as one ready animation made of ordinary steps that can be changed.
4. The forklift when 0836f1 has one.
5. A clip of the crane for the owner's OK.

## Report 0847f (26 Dec 2026)

**What changed.** 8 Lifting plan > Equipment has a button **Drives in and sets up…** for the all-terrain cranes (AT-40 to AT-500, and those from Make a crane…). It makes one
animation: Ready for the road · Drives in · Legs out · Jacks down · Boom up · (Turns round) · Boom out with Hook down. All are steps and a drive that existed already, so each can be changed;
nothing new is saved. The crane ends where it stands now. Points 1 and 2 had moved to 0884c and 0868a; point 4 fell away with 0836f1.

- **Which way it comes:** by itself the first free side (left, right, behind): the ground is looked at every 0.2 m under everything the crane passes over. What stands in the way or under a leg
  is named. A path the user drew is never written over; "Along the path it has" uses it. Made again, the user's own steps stay.
- **The crane models:** before, a steered tyre went into the frame beyond 5 – 10° (0847b's open point 1). The frame has wheel wells now, the hubs, struts and mudguards leave room, and the struts slide in
  pockets when the axle moves. All four cranes are made again; numbers, joints, charts and centres of gravity in their files are unchanged.
- **Crab steering on a drive** (0847b's open point 4): Build keys the crab joint too, so the wheels no longer slide.

**Measured on the 4-core web machine**

| What | Result |
| --- | --- |
| Steering from lock to lock (38°), 4 cranes and 6 made ones (smallest, largest, odd) | no tyre or rim touches anything |
| Clashes, the whole animation of the AT-40 | 0 rows (the drive at every 3rd picture, about 22 min to check in three parts; the first try had 1 row of 0.6 mm: the struts, now in pockets) |
| Place at the end of the drive | under 1 mm from where the crane was put, AT-40 to AT-500 |
| Crab steering | every wheel within 1.5° of the way it goes, nose held up to 11° aside |
| Time: make / Build | AT-40 2.5 s / 2 s for 1,400 pictures; AT-500 7 s / 10 s for 1,628 |

**Decided**
- For the arrival it steers with every axle (On site); a crane that is already set to On the road keeps that.
- Legs, jacks and boom take seconds, a real crane takes minutes; the guide says so.
- The tour's automatic clash check looks at six stretches (`PARTLY`), as for 0847g's long drives.

**Left open**
- The driver's way is looked at from above: a low roof over the way that is higher than the crane is fine, a beam lower than it is seen as in the way; a sheet without thickness that stands on edge can be missed.
- A crane already in a project keeps its old shape; place it again for the new one.
- The AT-40's gear housing has 40 mm to the frame: on very rough ground it can touch.

### Round 2 (28 Dec 2026, `tasks/answers/2026-12-28.md`)

1. **The hook is tied while it drives.** A short sling holds it at the towing eye of the front bumper (two slings on the double hook of the AT-250 and AT-500). Four steps between Jacks down and
   Boom up: Hook lowered (with Sling slack), **Hook let go**, Hook up again; the sling stays hanging at the bumper. **Ready for the road** ties it too, so it is tied in every drive; a pose of the crane or
   the lifting plan lets it go. A crane without a front bumper, with the fixed hook, or placed at another size drives as before.
2. **The camera** stands further off while it goes round the front; it goes closer while the sling comes off. The boom's head is inside the picture at every 20th picture of the film.

| Measured on the 4-core web machine | Result |
| --- | --- |
| The sling, all four cranes, 51 shapes each | lies on the hook's steel, never in it by more than 3 mm; ends 0.4 – 0.65 m off the hook; its length changes by up to 10 % while it is taken off |
| Clashes, AT-40, from the legs to the end (every 3rd picture) and a stretch of the drive | 0 |
| Place at the end | 0 mm (AT-40, AT-500) |

The new clip (58 s, 1,458 pictures) lies in the private repository, `0847f/clip.mp4`, pushed on 29 Dec and compared there with the file made here; it is no longer on the branch. (On 28 Dec this report
already said so while it was still being rendered: wrong.) Corrects the table above: its clash row was measured before the last change of the crane
models; the row here is the final one, except that the drive itself was checked whole (every 3rd picture) before the sling was there.

**Left open:** the sling is not on the 3D web page. On the AT-500 the hook hangs so low while tied that its slings sag a little. The clash check does not know the sling (it is drawn, not a part): its
own distance to the hook's steel was measured instead.

**Found on the way:** Build said "Two steps move '…' at the same time" when a step ended and the next began exactly half way between two pictures (the end was rounded up, the start down). Any two
steps on one joint could get it. Such a step now ends on the picture where the next one starts (`animation.frames_of`), with a test; the PC check's own line had shown it. A first mend, inside `frame_of`,
moved single pictures of other films too: the full run's tests caught it (cable, soil, ready-made camera moves) and it is out again.

**And the Review check** took the jump into "Ready for the road" at the very start for a move of the film and said the boom's hook goes into the cab. A pose the film starts in is no move now
(`film_walk.walk`), with a test.

**Not of this task:** `tasks/0888/BUS-API.md` had the triangle limits of a branch that is not on `main` yet, so `test_bus_note` was red for everybody. This branch has the same four rows as 0929's
branch (the code's limits), so both merge without a conflict.

**Full runs of round 2:** the first was overtaken by a newer push; the second red on two (the start pose above, `main`'s bus note); the third (52411972663) red on three tests, all from the first mend in
`frame_of`, and on a PC check piece that ran out of its 10 minutes on a slow machine: "Learning hub (3 of 6)" took 460 s there, 317 – 441 s in two other branches' runs of that hour without this task. **For the
lead:** that line is close to the limit for everybody. The fourth is the one to go by.

**Subagents:** none. **Model:** Opus · High: right for the sling (a rope round a hook), more than the steps and texts needed.

---

# 0847g – The wheels turn when it drives (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, queued · **Branch:** `claude/zen-maxwell-q59zfg`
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

## Report 0847g (24 Dec 2026)

**What changed.** A vehicle on its wheels that gets a path drives as itself, nothing to pick: "Drives as" says "Test car (car)". Build keys Steer and every
wheel. New: `core/vehicle_roll.py` (how far a wheel turns), `blender/vehicle_drive.py` (joins path and vehicle through the hooks). Small additions: `drive.py` (Build names the
other step that moves the same joint), `vehicle_rig.py` (`AFTER_SET_UP`: a path that was there before the wheels gets them), one row in `ui_drive.py`.

**Measured on the 4-core web machine**, on the parts as Blender moves them, not on the app's own sums:

| What | Result |
| --- | --- |
| Slip, figure of eight (the tour's) | car 0.3 mm in 100 m, truck 0.5 mm in 100 m (asked: 1) |
| Slip, two full circles at 5 m/s | car 0.8 mm in 163 – 166 m; truck 1.4 mm in 163 – 173 m |
| Backwards, a stop, two drives | 0.8 mm in 42 m |
| Crane with four axles, no springs, 72 m | front wheel 4 mm, all of it while it starts and brakes (its body dips); 0.01 mm in a 13 m stretch at even speed; the two rear axles that do not steer are dragged 6 % sideways in the bend, as known |
| Clashes, the whole eight | 0 rows: car 629 pictures (406 s to check), truck 1,039 (121 s) |
| Build of 1 km with the test truck (2,217 pictures) | 5.6 – 6.2 s, of which the wheels 0.1 – 0.2 s |
| The same beside the stress model (11,228 parts) | 7.8 – 8.5 s, of which the wheels 0.1 – 0.2 s |

**Each tried** (a test unless said): copy (its own path; a path is not copied, as before) · model update with another wheelbase (it drives with the new one) · saved and opened again ·
the 3D page (every wheel's place against Blender's, within 3 mm) · motion blur (between two pictures a wheel is half way, never the short way back) · a saved pose before the drive · Try it before,
Stop after · a lead motion and a joint step that steer meanwhile (both named) · twice as large, mirrored · the render queue (by hand: 61 small pictures, the wheels turn). Motion blur was read
from the places, not looked at in a blurred picture.

**Decided**
- Point 4: Build does not call `back_to_start`. A path lies on the ground, not relative to the vehicle, so it starts right from anywhere, and Stop puts it back exactly where it stood, also after Try it.
- Before a drive the wheels turn over while it still waits; Build says when it waits too short.
- **The automatic clash check looks at three stretches of each eight** (the start, both tightest bends; `PARTLY` in `tests/test_tour_clash.py`): the whole car takes about 7 minutes. The whole drives were
  checked by hand, above.

**Left open**
- Crab steering: the Steer joint cannot turn all wheels the same way, so they slide there; Build says so. A joint of its own for that = a later task.
- A trailer behind and a vehicle that is driven as a tracked machine: 0847f. With "Without wheels" or "Tracked machine" picked, the wheels roll with the real way but slip where no wheel could; Build says so.
- The clash check is slow for a rolling wheel close to its arms (about 0.7 s a picture on the car): worth a look by the clash lane.

**Runs:** three full runs. 1: one red piece of ~170 (the rule against storing arrays in project data took a plain list for one: line reworded). 2, with `main` merged in: every other piece green, but "test
suite 80" stopped at its 15 minutes, twice (none of this task's files in it; the same on 0866g and 0862b tonight). Cause: `test_lifting_pose_clash_kb.py::test_the_fixed_hook_hangs_free` (221 s and 100 s)
and `test_track_sets_break.py` had no recorded time, so the piece was planned at 6.6 minutes; their times are recorded now. 3: green (run 51699233925). **Sent back by the train on 25 Dec** (0877a had cut
`test_tour_clash.py` into eight files): `main` merged, the rule for the two long drives now sits in the shared `check_set`; full run 51851729604 green after two pieces were run again: a chips render
stopped at its 300 s (85 s on the web machine), and piece 43 stopped at 15 minutes, 89 % done, no test failed.
**Model:** Opus · Medium was right. No subagents; the second AI's review follows after the merge.

