"""Shared set-up of the proofs of task 0829b (site part): Blender as a Python module, the app's own functions."""
import os, sys, importlib, math, time
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
sys.path[:0] = [REPO, os.path.join(REPO, "tests")]
os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ.setdefault("FRESING_NO_USAGE", "1")
import bpy, numpy as np
import fresing_render
if not hasattr(bpy.types.Scene, "fresing"):
    fresing_render.register()
def mod(n): return importlib.import_module("fresing_render.blender." + n)
from fresing_render.core import workshop as W, workshop_site as S, ground_place as G
MS, MT, MW, D = mod("maker_site"), mod("maker_terrain"), mod("maker_workshop"), mod("ground_drag")
def scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    mod("workspaces").use_all(bpy.context.scene)
    MT.forget(); MS.forget(); D.forget(); mod("panel_cache").drop()
    return bpy.context.scene
def machine(sc, size=2.0, name="Machine"):
    build = mod("build")
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    me = bpy.data.meshes.new("box"); h = size / 2
    me.from_pydata([(x, y, z) for x in (-h, h) for y in (-h, h) for z in (0, size)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new(name + " box", me); sc.collection.objects.link(ob); ob.parent = root
    root[build.PROP_ROOT] = True; root[build.PROP_KIND] = "asm"; root[build.PROP_NAME] = name
    ob[build.PROP_KIND] = "part"; ob[build.PROP_NAME] = name + " box"
    mod("panel_cache").drop(); bpy.context.view_layer.update()
    return root
def low(root):
    bpy.context.view_layer.update()
    return min((o.matrix_world @ v.co).z for o in root.children_recursive if o.type == "MESH" for v in o.data.vertices)
def hills(sc, size=160.0, flat=18.0):
    t = MT.make(sc, size, size, 0.5)
    t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=flat, centre=(0.0, 0.0)); MT.update(sc)
    return t
