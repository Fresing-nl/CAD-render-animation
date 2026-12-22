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

**Who:** worker · **Model:** Opus · effort High (new motion) · **Status:** running (22 Dec, `claude/kind-mayer-k0a9hz`) · **Branch:** the session's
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

---

# 0839b – Several vessels in the scene

**Who:** worker · **Model:** Opus · effort High (saved projects) · **Status:** open – waits: 0839a · **Branch:** the session's
**Area:** `blender/vessel_motion.py`, `ops_vessel_motion.py`, `props.py` (adds), `fields.json`, `reimport.py` (additive)

1. A list of vessels: which models belong to each, its line, its kind. The project's own machine can be one of them; the rest stands still (quay, turbine) or belongs to the nearest ship when he says so.
2. A keyed rig per vessel, thinned to 1 mm / 0.01°; Still and Level parts work per vessel.
3. Things on deck that were placed by hand, props and riding cameras go along. A camera can also watch her pass.
4. Clash check, web export, model update, copy a model, undo, Save As: each works or says why not.
5. Times: 1 and 3 vessels, 11,000 and 25,000 parts: Build and frame change (the study: 3 vessels added no more than the scatter).
6. A subagent tries to break it: undo in the middle, a deleted model, two ships on one line.

---

# 0839c – Nine kinds of vessel

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0839a · **Branch:** the session's
**Area:** new `core/vessel_kinds.py`, one `Kind` line in `core/locations.py`, `core/units.py`, tests

1. RIB, crew transfer vessel, harbour tug, multicat, platform supply vessel, cable-layer, barge, jack-up, yacht: length, beam, draught, tonnes, speed, turning circle, stopping way, thrusters, roll time. **Only numbers**; the shapes are 0837c's.
2. **First mend the three faults** (0597, report point 8): roll stability stored directly, the barge's tonnes against her draught, the yacht's keel. Each kind: weight = water pushed away within 3 %.
3. Numbers from published ships of the class, with links; no name or maker in the app.
4. Read a hull's waterline by signed crossings of a ray (`tasks/0597/r1/`): right on the public ship within 2 cm.
5. Own kinds: save, reuse, share in a set-up (Locations). Units: kW, seconds of period, degrees a minute, ship lengths.
6. "From the model" fills what can be read and suggests the nearest kind; he confirms.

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
