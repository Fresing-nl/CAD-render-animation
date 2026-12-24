# 0839 – Vessels that sail through the scene (0839a – e)

**Started by:** owner, 22 Dec 2026 (0597 picks: group B; "moves both", "far drawn", "kinds all")
**Private vessel:** no. The app's own ships, `test_thrusters`, invented boats.

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Core: the line she sails, and how she moves on the waves she meets | **now** |
| **b** | In the scene: several vessels, each on its line | after a |
| **c** | Nine kinds of vessel | after a; beside b |
| **d** | Foam and wake for each; waves drawn out to the farthest | after b and 0838b |
| **e** | The panel, the line in the view, tour, guide | after b, c, d |

## Goal

Draw a line on the water, say how fast, press Build & play: the ship sails it, heels and pitches on the waves she meets, and leaves her wake. Two or three ships at once. "Ahead" stays as the quick way with a ship that stands in the picture.

## Read first

0597's report points 2, 4 and 8 · `tasks/0597/travel/README.md`, `travel.py`, `track.py`, `far_vessel.py` · `tasks/0597/check/FINDINGS.md` (T's edge cases = tests here) · `tasks/0598/DRIVE-API.md`, section "The curve" (settled) · `core/vessel_motion.py` as it is since 0403.

## Rules for every part

1. A project with "Ahead" or a still vessel looks and moves exactly as before.
2. Everything is keyed at Build; no Python while playing. What is stored: the vessels, their lines and choices. Keys and maps are derived.
3. Everything on board comes along: parts, joints, cranes, hoses, cables, people, cameras that ride. A cable into the sea, a crane hook on a quay or a hose to a fixed thing **cannot** follow a sailing ship: say which, before Build.
4. One green `[full run]`, `changes/<part>.md`, report, queued.

---

# 0839a – Core: the line and the motion

**Who:** worker · **Model:** Opus · effort High (new motion) · **Status:** done (22 Dec, no version) · **Branch:** the session's
**Area:** new `core/drive_curve.py`, new `core/vessel_track.py`, additions to `core/vessel_motion.py`, tests, `tasks/0839/TRACK-API.md`. No Blender file, no version
**Not:** recording and driving (0843) · the wake's map (0838a: it takes the track as plain arrays `t, x, y, psi, u, v`)

