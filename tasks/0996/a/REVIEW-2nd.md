# 0996a – Five-axis mill, 29 December 2026

GPT-6, effort setting unavailable. Main b08287acd, Linux, Blender 5.2.3 bpy. I used the guide and drove the app's controls in background. Quotes are operator reports. Times are elapsed seconds for actions, excluding reading and typing. No Windows mouse or playback test.

**Find the axes makes the rotary table a motor.** I want to index the block, so I would leave the optional spindle out. The guide (090-motion/140-cnc.md, steps 1–2) tells me to correct a guess. Clearing Spindle leaves Motor on.

1. Empty scene → import tests/data/test_5axis.step, Normal, 4.75 s including a local cache path warning.
2. Select Y.ASM → Slide Y, 0.05 s. Then X slide, A rotate about X through the bearing at Z 260 mm, C rotate about Z and Z slide. Name by letter. Find the axes, Tool on T1 and Workpiece on the block, 0.08 s together. “Found: X = 'X', Y = 'Y', Z = 'Z', spindle = 'C'”.
3. Clear Spindle, set A and C, Follows part (TCP), use CNC tools for Milling and add animation, 0.03 s. Of the five joints only C now has Motor on. I would expect to be finished with axis setup here.

4. Repeated from empty after restarting my background session. Unticked C Motor, added flat T1 Ø6 and T2 Ø4, coolant Auto, chips Few, detail Fast, Manual changer, Run G-code program and Isometric camera. 4.67 s including import. Set the step to coolant from program. Used top centre, mm, absolute, G54.
5. Pick cut.ngc, Fit into 20, Build, 0.31 s. I would have sent 526 frames to the queue at 25 fps. Found **Hold at end** on the animation itself (default 1 s). Zero and rebuild, 0.06 s. “'Animation': 20.0 s, 501 frames”. That is 20 s between endpoints but 20.04 s if every frame is encoded. I took frames 1–500 for a hard 20 s slot.
6. Prepare milling as for render, 2.64 s. At frames 130 / 250 / 375 the coolant jets had 964 / 0 / 964 vertices. T2 hidden / visible / visible. Chip geometry on both passes. Stock grew from 8 to 189 vertices by frame 500. The first tip reached Z 298 mm on a 300 mm top. This was enough to check contact, not dimensional accuracy.

Program to repeat the two slots

```
G21 G90 G54
S3000 M3
G0 X-20 Y-8 Z8
M8
G1 Z-2 F240
G1 X20 F400
G0 Z20
M9
M5
T2 M6
S4000 M3
G0 A5 C30
G0 X20 Y8 Z8
M8
G1 Z-2 F240
G1 X-20 F400
G0 Z20
M9
M5
G0 A0 C0
M30
```

7. Three whole-machine drafts, 1.79 s. Could hardly see the tool. Selection → Iso front-right on cutter and stock, then stock alone at 100 mm, 0.53 and 0.44 s per three pictures. Still saw most of the table. Rechecked at 166, 0.04 s. Selecting the block left 24 objects selected including Y.ASM. The camera fitted those. I needed a cue for the extent of the selection. I cannot tell if a mouse pick does the same.
8. Same recheck with Tool already assigned, C Motor off, Find the axes reported only X, Y, Z. Pick the tool **before** step 2. In fresing_render/blender/gcode.py:375–380 an unassigned tool lets any Z rotation qualify.
9. Supplied a close camera directly (60 mm), 0.49 s for three draft pictures, then 83.78 s for remaining frames, 1.71 s to encode. Checked MP4 with ffprobe, 500 frames, 20.000 s. Three separate 640 × 360 PNGs with aim centred on the cut, 18.07 s. At 166 coolant strikes the first slot, at 250 tool clear and chips on top, at 425 narrower cutter with coolant on the tilted block. One-sample 320 × 180 film is noisy, suitable for timing only. Used Blender Cycles and FFmpeg directly for output. No proof of the queue's duration, caption or quality. Generic scratch files only.

## Five things that would help most

1. Leave a non-motor Z rotation alone until Tool is known — fresing_render/blender/gcode.py.
2. Offer to undo the automatic Motor tick when clearing Spindle — fresing_render/blender/props.py.
3. Put Tool before Find the axes and include a trunnion example — docs/guide/090-motion/140-cnc.md.
4. Beside Fit into, show total pictures with the hold and their encoded duration — fresing_render/blender/ui_gcode.py.
5. Show which assembly and how many parts Selection will frame — fresing_render/blender/cameras.py.
