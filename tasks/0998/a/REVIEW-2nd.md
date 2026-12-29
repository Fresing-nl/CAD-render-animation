# 0998a – Lifting and cable · 29 Dec 2026

**Verdict – faults need follow-up.** The same lift can show red and green at once. Reviewed main `74089d2b9` (0.2.725), Blender 5.2.3 through Python on Linux. Paths below start in `fresing_render/blender/`.

## Faults

1. **0967 – Shuffle discards a driven shape.** In `tests/test_vehicle_motion_kept.py` use `queue(scene)`. Give the second trailer its own mesh copy, add Basis and Raise shape keys and raise vertex 0 by 1 m in Raise. Drive its value with `(frame-1)/20`. At frame 21 it read 1. At frame 1 `hands_on` returned an empty set. Shuffle replaced all three trailers. At 21 none had shape keys. `vehicle_loads.py:41–60` checks object and mesh animation but misses the separate shape key data. `vehicle_sets.py:261,402` then allows removal.

2. **0870d × 0972 × Lift path & checks – the live checks miss a cable overload.** Repeat `tests/test_cable_lift_app.py:511–550` with TWO slings, first row only, 8 t counterweight, typed 6 m spread, no separate load. At frame 185 compare `lifting.readout` and its line pull with `lifting_path.live_rows(..., force=True)`. At 0 kg/m both readouts say unchecked. At 10 kg/m gross is 884.3 kg. At 3,000 kg/m it is **60.65 t against 12.80 t, 474% red**, line pull red too. Across all three, C1 stays **0.45 t, 4% green**, C10 **0.05 t, 1% green**. The chart adds the suspended load (`lifting.py:1219–1244`). The live checks take only the selected load and ordinary rigging (`lifting_path.py:50–67,141–142,251–258`, `ui_lifting.py:918,985`).

   Choose the built animation as the lift path. With 3,000 kg/m, `lifting_path.check(build=False)` tested 735 moments over frames 1–489. Worst C10 stayed **1% green**. C1 did go red for a different reason, outside the chart at frame 356.14, still at 0.45 t. The search uses the same load throughout (`lifting_path.py:590–601`).

3. **0961 – six boxes ride for the weight of one.** Start `tests/test_transporter_pair.py:434–448`. Before Build, give the steel box an Array modifier, count 6, relative offset (0, 0, 1.001). Reverse 20 m. The panel calculation gave 31.4 t, **14.05 t per line**, Build gave no warning and 857 frames. Clear keys, apply the modifier and repeat. Same 2 × 2 × 6.005 m stack, same destination, now 188.4 t, **53.3 t per line against 48.8**, warning and 1,859 frames. `ground_drag.py:212–215` marks the evaluated shape. `transporter_load.py:405–423` ignores that flag and weighs the original mesh.

4. **0967 – Remove drops the load’s other parent.** Repeat the keyed mixer hold in `tests/test_vehicle_motion_kept.py` with Cargo already parented to an independent empty at X = 12 m, identity parent inverse. Keep the Child Of hold on the mixer and move it +7 m as in the test. Remove says “it stays where it was”. At frames 1 and 20 Cargo went from X = **15 and 17 m to 3 and 5 m**. The parent became Cargo stand. `vehicle_loads.py:94–104,127–145` replaces the existing parent with the hold offset alone.
