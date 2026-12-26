# 0846 – The drive tool: draw a path or drive it yourself (0846a – f)

**Started by:** owner, 22 Dec 2026: `0598 pick: bumps=both, curve=spline, take=exact, pad=xbox, kinds=car-truck-crane, tyres=E, blur=offer, start=now; build V0 … V10` · note: "Later potentionally also controllers like steering wheel (i have logitech g920)"
**One tool** for cars, trucks, cranes on wheels, tracked machines and ships (0843). How a vehicle stands on its wheels: **0847**.

| Part | Study's | Title | Starts |
| --- | --- | --- | --- |
| **a** | V0 | The core: record, smooth, plan, drive a stretch again | **now** |
| **b** | V2 | How each kind drives: car, truck, rear steer, crab, tracked; the trailer | after a |
| **c** | V3 | Paths in the app and the "Drive" step | after a |
| **d** | V4 | Drive it yourself with the keyboard | after b, c |
| **e** | V8 | Game controller | after d |
| **f** | – | Steering wheel and pedals (Logitech G920) | later: after e, and a short test on the owner's PC |

**Read first:** `tasks/0598/DRIVE-API.md`, **section 18 before the rest**, then 17 · the study's report in `tasks/0598-study-vehicles-round-2.md` · the prototype `tasks/0598/proto/` (a design to learn from, not code to copy unread).

## Rules for every part

1. The core and the models are plain Python and NumPy: no Blender, the same result on every computer.
2. Worked out at Build and keyed. No Python runs while playing or rendering.
3. What the project stores is the user's work only: the drives. Tracks and lines are worked out again. New saved fields in `tests/data/compat/fields.json`.
4. Every number through `core/units.py`: km/h or mph on land, knots at sea.
5. Every step in the app is one undo. Client view: look only.
6. One green `[full run]`, `changes/<part>.md` (a and b: no version), report, queued.

---

# 0846a – The core (V0)

