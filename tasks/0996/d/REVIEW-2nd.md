# 0996d – A hydraulic press maker (second AI, GPT-6, 29 Dec 2026)

**First stop – which pins go where?** Import test_linkage_a.step, choose LIFT.ASM in Exploded views, Use clicked, Realistic take-apart, Explode. Make > Assembly instructions (PDF) reports “28 steps · 29 pictures”. The order starts on an inner arm. The cylinder piston goes in at 5 and the tube at 7. The base arrives at 23. “Fit LIFT.PIN” repeats at 15, 17 and 20. I would need to plan support and distinguish pin locations before handing this to a fitter. A free way out does not establish a stable build order.

Main `b08287acd`. Linux Blender 5.2.3 Python, guide actions run through the app in memory. Times in seconds from process start include processing, exclude reading and typing. This sample stands in for the moving platen and cylinder. It is a scissor lift with a separate four-bar, not a production press.

- 3.91 empty project. 6.06 Draft import, “Imported test_linkage_a.step”.
- 6.11 Mechanisms, three-stage scissor and platform. Cylinders, barrel and rod assemblies, base and lug pins, 300 mm closed and 400 mm stroke. Move input +20°. Platform pin rose from 876 to 1,821 mm, stroke from 36 to 161 mm.
- 6.13 Return to CAD, Four-bar or parallel arm, crank as input, +30° and back.
- 6.23 Iso front-right camera and Slice 1 on barrel. 6.55 Take-apart and sheet count above.

## Fault – the piston goes sideways through the wall

**Do not use the automatic movie as fitting instructions here.** From the same Realistic view, add Explode to view, From 100%, To 0%, Linear, 2 s at 25 fps. Build returned no warnings. At frame 26 the piston and tube have finished their axial moves on axes still 218 mm apart. Both slide sideways at the end. At 49 their axes are 36.37 mm apart, at 50 just 18.19 mm, at 51 concentric. The piston is already inside the tube's length. It has to pass through solid steel.

Repeat on the uncut mesh. At each frame transform vertices by each part's world matrix and count intersecting polygon pairs with Blender BVHTree.overlap for LIFT.CYL.PISTON and LIFT.CYL.TUBE. At frames 48, 49, 50, 51 I got **0, 78, 110, 0** (8.16 s including the fresh build). A check on the finished pose alone passes. See `fresing_render/blender/steps/xview.py` and `blender/freeways.py:263` under the same package. Check how a parent's move combines with its children's windows.

## Sheet and cut

- 51.39 s on the first clock, PDF ready. Draft reduced to 35% and two samples for this CPU run, one step per sheet, balloons on. Read back 29 A4 landscape pages. Page 1 lists 32 pieces of 20 kinds. Page 16 actually points to pin 11, and page 1 gives its three steps. That answered my pin question.
- Fresh run, 4.46 s Front on selected cylinder assembly, plane through the barrel, one part affected. 9.27 s inspected 480 × 270 still. Red section edges, rod and piston visible inside.

## Film, repeats and limits

- Second clock, same setup through 4.63 s. Build at 4.68 s, Iso front-right on the whole model. At 41.91 s frame 26. At 88.34 s H.264 complete, 320 × 180, 51 frames, 2.04 s. The two other mechanisms distract from the small cylinder. Use Selection for a detail shot. The PDF splits the film's four rounds into 28 steps. Piston first moves on frame 2, tube 14, brackets 27, base 40. “Every piece of the view moves at once” in the animation guide (line 10) misled me.
- Fresh run without Slice, same 78 and 110 intersections (5.92 s). Fresh import with no motion setup, none at those frames (7.14 s). Repeat the first setup without Slice and remove only the cylinder relation before making the view (6.30 s). Zero piston/tube intersections on all 51 frames. Keep a separate assembly copy. The eye follows the moving pin in the working version (`blender/cylinders.py:732–745`). The pin moves sideways while the film plays the part offsets (`blender/steps/xview.py:40–81`).
- Queue repeat from empty, setup at 6.05 s, first picture at 11.53 s, “Making the video” at 125.35 s, Draft at 1/8 size, 240 × 136 MP4 at 125.45 s.
- Separate twin check, empty at 5.16 s, test_cylinder_a.step at 9.32 s, Rotate on ARM.ASM then add both pairs at 9.37 s. “CYL.ASM” and “CYL.ASM 2” both went from 1,272.79 to 1,429.63 mm at −5° and back at zero.

No physical print, Windows clicks, loaded press or check of every possible clash. Used the guide for choices and existing test helpers for pin selections. GPT-6, effort setting unavailable. The extra motion comparison was warranted.

## Five things that would help most

1. Hold the pin constraints out of a take-apart and test the actual path – `fresing_render/blender/steps/xview.py` (large).
2. Warn before export if the piston and barrel intersect mid-step – `fresing_render/blender/ops_xviews.py` (medium).
3. Ask what rests on the bench before picking the starting piece – `fresing_render/blender/ui_xviews.py` (medium).
4. Put the film time range beside each fitting step – `fresing_render/core/instructions.py` (medium).
5. Explain Realistic rounds and link to Make > Assembly instructions – `docs/guide/110-animation/090-play-exploded-view.md` (small).
