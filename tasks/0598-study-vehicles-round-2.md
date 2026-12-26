# 0598 – Study: vehicles round 2 – on 0571's terrain, one drive / path tool shared with the vessels (findings only)

**Who:** worker · **Status:** done 10 Dec – findings; **picked 22 Dec** (all ★, V0 – V10) → tasks **0846a – f** (the drive tool) and **0847a – f** (vehicles) · **Branch:** `claude/pensive-ritchie-qk6q77` (prototype, never merged)
**Started by:** lead, 10 Dec 2026 (owner 19:25: "… 0306 with 0571's terrain and a drive / path recorder shared with
0312 …") · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0598-study-vehicles-round-2.md`, `tasks/0598/`,
`tasks/0598_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim,
no app code on `main`.
**Replaces:** study **0306**'s pick page (23 Nov, never published). 0306's report is on `main`
(`tasks/0306-study-vehicles-workspace.md`); its prototype `tasks/0306_proto/` and page `tasks/0306_page/` are on branch
`task/0306-study-vehicles` – copy what still serves into `tasks/0598/` (say what you copied).
**Not:** building 0571's terrain (its picks are still with the owner – design on its ★ answers and say where another pick
changes this study); the Fresing 400; real makes' vehicles or logos (invented test vehicles only); the owner's models.
**Running beside it (10 Dec 19:3x):** **0597** vessels round 2 (plugs its vessel model into the tool you design) ·
**0599** people round 2 · 0583d (CI files), 0585c / 0585d3 (operators, tour sets), 0525 (Settings) · studies 0594 /
0595 / 0596.

## The owner's picks (22 Dec 2026)

`0598 pick: bumps=both, curve=spline, take=exact, pad=xbox, kinds=car-truck-crane, tyres=E, blur=offer, start=now; build V0 V1 V2 V3 V4 V5 V6 V7 V8 V9 V10` · note: "Later potentionally also controllers like steering wheel(i have logitech g920)"

V0 0846a · V1 0847a · V2 0846b · V3 0846c · V4 0846d · V5 0847c · V6 0847d · V7 0847b · V8 0846e · V9 0847e · V10 0847f · the steering wheel 0846f (later).

## For the lead who writes V0 – V10 (22 Dec 2026)

**A source the owner found:** https://vehicle-fundamentals.prototypeeverything.com/ – how a game's car drives: springs and dampers, load per wheel, tyre grip, steering angles, gearbox, brakes, slow speed, and how the visible axle and spring parts follow the wheel.
- **It has no 3D models of cars.** It is of use here (how they move), not for how they look (0826, 0836).
- **Terms, read on its licence page 22 Dec:** formulas and code may be used in any tool, also a sold one; code is MIT-0, no credit needed. Its text, pictures and animations may not be copied.
- **Useful for:** V2 / V5 (body roll, nose dive when braking, load per wheel), standing still on a slope without trembling, V9 (tyre squash from the load). Its visual suspension moves wheels straight up and down only: our `kin.py` with real linkages goes further.
- **Not covered there:** trucks, trailers, tracks, many axles, as far as the lead's reading of four of its pages goes.
- Our way stays: worked out at Build and keyed, no live physics while playing. The V briefs name the pages to read.
- `core/drive_curve.py` (the settled curve) is made by 0839a; V0 uses it.

## Goal

The owner wants a Vehicles workspace: suspension rigged in a few clicks, wheels on uneven ground, paths drawn or driven
yourself (keyboard / game controller), recorded, smoothed and editable. 0306 designed it on flat app ground; since then
study 0571 designed the **terrain** (tiles, brushes, roads, import) and study 0312 needs the **same drive / path tool**
for vessels. This round puts the vehicles on 0571's terrain and makes the drive / path tool **one tool** for cars,
trucks, cranes on wheels, forklifts and vessels.

## Read first

- 0306's brief and report (`main`), its page and prototype (branch): the invented Test car / Test truck, `ground.py`,
  `ride.py`, `kin.py` (suspensions on `core/linkages.py`), `drive.py` (recorder), `gamepad.py` (XInput, structure only),
  build tasks A–H.
- **0312's report** (branch `task/0312-study-vessels-on-the-sea`): the section "What the shared drive / path tool must do
  for vessels" (7 points) and its drive numbers. **Conflict to settle:** 0306 measured that the camera path's
  Catmull–Rom curve makes front wheels jump 12° within 10 cm (a C2 spline: 0.3°); 0312 smoothed vessel drives into that
  same Catmull–Rom.
- **0571** (`tasks/0571-study-surroundings-maker-round-2.md` + `tasks/0571_page/`; outdoor prototype in
  `tasks/0571/outdoor_proto/`): O1 terrain in tiles (`core/terrain.py`), O3 roads (`core/roads.py`, cut / fill), **O9
  "import a terrain + bumps for Vehicles (0306)"**; 0306's hand-over was "any mesh under the path becomes the height grid
  at Build".
- **0300** (soft and springy parts; its page published today, picks pending – the lead's default `0300 pick: A B C F`):
  its **E tyres waits for 0306's picks + 0571's terrain** – shapes that follow two parts, no physics. 0588 (cloth / soft
  solvers) for what not to use.
- Patterns already in the app: walk paths (0157 `people.py`), camera paths (0087, 0528's camera curve), lead motions
  (0309, 0572's picks pending – steering and a crane's boom as lead motions while driving), the Cameras window study
  0580 (follow / ride along), the Lifting lane's mobile cranes (0191: AT / CC / KB classes) and forklifts (L8), units
  (0536), Locations (0272), study 0585's step kinds registry (**0585g**: a new "Drive" step kind waits for it).

## Do

1. **Round 1 on today's app.** Re-run 0306's prototype on today's `main` (import of the test vehicles, ride solve,
   suspension tables, recorder fits) and write one table: 0306 (23 Nov) · today · what changes in the design (the way
   0571 section 1 did it) – e.g. Real size (0258), big-model rules (0468: touch only what is affected), units, windows
   (0282), the asset picker for road / ground looks.
2. **Wheels on 0571's terrain.** On 0571's outdoor prototype terrain (tiles, a road with cut / fill, a speed bump, an
   off-road track, a potholed yard): the height grid read from the terrain tiles at Build (and from any mesh / an
   imported terrain), each wheel on the ground, the ride (0306's `ride.py`), cost per frame and for a 1 km drive.
   A road drawn in 0571's O3 as a **ready path** (drive along this road in one click?). Bumps and off-road as terrain
   strokes or as props. Write the **interface note for the lead's 0571 briefs** (what O1 / O3 / O9 must give the Vehicles
   lane: height at a point, slope, surface kind for grip / dust, road centre lines).
3. **One drive / path tool for everything that drives** (cars, trucks, cranes on wheels, forklifts, vessels):
   - **Push `tasks/0598/DRIVE-API.md` to `main` early** (within your first steps, `[skip ci]`) – the interface 0597 builds
     its vessel model behind: samples (t, x, y, heading, speed, controls), a motion model per kind, controls per kind
     (pedal vs. a lever that stays, helm that returns, a vessel's sideways and spin axes), the editable form (path points,
     speed keys along the path, a **heading channel off the path** for crabbing / DP), follow a drawn path with the
     **real line** shown beside it, re-drive a stretch, live drive in a modal on a timer. Update it as you learn and
     say so in the report.
   - **Settle the curve** with measurements on both a car and a vessel drive: one curve kind for drive paths (C2 spline,
     Catmull–Rom or other) – and whether camera and walk paths stay as they are (they do unless the owner picks
     otherwise).
   - The game controller (Windows-only XInput through ctypes): what the build needs (independent review, PC-check line,
     what the owner tests on his PC); a keyboard drive must stay fully usable without one.
4. **Vehicle kinds and presets** on today's Locations (Mine / Department / Company): car, truck (+ trailer: 0306's G),
   an AT crane driving onto site (the Lifting lane's classes), a forklift (L8), tracked machines such as a crawler
   crane (0306's G; the app's tracks and belts, 0079, already draw a track round its wheels) – which first. The **tyres** with 0300's E (a tyre that squashes on the ground following the ride,
   no physics) and wheels at speed (0306's H).
5. **On the time line:** the "Drive" step (waits for 0585g), lead motions while driving (steer, boom, forks), a follow /
   ride-along camera (0580 / 0313's moves), the clash check along a drive, the 3D page (keys bake as today?).
6. **Prototype** (branch only): the Test car and the Test truck driving a road and an off-road stretch on 0571's terrain
   – one drawn path, one driven (simulated keys), the real line shown; stills at 2560 px and a short clip; numbers
   (ms a frame, Build time, recorder fit).
7. **Build tasks** re-cut the way study 0585 says (the shared drive core as the API piece first – it also serves 0597's
   vessels –, then 3–6 pieces side by side, one owner per file) in a **Vehicles lane**: model · effort · size · waits for
   (0571's O1 / O3 / O9, 0585g, 0300 E), shared files named.
8. **Report + pick page** `tasks/0598_page/index.html` (one offline file + pictures; replaces 0306's page): In short
   (plain words), round 1 vs today, the terrain pictures, the drive / path tool in one diagram, build tasks with ticks,
   **Choices for the owner** (≤ 8, ★ each – include the curve, the game controller and which vehicle kinds first),
   a Copy bar `0598 pick: …`, "For the lead" (0571 interface note, 0597 hand-over, shared files). **Every list and table
   as HTML**, a `<meta name="claude:search">` line, pictures that open large on a click, **checked at 390 and 1280 px**.

Subagents (at most 3): good jobs are the terrain / ride prototype, the curve measurements, and an independent check of
the recorder's fit numbers.

## Done when

- [x] `tasks/0598/DRIVE-API.md` on `main` early, updated at the end
- [x] report + pick page as above; round 1 re-checked on today's app; the curve settled with numbers; what was measured
      vs. expected said plainly (no game controller and no graphics card on the web machine – say what only the owner's
      PC can show)
- [x] TASKS.md: this row "done – findings" / "waits for the owner's picks"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 10 Dec 2026. Branch `claude/pensive-ritchie-qk6q77`. Pick page:
`tasks/0598_page/index.html` (8 questions, build ticks, Copy line `0598 pick: …`; "For the lead" at its end).
Drive-tool interface: `tasks/0598/DRIVE-API.md` (v1 on `main` in the first hour, **v2 at the end** – its change list
says what the measurements settled).

**What changed:** nothing in the app. Everything is under `tasks/0598/` and `tasks/0598_page/`:
- **Copied from 0306's branch** (`tasks/0306_proto/` → `tasks/0598/proto/`): `spec.py`, `ground.py`, `ride.py`, `kin.py`,
  `drive.py`, `gamepad.py`, `make_vehicles.py`, `blender_bake.py`, `drive_live_blender.py`, `try_*.py` – only their
  paths changed (one folder deeper). **From 0312's branch**: `vessels_0312/` (its `drive.py` vessel model and
  `measure_drive.py`; paths only). 0571's outdoor prototype (`tasks/0571/outdoor_proto/`) is used where it lies.
- **New in `tasks/0598/proto/`:** `drivecore.py` (DRIVE-API as code, no Blender: models car / truck / rear steer / crab
  / tracked + 0312's vessel behind `Model`, the C2 curve with helper points, `fit`, `plan`, `redrive` with pins,
  `speed_profile`); `terrain_site.py` (0571's site + a short and a long hump, 46 potholes, an off-road track with ruts,
  a potholed yard; stamps kept apart from the 0.5 m grid; `Surface`, fine tiles, mesh → tiles by raster);
  `ride_terrain.py` (the ride on a carrying plane); `pose.py`, `terrain_scene.py` (the Blender scene, stills, clip);
  `measure_terrain.py`, `measure_drive.py`, `make_charts.py`. **`tasks/0598/curves/`** – the curve measurements
  (subagent). **`tasks/0598/check/`** – the independent check (subagent). Results: `tasks/0598/out/*.json`.

**Tested and measured** (web machine: 4 cores, no graphics card, Blender 5.2.3 as a module, app 0.2.449; the invented
Test car and Test truck, 0571's made-up site, 0312's vessel presets):

1. **Round 1 on today's app – it holds.** Import car 2.88 s / truck 3.11 s (0306: 2.9 s); ride 505 frames 0.56 s, truck
   666 frames 0.84 s (0.61 / 0.85); suspension tables 14 / 288 / 6 ms (16 / 332 / 6); curves 12.05° against 0.29°
   (12 / 0.3); recorder 142.6 m → 22 points within 25.0 mm, fit 69 ms (62), controller 329.8 m → 26 points 35.4 mm,
   truck 65.4 mm; rays 22.3 µs against 0.14 µs a grid point; keys 3.9 ms a frame for the car's 28 parts (truck 5.1).
   What changes in the design is the table "Round 1 against today" on the page (units 0536, function windows / Set-up
   window, Locations kind, Assets window, Real size, 0468's rules, the step registry 0585g, tracks that follow a joint).
2. **Wheels on 0571's terrain.**
   - The terrain's 0.5 m grid holds a 75 mm × 3.7 m hump within 3.3 mm but a 70 mm × 0.9 m bump only within **41 mm**.
     So: the ground a wheel feels = terrain + the ground kind's roughness + stamps / props, read from **fine tiles**
     (6.4 m at 5 cm) filled once under a drive: road corridor 90 tiles / 1.5 M points / 6 MB in 0.6 s; lookup 0.08 µs
     a point (direct 1.2 µs, a ray 21 µs); tile against direct 0.8 mm.
   - Any mesh → tiles by raster (NumPy): 540,800 triangles into 40 tiles in 0.56 s; a 10 cm mesh (98,304 triangles) 0.13 s.
   - **Round 1's ride goes wrong on slopes** (fed terrain heights: car pitch −7.7 … +9.2°, 53 airborne frames, a wheel
     121 mm in the ground on the 6 % road; truck 174 mm). New: the body rides on a **carrying plane** through the
     wheels' ground (smoothed 0.15 s), 0306's ride runs on what is left. Results (pitch / roll against the ground;
     wheels against the ground 5–95 % and worst):

     | Drive | Frames | Steepest | Pitch | Roll | Travel | Wheels 5–95 % | Worst | ms a frame |
     | --- | --- | --- | --- | --- | --- | --- | --- | --- |
     | Car, road (ready path, 261 m) | 788 | 4.3° | −2.2 … 1.4° | −1.2 … 1.1° | −61 … 48 mm | −8.9 … 9.7 mm | −18 / +18 | 2.25 |
     | Truck, road | 1,135 | 4.1° | −0.8 … 0.5° | −3.5 … 3.0° | −76 … 79 | −10.2 … 10.6 | −55 / +31 | 2.31 |
     | Car, off-road track (drawn, 138 m, 24 %) | 942 | 16.3° | −1.5 … 1.4° | −1.7 … 2.5° | −88 … 93 | −9.2 … 13.6 | −45 / +34 | 2.22 |
     | Car, yard (driven, 4 pieces, 62 m) | 485 | 1.1° | −1.3 … 0.9° | −3.4 … 2.4° | −77 … 44 | −6.6 … 5.8 | −24 / +15 | 1.4–2.0 |
     | Car, 1.08 km round | 3,450 | 19.6° | −4.7 … 3.5° | −2.0 … 3.7° | −92 … 95 | −7.8 … 11.6 | −70 / +44 | 2.54 |

   - **A 1 km drive (1,076.5 m, 138 s, mean 28 km/h): Build 10.8 s** – curve 10 ms, speed plan 25 ms, 334 fine tiles
     (22 MB) 2.0 s, wheels on the ground 6.5 s, ride 2.1 s. Estimates: without tiles ~80 s, tiles by rays ~117 s.
   - **A road as a ready path:** 0571's lane (261 m, 1.75 m off the centre) → 58 points within 24.9 mm in 45 ms. 0571's
     own road line (uniform Catmull–Rom) asks 35.8° of steering within 10 cm; the fitted path 0.15°.
   - Bumps: the long hump as a stroke with painted marks, the short one as a prop, potholes and ruts as stamps – all
     felt by the wheels through the fine tiles. A trailer behind the truck: 1,493 frames in 9 ms (largest angle 22.9°).
3. **One drive / path tool.** The same `fit` / `plan` / `redrive` ran seven kinds (table in DRIVE-API section 11 and on
   the page): car 241 m → 43 points (fit 83 ms), truck 43, rear steer 30, crane carrier in crab steering 39 with 22
   heading keys, tracked 10 with 21 heading keys, tug 37, PSV 19. Against the raw samples (the independent check's
   numbers): car 62 mm (one piece over its 50 mm), truck 82, rear steer 41, crane 93, tracked 97 mm; the vessels by the
   fit's own report 0.87 m and 1.78 m (not re-measured).
   - **The curve: C2 cubic spline, chord-length knots, for every drive path** (subagent's measurements,
     `tasks/0598/curves/out/curves.json`): steering jump 12.05° (Catmull–Rom) against 0.29°; a recorded drive keeps the
     driver's steering rate (40 against 44 °/s driven; Catmull–Rom 1,111); for a piloted vessel the curve kind does not
     matter (tracks ≤ 2.3 m apart while the vessel is 16–64 m off the path), a thing put exactly on the curve gets
     4.5–10 °/s steps in turn rate with Catmull–Rom, none with C2. C2's costs: it bows 1.72 m off a long straight
     beside a tight corner → hidden helper points (9.5 cm left); corners come out tighter than clicked → the too-tight
     warning; it is global → pins at a re-drive's joints. Clothoids (failed on 33 of 200 wild click sets) and a local
     quintic dropped. **Camera and walk paths stay** (not measured: a camera's pan rate on its path).
   - **Keys live at path points (`at`):** after edits before a key it moved 0.01–0.07 m; as metres from the start
     1.8–27 m; as a share of the length 0.35–5.2 m.
   - **An unedited take is played from its recording** (0.0 m apart at the same moment for every kind, after the fix
     named under "Independent check"). The fitted form re-played is on the line (car 10 mm mean) but not on time: the same moment 0.66 m off on average (2.2 m worst) for the car, 0.1–0.6 m for the others; a vessel
     following its own fitted path by 0312's pilot: tug 3.3 m mean / 14 m worst and 305 s for a 240 s drive, PSV 7.2 /
     22 m and 675 s for 420 s. Recording: 1.3 kB a second (car 49 kB, 20 kB packed; PSV 605 / 259 kB); form 0.4–0.6 kB.
   - Re-drive a stretch: 35–50 ms; with pins the old path moves 4 mm before the cut and 94 mm after the rejoin
     (without: 22 mm / 1.23 m).
   - A drawn 155 m path: car 21.5 s ("bends slow it on 81 % of the way, down to 24 km/h (asked 54)"), truck 29.5 s
     (19 km/h); a tug on the same path × 8: 2.8 m off on average, 16 m worst; a PSV: 19 m / 70 m.
   - **Game controller:** nothing run (Windows only; no controller here). The build needs: `core/gamepad.py` (XInput by
     ctypes, read in the drive's timer – Blender has no controller event, 0306), a fake pad for the tests here, an
     **independent review**, a **PC-check line** ("controller found: … / none – skipped", never red without one), and the
     owner's tests on his PC (page section 8). The keyboard has keys for every axis.
4. **Kinds and presets** (design, from the code as it is): the Lifting lane's AT / KB classes have only `axles` and
   `wheel_r` – no wheelbase or steering data; CC classes have track data; there is no forklift model (L8 will make
   FL-2.5 / 5 / 16); Locations has 13 kinds and none for vehicles (`sea_presets` is the pattern). Proposed order: car +
   truck → AT crane → trailer → forklift (with L8) → tracked. Tyres: 0300's E deformer gets the ride's tyre load per
   frame instead of looking at a ground mesh (E is not in 0300's default pick). Wheels at speed: 0306's finding stands,
   not measured again.
5. **Time line** (design): the Drive step as one file after 0585g; steer / spin / suspension "moved by Drive", boom and
   forks as lead motions overlapping it; Ride along (0087) works on a driving vehicle, a chase camera on a smoothed
   point (used for the clip) belongs to 0580's "Follow"; clash check and 3D page read keys as today – **expected, not
   measured**.
6. **Prototype pictures** (Cycles on the processor): 5 stills at 2560 × 1440 / 40 samples (3.4–7.6 min each: 205, 333, 458, 383, 406 s), a 5 s
   clip at 640 × 360 / 12 samples (125 frames, 9.05 s a frame, 19 min). Scene set-up: site 2.3–2.6 s, fine ground under the road, track and yard 864,302 points 4.6–5.0 s,
   grass and trees 2.2–2.9 s; peak memory 3.4 GB.
7. **Page checked** in Chromium at 390 and 1280 px: no sideways scroll, no script errors, all 11 pictures and the clip load, a click opens a picture large, the Copy line follows the picks and the build ticks.

**Independent check** (an agent that did not write `drivecore.py`; its own code in `tasks/0598/check/`):
it re-measured the fit, the play-back, the headings, the key table and the re-drive, then tried to break them (56 cases;
`repro.py A` … `N` reproduces each fault in seconds).
- **Confirmed:** the play-back numbers of the edited form (car 0.66 m mean / 2.2 m worst at the same moment, and the
  others, to the centimetre), all 12 numbers of "where a key lives", the re-drive's numbers (its own: 0.9–6.6 mm
  before the cut; 101 mm at the rejoin, 94 mm 12 m on, 7 mm 40 m on), headings while moving (crane 1.35° / 0.43° at
  the same place, tracked 1.34°). No hang, no NaN; hitches, a 2 fps view, opposite keys, 30 shunts, three laps of a
  circle, full-lock reversing all held.
- **Not confirmed – the fit's own "within" numbers.** Against the raw samples: car **61.7 mm** on its 6.8 m full-lock
  reverse piece (reported 46.8; tolerance 50), truck 81.5, rear steer 41.3, crane 93.4, tracked 96.9 mm. The fit checked
  against its smoothed line.
- **Faults found** (DRIVE-API section 17 has each with the rule for the build): (1) **crab steering breaks the edited
  form** – where the crab angle changes at low speed the replay leaves the line by 0.49–0.85 m and 13°, and a machine
  stopping while crabbed swings 20°; (2) **slow work loses its timing** once edited (speed keys within 2 % of the top
  speed: creeping at 0.25 m/s came out 5.1 s wrong); (3) motion under 0.05 m/s and **turns on the spot are dropped**
  (a crawler on one lever notch: 0 pieces; no spin piece), the track had no rows while waiting; (4) full-lock starts
  fall to the clamped follower (truck 0.46 m, 10° off); (5) the tolerance check (above) and a 3.4 km take: 528 points,
  1.5 GB, 5–7 s; (6) one click or a piece under 1 m crashed `plan`; (7) re-drive: a take that stays within 1 m of the
  old path throws the rest away, a take's second piece is lost, an empty take crashed, a crabbing machine restarts
  20° off; (8) a vessel's edited form ignores heading keys and astern (0597's pilot); (9) small ones.
- **Fixed in the prototype after the check** (and re-run): an unedited take is now played by its own clock – 0.0 m
  apart at the same moment and the full duration for all seven kinds (before: each piece cut to whole frames, up to
  0.4 m and 9 s of standing lost; the tester's case G now gives 0.00 m); an empty take gives an empty track with a
  note. **Everything else is left as found** and written as rules and first tests for V0 – so the page says "once
  edited" numbers are the prototype's, with these limits.

**Subagents:** three general-purpose / Explore agents, never more than three at once: (1) the curve measurements
(`tasks/0598/curves/`), (2) the independent check of the fit / play-back / re-drive numbers, (3) a read-only
fact-finder over TASKS.md, the studies named in the brief and the app's code. The terrain / ride prototype and the
drive core are the worker's own. Nothing was merged from worktrees (they wrote in their own folders).

**Runs:** none (pushes touch only `tasks/` and TASKS.md, `[skip ci]`). No version, no claim.

**Open points / follow-up tasks:**
- **Build tasks V0–V10** (Vehicles lane; page section 6 and "For the lead"): V0 drive core (API piece; also 0597's) ·
  V1 vehicle rig · V2 wheeled models · V3 paths in the app + Drive step (waits 0585g) · V4 drive it yourself · V5
  ground + ride · V6 on the terrain (waits 0571's O1 / O3 / O9) · V7 presets · V8 game controller · V9 tyres (0300 E) +
  motion blur · V10 trailer / tracked / AT crane on site. V0 and V1 can start now, side by side.
- **For the lead's 0571 briefs** – the interface note is the first table of "For the lead" on the page (O1: height,
  slope, layer shares + a kind table, the pieces for fine tiles, the same fine ground drawn under a drive; O3: points,
  width, lanes, the centre line on the drive curve, the road's own surface; O9: mesh → tiles by raster, stamps with
  real heights, props with a ground profile).
- **For 0597:** DRIVE-API v2; sections 3–6 unchanged. The pilot's accuracy and the plan's 1.4–5 s for a vessel are its
  to improve; `Surface.flow`, closed loops and spin pieces are not prototyped.
- The ride neglects the carrying plane's own accelerations (a crest taken fast lifts a real car more); wheel-ground
  contact is sampled every 1 ms (6.5 s of the 1 km Build) and could be coarser; the prototype poses parts, not joints;
  the truck still rolls too much in bends (0306's note: anti-roll in its preset).
- `ride.Route` (0306's) smooths curvature over 10 cm while its comment says 15 cm, and its Catmull–Rom branch ignores
  a given end heading – irrelevant after the curve pick, noted for V0.
- Only the owner's PC can show: how smooth live driving is on the RTX 3090, the game controller, GPU render times,
  how many keys his keyboard passes at once.
