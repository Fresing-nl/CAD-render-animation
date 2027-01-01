# 0998c – Vehicles, trains and buses · 29 Dec 2026

**Verdict – faults need follow-up.** Reviewed main `de7bea1ea` on Linux with Blender 5.2.3 through Python. Paths start in `fresing_render/`.

## Faults

1. **0974 × 0894b × 0888b – a refused Change loses lamp keys.** Add `truck("mixer","8x4")` from `tests/test_vehicle_ready.py`. Key location at frame 1 on its first child light (`lamps.LIGHT`), parent Cargo to that light. As in `tests/test_trains_0974.py:116–149`, force a logo failure by making `B._logo_shapes` raise ValueError. Call `vehicle_sets.change_all` with the original choices plus `word="ABC"`. Zero changes reported, but the first beacon now had no action and Cargo hung from the truck root. Same with `bus()` from `test_bus_open.py` and a parked curtain trailer. `blender/vehicle_sets.py:180–187` refreshes even the refused vehicles. `blender/lamps.py:834–853` deletes their lights. The electric locomotive used by the refusal test had zero such lights. This tests a forced refusal and keys on a generated light.

2. **0929 – an unchanged plate loses nine tenths of its weight and the overload warning.** In `tests/test_transporter_pair.py:434–448` replace Box with a horizontal 50 × 50 m plane centred at (mx, my, 1.5). Keep Weight automatic. Build the same reverse drive, clear keys, set only plane scale Z to 0.1 and build again. All points stay put. `shapes_weigh` went from 196.25 to 19.625 t. The panel went from 55.3 to 11.1 t per line against 48.8 allowed. Build went from “Too much” to no warnings. `blender/transporter_load.py:400–424` assumes 10 mm for open faces, then scales that thickness too. A synthetic plate isolates the estimate.

3. **0836g × 0931 – Remove set drops a keyed load without a word.** In `tests/test_vehicle_keeps.py` make `queue(scene)`. Give two unparented `cube(scene, "Cargo")` objects Copy Location targeting the second trailer. Key location at frame 1 on just the second cube before adding the constraint. Both stood at (−22.423, 0, 0) m. `T.by_hand` was true. After `T.remove_set`, the first stayed there, the keyed one jumped to (−4, 0, 1.8) m. Both constraints went and `L.SAID[0]` was empty. `blender/vehicle_loads.py:127–150` keeps the world position for an ordinary constraint only if unkeyed and unparented. Only the app's own hold gets the stand and message here. This uses Blender's Copy Location.

## Checks and limits

- **0836g, 0883m, 0888b, 0893a, 0894b, 0905b, 0931, 0974.** 43 tests passed before I stopped the wider run during the ready paints. They covered train widths, numbers, logos, refusals, loads and Shuffle. In a separate page check, changing one door still replaced the second truck's fittings. Already in 0954, excluded here.
- **0890b, 0929, 0936 and the shared vehicle page.** 16 further tests passed for saving each type, changing a group, moving fittings, ramp contact at four lengths, bus sign geometry, reversing a pair, crane bar updates and the sea sheet. In the two-crane example the bar at 50% rose from 79% to 108% between 1 and 1.5 m waves.
- Public examples only. No private material seen in the changes inspected. No Windows, GPU, undo in the desktop app, visual approval or full suite. The bus was built directly while off the menu.
- Second AI, Codex (GPT-6). Brief assigns GPT-6.3 Astra · High. Exact picker and effort unavailable. High suited the load and animation checks.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Refresh lights only on vehicles that changed | blender/vehicle_sets.py, tests/test_trains_0974.py | S |
| Measure open faces in world space before applying plate thickness | blender/transporter_load.py, tests/test_transporter_pair.py | S |
| Keep keyed loads in place or warn before removing the constraint | blender/vehicle_loads.py, tests/test_vehicle_keeps.py | M |
