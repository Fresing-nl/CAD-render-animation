# 1011e – Vehicles together · interim review
Hold the combined merge. The machine cab conflict needs both sides.
Already in main 979f138ee are 1000d and 0894e. Read 0979 → 1000e → 0958 first.
0891d and 0893b still need picture approval. Keep 1006a last for the shape list.
Combined checks in progress.

## Merge decisions
- Merge 9aed175554 (0891d) after ca6dacc7ca (0979). In fresing_render/core/vehicles/machine_parts/places.py at MODULES (line 264), taking the incoming block whole rolls the forklift's closed cab back to 2. Taking ours drops the new cab inputs and budgets. Keep **cab 3** from 0979 and **cabin 2, canopy 2** with T17 budgets and n from 0891d. Standing and walking stay as written. These are separate keys.
- 1000e b7f301c124 conflicts in TASKS.md and tasks/1000-what-the-evening-of-29-dec-found.md. Keep main's other rows and reports, add only the 1000e row and report. Queue pins 57405cd78 and 3efe7920a differ from the first two tips only in task documents. 0958 0a99d7d69e merges cleanly.
- Preserve the automatic merge in places.py:135–140, including min x, positive s × turn and s × 75. Taking the entire 0891d file loses 0979's hinge fix even with cab 3.
- 0893b (1dfb214ede), bodies/_inside.py:13–14. Take FLOOR, cages, pallets from _closed and BASE, INSET, post_positions, spaced, spans from _places. Both sets of callers remain.
- 1006a (ab11ae8698), bodies/beverage.py:158, curtain.py:205, livestock.py:176. Keep the 0893b blocks including all fields and **3** in each. 1006a's 2 identifies the earlier width correction alone. In modular.py:224–226 keep wheels just after the module version **and** the trailing share. A train thinned to its budget needs its own key. Keep WHEEL_VERSION 2. In tasks/1006-what-the-night-of-29-dec-found.md append only the incoming 1006a report to main's reports. Keep main's tools/ci_times.json as the base for train settlement.

## Blocking finding
1. **The shape recorder crashes before it can check the trains.** On this merge run tests/test_vehicle_shapes.py's measure on [spec.design("rail_container_60")] and consume the first result. KeyError 'T'. Line 48 drops the triangles after hashing. assembly.py:62,157–161 now counts them for modular.fair, even for one carriage. Neither --record nor a cold check can finish. This is in the test helper. The normal builder still supplies T.
   - **1006a · S** — preserve triangle counts in tests/test_vehicle_shapes.py, exercise the train budget path, then record on the combined tree.

## Geometry and saved shapes
2. **The back tyres go through the rear platform.** On the merged tree take spec.random_spec(174, {"kind":"truck"}). It accepts a day cab, 8×4 site truck, suction_dig on the road, 315/80R22.5, with no problems. tests/test_truck_frame.py:235 in_one_place returns two hits, each 620 × 270 × 50 mm (box overlap, with the surface also more than 40 mm inside the tyre). At axle 4, x −6.470 m, the platform spans z 986–1036 mm and covers both tread centres. Tyre crowns reach 1064 mm at Close, Near and Light. They show through the walking surface. One failing seed in 0–199 with kind held to truck.
   - **0894e · M** — clear the last axle under bodies/suction_dig.py:230, check the overhang in truck_space.py and add 174 to tests/test_truck_bodies_special.py.
3. **Random bypasses the new shape versions on every truck sampled.** With no locks, spec.random_spec(7) gives truck_long_round, curtain, made=2. version_now says design.2 body/curtain.3 cab/long_round.2 wheels.2. Compare these for 0–199. All 73 trucks disagree, all 127 vans agree. Hold kind=truck and 200/200 disagree, including beverage at 26 and livestock at 0. spec.py:709–745 returns early. truck_uses.py:384 starts with read (spec.py:660), then :436–447 and :550–568 finish the choices without dating them. The library lookup (blender/vehicles.py:407–423,704–718) can take an earlier random truck under the same key before looking at pieces. Even a fresh one meets the Old test (ops_vehicles.py:671).
   - **1006a with 0894e · S** — stamp the final generated spec in core/vehicles/truck_uses.py, check newly generated trailers too. Test both Random entry points and the project lookup. Leave existing saved instances alone.
