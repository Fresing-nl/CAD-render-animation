# 0840 – Things that float and can be hit (0840a – c)

**Started by:** owner, 22 Dec 2026 (0597 picks: group D; "roll 11")
**Private vessel:** no.

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Core: how it floats | done |
| **b** | In the app: this part floats | **now** |
| **c** | Hits, a passing ship's waves | after b; ships that sail also after 0839b |

**Goal:** a container, buoy, pallet or part lies in the water, rolls and drifts as a real one does, and a ship that touches it pushes it away.

**Read first:** 0597's report point 5 · `tasks/0597/floaters/README.md` (all of "Round 2") · `tasks/0597/check/FINDINGS.md`. The prototype `floaters2.py` with its 16 tests is the start.

**Rules:** worked out at Build and keyed, nothing in Python while playing · the same Build gives the same film · one green `[full run]`, `changes/<part>.md`, report, queued.

---

# 0840a – Core: how it floats

**Who:** worker · **Model:** Opus · effort High (solver) · **Status:** done (23 Dec) · **Branch:** the session's
**Area:** new `core/floaters.py`, tests, `tasks/0840/FLOAT-API.md`. No Blender file, no version

1. All bodies in one go; the water read as it is drawn (`sea.Drawn`), also in shallow water and with a current.
2. **The roll the owner picked:** a 20 ft container of 10 t stays within ±11° for 95 % of the time at Beaufort 4, two seeds, ± 1°.
3. **Mend the drift, the study's open fault:** without wind or current the container went 0.28 m/s (should be under about 0.15), the pallet too slowly. Find the cause against regular waves (Stokes drift; a wall-sided box); do not hide it with a brake. When it cannot be found, say so and cap it, named.
4. Weight, centre of gravity, a body that is too heavy sinks to the floor and lies there; one that is tied (a line's length) stays near its point.
5. No energy from nothing: a still sea ends still. A body with a not-a-number stops with its name.
6. Cost at most the study's 0.6 ms per body per frame.
7. A subagent that did not write it tries to break it.

## Report 0840a (22 Dec 2026)

**Result: containers, buoys, pallets and parts float, roll, drift, sink and hang on a line; the study's false drift is
mended, not braked away.** New: `core/floaters.py`, `tests/test_floaters.py`, `tasks/0840/FLOAT-API.md` (for 0840b / c).
No Blender file, no version, nothing the owner sees yet. All numbers: web machine, 4 cores.

| Point | Asked | Now | Study |
| --- | --- | --- | --- |
| Roll, 20 ft container with 10 t cargo, Beaufort 4, 95 % of the time | ±11° ± 1° | 11.3° / 10.5° (24 containers spread over the sea, seeds 107 / 7); 10.0° / 10.3° (one container, 20 min, measured before the tester's round) | – |
| Drift without wind or current | < 0.15 m/s | 0.10 m/s (North Sea type 0.12) | 0.28 |
| Pallet in a regular wave (the water itself: 0.029 m/s) | as the water | 0.024 – 0.032 | about half |
| Too heavy | lies on the floor | lies flat, to a mm, on level and sloping ground | 28 mm in it |
| Tied | stays near | line stretches 3 – 6 cm at most in still water, 2 m in the test's sea with 12 m/s wind | – |
| Still sea | ends still | moves less than 1e-6 m in 30 s when it lies still; thrown in, it calms | |
| Cost per body per frame | ≤ 0.6 ms | 100 bodies 0.38, 1000 bodies 0.37, 10 bodies 0.52; one alone 2.4 – 3.0 | 0.60; alone 1.9 |

**Why the container drifted too fast.** Not the waves: the study summed the pressure over 54 rectangles of the box's
skin and guessed how wet a rectangle at the waterline is. Its false push fell from 100 to 46 to 27 N with 3, 6 and 12
rectangles a side (3.96 s wave of 0.12 m), and to about 0 with all damping off. Now the wet part of a box is cut out
exactly, in closed form. What drift is left is real: the mean push equals the power the wave loses divided by its speed
(138 N against 148 N head-on at the container's own period).
**Why the pallet was too slow.** Half of the water's own drift (Stokes) is lost when depth is counted from the wavy
surface; that half is now added in closed form. The flat 60 s brake became friction per m² of wet skin.

**The independent tester** (a subagent that did not write it) found 6 clear faults and 8 smaller ones while all 44 of my
tests passed; mended, with a test each: numbers ran out of room metres deep under very short waves (Glassy, Harbour,
Fjord: a sinking block stopped the Build); the roll damping depended on which way the part's own axes point; `lying`
depended on the other bodies; small and thin things lay in the ground, on an edge; a line on a light float stretched
2.8 m; a hit before the first step made momentum from nothing; a passing ship's waves gave a false drift; a spinning
body gained energy in the air; and others. A second round on the
mended code: 13 of the 14 held, the last but for sharp steps; one new fault mended (long things crept 1 mm/s on the
ground).

**Left open**
- Side-on at its own roll period the mean push is 57 N where the lost power says 42 N (0.1 m wave): on the high side, far
  below a wall's 305 N. The drift stays well inside the 0.15 m/s.
- The container in a long regular wave drifts at 0.5 – 0.75 of the water's own speed (0.015 – 0.022 m/s).
- The roll holds for a box of this size and weight; `eddy` (3) was set on it and is a guess for other shapes.
- Ground is felt by the 8 corners only and is no wall: quay walls, ships and bodies against each other are 0840c.
- **Not this task's:** `core/sea.py` `Drawn.velocity` does not fade very short waves with depth in water that has a
  depth (Fjord 3 m down: 0.13 m/s where it should be about 0). Nothing in the app calls it today; `floaters` has its own.

- What leans on a sharp step in the ground rattles; slopes are fine (the note says so; walls are 0840c).
- Waves handed over for a passing ship drift the container ~0.007 m/s off the same wave in the sea.
- **For the lead, not this task's:** in the full run the job "Linux - test suite 65" took 14.0 of its 15 min (planned
  5.3; `test_lifting_make_app_at_c.py` 159 s and `test_lifting_make_app_kb_b.py` 153 s in it): it may go red by time.

**Runs:** 1, the full run 51202488008, green at the first go (22 min). **Model:** Opus · High – right for this: the drift took the time, each second-order piece had to be found
and checked by itself.

---

# 0840b – This part floats

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (23 Dec) (read `tasks/0840/FLOAT-API.md`) · **Branch:** the session's
**Area:** new `blender/floaters.py`, `ops_floaters.py`, `ui_floaters.py` (5 Scene & Render, beside Vessel motion), `props.py` (adds), functions, tour, PC check with a Heavy line (100 bodies), guide

1. Right-click a part, sub-assembly or prop > **Let it float**. The weight comes from its material and size, or he types it; the panel says how deep it will lie, or that it sinks.
2. The 3D view shows it lying in the water before any Build.
3. Build & play keys it, thinned (1 mm / 0.1°), and says what it costs in the project. Changing the sea says "build again", as the cables do.
4. It can start hanging in a crane and be let go in the film; from then on it floats.
5. A small ring of foam and a wet band, cheap, off for more than 20 bodies.
6. **Pictures and a 10 s clip for the owner's OK:** container, buoy, pallet, at Beaufort 2 and 5.

## Report 0840b (23 Dec 2026)

**Pictures and clip:** the owner's OK on 23 Dec (container, buoy, pallet at Beaufort 2 and 5; a crate let go from a davit).

**What there is now**
- Right-click a part, a sub-assembly or a prop > **Let it float**, or 5 Scene & Render > **Let it float** (list, how deep it lies
  or that it sinks, weight from its material or typed, Watertight, In the water / Let go later, Line, foam and wet band, what
  the film costs or "build again"). A right-click on a prop used to count as empty space; it now has its own menu.
- How: each thing gets an empty at its centre of gravity and one constraint ("FR float"). The thing's own place, joints and
  steps stay as they are; taking it out of the water puts it back exactly. Live it lies on the drawn waves; Build runs 0840a's
  `Sim` and keys the empty, thinned. Let go = the constraint comes on at that frame, with the speed it had.
- A live update writes places only; it never makes or takes out a datablock, so Ctrl+Z is safe (0810's rule).
- New: `core/float_body.py`, `blender/floaters.py`, `float_wet.py`, `float_example.py`, `ops_floaters.py`, `ui_floaters.py`,
  tour set "float" (2 stops), PC-check lines `scene.float` and Heavy `heavy.float`, the test model `test_float.step`, guide
  section "Let it float".
- Beside it: clicks and the hover look through the foam and the wet band; the sea is drawn again when a floating part leaves
  the model's outline (a foam sheet stood where it had been); the guide's contents lines are 1 px closer (chapter 5 no
  longer fitted one screen).

**Tested:** 12 + 13 pytest tests, the tour set (0 clashes), the real app (right-click on a part and a prop, a click through the
wet band, Build, Stop, delete, Ctrl+Z all the way back and redo, twice). A model update keeps a part floating; on a moving
ship a thing lets go of the deck.

**With the sailing vessels (0839b):** Build works a ship far from the camera out once more after the camera; a pallet let go from
her deck then jumped 0.5 m. `floaters.again` works it out again too (`test_let_go_off_a_ship_that_sails_far_from_the_camera`).

**With the parts library (0859a):** a library part fixed to a machine hangs on it by a constraint, not a parent; floating now
follows that link. Fixed to a floating machine it floats along; fixed to a ship's part and floated itself, its own place is the
one on a still ship (`test_a_library_part_fixed_to_a_machine`, fails without the fix).

**Measured** (web machine, 4 cores, no graphics card)
- Film of 10 s with container, buoy and pallet: worked out in 1.9 s, 41 kB (Beaufort 2) and 54 kB (Beaufort 5).
- 100 things: put in the water 0.9 s, one step of the time line 0.13 s before a Build and 0.07 s after it; a 10 s film 17 s, 23,828 keys,
  1.7 MB. The 17 s is 0840a's core.
- Drift: 0.6 m/s at Beaufort 2 (the North Sea type's own current), pallet 0.95 and container 0.77 m/s at Beaufort 5.

**Left open**
- Things go through each other and through a ship or quay: 0840c.
- The waves do not feel the thing; the buoy's line is not drawn.
- A library part fixed to a floating machine rides along, but its weight and volume are not counted in the machine's.
- **For the lead:** the tour test `ui_test_tour.py` (real app r1) makes all 83 tour projects first: 545 s of its 600 on GitHub
  (`main`'s own runs too: 9–11 min for the job). It was stopped twice with every check green; its box is now 13 min
  (`ci_real_app.LONG_MIN`), the most its 15-minute job allows. **It needs a task of its own: split it.**
- `test_gear_rating_0833a_app.py` has no recorded time and took a piece past 15 minutes once.

**Runs:** 8 full runs: 1 red (Find in, a stop's group, the guide's contents, a time-out elsewhere), 2 red (a stored list), 3 red
(the tour test's 10 minutes, again when run again), 4 green with its
longer box; then `main` merged (two test lists settled by hand) and run once more
(red: the tour's cap of 260 stops, raised on `main` meanwhile), then `main` with the sailing vessels (0839b) merged: green;
`main` had moved on again (two PC-check lines at one place): merged and run once more: green (51322460030).
The train sent it back (`vessel_motion.moved`, which 0859a had changed too): `main` merged, both kept, one more run: green (51430763749, 13 min).
**Model:** Opus · Medium – right.

---

# 0840c – Hits and a passing ship's waves

**Who:** worker · **Model:** Opus · effort High · **Status:** done (25 Dec) · **Branch:** the session's
**Area:** new `core/floater_hits.py`, `blender/floaters.py`

Ship against body, body against body, against a pile or quay wall. Momentum is kept; nothing sinks into a hull (at most 2 cm); a body squeezed between ship and quay does not fly off. The passing ship's own waves rock it (the study: a tug 25 m off at 10 knots, 7.5°). A clip for the owner's OK.


## Report 0840c (25 Dec 2026)

**Clip:** sent to the owner in the session (a workboat pushes two containers aside, a third rocks in her waves). Queued on his
instruction, given twice, without his word on the clip yet: what he wants changed is a follow-up.

**What there is now**
- At Build, what floats bumps into ships, a quay, piles, still parts and the other floating things. A thing let go over a deck or
  a quay lies on it; on a ship that sails it goes along with her.
- The waves of a vessel that sails past rock what lies beside her way.
- Two ticks at the foot of 5 Scene & Render > Let it float, both on: **Bumps into things**, **Rocked by passing ships**.
- After the Build a line says when things lay in each other at the start (they pass through until clear), or that there was no
  room between ship and quay, and how much was missing.
- How: `tasks/layout/0840c.md`, `tasks/0840/FLOAT-API.md` ("Hits"). Bodies are the hull of their points; ships, quays and piles are
  their own shape, cut into outlines. All of it is worked out at Build and keyed; nothing runs while playing.

**Measured** (web machine, 4 cores)
- Nothing lies more than 5 mm in anything in the example (boat at 9 knots, 14 s: pushes 28 and 17 m), nor in 43 random hits up to
  8 m/s. Containers, plates and poles at 5 m/s: 1.1 cm at most.
- Momentum between bodies is kept to rounding. The same Build gives the same film.
- Squeezed with too little room, a body never gets faster than the ship and lies still afterwards; it may be pressed under or
  ride up the quay's edge. Where there is no room at all, things do lie in each other, and the app says how much is missing.
- The example's Build: 21 – 26 s, 51 kB in the project.
- A loaded container 25 m off a 32 m tug at 10 knots rolls **3.7°**, not the study's 7.5° (15 m: 4.1°, 40 m: 1.8°). The 7.5° came from a
  wave length that 0838b corrected later: the study's own solver gives 7.5° with the old one and 3.3° with today's.

**Independent test** (one subagent that did not write the code; the brief: new solver): 10 findings, the worst: two equal containers
exactly in line went 2.44 m into each other. Mended: that one, fast hits (5 cm deep), balls (5 cm), round rubbing strips not seen,
her waves jolting when she turns back, wrong numbers in the "no room" line, a mesh drawn twice, small ones. Each has a test.

**Left open**
- **Over 2 cm still:** a 14 – 20 m pole or a box of a few kg hit at 20 knots, up to 4.4 cm; a 5 cm cube 2.4 cm at 10 knots and
  6.6 cm at 20.
- An open plate of 1 cm lets a body through that is thrown at it at 6 m/s or more; a closed hull holds.
- A ship is not pushed back or slowed by what she hits.
- Parts that tilt more than ~20°, hoses, cables and tracks are no obstacles.
- A body with a hollow (a basket, a boat's hold) counts as closed.
- Many parts at the waterline make the Build slower: 150 loose cylinders took 7.5 s to read once.

**Tested:** 27 + 4 new tests, the neighbouring float, wake and vessel tests, tour set "float_hits" (0 clashes), PC-check line
`scene.float_hits`. Not tried: a graphics card, several sailing ships at once, a click through the ticks in the real app.

**Runs:** 2 full runs. 1 red (51694725346): the new tour stop's title was too long, and it said "no thrusters" for a vessel that lies
still – a false line for users too, mended in `vessel_work.py`; also the lessons' real-app test
(`ui_test_lesson_independent.py`, "side panel closed"), which this task does not touch and which passed in the next run. 2 green
(51698318727, 20 min).
**Model:** Opus · High – right: a new solver, and the independent test found faults the author's tests had not.
