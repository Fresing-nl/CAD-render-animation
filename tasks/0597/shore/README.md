# Study 0597, piece S – waves that break on a shore (on study 0571's terrain)

Prototype only (plain Python + NumPy, no Blender, no SciPy); nothing here is app code. An invented coast only.
All timings: one core of the web machine (`taskset -c 1`, 4 cores shared with other work at the time), median of 5.

| File | What it is |
| --- | --- |
| `shore.py` | **0312's `tools/vessels_proto/shore.py`, copied unchanged** from branch `task/0312-study-vessels-on-the-sea` (straight-beach tables) |
| `coast.py` | the invented coast (bay + sandbar, headland, island, dunes) as a `Terrain` of `tasks/0571/outdoor_proto/terrain.py`; `straight()` = 0312's plain beach; `DepthField` = depth + slope, bilinear |
| `rays.py` | dispersion, wave rays (midpoint steps, Snell at the edge, ray-tube amplitude with a caustic cap), gridding (first arrival), eikonal by fast sweeping + transport |
| `shore2.py` | the sea's rows (`core/sea.Spec`) → per-wave maps (residual phase, amplitude factor), breaking carried along rays, white water, run-up (Stockdon 2006), wet sand, grouping rows (k-means / lattice) |
| `measure.py --part round1` | `results/round1.json`: 0312's tables on today's sea (Calm / Bft 5 rows and the Spec types' rows) |
| `measure.py --part straight` | `results/straight.json`: rays vs 0312's tables on its straight beach; eikonal vs the exact answer; flux between rays on the coast |
| `measure.py --part eikonal` | `results/rays_vs_eikonal.json`: rays vs eikonal on the coast (times at 4 m and 2 m, phase / amplitude differences, holes, crossings, kinks) |
| `measure.py --part maps` | `results/maps.json`: how many maps (rows too short to need one; k-means groups vs a lattice of periods x directions; texel size; MB) |
| `measure.py --part breaking` | `results/breaking.json`: surf zone, breaker height / depth, run-up per ocean type on three cuts |
| `measure.py --part scale` | `results/scale.json`: how a group's map is handed to each row (local depth / by omega / none), error against all rows traced |
| `measure.py --part cost` | `results/cost.json`: time to make maps per wave and grid; ns per point per row of the surface (open sea vs band) |
| `pictures.py` / `--clip` | `img/coast_depth.png`, `img/rays.png`, `img/surface_t.png`, `img/runup.png` / `img/shore.mp4` |
| `test_shore2.py` | pytest: straight beach = 0312's tables, flux, deep water = the Spec's own height, phase continuity, eikonal, wet sand |
| `INTERFACE-0571.md` | what 0571's O1 / O5 must give the Sea lane |

Run: `taskset -c 1 ~/venv/bin/python tasks/0597/shore/measure.py --part <part>`;
`~/venv/bin/python -m pytest -q tasks/0597/shore/test_shore2.py` (~20 s).

Formulas named from memory, not checked at their source here: the ray equations (Mei; Dean & Dalrymple), fast sweeping
(Zhao 2005), Stockdon et al. 2006 (run-up), Hunt 1959, McCowan's 0.78.
