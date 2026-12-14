"""0668 G: lib_blendkit.read_meta links each Blendkit download into the OPEN project for a moment and removes its
library again (one file per timer step while the Assets window lists Blendkit). Cost per file on a project with many
objects. bpy module. Run: ~/venv/bin/python tasks/0668/FG_screens_assets/perf_blendkit_meta.py"""
import os, sys, tempfile, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy
import fresing_render
from fresing_render.blender import lib_blendkit as L
from fresing_render.core import blendkit as core
tmp = tempfile.mkdtemp()
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
L._cache_path = lambda: os.path.join(tmp, "bk.json")

def asset_blend(path, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    ob = bpy.data.objects.new(name, me)
    ob.asset_mark()
    ob.asset_data.tags.new("license:cc_zero")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.data.libraries.write(path, {ob}, path_remap="NONE")
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)

files = []
for i in range(3):
    p = os.path.join(tmp, f"models/bench_{i}/bench_{i}.blend")
    asset_blend(p, f"Bench{i}")
    st = os.stat(p)
    files.append(core.Found("prop", "models", str(i), f"bench{i}", p, st.st_size, st.st_mtime))
sc = bpy.context.scene
for N in (0, 25000):
    if N:
        me = bpy.data.meshes.new("dummy")
        me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        for i in range(N):
            o = bpy.data.objects.new(f"P{i}", me)
            sc.collection.objects.link(o)
        bpy.context.view_layer.update()
    ts = []
    for f in files:
        t = time.perf_counter(); note = L.read_meta(f); bpy.context.view_layer.update(); ts.append(time.perf_counter() - t)
    print(f"objects in project {len(bpy.data.objects)}: read_meta + the next scene update, per file {[round(x, 3) for x in ts]} s, "
          f"licence read {note['license']!r}, libraries left {len(bpy.data.libraries)}")
