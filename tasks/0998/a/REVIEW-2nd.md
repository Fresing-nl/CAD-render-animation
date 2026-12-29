# 0998a – Lifting and cable · 29 Dec 2026

**Verdict – faults need follow-up.** The same lift can show red and green at once. Reviewed main `74089d2b9` (0.2.725), Blender 5.2.3 through Python on Linux. Paths below start in `fresing_render/blender/`.

## Faults

1. **0870d × 0972 × Lift path & checks – the live checks miss a cable overload.** Repeat `tests/test_cable_lift_app.py:511–550` with TWO slings, first row only, 8 t counterweight, typed 6 m spread, no separate load. At frame 185 compare `lifting.readout` and its line pull with `lifting_path.live_rows(..., force=True)`. At 0 kg/m both readouts say unchecked. At 10 kg/m gross is 884.3 kg. At 3,000 kg/m it is **60.65 t against 12.80 t, 474% red**, line pull red too. Across all three, C1 stays **0.45 t, 4% green**, C10 **0.05 t, 1% green**. The chart adds the suspended load (`lifting.py:1219–1244`). The live checks take only the selected load and ordinary rigging (`lifting_path.py:50–67,141–142,251–258`, `ui_lifting.py:918,985`).
