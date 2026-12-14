# 0597 – independent check of four prototypes (floaters, travel, shore, r1)

By a helper that wrote none of the code; its job was to break it. Written down by the worker from the checker's
report (10 Dec 2026). Scripts `check_*.py` and their numbers `out_*.json` are in this folder; every line below
reproduces with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 taskset -c 1 ~/venv/bin/python …`
from this folder. Measured on 1 core of the shared 4-core web machine, no graphics card; nothing in Blender, no render.

Folder tests, once each: floaters 10 passed (75 s) · travel 16 passed (2 s) · shore 11 passed, 8 divide-by-zero warnings
from `test_shore2.py:49` (12 s) · r1 19 passed (13 s).

## 1. floaters (`floaters2.py`)

| Claim | Verdict | The checker's numbers |
| --- | --- | --- |
| (a) same in = same out, bit for bit | CONFIRMED | 12 bodies hitting each other on Storm, exact / body / plain, two fresh runs each: every array equal (52 / 179 / 19 hits) |
| (b) one floater alone = among 99 others | CONFIRMED | 100 bodies 60 m apart, wind, a vessel's waves, North Sea and Storm: largest difference 0.0 |
| (c) momentum kept in hits | CONFIRMED | 80 bodies, 47 pair hits in one call: 9.8e-18; 772 hits in 10 s: ≤ 1.1e-16 per call; angular momentum of a two-body hit unchanged |
| (d) at rest on flat water, right draught | CONFIRMED | 9 kinds, 120 s: moved ≤ 2.7e-12 m, displaced water / weight 1.000000. After a drop bodies still slide 0.4–2.9 cm/s after 3 min (sideways only quadratic drag) |
| (e) "body" water reading vs exact | DIFFERENT | stated container 7.1 mm rms / 79 mm worst (North Sea), 11.9 / 186 mm (Storm); the box's 54 points at any heading: **10.6 / 158 mm** and **19.2 / 360 mm**; water speed rms 0.02 m/s, worst 0.27–0.38 m/s. Pallet 1.0 / 13 mm and 1.2 / 20 mm. A 30 m barge: 68 mm / 0.69 m and 143 mm / 1.91 m – "body" is not for big bodies. "exact": 4 vs 8 Newton steps ≤ 1e-11 m; vs `Drawn.height` ≤ 4e-13 m |
| (f) roll ±15° (calibrated) vs ±19° (0312's damping), Bft 4 | CONFIRMED, with a caveat | their seed, 600 s: 14.68° / 18.91° reproduced. Seed 7, 1200 s: **14.97°** (largest 25.8°) vs **19.99°** (largest 36.7°); moves ±0.4° / ±1°. Caveat: the container does not stay beam on (its heading goes round the full circle) and drifts 329 m in 10 min with no current and no wind |
| (g) no energy gain in a regular wave | CONFIRMED with all terms on; BROKEN in one corner | 2.55 / 3.0 / 3.96 / 6 / 9 s waves, 10 min: amplitudes constant after 1–2 min. `cd=0` with `damping="none"` on the North Sea type: NaN at 86.8 s |
| (h) why wave drift is ~9 × too fast | FOUND | not the Stokes term: the **pressure term** (hydrostatic up to the drawn surface, no decay with depth) on a body whose heave and roll lag the water near its own periods, with anything that damps the motion relative to the water. Regular 2.55 s / 0.05 m wave: 0.255 m/s vs Stokes 0.0038 – a mean push of 164 N where a wall reflecting the whole wave gets 76 N. North Sea, held by a soft spring: mean push 899 N; the 26 rows under 4.5 s alone 750 N, the 38 longer rows 68 N. The direction changes with the seed. Smaller: no pressure decay (heave 1.108 × the wave at 6 s); the sideways added mass changes in time without its momentum term; the Stokes term may count twice for a body that follows the water |

## 2. travel (`travel.py`)

| Claim | Verdict | The checker's numbers |
| --- | --- | --- |
| (a) straight run = encounter-frequency closed form | sign and periods CONFIRMED; "0.02 %" DIFFERENT | own ω_e: head sea 8 s at 12 kn → 5.354 s (measured 5.35388); a 3 s wave overtaken → 9.4345 s (9.43451); following 8 s → 15.818 s; beam 8.000 s. Time domain vs closed form on the checker's waves: up to **0.11 %** of the peak (bow quarter, 6 s wave, 25 fps), 0.05 % pitch – inside the 1 % test limit |
| (b) 0 kn = 0403's `spec_motion` | CONFIRMED against the untrimmed terms | vs `raw_rows` × gains ≤ 0.006 % of peak; vs `spec_motion` itself (it drops small terms) 1.7–5.3 % of peak |
| (c) frame rate does not change the motion | CONFIRMED | 24 / 30 / 60 vs 240 fps: roll ≤ 0.00027°, pitch ≤ 0.00012°, heave ≤ 0.0013 mm |
| (d) thinned keys within ~1 mm / 0.01° | CONFIRMED | 180 s S-run in Storm: ≤ 1.12 mm / 0.0105° at half frames; 3,850 keys instead of 27,006 |
| (e) a current | CONFIRMED for the waves; one gap | standing still over the ground → the row's own period; drifting with the current → the water's own period. Gap: planing / speed damping use the speed over the ground, not through the water (nothing shows today: the speed damping is 0) |

Edges: no rows (flat sea) → IndexError; a one-frame track → IndexError; uneven frame times → silently wrong; a clip that
starts in the middle of a turn differs from the full run by up to 2.07° of a 2.19° roll peak (0.24–0.36° after 60 s).

## 3. shore (`rays.py`, `shore2.py`)

| Claim | Verdict | The checker's numbers |
| --- | --- | --- |
| (a) Snell's law on a straight beach | CONFIRMED | three own beaches: sin θ / c constant within 3.5e-7 … 2.6e-4 at 10 / 5 / 2 / 1 m |
| (b) shoaling by energy flux | CONFIRMED | error 2e-7 … 3.2e-4 with refraction; straight in ≤ 6e-8 |
| (c) breaking | rule CONFIRMED, the table scatters | rule: Hs ≤ 0.78 × depth. `results/breaking.json`: breaker Hs / depth 0.752 … 0.846 over the 12 cuts. Slopes used: "1:15" headland is 1:13, "1:60" bay is 1:66, "~1:32" is 1:30 |
| (d) edge cases | partly BROKEN | 80–87° fine. 89°, −89°, 120°, 180° (from the land): no crash, but the map is 0 on every wet node while `measure.truth` gives such a row height 1 – a jump at 87.13°. Exactly 90° → ValueError "array is too big". Cliff at 75°: 2 % of wet nodes 0. No NaN, no hang |
| (e) Stockdon run-up | CONFIRMED | North Sea plain beach 0.60388 m (same), Atlantic headland 2.08943, North Sea bay 0.49494. For flat beaches (Iribarren < 0.3: bay 0.089, plain 0.197) Stockdon's own dissipative form would give 0.517 m. `stockdon` with Hs = 0 or Tp = 0 → ZeroDivisionError |

## 4. r1 (`drive_vessel.py`, `drive_standin.py`)

| Claim | Verdict | The checker's numbers |
| --- | --- | --- |
| (a) deterministic | CONFIRMED | 4 kinds, live drive with irregular ticks and a current, 4 piloted plans: bit for bit, also between two processes |
| (b) steady circle = `r_min` | CONFIRMED | all 9 presets within 2e-5 (CTV 45.50005 vs 45.5 m) |
| (c) stopping distance within 2 % | CONFIRMED for full astern at once; DIFFERENT for Space | model −0.29 % (CTV), −0.04 % (PSV), −1.7 % (RIB). **Space on a vessel without DP: CTV +18 %, tug +29 %, yacht +36 %, RIB +45 %** – astern ends at 0.2 m/s, then she creeps on for minutes |
| (d) crab angle in a 0.6 m/s cross current | DIFFERENT (small at 10 kn) | geometry right, on the line within 3.8e-9 m, but the speed over the ground is +0.67 % at 10 kn, +6.5 % at 3 kn, **+33 % at 1 kn**; crab angle off by 0.04° / 1.2° / 8° |
| (e) edge cases | partly BROKEN | two identical points: spline → LinAlgError; a doubled or NaN point in the middle: the path is NaN and the vessel drives at top speed until `max_t`. Reverse at go = −1: **RIB 55 kn astern (40 ahead), CTV 26.0 (26 ahead), tug 14.1 (13 ahead)**. `step` with dt ≥ 4 s runs away. `go = 5` is not clamped. The BARGE preset makes a model of its own |
| (f) lever at 0 only slows down | CONFIRMED – but it slows down too well | see fault 2 |

## Faults, most important first

1. **floaters – false wave drift** (`floaters2.forces` / `step`): ~0.5 m/s on a 1–2 m sea with no current and no wind, direction by the seed. `python check_floaters_gh.py regular 2.55` · `python check_floaters_h3.py`.
2. **r1 – lever at 0 brakes harder than astern** (`VesselModel.step`): PSV from cruise to 0.1 m/s 2.8 lengths with lever 0, 3.0 with full astern; CLV 1.7 vs 4.0; jack-up 1.2 vs 5.0. `python check_r1_coast.py`.
3. **r1 – astern as fast as ahead or faster** (`c_astern` is also the reverse top speed). `python check_r1.py e`.
4. **r1 – a doubled or NaN path point** (`drive_standin.Curve` / `plan`).
5. **r1 – DP hold loses a 0.6 m/s current**: 0.3 m/s → 1.5 m off for good; 0.6 m/s head-on → 64 m off after 10 min and still going. `python check_r1.py g`.
6. **r1 – Space without DP runs 18–45 % past the preset's stopping distance.** `python check_r1.py c`.
7. **r1 – ground speed too high in a cross current** (`VesselModel.pilot`). `python check_r1.py d`.
8. **travel – crashes and silent wrong answers at the edges** (`travel.motion`). `python check_travel_edges.py`.
9. **shore – waves along or off the shore** (`shore2.make_maps`, `stockdon`). `python check_shore.py d`.
10. **floaters – "body" reading worse than stated**, and not for big bodies. `python check_floaters_e.py`.
11. **floaters – no guard, no linear sideways damping.** `python check_floaters_gh.py irregular 3`.
12. **travel – 0 kn differs up to 5.3 % of the peak from `spec_motion`** (which trims small terms); speed over the ground used where speed through the water is meant.
13. **r1 – no clamps** (`go` above 1, the BARGE preset, big time steps).
14. **shore – table labels** and breaker ratios 0.75–0.85.

## Not checked

Nothing in Blender, no picture. Floaters: a third seed for the roll claim; whether the Stokes term counts twice; hits
against fixed things. Travel: turns and stops only against a finer time step. Shore: 87.2–90° for memory use; run-up
cases other than the three recomputed. r1: `allocate` (thrusters), `round1.py`, `demo_hull.py`, the heading channel, wind.
The wake (W) and under water (U) were not part of this check.