1. **The curve** exactly as DRIVE-API settles it: C2 spline through the points, doubled points dropped, not-a-number refused in words. Cars use this file later (0598's V0): nothing about ships in it.
2. **The track:** points, speed at points, stops with a waiting time, start and end from standstill or already sailing, astern pieces. She turns about her pivot (3/8 of the length from the bow) and drifts a little in a turn; the turn is never tighter than her kind allows, and a line that asks more says where.
3. **A current:** speed over the ground as asked, heading turned into the current; both speeds are in the track.
4. **Motion:** heave, roll, pitch from the waves she meets, on 0403's hull numbers. Standing still = today's motion; straight = the closed form with the encounter period within 0.1 %.
5. The study's edge cases as tests: no waves, one frame, uneven times, a film that starts inside a turn (up to 2° off in the study: start the sum earlier).
6. **Far away:** on only the waves that are drawn there (0597, choice 4).
7. `TRACK-API.md` early on `main` (`[skip ci]`).
8. A subagent that did not write it tries to break it.

### Report (22 Dec 2026)

**What is there** (no Blender, nothing to see in the app yet): `core/drive_curve.py` (the curve, for cars too),
`core/vessel_track.py` (points + ship + current → where she is at any moment, with plain sentences where she cannot follow),
`ride` / `ride_trip` in `core/vessel_motion.py` (heave, roll, pitch along the track). Hand-over: `tasks/0839/TRACK-API.md`.
Nothing in the app calls the new code yet. `spec_motion` hands its search for the roll damping to a shared function; its
numbers are the same (test).

**Measured** (4-core web machine, invented ships):
- Lying still = today's motion to 1e-9 (an ocean type, Calm, Rough). Straight on = the closed form within 0.5 %; the time
  between waves within 0.1 % (5 speeds and headings).
- A film that starts inside a turn: within 0.01° of roll of the whole trip; the way before it (40 roll periods) is worked out.
- The turn stays within what she can do without a current. In a current it is over the limit for a moment: up to 16 % seen
  in random lines; more (2 x seen) when the current carries her along at over half her speed, which a note says.
- A line of 40 points 0.05 s, a minute of film 0.2 s, ten minutes 0.5 s. A zigzag of 200 tight corners 1.6 s, 2.4 s in a
  current (over the 2 s I aimed at; 5 km hand-drawn with a 4 m boat went from 18.6 s to 0.4 s).

**The independent test** (one subagent that did not write the code; it wrote its own sums): the motion held (roll within
0.002° of its own integration); the track had four serious faults, all fixed with a test each: she stopped up to 900 m short
of the last point after a tight corner; a line back over itself spun her round on the spot; two 0-second stops side by side
made a trip of years; in a strong current a corner a hair too tight sent her a kilometre off. Also fixed: "just makes it"
where she did not, speeds not reached at the ends not said, a shaking turn rate in a current, bad input without a sentence,
slow wild lines, pictures far apart. The tester did not look again after the fixes; my tests and random lines did.

**Left open / to know**
- She may be far beside a corner she cannot make (up to about two turning radii, more when corners follow each other), and
  she ends beside the last point when there is too little room after a turn. Both are said; 0839e draws them red.
- The same minute at a quay differs by up to 5 % of the motion between a film in which she never sails and one in which she
  does: today's motion leaves the smallest waves out.
- Over Froude number 0.6 (a RIB at speed) the motion is a guess (`planing` says so).
- On Calm / Rough / From the wind the swell's direction hangs on the bow: 0839b gives it one value for the whole trip.
- Not checked in Blender: that is 0839b.

**Runs:** one lane run (51190083916) and one full run (51195346497, 33 min, 175 jobs), both green the first time. **Model and effort:** Opus · High – right for this one: the line she sails when she cannot follow took several designs.

---

# 0839b – Several vessels in the scene

**Who:** worker · **Model:** Opus · effort High (saved projects) · **Status:** done (23 Dec 2026) · **Branch:** the session's
**Area:** `blender/vessel_motion.py`, `ops_vessel_motion.py`, `props.py` (adds), `fields.json`, `reimport.py` (additive)

1. A list of vessels: which models belong to each, its line, its kind. The project's own machine can be one of them; the rest stands still (quay, turbine) or belongs to the nearest ship when he says so.
2. A keyed rig per vessel, thinned to 1 mm / 0.01°; Still and Level parts work per vessel.
3. Things on deck that were placed by hand, props and riding cameras go along. A camera can also watch her pass.
4. Clash check, web export, model update, copy a model, undo, Save As: each works or says why not.
5. Times: 1 and 3 vessels, 11,000 and 25,000 parts: Build and frame change (the study: 3 vessels added no more than the scatter).
6. A subagent tries to break it: undo in the middle, a deleted model, two ships on one line.

### Report (23 Dec 2026)

**What is there** (no panel yet: 0839e): a list of vessels per scene (`blender/vessel_sail.py`), each with its models, size read
from its waterline, line, speed. Build keys one rig per vessel; everything on board hangs on it as before. Hand-over:
`tasks/0839/SCENE-API.md`. Three buttons exist without a place in a panel (`ship_add`, `ship_remove`, `ship_goes_with`).

1. **The list:** the scene's own vessel (the Vessel deck, or what moved before) can be one of them. What was not given to a vessel goes
   along when it stands on one; else it stands still, or goes with the nearest when that is chosen. An empty list = as before (test).
2. **Rigs:** x, y, height, roll, pitch, turn, thinned to 1 mm / 0.01°. Still and Level parts sail and turn with their own vessel.
3. **Along:** parts, joints, props, lights given to her, hoses, cranes with a load on the hook, a riding camera; a standing camera watches
   her pass. A riding camera and a swinging load are worked out again when the vessel is far from the camera and rides on fewer waves.
4. **The rest of the app:** clash check, copy, model update, Save As, undo / redo (in the real Blender): work. **3D page:** the vessels
   stand still there and no Film goes along – the export says so (0844b). **Said by name before Build:** a cable to the seabed, a
   hose, cable or cylinder to something ashore, a load set down ashore, a lift by two cranes of which one stays, two vessels that
   run into each other, "Ahead" of Vessel at work together with a line, a turn too tight.

**Measured** (4-core web machine, no graphics card, other work running beside it: ± 20 %; the invented test models + two barges):

| | Build | per frame |
| --- | --- | --- |
| 11,600 objects: today's vessel · with one joint step | 0.2 s · 1.2 – 3.1 s | 96 · 145 ms |
| 11,600 objects: 1 · 3 vessels sail | 3.4 · 3.0 s | 100 · 94 ms |
| 25,000 objects: today's vessel · with one joint step | 0.6 s · 2.3 – 4.8 s | 230 · 199 ms |
| 25,000 objects: 1 · 3 vessels sail | 7 · 7 – 11 s | 248 · 268 ms |

Three vessels cost no more per frame than the scatter. Of a 7.3 s Build with three, 4.7 s are Blender's own update, which every film with
keys pays; the vessels add ~2 s.

**The independent tester** (a subagent that did not write the code; `tests/test_vessel_sail_breakers.py`) wrote 16 checks: 14 failed, all
fixed. The worst: Ctrl+Z after dragging a crane with a Still part onto a vessel stopped Blender (rig empties made after the undo step; now
told to `live_made`). Then: a crane counted as "on deck" by the middle of its box, so with its boom over the side it stayed behind (now: what
it stands on, without what joints move); a light hanging on a part moved twice; a new strength after Build sailed the line that was not built;
a shorter scene end cut the way off; four changes after Build did not ask for Build; add + remove switched vessel motion off. What held:
12 changes undone and redone in a built film, 24 odd lines, deleted models, loads between two vessels.

**Tests.** Locally: own 55 (`test_vessel_sail*`), the tester's 16, undo in the real Blender, ~290 of the neighbours (vessel motion, lifts at sea,
cables at sea, swinging loads, undo, web page). GitHub: one `[full run]` (51290936372): 176 of 177 jobs green at once; the real-app test `tourui` went over its
600 s box twice (hub built in 545 s on an AMD EPYC 7763, 552 s on a Xeon 8573C; every check it reached passed) and that one job was run again.
Not this change as far as measured: 16 tour sets built side by side took 102.5 s with it and 102.8 s without; on GitHub the
slowdown is the same for every set, also those without a vessel.
**For the lead: `tourui` has no room left on `main`.** Other tasks' runs of 22–23 Dec on an EPYC 7763 built the hub in 497–533 s, rising, and ended at
567–598 s of the 600 (trains 0.2.647: 595, 0.2.648: 598); on an EPYC 9V45 it takes 276–326 s. The next tour sets make it red whatever the task: it
needs a split (as `tour.make_1 … 6`), not a re-run. The limit was not touched here.

