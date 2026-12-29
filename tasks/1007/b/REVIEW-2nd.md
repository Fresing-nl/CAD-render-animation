# 1007b – From the app to the printer’s plate

Second AI · GPT-6 · 29 Dec 2026 · main at `1ec7ab47c` · public plain examples only

**Verdict so far — re-lay the pieces in the slicer before printing. Try the actual pins first.**

## Findings

**“Printed in place” puts the captive halves in different places.** Take the two plain tilts (`tests/print_jobs.py:54–77`), By sub-assembly, 1 ∶ 75, 0.20, change only Pins to Printed in place. No file error. The PDF says to turn the joint once, then tells you to glue piece 2 to 3 and 4 to 5. On the 3MF bed the first pair occupies Y 68.06–85.94 and 36.18–51.82 mm. Reunited mathematically, the cones clear by 0.181 through the tilt but hit within a 0.35 mm straight pull. They were meant to be captive. `core/print_model.py:689–708,732–739` combines the parts then `print_pieces.py:1037–1057` separates disconnected shells again. **Use M2 and nuts. Do not glue the turning faces or try to snap the cones in.**

**The wheel turns in the check but its screw cannot seat.** Repeat the two-wheel trial below at 1 ∶ 60, both set to Turntable. The drive gets an M2 × 8 and nut. Reassemble its 3MF and turn through 360°. I find 0.195 mm clear. Now put the Ø3.8 × 2 head from `core/print_joints.py:57` against the moving face (axial distance +1.37 to +3.37 mm from the joint). It overlaps **2.82 mm³ of the fixed frame**. At +2.00 the overlap is 5.56 mm². The Ø5 counterbore goes through the moving side alone at that end (`print_joints.py:741–748`). The check at `print_model.py:408–422` contains neither head nor nut. **Use a separate retained axle and wheel pair. Do not force the screw through the side plate.**

**The slide can lose its retainer.** In the plain slide below, put the same head on the two lips. At 101 positions including both ends at each scale, a section 0.01 mm into the seat gives just **0.456 mm²** of bearing area. With 0.15 mm less side room this rises to 1.044, with 0.15 more it falls to 0.057. The 3 mm rib gets a slot of 3 + twice the gap, regardless of head diameter (`print_joints.py:806–808,851–855,878–879`). At a 0.40 gap the slot equals the 3.80 head. **Keep the slide gap separate from the pivot setting. Try a wider retaining face and a scrap slot first.**

1. **A checked bed gives crossing toolpaths.** In File → Model for 3D printing use the plain print example at 1 ∶ 75, all four joints, H2S 0.4, Own gap 0.20, M2, By colour group, no base. Make reports no bad files. In PrusaSlicer 2.9.2 use the plate as laid out, 0.20 mm layers, 0.42 mm lines, three walls, 15% gyroid, supports at 45°. It writes G-code **despite** “gcode path conflicts found between Belts 1 and CRAWLER FRAME”. Their 3MF boxes are just 1.00 mm apart along X. The bare tilt pair By sub-assembly gives the same error between Eye of Set 2 and Model. While the bed centre is free, `core/print_pieces.py:916–918,968–970` drops the 3 mm spacing. **Rearrange with room for supports, brim and skirt, then check every path stays on the usable bed. Discard the conflicting slice.**

2. **The same number buys half the room at the screw.** Follow `docs/guide/060-import.md:423–431` with Own gap 0.20 and M2. The 6 mm peg gets a 6.40 mm hole, but a 2 mm screw gets 2.20 mm through a normal hinge or turntable. That leaves 0.10 mm per side. Lose 0.15 mm of clearance and the peg still clears by 0.05 while the joint binds by 0.05. Even the test disc differs. Its side runs 1 mm in 1.7 mm, so the 0.20 mark gives roughly 0.244 mm normal clearance. See `fresing_render/core/print_plate.py:41–69` and `print_joints.py:619–630,744–755`. **Before the long print, fit the actual screw in a sample eye in the same orientation. Open only the free bore to suit it.**

