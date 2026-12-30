# 0857 – Joints and mechanisms the app cannot do yet (0857a – g)

**From:** study 0808 (`tasks/0808-study-joints-and-mechanisms.md`, section 9: J1 – J7). Prototype: branch `claude/quirky-goldberg-kvvgsn`, `tasks/0808/proto/`. **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** the build order of the report, J1 to J7. The extras of J8 (a handle in the 3D view, a cam read from the model) stay for later.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0857/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

**a, b and d run side by side.** a and b both add to `props.py` and `ui_motion.py`: a only in the Cylinders box, b only in the coupling box.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (J1) | Ball ends for cylinders and rods | Opus · High | **now** |
| **b** (J2) | Follow by a curve, two leaders, stops | Opus · High | **now** |
| **c** (J3) | Ready joints in one click | Opus · Medium | a, b |
| **d** (J4) | The solver for loops, no Blender | Opus · High | **now** |
| **e** (J5) | Platform on cylinders, still at sea | Opus · Medium | a |
| **f** (J6) | Loops in the app | Opus · High | a, d |
| **g** (J7) | Swashplate | Opus · Medium | f |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0857a – Ball ends for cylinders and rods

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** the session's
**Area:** new `core/ball_ends.py`; `blender/cylinders.py`, `ops_cylinders.py`, the Cylinders box in `ui_motion.py`; `props.py` (`FRCylinder.ends`, `.one_part`), tests, a test model from the study's bench

1. A cylinder whose ends are **balls** instead of pins points any way. Today's are up to 2.9° off under a platform that tilts two ways. Aim: both balls within 0.001 mm on every frame.
2. A **rod of one part** between two balls: tie rods, stabilisers, steering rods.
3. **The ball under the click** is found from the round faces; an eye, a pin or a hole is offered as a pin as today. Not certain: it asks.
4. The rod does not spin about its own line; the barrel keeps its way up. Say the rule.
5. Too long or too short is said, with the part's name and by how many millimetres.
6. Telescopic stages, drive mode, lead motions, copy, Use this set-up on…, model update, clash check, 3D page and queue: each works or says why not.
7. An older cylinder stays as it is, bit for bit.

**An independent tester** tries to break it: ends on one line, ends that meet, a platform turned upside down, ship motion on.

## Report (0857a)

