# 0977g – Places (second AI, GPT-6, 29 Dec 2026)
**Verdict** – Follow-up needed on main 4f137c06c. Effort setting unavailable, so I cannot assess its fit.
- **Check sizes before replacing a preset (S)** – core/workshop_presets.py:519–528,549,600. Write and read a 20 × 15 m rectangle. Repeat write on the same path with picture=False, plan={'file':'plan.dxf'} and 67,500,045 bytes of DXF (repeated 999 comments). It replaces the good file successfully. Read now refuses plan.dxf over 64 MiB.
- **Keep adjacent pins or warn (M)** – core/roads.py:874–880,1912. Flat 128 × 128 terrain, 1 m cells, road along y=0 at x=[−50,0,1,50]. Pin indices 1 and 2 at 1 and 1.05 m (5%). surface_z at (0,0) gives 1.04265 m with no problems reported, even after reload.
- **Identify adjusted heights (S)** – core/real_houses.py:300–324. Give height_of a flat-roofed 20 × 10 m warehouse tagged 1 m. It reports 1.8 m as “the map's height”. Both 10 ft and 3.048 m give 3.05 m.
- **Profile single-building edits for 0820c (L)** – blender/maker_workshop.py:855. Fresh Linux Blender 5.2.3 processes, full detail, 1 / 20 / 100 stores of 12 × 8 m, 32 m spacing. Build then raise last eaves 4.5 → 5.5 m, including view layer updates.
- Build took 2.87 / 4.56 / 58.88 s, edit 0.071 / 1.17 / 39.53 s, peak process RSS 664 / 691 / 1128 MiB. Core alone changed 19 parts each in 0.003 / 0.023 / 0.099 s.
- Seeds 0–19 on slopes by water passed. After moving and turning buildings, changing yards and moving roads, plants matched fresh scatter. Saved terrain heights and workshop vertices matched on reload.
- Eight focused Blender tests passed, including cross-project reuse, moving machinery, roads and imperial water depth.
- Untested here – Windows, GPU, Heavy, large plans through the UI and performance with terrain.
