# 0486 – Independent test of the cable-lay line round 2 (0408 sea side + 0409 drum side) – findings only

**Who:** worker · **Status:** done – findings · **Branch:** `claude/beautiful-hawking-dulnw2` (the session's branch)
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "0409's independent tester now" – a session that did not write
0408 / 0409 tries to break them in the real app) · **Model:** Opus · effort High
**Area:** findings only – `tasks/0486-cable-line-independent.md` (this file's report) and `tasks/0486/` (scripts,
numbers, small pictures) on your branch; you may write new test files in `tasks/0486/` (not in `tests/`). No change to
`fresing_render/`, `tools/`, `tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the private vessel's equipment (never – CLAUDE.md section 6); the owner's STEP files; the Fresing 400.

## Why

The cable-lay line is the owner's main goal (0076 → 0173 → 0374 → 0408 → 0409). 0409's own subagent tester found 12
faults in the drum maths – from a spec, without the real app. Nobody has yet used the whole line **in the app** the way
an engineer would, against the briefs, to find where it still breaks: a cable from a drum over sheaves and a tensioner
into the sea, at different sea states, wound lengths and layers.

## Read first

`tasks/0408-*.md` and `tasks/0409-cable-drum-side.md` – their **Goal**, **Do** and **Open points** (0409's KNOWN_FAULT
rows 1–5 are known: count them, don't report them again); `tasks/0374-*.md` rows G and H; `tasks/0080-*.md` (drum and
carousel spooling); the guide's cable parts (`docs/USER-GUIDE.md`); the Learn window's cable sets.
**Do not read** `blender/spool.py`, `core/spool.py`, `blender/paths.py`, `core/paths.py` or their tests before your
findings are written – you test from the briefs and the guide, then read the code only to name a fault's cause.

## Do

1. **In the real app** (bpy as a module and the real app under xvfb, CLAUDE.md section 4), on the public demo / the
   Learn window's cable and drum sets and on cables you set up yourself: helix, Lebus and spiral drums; 1–8 layers;
   fleet angles 0–3°; cable Ø 20–300 mm; wound / paid out from empty to full; a sheave chain with a tensioner; into the
   sea at calm → storm; a model update in between; undo; save and reopen.
2. **Check against the briefs:** no kink at the groove; layers ride over the crossings; no wire sinks into the one
   below; the read-back length within the tolerance the brief names; the catenary's start never jumps; frame cost
   (best of 2 × 40 frames) against 0409's numbers.
3. **Break it:** odd inputs (0 m wound, a full drum + more, a drum flange narrower than one pitch, a cable thicker than
   the groove, a negative fleet angle, changing Grooves while playing); each fault with steps to repeat, a number and,
   where it helps, a small picture.
4. A findings table worst first; per row: steps, expected (with the brief's line), seen, cause (code read after), the
   lane and files a fix task would touch.

## Done when

- [ ] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the findings table, what worked,
      the numbers, the proposed fix tasks grouped by file set (no two share a file), open points
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it:** code tasks and the user-test blocks 0483–0485; you change no shared file.


---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 3 Dec 2026 (branch `claude/beautiful-hawking-dulnw2`). Findings were
written first (`tasks/0486/FINDINGS_DRAFT.md`, pushed before any of `spool.py` / `paths.py` was read); the code was
read afterwards only to name causes.

### In short

- **10 faults found** in the drum and cable line; none crashes the app, and the sea side holds up well.
- **Worst:** on a Lebus drum the outer layers sink into the layer below. Layer 4 sits 0.986 d from the layer under it,
  layers 7–8 sit 0.95 d. 0409 promised at least 0.995 d. The kinks where a crossover starts or ends also grow with
  every layer: 6° on layer 1, 23° on layer 8.
- **The "A cable on a moving part" learning set:** after the let-go, the cable on the seabed folds into a tight square
  hook (bend radius about 36 mm on a 120 mm cable) for the last 20 frames.
- **Settings the drum takes without a word:** a groove pitch narrower than the cable (0.5 d: wraps 0.39 d apart, "holds"
  twice as much), a first-layer radius of 1 mm, and a fleet-angle warning of −1°. **A new cable diameter** keeps the old
  first-layer radius (a Ø300 rope sits 140 mm into the barrel).
- **A false warning:** after you only switch vessel motion on, Build says it "replaced your own change to the keys of
  'Cable Lift wire'".
- **What works:** the ease into the groove (no kink at 0–3° fleet), the sea cable from calm to Bft 12, undo / redo,
  save and reopen, a model update, the empty / full messages, the tensioner, and the frame cost (spiral test drum
  1.5–1.6 ms; 0409: 1.66–2.25).
- **Proposed:** 4 fix tasks, each on its own files (below). Drum maths and drum settings are the most urgent.

### Findings, worst first

Machine: the 4-core web machine (Linux, no graphics card), bpy as a module; F10 and undo also in the real app under
xvfb. Models: `test_spool.step` (the Learn window's drum set), `test_moving.step` ("A cable on a moving part"),
`test_sea.step`, `test_tracks.step`, drums made with `core/spool.Spool` (d = 64 mm, pitch 1.06 d, 4–12 wraps a layer,
1–8 layers; also d 20–300 mm), and the public demo. Scripts are in `tasks/0486/` (`sN_*.py`, harness `h.py`, checks
`chk.py`: the closest point ≥ 0.75 turn away, sampled every d/8).

| # | Steps | Expected (brief) | Seen | Cause (code read after) | Fix lane · files |
|---|---|---|---|---|---|
| F1 | Lebus drum, pitch 1.06 d, default 35° crossover, 8 layers (`s4_lebus.py`, `s2_core_sweep.py`; also the test drum set to Lebus, `s6`) | 0409 report: "No two turns closer than d … now ≥ 0.995 d on the default drums (spiral and Lebus)"; 0486 Do 2: "no wire sinks into the one below" | Closest per layer 1.0 / 0.999 / 0.994 / 0.986 / 0.97 / 0.959 / 0.95 / 0.95 d. It happens along the whole turn, away from the flanges, at every Ø from 20 to 300 mm. With a 30° crossover: 0.933 d; 40°: 0.962 d; 20°: **0.872 d** (0409's known point 2 says 0.954 d for 20° at pitch d). | `core/spool._Ride.radius` works out a layer's height **at the same drum angle only** (`ride_height` of x at that angle). Every layer crests in the same crossover zones, so the radius ramps add up: about 5 d per radian on layer 8. 1° of turn away, the layer below is already closer than d, while the same-angle gap is 1.01 d (`s20_cause_lebus.py`: layer 8 is 0.950 d to a point 1.2° away). This is 0409's known point 2, but it is much larger than held: it is not only "20° at a zone's edge", it reaches every default Lebus drum from layer 3 on, and it grows with each layer. | Drum maths · `core/spool.py` (+ a new test file) |
| F2 | The same drums (`s3_locate.py`, `s4`, `s6`) | 0409 Goal: "eases into the groove without a kink"; 0409 report: a point is kept "at every corner over 2°" | Corners at the edges of every crossover zone (phase 0° and 35°), growing per layer: 5.9° on layer 1 up to 22.7° on layer 8 (20° crossover: up to 35°). The size is the same at a step of d/8 and d/32, so these are real corners, not sampling. They are away from the flanges, so they are not known point 3 (the climb corner). | `_Ride.lattice` is piecewise straight: the axial move starts and stops at once at the zone edge, and the ramps of F1 (summed over all layers) start there too. Nothing blends them. | Drum maths · `core/spool.py` |
| F3 | Test drum, Groove pitch typed 0.5 d / 0.9 d / 450 mm (the drum is 400 mm wide) (`s5_drum_app.py`) | 0486 Do 3: "a cable thicker than the groove"; 0409: no two turns closer than d | **0.5 d:** wraps 0.39 d apart, 82° corners, the drawn rope 17.3 mm off its own path, "holds 436.8 m" (2.1× the real drum). **0.9 d:** 0.858 d. **450 mm:** "holds 12.6 m", an 18.8° corner. In all three cases there is no warning at all. | `core/spool._check` only refuses a pitch ≤ 0. The setting (`props.FRSpool.pitch`) has min 0. | Drum maths · `core/spool.py` (refuse in plain words) |
| F4 | Test drum set up (Ø64), then the cable's Diameter set to 30 / 100 / 300 mm; then "Read it again" at Ø300 (`s7_diam.py`) | 0409 / 0080: the first layer lies on the barrel; plain words for what the app cannot do | The First layer radius stays 160.3 mm: a Ø30 rope sits 4.7 mm into the barrel, Ø100 50 mm, Ø300 140 mm. No warning. "Read it again" at Ø300 says *"No flanges found on both sides of where the cable leaves 'WINCH DRUM' …"*, but the real problem is that the rope is too thick for the drum. | `FRSpool.r1` stores the rope's **middle** (barrel + d/2), read once (`spool._read`: `seat = surface + 0.5 d`). `after_draw` sets the drum up again with that stored r1 when the diameter changes. The flange search needs flanges at least `seat + 1.5 d` out, so a thick rope finds none. | Drum settings · `blender/spool.py`, `blender/props.py` (FRSpool) |
| F5 | Learn set "A cable on a moving part" (`test_moving.step`, `paths.set_up_moving_model`), sea calm, Build, play to the end (`s10`, `s11`, `s12`, `s21`) | 0248: "Its tightest bend not under the cable's smallest bend radius (… none: 10 × the cable's diameter)" = 1.2 m here | From frame ~270 to the end (289), the cable on the seabed folds into a square hook: 102° over 0.25 m, 95° over 0.12 m, 79° over 50 mm (radius about 36 mm on a 120 mm cable), at x ≈ −5.1 m, 2.5–3.1 m from its start. 854 of 982 segments are shorter than 1 mm: the points pile up on one spot. Picture: `tasks/0486/moving_end_fold.png`. | The let-go (frame 231) plans its lay-down once from that frame (`paths._lay_down`: a slide of 9.33 m). After that, the sheave it still hangs from goes down to the seabed. From frame ~262 the solve is PILED (more cable than the depth plus the flat distance; height 3.4 m → 0.0 m by frame 275). `core/catenary`'s PILED shape hangs straight down. With no height left, the extra cable is drawn as points on one spot, and the cable turns sharply into it. This may be 0408's open point 2 (the lay-line fold) in another form. | Sea cable · `blender/paths.py` (`_lay_down`, `_refresh_let_go`), `core/catenary.py` (PILED near / on the seabed) |
| F6 | The same set (Winch keeps it tight): Build, then only switch 5 Scene & Render > Vessel motion on (or change its Strength, also at frame 1), Build again (`s11`) | 0422: Build keeps or names only the keys **the user** changed | *"Build replaced your own change to the keys of joint 'Cable Lift wire': the joint stood elsewhere when Build started …"*. You changed no key. A re-Build with nothing changed gives no warning, and Sea Rough without vessel motion gives none either. | The re-bake after a vessel-motion change (`rebake` → `paths.motion_steps` → `_bake_steps` → `_write_tight`) writes new "keep it tight" keys on the speed joint. It leaves the key prints that Build stored (`animation.KEY_PRINTS`) as they were. The next Build compares the keys with those prints, takes the re-bake's keys for the user's own edit, and replaces them (why = "start"). | Re-bake · `blender/rebake.py`, `blender/animation.py` (refresh the prints of curves a re-bake rewrites) |
| F7 | Test drum, First layer radius typed 1 mm (`s5`) | 0409 Do 3: "spooling a full drum stays under ~2 s of window stop"; the rope cannot lie inside the axis | It is accepted. The drum gets 17 layers, with wraps 0.79 d apart, and the window stops for **2.6 s**. No warning. | `props.FRSpool.r1` has min 1 mm, and `core/spool._check` only asks r1 > 0. A rope's middle needs r1 ≥ d/2 (a barrel of radius ≥ 0). | Drum maths · `core/spool.py` (refuse); Drum settings · `props.py` min |
| F8 | Test drum with its level wind, Fleet angle warning typed −1° (`s5`) | A warning only when the fleet angle is too large | The setting clamps to 0.0°. The status then turns red: *"fleet angle 0.0° … (more than 0.0°)"*, on a drum whose level wind keeps the fleet angle at 0. | `fleet_limit` has min 0.0. `status` warns when `max(lo, hi) > limit + 1e-9` rad, so 0° plus rounding noise is "more". | Drum settings · `blender/props.py` (min, or 0 = off), `blender/spool.py` (`status`, `bake`) |
| F9 | Carousel, 1–8 layers (`s14_carousel.py`) | 0409: no two turns closer than d | At every layer change (the climb at the core or the rim), the wraps come to **0.894 d**, on every layer. | `core/spool._wind_carousel`: the climb rises linearly over its 90° while it moves away from the turn below, which still runs towards it. Halfway up, it is only d/2 up and about 0.75 d to the side (√(0.75² + 0.5²) = 0.90). | Drum maths · `core/spool.py` |
| F10 | Real app (`ra_undo.py`, log `ra_undo.log`): build the test drum's animation, Play, change Grooves while it plays | 0486 Do 3: "changing Grooves while playing"; the panel says what happened | No crash (the switch takes 0.59 s for Lebus). The Build is quietly taken off: the drum stops turning, but the message line still says *"'Spooling': 8.0 s, 201 frames"*. | `spool.changed` → `_setup` → `joints.set_table`, which clears a built animation's keys (`animation.clear_keys`) without a word and without changing the message. | Drum settings · `blender/spool.py` (say "the Build was taken off: Build again") |

**Known faults (0409 KNOWN_FAULT rows 1–5), counted and not reported again:** known 3 was seen (Lebus climb corner
42.2° near the flange, test drum, layer 3). Known 2 was seen in a wider form, reported as F1 because it is much larger
than held. Known 4 was not hit: the Lebus test drum's table has 1,313 keys (spiral 669) but costs 1.35 ms a frame, no
worse than spiral. Known 1 and known 5 were not met.

### What worked, with numbers (4-core web machine)

- **Fleet-angle ease** (test drum without level wind, fairlead moved for 0 … ±3°): at the leave point 3.2° per 5 mm
  (the curve's own turn is 1.5°), at most 1.9° beyond the curve. No kink at the sheave (9.35° per 15.5 mm, the
  sheave's own curve) (`s8_fleet.py`).
- **Spiral drums:** 1–8 layers, Ø 20–300 mm, all wraps ≥ 0.997 d apart. The valley corners are 2–4° (minor)
  (`s2_core_sweep.py`).
- **Sea cable** (`test_sea.step`; still, calm, rough, Bft 8 / 10 / 12 with vessel motion): the hang moves at most
  0.04 m a frame beyond the horn's own move (0408: ≤ 0.3 m), and the horn moves ≤ 0.026 m a frame. Build takes
  0.11–0.17 s. Layback 17.7–22.1 m. No jump of the catenary's start (`s9_sea.py`).
- **Read-back:** at the wound length the path stands at a = 0.00 mm from where the CAD rope leaves, and at r 197.59 mm
  (the CAD rope's 194.64 mm; it rides on layer 3) (`s1_spool_set.py`).
- **Undo / redo in the real app:** consistent. The rope's end meets the cable's start with a 0.00 mm gap.
- **Model update** to the same file: takes the Build off, as the guide says. After Build again: 0.0005 mm from
  before. **Save and reopen:** 0.0005 mm (`s15_update_save.py`).
- **Runs empty / overfills:** both give a Build warning and a status line. The empty cable stays on the anchor
  (r 160.3 mm, a −190 mm) (`s18_empty_full.py`).
- **Tensioner** (`test_tracks.step`): the pads stay 2.00 mm into the cable at every frame, as drawn. The tour check
  is OK (`s19_tracks.py`).
- **Frame cost** (best of 2 × 40 frames): `test_spool` spiral 1.50–1.60 ms (0409: 1.66–2.25); Lebus, built,
  1.35 ms; the public demo 6.0 ms (0409: 7.9), crane drum 486 keys (`s13`, `s16`, `s17`).
- **Window stop per change:** Lebus switch 0.54 s; pitch 0.5 d 0.86 s; r1 1 mm 2.6 s (F7). Importing `test_spool`
  takes 17 s.

### Proposed fix tasks (each file in one task only)

1. **Drum maths** – `core/spool.py` + a new `tests/test_spool_0486.py`. Covers F1 (check each layer against the layer
   below at neighbouring angles, not only the same angle; or smooth the ramps so the true 3D distance stays ≥ d),
   F2 (blend the crossover start and end), F9 (the carousel climb follows the clearance of the turn below), and the
   refusals in `_check` (F3: pitch < d, or wider than the drum; F7: r1 < d/2). Cables lane · **Opus · High**.
   Measure frame cost before and after (0409's known point 4).
2. **Drum settings and words** – `blender/spool.py`, `blender/props.py` (FRSpool only), `blender/ui_spool.py` if a
   line moves. Covers F4 (store the barrel radius, so the first layer follows the diameter; and "Read it again" says
   "the cable is too thick for this drum"), F7 / F8 (sensible minimums: r1 ≥ d/2, fleet warning > 0° or 0 = off),
   F10 (say that the Build was taken off). Cables lane · **Sonnet · Medium**. It edits `props.py`, so it needs a full
   run.
3. **Sea cable lay-down after the let-go** – `blender/paths.py`, `blender/paths_sea.py` if needed, `core/catenary.py`.
   Covers F5: a hang-off that reaches the seabed lays its extra length in a bight no tighter than the smallest bend,
   instead of piling points on one spot. Check it together with 0408's open point 2. Sea lane · **Opus · High**.
4. **A re-bake keeps Build's key prints** – `blender/rebake.py`, `blender/animation.py`. Covers F6. Animation lane
   · **Sonnet · Medium**. It edits `animation.py`, so it needs a full run.

### Open points

- **Vessel motion at Bft 12 moves the horn less than lower sea states** (`test_sea.step`, the horn's largest move
  a frame): Rough 0.026 m, Bft 8 0.025, Bft 10 0.024, **Bft 12 0.017**. A storm should move the vessel at least as
  much as Bft 8. This is not a cable fault (the cable follows the horn: ≤ 0.04 m beyond it), so it belongs to the
  vessel-motion lane: the lead may want to check the table for each sea state.
- **The owner's private cable-lay demo** (Lebus / spiral drums with many layers) was not tested here, and must not be.
  F1 / F2 grow with the number of layers, so his deep drums will show them more than the public test drum (owner's
  check below).
- F5's fold may share a cause with 0408's open point 2. Fix task 3 should look at both.
- Not tested: a flange narrower than one pitch on the real model (core: refused in plain words, "narrower between its
  flanges than one rope"); the public demo's crane drum only for cost.

**What changed:** nothing outside `tasks/`. Added `tasks/0486/` (scripts, `FINDINGS_DRAFT.md`, the picture
`moving_end_fold.png`) and this report.

**Tested and measured:** the 4-core web machine, Blender 5.2.3 as a Python module and the real app under xvfb; the
models named above (public test models and the public demo only).

**Runs:** none. Every push was `[skip ci]` (findings only). Subagents: none.

**Owner's check:** in your private cable-lay demo, select a Lebus drum in 4 Motion > Drums and carousels, wind it
full, and look closely at the outer layers where they cross. Where they cross, do the wraps look sunk into the layer
below, with a kink at the start and end of each crossover? If they do, fix task 1 should come first.
