"""0668 G (0364): web3d_env.caps_line – the Web 3D model panel's grey line, drawn at every redraw – walks every
object's material slots of the scene when the texture size is 2048. Cost per redraw. bpy module.
Run: ~/venv/bin/python tasks/0668/FG_screens_assets/perf_caps_line.py"""
import os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy
import fresing_render
from fresing_render.blender import web3d_env
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
sc = bpy.context.scene
mats = [bpy.data.materials.new(f"M{i}") for i in range(40)]
for N in (0, 25000):
    if N:
        for i in range(N):
            me = bpy.data.meshes.new(f"m{i}") if i < 600 else bpy.data.meshes[f"m{i % 600}"]
            if i < 600:
                me.materials.append(mats[i % 40])
            o = bpy.data.objects.new(f"P{i}", me)
            sc.collection.objects.link(o)
    ch = web3d_env.choice(sc) or web3d_env.plain_choice(sc)
    for size in (1024, 2048):
        t = time.perf_counter()
        for _ in range(5):
            web3d_env.caps_line(sc, ch, size)
        print(f"{len(sc.objects)} objects, texture size {size}: caps_line {(time.perf_counter() - t) / 5 * 1000:.1f} ms per redraw")
