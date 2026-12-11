# 0597 piece F – anything floats and can be hit, batched

No Blender in the solver (NumPy only); Blender 5.2.3 as a module only in `keys_blend.py`. Run every script with
`OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 taskset -c 1 ~/venv/bin/python <script>` from this folder (timed ones:
medians, one core; round 1 used core 0).

| File | What it is / does |
| --- | --- |
| `proto0312/floaters.py` | **Copied** from branch `task/0312-study-vessels-on-the-sea` (`tools/vessels_proto/floaters.py`): 0312's one-at-a-time solver. Changed only: import path, rows of 5 or 6 numbers (a row's own omega), `World.water` hook to read today's sea. |
| `proto0312/floaters_0312.json` | **Copied** 0312's `tools/vessels_proto/out/floaters.json` (its numbers of 23 Nov). |
| `floaters2.py` | The batched solver: bodies as 54 surface patches each, water read as drawn (`Water`: exact / plain / body), pressure + drag + wind per patch, roll / pitch / heave + slow surge / sway / yaw damping, added mass in momentum form, a guard, vessel and floater hits, keys thinning. |
| `test_floaters2.py` | 16 tests: `~/venv/bin/python -m pytest tasks/0597/floaters -q` (~90 s). |
| `round1.py` | 0312's measurements re-run on today's main with 0312's own solver → `results/round1.json`. Timed. Not re-run in round 2 (it does not use `floaters2.py`). |
| `roll.py` | The container's roll: natural period, 0312's damping vs none vs calibrated vs Cd_eddy 8, Bft 4 and the North Sea type, 20 min, seeds 107 and 7. `roll.py piece <sea 0/1> <seed> <variant>` (one run, ~1 min) → `results/roll_series/*.npy`; then `roll.py` → `results/roll.json`, `img/roll_before_after.png`. |
| `water_read.py` | Reading the water exact / 2 Newton steps / plain / body (linear guess, and refined by one Newton step – round 2), at any heading, container / pallet / 30 m barge → `results/water_read.json`. Timed. |
| `hits.py` | The tug glance again, floater ↔ floater momentum, Kelvin waves rocking a container → `results/hits.json`, `img/hit.png`. |
| `drift.py` | Drift of a container, a pallet and a buoy on the North Sea type, split by cause → `results/drift.json`, `img/drift.png`. |
| `drift_check.py` | Round 2: wave drift without current / wind – regular waves (`regular T:a …`: container free and held by a soft spring, pallet, buoy vs Stokes drift and the wall limit) and the North Sea type (`northsea [held container pallet buoy] [variant=…]`; variants: rows longer / shorter than a period, no drag, no dampers …) → `results/drift_check_regular.json`, `results/drift_check_northsea.json`. |
| `cost.py` | ms per 30 fps frame for 1 … 1,000 floaters → `results/cost.json`, `img/cost.png`. Timed. |
| `keys.py` + `keys_blend.py` | Keys a 60 s Build leaves for 100 floaters after thinning, and their size in a saved project → `results/keys.json`. |
| (checker) | The checker's scripts write next to themselves: one output of round 2, `tasks/0597/check/out_floaters_h3_all.json`, is the North Sea push after fix 1 only (347 N); the rest was re-measured with `drift_check.py` here. |

Ours (not from a formula): roll damping 3 % of critical + eddy Cd 4, heave damping 10 % of critical, slow surge / sway /
yaw damping with a 60 s time constant relative to the water, added mass 0.5 / 1.0 x the wet volume's water and +20 %
inertia, patch drag Cd 1 (water) and 1 (air), guard limits 15 m/s relative to the water and 6 rad/s.

**Round 2 (after the independent check, `tasks/0597/check/FINDINGS.md`):**
1. Pressure: hydrostatic to the still level + each row's wave part falling off with depth (Froude–Krylov:
   cosh k(z+h) / cosh kh, deep e^(kz); Wheeler-stretched like the orbital speed). Round 1 took rho g (eta − z) all the
   way down – the main cause of the false wave drift.
2. Added mass in momentum form: d/dt [m v + ma (v − u_water)] = F (the water's acceleration pushes the added mass by
   itself; a wetted volume that changes no longer changes the speed).
3. The Stokes term is dropped (default `stokes=False`): a body that follows the water gets the waves' drift by itself.
4. Mode "body": the linear guess of the patches' rest points is refined by one Newton step per patch; bodies longer
   than 10 m (`BODY_MODE_MAX`) read exactly.
5. Slow surge / sway / yaw damping and a guard (a body with no number stops the run with its id; speeds past the limits
   are clamped and counted in `info["clamped"]`).
