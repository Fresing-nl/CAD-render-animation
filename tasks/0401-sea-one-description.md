# 0401 – Sea S1: the sea's one description (core) – Spec, 64 waves, depth, current, swells, sharp crests

**Who:** worker · **Status:** done (3 Dec 2026, 0.2.332) (2 Dec) · **Branch:** `task/0401-sea-one-description`
**Started by:** lead, 29 Nov 2026 (study 0396, build task S1 – owner's picks 29 Nov 22:07, see the top of
`tasks/0396-study-sea-round-2.md`) · **Model:** Opus · effort High
**Area:** Sea – `core/sea.py` (the one description), `blender/surroundings.py` (the water's Geometry Nodes and shader:
only what is needed to draw the new rows exactly as `core/sea.py` says), `blender/vessel_work.py` and
`core/vessel_work.py` only if the wake's nodes must move with it, their tests, one PC-check line.
**Not:** the ocean types, the panel and presets (S2 = 0402), vessel motion / Vessel at work / cables reading the new sea
(S3 = 0403), FFT detail tiles, quality levels and Jacobian foam (S4 = 0404), the fine sea round the camera and the curved
horizon (S5 = 0405), one bigger wave (S6 = 0406 – the `Spec` may carry the empty field), the 3D page (S7 = 0407 – the
page's output stays exactly as today in this task).

## Why

The owner picked 0396's plan: one description of a sea (`Spec`) from which everything is made – the drawn sea, vessel
motion, cables, 0312's floaters and the 3D page – so they always agree. S1 is the base every later sea task reads.
Nothing changes for the user yet: **Calm / Rough / From the wind stay exactly today's** (28 waves, seed 107, deep water,
fetch 100 km) until a type is picked (S2).

## Read first (branch `task/0396-study-sea-round-2`, not on `main`)

- The report `tasks/0396-study-sea-round-2.md` (findings A–G; picks at the top of the copy on `main`).
- `tasks/0396/sea2.py` – the prototype `Spec`, `Swell`, `sines()` (rows carry ω), `k_of` / `omega_of` (finite depth),
  TMA, Doppler from the current, cos-2s spreading, the crest push and its limit (`sines_chop_limit`, `sines_push`,
  `sines_height_at`), Beaufort ↔ WMO sea state ↔ Hs + Tp (`WMO`, `from_sea_state`, `tp_typical`, `steepness_ok`).
  Take the maths over into `core/sea.py` in the app's style (it is the owner's own GPL code; rewrite, tidy, test).
- `tasks/0396/checks.py` + `results/checks.json` – the 5 % check (Hs / Tp measured back), groups vs γ, crest-push limit.
- `tasks/0396/presets.py` + `results/presets.json` – the 10 picked types' numbers (S2 makes them types; S1's tests use
  them as test seas).

## Do

1. **`Spec` in `core/sea.py`** with the fields of the prototype (Hs, Tp, γ, direction, spread, swells – up to two –,
   depth, current, chop, seed, height scale, ripples, foam, wind Beaufort, an empty `rogue` field for S6). **Hs 0–20 m**
   (owner: the slider goes to 20 m; WMO sea state 9 "Phenomenal" 14–20 m, Beaufort 12); a typed Hs / Tp past the
   breaking steepness warns (a message the panel can show), never refuses. Beaufort ↔ sea state ↔ Hs + Tp both ways.
2. **Rows carry ω** (finite depth ω² = g k tanh kh, Doppler from the current): `sines(spec, n)` gives the rows; 64 waves
   for a `Spec`, **today's 28-wave rows for Calm / Rough / From the wind unchanged** (`components`, `of_state`, `height`,
   `slope`, `acceleration` and every current reader keep working: `surroundings.py`, `web3d*.py`, `core/vessel_work.py`,
   `core/weather.py`, `pccheck/checks.py`). Swells as their own rows (narrow γ, long crests).
3. **Sharp crests (the crest push)** with its no-fold limit, and **height / slope / orbital speed at any (x, y, t)
   exactly as drawn** (crest push undone in 3–5 fixed-point steps) – the hand-over 0312's floaters, S3's vessel motion
   and cables read. Document it in the module's head like today's formulas.
