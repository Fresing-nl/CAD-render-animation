# 0401 – Sea S1: the sea's one description (core) – Spec, 64 waves, depth, current, swells, sharp crests

**Who:** worker · **Status:** waits – **after 0381a and 0397 have merged** (both change `blender/surroundings.py`; 0397
may touch `core/sea.py`) · **Branch:** `task/0401-sea-one-description`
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
