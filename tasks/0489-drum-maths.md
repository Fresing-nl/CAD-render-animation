# 0489 – Drum maths: no layer sinks into the one below, no corners at the crossovers (0486 F1, F2, F3, F7, F9)

**Who:** worker · **Status:** done (0.2.351) · **Branch:** `claude/cad-render-task-0489-pfa3zn`
**Started by:** lead, 4 Dec 2026 03:0x (0486's independent test of the cable-lay line, proposed fix task 1; the cable-lay
line is the owner's main goal) · **Model:** Opus · effort High
**Area:** `core/spool.py` (`_Ride.radius` ~386, `_Ride.lattice` ~355, `ride_height` ~308, `_check` ~150,
`_wind_carousel` ~623) and a new `tests/test_spool_0486.py`; existing spool tests only where an expected number
honestly changes (say which and why).
**Not:** `blender/spool.py`, `ui_spool.py`, `props.py` (0492 – the settings, words and minimums on the Blender side),
`blender/paths.py` / `core/catenary.py` (0491).

## Why

0486 (a session that did not write the drums) found that 0409's promise "no two turns closer than d, ≥ 0.995 d on the
default drums" does not hold on Lebus drums: the outer layers sink into the layer below (layer 4 0.986 d, layers 7–8
0.95 d; 20° crossover 0.872 d), the crossover zones start and end with corners that grow per layer (6° on layer 1 →
23° on layer 8), a carousel's layer change comes to 0.894 d, and `_check` takes a pitch narrower than the cable or a
first-layer radius of 1 mm without a word. The owner's own deep drums (private demo) will show this more than the
public test drum.

## Read first

`tasks/0486-cable-line-independent.md` rows F1, F2, F3, F7, F9 (cause per row, code read), "What worked" (must stay so),
"Open points"; the scripts in `tasks/0486/` (`s2_core_sweep.py`, `s3_locate.py`, `s4_lebus.py`, `s14_carousel.py`,
`s20_cause_lebus.py`, the check `chk.py`: closest point ≥ 0.75 turn away, sampled every d/8). 0409's report (its known
points 2–4) and 0080's.

## Do

1. **Reproduce** F1, F2, F9 with 0486's scripts on today's `main` (numbers per layer).
2. **F1:** a layer's height must keep the true 3D distance ≥ d to the layer below at neighbouring angles, not only at
   the same drum angle – check the layer below over the angle range a wrap can touch, or smooth the ramps so the sum
   over the layers cannot pile up. Target: every default drum (spiral and Lebus, 1–8 layers, Ø 20–300 mm, crossover
   20–40°) ≥ 0.995 d with 0486's check.
3. **F2:** blend the crossover's start and end (no corner over 2° away from the flanges; the climb at the flange –
   0409's known point 3 – may stay if it is unchanged, say so).
4. **F9:** the carousel climb keeps clear of the turn below (≥ 0.995 d).
5. **F3 / F7 refusals in `_check`, in plain words:** a pitch smaller than the cable (or wider than the drum's width
   between the flanges), a first-layer radius below d / 2. Words the Blender side (0492) can show as they are.