**Who:** worker · **Model:** Opus · effort High (new algorithm; ships and vehicles both build on it) · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/drive.py`, new `core/drive_models.py` (the registry and the plain model "glide"), tests. No Blender file, no version
**Not:** `core/drive_curve.py`: **0839a is making it now** (branch `claude/kind-mayer-k0a9hz`). Start on `core/path_c2.py`, which is on `main`; take `drive_curve` when it lands · the car and truck models (b) · the ship's (0843a)

1. The editable form, `fit`, `plan`, `redrive`, the recorder, controls maps, devices as data, followers, `Surface` – DRIVE-API 3 – 12 as changed by 18.
2. **First tests: the faults the study's checker found** (section 17, `tasks/0598/check/repro.py A … N`), each red on the prototype and green here. The ones that matter most: crab steering after an edit, creeping at 1 km/h keeps its timing, a turn on the spot is kept.
3. Tolerances are measured against the raw recording, point to segment. A 3.4 km take: under 1 s and 200 MB (prototype: 5 – 7 s, 1.5 GB).
4. A piloted kind's plan runs in steps that can be stopped (the prototype: 5.1 s for a 1.9 km ship line).
5. 0597's `drive_vessel.py` with its 51 tests runs behind this core unchanged but for the names in section 18: say what had to change.
6. `tasks/0846/CORE-API.md` early on `main` (`[skip ci]`): b, c and 0843a start from it.
7. A subagent that did not write it tries to break it.

**Done when:** the table in DRIVE-API 11 is made again with this core, no kind worse, the car's within 50 mm on **every** piece · an unedited take is 0.0 m off at every moment · tests, green run.

---

## Report 0846a (23 Dec 2026)

**Done.** Driving can be recorded, made into a few points, changed, planned frame by frame and driven again from any place on
the path. No Blender file, no version. For 0846b, 0846c, 0843a: **`tasks/0846/CORE-API.md`** (early on `main`, brought up to date 22 Dec).
`core/drive.py` (model, recorder, drive, editing, storing), `drive_controls.py` (keys, controller, wheel), `drive_fit.py` (fit, state
at a place, re-drive, two in formation), `drive_plan.py` (the plan in steps, towed), `drive_models.py` (the list of kinds; `Glide`, the
example). It starts on `core/path_c2.py`: 0839a's `drive_curve.py` was not on `main` yet.

**The table of DRIVE-API 11 again** (`tasks/0846/measure.py`, same recorded drives, 4-core web machine). "Line within" = every raw row
against the smoothed path; "same moment" = the smoothed drive against the person at the same second.

| Kind | Points | Line within now (prototype) | Same moment, mean / most (prototype) | Lasts (driven) |
| --- | --- | --- | --- | --- |
| Car | 32 (43) | **47.5 mm** (62) – every piece under 50 | 0.18 / 0.45 m (0.66 / 2.2) | 34.04 s (34.00) |
| Truck | 39 (43) | 53 mm (83) | 0.14 / 0.49 m (0.49 / 1.26) | 46.08 (46.00) |
| Forklift | 29 (30) | 19 mm (41) | 0.07 / 0.23 m (0.14 / 0.47) | 30.08 (30.00) |
| Crane, crab | 24 (39) | 72 mm (93) | 0.14 / 0.30 m (0.55 / 0.93) | 44.00 (44.00) |
| Tracked | 13 (10) | 31 mm (97) | 0.01 / 0.03 m (0.09 / 0.15) | 150.04 (150.00) |
| Tug | 23 (37) | 0.41 m (0.87) | 12 / 40 m (130 / 246) | 262 (240) |
| Supply vessel | 17 (19) | 0.79 m (1.78) | 66 / 115 m (437 / 703) | 445 (420) |

No kind is worse than the prototype; the tracked machine takes 3 points more. **An unedited take is played exactly as driven**: at most
0.04 mm (32-bit storage) and 0° off at every moment, all kinds.
A 3.4 km car take: made into a path in 0.53 s, +13 MB. A 1.86 km ship line: 2.1 s in 96 steps, the longest 34 ms.

**0597's vessel** runs behind this core with its 51 tests green (its two cases that skipped themselves are no longer listed; `tests/drive_vessel_0597.py`). What had to change in
it: `step` takes the surroundings (current, wind) as one argument, its pilot follows "going astern" and "nose beside the path",
and `resume` works out the midship speed from a place on the track.

**Independent tester** (a subagent that did not write the code): 11 findings, all of the author's 51 tests were green. All dealt with,
tests `test_t1 … t11`: an edited piece that crept for minutes after a 2 mm offset; crab steering leaving its line; "back on the old
path" said when it was not; ships stopping short in a current without a word; headings flipping in folded paths; speed jumps where
pieces meet; a crawler turning too fast; wrong input taken silently or refused in Python words. After the fixes: 60 random calm drives
of each of six kinds stay within 1.2 x the tolerance with their recording taken away; damaged project data (2,078 variants) is read or refused in a sentence.

**Tests:** `tests/test_drive_core.py` 87, `tests/test_drive_vessel_0597.py` 51. GitHub: full run 51208002438 green. **Two full runs:** the first
(51203815793) had every test green but was red on the skip rule: the vessel study's file skipped two cases (a current above that ship's
hold limit, tested on its own) and a group may skip one; they are now left out by the study's own condition. A third push, a lane run,
came from `main` moving during the merge.
**Model · effort:** Opus · High – right: the fit, the joins and the running wide needed it.

**Open:**
- 0597's stand-in pilot stops up to 150 m short in 2 m/s against her (it brakes through the water, not over the ground); the plan says
  so in a note. 0843a's pilot has to judge its end over the ground (CORE-API says how).
- A ship drive without its recording takes longer than driven: 6–9 % in the table (tug 262 s for 240), but 1.9–5 x in three short supply-vessel
  takes with one point moved (80 s driven → 152, 200, 399 s): bends far inside her turning circle are taken at 0.6 kn. No note says "longer than driven".
- A path far tighter than the turning circle (points centimetres apart) is run wide with a note and can take minutes; the panel (0846c)
  should show the note beside the path.
- A re-drive that does not end on the old path ends the drive there; 0846c shows `info["why"]`.
- When 0839a's `drive_curve.py` is on `main`, `drive.Curve` can move onto it (one class, one place).

# 0846b – How each kind drives (V2)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done 23 Dec 2026 · **Area:** new `core/drive_car.py`, `core/drive_trailer.py`, tests. No version

1. Car, truck, rear steer (forklift), steering on several axles and crab steering, tracked (skid steer, spin). Each says its turning circle, steering rate, speeds, braking and reversing.
2. **Axles as a list** (place, steered by how much, driven), so a three-axle truck and an eight-axle crane are data, not code. The inner wheel turns more than the outer; every wheel's own angle comes out.
3. Trailer: one or two behind each other, semi and drawbar; says when it would fold too far while reversing.
4. Wheel spin angles for each wheel from its own way travelled: no sliding in bends or when crabbing.
5. Numbers from published vehicles of the class with links; no make in the app.

## Report 0846b (23 Dec 2026)

**Done.** The app's own kinds can be driven, changed and planned: car (3 presets), truck (4), forklift, crane on wheels (3 sizes, each on
site with crab steering or on the road), tracked (2); five trailers. No Blender file, no version. For 0846c / d, 0847b, c, f:
**`tasks/0846/CORE-API.md`, "How each kind drives"** – with the table of every size, its link and what is our own choice.

- `core/drive_car.py`: a vehicle is a list of axles (place, how far it steers, driven); turning circle, steering time, speeds, braking,
  reversing in words (`facts`); every wheel's angle and rolling from its own way (`wheels`); `from_rig` reads 0847's text.
- `core/drive_trailer.py`: semi, drawbar, axles in the middle; one or two; jams at a largest angle; "folds too far at … s, … into
  reversing" and "from here steering cannot straighten it"; the same step by step for 0846d, with "go back".
- `core/drive_plan.py`, `drive_fit.py` (0846a's): a kind may give its own cruise speed (on wheels at most 30 km/h where a path has no speed), its
  speed in a bend and its levers; four faults fixed, below. 0846a's accuracy table is the same as before, number for number.

**Measured** (4-core web machine):

| What | Result |
| --- | --- |
| Turning circle driven at full lock, against the data sheet | car 11.7 m, two-axle truck 15.9 m, three-axle 19.1 m: within 5 cm |
| Tractor + 13.6 m semi-trailer in the EU ring (12.50 m outside, 5.30 m inside) | 5.34 m inside: passes |
| Smoothed path against what was driven, 16 presets, 46 – 70 s with reversing, crab, spin | car kinds ≤ 44 mm, forklift 38, trucks ≤ 54, cranes ≤ 95, tracked ≤ 39 (limits 50 / 100 mm) |
| Steered wheels moving sideways, on a changed path | cars, trucks, forklift, cranes on the road ≤ 0.12 % of the way; crabbing 1.0 – 1.4 % |
| Every wheel on an exact circle or crab | nothing sideways; rolled way within 5 mm |
| Two trailers, 960 m, 3,000 frames | 0.10 s; 16 wheels over 3,000 frames 5 ms |

**Broken on purpose:** more than 10,000 drives with keys pressed at random, their recordings taken away. Found and fixed, each a test: wheels jumping up to
80° between two pictures (1 forklift drive in 8); a crawler running its tracks at twelve times their speed where it crept; a take with a few
centimetres to and fro refused when changed, or ending up to 37 m wide; the smoothing stopping on two points a hair apart.

**Different from DRIVE-API:** a steering wheel is a position (section 18), but above 0.7 g sideways the tyres let go: no car turns 8 m circles at 100 km/h.

**Not verified:** car, forklift, crane, excavator and EU figures come from search results' excerpts, as the pages could not be opened from here; the truck
and crawler sheets were read. No turning circle or axle spacing was found for cranes on wheels: theirs are our own choice. Small car, van,
four-axle truck, tractor unit, trailers and all hitch angles too.

**Tests:** `tests/test_drive_car.py` 67, `tests/test_drive_trailer.py` 25; core and vessel 138, all green. GitHub: full run 51284792011 green.
**Full runs:** two green (51281027154 on the first version, then 51284792011 with the fixes); one between them was replaced by the next push. The
random drives should have come before the first one.
**Model · effort:** Opus · Medium – right. Subagent: only a page reader for the data sheets. No independent tester: the second AI's review follows the merge.

**Open:**
- Of some 4,600 random drives two ran 0.4 m wide of what was driven once changed (a hard bend straight after a stop); a note says so.
- 0846c: put `facts`, `wheels(...).notes` and `behind(...).notes` in the panel. 0847b: write the joints from `wheels`, not from the `steer` column.
- Reversing a trailer along a drawn path (the app steering against it) is not made: it follows, and says when it folds. 0847f if wanted.

---

# 0846c – Paths in the app and the "Drive" step (V3)

**Who:** worker · **Model:** Opus · effort High (saved projects) · **Status:** **done** 23 Dec 2026, on the merge train · **Area:** new `blender/drive.py`, `ops_drive.py`, `ui_drive.py`, `drive_view.py`, `blender/steps/drive.py`; additive: `props.py`, functions, places, tour, PC check, guide

1. **Draw a path…**: click points on the ground, Enter. Then press a point and drag it, no button first; click the line = a new point; X deletes. As roads do (0629c).
2. Speed and heading as dots **on** the line: drag along, wheel = value. Stop with a waiting time.
3. **The real line** beside the path where the vehicle cannot follow, with the reason in words. Outline of the vehicle under the mouse.
4. **The step "Drive"** on the time line: its length comes from the plan; Build writes the keys. Two things may not write the same joint at the same moment: Build says which.
5. It works with anything that has one top object, also without wheels set up (a pallet truck that just slides along). 0847a adds the wheels through a hook.
6. **`drive_view.py` is shared:** ships' lines (0839e) use the same dots and drags. Whoever comes first makes it, the other uses it.
7. Clash check, 3D page, model update, copy, Save As, undo: each tried; what does not work says so.
8. Build of a 1 km drive with a 28-part car and with an 11,000-part machine: times in the report.

## Report 0846c (23 Dec 2026)

**4 Motion > Drive along a path**: select a machine or a prop, **Draw a path…**, click along the ground, Enter. In the view: press a
point and drag, press the line for a new point, X deletes, wheel over a dot = value, right click = stop / speed dot. **Add to
animation** gives the step "Drive" with the plan's length.

| Item | How it is |
| --- | --- |
| 1, 2 | Done. A heading dot shows only for a vehicle that can look another way than it goes; the plain thing cannot, a crane with crab steering and a tracked machine can (0846b). C closes a loop, Backspace takes the last click back |
| 3 | An orange line where it really goes, "0.8 m wide: turns no tighter than 6 m"; the thing's outline under the mouse |
| 4 | A key per frame. Two steps that move one thing at one time, a jump or a sudden turn between two drives, a step in the ground: Build says which |
| 5 | With 0846b on `main` the panel has **Drives as** (car, truck, forklift, crane, tracked). The wheels do not turn yet: joining 0847a's wheels to a drive is open. Any machine, unlocked sub-assembly or prop. Hooks for wheels: `tasks/0846/APP-API.md` |
| 6 | `drive_view.py` knows nothing about drives; how 0839e uses it is in `APP-API.md` |
| 7 | Tried: clash check (finds a car driving through a crane's base, clean beside it), 3D page (the drive goes along), model update, Save As + open while built, undo (one Ctrl+Z per edit, in the real app), a load on the hook swings when its crane drives and brakes, cables and hoses, Ride / Watch cameras, a rolling deck, the Client view (look only) |

**What does not work, and says so:** a drive is not copied with its machine (the copy window says it) · a thing that hangs on another
moving thing is carried off its path (Build says so) · a thing on nothing or over a step higher than 25 cm (Build says where).
**Not tried by hand:** a queued render of a drive (saved, opened and built again gives the same places), a lead motion together with
a drive, a person who walks and drives.

**Build of a 1 km drive** (987 m, 109 s, 2,730 frames, hilly ground; 4-core web machine, no graphics card, Blender as a module):

| | 28-part car | 11,228-part stress model (11,542 objects) |
| --- | --- | --- |
| Build & play | 0.2 s | 1.7 s the first time, 2.7 s again |
| Stop | 0.01 s | 1.1 s |
| One frame | 0.1 ms | 111 ms (Blender moves every part) |
| A point dragged, per mouse move | – | 13 ms (the first 60 ms) |

No Heavy PC-check line: Build's time hardly grows with the model.

**Independent test** (a subagent that did not write the code; 134 tests, now `tests/test_drive_break.py`): 13 faults, all fixed. The
worst: a hanging load climbed 4 m per mouse move while its first point was dragged; a drum under a drawn cable turned wrongly on a
driving machine (`vessel_motion.ride` now names a driving machine too – 0845a's fault again); after Stop a person could no longer be
turned; a bend radius of 1000 froze the view for 20 s; mirrored things drove backwards; damaged saved data raised errors.

**Checks:** new `tests/test_drive_app.py`, `test_drive_break.py`, `test_drive_edit.py`, real app `ui_test_drive.py` (24 checks), tour set
"Drive along a path" (2 stops, 0 clashes), PC-check line `motion.drive`, guide section with two pictures.

**Runs on GitHub:** four, too many. 1: red in 6 of 170 pieces – the usage tracker counted the watcher under the mouse as clicks (a real
fault, fixed), the 1000 radius took 2.4 s there (now 0.5 s here), four list rules (guide file name, tour title, last step number).
2: green (51291479438); queued, but `main` had just brought 0847a: a conflict by hand. 3: replaced by 4 while it ran, because 0846b
landed and an unknown kind of vehicle then stopped the panel (found by trying the merge here). **4: green (51298203235, 16.5 min).**
The tour reached its 261st stop: the fixed ceiling of 260 in `tests/test_tour.py` is now 320. **Model:** Opus · High was right (saved projects, a new kind of step, the shared view code).

**For the next tasks:** 0846d, 0847c, 0839e start from `APP-API.md`. For the owner's PC: how the drag feels with a big machine.

---

# 0846d – Drive it yourself (V4)

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Area:** new `blender/drive_live.py`, `ops_drive_live.py`, tour, PC check, guide

1. **Drive…**: arrow keys, a chase view from behind or from above, Space stops, Shift is slow, Backspace goes back 5 s, Enter keeps, Esc throws away. The keys are shown on the screen.
2. Only the top object moves while driving; it stays quick with 25,000 parts (measured: pictures a second).
3. Takes: keep several, pick one. **Drive a stretch again** from any place on the line.
4. An unedited take plays exactly as driven; the panel says when an edit turns a piece into the smoothed path, before it does.
5. Lead motions can be moved while the vehicle drives (boom, forks): what is possible, or why not.
6. **For the owner's PC:** a test-tour stop with five short things to try, and a PC-check line that drives with made keys.

## Report 0846d (23 Dec 2026)

**What it does.** 4 Motion > Drive along a path > **Drive it yourself…**: the arrow keys drive the machine, the view goes with it
(C: from above; the wheel nearer, the middle button looks round). Space stops, Shift is slow, Backspace takes 5 s back, Enter
keeps, Esc throws away. Speed, time and way stand top left, the keys at the bottom, the pressed ones lit. Afterwards the machine,
the view and the selection are as they were; Enter is one Ctrl+Z.

**Takes.** A list under the drive: Drawn path, Take 1, Take 2 …; the one clicked plays. **Drive again from here…** (right click on the
line, or the picked dot) starts at that place and speed and becomes a take of its own. The panel, and the box beside the mouse over
a driven stretch, say that an edit turns that stretch into the smooth path.

**Lead motions while it drives: possible.** 1 … 9 picks one, R / F moves it; Build keys its joints at the same moments. Limits: only
lead motions whose joints are all on the driven machine, one at a time, nine at most.

**Quick with 25,000 parts.** Moving the real machine costs Blender 0.23 s per step, whatever is drawn. So above 300 parts, or in a file
of more than 3,000 objects, the machine is taken out of sight and a **stand-in** is drawn: its biggest parts, at most 300,000
triangles, one plain colour each. Measured with the invented 25,000-part ship on the 4-core web machine (no graphics card):

| | real machine | stand-in |
|---|---|---|
| one step of the drive | 227 ms | 0.3 ms |
| Blender's own work for one picture (64 px) | 532 ms (turning the view) | 37 ms |
| pictures a second in the window, drawn by the processor | – | 1.8 |

The 1.8 is this machine filling a big window without a graphics card: with **no** parts shown at all it needs 385 ms a picture too. The
pictures a second on the owner's PC are **not measured**; from the 37 ms about 25 or more are expected. Starting takes 3 – 5 s with
that ship. While a boom moves on such a machine each step costs the ~0.2 s again: slower, and the guide says so.

**Tested.** `tests/test_drive_take.py` (7), `tests/test_drive_live.py` (14: plays within 4 mm of the drive, all kinds, ramp, takes, a stretch
again, the boom, save / undo / load, the stand-in), `tools/ui_test_drive_live.py` (27 checks with simulated keys in the real app),
the tour stop, the PC-check line. The author's random test (not in the suite): 796 drives with random keys, uneven pictures,
340 stretches driven again: no fault. **Not tested:** a real graphics card, real hands. No subagent was used (the brief asks for none).

**For the owner's PC:** test tour > "Drive it yourself: five things"; PC check > "Drive it yourself: made keys …".

**Left open.** Wheels do not turn while driving (they do nothing in the film either until 0847b joins them). The joints of a machine
too big to move for real are shown moved, but hoses and cables on it are not drawn on the stand-in. No free place for a second
lead motion at the same time.

**Model:** Opus · High – right: the 25,000-part answer needed several measurements. **Runs:** 2 full runs – the first was red
for one thing, the tour stop's title was 5 characters too long for the panel; no lane runs. In the second (51440057142) the real-app
test `welds` ("Cancel stops the picker") went red once: no welding code changed, green in the first run and 23/23 on the web
machine; that one job run again: green. 0791 fixed this test at its cause, so it is worth a look.

**Sent back once, 24 Dec** (a conflict with `main` in `props.py`: two tasks named a class in the same line). Merged, both sides kept.
0868a's machines on track sets had come in meanwhile and stopped the live drive of anything tracked, and every "Drive again from
here…": its hooks ask a drive for its scene, which the live copy did not have. Put right; such a machine now also says itself how it
drives and "Drives as" is not asked. New test: that machine driven, kept, built (it ends where it was driven to within 1 cm / 0.6°,
its tracks run) and a stretch driven again, as itself and as the stand-in. **While you drive it, its sets and tracks stand still**; in
the film they move. The module note moved from `CLAUDE.md` to `tasks/layout/0846d.md`. Local: 16 + 424 + 84 tests of driving and
track sets, the real app 27/27. The full run after it (51621714321) had one red
piece, `locations`: the new test had packed it right behind `liftingmake`, which leaves its own folder in the shared settings, while
`locations` expects a new user (the same here, every time). `tools/ci_real_app.py` now takes that file away before `locations`, as it
does for `start`. The next full run (51633035944) is green. **For the lead:** the train
sent 0868b back on 24 Dec for the same `locations` failure (runs 51619280369, 51627219437); the same two tests in the same piece (r23), not its
own fault – this change cures it once it is on `main`.

---

# 0846e – Game controller (V8)

**Who:** worker · **Model:** Opus · effort High (Windows-only code) · **Status:** built, the owner's try open · **Area:** new `core/gamepad.py`, one page section in Fresing Settings, PC check

1. Xbox-type controllers through XInput, read in the drive's timer. Pulled out while driving: axes to 0, the keyboard goes on. Two controllers: the one that is touched.
2. **Built as one device among others** (DRIVE-API 18): the settings page lists devices, shows their axes moving live, and which axis does what. Nothing in it says "Xbox" where a wheel could stand.
3. A made-up controller for the tests here. PC-check line: "controller found: … / none – skipped", never red without one.
4. Read by a subagent that did not write it. The owner tries it on his PC before it counts as done; the steps are in the report.

## Report 0846e (24 Dec 2026)

**Built, not yet tried with a real controller.** By the brief it counts as done after the owner's try (steps below).

**What it does.** 4 Motion > Drive along a path > **Drive it yourself…** also listens to a game controller Windows treats as an Xbox
one: right trigger go, left trigger brake and back, left stick steer, right stick sideways, bumpers turn on the spot, A stop, B slow. Its
row stands above the keys and lights up. Nothing to install, nothing goes over the network.
- **Pulled out while driving:** everything to 0, the view says "Controller 1 is gone: the arrow keys go on" for 4 s, the drive is kept.
- **Two controllers:** the one touched last drives.
- **Another program in front:** the controller does nothing here; afterwards everything must be let go once.
- **Fresing > Settings… > Controllers** (new tab): every controller, a bar per row that moves live, a pick list per row (what does
  what), Reset, the dead zone of the sticks. Kept on the PC in `fresing_devices.json`, never in a project.
- The word "Xbox" is on no page; a device is a name, a kind and parts. 0846f's wheel is one more source (`tasks/layout/0846e.md`).

**Tested on the Linux web machine, with made-up controllers and a made-up Windows library:** `tests/test_drive_devices.py` (85),
`tests/test_drive_live_device.py` (12), the real app `tools/ui_test_drive_live.py` (37 checks, 10 of them new), the tour stop, the PC-check
line. On GitHub's Windows machine (no
controller there) Windows' own library loaded and answered: "controller: none – skipped (asked xinput1_4.dll)"; the made-up one drove 3.4 m.

**Not tested:** a real controller, how it feels, a wireless one, two real ones, Steam running beside it.

**Independent reader** (a subagent that did not write it; 20,000 random sequences of its own; it compared the calls to Windows with
Microsoft's description). It found six faults, all put right: a stick resting a little off its middle started a drive and crept (serious;
now each part counts from where it rests); a trigger held while coming back from another program drove at once; one worn part made the
whole controller dead; everything set to "Nothing" broke the key help; a damaged settings file could stop the page; the page drew the
whole window again at each look. Not taken over: a settings file of a newer version is read as far as it goes.

**For the owner's PC, after the update**
1. Plug the controller in (or switch it on). Start Fresing Render.
2. Top bar: **Fresing > Settings…**, tab **Controllers**. You should see "Controller 1" and ten rows. Move the sticks, pull the triggers:
   the green bar of the right row moves. Let go: all bars go back to empty.
3. Close the settings. **Help > Test the app – OK / Problem…** (made first when it is new: a few minutes), stop **"Drive with a
   game controller"**, press **Go**.
4. Side panel: **4 Motion > Drive along a path > Drive it yourself…**. Do nothing for 3 s: the trolley must stand still, the time must not run.
5. Pull the right trigger: it drives, the view follows. Left stick steers, left trigger brakes and then goes back, **A** stops, **B** is slow.
6. While it drives, **pull the cable out** (wireless: switch it off). A line says the controller is gone; the arrow keys go on driving.
   Plug it in again: after letting go once it drives again. **Enter** keeps the drive.
7. Only with two controllers: plug both in and use them in turn: the one you touch drives.
8. PC check: the line "Drive with a controller …" says "controller found: Controller 1".

Please send back: what did not go as written, the text of that PC-check line, the make of the controller. If nothing is listed in step 2: is Steam
running, and does Windows list it (Start > type "game controllers" > **Set up USB game controllers**)?

**Left open.** No controller button yet for 5 s back, keep, the view or a lead motion (keys only). A controller Windows does not treat as an
Xbox one is not seen; the steering wheel is 0846f, which starts with a small test program for the owner's PC.

**Model:** Opus · High – right (Windows-only code, and the reader's faults were in the rest-position rules). **Runs:** 2 full runs. The first (51685381733) was red for two lists this
change had to raise: the settings tabs in `tests/test_settings_blender.py` and the number of buttons that work in the Client view (three
more; they change the user's own controller file, never the model). The second (51690062325), with only those two test files
changed, is green.

**Sent back once, 25 Dec 20:42** (a conflict with `main` in `tests/test_workspaces_independent.py`: 0852g and this task had each raised
the same number, the buttons that work in the Client view). Merged, both raises and both reasons kept: 200 + 1 + 3 = at most 204. No code of
the app changed. On the web machine after the merge: the tests of driving, controllers, settings, Client view, function list, guide and the tour
stop, and the real app 37/37. The full run after it (51844768755): one job of 173 (`real app
r50`) hung 15 minutes while it fetched the repository, before any test; that job alone was run again: green. Meanwhile 0861b had landed with a
PC-check line at the same place, the end of `pccheck/lines/motion.py`: merged once more, both kept, the controller's line now
stands beside "Drive it yourself". Its full run (51853165525) is green.

**For the lead:** (1) the number in `test_workspaces_independent.py` is one line every task with a Client view button raises, and the ends of the PC-check
and tour files are where every task adds: two such tasks on the way at once send one back. Against the 16 tasks waiting on 25 Dec at 22:45 only lists that the
train writes itself are left. (2) The counts merge driver (`merge_train.py --merge-driver`) ran for more than 4 minutes on
`tests/data/compat/fields.json` at 100 % of a core, with a clone whose history was cut too short for the right common ancestor; stopped by hand. With more
history (`git fetch --shallow-since`) the ancestors were right; the driver itself was not tried again.

---

# 0846f – Steering wheel and pedals (later)

**Who:** owner, then worker · **Model:** Opus · effort High · **Status:** running – the test program is made (26 Dec), **waits for the owner's result**

**What is known (lead, 22 Dec, read on the web, not tried):** the G920 turns 900° from lock to lock. Users pick it in the "Direct Input" list, so XInput (0846e) is not expected to see it. Microsoft has a racing-wheel class of its own (Windows.Gaming.Input) and names a newer interface, GameInput. Which of these works from the app's Python is **not known**.

1. **First, a small test program for the owner's PC** (made in this task, before any app code): it lists what Windows shows of the wheel by each way, he turns the wheel, presses each pedal and button once, and sends the text file back. No installation. Then the way is chosen.
2. The wheel is a **position** (DRIVE-API 18): 900° of wheel through the vehicle's steering ratio; the steering wheel in the cab turns with it.
3. Three pedals, each with its own rest and end, set by pressing them once. Paddles: forward / reverse.
4. **Force feedback:** find out what it takes; build only a light pull to the middle if it is simple and safe. The owner decides after the test.

## State 0846f, 26 Dec 2026 – the test program is with the owner

**`tasks/0846/wheel_test/`** (branch `claude/exciting-bohr-2u50v9`): `FresingWheelTest-1.zip` for his PC, made by `make_kit.py`. It uses the
Blender of the installed Fresing Render, installs nothing and sends nothing. First every way is tried in a program of its own (one that crashes stops
nothing), then 15 guided steps in Blender's own window: that is where the app would read the wheel.
- **Ways:** DirectInput, Windows.Gaming.Input (as a racing wheel and as a plain controller), GameInput, the old winmm call, XInput. With it: the wheel's
  USB number (C262 = the PC mode, C261 = the Xbox mode, from memory, not checked), is G HUB or Steam running.
- **Steps:** hands off, both ends, straight, a quarter turn (gives the degrees per number), three pedals, paddles, buttons, cross, gear lever, the
  light pull (DirectInput spring, 25 %, ends by itself after 10 s, only when he presses P), cable out and in.
- **`results/Wheel result.txt`** is what he sends: names and USB numbers, no paths, no serial numbers.

**Tried on the web machine:** the whole `.bat` with the real Windows Blender 5.2.3 under Wine 9, all 15 steps with the keys, the text file opens at the
end. Every function number, size and GUID compared with Microsoft's and MinGW's headers by a compiler. DirectInput's reading tried on Wine's mouse
and keyboard. **Not tried:** any wheel, any motor, real Windows, GameInput (Wine has none). No independent reader yet.

**Next, with his file:** choose the way (points 1 and 4), then `core/wheel.py` as one more source in `blender/devices.SOURCES`, kind "wheel".
