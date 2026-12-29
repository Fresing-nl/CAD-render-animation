# 0996d – A hydraulic press maker (second AI, GPT-6, 29 Dec 2026)

**First stop – which pins go where?** Import test_linkage_a.step, choose LIFT.ASM in Exploded views, Use clicked, Realistic take-apart, Explode. Make > Assembly instructions (PDF) reports “28 steps · 29 pictures”. The order starts on an inner arm. The cylinder piston goes in at 5 and the tube at 7. The base arrives at 23. “Fit LIFT.PIN” repeats at 15, 17 and 20. I would need to plan support and distinguish pin locations before handing this to a fitter. A free way out does not establish a stable build order.

Main `b08287acd`. Linux Blender 5.2.3 Python, guide actions run through the app in memory. Times in seconds from process start include processing, exclude reading and typing. This sample stands in for the moving platen and cylinder. It is a scissor lift with a separate four-bar, not a production press.

- 3.91 empty project. 6.06 Draft import, “Imported test_linkage_a.step”.
- 6.11 Mechanisms, three-stage scissor and platform. Cylinders, barrel and rod assemblies, base and lug pins, 300 mm closed and 400 mm stroke. Move input +20°. Platform pin rose from 876 to 1,821 mm, stroke from 36 to 161 mm.
- 6.13 Return to CAD, Four-bar or parallel arm, crank as input, +30° and back.
- 6.23 Isometric camera and Slice 1 on barrel. 6.55 Take-apart and sheet count above.