6. **Cost:** frame cost before / after (0486: spiral 1.50–1.60 ms, Lebus 1.35 ms, public demo 6.0 ms) and the window
   stop for a full drum (0409's ~2 s); 0409's known point 4 (the Lebus key count) – say if it changed.
7. **Tests** in `tests/test_spool_0486.py`: the closest-point check per layer and per drum kind, the corner check, the
   carousel climb, the refusals; 0486's "what worked" numbers (spiral ≥ 0.997 d, the read-back a = 0.00 mm) still hold.

## Done when

- [ ] F1, F2, F9 numbers before / after per layer; F3 / F7 refused with words; frame cost before / after (named machine)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (his private cable-lay demo: a Lebus drum wound full
      in 4 Motion > Drums and carousels – the outer layers no longer sink in where they cross, no kink at the crossovers)
- [ ] TASKS.md: this row done; the Flex + Paths lane line updated

**Running beside it now (lead 4 Dec 03:0x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.343): **0482** `blender/ui.py` (the 1 Import and 2 Structure headers), `ui_motion.py` (the
  "Explodes:" line), `house_import.py`, new `blender/panel_cache.py`, `pccheck/stress.py`
- green, the claim queue in this order: **0385** `.github/workflows/assets-release.yml` · **0350b** `blender/build.py`,
  `logic.py`, `materials.py`, `rule_sets.py`, `handlers.py`, `gcode.py` · **0362** `blender/animation.py` (2 lines),
  `assets_scene.py`, `cameras.py`, `lock.py`, `ops_people.py`, `ops_surroundings.py`, `people.py`, `person_rig.py`,
  `props_place.py`, `props_scale.py`, `surroundings.py`, `core/surroundings.py`, `pccheck/assets_test_pack.py` ·
  **0304** `blender/lesson.py`, `lessons/`, `ops_learning.py`, `tour.py`, `ui_lesson.py`, `ui_tour.py`,
  `hub_progress.py`, `tools/ci_real_app.py`, `tools/ui_test_lesson_basics.py`
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py` (the sea part), `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py`
  (the sea rows), `ui_vessel_motion.py`, `blender/locations.py`, `form_window.py`, `tools/sea_types_pictures.py`,
  `ui_test_sea.py`
- briefed, waiting: **0360** (after 0287 and 0350b) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json` · **0487** (after 0385) `tests/test_update_reuse.py`, `decals.py`,
  `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py`
- this wave (lead 4 Dec): **0488** `blender/joints.py` (+ `build.py` `ensure_bases` and `logic.py`'s tree cache –
  both after 0350b has merged) · **0489** `core/spool.py` · **0490** `blender/lifting.py`, `lifting_rig.py`,
  `lifting_path.py`, `lifting_zones.py` (the plan sheet's red row only), `ops_lifting.py`, `ops_lifting_rig.py`,
  `ops_lifting_make.py`, `ui_lifting.py`, `ui_lifting_make.py`, `core/lifting_hang.py` (only if needed) · **0491**
  `blender/paths.py`, `paths_sea.py`, `core/catenary.py` · **0492** `blender/spool.py`, `ui_spool.py`, `props.py`
  (`FRSpool` only) · **0493** `blender/rebake.py`, `animation.py` (after 0362 has merged) · **0494**
  `blender/project_lock.py`, `project_name.py` · **0495** `blender/cylinders.py`, `ops_cylinders.py`, `ui_motion.py`
  (the Cylinders sub-panel only; after 0482 has merged) · **0496** `blender/updates.py`, `ui_settings.py`,
  `ops_locations.py`, `first_setup.py`, `welcome.py` · **0497** `blender/lock.py` (after 0362 has merged),
  `context_menu.py`, `ui_topbar.py`, `ops_tour.py` (the tester entry's label only), `ui_tour.py` (the stops panel's
  `poll` only; after 0304 has merged)
- findings only, no shared file: studies **0480**, **0481** (done, pages wait for the owner's picks); **0483–0486**
  done. Lifting G2 (0458) is briefed after 0478's picks and after 0490.
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 4 Dec 2026 · released as **0.2.351**.

**What changed** (only `core/spool.py`; new `tests/test_spool_0486.py`):
- **F1 – layers keep d in 3D.** A riding layer's height (`_Ride`) is now a table per layer on a fine grid (32 points
  per d of turn): at each angle the highest of the old meridian rule and the true 3D distance d to the two nearest
  wraps of the layer below at *neighbouring* angles (where a wrap crosses at a slant), then closed over a bridge of
  d so the rope cannot dip into a gap narrower than itself. The old rule (same drum angle only) is kept as
  `meridian` and is never higher than the new one (test).
- **F2 – no corners at the crossovers.** The Lebus lattice eases in and out over a quarter of each crossover zone
  (`BLEND`, exact inverse `lattice_to`), and pieces are cut where they bend until neighbours meet at ≤ 1° (`_refine`,
  `KINK`). The climb at the flange stays 0409's (3.5–5.3° at d/8, was 15.6–28.9° with the riding layer's corners on
  it – smaller, not worse).
- **F9 – carousel climb clear.** The climb to the next layer rises along 1 − (1 − t)^n and moves off the wall in step
  with its rise; n is the smallest that keeps the side gap to the turn below ≥ 0.996 d (`_carousel_rise`).
- **F3 / F7 – refusals in words** in `_check`: "The groove's pitch (X mm) is smaller than the rope (Y mm): the turns
  would lie inside each other. …", "… is wider than the drum between its flanges (… mm): not one whole turn fits.",
  "The rope's first layer lies X mm from the axis, less than half the rope (Y mm): the rope would run through the
  axis. …" – one sentence each, ready for 0492 to show.
- The key thinning (`breaks`) keeps the keys where the piece kind changes (zone edges, climbs), so the level wind
  stands still on the parallel runs (core table).

**Tested and measured** (4-core web machine; 0486's check: closest point ≥ 0.75 turn away, sampled every d/8):
- **Sweep, 120 drums** (spiral + Lebus, Ø 20 / 64 / 150 / 300 mm, 1 / 3 / 8 layers, 4 / 12 turns a layer, crossover
  20 / 30 / 35 / 40°; `tasks/0489/sweep.py`, `sweep_before.txt` / `sweep_after.txt`): closest wrap **0.872 d → 0.9995 d**;
  worst bend away from the flanges over d/8 **35.6° → 2.07°** (only the 20° crossover's own bend, 1.02° over d/32;
  pieces meet at ≤ 1°); climb corner 28.9° → 5.3°.
- **Per layer, Ø 64 mm, 12 turns, 8 layers** (closest wrap in d, layers 1 … 8):
  - Lebus 20°: 1.000 / 0.987 / 0.963 / 0.936 / 0.914 / 0.892 / 0.872 / 0.872 → 0.9998 on every layer
  - Lebus 30°: 1.000 / 0.999 / 0.988 / 0.977 / 0.958 / 0.945 / 0.933 / 0.933 → 0.9997–0.9998
  - Lebus 35°: 1.000 / 0.999 / 0.994 / 0.986 / 0.970 / 0.959 / 0.950 / 0.950 → 0.9995–0.9997
  - Lebus 40°: 1.000 / 0.999 / 0.999 / 0.992 / 0.980 / 0.971 / 0.962 / 0.962 → 0.9996–0.9997
  - Spiral: 1.000 / 0.999 / 0.998 / 0.997 / 0.997 / 0.997 / 0.998 / 0.998 → 0.9998–0.9999
  - corners at the crossover ends (d/8), layers 1 … 8: Lebus 35° 5.3 → 21.8° growing per layer, now 0.4 → 1.1°;
    Lebus 20° 9.8 → 35.4°, now 1.4–2.1° (the zone's bend, not a corner); spiral 0 → 4.0°, now ≤ 0.7°.
- **F9**, 0486's carousel (s14: d 40 mm, 9 layers): 0.894–0.895 d at every layer change → 0.996–1.000 d, no point
  below 0.99 d.
- **Refusals:** pitch 0.9 d, pitch wider than the flanges, r1 = 1 mm – each refused with its sentence (spiral and
  Lebus; test).
- **Read-back** (0486 "what worked"): spiral a = 0.00 mm (within 1e-5 m, test); spiral ≥ 0.997 d holds (test).
- **Frame cost** (test_spool built, best of 3 × 40 frames, before / after run in turn, 2 rounds): spiral 1.44–1.64 →
  1.53–1.97 ms, Lebus 1.46–1.73 → 1.49–1.76 ms – the same within the machine's noise. **Public demo** (crane hoist
  drum, spiral; demo made by each version): 4.4–7.5 → 4.7–8.0 ms (two rounds, noisy machine; 0486 had 6.0).
- **Window stop** (switch the full test drum to Lebus): 0.65–0.77 s → 0.87–1.02 s. Wind 8 layers: spiral 0.28 → 0.13 s,
  Lebus 0.47 → 0.59 s.
- **Keys – 0409's known point 4:** core table keys spiral 4,270 → 5,146, Lebus 6,518 → 7,194; on the drivers after
  Blender's thinning spiral Drum turn 669 → 649, Level wind 17 → 17; **Lebus Drum turn 1,313 → 1,350, Level wind
  591 → 1,149** (the eased crossovers need more keys on the level wind; still far below the drum's table). Demo hoist
  drum 3,410 → 3,951.
- Local: 370 spool tests passed (`test_spool*`, `test_drum_side_0409*`, `test_cable_speed`, `test_spool_leave`,
  `test_spool_model`, `test_spool_standins`).
- **Existing tests changed** (numbers that honestly changed): `test_spool_core` – Lebus a move per piece (eased lattice),
  rounding tolerance, carousel climbs now move off the wall (dr checked on the flat runs, the climb's total offset
  is the same d · climb / 2π); `test_spool_independent` – the reference carousel uses the new climb, Lebus "still" =
  under 2e-5 m (see open point 1); `test_drum_side_0409_independent` – the valley may lift ≤ 0.002 D, parallel runs
  ≥ 0 and < 0.1 D (measured 0.0014 d; 0.062 d after a 20° zone); `test_spool_standins` – climb pieces 1.7 … 11.7 mm
  (cut where they bend), still all below KEY_GAP.

**Runs:** 3 on the branch, all green, none red: one lane run (fe50c34, 16 min), the one `[full run]` (5e28db0;
3.6 h from push to green – a narrow share while many tasks built), and the merge's run after the claim (e0d9320,
full because `main` brought shared files, 32 min); then the fast-forward of `main`. The claim was held by others
for ~4.5 h (0494, 0495, 0304, 0488, 0490); taken over from 0490 after 45 min without a push.

**Open points / follow-up tasks:**
1. (0492, `blender/spool.py`) Blender's `thin()` (RDP, 0.5 mm) may drop the zone-edge key where the eased lattice
   starts, so the level wind creeps ≤ 0.26 mm along a parallel run of a Lebus drum. Keep the zone-edge keys there too.
2. (0492, pre-existing, measured the same before) After switching the test drum to Lebus the read-back of where the
   rope leaves is 32.6 mm off – the wound amount is not read again on a groove switch.
3. A Lebus groove exactly as wide as the rope (pitch = d) gives 0.993 d in the crossovers: the wraps lean there, so
   their true distance is p · cos(lean). Geometry, not a fault; the default pitch is 1.06 d. 0492 may warn below ~1.01 d.
4. The carousel climb starts with a bend of about atan(1.8 d / r) at the core (14° on a carousel with d / r = 0.125,
   under 3° on real ones). A climb longer than a whole turn cannot keep 0.996 d (the app always uses 90°).
5. The 20° crossover bends ~2° per d/8 by itself (a narrower zone must bend more).
6. The private demo kit uses `core/spool.py` through the app: its drums and carousel will look different (no sinking
   layers). The lead may ask the owner to run the kit's workflow by hand.

**Owner's check:** in your private cable-lay demo, open 4 Motion > Drums and carousels, set a drum to **Lebus** and
wind it full (On it at start = what it holds). Look at the outer layers where they cross: they no longer sink into the
layer below, and the rope runs into and out of each crossover without a kink.
