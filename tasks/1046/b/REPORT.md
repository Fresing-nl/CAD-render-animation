# 1046b · What hangs on a wall

[Picture page](../../1046_page/b/README.md) · [Progress](PROGRESS.md) · [Real photos, drawings and film](REF.md) · [Guide](../../../docs/guide/100-scene/096-wall-details.md)

Built on `task/1046b-what-hangs-on-a-wall` from `main` at `c80ccb751`, which already contained 1036g. All pushes carry `[skip ci]`. No full run, queue or merge. The owner authorised pushes to the task branch only, so I left the running row on main unchanged.

## What to try

Open **5 Scene & Render → Wall details…** or **Surroundings maker → Outdoor → Wall details…**. Choose a piece and click its ends. Try a rain pipe from below a window to above it. For the street, use **Whole street** and **Amount**. Zero clears automatic pieces in scope. A front with a hand addition is left for its maker to finish.

- All eight groups are present. The 20 choices cover evergreen and deciduous plants, three pipes, clipped and hanging cables, four kinds of cloth, net and hoarding, scaffolding, three stains and three anonymous signs or plates.
- The base mesh stays intact. A child follows the first picked object. The surface comes from the house's wall and opening labels or from coplanar faces on a plain mesh, including a STEP part. Pipe routes allow room for fittings. Climbers grow from the foot of the wall and turn around openings.
- Existing house details stay in place. The folding awning uses 1018's drawing. The weather channels drive two shape keys on loose points. This is the stand-in for 1047a.
- The scaffold uses 48.3 mm tubes, bays up to 2.1 m and 50 × 225 mm boards. Lifts are 2 m apart with the first adjusted for a door. Ties seek solid wall. The ladder passes through openings in the boards. This is film scenery only.
- The picture page has 43 renders. The 1 m and 10 m views group related pieces together. The Dutch, Italian and British pairs use the same camera and light before and after, with Amount at 1 for visibility. The machine is the public test mill imported from STEP.
- I inspected 48 photos including views from 14 named countries, three drawings and a film of wind moving cloth before drawing. Three more photo links were checked for the picture page. The references stay at source. No material from the commercial add-on was opened or used.

## Cost for 200 houses

Run `~/venv/bin/python tools/wall_pictures.py measure` on Linux. Cycles CPU, Blender 5.2.3, AMD EPYC 9V74, 640 × 360, three samples, denoising, fixed seed and camera. The same 20 × 10 grid of light-level houses uses three styles. One warm-up, then three pictures per case including file writing. Default Amount 0.45 added ten pieces. The distance check skips houses at 70 m and beyond before reading the walls.

| Measure | Before | With details | Ratio | Limit |
| --- | ---: | ---: | ---: | ---: |
| Median seconds per picture | 6.491 | 6.244 | 0.962 | 1.15 |
| Peak process memory, MiB | 2121.2 | 2179.8 | 1.028 | 1.15 |

Seconds before were 6.680, 6.491 and 6.148. With details they were 7.252, 6.054 and 6.244. The timing ranges overlap. The result supports the budget in this scene. The small fall in the median may be run-to-run variation. Memory is the Linux process high-water mark in the same process, including the scene and renderer. GPU memory was not measured.

## Checks and handover

- 38 focused tests passed on the final code, covering the 20 shapes, clearance, monthly growth, two clicks, neighbouring houses in both orders, replacement, weather, save and reopen, popup registration, the guide, PC checks and the function list. The guide built and the new section is linked. The tour and tooltip checks passed.
- The final Undo, compatibility and guide-source run passed all 31 checks, including one guide check shared with the focused run. All local links resolved. All 43 JPEGs opened and the largest was 122,548 bytes.
- The two new PC checks passed locally. The mill cover took 2.3 s including the import check. The scaled long-street check dressed 12 of 20 fronts in 1.15 s and then removed the additions. This was separate from the 200-house picture measurement.
- A background test crashed when it asked Blender to refresh a live viewport. The replacement uses fixed view matrices, Blender's projection helpers and real scene ray casts through the two mouse events. The live dialog, mouse, Esc and Undo still need a graphical app check. I could run bpy 5.2.3 here. The matching desktop download was unavailable, so updated guide panel screenshots, Windows and GPU checks remain open.
- Plain walls need actual openings in the mesh. Use an upright flat side. The tool does not wrap around a curved wall or detect every separate fitting. The box-shaped cover may intersect nearby parts. Keep the two picked objects together in a moving shot. The cable and cover follow the first anchor. Reapply the street amount after changing camera position. The distance check runs at placement.
- The lead should arrange the independent comparison with real photos and check the live controls before owner sign-off. Wait for the owner's answer before a full run. The lead handles the queue and merge.

The brief specifies GPT-6.3 Astra · High. The session identifies itself as Codex based on GPT-6 and does not expose a more specific model or effort setting. High is appropriate for the geometry and placement risks. No subagents ran and no independent review is claimed.

READY FOR THE LEAD: 1046b
