# 0598 – Study: vehicles round 2 – on 0571's terrain, one drive / path tool shared with the vessels (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** the session's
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

- [ ] `tasks/0598/DRIVE-API.md` on `main` early, updated at the end
- [ ] report + pick page as above; round 1 re-checked on today's app; the curve settled with numbers; what was measured
      vs. expected said plainly (no game controller and no graphics card on the web machine – say what only the owner's
      PC can show)
- [ ] TASKS.md: this row "done – findings" / "waits for the owner's picks"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
