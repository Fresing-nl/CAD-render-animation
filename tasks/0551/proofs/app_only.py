import sys, time, bpy
p = sys.argv[-2]; mode = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
t = time.perf_counter()
with bpy.data.libraries.load(p, link=False) as (f, to):
    to.scenes = list(f.scenes)
    if mode == "both":
        to.objects = list(f.objects)
print("APPEND", mode, len(bpy.data.objects), round(time.perf_counter() - t, 2))
