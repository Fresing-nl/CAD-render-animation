# Task 0415 – prototypes and numbers (throw-away, not app code; never merged)

4-core web machine (Intel Xeon 2.1 GHz, 16 GB, **no graphics card**: the window is drawn by llvmpipe, Mesa 25.2.8,
OpenGL 4.5), real Blender 5.2.3 under xvfb (1920 x 1080 window, 3D view 1374 x 925) with the app template and the
extension installed into a fresh settings folder (`tools/web_install_app.py --user …`) – the tag `v0.2.294` and
0381a's branch `task/0381a-hide-viewport` (761e02da) each in their own folder. Model: the Stress model
(`tools/make_test_stress.py`, invented: 11,228 parts, 1,995 unique), imported at Normal with the tag's code
(4.14 M triangles placed / 1.15 M unique, 11,558 objects), its 8 joints made (`s1_import.py`).

| Script | What it does |
| --- | --- |
| `m_view.py` + `run_app.sh` | the real app opens a project and measures phases: `regions` (each region's redraw, Python in a window redraw), `overlays`, `orbitpy` (the view turned 4° + `wm.redraw_timer(DRAW_SWAP)`, 16 pictures, the middle 12; + Python share), `orbit` (a middle-mouse orbit by simulated events, `SIM=1`: pictures/s, scene updates, other regions' draws), `dragcount` (a joint set 20 x from a timer: which regions draw), `render` (the PC check's `stress.solid` exactly + AA off + 10 % size), `loop_draw` / `loop_render` (for profiling). Knobs: `half_eye=1`, `half_off=1`, `app_hide_fasteners=1` (the app's own Hide), `bounds=1`, `small_bounds=<mm>`, `small_off=<mm>`, `outline=0`, `overlays=0` |
| `pmp.sh`, `pmp_libs.py`, `pmp_threads.py`, `pmp_sum.py` | a "poor man's profiler": 40–60 gdb stacks of the running Blender (stripped: addresses only) sorted by the library they are in – Blender itself, the graphics driver (`libgallium`, its JIT shader code `[anon]`), waiting |
| `s3_variants.py` | 0381's form maker (fasteners disabled / as instances, repeated parts as instances, one joined object per rigid body) |
| `s9_synth.py` | two forms of this study: `boxes` (every part keeps its object, its mesh is one shared 12-triangle box) and `lod25` (every shape decimated to 25 %) |
| `s10_scale.py` | Blender alone (factory settings), 480 x 320 window: an orbit picture with 1 … 23,000 small boxes – each its own mesh, one shared mesh, Geometry-Nodes instances, one joined mesh |
| `s11_drag.py` | 0326's drag step (Blender as a module, the app of the tag or of 0381a) with the app's Hide of the fasteners, all parts as bounds, the decimated form |
| `s12_children.py` | what `ob.children` costs when asked once per hidden part |
| `batch1.sh` | the forms and knobs measured one after another |

`results/`: every measurement as JSON (`b1_*` the forms, `c_*` 0381a, `d_*` the drag in the app, `r_*` the regions /
overlays / render / orbit runs, `s10_*` the object series) and the profiles' summaries (`*.libs.txt`,
`*.threads.txt`). The numbers are CPU + software drawing: compare forms and parts, not PCs.
