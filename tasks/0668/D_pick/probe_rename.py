"""0668 D: is the kept part tree (it is kept BY NAME) dropped when an assembly is renamed? Then a level-1 click.
Run: ~/venv/bin/python tasks/0668/D_pick/probe_rename.py"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import bpy, addon_utils
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
import fresing_render
fresing_render.register()
from fresing_render.blender import build, logic, pick
sc = bpy.context.scene
me = bpy.data.meshes.new("tri"); me.from_pydata([(0, 0, 0), (0.1, 0, 0), (0, 0.1, 0)], [], [(0, 1, 2)])
def ob(name, kind, parent=None, mesh=None):
    o = bpy.data.objects.new(name, mesh); o[build.PROP_KIND] = kind; o[build.PROP_NAME] = name
    sc.collection.objects.link(o)
    if parent is not None: o.parent = parent
    return o
top = ob("MODEL", "assembly"); a = ob("FRAME", "assembly", top); b = ob("COVER", "assembly", top)
parts = [ob(f"P{i}", "part", a, me) for i in range(5)]; ob("Q", "part", b, me)
def upd():
    bpy.context.view_layer.update(); bpy.context.view_layer.update()
upd()
def click(p, x):
    t = {}; pick.click(bpy.context, p, x, 0, times=t); upd()
    return sorted(o.name for o in bpy.context.selected_objects)
logic.cached_tree(sc)
print("level-1 click before:", click(parts[0], 0))
for how in ("rename only", "rename while nothing else changes"):
    a.name = a.name + "+"
    upd()
    print(f"{how}: tree kept = {logic.tree_kept()}; level-1 click on P1 selects", click(parts[1], 100 + len(how)))
fresing_render.unregister()
