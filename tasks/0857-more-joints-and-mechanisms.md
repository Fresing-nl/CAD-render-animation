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

**Who:** worker · **Model:** Opus · effort High · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/ball_ends.py`; `blender/cylinders.py`, `ops_cylinders.py`, the Cylinders box in `ui_motion.py`; `props.py` (`FRCylinder.ends`, `.one_part`), tests, a test model from the study's bench

1. A cylinder whose ends are **balls** instead of pins points any way. Today's are up to 2.9° off under a platform that tilts two ways. Aim: both balls within 0.001 mm on every frame.
2. A **rod of one part** between two balls: tie rods, stabilisers, steering rods.
3. **The ball under the click** is found from the round faces; an eye, a pin or a hole is offered as a pin as today. Not certain: it asks.
4. The rod does not spin about its own line; the barrel keeps its way up. Say the rule.
5. Too long or too short is said, with the part's name and by how many millimetres.
6. Telescopic stages, drive mode, lead motions, copy, Use this set-up on…, model update, clash check, 3D page and queue: each works or says why not.
7. An older cylinder stays as it is, bit for bit.

**An independent tester** tries to break it: ends on one line, ends that meet, a platform turned upside down, ship motion on.

---

# 0857b – Follow by a curve, two leaders, stops

**Who:** worker · **Model:** Opus · effort High · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/follow_curve.py`; `blender/joints.py`, the coupling box in `ui_motion.py`, `props.py` (`FRJoint.curve`, `.curve_repeat`, `.follows2`, `.ratio2`, `.hold_at_limits`), tests

1. **Follow by a curve:** ready shapes (cam with a dwell, Geneva step, valve lift, sine) and own points (value of the leader, value of the follower). Smooth between points without overshoot. **Repeats each turn** when ticked: today two turns read −1.4 mm instead of 0.
2. **Two leaders:** the sum of two ratios (planetary gear, differential).
3. **Stops at its limit** while the leader goes on; today a follower with a limit of 30° goes on to 80°. Off for older projects.
4. Works with motors, steps, lead motions, poses, cylinders, the 3D page and with scripts switched off (CLAUDE.md section 8: plain drivers, 0 for small results).
5. A circle of leaders is refused in words.
6. Measured: 200 such followers on the stress model, one step of a drag.

**An independent tester** compares 1,000 random curves with plain sums, forwards, backwards and over ten turns.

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
