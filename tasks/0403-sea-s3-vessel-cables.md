# 0403 – Sea S3: the vessel, its wake and the sea cables follow the ocean type

**Started by:** lead, 11 Dec 2026 (study 0396 S3; 0550 P7 (a) "the ship moves with the real sea", owner 7 Dec; 0531's open point 4; prep P0403 `tasks/0403_prep/` – DESIGN, `results/`, `proto/`; prototype on `prep/0403-sea-s3`)

## Lead's review (11 Dec 2026) – read first

**The owner's answers (11 Dec 22:5x, DESIGN.md §6) – two differ from the ★, read them first:**
- **Q1** (a) one direction: on an ocean type the vessel's heading **is** the sea's "Waves from" (one value, two places
  to set it).
- **Q2 – NOT the ★. The owner: "depending on vessel size, if it's a large ship or a small boat".** In Harbour / Fjord /
  Lake a **large ship lies practically still, a small boat moves** in the short chop. The prototype's `spec_motion`
  already takes the hull's length (a 64 m hull pitches ~3× the 124 m one), but on the sheltered types it gives ≈ 0 for
  every hull. Make the response follow the size: check what the sheltered types' own rows give a **10 m, 25 m, 60 m and
  124 m** hull; if a small boat gets nothing because the types' short chop is missing from their rows, add what is
  missing (in the type's own rows – no extra swell). Aim: the 124 m ship ≤ ~0.05° roll / a few cm heave in Harbour; a
  10 m boat a visible, calm movement (a few degrees roll, ~0.1 m heave – say the numbers you get and why they are
  plausible). A table per type × hull size in the report, and a short clip or two stills of both in the harbour for
  the owner. Open-sea types are unchanged by this.
- **Q3** (a) roll damping grows with the roll: Storm ~11–12°, Severe North Sea storm ~17° in a beam sea.
- **Q4** (a) sailing ahead through waves (encounter frequency): not here – with 0312's vessel physics (B).
- **Q5** (a) with "Height for the picture" the vessel rides the scaled waves.
- **Q6** (a) old projects (Custom: Calm / Rough / From the wind) move exactly as before.
- **Q7** (a) one drag number for every cable (Cd 1.2) – no new field.
- **Q8 – (a) with an addition. The owner: "allowing the user to adjust the speed but keeping the standard 0.5".** A still
  vessel in a current shows a faint trail **from a speed the user can set – "Trail from current", standard 0.5 m/s**,
  in Vessel at work's More fold. That is **one new saved field** (new name, default 0.5, `fields.json` refreshed; the
  draft's "no new saved data" changes accordingly): a tooltip, its guide line, a test that 0.5 gives today's draft
  behaviour and that a higher value hides the trail.

**Can start now** (0405 merged; the Sea lane is free). Subagents as in the Design table below (pieces B, C, D after A).

**Running beside it (11 Dec 22:4x):**
- **0532c** (briefed at the same time) changes `blender/paths_sea.py` (`_Arrive`) and the grip parts of
  `blender/paths.py`; this task owns `current(scene)`, the lean words line, the chute warning and `water_key`. Whoever
  merges second merges `main` first and runs both sea-cable test files.
- `blender/surroundings.py` (the legacy swell and the sea key only) – **0637** (running) changes the halls in it;
  different functions.
- `blender/web3d_env.py` is a Web 3D lane file: no running task in it.

**For every piece (lead, 11 Dec):**
- **Wave 0 is in** (0585c .451, 0585d3 .452, 0585e .454, 0585d1 .468; 0585d2 queued 11 Dec 22:04): a tour stop goes
  in its own `blender/tour_sets/<set>.py`; a PC-check line in `pccheck/lines/<area>.py`; function entries in
  `core/functions/<family>.py` once 0585d2 has merged (before that in `core/functions.py`); classes by a `CLASSES` tuple
  (`blender/registry.py` finds the module); a new operator declares `fr_client_view` / `fr_form` on its class (0585c)
  instead of a line in `lock.ALLOWED` / `form_window.WINDOWS`. Where the draft below names `tour.py`,
  `pccheck/checks.py`, `core/functions.py`, `__init__.py`'s module chain or `lock.ALLOWED`, read it as these.
- **Re-check every name on `main` at the start:** the prep read 0.2.448 – 0.2.450; .451 – .468 have merged since.
- **The prep branch** is read with `git show origin/<prep branch>:<file>` – take what the draft names; never merge it.
- **CI (11 Dec, task 0653):** GitHub runs about 90–95 jobs at once (not Enterprise's 500); a full run is ~129 jobs and
  waits behind the others. Work with lane runs; push `[full run]` once, when the work is done.
- **The claim:** `git fetch origin && git merge origin/main` first (so you run the newest `tools/ci_status.py`), then
  `python3 tools/ci_status.py --claim --when-free` – never `--claim` alone (0584b's queue; on 11 Dec a branch older than
  0584b claimed past the queue with its old copy of the tool).
- **Saved data:** before the baseline only new fields under new names, enum items at the end with explicit numbers;
  refresh `tests/data/compat/fields.json` after merging `main` (others add fields too).

---

*Below: the prep's brief, checked by the lead. Where it differs from the review above, the review wins.*

**Who:** worker (subagents allowed, CLAUDE.md 2) · **Status:** open · **Branch:** `task/0403-sea-s3`
**Started by:** lead, 11 Dec 2026 – study 0396 S3; 0550 P7 (a) "the ship moves with the real sea" (owner 7 Dec); 0531's open
point 4 · **Model:** Opus · effort High (pieces: see Design) · **Lane:** Sea
**Area:** `core/vessel_motion.py`, `core/sea.py` (two helpers), `blender/sea_settings.py` (bow turn),
`blender/vessel_motion.py`, `blender/ui_vessel_motion.py`, `blender/web3d_env.py` (its vessel's channels only – Web 3D
lane file), `core/catenary.py`, `blender/paths_sea.py`, `blender/paths.py` (`water_key` only), `core/vessel_work.py`,
`blender/vessel_work.py`, `blender/surroundings.py` (the legacy swell and the sea key only), PC check, test tour,
function list, guide.
**Take from the prep branch** `prep/0403-sea-s3`: `core/vessel_motion.py`'s block "task 0403 (prep prototype)"
(`ROLL_GROWTH`, `SPEC_GAINS`, `raw_rows`, `two_sigma`, `spec_motion`, `spec_gains`, `_sea_of`) and
`tests/test_vessel_motion_spec.py` (9 tests). The prep's scripts in `tasks/0403_prep/proto/` hold the cable-in-a-current
maths (`cable_current.py`: closed form `shape`, honest RK4 `shoot`, Newton `solve_honest`) – port, don't import.

## Goal

Pick an ocean type and the vessel moves with *that* sea – a storm rolls and heaves it, a harbour leaves it still, its
swell rocks it, the current's Doppler is in it; the sea cables lean in the type's current; the wake and the Kelvin
waves drift with it. Old projects (Calm / Rough / From the wind) move exactly as before.

## Background

Read `tasks/0403_prep/DESIGN.md` first (the numbers, the maths, the interfaces, the risks). In short:
- Today: vessel motion = two fixed tables + an own 8-wave swell, read from the legacy 28 rows; an ocean type is ignored
  and its sea gets the legacy swell *added*; cables hang in still water; the wake never reads the current; a type's
  directions do not turn with a bow at +x.
- Prep measured: one fixed set of hull gains gives both of today's tables back on the 124 m hull; with a roll damping
  that grows with the roll, the 11 types give 0 (harbour) … 17° roll / 5.7 m heave (Severe North Sea storm, beam sea);
  a current of 0.6 m/s leans a Ø200 cable's span 1.7 m sideways across the lay, 1 m/s 4.4 m; RK4 in 20 steps is exact
  to < 1 mm; the rig costs 0.5 ms a frame change at 20–64 terms a channel.

**Owner's answers (11 Dec 2026):** Q1, Q3 – Q7 (a) as written below; **Q2 and Q8 differ from the ★ – see the
Lead's review above** (in sheltered water a small boat moves and a large ship lies still; the still vessel's trail
starts at a speed the user sets, standard 0.5 m/s – one new saved field).

## Design (subagents – CLAUDE.md 2; commit this section on the branch before spawning)

| Piece | Owns | Model · effort |
| --- | --- | --- |
| A – API (the worker itself, first) | `core/sea.py` `turned`, `motion_key`; `core/vessel_motion.py` (prototype + `Settings.sea`, `key`, `HEADING_DEG`); `blender/sea_settings.py` (`spec` turned by `bow_az − 180`, cache key) | Opus · High |
| B – vessel motion in the app | `blender/vessel_motion.py` (`_sea_rows`, `swell_rows` / `swell_key` empty on a Spec, `core_settings` + `sea`, `motion`, header / words), `blender/ui_vessel_motion.py` (Heading row ↔ "Waves from" on a type), `blender/web3d_env.py` (the page's vessel = `vessel_motion.motion`) | Opus · Medium |
| C – cables in a current | `core/catenary.py` (`drag_k`, `lean_shape`, `hang_current`, `hang_off_steady(current=, drag_k=)` vectorised over moments, one moment on plain floats), `blender/paths_sea.py` (`current(scene)`, the lean words line, the chute warning above 10°), new `tests/test_catenary_current.py` | Opus · High |
| D – wake in a current | `core/vessel_work.py` (`water_frame`, `turned_stern`, jets sheared by the current, a still vessel's faint trail ≥ 0.5 m/s), `blender/vessel_work.py` (nodes: −W from the speed channel and the current constant, Normalize – no new driver), new `tests/test_vessel_work_current.py` | Opus · Medium |
| Worker, after B–D | `blender/surroundings.py` (sea key `cur` with Vessel at work; nothing else), `blender/paths.py` `water_key` + current, PC check, tour, functions, guide, CHANGELOG | – |
| Independent tester | tests from DESIGN.md, written by an agent that wrote none of the code | Sonnet · Medium |

B, C, D share no file; at most 3 at a time. Each subagent's brief starts "`git merge task/0403-sea-s3` in your worktree
first".

### Worker's plan (11 Dec 2026, on the branch before spawning)

- **A (done by the worker, commit "piece A"):** `core/sea.turned`, `core/sea.motion_key` (`MOTION_FIELDS`),
  `core/vessel_motion` – the prototype + `natural_periods` (Q2: roll period x sqrt(beam / 28 m) below 28 m, pitch
  period x sqrt(length / 60 m) below 60 m, hulls down to 5 x 2 m – `SPEC_MIN`), `Settings.sea`, `key` (+ `|sea<hash>|v3`
  only on a type), `HEADING_DEG`, `heading_of_deg`; `blender/sea_settings.spec` turned by `bow_az - 180` (cache key +
  bow); `surroundings._need_bow` true on a type (the bow is read from the hull).
- **B (worker):** `blender/vessel_motion.py`, `ui_vessel_motion.py`, `web3d_env.py` (its vessel only).
- **C (subagent, worktree):** `core/catenary.py`, `blender/paths_sea.py`, new `tests/test_catenary_current.py`.
  `paths_sea.current(scene)` = `core.sea.current_vector(surroundings.sea_spec(scene.fresing))` (world x / y, the Spec is
  already turned to the bow), None for Custom or 0.
- **D (subagent, worktree):** `core/vessel_work.py`, `blender/vessel_work.py`, new `tests/test_vessel_work_current.py`;
  also `vessel_work.current_uv(scene)` (the current in the vessel frame) and a node helper for the trail's drift that
  the worker wires into `surroundings._wake_shader` (surroundings stays the worker's).
- **Worker after B–D:** surroundings (sea key, the wake wiring), `paths.water_key`, PC check, tour, functions, guide.

## Done when

- [ ] **Custom unchanged:** a project on Calm / Rough / From the wind gets the same rig key, the same terms and the same
      cable shapes as on `main` (tests: key string equal, `core.motion` terms equal, `test_vessel_motion.py`,
      `test_catenary*.py`, `test_paths_sea*.py`, `test_sea_after_build.py` untouched and green).
- [ ] **A type moves the vessel by its own rows:** `spec_motion` on `own_waves(s)`; no legacy swell in a type's drawn sea
      (test: the sea's Geometry Nodes rows = the Spec's 64 with vessel motion on); the prep's 9 tests pass; test ranges
      per type from the prep's table ±15 % (North Sea, Atlantic beam, Storm, Severe storm beam ≤ 25°, Harbour ≈ 0).
- [ ] **The vessel rides the drawn water:** the rig's heave vs `Drawn.height` averaged over the waterline rectangle
      within 10 % rms over 2 minutes on North Sea and Storm (bpy test).
- [ ] **One direction:** the Heading row on a type shows / sets "Waves from" (Head 0 … Following 180, "own angle"
      otherwise); bow +x and −x give the same sea and the same motion seen from the vessel (test).
- [ ] **Re-bakes:** changing the type, Hs, Tp, "Waves from", swell or current rebuilds the rig and re-bakes the sea
      cables / hoses / riding cameras of a built animation once (`rebake.gathered`); foam, colours, ripples, fade,
      quality rebuild nothing (test with a counter). Typing Hs on the stress model: no slower than 0554's 0.89 s + the
      rig (measure, real app or bpy, say which).
- [ ] **Cables in a current:** current 0 = today bit for bit; with a current the solver lands the span on the leave
      point within 1 mm, agrees with the prep's honest numbers (0.6 m/s across: 1.7 m sideways ± 0.1; with the lay
      −1.18 m ± 0.1), and a Build of the public demo's cable (Custom sea → no current) is unchanged; a test project on
      North Sea with its 0.6 m/s current builds; Build time with a current measured (expected ≤ 1 s extra per 1,500
      frames); live posing measured (≤ 30 ms a moment, else the closed form while dragging – say so in the guide).
- [ ] **Wake in a current:** trail along −W, Kelvin at the speed through the water, turned with it; current 0 = today's
      pictures (test on the node values / `core` functions); a still vessel in ≥ 0.5 m/s shows a faint trail.
- [ ] **PC check:** new Full line `scene.vessel_on_type` ("Vessel motion: ocean types – roll / heave grow with the sea";
      Harbour ≈ still, North Sea ~2°, Severe storm beam 12–22°; the ms of the rig build) and `motion.sea_cable_current`
      (the span's lean, solve ms); `MIN_LINES_FULL` raised. Heavy: none (the rig's size does not grow with the model).
- [ ] **Test tour:** stop `vessel_type` in set "vessel" (North Sea, Bow quarter, `animation`, check = roll range), set
      `changed=`, `MIN_LINES_TOUR` / `MIN_CHECKS["tour"]` raised; `tests/test_tour_clash.py` for "vessel" still 0
      clashes.
- [ ] **Function list / guide:** `core/functions.py` entry for vessel motion `changed=`; a new entry for the cable's
      current (anchor `sea-current`); `docs/USER-GUIDE.md` Vessel motion (what a type does, the heading = "Waves from",
      the Custom note), Cables into the sea (the current's lean, the chute warning), Vessel at work (the drifting
      wake); `docs/SEARCH-WORDS.md` ("current", "drift", "lean"); a question in `tests/data/guide_questions.json`.
- [ ] **Pictures for the owner:** the demo vessel (public ship) on North Sea / Atlantic beam / Severe storm, frame 1 and a
      12 s clip each (Draft); the wake laying at 0.3 kn in the North Sea current (from the bow, and across); one sea
      cable with 0 / 0.6 / 1.0 m/s across. In `tasks/img/0403-*`.
- [ ] Independent tester's tests in (DESIGN's interfaces), its findings fixed by their author.
- [ ] Report filled in (runs, what each subagent did).

## Not in this task

- Sailing through waves (encounter frequency), real RAOs / hull physics, floaters, green water: 0312's B (Q4).
- The 3D page's sea (S7 = 0407) – only its vessel's channels change here.
- The fine sea's tiles (0404), the sea round the camera (0405), one bigger wave (0406): untouched.
- Waves' orbital motion on cables; a current varying with depth; tide changing in time.
- Old projects' motion (Custom): unchanged by rule (Q6).
- The private cable-lay kit (Private vessel: no) – its sea is Custom; say in the report that nothing in `kit.json`
  `uses` was renamed.

---

## Report (filled in by the chat that did the task)

**What changed** (branch `task/0403-sea-s3`)
- **The vessel on an ocean type** (`core/vessel_motion.spec_motion`, `blender/vessel_motion.py`): the rig moves by the
  type's own 64 rows (no legacy swell added), scaled waves with "Height for the picture" (Q5), roll damping growing with
  the roll (Q3, ζ = 0.03 + 1.0 · 2σ), no encounter frequency (Q4). Gains roll 0.727 / pitch 0.473 from the prep's
  reference sea, heave 1.0 (the rig rides the drawn water; the mean set-down of the crest push is taken off, `set_down`).
  **Q2 – hull size:** natural periods follow the hull (roll × √(beam/28), pitch × √(length/60), each ≤ 1) and the size
  is clamped at 5 × 2 m on a type (was 20 × 8). The rig key gets `|sea<motion_key>|v3` only on a type – Custom keys,
  terms and cables are the same strings as on `main` (Q6). `core/sea.motion_key` = a hash of what moves things (Hs, Tp,
  γ, direction, spread, swells, depth, current, seed, height scale, chop).
- **One direction (Q1):** on a type the panel's Heading row is the sea's **Waves from** (`fresing.vessel_waves_from`,
  Head … Following or "Own angle N°"); the sea is turned to the bow (`core/sea.turned`, `sea_settings._spec`), so bow
  +x and −x give the same sea and motion seen from the vessel. Projects whose bow points to +x see their type's sea
  turned by 180° once (it was drawn for a bow at −x).
- **Cables in a current** (piece C, `core/catenary.hang_current`, `paths_sea.current`): Morison drag on the part of the
  current across the cable (Cd 1.2 fixed, Q7), RK4 span from the touch-down in 20 steps, Newton from the closed form; a
  current too strong to touch down is drawn at the share the cable can hang in. The cable's box says it ("Current 0.6
  m/s across the lay: the span leans 1.7 m to port"); more than 10° off the hang-off wheel's plane warns. Current 0 or
  Custom: today's code path, bit for bit. `paths.water_key` carries the current (only on a type with one).
- **Wake in a current** (piece D, `core/vessel_work.water_frame` …, `vessel_work.drift_nodes` wired into
  `surroundings._wake_shader`): trail, Kelvin waves and jets along W = U − V at the speed through the water; a still
  vessel shows a faint trail from **Trail from** on (Vessel at work > More, standard 0.5 m/s – Q8, the one new saved
  field `FRVesselWork.trail_from`, kind choice in `fields.json`). No current: the nodes of before.
- PC check: `scene.vessel_on_type`, `motion.sea_cable_current`. Tour: stop `vessel_type` (set "vessel", changed).
  Functions: `offshore.vessel_motion` changed, new `offshore.sea_current` (anchor `sea-current`); guide sections
  `vessel-on-type`, `sea-current`, `vessel-work-current` (the last two reading anchors in `READING`), SEARCH-WORDS, two
  guide questions; pictures `panel_5_vessel_motion.png`, `panel_5_vessel_work.png`.

**Measured** (4-core web machine)
- Q2 table, roll° / pitch° / heave m, waves from the bow quarter (45°):

  | Type | 10 × 3.5 m | 25 × 7 m | 60 × 15 m | 124 × 28 m |
  | --- | --- | --- | --- | --- |
  | Harbour | 0.97 / 0.32 / 0.051 | 0.45 / 0.26 / 0.035 | 0.09 / 0.04 / 0.015 | 0.01 / 0.01 / 0.006 |
  | Harbour, beam | 0.67 / 0.34 / 0.052 | 1.05 / 0.21 / 0.042 | 0.16 / 0.07 / 0.015 | 0.02 / 0.01 / 0.006 |
  | Fjord / Lake | ≤ 0.06° / 4 mm · ≤ 0.17° / 1 cm | ≈ 0 | ≈ 0 | ≈ 0 |
  | North Sea (124 m) | | | | 2.07 / 0.67 / 0.38 |
  | Severe storm (124 m) | | | | 10.6 / 6.0 / 4.35 (beam: ±13.7° roll, ±5.8 m heave) |

  A small boat in the harbour rolls ~1°, heaves ~5 cm – its own roll at ~3.9 s; the harbour's waves (Hs 0.12 m, Tp
  1.1 s chop + 0.08 m of 6 s swell) average out over 10 m, and heave cannot exceed the water's. "A few degrees" would
  need larger waves entering the harbour – the types were not changed (owner's choice).
- Rig heave vs `Drawn.height` over the waterline (97 × 23 points, 2 min): North Sea 7.0 % rms, Storm 9.3 %.
- Typing Hs with the vessel on (bpy, the demo project, 1,028 objects, machine busy rendering): 1.77 s vessel off; the
  rig adds 0.16 s; on a built animation the cables' re-bake follows as a job (10 s on the demo's 1,490 frames; in the
  app with progress + Cancel, as for a Custom sea change since 0160). **Not measured on the 11k stress model** (0552's
  driver needs the prepared big projects): the rig adds a few Child Of constraints on the model roots, not per part.
- Cables: 0.6 m/s across 1.68 m sideways (closed form 1.688), 1.0 m/s 4.29 m; with the lay −1.18 m; landing within
  1e-6 m; RK4 20 vs 400 steps < 1 mm. Build 1,500 moments +0.4–0.56 s; one moment 18–26 ms in a current (4–15 still) –
  under 30 ms, so the honest hang is used while dragging too (no closed form). PC check on `test_sea.step` (201
  frames): Build 0.25 s still, 0.48 s in the North Sea current; leans 0.93 m with the current across the lay.
- Wake: laying at 0.3 kn in 0.6 m/s across → the trail 76° off the stern line, 1.2 kn through the water.

**Tests:** new `test_vessel_motion_spec.py` (prep + 15), `test_vessel_motion_types.py` (6, bpy), `test_catenary_current.py`
(25), `test_vessel_work_current.py` (28), `test_sea_s3_independent.py` (77, the independent tester). Locally green:
those, `test_vessel_motion`, `test_sea*`, `test_web3d_sea_vessel_blender`, `test_catenary*`, `test_paths_sea*`,
`test_sea_after_build`, `test_vessel_work*`, `test_functions`, `test_user_guide`, `test_compat_fields`,
`test_tour_versions`, `test_tour -k vessel`, `test_tour_clash -k vessel` (0 clashes). PC check lines run with the bpy
module: both OK.

**Fixed after the first full run (red, run 48897486955):** the sea numbers of a cable went into its ID property as
NumPy arrays (`test_idprops` refuses that) – plain values now; the three split dumps (tour / functions / PC check)
written again; and a real fault the hull-foam tests found: a still vessel in a current ≥ 0.5 m/s gave the wake its own
part of the sea's key, so a type change rebuilt the whole surroundings (the piles re-counted as floating) instead of the
sea's in-place update – the wake's current is now its own key (`wcur`) that the in-place update follows.

**Pictures** (`tasks/img/`, Draft): `0403-01-north-sea-bow.jpg`, `-02-atlantic-beam.jpg`, `-03-severe-storm-beam.jpg`
(frame 1) and their 4 s clips `0403-04*.mp4` (96 frames, the public demo ship); harbour `0403-05-harbour-124m-clip.mp4`
and `0403-06-harbour-size-10m-clip.mp4` (the same ship with the panel's size set to 10 × 3.5 m – its motion is a small
boat's, its picture still the ship); wake `0403-07` (current from the bow) / `0403-08` (across: the trail drifts off the
stern line); `0403-09-cable-current-chart.png` = the app's solver for the brief's cable at 0 / 0.6 / 1.0 m/s across
(side view and seen along the lay), `0403-10-cable-current-06.jpg` = the test_sea vessel in 0.6 m/s (the cable hangs
under the water, not visible from above – hence the chart). Clips are 4 s, not 12 s (each costs ~10 min to render
here).

**Subagents:** piece C (cables in a current, Opus, worktree: `core/catenary.py`, `blender/paths_sea.py`, its test
file); piece D (wake in a current, Opus, worktree: `core/vessel_work.py`, `blender/vessel_work.py`, its test file);
the independent tester (Sonnet, wrote `tests/test_sea_s3_independent.py` from the brief / DESIGN): 77 tests, one real
fault – Chop changed the crest push and so the mean water level the hull rides on (up to 22 cm on Storm), but not the
motion key; fixed by the author (chop in `MOTION_FIELDS`). The worker wired D into `surroundings`, C's line into
`ui_paths`, and wrote pieces A / B, the PC check, tour, functions, guide.

**Runs:** four full runs, one catch-up (re-run once) and one docs run. Full 1 red (the faults above), full 2 red (the favourites bar's short
name was 45 characters, max 18 – now "Cable current"; two PC-check lines had `since` above the branch's version), full 3
green (48915416367). Version claim 0.2.479 (queued ~6 h behind seven tasks). The catch-up after merging main
(48943942946) went red twice in `ui_test_faces.py`, the same way after a re-run: run after `ui_test_paint_undo.py` in
the same piece, the import of the same model came from the cache and left no undo step, so its third Ctrl+Z went back
to before the import. Main's own code fails the same pair the same way (checked locally); this run was the first to
pack them together. Fixed in the test (an undo step "Ready" after its set-up, as paint-undo has) → full run 4.
`ui_test_lifting_multi.py` failed once locally (beam 17 mm off) while the machine was busy, then passed 3 x here
and 2 x on GitHub: a possible flaky check, not touched.
Full run 4 (48946806655) green → `main` fast-forwarded; `main` had moved by queue-file commits only, and my merge of
them carried `[skip ci]`, so GitHub started no run on `main` for the fast-forward: the release came from this report
push (CLAUDE.md, TASKS.md, task file: a docs run, then the release jobs). Lesson in CLAUDE.md section 8.

**Private demo kit:** nothing in `kit.json` `uses` was renamed; every new argument is an optional keyword defaulting
to today's behaviour, and the kit's sea is Custom (no current, motion as before).

**Open points**
- `tools/guide_screens.py` refuses every side-panel picture as "nearly empty" on the web machine (also pictures not
  touched here); the two pictures were looked at and kept with `GUIDE_KEEP_WRONG=1`.
- The trail turns about the stern only: a still vessel in a current from astern draws its faint trail forward along
  the hull. The bow wave / hull foam still use the speed over the ground.
- The Kelvin wedge is drawn only while the vessel sails ahead (a still hull in a current gets none – a few mm high).
