"""0668 D: what one wheel tick (view_nav.pivot_step) costs on a big model when the scene changed since the last tick
(an animation playing, vessel motion: every frame change makes hover's boxes stale, task 0475).
Run: ~/venv/bin/python tasks/0668/D_pick/probe_wheel_playing.py [parts, default 30000]"""
import os, sys, time
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import bpy, addon_utils
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
import fresing_render
fresing_render.register()
from fresing_render.blender import build, hover, view_nav
from fresing_render.core import view_nav as core
N = int(sys.argv[1]) if len(sys.argv) > 1 else 30000
sc = bpy.context.scene
bpy.ops.mesh.primitive_cube_add(size=0.1); cube = bpy.context.active_object; me = cube.data
bpy.data.objects.remove(cube)
top = bpy.data.objects.new("MODEL", None); top[build.PROP_KIND] = "assembly"; sc.collection.objects.link(top)
side = int(round(N ** 0.5))
for i in range(N):
    o = bpy.data.objects.new(f"P{i}", me); o[build.PROP_KIND] = "part"; o.parent = top
    o.location = ((i % side) * 0.2, 0.0, (i // side) * 0.2)
    sc.collection.objects.link(o)
bpy.context.view_layer.update()
rot = tuple(Vector((0, 0, -1)).rotation_difference(Vector((0, 1, 0))))
mid = Vector((side * 0.1, 0, side * 0.1))
view = view_nav.StandIn(tuple(mid), rot, 30.0)
eye = Vector(core.eye(view.view_location, rot, view.view_distance))
d = (mid - eye).normalized()
dg = bpy.context.evaluated_depsgraph_get()
t = time.perf_counter(); hover.box_index(sc, dg, build_now=True); first = time.perf_counter() - t
print(f"{N} parts: boxes made in {first * 1000:.0f} ms (build_s {hover._B['build_s'] * 1000:.0f} ms; "
      f"made at the event when <= {view_nav.BUILD_NOW_S * 1000:.0f} ms)")
view_nav.model_size(sc, now=True)
ticks = []
for k in range(10):
    sc.frame_set(sc.frame_current + 1)          # playing: a new frame before each tick
    dg = bpy.context.evaluated_depsgraph_get()
    t = time.perf_counter()
    view_nav.pivot_step(sc, dg, view, eye, d, zoom_in=True)
    ticks.append((time.perf_counter() - t) * 1000)
print("wheel tick while the frame changes, ms:", [round(x) for x in ticks], "| stats", view_nav.stats(),
      "| box builds", hover._B["builds"])
t = []
for k in range(10):
    tt = time.perf_counter(); view_nav.pivot_step(sc, dg, view, eye, d, zoom_in=True); t.append((time.perf_counter() - tt) * 1000)
print("wheel tick, scene standing still, ms:", [round(x, 1) for x in t])
fresing_render.unregister()
