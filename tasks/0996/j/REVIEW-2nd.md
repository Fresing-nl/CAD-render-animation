# 0996j – A moving crane at 1 ∶ 50 on a 220 mm bed

**First stop.** Does it fit? **Own numbers** already gives 220 × 220 × 250 mm. **At this size** lists seven kinds made thicker and 20 × BOLT M24x80 left out. No warning about the four joints. I still cannot tell whether I need several beds or must reduce the scale. The size above is the assembled machine. Only further down the guide under Pieces do I learn about automatic cuts. See `fresing_render/blender/ops_print_model.py:218–227,279–292` and `docs/guide/060-import.md:467–470`.

## Route and elapsed seconds

Linux, main `b08287acd`, Blender 5.2.3 through bpy. Times measure operations, excluding reading and typing. I used the form's actual text functions and the app's operations headlessly.

1. Empty project and extension 9.07 s. Import `tests/data/test_print_crane.step` at Draft 1.93 s.
2. All functions → Motion. Applied the example's four joint settings together in 0.025 s (test tour setup shortcut). Slew ±150°, Boom 0–65°, Boom bend −80–10°, Hook 0–4 m.
3. File → Model for 3D printing… 0.016 s at 1 ∶ 100. Choose 1 ∶ 50, Own numbers, keep all four, M2 and default grouping, no base. Recheck 0.010 s. HOOK ROPE now reads “0.27 mm, made 0.8 mm”.
4. Make (collect 0.004 s, build 23.45 s, write 2.34 s, timed inside the process). The sheet says “360 × 117 × 107 mm”, “20 on 2 beds”, about 216 g PLA at 15%. Four joints retained. The app calculated at least 0.1997 mm clearance for the three rotating joints. The hook hangs on thread.
5. Read the PDF (text extraction 0.025 s). Buy two M2 × 20 screws with nuts, one M2 × 8 screw and thread about 0.5 mm. Tie with 16 mm between eyes. This gives a hanging hook, not the original 80 mm of scaled hoist travel.
6. Read all three 3MFs independently (0.21 s). Applied each build transform to every vertex. Plate 1 has 14 pieces reaching X 212.50, Y 212.16, Z 40 mm. Plate 2 has six reaching 159.26, 121.48, 22 mm. Minimum X and Y at least 4 mm, minimum Z zero. Both fit. The separate two-piece gap test reaches 90.2 × 37 × 9 mm. Twenty STL files for the service.

## Verdict – files fit, the parts advice needs work

- **One shopping decision gets two answers.** The PDF lists HOOK ROPE under “Made thicker” at 0.50 → 0.8 mm and also says a thread takes its place. Follow the thread instruction. `core/print_model.py:593–595,606–614` records the thickening before removing the original pin or rope. There is no separate printed rope to find.
- **The preview misses the hook itself.** Step 3 names CABIN and HYDRAULIC HOSE, neither in the final six. The sheet adds HOOK at 0.08 → 0.8 mm. The preview uses a volume-to-area estimate (`blender/print_model.py:402`, `core/print_model.py:104–105`). It reads like a promise. This happens on one copy with no edits between preview and Make.

No physical printer or slicer trial. I would stop at the gap test before committing two beds. The 0.2 mm default is uncalibrated. No Windows clicks, physical motion or strength verified. Only public example data used. GPT-6, exact picker variant and effort unavailable. The brief's Medium seems appropriate.

## Five changes that would help most

1. Remove replaced rope from “Made thicker” — `fresing_render/core/print_model.py` (small).
2. Mark thickness estimates and flag changes after Make — `fresing_render/blender/ops_print_model.py` (small).
3. Put “assembled size, pieces will be split across beds” beside the size — `fresing_render/blender/ops_print_model.py` (small).
4. Offer the gap test before building the whole model — `fresing_render/blender/ops_print_model.py` (medium).
5. Explain the fixed thread length beside the moving hook example — `docs/guide/060-import.md` (small).
