# DRAFT – lead review · 0403 – Sea S3: the vessel, its wake and the sea cables follow the ocean type

> **Draft – lead review.** Written by prep session P0403 (10 Dec 2026) from `tasks/0403_prep/DESIGN.md`. The lead
> checks it, fills in the owner's answers to the design's questions Q1–Q8 (the ★ answers are assumed below) and turns
> it into `tasks/0403-sea-s3-vessel-cables.md`. Nothing here fixes a version number.

**Who:** worker (subagents allowed, CLAUDE.md 2) · **Status:** open · **Branch:** `task/0403-sea-s3`
**Started by:** lead, (date) – study 0396 S3; 0550 P7 (a) "the ship moves with the real sea" (owner 7 Dec); 0531's open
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

**Owner's answers** (lead fills in; the brief assumes the ★ ones): Q1 (a) Heading = "Waves from" · Q2 (a) sheltered
water still · Q3 (a) growing roll damping · Q4 (a) sailing through waves not here (0312 B) · Q5 (a) the vessel rides
"Height for the picture" · Q6 (a) Custom unchanged · Q7 (a) one Cd 1.2 · Q8 (a) faint trail of a still vessel in a
current.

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
