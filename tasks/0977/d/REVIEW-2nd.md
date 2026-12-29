# Review 0977d – Milling (second AI, Codex GPT-6, 29 Dec 2026)

**Verdict – faults, follow-up needed.** Main `28d8ce63d`, Linux. Keep generated programs off the machine pending independent checks. The axis check is in `core/cnc_run.py`. The named `core/travel_check.py` checks asset licences. Paths below start in `fresing_render/`. Slashes between program blocks mean new lines, with M30 at the end.

## Faults, worst first

1. **The generated program rapids into solid stock.** Use `tests/test_toolpath_core.py` boxes in mm. Stock X,Y ±20, Z 0–20, finished X,Y ±15, Z 0–10. Draft, 0°, roughing None (guide 090-motion/130-milling, line 414), flat Ø10 T1 finishing. Lines 10–13 are `G0 Z25 / G0 X-15 Y-15 / G0 Z11 / G1 Z10 F520`. Nothing has cut yet. Line 12 plunges 9 mm into intact stock at rapid speed. `core/toolpath.py:1202–1205` uses finished height plus clearance. Checking only against the finished part gives zero gouge.
2. **Travel misses the tool change and the longer tool.** Use `gcode.Schedule`, `Timing(changer=…)` and the same piece moves as Build (`blender/gcode.py:1950`). Both gave an empty breach list.
   - X 0–100 mm, `Changer(position=(150,0,20))`, `T2 M6 / G0 X10`. Schedule samples at 24 fps reach X150 at 2.04 s, 50 mm beyond travel. `core/cnc_run.py:103–107` skips TOOL, including the trip to the changer.
   - Z 0–50 mm, T2 30 mm longer than T1. `T1 M6 / G43 H1 / G0 Z10 / T2 M6 / G43 H2 / G0 Z40`. With changer lengths 0,30 mm and offsets 0,0.030 m, `_lift` ended at +30. Build sends Z70 to the joints (`blender/gcode.py:1427–1435`), checks Z40.
3. **Arc peaks disappear between travel samples.** `G0 X98 Y20 / G3 X98 Y20 I-98 J-20 F600`, X −110…99 mm. No breach, though X reaches √(98²+20²) = 100.020 mm. Worse, `G0 X10 / G3 I-10 J0 P16 F600`, Y ±5 mm, passes all 16 checks at Y0 while reaching ±10 each turn. `core/cnc_run.py:90–95` takes 16 samples regardless of turns.
4. **A full circle can vanish altogether.** `core/gcode.py:1176–1188`. Read `G0 X10 / G3 I-10 J0 F600`. Only the rapid remains, no problems. With no end point a centre-format circle returns to its start. P defaults to one. The omitted path is 62.832 mm, 6.283 s at this feed. Adding P1 restores it.

Review in progress. Stock calculations, further program checks and fix rows to follow.
