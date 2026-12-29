# Review 0977d – Milling (second AI, Codex GPT-6, 29 Dec 2026)

**Verdict – faults, follow-up needed.** Main `28d8ce63d`, Linux. Keep generated programs off the machine pending independent checks. The axis check is in `core/cnc_run.py`. The named `core/travel_check.py` checks asset licences. Paths below start in `fresing_render/`. Slashes between program blocks mean new lines, with M30 at the end.

## Faults, worst first

1. **Make can overwrite a different program without warning.** Make a path before saving the project, then save as A.blend. Put a different program in `A toolpath.ngc` beside A. With the original temporary file unchanged, `edited_by_hand` returned empty. Make again replaced X99 in the existing destination with X3. `blender/ops_toolpath.py:52`, `blender/toolpath.py:190–212` check the old step's file and write a different one. A first Make has no previous step to check either.
2. **A exports B's program.** In an unsaved project use `toolpath.write` with `G0 X1 / M30`. Save A.blend. Start a new unsaved project and write X2. Reopen A and run `toolpath.save_copy`. The exported file said X2. Both used the same temporary `Project toolpath.ngc`. `blender/toolpath.py:142–152,163–174`, `blender/gcode.py:651–670` prefer that file to the embedded copy. The edit test notices the difference on regeneration, but Save as… still exports B.
3. **Zero Lift out breaks a tool change.** Set `Changer(atc=True, start_tool=1, pockets={1:1,2:2}, stations={1:(0,0,0),2:(50,0,0)}, approach=0)`. From home schedule `T2 M6 / G0 X1`. IndexError at `core/toolchange.py:461`. No first leg, so no last phase to mark “drop”. Zero is allowed (`blender/props.py:3743–3745`).
4. **The generated program enters solid stock at rapid speed.** Use `tests/test_toolpath_core.py` boxes in mm. Stock X,Y ±20, Z 0–20, finished X,Y ±15, Z 0–10. Draft, 0°, roughing None (guide 090-motion/130-milling, line 414), flat Ø10 T1 finishing. Lines 10–13 are `G0 Z25 / G0 X-15 Y-15 / G0 Z11 / G1 Z10 F520`. Nothing has cut yet. Line 12 plunges 9 mm into intact stock at rapid speed. `core/toolpath.py:1202–1205` uses finished height plus clearance. Checking only against the finished part gives zero gouge.
   - **With both tools too.** Same boxes, Normal, flat Ø10 T1 then ball Ø10 T2, Leave stock 2 mm. Of all T1 segments whose XY centre comes within 5 mm of (−15,−15), the lowest Z was 12.12. Line 1680 rapids T2 to Z11 there, 1.12 mm into remaining stock. With 0.3 mm leave the same point was clear at Z10.42.
5. **Build uses an old subroutine after an edit.** On the test gantry (`tests/test_gcode.py` setup), X travel −110…99, build `o<pocket> call / M30` with sibling pocket.ngc `o<pocket> sub / G0 X20 / o<pocket> endsub`. Edit only X20 to X150. Bake again. Evaluated final X stayed 20 mm, ten frames, no warning. After `gcode.forget()`, X150, 49 frames and a 51 mm warning. `blender/gcode.py:707–719` omits external subroutine contents from its cache key.
6. **Travel misses the tool change and the longer tool.** Use `gcode.Schedule`, `Timing(changer=…)` and the same piece moves as Build (`blender/gcode.py:1950`). Both gave an empty breach list.
   - X 0–100 mm, `Changer(position=(150,0,20))`, `T2 M6 / G0 X10`. Schedule samples at 24 fps reach X150 at 2.04 s, 50 mm beyond travel. `core/cnc_run.py:103–107` skips TOOL, including the trip to the changer.
   - Z 0–50 mm, T2 30 mm longer than T1. `T1 M6 / G43 H1 / G0 Z10 / T2 M6 / G43 H2 / G0 Z40`. With changer lengths 0,30 mm and offsets 0,0.030 m, `_lift` ended at +30. Build sends Z70 to the joints (`blender/gcode.py:1427–1435`), checks Z40.
