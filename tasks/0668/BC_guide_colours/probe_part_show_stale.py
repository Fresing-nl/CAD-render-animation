"""0668 B+C: part_show holds Python references and checks only 3 of them (first, middle, last) – a freed part in
between, with the object count unchanged, makes every later draw raise (caught, printed).

    ~/venv/bin/python tasks/0668/BC_guide_colours/probe_part_show_stale.py
"""
import os, sys, tempfile, time
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
os.environ["FRESING_WORKSPACES_DIR"] = os.path.join(tempfile.mkdtemp(), "W"); os.environ["FRESING_NO_USAGE"] = "1"
import bpy
import fresing_render
fresing_render.register()
bpy.ops.wm.read_homefile(use_empty=True)
from fresing_render.blender import part_show as PS, build
sc = bpy.context.scene
obs = []
for i in range(5):
    me = bpy.data.meshes.new(f"m{i}"); me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    ob = bpy.data.objects.new(f"P{i}", me); ob[build.PROP_KIND] = next(iter(build.MODEL_KINDS)); sc.collection.objects.link(ob)
    obs.append(ob)
bpy.context.view_layer.update()
PS.show(sc, obs, kind="groups", label="test", look="TINT")
print("shown:", PS.active()["main"])
# free the 2nd part (not first / middle / last) and make another: the count stays 5
bpy.data.objects.remove(obs[1])
me = bpy.data.meshes.new("mx"); me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
nob = bpy.data.objects.new("NEW", me); sc.collection.objects.link(nob)
c = PS.held()
print("held() still trusts the old list:", c is PS._S["c"], "count", c["n"], len(bpy.data.objects))
PS.refresh()
try:
    PS.settle(c)
    print("settle: no error")
except ReferenceError as e:
    print("settle raised ReferenceError:", e, "-> in the real app _draw catches it and prints it at every redraw")
try:
    print("active():", PS.active())
except ReferenceError as e:
    print("active() raised ReferenceError:", e)