4. **The drawn sea follows the rows:** the water's Geometry Nodes and shader in `surroundings.py` use each row's own ω
   (no deep-water ω in the nodes), and the crest push, so the drawn height equals `core/sea.py`'s at the same (x, y, t)
   (test: sample the evaluated mesh against core, mm-level). Scripts-off safe as today (values in the nodes, simple-
   expression time, no Python at playback).
5. **Today's wake keeps working on the new sea (owner's note):** the wake trail, Kelvin waves, bow wave / hull wash and
   thruster jets of Vessel at work (0154) and the hull foam (after 0397) still draw on a `Spec` sea with 64 waves, depth
   and current, and look the same as before on Calm / Rough / From the wind (before / after picture of a Vessel at work
   "Ahead" frame). Their drift with the current and the foam fade are S3 / S4 – note what they will need.
6. **Speed:** Calm / Rough / From the wind cost no more per frame than before (demo vessel shot and the stress model,
   `frame_set`, best of 2 × 40 frames). Say the frame cost of a 64-wave `Spec` sea on the same scenes (0396 measured
   GN 28 → 17 ms, 56 → 29 ms on 78k points on the web machine). If 64 drawn waves are too slow, say what count S4's
   Low / Medium should draw (the core and the 3D page keep 64).
7. **Checks as tests:** Hs and Tp measured back from the made sea within 5 % for every picked type (North Sea, Atlantic
   swell, Baltic, Harbour, Fjord, Tropical, Storm, Glassy swell, Lake, Shallow coast) and for Hs 10–12 m (the owner's
   coming "Severe North Sea storm" type, S2) and 20 m; depth and current change wavelength / period as 0396 found
   (Tp 8 s at 8 m: ~65 m; ±1.5 m/s: 5.5 s → 4.7 / 6.7 s); no fold at full chop; same seed = same sea.
8. **A PC-check line** (Full or Heavy, with the existing sea lines): "Sea: 64-wave sea matches its Hs / Tp; ms a frame"
   so the owner sees both numbers on his PC.
9. **Old projects:** S1 adds no saved setting (S2 adds the type and the controls). If something must be saved, it goes
   in 0352's format list (before the baseline: an older project opens without a crash). Say so in the report.

## Done when

- [ ] Every point done or, if a point turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [ ] Calm / Rough / From the wind: the same heights (tests, 1e-6 m) and the same picture as before; the 3D page's
      export unchanged (its sea tests pass untouched)
- [ ] A test per point; full suite passes (also on GitHub)
- [ ] The function-list entry / guide line only if something visible changed (S1 should change nothing visible);
      the PC-check line from point 8 with its tooltip
