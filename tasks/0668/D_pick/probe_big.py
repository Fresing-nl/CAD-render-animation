"""0668 area D – the big-model rule for the header's level row / breadcrumb (0553b) and the click (0553a/d).

An invented model: MODEL > 50 x L1 > 10 x L2 > N parts (one shared mesh), Blender as a Python module.
Run: ~/venv/bin/python tasks/0668/D_pick/probe_big.py [parts per L2, default 100 -> 50,000 parts]

Measures what the header's draw (``pick_header._draw``) asks at EVERY redraw of every 3D view's header while a part is
active – ``pick.picked_depth`` (``logic.cached_tree`` + ``chain_of``) and the crumb plan – with the tree kept, and the
first redraw after something dropped the kept tree (a rename, an undo, a re-parent).
"""
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
import addon_utils  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import build, logic, pick  # noqa: E402
from fresing_render.core import pick as core  # noqa: E402

PER = int(sys.argv[1]) if len(sys.argv) > 1 else 100
sc = bpy.context.scene
coll = sc.collection
me = bpy.data.meshes.new("tri")
me.from_pydata([(0, 0, 0), (0.1, 0, 0), (0, 0.1, 0)], [], [(0, 1, 2)])


def ob(name, kind, parent=None, mesh=None):
    o = bpy.data.objects.new(name, mesh)
    o[build.PROP_KIND] = kind
    o[build.PROP_NAME] = name
    coll.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


t0 = time.perf_counter()
top = ob("MODEL", "assembly")
last = None
for a in range(50):
    l1 = ob(f"L1 {a:02d}", "assembly", top)
    for b in range(10):
        l2 = ob(f"L2 {a:02d}-{b}", "assembly", l1)
        for c in range(PER):
            last = ob(f"P {a:02d}-{b}-{c:03d}", "part", l2, me)
bpy.context.view_layer.update()
n = len(sc.objects)
print(f"made {n} objects in {time.perf_counter() - t0:.1f} s")


def ms(fn, reps=20):
    best = 1e9
    for _ in range(reps):
        t = time.perf_counter()
        fn()
        best = min(best, (time.perf_counter() - t) * 1000)
    return best


logic.drop_tree_cache()
t = time.perf_counter()
tree = logic.cached_tree(sc)
build_ms = (time.perf_counter() - t) * 1000
print(f"tree build (the first header redraw after a drop): {build_ms:.0f} ms")
print(f"len(scene.objects) (the kept tree's key, asked at every redraw): {ms(lambda: len(sc.objects)):.2f} ms")

# a part picked (the app's click at level 1)
for x in bpy.context.selected_objects:
    x.select_set(False)
times = {}
pick.click(bpy.context, last, 100, 100, times=times)
print(f"click at level 1 ({times.get('selected')} objects): {times}")
print(f"picked_depth (each header redraw, tree kept): {ms(lambda: pick.picked_depth(bpy.context)):.2f} ms")
part, chain, depth = pick.picked_depth(bpy.context)
names = [o.get(build.PROP_NAME) or o.name for o in chain]
print(f"crumb plan (each redraw, no font in the module): {ms(lambda: core.plan(names, depth, 80)):.3f} ms")

# a top-level click (the whole model) twice, then a click on another part's level 1
times = {}
pick.click(bpy.context, last, 300, 300, times=times)
bpy.context.view_layer.update()
pick.set_row("TOP", create=True)
for k in range(2):
    times = {}
    t = time.perf_counter()
    pick.click(bpy.context, last, 500 + 50 * k, 500, times=times)
    bpy.context.view_layer.update()
    print(f"top-level click {k + 1}: {(time.perf_counter() - t) * 1000:.0f} ms incl. update, {times}")
pick.set_row("L1")

# a rename drops the kept tree: what the next header redraw pays
last.name = last.name + " renamed"
bpy.context.view_layer.update()
print("tree kept after a rename:", logic.tree_kept())
t = time.perf_counter()
pick.picked_depth(bpy.context)
print(f"first header redraw after the rename: {(time.perf_counter() - t) * 1000:.0f} ms")
fresing_render.unregister()