**What there is now**
- 4 Motion > Cylinders: a click on a ball (or its socket) at both ends makes a cylinder with **ball ends**, a pin or a hole a cylinder on pins as before. One of each, a small piece of a ball, or a round shape with no socket round it: a menu asks. **Add rod**: one click on a tie rod, its two balls and the parts they sit in are found by themselves. No switch in the panel: "Pins again" with two balls turns a cylinder on pins into one with balls, and back.
- **The rule of the way up:** the rod turns the shortest way from how it was drawn, seen from the part of its first end (for a rod: the end on the part that stands still). It never spins about its own line.
- **Too long / too short** with the name and the mm: list, row, after Build animation (24 moments of the film and every step's start, middle and end; with the frame) and Review.
- How: two DAMPED_TRACK constraints instead of today's LOCKED_TRACK; no Python while playing. One alone was 0.005 mm off at 3 m, the second takes that rounding away; a third adds nothing.
- Works: telescopic stages, drive mode (one joint below the end; under two tilts it says why not), lead motions, copy, Use this set-up on…, model update (a moved ball is said in mm), clash check (tour animation: 0 clashes), save and reopen, crane sheet, queue (nothing of it runs in Python).
- **3D page:** the animation and the film are exact. The sliders put each joint's own motion on top of the other's: a cylinder moved by two joints was 1.3 mm off at 3° + 3°, 5.3 at 6° + 6°, 21 at 12° + 12° (page's sum worked out, test model). The line under Export… names such cylinders.

**Measured** (4-core web machine, test model, balls fitted from the parts' own points)
- 60 random poses, tilts ±12° both ways, steering ±25°: worst 0.0013 mm (cylinders 0.0009 / 0.0013 / 0.0008, drag link 0.0009, tie rod 0.0008). **So "within 0.001 mm" is met to 32-bit rounding, not strictly**: Blender's stored places alone are 0.0011 off in the CAD pose once the parts are set up. About 0.004 mm at 40 m from the origin.

**The independent tester** (a subagent that did not write the code; `tests/test_ball_ends_independent.py`). The geometry held everywhere: ends on one line and through 180°, ends that meet (0 – 0.01 mm), root turned, mirrored and upside down, 20 s at sea, chains of three rods, drive mode, Build twice, undo, copy, clash 0 rows. **Cylinders on pins: bit for bit as at b9de4d06a** (constraints, drivers, places, saved numbers). Its six faults, all mended:
1. Add rod took the rod's whole sub-assembly along, neighbours too, without a word. Now only what sits on the rod's own line, named in the message.
2. A round pin head counted as a ball. Now a ball counts only with a socket round it; else it asks.
3. After a model update a ball outside its socket, gone, or moved far was not said. Now it is, with the mm.
4. Pins turned into balls kept the wrong stroke. Now it is read again, unless the user typed it.
5. A short misfit in a long film was not said by Build. Now it also looks at every step's start, middle and end (at most 96 frames).
6. Two unclear notes.

**The real-app test** (`tools/ui_test_ball_ends.py`, 13 checks) found one more: the question menu was answered by letting go of the click that opened it. It now opens when the button comes up.

**Open**
- OpenCascade's mesher once gave a whole ball instead of a cut one (106 – 122 % of a ball's surface) where the cut crossed the ball's seam. The test model draws around it; a supplier's file could show it. An importer matter, not touched.
- A rod marked "Level" by hand under Vessel motion leaves its balls by 4 – 9 mm, unsaid.
- A ball seat drawn as a cone or a plain hole asks at Add cylinder (Add rod finds it).
- For 0857e: `cylinders.create(..., ends="BALLS")`, `create_rod`, `ball_pick.rod_ends`, `reach_problem`, `tops_above`.

**Model · effort:** Opus · High, right for this. **Subagents:** one (the tester). **Runs:** two full runs: the first red on a tour title of 48 characters (at most 32; my fault, `test_tour.py` as a whole was not run locally), the second green after its two red pieces were run again twice. Neither red piece was this task's:
- **`tourui`** ran out of its 600 s in four runs looked at (two of them other branches): three on an AMD EPYC 7763, one on an Intel Xeon 8573C. This task's code took 369 s in one run and 583 s in its green one; other branches 461 – 534 s. The new tour set adds one small project (~4 s). **It is at its limit and will turn other runs red: it needs a split.**
- **`test_gear_window_wrap.py::test_the_hover_shows…`** checks clock time (limit 20 ms): 27 ms in two runs on GitHub, 2.4 – 5 ms on the web machine with and without this task; it passed in the first run on the same code. It should be written steady (`tests/steady.py`).

---

# 0857b – Follow by a curve, two leaders, stops

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/serene-lovelace-858flx`
**Area:** new `core/follow_curve.py`; `blender/joints.py`, the coupling box in `ui_motion.py`, `props.py` (`FRJoint.curve`, `.curve_repeat`, `.follows2`, `.ratio2`, `.hold_at_limits`), tests

1. **Follow by a curve:** ready shapes (cam with a dwell, Geneva step, valve lift, sine) and own points (value of the leader, value of the follower). Smooth between points without overshoot. **Repeats each turn** when ticked: today two turns read −1.4 mm instead of 0.
2. **Two leaders:** the sum of two ratios (planetary gear, differential).
3. **Stops at its limit** while the leader goes on; today a follower with a limit of 30° goes on to 80°. Off for older projects.
4. Works with motors, steps, lead motions, poses, cylinders, the 3D page and with scripts switched off (CLAUDE.md section 8: plain drivers, 0 for small results).
5. A circle of leaders is refused in words.
6. Measured: 200 such followers on the stress model, one step of a drag.

**An independent tester** compares 1,000 random curves with plain sums, forwards, backwards and over ten turns.

## Report 0857b (23 Dec 2026)

**What there is now, 4 Motion > Joints, a joint that follows another:** **By a ratio | By a curve** (Ready shape…: cam with a
rest, Geneva step, valve lift, sine; or own points in a list), **Repeats each turn**, **Also follows** (a second joint with its
own ratio), **Stops at its limits**. All off for joints that exist already. Guide section "By a curve: cams, Geneva wheels,
valves, latches", tour set "Cam, Geneva wheel, planets" (0 clashes), PC-check line `joints.follow_curve`, function entry, new
invented test model `test_cams.step`. Hand-over note for 0857c / f / g: `tasks/0857/FOLLOW-API.md`.

**Measured** (web machine, 4 cores, no graphics card):

| Asked | Result |
| --- | --- |
| Smooth, no overshoot | goes through every point, never past the two it lies between; 1,000 random curves at 26,000 places over ±10 turns, forwards and backwards: none wrong against the tester's own sums |
| Repeats each turn | the cam's tappet stands within 0.003 mm of its real cam, the Geneva wheel within 0.006° (tried up to 40 turns) |
| Two leaders | planet carrier and planets within 0.001° of rolling gears |
| Stops at its limit | the bolt within 0.001 mm of its stop, along again on the way back |
| Scripts off | only simple expressions and Blender's own curves; checked for every joint of the test model |
| 3D page | the parts within 0.5 mm of Blender's places, also when both leaders move by one slider (planets were 10 mm off before the page learned to add two joints itself); any page without such a joint is byte for byte what it was |
| A circle | refused in words, by either leader; none came out of ~1,150 random projects |
| 200 followers, stress model (11,542 objects), one step of a drag, middle of 90 steps | the leader alone 40.1 ms · 200 by a ratio (as before) 41.0 · 200 by a repeating cam 41.6 · with a second leader too 48.8 · that stop at a limit 46.8 |

**Independent tester** (a subagent that did not write the code; `tests/test_follow_more_breaker.py`, 23 tests): the 1,000
curves, measured again on the final code, within 1.1 µm / 0.001° (steep ones 14 µm / 0.09°, from Blender's 32-bit numbers) – and **nine faults, all mended**: a
Geneva wheel stood a whole step wrong for one frame at some whole turns (Blender's "repeat with offset"; now drawn as a curve
that comes back + an even slope); a typed number that the joints behind cannot take froze them without a word (now it goes back
to the last one that worked, with the reason); a refused change lost the curve or took the film off (now nothing changes); a
click on the type button that was on already; a stop on a slowly creeping curve; a mechanism behind a typed curve point kept its
old keys (now the built animation is taken off); 0.1 mm of sticking at a stop; a rest before a very sharp snap; absurd numbers.

**What it cannot do, and says so in words:** more than two curves added up, a curve or stop behind a curve with two leaders,
two repeats whose lengths never fit together. Speed joints of cables and tracks, way-cover sections and drum tables keep only a
plain ratio.

**Left open:**
- Before this task already: a plain *ratio* typed while an animation is built leaves the keys of a mechanism behind it as they
  were, until Build & play is pressed again. Only joints with a curve, a second leader or a stop take the film off now.
- Not tried: Ctrl+Z after a refused change in the real app, saved poses put back on such joints by the independent tester.
- Not tried on Windows by hand or on a graphics card (nothing in it is Windows or graphics code).

**Runs:** 2 full runs, 1 of them marked `[full run]`. The first (51435236659) was meant as a check while building and ran full because
`props.py` and `joints.py` changed; 3 jobs red, all real and small: a changed sentence, a list index without a name, a page test
that did not know the new marks. The second (51440095011, `[full run]`) was green in 44 min.

**Model:** Opus · High was right: the drivers, the 3D page and the 20 places that read couplings had to be thought through at once.


---

# 0857d – The solver for loops, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/amazing-keller-pcksj0`
**Area:** new `core/loops.py`, `tests/test_loops.py`, `tasks/0857/LOOPS-API.md`

1. Parts that hold each other in a ring (swashplate, delta robot, steering): joints with free values, rods of a fixed length, balls. From `loops.py` of the prototype, written clean.
2. Within 0.001 mm; at most 1 ms a frame for the swashplate; the same result from the same input.
3. **Never jumps** to another way of assembling: it walks from the moment before. Jumping to frame 500 gives the same as playing up to it, or says that it must be walked.
4. Cannot be reached: names the rod and how many millimetres are missing. Two answers close together, or a dead point: said, never a wild value.
5. Tests against exact formulas: four-bar linkage, slider-crank, swashplate, platform on six cylinders (both ways), delta robot.

**An independent tester** tries to break it: random mechanisms, dead points, huge and tiny sizes, a start that does not close.

## Report 0857d (23 Dec 2026)

**What there is now:** `core/loops.py`, the hand-over note `tasks/0857/LOOPS-API.md` (for 0857f and 0857g), 64 tests. Nothing in the
app yet, so no version.

**Measured** (web machine, 4 cores):

| Asked | Result |
| --- | --- |
| Within 0.001 mm | every rod and ball closed within 0.000001 mm; the swashplate's angles match the exact formula within 1e-10 rad |
| At most 1 ms a frame, swashplate | 0.3 – 0.4 ms (12 joints, 6 of them worked out) |
| Same result from the same input | bit for bit, whichever frame is asked first |
| Never jumps | it walks in steps that rule out a jump; `jump(500)` gives what playing gives, or says it must be walked |
| Cannot be reached | names the rod and the millimetres: "'Pitch link 1' is 50.0 mm too long to get there: it stops at 76 % of the way" (takes 20 – 45 ms) |
| Exact formulas | four-bar, slider-crank, swashplate, platform on six cylinders both ways, delta robot |

**Independent tester** (a subagent that did not write the code; 31 tests in `tests/test_loops_break.py`): 1,500 random mechanisms
against a fine walk, 12,000 big steps against small ones, 5,000 films, sizes from 0.03 mm to 3 km. It found six faults that my own 33 tests
had missed, all fixed: a big step could go right over a dead point into the other way of assembling (the serious one); a jump
in a film that moves no rod stopped with an error; missing millimetres too high with two or more rods; very slow or endless
for a ship that sails far or a senseless number; a saved place of a changed machine was taken; a tiny loop beside a far one
was refused for nothing.

**Good to know:** it stops 1.1° before a dead point and says so, so a crank driven by its piston does not go round (drive the
crank). A refusal speaks of the way the machine is assembled now. 5000 steps (139 turns) is the most in one go.

**GitHub:** two runs, both green: one lane run while building, one full run (51312369483, 21 min).

**Model · effort:** Opus · High – right: the step rule needed it, and so did the tester.

**Open:** nothing for d. 0857f still waits for 0857a.

---

# 0857e – Platform on cylinders, still at sea (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** the session's
**Area:** new `core/platform.py`, new `blender/platforms.py`, `ui_setup.py` (one entry in `SETUPS` and `CHECKS`), `props.py` (`FRPlatform`), `fields.json`, a test model from the study's bench, tests, tour, PC check, guide. **Not:** `cylinders.py` (use it), the loop solver in the app (0857f)

Study 0808 sections 4, 5 and 7; 0857a's calls are at the end of its report.
1. **Set-up window > "Platform on cylinders":** click the base, click the platform, OK. The three or six cylinders are found with their balls (`ball_pick.rod_ends`); what is not certain is asked.
2. **Sliders for where the platform should be:** height, tilt two ways; a gangway also shift and turn. The cylinders follow. They are ordinary joints, so poses, steps, lead motions and Build work as they are.
3. **"Keep still at sea":** the platform stays level and in its place while the ship moves (study: the gangway's tip moved 0.002 mm). A setting for how good that is (100 % … 80 %); a real one lags a little.
4. **The stroke over the whole film:** "'Leg 5' runs out of stroke at 1.4 s: needs 1,144 mm, has 900 mm", at Build and in Review. The slider stops at the last good place.
5. Model update, copy, Use this set-up on…, queue, 3D page (its limits with two joints are in 0857a's report: say them here too).
6. The motion checks must not move one leg alone and cry clash.

**Done when:** three and six legs, on a ship in a rough sea: ball ends within 0.01 mm · invented model only, nothing like a customer's · one green `[full run]`, `changes/0857e.md`, report, queued.

## Report 0857e (24 Dec 2026)

**What it does.** 4 Motion > **Platforms on cylinders** and the Set-up window's four pages: click the base, click the platform; the cylinders between them are found from their shapes (balls at both ends, barrel / rod / stage, loose fittings), and the platform gets sliders: height and two tilts on three cylinders, also shift and turn on six. The cylinders are ordinary cylinders with ball ends, the sliders ordinary joints stacked on the base, so poses, steps, lead motions, Build and the queue needed nothing new and nothing runs while playing.
- A slider **stops** at the last place all cylinders reach; two fixed rows under the sliders name the one nearest to its end.
- **Keep still at sea** + **How well** (100 % … 50 %, the slider shows 80 – 100 %).
- **After Build** every frame is looked at: "'LEG.5' runs out of stroke at 1.4 s: needs 1,144 mm, has 900 mm"; the same words in Review. The film is built all the same.
- **Not certain = no tick, with the reason** (a ball in a plain hole, a socket on another moving part, a cylinder on pins there already).
- **Review** moves all cylinders together, as far as their strokes let them. On the test model it reported no leg through its own barrel; what it still says is real (the plate meets a rod at about 30° tilt).

**Measured** (web machine, 4 cores; test model `test_platforms_a.step`: a gangway on six, a table on three, on a boat, invented):

| What | Result |
| --- | --- |
| Balls beside their sockets, 12 random poses, both platforms · in the rough sea | under 0.01 mm (the test's limit) · 0.0023 mm |
| Kept still, 100 %: the ship moves 1,035 mm in the film | the platform 0.001 mm |
| How well 80 % | 20 % of the ship's rise is left (test: within 15 % of that) |
| The tour's film | 0 clashes, every cylinder within its stroke |
| Find and set up both platforms (PC check) | 3.0 s |

**Tested:** 7 tests of the sums, 20 in Blender (three and six cylinders, upside down, a cylinder of the user's kept, stroke typed later, model update with balls 40 mm further out, copy, only the platform copied, Use this set-up on… three turned units, removal, reopened and built again as the queue does, 3D page export, refusals in words), a real-app test with real clicks (10 checks), PC-check line `motion.platform`, tour set `platforms`.

**Found while building:** a click in the main window selects the whole sub-assembly, so "Use clicked" refused (only the real app showed it): it now takes the part under the last click. The first stroke readings were too long because the barrel was told from the rod by its ball: now by the tube beside the ball. The example tilted its table so far that a rod touched the plate by 3 mm: it tilts less.

**Limits** (all in the guide): three cylinders do not hold the platform sideways, the app only says so · it is a picture, not a calculation of a real system (no forces, speeds or control) · on the 3D page's sliders a cylinder moved by two sliders at once can be up to about 2 cm beside its ball (0857a), its film is exact; there a platform kept still stands perfectly still.

**No independent tester** (the brief asks for none). **Model · effort:** Opus · Medium was right.
**Open:** nothing measured on the owner's PC yet.
**GitHub:** two full runs. 51656861705: two red pieces – on Windows the status line said "0 mm past the end" at the exact stop (rounding, a real fault, fixed with a test), and `ui_test_loops.py` (0857f) drags a value at a fixed spot in 4 Motion, which the new panel's title row moved down 37 px (spot corrected: the next new panel above it moves it again). Second: 51663514755, with both fixes, green after one piece was run again (`test_maker_workshop_visible`, a clock check of the workshop maker: 2.11 s against 2.0 s; green in the first run and on the web machine, not this task).

---

# 0857f – Loops in the app (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** `claude/practical-curie-azigr6`
**Area:** new `blender/loops.py`, new `ops_loops.py`; hooks of a few lines in `animation.py` (Build), `states.py` (poses), `lead_motions.py` (`refresh_all`), `reimport.py`, `review_motions.py`; `props.py` (`FRLoop`), `fields.json`, tests, tour, PC check, guide. **Not:** `core/loops.py` beyond a fault found, `joints.py` (0857b)

`tasks/0857/LOOPS-API.md` and study 0808 section 4. Parts that hold each other in a ring move as one: scissor with links, steering, a delta robot; the swashplate gets its own set-up in 0857g.
1. **What the user does:** joints as always; rods with ball ends (0857a) and pins closed by a click on two parts ("These two stay together here"). The app says which joints it will work out and which stay his; a set that is loose or too tight is said in the solver's own words.
2. **Live:** the slider of a given joint moves the ring; at most 3 ms of its own beside the stress model. Out of reach: back to the last good place, with the sentence.
3. **Build:** given joints' curves → `film` → keys on the worked-out joints. Between two frames at most 0.2 mm open; a fast ring gets keys at half frames, by itself.
4. **Poses and saved scenes** leave worked-out joints out. A lead motion moves the ring with its slider; Review and the clash check move it too (no false alarms: the study's "Pitch link 2 goes 8 mm into Blade 2").
5. **3D page:** the film exact; what its sliders cannot do is said before Export.
6. Undo, copy, Use this set-up on…, model update (a ball that moved is said in mm), Save As, the queue.
7. A project without a loop: no cost, nothing changes.

**An independent tester** (a subagent that did not write it) builds five mechanisms the brief does not name and edits them at random.
**Done when:** the study's swashplate and a scissor with links run through all of the above on test models · one green `[full run]`, `changes/0857f.md`, report with what 0857g needs, queued.

## Design 0857f (as built)
`core/loop_choice.py` (no Blender: which ties are one ring, which joints are worked out, the keys of a film) · `blender/loops.py` (ties and marks in the project, live, Build, copy, model update) · `ops_loops.py`, `ui_loops.py` (4 Motion > Closed rings) · `loops_examples.py` (the two test models set up) · hooks of a few lines where joints are set or keyed. Calls and stored fields: **`tasks/0857/LOOPS-APP.md`**.

## Report 0857f (23 Dec 2026)
**What there is now:** 4 Motion > **Closed rings**. The user makes joints as always, adds rods with ball ends, and closes the ring with a click on two parts (ball, pin or slot). The app works out the joints that have to follow and says which stay the user's; "Whose?" swaps them. The ring then follows a slider, a lead motion, a pose, Build, the queue, Review and the clash check, and goes along with a copy, Use this set-up on… and a model update. What does not fit is said with the part's name and the millimetres. The scissor lift with a push rod and the swashplate run through all of it (tests, tour stop "Closed rings", PC-check line, a guide section with a picture).

**Measured** (web machine, 4 cores, no graphics card):

| Asked | Result |
| --- | --- |
| Live ≤ 3 ms of its own | 0.36 ms a step beside 5,000 more objects (not measured on the 11,000-part stress model itself) |
| Closed by hand | within 0.0004 mm on seven machines |
| ≤ 0.2 mm between two frames | 0.195 mm at most at ordinary speeds, 0.144 mm at 900 rpm (keys between the frames come by themselves); at 6,000 rpm it opens 8.2 mm between two frames and Build says so |
| 3D page: the film exact | within 0.10 mm of the app's film (the page leaves out keys that change less than 0.1 mm); its sliders do not move a ring, said before Export |
| No false clashes | 0 rows on the swashplate with a turning rotor and on the tour's animation |
| A project without a ring | one look at an empty list |

**Independent tester** (a subagent that did not write the code): seven machines the brief does not name, 1,150 random edits without an error, undo / redo in the real Blender. It found **nine faults**, all fixed; its 37 tests stay (`tests/test_loops_independent.py`, + 2 of mine):
1. A film started as drawn, not the way round the ring stood: now it starts where it stands.
2. A pose did not bring a ring back the same way round. **This differs from the brief's item 4:** poses do store the worked-out joints' values, only to know which of the two ways round; they never drive those joints. Build says when a Go to pose step would need the other way round.
3. Limits set after a Build cut the ring's keys without a word: said now.
4. A joint that drives a ring could follow that ring itself (also by way of a second ring): refused in words.
5. A ring did not close again after the tie that was too much was removed.
6. + 7. A refused click took the built animation off and wiped the message: a refusal now changes nothing.
8. Limits that leave out the drawn place switched the ring off: it closes, and says that it does not keep to those limits.
9. The wrong joint was named as the follower.

Found on the way: the Remove window did not count what a ring loses (it does now); a fast rotor gave false clash rows (the check now looks at the ring's own keys between frames too).

**GitHub:** two full runs, one meant. The first push was to be a lane run, but it changed shared files (`reimport.py`, `animation.py`) and so ran full (51438960820: 4 red pieces – Find in, the colour list, a Review test, the length of the Client view's list; all fixed). Then the one `[full run]`: 51444806506, green at the first try, nothing re-run (165 jobs, ~50 min: GitHub was short of runners, most of it waiting).

**Sent back by the train, merged again (24 Dec 2026):** `main` had 0857b by then. Both sides kept. What the two needed from each other:
- A ring's joint may now follow two joints or a curve, or stop at its limits: live, out of reach (its leaders go back together), in films and for a circle by the second leader. Tested on the five-bar and the carried machine (3 new tests).
- A film's check between two keys looked only halfway; a cam's corner lies anywhere, and a cam at 120 rpm opened 0.30 mm without a word. It now looks at three places and stays under 0.2 mm.
- **Limits from the shapes** (0852j) looks at one joint's own parts, so it is off for a joint that moves a ring and says why.
Full runs: 51621465202 (166 jobs green, one red: the real-app test "locations" after "liftingmake" in one piece – red on train 0.2.663 too, not this
task; 0873a's five lines taken over word for word) and 51627850918, green. The notes on the new modules are in `tasks/layout/0857f.md`.

**Model · effort:** Opus · High was right: the independent tester's nine faults were all about which way round a ring stands, limits and circles.

**What 0857g needs** (`tasks/0857/LOOPS-APP.md` has the calls):
- `loops_examples.py` sets up the study's swashplate by calls: the joints, `loops.add` for each ball, `loops.keep` for whose joint it is. A one-click swashplate = finding the parts, then those same calls.
- Collective and cyclic as two or three sliders are lead motions on the given joints; nothing new is needed for them.
- Blades that follow the plate through the pitch links are worked out already, at 0.3 – 0.4 ms a frame.

**Open:** the 3D page's sliders cannot move a ring (0857g or a task of its own) · speed on the owner's PC not measured.

---

# 0857c – Ready joints in one click (brief 24 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** the session's
**Area:** new `blender/joint_sets.py`, `ops_joint_sets.py`; the Add button and one row kind of the list in `ui_motion.py`; `props.py` (`FRJoint.set_id`, `.set_kind`), `fields.json`, tests, a test model from the study's bench, tour, PC check, guide

Study 0808 sections 1, 2 and 9 (J3). Each of these is several ordinary joints that belong together:

| Kind | Clicks | Made of |
| --- | --- | --- |
| Ball | the ball or its socket (0857a finds the middle) | three turns |
| Universal | two shafts and the cross | two turns, the uneven follow by 0857b's curve |
| Screw | the spindle, the nut, pitch and hand | a turn and a slide that follows it |
| Cylindrical | the shaft | a turn and a slide |
| Flat | the face it lies on | two slides and a turn |
| Pin in a slot | the pin, the slot | a slide and a turn, ends from the slot's length |

1. **Add joint > More kinds:** a picture and one line per kind; the picker of today with its highlight.
2. **One row in the list** with the sliders of that kind under it; folded open, the joints it is made of. Rename, limits, delete, copy, "moved by", Follows and poses work on the row as on one joint.
3. A ball turns freely in any direction without locking up at 90°: try it, say what it cannot.
4. Model update, Use this set-up on…, templates, the 3D page, the clash check and the review know a set; what one cannot do says so.
5. Find joints (0754) may propose a ball or a screw only when the shape proves it.

**An independent tester** compares each kind with the exact sum at 200 positions and takes a set apart in every way the panel offers.
**Done when:** all six on the test model with clicks · numbers per kind (largest error) · `[full run]`, report, queued.

## Report 0857c (26 Dec 2026)

**What there is now:** 4 Motion > Joints > **More kinds…** – six ready joints with a picture and one line each: **Ball,
Universal, Screw, Cylindrical, Flat, Pin in a slot**. One to three clicks; the picker says what to click next and why a click
does not fit. Each is **one row** in the list with its sliders under it, "The joints it is made of" folds open, **Take apart** makes
ordinary joints of it (nothing moves). A ball has **Turn by hand** (mouse, any way). Guide "Ready joints", tour set "Six ready
joints" (0 clashes), PC-check line `joints.ready`, function entry, real-app test `readyjoints` (28 checks, every kind by
simulated clicks), new invented test model `test_ready_joints.step`.

**Measured** (4-core web machine, no graphics card; 200 positions per kind against the exact sum):

| Kind | Clicks | Largest error (author) | Largest error (tester's own sums, at its CAD place) |
| --- | --- | --- | --- |
| Ball | 1 | 0.0002 mm | 0.0010 mm |
| Universal | 3 | 0.0017° | 0.0008° at 5°, 0.0069° at 45°, 0.0064° at 58° |
| Screw | 2 | 0.001 mm | 0.0007 mm (3 sizes, both hands, all 3 "moves") |
| Cylindrical | 1 | 0.0004 mm | 0.0009 mm |
| Flat | 1 | 0.0008 mm | 0.0010 mm |
| Pin in a slot | 2 | 0.0007 mm | 0.0006 mm |

With the model 100 m from the middle and turned: 0.02 – 0.06 mm, Blender's own rounding there. The joint panel draws in 1.3 ms with
15 joints, 5 ms with 135.

**What a ball cannot do:** at tilt 2 = ±90° the sliders tilt 1 and turn do the same thing (three turns always have such a place);
**Turn by hand** goes straight through it. An animation between two far-apart poses may swing beside the shortest way.
**Others:** a universal joint keeps the bend its shafts are drawn at, and 60° or more is refused; a curved slot is refused in words.

**Known by:** copy, Use this set-up on…, model update, save and reopen, poses, steps, lead motions, Build, 3D page, clash check,
Review and the helper's proposals. Axis, type and order of one joint inside a set are refused in words (Take apart first).
**Not tried by itself:** templates (a set's data travels with its joints as every joint setting does).

**Find joints…** proposes a **ball** when the moving body has exactly one sure ball in another part's socket (it proposed a wrong
slide there before). It does **not** propose a screw: threads are drawn plain, so the shape proves nothing.

**The independent tester** (a subagent that did not write the code; `tests/test_joint_sets_independent.py`, 81 checks). The sums
held; taking sets apart gave these faults, all mended:
1. Removing a ready joint with another joint under or above it lost the part or made it jump (`joints.remove_many`; ordinary
   stacks removed together had it too).
2. The Joints panel failed for a screw whose spindle had a joint already.
3. "By a ratio", Real speed and Find the limits could work on a hidden joint of the set; the first wiped a universal joint's curve.
4. A screw's "Moves" dropped what it sits on; a refused change left half a screw. Now it stays, or says what no longer rides along.
5. The helper's proposals could flip a joint the set works out.
6. The list's search did not find a ready joint by the name of one of its joints.
The real-app test found two more: a quick second click counted as a double click and was ignored; a click on a pin's head, wider
than its slot, was refused.

**Open**
- After a model update that turns a shaft, a universal joint keeps its old axis without a word – as an ordinary joint does.
- Find joints… still reads an unmade universal joint as a four-bar mechanism.
- Only on the owner's PC: Turn by hand with a real mouse, the pictures of More kinds… on his screen.

**Model · effort:** Opus · High in this session (the brief said Medium); right, for the geometry and the tester's findings.
**Subagents:** one (the tester). **Runs:** two full runs. The first was red by my fault in three places (a new button marked for the
locked customer view, two list items read after the list had changed, the guide page without a section title); a fourth piece hung while
fetching the code. The second was green after its two red pieces ran again: `test_render_server.py::test_both_cards_share_the_film…` (code
this task does not touch; passes on the web machine) and a piece stopped at 15 minutes (planned 7, reason not looked into).

---

# 0857g – Swashplate (brief 26 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium (every sum is there: 0857d, f) · **Status:** done · **Branch:** `claude/inspiring-meitner-i1z19w`
**Area:** new `blender/swashplate.py`, `ops_swashplate.py`, `ui_swashplate.py`; additive in the Set-up window (`ui_setup.py`, as 0857e's platform did); tests, tour, PC check, guide. **Not:** `core/loops.py`, `ui_motion.py` (0857c runs in it)

Read `tasks/0857/LOOPS-APP.md` ("For 0857g"), study 0808 section 7, and `blender/platforms.py` + `ops_platforms.py` (0857e): the same way of asking and answering. The test model is there: `tests/data/test_swashplate.step`; `loops_examples.set_up_test_swashplate` does by calls what the user now gets by clicks (12 joints, 9 ties).

1. **Set-up window > Swashplate, about 12 clicks:** housing · mast · tilting ring · turning ring · one blade. The app finds the ball between the rings, the cylinders under the lower ring, the pitch links, the scissor links and the other blades ("find the same ones"). Each find is a row with a tick; **not certain = no tick, with the reason**, and it can be clicked by hand.
2. **Four sliders with plain names:** All blades (collective) · Tilt forward / back · Tilt left / right · Rotor. As lead motions or joints, whichever 0857f's report calls simpler; they work in poses, steps, the drag of a slider, Build.
3. Two to eight blades; three cylinders under the ring, or none (then the sliders move the ring directly). What it cannot do (a flapping blade that bends, two rotors on one mast) stands in the guide in one line each.
4. **Ends:** a slider stops at the last place every link and cylinder reaches, and one fixed row names what ran out.
5. Remove takes all of it away and nothing else; copy, model update and Use this set-up on… keep it or say what they cannot.
6. **The 3D page:** its sliders do not move a ring today; the film plays. Leave it so and say it in the guide.

**Done when:** the test model set up with real clicks moves within 0.01 mm of `test_swash_errors`' places at 200 random slider values, rotor turning · a second invented model with another number of blades · 0 clashes in the tour's film · one green `[full run]`, `changes/0857g.md`, report, queued.

## Report 0857g (26 Dec 2026)

**What it does.** 4 Motion > **Swashplates** and three pages of the Set-up window: click housing, mast, tilting ring, turning ring and one blade. The app finds the ball, the cylinders, the pitch links, the scissor links or the pin in its slot, and the other blades (each with its grip), and sets them up as ordinary joints, cylinders and closed rings (0857f). Four sliders: All blades · Tilt back / forward · Tilt left / right · Rotor. 15 clicks and buttons on the test model, from the bare STEP to moving.
- The sliders are **joints**, not lead motions (simpler with 0857f): poses, steps and Build needed nothing new, and nothing runs while playing.
- **Not certain = no tick, with the reason**; everything can be clicked by hand.
- A slider **stops** where the first link or cylinder ends; two fixed rows say which.
- **Remove** takes its own things only. **Copy** and **Use this set-up on…** give the copy its own sliders. A **model update** finds it again, and sets it up anew when its balls or hinges moved.

**Measured** (web machine, 4 cores):

| What | Result |
| --- | --- |
| Test model set up with real clicks in the real app, 200 random slider places, rotor turning | worst 0.0004 mm (limit 0.01) |
| Second model (tail rotor: mast lying, no cylinders, scissor links, hub and grips apart) with 2, 3, 5 and 8 blades | links and driving scissor under 0.01 mm |
| – its second scissor link, which only goes along | up to 0.009 mm |
| The tour's film, all 176 frames at Normal quality | 0 clashes (3.6 min, by hand) |
| Find and set up (PC check line) | 0.9 s |
| One move of a slider with its stop | 41 ms on average, 300 ms at most |

**Tested:** 6 tests of the sums, 23 in Blender, a real-app test with real clicks (12 checks), PC-check line `motion.swashplate`, tour set `swashplate`.

**Found while building**
- **Model update mixed up equal parts** that share one origin (links or blades drawn round the mast): their partners were chosen by the last bit of a number, even with an unchanged file. Fixed in `reimport.py`; it concerned every model with such parts, not only rotors.
- **The clash check and Review at Draft quality** report the ball in its ring (8 mm): both have flat sides there. At Normal it is clean. The guide says so, and the tour reads this one model at Normal (`tour_set(quality=)`).
- **The clash check of a whole rotor head is slow** (minutes for 7 s of film). The automatic test therefore checks three stretches of the tour's film; the whole film was checked by hand once.

**Limits** (in the guide): no blade that flaps or bends · one rotor per mast · the 3D page's sliders do not move the rings, its film is exact · a picture, not a calculation.

**No independent tester** (the brief asks for none). **Model · effort:** Opus · Medium was right.
**Open:** nothing measured on the owner's PC yet; not tried on a real helicopter model.
**GitHub:** two full runs. 51950725501: two red pieces – Review's test built the tour set at Draft, not at Normal as the tour does (the test now passes the set's own quality), and `test_library_keep::test_mine_has_the_two_folders`, which fails at random. Second: 51954735687, with the fix, green after one piece was run again: `test_render_server::test_both_cards_share_the_film_and_the_faster_does_more` fails at random (it reads a file the server clears away; also 1 of 3 on the web machine) – **for the lead: worth a small fix**.
**After the train sent it back (26 Dec, a conflict with 0858b's A-frame and 0895c):** `main` merged twice; the A-frame keeps its place in the list of set-ups, the swashplate comes after it (nothing released changes its number). Two more full runs: 51972326470 red only because the test tour now has 321 stops and `test_tour::test_every_stop_is_complete` allowed 320 (raised; `main` has its own, 340, since 0916b); 51976076941 with that number raised: no test failed, "test suite 79" stopped at its 15 minutes and was run again. It holds `tests/test_ship_frame.py` (0890a), 560 s there and 379 s on the web machine, with no time in tools/ci_times.json, so the job is packed too full – **for the lead: record its time**.
**After the second time back (26 Dec 19:22, `tests/test_tour.py`):** `main` merged once more on 27 Dec; lessons too now open a tour project at the set's own quality (`lesson.py`). Full run 52176476710: "test suite 18" hung in the checkout's `git fetch` until its 15 minutes, before any test; `test_map_to_pieces::test_a_square_kilometre_of_town_in_ten_seconds` 12.2 s against 10 (clock-based; passes on the web machine). Neither touches this task; both jobs run again. **For the lead:** that speed check wants writing steady (`tests/steady.py`).
**After the third time back (28 Dec 02:28, train red):** the red tests (`motion.exploded_views` in the real app, `test_ci_tools::test_full_plan_covers_everything_once_and_fits_the_target`) also failed on a train without this task; 0656a mended them on `main`. `main` merged, both pass with the swashplate on board (web machine); `ui_swashplate` now stands on a quieter line of `tools/colour_inventory.py`. Full run 52316745719: no test failed; "test suite 49" hung in the checkout's `git fetch` until its 15 minutes and was run again. **For the lead:** that hang cost this task a re-run twice in two runs – the checkout step wants a time limit and a retry (also in 0909's report).
