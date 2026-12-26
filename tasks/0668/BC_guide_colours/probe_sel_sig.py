"""0668 B+C: the cost of part_show's per-draw selection check `len(context.selected_objects)` at 25k / 100k objects.

    ~/venv/bin/python tasks/0668/BC_guide_colours/probe_sel_sig.py
"""
import time
import bpy
bpy.ops.wm.read_homefile(use_empty=True)
me = bpy.data.meshes.new("m"); me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
col = bpy.context.scene.collection
made = 0
for target in (25000, 100000):
    for i in range(made, target):
        col.objects.link(bpy.data.objects.new(f"o{i}", me))
    made = target
    bpy.context.view_layer.update()
    for sel in ("none", "one", "all"):
        for o in bpy.context.view_layer.objects:
            o.select_set(sel == "all")
        if sel == "one":
            bpy.context.view_layer.objects[5].select_set(True)
        bpy.context.view_layer.objects.active = bpy.context.view_layer.objects[5]
        ts = []
        for _ in range(20):
            t = time.perf_counter(); n = len(bpy.context.selected_objects); ts.append(time.perf_counter() - t)
        ts.sort()
        print(f"{target} objects, selected {sel:4} ({n}): len(context.selected_objects) median {1000*ts[10]:.2f} ms, "
              f"worst {1000*ts[-1]:.2f} ms")
