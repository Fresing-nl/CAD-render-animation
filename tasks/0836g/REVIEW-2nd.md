# Review of task 0836g – Choose, place and change vehicles (second AI, GPT-6 Codex, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed

## Faults (most serious first)

- `blender/vehicle_sets.py:200–204,326–346`, `blender/vehicles.py:759–767` – Shuffle can delete the user's cargo. Run `queue(scene, 3)` from `tests/test_vehicle_sets.py`, parent a separate cube called Cargo to the third trailer and shuffle. The trailer still counts as untouched. The removal takes every child with it. Cargo was gone from `bpy.data.objects`.
- `blender/ops_vehicles.py:254–268`, `blender/vehicle_ahead.py:155–172` – a change waiting for shapes finds its target again by name alone. I held the callback passed to `when_ready`, renamed the target box trailer and gave its old name to a refrigerated trailer. Running the callback turned the refrigerated trailer into a curtain trailer and left the box alone. In a separate run I set `lock.ON[0]` before completion. The normal check said Client view was locked, but the callback still changed dirt from 0.25 to 0.723.
- `blender/vehicle_sets.py:200–218,327–346` – in a fresh three-trailer queue (seed 2), switch the first one's lamps off, move the second 4 cm sideways and turn the third 2°. Shuffle replaced all three, restoring braking lights, zero offset and zero turn. The mark skips lamps and rounds metres and radians to one decimal. The test moves a vehicle 3 m.
- `core/vehicles/page.py:115–133,233–237` – Random silently breaks a lock. Start with `PG.Page(PG.sample(V.design("van_medium")))`, lock `length` and call `random(2)`. L1 became L5 on a large van. Length still showed locked and `said` was empty. The lock test covers paint, type and design.
- `core/vehicles/page.py:227–228,239–244`, `blender/vehicle_sets.py:28,125` – select two curtain trailers, the first plain with parking lights and the second with the line scheme. In Change set just the first colour to RAL 6018 and lamps to Off. The operator reported two changed. The second lost its stripes, name and other colours. The first still had parking lights. The whole paint record is copied and the old lamp state always wins.

## Smaller points

- The Assets picker entry is missing as the report says. The side panel, guide, tour and PC check are present. The lesson and Keep open are separate work.
- The task also changed the camera doors test's starting tile, lamp display size and helper pool. I found no private equipment or client material in the changes or pictures.

## Done when, line by line

1. The type and design pictures, live choices, Random and click placement are present. Slope and lane placement passed. Cars and machines await designs.
2. Place and heading survived Change. Locks, selected edits and delayed changes have the faults above.
3. All four ways of placing a set are present. Lane, density, spacing, lamps, seed and ordinary deletion checks passed. Shuffle misses some edits.
4. Newest shape and conversion of plain quay vehicles are by request. Both passed.
5. The report times 500 placed, shuffled and reopened in both scenes. It describes 25,000 objects for the larger test. Shuffle took 57–72 s there with shapes cached.
6. Undo steps and Client view checks are present on the main actions. Delayed completion misses the lock check.
7. Fields use their sort and heading. One type-specific label remains in `core/vehicles/page.py:64` for the trailer frame.

## What I could not check (and why)

All 40 tests in `test_vehicle_sets`, `test_vehicles_many` and `test_vehicle_ahead` passed at `79f3bc923` on Linux with Blender 5.2.3 as a Python module. I simulated the delay at the callback boundary. I did not repeat interactive workspace switching, mouse and undo checks, the 500-vehicle timings, Windows or the full CI run.
