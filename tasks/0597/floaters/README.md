# 0597 piece F – anything floats and can be hit, batched

No Blender in the solver (NumPy only); Blender 5.2.3 as a module only in `keys_blend.py`. Run every script with
`OMP_NUM_THREADS=1 taskset -c 0 ~/venv/bin/python <script>` from this folder (timed ones: medians, one core).

| File | What it is / does |
| --- | --- |
| `proto0312/floaters.py` | **Copied** from branch `task/0312-study-vessels-on-the-sea` (`tools/vessels_proto/floaters.py`): 0312's one-at-a-time solver. Changed only: import path, rows of 5 or 6 numbers (a row's own omega), `World.water` hook to read today's sea. |
| `proto0312/floaters_0312.json` | **Copied** 0312's `tools/vessels_proto/out/floaters.json` (its numbers of 23 Nov). |
| `floaters2.py` | The batched solver: bodies as 54 surface patches each, water read as drawn (`Water`: exact / plain / body), pressure + drag + wind per patch, roll / pitch / heave damping, added mass, Stokes drift, vessel and floater hits, keys thinning. |
| `test_floaters2.py` | Tests: `~/venv/bin/python -m pytest tasks/0597/floaters -q` (~90 s; the storm test ~70 s of it). |
| `round1.py` | 0312's measurements re-run on today's main (old sea and today's Bft 4 sea as drawn) → `results/round1.json`. Timed. |
| `roll.py` | The container's roll: natural period, 0312's damping vs the calibrated one, 10 min on Bft 4 and the North Sea type → `results/roll.json`, `img/roll_before_after.png`. |
| `water_read.py` | Reading the water exact / 2 Newton steps / plain / body: errors and cost → `results/water_read.json`. Timed. |
| `hits.py` | The tug glance again, floater ↔ floater momentum, Kelvin waves rocking a container → `results/hits.json`, `img/hit.png`. |
| `drift.py` | Drift of a container, a pallet and a buoy on the North Sea type, split by cause → `results/drift.json`, `img/drift.png`. |
| `cost.py` | ms per 30 fps frame for 1 … 1,000 floaters → `results/cost.json`, `img/cost.png`. Timed. |
| `keys.py` + `keys_blend.py` | Keys a 60 s Build leaves for 100 floaters after thinning, and their size in a saved project → `results/keys.json`. |

Ours (not from a formula): roll damping 3 % of critical + eddy Cd 4, heave damping 10 % of critical, added mass 0.5 /
1.0 x the wet volume's water and +20 % inertia, patch drag Cd 1 (water) and 1 (air). Changed after first tries (kept in
`floaters2.py`): the added mass is also pushed by the water's acceleration (without it a container over-heaved: heave
1.36 m in a 1 m regular wave, now 1.19 m); roll / pitch damping acts on the turn relative to the water surface's own turn; the
separating-axes normal is turned from A's middle to B's (a pallet was pushed through the tug's hull before).
