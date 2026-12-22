"""python shot.py <van|truck> <out> <views,comma> [w h spp] [opt=...]"""
import sys, os, importlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, kit, looks, scene
mod = importlib.import_module(sys.argv[1]); out = sys.argv[2]; views = sys.argv[3].split(",")
w, h, spp = (int(v) for v in ([a for a in sys.argv[4:] if a.isdigit()] or (960, 540, 24)))
sc = scene.reset(); scene.studio(sc); scene.AXLES[:] = mod.AXLES
t = time.time(); parts, S = mod.build(near='light' not in sys.argv); t1 = time.time() - t
root = scene.build(sys.argv[1], parts, looks.material)
by = {}
for p in parts: by[p.name] = by.get(p.name, 0) + len(p.T)
print("BUILD %.2f s, %d triangles" % (t1, kit.triangles(parts)), sorted(by.items(), key=lambda x: -x[1])[:14])
for v in views:
    e, to, l = mod.VIEWS[v]; scene.camera(sc, e, to, l); print("RENDER", v, round(scene.render(sc, f"{out}_{v}.png", w, h, spp), 1))
