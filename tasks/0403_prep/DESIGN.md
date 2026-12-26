# Prep 0403 – Sea S3: vessel motion, Vessel at work and the sea cables on the new sea – DESIGN

**Prep session:** worker, Claude Code on the web, 10 Dec 2026, on `main` at 0.2.448. Prototype branch
`prep/0403-sea-s3` (core maths + tests, never merged). Read: study 0396 (S3 row, F hand-over), 0401's report (S3
notes), 0402 (types, directions), 0404 / 0405 (what S3 must not undo), 0531's open point 4, 0550 P7 (a), the code below.
One read-only subagent mapped the cables' re-bake and the call sites (its findings are in sections 1 and 4).

**In one line:** today the vessel moves by two fixed tables (Calm / Rough) on a swell of its own, the cables hang in
still water and the wake ignores the current. An ocean type reaches none of them (0531 point 4: "Severe North Sea
storm" moves the vessel as Calm). 0403 makes all three read the sea's one description (`core/sea.Spec`, task 0401).

---

## 1. Where it stands (measured / read, 10 Dec)

| Reader | Reads today | What is wrong on an ocean type |
| --- | --- | --- |
| Vessel motion (`blender/vessel_motion.py` `_sea_waves`, `core_settings`) | `surroundings._waves(sea_state)` – the 28 legacy rows of Calm / Rough / From the wind – **plus its own 8-wave swell** (`core.swell`), each channel scaled to a fixed table (`TARGETS`) | an ocean type is ignored (rig key `core.key` has no Spec); with a type the legacy swell is still *added to the drawn sea* (`surroundings._make_sea`: `own + swell_rows`), so a type with vessel motion on shows two swells |
| The 3D page's vessel (`blender/web3d_env.py:163–208`) | the same legacy rows + swell | same |
| Sea cables (`paths_sea.solve` → `_hang_of` → `core/catenary.hang_off_steady` / `hang_off`) | the flat water level (`waterline`), the depth (`depth`), wet weight (`weight`: typed, else 38 kg/m at Ø200) | no current, no drag anywhere (`catenary.py`, `paths_sea.py`, `core/paths.py`) |
| Their re-bake (`vessel_motion.follow` → `paths.motion_changed`, key `motion_key` + `paths.water_key`) | rig key + water level + depth | changing the ocean type re-bakes nothing unless the depth changed (`sea_settings._refresh` → `paths_sea.water_changed`) |
| Wake / Kelvin / bow wave / jets (`core/vessel_work.py`, `blender/vessel_work.py`, `core/sea.wake`) | the vessel's speed (`fr_vw_ahead`, `speed_now`), in the vessel frame | the current is never read: the trail always runs straight aft, the Kelvin wedge is drawn at the speed over ground |
| Directions of a type (`core/sea_types.spec_of`) | "Waves from" seen from a vessel whose bow is at **-x** | **gap found:** with Bow = +x (Weather & time > Bow, or read from the hull, task 0125) the Spec is not turned – "from the bow" draws the waves from astern. The legacy swell does turn (`swell(…, bow_az)`). |

**Prototype numbers** (4-core web machine, plain Python + NumPy; `results/*.json`, scripts in `proto/`):

- Today's per-state scale factors on the 124 × 28 m reference hull are close to one set
  (`proto/motion_spec.py`): roll 0.63 / 0.50, pitch 0.64 / 0.47, heave 0.97 / 0.89 (Calm / Rough). **One fixed set of
  gains (Rough's) gives both tables back** (Calm roll 0.98° – the table's 1.0–1.5° within 5 %, pitch 0.33°, heave 0.28 m;
  Rough exactly). So `core/vessel_motion.raw` is already a sound linear response; the tables only calibrate it.
- With fixed gains on the 11 types (from the bow quarter) the motion grows with Hs by itself – but the **lightly damped
  roll (ζ 0.03) overshoots in storms**: Storm 19.7°, Severe North Sea storm 33.9° in a beam sea
  (`results/motion_types.json`).
- **Roll damping that grows with the roll** (ζ = 0.03 + 1.0 × the roll's 2σ in rad; equivalent linear damping of bilge
  keels and eddies, ITTC 7.5-02-07-04.5) keeps both tables and brings the storms into reason
  (`proto/roll_damping.py`, `results/roll_damping.json`; growth 0.5 / 1.0 / 1.5 compared – 1.0 picked):

| Ocean type (124 × 28 m) | Hs m | head sea roll° / pitch° / heave m | bow quarter | beam sea | 64 × 16 m, bow quarter |
| --- | --- | --- | --- | --- | --- |
| North Sea | 2.0 | 1.2 / 0.47 / 0.27 | 2.1 / 0.67 / 0.38 | 2.2 / 0.88 / 0.52 | 2.8 / 1.89 / 0.65 |
| Atlantic swell | 2.8 | 2.2 / 1.14 / 0.93 | 3.2 / 1.22 / 1.09 | 5.5 / 0.99 / 1.27 | 4.0 / 2.01 / 1.36 |
| Baltic | 1.4 | 0.1 / 0.13 / 0.07 | 0.3 / 0.18 / 0.16 | 0.4 / 0.20 / 0.13 | 0.5 / 0.57 / 0.24 |
| Harbour / Fjord / Lake | ≤ 0.14 | ≤ 0.01 everywhere | | | ≤ 0.04 |
| Tropical | 1.4 | 1.0 / 0.50 / 0.20 | 1.0 / 0.55 / 0.23 | 4.0 / 0.44 / 0.54 | 2.1 / 1.25 / 0.53 |
| Storm | 6.5 | 5.8 / 3.91 / 1.49 | 10.9 / 2.89 / 1.96 | 12.1 / 3.34 / 3.15 | 11.1 / 6.08 / 2.85 |
| Severe North Sea storm | 11.4 | 10.9 / 6.61 / 5.04 | 10.6 / 5.99 / 4.35 | 17.3 / 4.94 / 5.69 | 12.1 / 10.20 / 4.86 |
| Glassy swell | 1.4 | 0.8 / 0.67 / 0.46 | 3.2 / 0.63 / 0.70 | 4.2 / 0.26 / 0.82 | 3.8 / 0.88 / 0.83 |
| Shallow coast | 1.7 | 1.2 / 0.27 / 0.15 | 1.7 / 0.29 / 0.17 | 1.1 / 0.25 / 0.13 | 2.5 / 1.03 / 0.33 |

  (Peaks over 10 minutes, `results/types_table.json`. These are the prototype's numbers, not a check against a real
  vessel: the brief asks the worker to set test ranges from them. The motion of a type takes 7–10 ms to work out.)
- A type's rows give 23–44 sine terms per channel after `trimmed()` (legacy Rough: 12–20). The rig's built-in sine
  modifiers cost **0.50–0.54 ms a frame change for 20, 40 or 64 terms per channel** (bpy module, 200 riders;
  `proto/rig_cost.py`, `results/rig_cost.json`) – no difference.
- **Cables in a current** (`proto/cable_current.py`, `results/cable_current.json`; Ø 200 mm, 38 kg/m in water, 35 m of
  water, chute 6 m over it, 60 m layback in still water; drag ½ ρ Cd D U², Cd 1.2):

| Current | Lean of the load | Across the lay: span sideways / touch-down moves | With the lay: touch-down moves | Against: touch-down moves |
| --- | --- | --- | --- | --- |
| 0.3 m/s | 1.7° | 0.4 m / -0.02 m | -0.30 m | +0.31 m |
| 0.6 m/s (North Sea) | 6.8° | 1.7 m / -0.28 m | -1.18 m | +1.27 m |
| 1.0 m/s (Severe storm) | 18.3° | 4.4 m / -1.8 m | -3.1 m | +3.7 m |
| 1.5 m/s | 36.6° | 8.9 m / -6.3 m | -6.4 m | -0.3 m (the span bows) |

  (Numbers are the honest model's – only the part of the current *across* the cable drags. A closed form that takes
  the whole current as across – a catenary under a tilted load, exact for such a load – is within 0.1 m across the lay
  at ≤ 0.6 m/s but **overshoots with / against the lay by 30–50 %** (-4.3 vs -3.1 m at 1 m/s), because the lower span
  lies nearly along the current.) The honest hang: Newton on (tension, its direction on the bed, touch-down) with the
  span integrated by RK4 – **20 steps agree with 400 to under 1 mm**, 2–5 Newton steps from the closed form's answer,
  50–115 ms a moment in plain Python loops (to be vectorised over moments at Build; see risks).

## 2. The design

### 2a. Vessel motion on a Spec (`core/vessel_motion.py` – prototype on the branch)

- **Two paths, chosen by `surroundings.sea_spec(s)`:**
  - **None (type Custom = Calm / Rough / From the wind):** exactly today's `core.motion` with its tables and its added
    swell. Old projects move as before; the rig key `core.key` stays byte-for-byte the same, so an old rig is **not**
    rebuilt on load. (0531's point 4 – From the wind held at Rough above Bft 6 – stays for Custom; the fix is "pick an
    ocean type".)
  - **A Spec:** `spec_motion(rows, length, beam, centre, roll_period, strength) -> (Motion, zeta)` on the Spec's own
    rows (`surroundings.own_waves(s)` – the rows the sea draws, with their ω): `raw_rows` = `raw` with each row's own
    ω (depth and the current's Doppler come in by themselves; 5-number rows = deep water), times **`SPEC_GAINS`**
    (roll 0.727, pitch 0.473, heave 0.892 – `spec_gains()` shows how they were found: today's Rough on the reference
    hull at Bow quarter scaled to its table), roll damping **ζ = 0.03 + `ROLL_GROWTH` (1.0) × roll 2σ** by fixed-point
    steps (≤ 30, ~10 ms). No table, no added swell: the type's own swells move the vessel, the vessel's size matters
    (a 64 m hull pitches ~3× the 124 m one), Strength (0–200 %) stays.
- **No swell of vessel motion on a Spec:** `vessel_motion.swell_rows(s)` / `swell_key(s)` return `[]` / `""` when
  `sea_spec(s)` is not None (the type's swells are already in its rows). Today's double swell goes.
- **Heading = the sea's "Waves from"** (owner question Q1, recommended (a)): on a Spec there is one direction, the type's
  "Waves from". Vessel motion's Heading row (already labelled "Waves from", `ui_vessel_motion.py:71`) shows and sets
  that value (Head 0°, Bow quarter 45°, Beam 90°, Stern quarter 135°, Following 180°; "(own angle)" when it is another
  value) – no second saved direction, no new field. Custom keeps its own `heading`.
- **The bow:** `sea_settings.spec(scene)` turns the Spec by `bow_az - 180°` (wind sea, both swells, the current:
  new helper `core/sea.turned(spec, degrees)`), so "Waves from 0°" is on the bow whichever way the bow points. This
  changes the **drawn** sea of a project whose bow is +x *and* that uses an ocean type (before the baseline: fine; one
  CHANGELOG line). `sea_settings._spec`'s cache key gains the bow.
- **The rig key:** `core.Settings` gets `sea: str = ""` – a short hash of the **motion part** of the Spec
  (`core/sea.motion_key(spec)`: hs, tp, gamma, toward, spread, swells, depth, current, seed, height_scale – *not*
  chop, ripples, foam, colours, foam fade, quality, which move nothing). `core.key` appends `|sea<hash>` only when it
  is set and puts `KEY_VERSION` 3 into that part only, so Custom's keys stay. A foam or colour change then rebuilds no
  rig and re-bakes no cable.
- **Height for the picture** (`height_scale`, a look) is in the rows, so the vessel rides the waves as drawn (Q5,
  recommended (a): else the scaled waves run through the deck).
- **The crest push (chop)** is left out of the motion: the hull averages over 28–124 m; the push changes a long wave's
  drawn height under the hull by millimetres (0401: `Drawn.height`). The brief asks for one check: the rig's heave vs the
  drawn sea averaged over the waterline rectangle (`Drawn.height` on a grid) within 10 % rms on North Sea and Storm.
- **The panel:** header `North Sea · roll ±2.1°`; the words line as today; Sea row shows `sea_settings.short` (already);
  the "until a later version" sentence (0402) goes. Custom: as today.
- **The 3D page** (`web3d_env.py` 163–208, Web 3D lane file): the page's vessel takes the same `vessel_motion.motion
  (scene)` (Blender side) instead of building its own from `_waves` – one function, so app and page agree. S7 (0407)
  changes the page's *sea*; this is only its vessel's three channels (no `PAGE_FORMAT` change: same channel data).

### 2b. Sea cables in a current (`core/catenary.py`, `blender/paths_sea.py`, `blender/paths.py`)

- **Load:** weight w (N/m in water, as today) down and the current's normal drag ½ ρ Cd D |Uₙ| Uₙ (ρ 1025, **Cd 1.2
  fixed** – Q7; D = the cable's Ø), Uₙ = the current's part across the cable at that point. Uniform over depth (the
  Spec's current is uniform). Waves' orbital motion: none (a static hang per moment, as today).
- **New in core:** `catenary.hang_current(top, start, aft, bottom_z, length, w, drag_k, current, …)` – unknowns
  (tension H₀, its direction β on the bed, the suspended length), equations: the span's top lands on the leave point
  (3); span = RK4 in 20 steps from the touch-down; start = the closed form (`lean_shape`, exact for a uniform load,
  `proto/cable_current.py`); 2–5 Newton steps. Returns the same dict as `hang` plus `beta` (for the cable row's words).
  Vectorised over moments for `hang_off_steady` (all frames at once: ~(Newton 5 × Jacobian 4) × 20 RK4 steps × 4 ≈
  1,600 NumPy calls on arrays of F moments – expected ≤ 1 s for a 1,500-frame Build, to be measured); one moment
  (live posing) on plain floats (CLAUDE.md 8: NumPy costs 1–2 µs a call however small – `core/catenary.SMALL`).
- **Current = 0 (every Custom sea, every type without a current) takes today's path unchanged** – same numbers bit for
  bit, so `test_catenary*` and the sea-cable tests hold as they are.
- **Over the chute / wheel:** the wrap stays in the wheel's plane (today's maths); the span leaves the wheel at its
  leave point in 3D. Across the lay the span then leaves at an angle out of the wheel's plane (a fleet angle): drawn as
  a small kink; the cable row warns above 10° ("The current pulls the cable off the side of the chute: 14°") – a
  real chute has side rollers; the kink is the honest picture of that.
- **Where the current comes from:** `paths_sea.current(scene)` = the Spec's `current_vector` turned to the sea's
  coordinates (bow included, 2a), in world x/y; None for Custom. The seabed's sailing (`sync_bed`) stays the speed over
  ground (the current does not move the seabed).
- **Re-bake:** `paths.water_key(scene)` (task 0216) adds the current (speed, direction to 0.01) – a type or current
  change re-bakes the sea cables through the existing `sea_moved` route; the vessel-motion part arrives through the rig
  key (2a), so a type change also re-bakes hoses / cameras that ride the vessel (`vessel_motion.follow`).
- **The cable row** gains one words line on a current: "Current 0.6 m/s across the lay: the span leans 1.7 m to
  port" (core words, `paths_sea` panel; no new setting).

### 2c. Wake, Kelvin waves and jets in a current (`core/vessel_work.py`, `blender/vessel_work.py`, `blender/surroundings.py`)

- The vessel's velocity over ground V (ahead, knots → m/s along the bow) and the current U (Spec, vessel frame u to the
  bow, v to port): the water flows past the hull at **W = U − V**. `core/vessel_work.water_frame(knots, u, v)` ->
  (speed through the water in knots, drift angle δ = the angle of −W from the stern line).
- **Trail** (`core.sea.wake`, `trail`): foam left at the stern moves with the water, so the trail runs along −W: its
  coordinates (xb, y) are turned by δ about the stern before `wake` reads them, and its speed is |W|. Laying cable at
  0.2–0.5 kn in a 0.6 m/s (1.2 kn) cross current, the trail runs mostly *with the current*, not behind the stern
  (δ 67–80°) – the brief's picture check names it.
- **Kelvin waves:** the pattern belongs to the speed **through the water** |W| and its axis along −W (a vessel crabbing
  in a cross current shows a turned wedge). Kelvin's own maths (`kelvin`, `amplitude`, `wavelength`) unchanged; only
  its input coordinates and speed change. Below 1 kn through the water nothing changes (no wedge, as today).
- **Jets:** a jet's boil is pushed downstream: its axis bends by `U × distance / jet speed` (a straight shear of the
  jet's (s, q) coordinates by U; `jet_at`).
- **A still vessel in a current** (Q8, recommended (a)): from 0.5 m/s the water's flow past the hull draws a faint trail
  downstream (the trail's strength by |W| as at that speed ahead) – an anchored or DP vessel in a tide shows one.
- **Shader:** the speed ahead is already a channel (`fr_vw_ahead`, keyed per step); the current is a constant of the
  build. So the nodes work out −W = V(t)·bow − U themselves (Combine XYZ of the channel and two constants), its length
  (speed through the water) and its direction (Vector Math Normalize) – no Python, no new driver, scripts-off safe, and
  a step that changes the speed turns the trail with it.
- `surroundings` sea key gains the current (already in the Spec hash for types; the wake needs it as `key["cur"]` only
  when Vessel at work runs).

### 2d. What stays as it is

Custom's motion, tables, PC-check line `scene.vessel_motion` and tour stop `_check_vessel` (they run on Custom);
the cables' maths with no current; 0404's tiles and 0405's camera-following sea (the vessel moves nothing of them);
the private kit's demo (its sea is Custom – say so in the report, the lead asks the owner to run the private workflow
only if a function in `kit.json` `uses` changed name; none should).

## 3. Interfaces (names, arguments, units)

```text
core/sea.py
  turned(spec: Spec, deg: float) -> Spec                 # every direction + deg (wind sea, swells, current); 0 → same object
  motion_key(spec: Spec | None) -> str                    # '' for None; md5[:8] of the fields that move things (2a)
core/vessel_motion.py            (prototype on prep/0403-sea-s3)
  ROLL_GROWTH = 1.0 ; SPEC_GAINS = {roll 0.727, pitch 0.473, heave 0.892}
  raw_rows(rows, length_m, beam_m, centre=(x, y) m, roll_period=11.0 s, roll_damping=0.03) -> Motion
  two_sigma(channel) -> float
  spec_motion(rows, length, beam, centre, roll_period, strength=1.0, gains=None) -> (Motion, zeta)
  spec_gains(length, beam) -> dict                         # how SPEC_GAINS were found (test)
  Settings.sea: str = ''                                   # motion_key of the Spec; '' = Custom
  key(st)                                                  # unchanged for sea == ''; + '|sea<hash>|v3' else
  HEADING_DEG = {HEAD 0, BOW 45, BEAM 90, STERN 135, FOLLOWING 180}   # Heading row <-> "Waves from"
blender/sea_settings.py
  spec(scene) -> Spec | None                               # now turned by bow_az - 180 (cache key + bow)
blender/vessel_motion.py
  _sea_rows(scene) -> (rows, is_spec)                      # own_waves(s) for a Spec, legacy _waves otherwise
  swell_rows(s) / swell_key(s)                             # [] / '' on a Spec
  core_settings(scene)                                     # + sea=motion_key(spec)
  motion(scene) -> Motion                                  # spec_motion or core.motion (the one function web3d_env asks)
core/catenary.py
  RHO_SEA = 1025.0 ; CD_CABLE = 1.2
  drag_k(diam_m) -> float                                  # ½ ρ Cd D  (N s²/m³ per m of cable)
  lean_shape(h0_vec N, p_vec N/m, s m) -> points           # closed form, the start
  hang_current(top, start, aft, bottom_z, length, w N/m, drag_k, current (ux, uy) m/s, a_min=0, approach=None,
               turn_r=0) -> dict (as hang + 'beta' rad, 'lean' m)
  hang_off_steady(..., current=None, drag_k=0.0)          # None / 0 = today's path, bit for bit
blender/paths_sea.py
  current(scene) -> (ux, uy) | None                        # world m/s, None for Custom or 0
  words: lean line
blender/paths.py
  water_key(scene)                                         # + current (2 decimals)
core/vessel_work.py
  water_frame(knots, cur_u, cur_v) -> (knots_through_water, drift_rad)
  turned_stern(xb, y, drift) -> (xb', y')                  # the trail / Kelvin coordinates
blender/vessel_work.py
  node inputs: drift (cos, sin) and speed through the water
```

Saved data: **none new** with Q1 (a) and Q7 fixed Cd (no `fields.json` change). If the owner picks Q1 (b) (an own
vessel heading on a type) or Q7 (b) (Cd per cable), those are new saved choices: `tools/compat_fields.py --record`.

## 4. Split (study 0585: an API piece first, then pieces side by side, one owner per file)

| Piece | Files (owner) | Waits for | Model · effort |
| --- | --- | --- | --- |
| **A – API** | `core/sea.py` (`turned`, `motion_key`), `core/vessel_motion.py` (take the prototype from `prep/0403-sea-s3`: `raw_rows`, `two_sigma`, `spec_motion`, `spec_gains`, `Settings.sea`, `key`), `blender/sea_settings.py` (bow turn), `tests/test_vessel_motion_spec.py` (from the branch) | – | Opus · High |
| **B – vessel motion in the app** | `blender/vessel_motion.py`, `blender/ui_vessel_motion.py`, `blender/web3d_env.py` (its vessel only) | A | Opus · Medium |
| **C – cables in a current** | `core/catenary.py`, `blender/paths_sea.py`, `tests/test_catenary_current.py` (new) | A (`current` source) | Opus · High |
| **D – wake in a current** | `core/vessel_work.py`, `blender/vessel_work.py`, `tests/test_vessel_work_current.py` (new) | A | Opus · Medium |
| **Worker (shared files)** | `blender/surroundings.py` (no legacy swell on a Spec – via `swell_rows`; key `cur`), `blender/paths.py` (`water_key`), `pccheck/checks.py`, `blender/tour.py`, `core/functions.py`, `docs/USER-GUIDE.md`, CHANGELOG, versions | B, C, D | (the session) |
| Independent tester | tests from this design, by an agent that wrote none of it (CLAUDE.md 2, task 0078) | all | Sonnet · Medium |

B, C and D touch no file in common. At most 3 subagents at once.

## 5. Risks

1. **The bow turn** changes the drawn sea of bow-+x projects on a type (before the baseline: allowed, one CHANGELOG
   line). Test: bow +x and −x give the same sea *seen from the vessel*.
2. **Re-bakes:** a type change now rebuilds the rig and re-bakes hoses / cameras / sea cables (seconds on the demo);
   0554's "typing Hs is instant" (3 s → 0.9 s at 11k) must hold – the rig is cheap (≤ 10 ms + driver rebuild), the
   cable re-bake is a long job with Cancel already. Measure Hs typing on the stress model before / after.
3. **Live posing a sea cable in a current** must stay smooth: one moment of the honest hang in plain floats is 50–115
   ms in this prototype's loops (too slow for a drag): the worker writes it without per-step array building, or uses
   the closed form while dragging and the honest hang at Build (then say "the shape while dragging is close; Build is
   exact" in the guide). Measure.
4. **Fleet angle at the chute** across the lay (kink) – shown and warned, not solved (a later "side rollers" task).
5. **Roll rule is a model, not a vessel:** the table above is the prototype's; test ranges come from it with ±15 %, the
   two legacy tables (one set of gains) and physical sense (harbour still, beam > head roll, heave grows with Hs). Real
   RAOs (0312 B) replace `raw` later.
6. **The 3D page** shares `web3d_env.py` with S7 (0407): B only swaps the motion source; if 0407 runs at the same time,
   the lead orders them.
7. **Stress / 100k:** vessel motion's rig is unchanged in size (≤ 44 terms a channel, 0.5 ms a frame change measured).
8. Private kit: its sea is Custom → no change expected; the report says so.

## 6. Questions for the owner (recommended first)

- **Q1 – one direction:** (a) the vessel's heading *is* the sea's "Waves from" on an ocean type (one value, two places
  to set it) ★; (b) vessel motion keeps an own heading that turns the whole sea.
- **Q2 – sheltered water:** (a) Harbour / Fjord / Lake: the vessel lies practically still (≤ 0.04°), as it would ★;
  (b) a small "alongside" motion anyway.
- **Q3 – storms:** (a) roll damping grows with the roll: Storm ~11–12°, Severe North Sea storm ~17° in a beam sea ★;
  (b) linear (up to 34°); (c) capped at a number you give.
- **Q4 – sailing ahead through waves** (the waves pass the vessel faster, it meets them more often): (a) not in 0403 –
  with 0312's vessel physics (B) ★; (b) in 0403 for a constant speed only.
- **Q5 – "Height for the picture":** (a) the vessel rides the scaled waves ★; (b) it moves with the real waves.
- **Q6 – old projects (Custom: Calm / Rough / From the wind):** (a) move exactly as before ★; (b) move by the new rule
  too (From the wind would then grow above Beaufort 6 – 0531's point 4).
- **Q7 – cable drag:** (a) one drag number for every cable (Cd 1.2) ★; (b) a "Drag (Cd)" setting per cable under More.
- **Q8 – a still vessel in a current:** (a) a faint trail drifts downstream from 0.5 m/s ★; (b) no trail unless sailing.
