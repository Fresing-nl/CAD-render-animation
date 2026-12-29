# 0996d – A hydraulic press maker (second AI, GPT-6, 29 Dec 2026)

**First stop – which pins go where?** Import test_linkage_a.step, choose LIFT.ASM in Exploded views, Use clicked, Realistic take-apart, Explode. Make > Assembly instructions (PDF) reports “28 steps · 29 pictures”. The order starts on an inner arm. The cylinder piston goes in at 5 and the tube at 7. The base arrives at 23. “Fit LIFT.PIN” repeats at 15, 17 and 20. I would need to plan support and distinguish pin locations before handing this to a fitter. A free way out does not establish a stable build order.

Main `b08287acd`. Linux Blender 5.2.3 Python, guide actions run through the app in memory. Times in seconds from process start include processing, exclude reading and typing. This sample stands in for the moving platen and cylinder. It is a scissor lift with a separate four-bar, not a production press.

- 3.91 empty project. 6.06 Draft import, “Imported test_linkage_a.step”.
- 6.11 Mechanisms, three-stage scissor and platform. Cylinders, barrel and rod assemblies, base and lug pins, 300 mm closed and 400 mm stroke. Move input +20°. Platform pin rose from 876 to 1,821 mm, stroke from 36 to 161 mm.
- 6.13 Return to CAD, Four-bar or parallel arm, crank as input, +30° and back.
- 6.23 Isometric camera and Slice 1 on barrel. 6.55 Take-apart and sheet count above.

## Fault – the piston goes sideways through the wall

**Do not use the automatic movie as fitting instructions here.** From the same Realistic view, add Explode to view, From 100%, To 0%, Linear, 2 s at 25 fps. Build returned no warnings. At frame 26 the piston and tube have finished their axial moves on axes still 218 mm apart. Both slide sideways at the end. At 49 their axes are 36.37 mm apart, at 50 just 18.19 mm, at 51 concentric. The piston is already inside the tube's length. It has to pass through solid steel.

Repeat on the uncut mesh. At each frame transform vertices by each part's world matrix and count intersecting polygon pairs with Blender BVHTree.overlap for LIFT.CYL.PISTON and LIFT.CYL.TUBE. At frames 48, 49, 50, 51 I got **0, 78, 110, 0** (8.16 s including the fresh build). A check on the finished pose alone passes. See `fresing_render/blender/steps/xview.py` and `blender/freeways.py:263` under the same package. Check how a parent's move combines with its children's windows.

## Sheet and cut

- 51.39 s on the first clock, PDF ready. Draft reduced to 35% and two samples for this CPU run, one step per sheet, balloons on. Read back 29 A4 landscape pages. Page 1 lists 32 pieces of 20 kinds. Page 16 actually points to pin 11, and page 1 gives its three steps. That answered my pin question.
- Fresh run, 4.46 s Front on selected cylinder assembly, plane through the barrel, one part affected. 9.27 s inspected 480 × 270 still. Red section edges, rod and piston visible inside.
