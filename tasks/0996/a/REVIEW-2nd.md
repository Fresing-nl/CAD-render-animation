# 0996a – Five-axis mill, 29 December 2026

GPT-6, effort setting unavailable. Main b08287acd, Linux, Blender 5.2.3 bpy. I used the guide and drove the app's controls in background. Quotes are operator reports. Times are elapsed seconds for actions, excluding reading and typing. No Windows mouse or playback test.

**Find the axes makes the rotary table a motor.** I want to index the block, so I would leave the optional spindle out. The guide (090-motion/140-cnc.md, steps 1–2) tells me to correct a guess. Clearing Spindle leaves Motor on.

1. Empty scene → import tests/data/test_5axis.step, Normal, 4.75 s including a local cache path warning.
2. Select Y.ASM → Slide Y, 0.05 s. Then X slide, A rotate about X through the bearing at Z 260 mm, C rotate about Z and Z slide. Name by letter. Find the axes, Tool on T1 and Workpiece on the block, 0.08 s together. “Found: X = 'X', Y = 'Y', Z = 'Z', spindle = 'C'”.
3. Clear Spindle, set A and C, Follows part (TCP), use CNC tools for Milling and add animation, 0.03 s. Of the five joints only C now has Motor on. I would expect to be finished with axis setup here.
