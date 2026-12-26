# 0597 piece R – round 1 re-run, vessel kinds, the vessel behind the drive / path tool

Machine: the web machine (4 cores, no graphics card), timed parts on core 0 (`taskset -c 0`) in round 1 and on core 1, one thread (`OMP_NUM_THREADS=1 taskset -c 1`) in round 2, median of 5; the
machine was shared with other agents (timings vary ~2x between runs).

| Script | What it does |
| --- | --- |
| `vessels_proto/` | **Copied from 0312** (branch `task/0312-study-vessels-on-the-sea`, `tools/vessels_proto/`): `hulls.py`, `presets.py`, `drive.py`, `measure_presets.py`, `measure_drive.py` unchanged except drive.py's `sys.path` line (two folders deeper); 0312's own results as `out_0312_*.json`. Running the two measure scripts writes `vessels_proto/out/`. |
| `round1.py` | Item 1: 0312's numbers re-run on today's main (hydrostatics of the 9 kinds, drive cost, smoothing, S-bend follow, push-on bow motion at Bft 3/4/5 – 0312's `components` and the same wind sea as a `Spec`, drawn – and on the ocean types North Sea / Baltic / Atlantic swell / Storm via `Drawn.height`) → `results/round1.json`. |
| `drive_standin.py` | The smallest stand-in of 0598's drive core by DRIVE-API v1's names: `Controls`, `ControlsMap.tick`, `State`, `Limits`, `record` (live drive, 30 Hz rows, sub-steps ≤ 20 ms), `Curve` (catmull = `core/camera_path`, spline = C2 cubic), `Target`, `Surface.flow`, `speed_plan`, `plan` (piloted). |
| `drive_vessel.py` | Item 2: `VesselModel(preset, reference)` – the vessel as a DRIVE-API `Model` (0312's 3-way model, crash stop from the preset, DP hold, pilot on the course over the ground, `allocate` to thrusters). |
| `test_drive_vessel.py` | 53 tests (round 1: 19; round 2: +34 for the checker's faults 1–7 – coasting > crash stop for every kind, astern top < ahead, DP hold in 0.3 / 0.6 m/s head-on and beam, Space ends within 5 % of the preset's stop and stands, ground speed in a cross current within 0.5 % at 10 / 3 / 1 kn, doubled / NaN points, go = 5, long steps, the barge). Round 1's: interface, deterministic, sub-steps, lever stays / helm returns, Space stops + holds (≤ 1 m, ≤ 1°), steady turn = `r_min` (2 %), stopping distance = preset's (2 %), 0.6 m/s cross current crab (≤ 0.5 m off, ≤ 0.5°), S-bend. `~/venv/bin/python -m pytest -q tasks/0597/r1/test_drive_vessel.py` (~40 s; 2 skipped = currents above that vessel's hold limit, tested by `test_hold_above_its_limit_says_so`). |
| `measure_model.py` | Items 2–4: model cost, S-bend per kind, current, DP in a current, stern from the Track, reference point midship vs pivot, the curve kinds → `results/model.json`, `reference.json`, `curve.json` (+ `.npy` tracks for the pictures). |
| `demo_hull.py` | Item 8: the public demo ship (bare ship + her deck crane, `demo_model/vessel.py`) meshed and run through 0312's hydrostatics, and through signed rays → `results/demo_hull.json`. |
| `pictures.py` | `img/drive_path.png`, `curve_vessel.png`, `current_crab.png`, `reference_point.png` from the results. |
| `results/round2_checker_*.json` | Output of the independent checker's `tasks/0597/check/check_r1.py c d e f g` and `check_r1_coast.py`, run unchanged on the round-2 code (from a copy in a scratch folder, so the checker's own outputs stay), copied here. |
| `FOR-0598.md` | Where DRIVE-API v1 does not fit a vessel (for the lead → 0598). |

Order: `round1.py`, `measure_model.py`, `demo_hull.py`, `pictures.py`.
