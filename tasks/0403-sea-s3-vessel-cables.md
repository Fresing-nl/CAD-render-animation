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