**Model and effort.** Opus · High was right: the rigs, the order of the bake and undo needed it. One subagent (the tester), worth its cost: my own
39 checks were green while it found the crash.

**Left open**
- The foam round the hulls stays behind when two vessels sail (0839d). The 3D page: vessels lie still (0844b).
- A boat lying on another vessel's deck goes along only when it is no vessel of its own (said by name).
- The ocean type switched and switched back after Build: Build is asked for although the film is the same.
- `sync` with 3 vessels: 0.12 s at 11,600, 0.4 s at 25,000 objects, 0.3 s after a thing was moved (today's one vessel: 0.09 / 0.2 s).
- `test_web3d_film_blender::test_the_page_shows_blenders_camera` fails on this web machine, also on the code before this task (camera 0.07° off,
  1° before; 0.05° allowed).

---

# 0839c – Nine kinds of vessel

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (23 Dec) – merge train · **Branch:** `claude/amazing-hamilton-j09xjs`
**Area:** new `core/vessel_kinds.py`, one `Kind` line in `core/locations.py`, `core/units.py`, tests

1. RIB, crew transfer vessel, harbour tug, multicat, platform supply vessel, cable-layer, barge, jack-up, yacht: length, beam, draught, tonnes, speed, turning circle, stopping way, thrusters, roll time. **Only numbers**; the shapes are 0837c's.
2. **First mend the three faults** (0597, report point 8): roll stability stored directly, the barge's tonnes against her draught, the yacht's keel. Each kind: weight = water pushed away within 3 %.
3. Numbers from published ships of the class, with links; no name or maker in the app.
4. Read a hull's waterline by signed crossings of a ray (`tasks/0597/r1/`): right on the public ship within 2 cm.
5. Own kinds: save, reuse, share in a set-up (Locations). Units: kW, seconds of period, degrees a minute, ship lengths.
6. "From the model" fills what can be read and suggests the nearest kind; he confirms.

### Report (23 Dec 2026)

**What is there:** `core/vessel_kinds.py` (nine kinds; own kinds as `.frvessel` files; "from the model"), `core/hull_read.py` (a
hull read from its mesh), fixed units kW / s / °/min / ship lengths in `core/units.py`. The app shows only a new row **Vessels** in
Settings > Locations; the panel and its save button are 0839e's. Hand-over and all sources: `tasks/0839/KINDS-API.md`.

| Kind | Length x beam m | Draught m (+ below) | t | GM m → roll s | Usual / top kn | Circle / crash stop, lengths |
| --- | --- | --- | --- | --- | --- | --- |
| RIB | 9 x 3 | 0.5 (+ 0.35) | 3.3 | 0.6 → 2.8 | 28 / 38 | 8 / 4 |
| Crew transfer vessel | 26 x 10 | 1.4 | 106 | 11.5 → 3.0 | 22 / 26 | 5 / 4.5 |
| Harbour tug | 32 x 12.5 | 4.4 (+ 1.2) | 890 | 2.4 → 6.7 | 10 / 13.5 | 2 / 2 |
| Multicat | 27 x 12 | 2.4 (+ 0.6) | 545 | 3.5 → 6.0 | 8 / 10 | 2.5 / 2.5 |
| Platform supply vessel | 85 x 19 | 6.2 | 7,100 | 2.0 → 11.0 | 12 / 14 | 3.5 / 3.5 |
| Cable-layer | 130 x 28 | 7.0 | 19,000 | 3.5 → 12.3 | 10 / 13 | 3.5 / 4 |
| Barge under tow | 91 x 27.4 | 3.2 | 7,200 | 15 → 7.5 | 6 / 8 | – |
| Jack-up | 134 x 45 | 5.8 | 29,800 | 12 → 12.9 | 8 / 10 | 4 / 4 |
| Yacht | 12 x 4 | 0.62 (+ 1.38 keel) | 9.4 | 1.1 → 3.1 | 6 / 8 | 3 / 2.5 |

**The three faults are mended,** each held by a test: GM is stored and the roll period follows; the barge's tonnes fit her
draught; the yacht's keel is apart from her hull. Weight and water agree within 0.5 % (limit 3 %), and a hull drawn to each
kind's numbers floats at her draught within 3 %.

**A fourth fault, also mended:** the study's RIB stopped from 30 kn in 1.2 lengths (1.1 g) and turned at 1.8 g; the crew
transfer vessel, supply vessel and cable-layer spun faster on the spot than their thrusters can. Now turns stay under 0.25 g (RIB 0.6 g)
and spin and side speed inside a rough sum of what the thrusters can push.

**Measured** (4-core web machine, the public ship, 16,700 t): the lofted hull's waterline 0.3 cm from the one she was drawn for
(limit 2 cm). Her real hull parts: 0.5 cm of water away from OpenCascade's own volumes; the study compared these with the
loft, but the real hull has open thruster tunnels and lies 2.7 cm deeper than z = 0. Whole ship with house, crane and thrusters
(34,000 triangles): 0.1 cm from the hull parts, in 0.15 s. She is taken for a cable-layer. All nine drawn hulls are recognised.

**Published or estimated.** Size, weight, speed and power come from published ships (links in KINDS-API.md). Shipyards' pages
could not be opened from here: their figures were read from search results, not from the pages. **Turning circle, stopping
way, time to get going, spin, side speed, roll damping and GM (but the tug's) are my estimates** – nobody publishes them.

**Left open / to know**
- 0843a: JET and OUTBOARD are new thruster kinds that `core/vessel_work.py` does not have.
- 0839b / e: give the motion `roll_setting`, not `roll_period` (KINDS-API says why).
- Power stays in kW in Imperial (hp can be typed). A 14th row in Settings > Units would change every saved unit preset.
- A model whose crane reaches farther across than the ship is long is read as lying the other way.
- No tour stop, PC-check line or lesson: nothing to click yet; 0839e brings them.
- No subagent tried to break it (Medium task; the hull reading is checked against OpenCascade): the second AI's review does.

**Runs:** one full run (51281424727 – green the first time, 22 min, 177 jobs), no lane run. **Model:** Opus · Medium was right.

---

# 0839d – Foam, wake and waves for each vessel

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0839b, 0838b · **Branch:** the session's
**Area:** `surroundings.py` (the foam outline, the sea's reach), `blender/wake.py`

1. The foam round the hull follows each vessel's place and heading (0578's outline per model).
2. Each has her own wake along her real line; where two cross, the stronger shows. Up to 3 at full quality, more with the simple trail; say so in the panel.
3. The waves are drawn out to the farthest vessel (the study: + 6 – 23 % sea points; under 1 pixel of gap at 300 m). Beyond the sea's reach she moves only as the water shown.
4. **Pictures for the owner's OK:** a bend from above, two ships passing, a ship at 1 km in a storm.

---

# 0839e – The panel and the line in the view

**Who:** worker · **Model:** Opus · effort Medium (one new way of drawing in the view) · **Status:** open – waits: 0839b, c, d · **Branch:** the session's
**Area:** `ui_vessel_motion.py`, new `ops_vessel_line.py`, tour, PC check with a Heavy line (3 vessels on the stress model), functions, guide, lesson

1. **Sail along a line…** (the dots and drags are shared with 0846c, `blender/drive_view.py`: whoever comes first makes the file): click points on the water, Enter. Afterwards press a point and drag it, no button first (the way of roads, 0629c). Speed and a stop per point; the ship's outline shows along the line, red where the turn is too tight.
2. First rows only: which vessel, Ahead / Along a line, speed, kind. The rest in More.
3. It says how long she takes and offers "fit the film to it".
4. Every step one undo. Client view: look only.
