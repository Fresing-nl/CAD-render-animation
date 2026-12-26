"""0666 B – the big-model rule for the doors and the looks: each action timed with 0 and with 25,000 extra plain
objects (one shared triangle mesh, as tests/test_maker_doors_page.py does). Wall seconds and this process's CPU
seconds (the 4-core machine is shared with other sessions: wall time is noisy). bpy module.

    ~/venv/bin/python tasks/0666/proofs/B/p4_big_scene.py [25000]
"""
import os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

fresing_render.register()
from fresing_render.blender import (joints, maker_doors as MD, maker_doors_motion as MDM,  # noqa: E402
                                    maker_workshop as MW, maker_looks as ML, workspaces)

N = int(sys.argv[1]) if len(sys.argv) > 1 else 25000


def timed(label, fn, rows, extra):
    bpy.context.view_layer.update()
    w, c = time.perf_counter(), time.process_time()
    fn()
    bpy.context.view_layer.update()
    rows.setdefault(label, {})[extra] = (time.perf_counter() - w, time.process_time() - c)


rows = {}
for extra in (0, N):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    if extra:
        me = bpy.data.meshes.new("tri")
        me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        coll = bpy.data.collections.new("many")
        for i in range(extra):
            coll.objects.link(bpy.data.objects.new(f"x{i}", me))
        sc.collection.children.link(coll)
    bpy.context.view_layer.update()
    timed("make the example workshop (7 doors)", lambda: MW.new_from(sc, W.example()), rows, extra)
    timed("Open the doors (lead motion)", lambda: MDM.open_doors(sc), rows, extra)
    timed("Weather Used -> Old (looks restyle)", lambda: ML.set_weather(sc, "old"), rows, extra)
    timed("a door's swing 90 -> 120 (set_choices)", lambda: MD.set_choices(sc, "o2", swing=120.0), rows, extra)
    timed("a door's leaf look (opening material)", lambda: MW.set_opening(sc, "o2", material="door_steel RAL 5010"),
          rows, extra)
    timed("roller o14 -> sectional (door made again)", lambda: MW.set_opening(sc, "o14", kind="sectional"), rows, extra)
    timed("a door's Open slider step (joint only)", lambda: joints.set_value(MD.joint(sc, "o3"), 1.0), rows, extra)

print(f"{'action':45} {'0 extra: wall / CPU s':>24} {f'{N} extra: wall / CPU s':>28}  wall x")
for k, v in rows.items():
    a, b = v[0], v[N]
    print(f"{k:45} {a[0]:10.3f} / {a[1]:7.3f}    {b[0]:12.3f} / {b[1]:7.3f}    {b[0] / max(a[0], 1e-4):6.1f}")
