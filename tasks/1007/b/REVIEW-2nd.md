# 1007b – From the app to the printer’s plate

Second AI · GPT-6 · 29 Dec 2026 · main at `1ec7ab47c` · public plain examples only

**Verdict so far — re-lay the pieces in the slicer before printing. Try the actual pins first.**

## Findings

1. **A checked bed gives crossing toolpaths.** In File → Model for 3D printing use the plain print example at 1 ∶ 75, all four joints, H2S 0.4, Own gap 0.20, M2, By colour group, no base. Make reports no bad files. In PrusaSlicer 2.9.2 use the plate as laid out, 0.20 mm layers, 0.42 mm lines, three walls, 15% gyroid, supports at 45°. It writes G-code **despite** “gcode path conflicts found between Belts 1 and CRAWLER FRAME”. Their 3MF boxes are just 1.00 mm apart along X. The bare tilt pair By sub-assembly gives the same error between Eye of Set 2 and Model. While the bed centre is free, `core/print_pieces.py:916–918,968–970` drops the 3 mm spacing. **Rearrange with room for supports, brim and skirt, then check every path stays on the usable bed. Discard the conflicting slice.**

2. **The same number buys half the room at the screw.** Follow `docs/guide/060-import.md:423–431` with Own gap 0.20 and M2. The 6 mm peg gets a 6.40 mm hole, but a 2 mm screw gets 2.20 mm through a normal hinge or turntable. That leaves 0.10 mm per side. Lose 0.15 mm of clearance and the peg still clears by 0.05 while the joint binds by 0.05. Even the test disc differs. Its side runs 1 mm in 1.7 mm, so the 0.20 mark gives roughly 0.244 mm normal clearance. See `fresing_render/core/print_plate.py:41–69` and `print_joints.py:619–630,744–755`. **Before the long print, fit the actual screw in a sample eye in the same orientation. Open only the free bore to suit it.**

## Fix rows

| Change | Files under fresing_render/core | Size |
|---|---|---|
| Keep spacing even on an empty bed and check the support margin | print_pieces.py, print_model.py | S |
| Give the strip a real M2 eye and mark radial and diameter allowances separately | print_plate.py, print_joints.py, print_sheet.py | S |
