# 0996j – A moving crane at 1 ∶ 50 on a 220 mm bed

**First stop.** Does it fit? **Own numbers** already gives 220 × 220 × 250 mm. **At this size** lists seven kinds made thicker and 20 × BOLT M24x80 left out. No warning about the four joints. I still cannot tell whether I need several beds or must reduce the scale. The size above is the assembled machine. Only further down the guide under Pieces do I learn about automatic cuts. See `fresing_render/blender/ops_print_model.py:218–227,279–292` and `docs/guide/060-import.md:467–470`.

## Route and elapsed seconds

Linux, main `b08287acd`, Blender 5.2.3 through bpy. Times measure operations, excluding reading and typing. I used the form's actual text functions and the app's operations headlessly.

1. Empty project and extension 9.07 s. Import `tests/data/test_print_crane.step` at Draft 1.93 s.
2. All functions → Motion. Applied the example's four joint settings together in 0.025 s (test tour setup shortcut). Slew ±150°, Boom 0–65°, Boom bend −80–10°, Hook 0–4 m.
3. File → Model for 3D printing… 0.016 s at 1 ∶ 100. Choose 1 ∶ 50, Own numbers, keep all four, M2 and default grouping, no base. Recheck 0.010 s. HOOK ROPE now reads “0.27 mm, made 0.8 mm”.