- [ ] Report below filled in (incl. **Open points** for S2–S7 and 0312 B, and an **Owner's check** line), merged with
      the version claim, released (CLAUDE.md section 7)

**Running beside it (29 Nov evening – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0381a** hide_viewport (`logic.py`, `handlers.py`, `joints.py`, `states.py`, `surroundings.py`,
`lifting*.py`, `measure.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) – done, waits for the claim · **0397** Sea
S0 (`surroundings.py` hull foam, `core/sea.py` if needed) – after 0381a, **before this task** · **0382** 3D page light
(`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`) – done, waits for the claim · **0398** Coolant idle
cost (`liquid.py`, `coolant.py`, `liquid_lab.py`) · **0399** small follow-ups (`setup_crane.py`, `tools/make_test_mill.py`,
`ops_motion.py`, `lock.py` render-animation, `__init__.py` one line) · **0400** CI (`.github/workflows/`, `tools/ci_*.py`).
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, the guide.
Whoever merges second updates its branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 2 Dec 2026 · branch `task/0401-sea-one-description`

**What changed** (nothing visible for a user yet – S2 makes a Spec selectable):
- **`core/sea.py`:** `Spec` (Hs 0–20 m, Tp, γ, direction, spread, up to two `Swell`s, depth, current, chop, seed,
  height scale, ripples, foam, wind Beaufort, an empty `rogue` for S6) – out-of-range Hs / Tp brought into range and
  said so (`warnings`), a steep Hs / Tp warned (`steepness_warning`, DNV-RP-C205 1/15 … 1/25), never refused.
  `sines(spec)` = 64 rows `(amp, dx, dy, k, phase, ω)`: ω from ω² = g k tanh kh plus the current's Doppler; JONSWAP
  from Hs / Tp / γ × TMA (typed Hs kept); swells their own rows (12 each, 0.7–2.5 × their peak); each row carries its
  band's whole energy and sits in the band's middle fifth. Crest push: `chop_limit` (sampled worst strain, or mean +
  6.5 σ if larger), `push`, `rest_point` (Newton), `Drawn` = height / slope / normal / water speed (orbital, finite
  depth, + current) at a world point exactly as drawn. Beaufort ↔ WMO sea state ↔ Hs + Tp both ways (`wind_sea`,
  `beaufort_of`, `sea_state_code`, `from_sea_state`, `from_wind`). `measure` / `expected_tp` = Hs / Tp back as buoys
  read them. `STUDY_SEAS` = the 10 picked seas as test seas (S2 makes them types). Every reader takes the old 5-number
  rows and the new 6-number rows (`row_omega`). The module head documents all of it.
- **`blender/surroundings.py`:** the drawn sea uses each row's own ω and, with chop, the crest push: one shared node
  group "surface" (four vector nodes a wave), the rest point kept in `fr_rest` / `fr_pushed` for the shader, which
  reads the waves there and draws the pushed surface's own normal (cross product of its tangents). The hull foam on a
  pushed sea reads the drawn mesh by a ray straight down. Spray reads ω per row (its spawn height ignores the push –
  S3/S4). Scripts-off as before (no new driver).
- **No saved setting (point 9):** a Spec is drawn only inside `surroundings.spec_sea(spec)` (tests, the PC check);
  `sea_spec(s)` is where S2 plugs in the saved type. New material / node keys `fr_chop`, `fr_rest`, `fr_pushed`
  recorded as derived in `tests/data/compat/fields.json`. Nothing goes into 0352's format list.
- **PC check:** Full line `scene.sea_spec` "Sea: 64-wave sea matches its Hs / Tp; ms a frame" (the crane, North Sea
  64 waves, Detailed, moving: Hs / Tp measured back, drawn mesh vs core, ms a frame next to Calm), named on
  `scene.surroundings`; `MIN_LINES_FULL` 184. Not a tour stop / guide line: nothing a user sees changed.
- **Tests:** `tests/test_sea_spec.py` (35). CLAUDE.md: `core/sea.py` in the layout, three things learned.

**Tested and measured** (web machine, 4 cores Xeon 2.1 GHz, no graphics card, Blender 5.2.3 as module):
- **Calm / Rough / From the wind unchanged:** core heights and slopes at 5 points equal 0.2.323's to 1e-9 (frozen in
  the test), foam threshold the same; every sea node tree (waves, water, hull foam, spray, cut ring) built by `main` and
  by the branch compared node by node in 6 cases (Calm / Rough / Wind × Simple / Detailed, with vessel motion, weather +
  spray, Vessel at work Ahead): identical, evaluated heights identical. So the same picture and the same cost; the
  3D page's export untouched (`test_web3d_env*.py`, `test_web3d_sea_vessel_blender.py` pass unchanged).
- **Hs / Tp back (point 7), 64 rows, 16 drifting buoys, 30 min:** all 10 picked seas + Hs 10 / 12 / 20 m within
  1.5 % Hs and 2.2 % Tp (each wave system's Tp); over 12 seeds every sea within 2.7 %. Depth 8 m: Tp 8 s → 64.9 m
  (100 m deep); current ±1.5 m/s: 5.5 s → 4.68 / 6.66 s (moored buoys measure it within 5 %). No fold at full chop:
  Jacobian ≥ 0.1 on 40,000 unseen points for 5 seas incl. 20 m. Same seed = same rows.
- **Drawn = core (point 4):** a 64-wave North Sea (depth, current, swell, chop 0.5) Detailed mesh vs `Drawn.height`
  within 1 µm (two frames, 26,000 points); Storm hull foam on the pushed water within 3.5 cm (p95 0.7 cm; lies 4 cm
  above). Cycles renders of North Sea Detailed with the wake ahead and Storm Simple: no pink / black, wake and Kelvin
  drawn (point 5; `test_the_wake_draws_on_a_spec_sea`).
- **Speed (point 6), ms a frame, best of 2 × 40 frames, moving, `main` → branch:**
  demo vessel ("Vessel in a wind park", small): Calm Simple 7.5 → 7.4, Rough Simple 7.6 → 7.2, Calm Detailed 32.5 →
  31.6, Rough Detailed 31.7 → 32.5 (same nodes: noise). Stress model (11,228 parts, Build playing; this machine's
  floor jumps 12 ↔ 22 ms between passes): Calm Simple 27.3 → 24.2, Rough Simple 24.7 → 23.0, Calm Detailed 49.7 →
  39.1, Rough Detailed 39.9 → 47.3 (no sea: 22.2).
  **A 64-wave Spec sea:** demo Simple 7–8, Detailed **150 with the crest push / 52 without**; 32 waves: 132 / 36.
  Crane (PC-check line): 27 vs Calm 5.1. Stress model Detailed 82 / 59 (Simple 26). Where it goes on the demo: the
  sea's waves ~42 ms, the hull foam ~95 ms – its 119,000 points ring the ship **and every turbine** of the park, and
  with the push each reads the drawn mesh by a ray (three fixed-point steps per point: 230 ms; two steps miss by 17 cm
  in a storm; a box grid cannot cover a park). Build of a 64-wave pushed sea: ~10 s (Rough ~5 s).
- Local tests: `test_sea_spec.py`, `test_sea.py`, `test_sea_cutaway.py`, `test_sea_view_cut.py`, `test_surroundings.py`,
  `test_pccheck.py`, `test_functions.py`, `test_compat_fields.py`, `test_web3d_env*.py`, `test_vessel_*`,
  `test_weather*.py`, `test_stress.py`; the PC-check line `scene.sea_spec` OK in 33 s; precheck passed.

**Open points / follow-up tasks:**
- **S4 (0404) – what to draw:** 64 waves without crest push in the geometry cost about what today's Rough costs
  ×1.6 (demo 52 vs 32 ms); 32 waves without push = today's Rough (36 vs 33). Suggest **Low = 32 waves, no push in the
  geometry** (the shader still draws all 64 with the push's normals), **Medium = 64 waves with push** once the hull
  foam is cheaper; the core and the 3D page keep 64. The hull foam with push is the cost to fix first: rays only for
  foam within a few hundred metres of the camera / the vessel (turbines far away keep the plain height), or a coarser
  foam strip round the park's structures (119,000 points today).
- **S3 (0403):** vessel motion, Vessel at work and the cables still read today's 28 rows (`_waves`, legacy) – switch
  them to `sea_spec(s)` → `core.sea.drawn(spec)` (`Drawn.height / slope / velocity`); the wake's drift with the
  current, the spray's spawn height on a pushed sea, the swell of vessel motion vs the Spec's own swells (today both
  would add). Wake / Kelvin / bow wave / jets draw on the drawn (pushed) position – right as they are.
- **S2 (0402):** `sea_spec(s)` reads the saved type; white caps of a Spec use `foam_threshold(spec_bft)` calibrated on
  today's wind sea – calibrate on the Spec's own field (S4's Jacobian foam replaces it anyway); `warnings()` is ready
  for the panel; `from_sea_state` / `beaufort_of` for the Simple controls.
- **S6 (0406):** `Spec.rogue` is there, unused. **S7 (0407):** the page draws its 16 old waves; the rows, ω, the push
  and the 6-number JSON are ready to export. **0312 B:** `Drawn.height / slope / velocity` is the floaters' hand-over.
- Shader check only in Cycles here (no EEVEE on this machine).
- **Owner's check:** nothing changes in the app yet. After the update run the PC check (Full) and send the line
  "Sea: 64-wave sea matches its Hs / Tp; ms a frame" – its Hs / Tp numbers and the two ms-a-frame numbers on your PC.

**Runs:** 2 full-size runs on GitHub. The `[full run]` (46921032609) went green after the real-app job "machines" was re-run twice: its `renderstop` timing check was 0.3–0.5 s over its 3 s limit on a busy runner (27/27 locally, nothing of this task). The run after the merge of `main` + 0.2.332 (47010692407) ran full (main had brought shared files) and was green at once, 37.8 min. Lane runs while building as usual.