3. **Adding a chain costs the slide as well.** In `test_chains.step` show only BOOM PLATES, HEAD WHEEL and TIP.ASM including NOSE WHEEL. Give TIP.ASM a +X slide, limits 0 to 1.2 m. At 1 ∶ 60, 75 and 90 I get 20, 16 and 13.33 mm of travel. Now make a chain between the two wheels as in `blender/chain_make.py:1213`. At 75 the preview lists no lost joint. Make includes the entire run as one fixed mesh, then refuses Travel at **all three** scales. At 75 the plate contains one rigid part. `blender/print_model.py:113–144,242–265` checks flexible chains but passes this run through on body 0 while the end wheel is on body 1. **Leave the generated loop off before Make. For a working loop use a separate matched chain and wheel set with take-up, or demonstrate it on fixed centres.**

4. **Following the suggested scale still gives two fixed wheels.** Show only SPARE.ASM from the same file. Give both discs rotations without limits about their Y axes through their centres. With The app picks at 1 ∶ 90 the sheet points to 75 for the drive and 60 for the idler. At 75 the drive has no room for cheeks. At 60 neither does. This estimate checks size alone, and Auto makes unlimited horizontal rotation a ±45° hinge (`core/print_model.py:224–227,622–632`, `print_joints.py:515,633–642`). **Even forcing Turntable only frees the drive at 60, with the screw clash above. Skip the larger reprint.**

## At the nozzle

The path clash repeats at the sheet’s 0.16 mm with bed-only support (`core/print_sheet.py:133–139`). In the 75 example the first skirt runs to Y −7.142 mm and even without the skirt the computed extrusion edge reaches −1.39. `core/print_model.py:840–848` checks pieces separately. **Re-centre and allow space for generated paths.**

**A piece can start on almost nothing.** At 75, section the ready 3MF at Z 0.10. The 77.4 mm plate group, laid 46.45 high, touches just 4.22 mm². The rigid 74.1 mm chain starts on 1.38 mm². The plain slide control (`tests/test_print_joints.py:93–98`, original sizes) rests its 60 mm rail on a 45° edge, 0.20 mm wide at this height. `core/print_pieces.py:884–901` can restrict the choice to the eye axis and never requires a minimum footprint. **Use a flat face or split the detail off. Check for a continuous first line before committing to a long bed.**

**The printed wall setting needs a line-width check.** At 75, cut the exhaust at 0.10, then 0.28 and every 0.16. All 75 sections vanish when inset by 0.42 mm. A pair of nominal 0.42 mm paths cannot fit at full width. `core/print_model.py:60–64` fixes the wall at 0.8 for this preset. **Check the actual variable-width lines, hide fragile detail or use a wider minimum wall.**

## First motion checks

I put the 3MF pieces back together with the inverse of each bed placement. Independent triangle distances (FCL) every 0.5° with endpoints, plus 13 side leans between −3° and +3° on each pivot. At 60, both pivots give **0.140 mm** at −9° and −3° lean. Closing by 0.15 reaches contact at eight of 481 poses per pivot. At 75 the minimum is 0.181. The two hinges at 75 read 0.20 on paper but give 0.171 and 0.163 on the files. `core/print_model.py:666–682,732–745` checks before the final reduction of triangles. Leave margin and run a fitted trial.

## Fix rows

| Change | Files under fresing_render/core | Size |
|---|---|---|
| Keep captive shells together through cleanup, layout, validation and instructions | print_model.py, print_pieces.py, print_files.py | M |
| Check the actual screw, nut and insertion path against all finished parts | print_joints.py, print_model.py | M |
| Size the slot and head together and require a retaining lip | print_joints.py, print_sheet.py | M |
| Keep spacing even on an empty bed and check the support margin | print_pieces.py, print_model.py | S |
| Check made chains against both wheels before Make | ../blender/print_model.py, ../blender/chain_make.py | M |
| Test a full wheel turn before recommending a scale | print_model.py, print_joints.py | M |
| Repeat clearance checks on the delivered meshes with a tolerance | print_model.py, print_files.py | M |
| Give the strip a real M2 eye and mark radial and diameter allowances separately | print_plate.py, print_joints.py, print_sheet.py | S |
