"""0666 B – 0637's hall switches on a big scene: Floor Used <-> Clean and the warehouse built, with 0 and 25,000 extra
plain objects (test crane, Warehouse, Detailed). Wall and CPU seconds; bpy module.

    ~/venv/bin/python tasks/0666/proofs/B/p6_hall_floor_big.py
"""
import os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402

addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import surroundings  # noqa: E402

DATA = os.path.join(ROOT, "tests", "data")
rows = {}
for extra in (0, 25000):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_a.step"), quality="draft") == {"FINISHED"}
    if extra:
        me = bpy.data.meshes.new("tri")
        me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        coll = bpy.data.collections.new("many")
        for i in range(extra):
            coll.objects.link(bpy.data.objects.new(f"x{i}", me))
        sc.collection.children.link(coll)
    s = sc.fresing
    s.env_detail = "DETAILED"
    bpy.context.view_layer.update()

    def t(label, fn):
        bpy.context.view_layer.update()
        w, c = time.perf_counter(), time.process_time()
        fn()
        bpy.context.view_layer.update()
        rows.setdefault(label, {})[extra] = (time.perf_counter() - w, time.process_time() - c)

    t("Background -> Warehouse (first build)", lambda: setattr(s, "background", "WAREHOUSE"))
    t("Floor Used -> Clean", lambda: setattr(s, "env_floor", "CLEAN"))
    t("Floor Clean -> Used", lambda: setattr(s, "env_floor", "USED"))
    t("Floor Used -> Clean (2nd)", lambda: setattr(s, "env_floor", "CLEAN"))
    print("hall objects:", len(surroundings._objects(sc)), "env_floor", s.env_floor, flush=True)

print(f"{'action':40} {'0 extra: wall / CPU s':>24} {'25000 extra: wall / CPU s':>28}")
for k, v in rows.items():
    a, b = v[0], v[25000]
    print(f"{k:40} {a[0]:10.3f} / {a[1]:7.3f}    {b[0]:12.3f} / {b[1]:7.3f}")
