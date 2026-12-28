"""Task 0860h: the time from Generate to the finished area, its triangles and what the scene's update costs with it in the
project. Blender as a Python module, no graphics card.

    ~/venv/bin/python tasks/0860/area_measure.py yard S,M,L 3           # numbers 1 to 3 of each size round the test crane
    ~/venv/bin/python tasks/0860/area_measure.py yard M 3 11500         # … beside 11,500 more objects
"""

import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402

import fresing_render  # noqa: E402


def update(n=5) -> float:
    """One change of one object, the scene brought up to date: the quickest of ``n`` (ms)."""
    ob = bpy.data.objects.get("measure") or bpy.data.objects.new("measure", None)
    if not ob.users_collection:
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
    best = 1e9
    for _ in range(n):
        ob.location.x += 0.1
        t = time.perf_counter()
        bpy.context.view_layer.update()
        best = min(best, time.perf_counter() - t)
    return best * 1000


def triangles() -> tuple:
    """(of the meshes as they stand, with every copy of a plant, car and stone counted)."""
    seen, own, all_ = {}, 0, 0
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        ob = i.object
        if ob.type != "MESH" or ob.data is None:
            continue
        key = ob.data.name_full
        if key not in seen:
            seen[key] = sum(len(p.vertices) - 2 for p in ob.data.polygons) if len(ob.data.polygons) < 5e5 else 2 * len(ob.data.polygons)
        all_ += seen[key]
        own += 0 if i.is_instance else seen[key]
    return own, all_


def main() -> None:
    kind, sizes, n, many = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3]), int((sys.argv + ["0"])[4])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    from fresing_render.blender import maker_area as M
    scene = bpy.context.scene
    bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_crane_a.step"), quality="draft")
    if many:
        me = next(o.data for o in scene.objects if o.type == "MESH" and len(o.data.polygons) > 50)
        coll = bpy.data.collections.new("many")
        scene.collection.children.link(coll)
        for k in range(many):
            ob = bpy.data.objects.new(f"p{k}", me)
            ob.location = (400 + k % 107, 400 + k // 107, 0)
            coll.objects.link(ob)
    alone = update()
    for size in sizes:
        for number in range(1, n + 1):
            t = time.perf_counter()
            M.generate(scene, kind, size, number)
            bpy.context.view_layer.update()
            took = time.perf_counter() - t
            own, all_ = triangles() if not many else (0, 0)
            parts = ", ".join(f"{k} {v:.1f}" for k, v in M.TIMES.items())
            print(f"{kind} {size} {number}: {took:.1f} s ({parts}) · {own / 1e6:.2f} M triangles, {all_ / 1e6:.1f} M with every copy · "
                  f"{len(scene.objects)} objects · update {alone:.2f} -> {update():.2f} ms", flush=True)


main()
