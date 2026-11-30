"""Study 0465: how Blender's object deletion and creation scale (Blender as a Python module, plain objects).

    ~/venv/bin/python tasks/0465/delete_speed.py

N objects sharing 50 meshes, each parented to one of N/20 empties, in one collection (like an import's parts under
their sub-assemblies). Times: creating them; ``bpy.data.batch_remove`` of all of them at once, in chunks of 1,000, one by one.
"""
import time

import bpy


def make(n):
    bpy.ops.wm.read_homefile(use_empty=True)
    col = bpy.data.collections.new("Model")
    bpy.context.scene.collection.children.link(col)
    meshes = []
    for k in range(50):
        me = bpy.data.meshes.new(f"m{k}")
        me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        meshes.append(me)
    t0 = time.perf_counter()
    asms = []
    for k in range(max(1, n // 20)):
        e = bpy.data.objects.new(f"ASSEMBLY:{k}", None)
        col.objects.link(e)
        asms.append(e)
    obs = []
    for k in range(n):
        o = bpy.data.objects.new("ISO 4017 M12 x 40", meshes[k % 50])       # the same name: Blender adds .001 …
        o.parent = asms[k // 20]
        col.objects.link(o)
        obs.append(o)
    return time.perf_counter() - t0, obs, asms


for n in (5000, 10000, 20000, 40000):
    t_make, obs, asms = make(n)
    t0 = time.perf_counter()
    bpy.data.batch_remove(obs + asms)
    t_rm = time.perf_counter() - t0
    _t, obs, asms = make(n)
    t0 = time.perf_counter()
    every = obs + asms
    for k in range(0, len(every), 1000):              # in chunks of 1,000
        bpy.data.batch_remove(every[k:k + 1000])
    t_chunk = time.perf_counter() - t0
    _t, obs, asms = make(n)
    t0 = time.perf_counter()
    for o in reversed(obs + asms):                     # one at a time
        bpy.data.objects.remove(o)
    t_one = time.perf_counter() - t0
    print(f"{n} objects: create {t_make:.1f} s, batch_remove all {t_rm:.1f} s, in chunks of 1,000 {t_chunk:.1f} s, "
          f"one by one {t_one:.1f} s", flush=True)
