import bpy, sys, time
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
parts = [o for o in bpy.data.objects if o.get("fr_kind") == "part"]
fast = [o for o in parts if str(o.get("fr_group", "")).startswith("Fasteners")]
t0 = time.perf_counter(); n = sum(len(o.children) for o in fast); t1 = time.perf_counter()
print("0415 children", len(fast), "calls", round(t1 - t0, 2), "s", n, "children")
t0 = time.perf_counter()
for o in fast: o.hide_viewport = True
print("0415 hide_viewport only", round(time.perf_counter() - t0, 2), "s")
t0 = time.perf_counter(); bpy.context.view_layer.update(); print("0415 update after", round(time.perf_counter() - t0, 2), "s")