7. **Arc peaks disappear between travel samples.** `G0 X98 Y20 / G3 X98 Y20 I-98 J-20 F600`, X −110…99 mm. No breach, though X reaches √(98²+20²) = 100.020 mm. Worse, `G0 X10 / G3 I-10 J0 P16 F600`, Y ±5 mm, passes all 16 checks at Y0 while reaching ±10 each turn. `core/cnc_run.py:90–95` takes 16 samples regardless of turns. On the test gantry at F6000 the first example reached X100.0197 at a sampled frame with zero Build warnings.
8. **A full circle can vanish altogether.** `core/gcode.py:1176–1188`. Read `G0 X10 / G3 I-10 J0 F600`. Only the rapid remains, no problems. With no end point a centre-format circle returns to its start. P defaults to one. The omitted path is 62.832 mm, 6.283 s at this feed. Adding P1 restores it. Repeated with the first in-plane axis at 1 and centre offset −1 in G17, G18 and G19, both G20 and G21. All six omitted it.
9. **A helix outruns its third axis.** Rapid limits (6000,6000,60) mm/min. `G0 X10 / G3 I-10 J0 Z100 F6000`. Z alone takes at least 100 s. Reader gave 1.181 s without acceleration. `core/gcode.py:972–984` caps the two plane axes and rotations only.
10. **An inch setting speeds up rotation 25.4 times.** `G20 / G1 A90 F60` took 3.543 s. G21 gave the correct 90 s at 60°/min. `core/gcode.py:1043,891–899` converts F to 1524 even with only A moving.
11. **Repeating a tool comment overrides the table.** Read with table `T1 P1 D10 Z40` and comment `(T1 D=6 CR=0 - flat end mill)` before `T1 M6 / G43 H1 / G0 Z20`. Diameter and length 10,40 mm. Repeat the identical comment twice instead of once and get 6,0 with no problem. `core/gcode.py:1467–1474` protects “table” only on the first pass. The program supplies the size if the tool list has no row.
12. **Wide stock keeps a solid outer rim.** Change the stock in #4 to ±50 mm in X and Y, Normal, default settings, both Ø10 tools. Every emitted tool centre stays within ±25 mm in both axes. With 5 mm radius nothing outside ±30 is reached. At least (100² − 60²) × 20 = 128,000 mm³ of unwanted stock stays. No undercut or reader warning. `core/toolpath.py:1268–1271` clips the roughing area to the part plus two radii.
13. **A positive speed can become a stopped spindle.** #4, finishing alone, manually set 5 rpm and 2 mm/min. Output `S0 M3` and `G1 Z10 F10`, no reader problem. `core/toolpath.py:522–529` rounds overrides to tens too. `blender/props.py:5656–5663` allows those values.
14. **Chips miss part of a ramp.** Flat Ø10, X −10 to +10 mm, Z from stock top to 10 mm deep, Y0, straight in one frame. A growing cut depth from 0 to 10 over 20 mm plus the round tool footprint gives 20 × 10 × 5 + π × 5² × 10 = 1,785.40 mm³. Fine solid cut removed 1,784.14. A 40 × 20 mm chip field centred at zero with 0.25 mm cells gave 1,437.06. Split the same line into 100 steps and get 1,778.25. `core/chips.py:587–603` tries the closest XY centre and both endpoints, missing where the descending rim last reaches each cell.
15. **A common project name breaks line 1.** With `Plate (2).blend` the generated title is `(Plate (2): toolpath made by Fresing Render)`. The reader stops at the inner closing bracket and reports “unexpected ':toolpat'”. `blender/toolpath.py:129–133`, `core/toolpath.py:1356–1357`, `core/gcode.py:339–345`.

## Smaller points

- `core/cnc_run.py:117–120`. X travel −1…0, `G0 X0.02`. A breach is detected but printed as “X goes 0.0 mm past its travel”.
- `tests/test_machining.py:481` failed in the group and alone. Fresh import, Blender 5.2.3 LTS, Manifold 3.5.4. One of 206 cut triangles lay at Z70.0000003 mm with area 0.000000035 mm². This explains the strict failure. I found no visible defect from it.

## Checks and limits

- Nine two-tool programs for #4 at Draft, Normal and Fine, each 0°, 30°, 45°. Checked 13,701 lines with a separate modal walk. Coordinates rounded to 0.001 mm, tool and H numbers, rapid/feed and feeds matched the passes. All ended with spindle and coolant off and read cleanly. No gouge into the finished box in 0.05 mm samples, including rapids. That test cannot see excess stock.
- 24 quarter helices passed endpoint, midpoint, sweep, length and timing checks across three planes, both directions, IJK/R and inch/mm. G54 X50 plus one inch gave X75.4, G53 X0 gave 0.
- Stock 200 × 200 × 40, flat Ø10 slot, centres 40 mm apart, 5 deep. Expected 1,600,000 − (400 + 25π) × 5 = 1,597,607.30 mm³ left. Fast, Normal, Fine gave 1,597,611.77, 1,597,608.91, 1,597,607.93. Repeated passes at Normal with 305 height-map moves gave 1,597,607.51. Jump to start and end reproduced the end volumes.
- 379 area tests passed, one failed (cut triangle above), 1,938 warnings. No live controller, Windows PC, owner data or physical cuts. Computed examples do not certify machine safety. No private material seen. Brief requested GPT-6.3 Astra · High. High suits the risk. Exact picker settings unavailable here.

## Fix rows

| # | Title | Files | Size |
|---|---|---|---|
| 1–2 | Isolate unsaved programs and check the actual destination before replacing it | blender/toolpath.py, ops_toolpath.py, gcode.py | M |
| 3 | Handle an empty approach at the first pocket | core/toolchange.py | S |
| 4, 12 | Track stock across the whole block and clear it before rapid moves | core/toolpath.py | L |
| 5 | Invalidate programs when called files change | blender/gcode.py, core/gcode.py | M |
| 6–7 | Check actual machine positions, changer legs and arc extrema | blender/gcode.py, core/cnc_run.py | M |
| 8–10 | Read centre-only arcs and enforce linear and rotary speed limits | core/gcode.py | M |
| 11 | Preserve tool table dimensions across repeated comments | core/gcode.py | S |
| 13 | Respect explicit spindle and feed values | core/toolpath.py | S |
| 14 | Sweep the cutter rim along chip ramps | core/chips.py | M |
| 15 | Quote project names safely in program comments | core/toolpath.py | S |
| Smaller | Show small overruns and check negligible triangles separately | core/cnc_run.py, tests/test_machining.py | S |
