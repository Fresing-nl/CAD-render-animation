# 0998c – Vehicles, trains and buses · 29 Dec 2026

**Verdict – faults need follow-up.** Reviewed main `de7bea1ea` on Linux with Blender 5.2.3 through Python. Paths start in `fresing_render/`.

## Faults

1. **0836g × 0931 – Remove set drops a keyed load without a word.** In `tests/test_vehicle_keeps.py` make `queue(scene)`. Give two unparented `cube(scene, "Cargo")` objects Copy Location targeting the second trailer. Key location at frame 1 on just the second cube before adding the constraint. Both stood at (−22.423, 0, 0) m. `T.by_hand` was true. After `T.remove_set`, the first stayed there, the keyed one jumped to (−4, 0, 1.8) m. Both constraints went and `L.SAID[0]` was empty. `blender/vehicle_loads.py:127–150` keeps the world position for an ordinary constraint only if unkeyed and unparented. Only the app's own hold gets the stand and message here. This uses Blender's Copy Location.
