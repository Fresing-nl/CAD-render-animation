"""0414 point 21: what one ``ob.children`` / ``children_recursive`` / ``users_collection`` call costs in a file with
N objects (0372's table estimated 1–3 ms each on 11,000 objects). Blender as a Python module, no app code needed.

    ~/venv/bin/python tasks/0414/p21_children.py [N]
"""
import sys
import time

import bpy

N = int(sys.argv[1]) if len(sys.argv) > 1 else 11000
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = bpy.data.collections.new("Model")
sc.collection.children.link(col)
me = bpy.data.meshes.new("m")
me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
roots = []
for i in range(N // 100):                    # 100 sub-assemblies of ~N/100 parts each, as an imported model
    r = bpy.data.objects.new(f"ASM {i}", None)
    col.objects.link(r)
    roots.append(r)
parts = []
for i in range(N - len(roots)):
    o = bpy.data.objects.new(f"P {i}", me)
    o.parent = roots[i % len(roots)]
    col.objects.link(o)
    parts.append(o)
print(f"{len(bpy.data.objects)} objects")


def per_call(f, obs, reps=1):
    t = time.perf_counter()
    for _ in range(reps):
        for o in obs:
            f(o)
    return (time.perf_counter() - t) / (len(obs) * reps) * 1000.0


sample = parts[::max(1, len(parts) // 200)][:200]
print(f"ob.children           {per_call(lambda o: o.children, sample):.3f} ms per call (a part)")
print(f"ob.children           {per_call(lambda o: o.children, roots[:50]):.3f} ms per call (a sub-assembly)")
print(f"children_recursive    {per_call(lambda o: o.children_recursive, sample):.3f} ms per call (a part)")
print(f"users_collection      {per_call(lambda o: o.users_collection, sample):.3f} ms per call (a part)")
t = time.perf_counter()
m = {}
for o in bpy.data.objects:
    if o.parent is not None:
        m.setdefault(o.parent, []).append(o)
print(f"one parent->children map of the file: {(time.perf_counter() - t) * 1000:.1f} ms")
k = 5000
t = time.perf_counter()
for o in parts[:k]:
    o.children
print(f"{k} parts x ob.children (hide a group of {k}): {time.perf_counter() - t:.2f} s")
