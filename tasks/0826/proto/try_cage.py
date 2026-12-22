import sys, importlib, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__file__))
import bpy, kit, scene
mod = importlib.import_module(sys.argv[1]); out = sys.argv[2]
sc = scene.reset(); scene.studio(sc)
V, F, *_ = mod.cage(); Vm, Fm = kit.smooth(V, F, 4); T = kit.tris(Fm)
scene.build("a", [kit.Part("a", "body", Vm, T, kit.vertex_normals(Vm, T))], scene.clay)
print("cage points", len(V), Vm.min(0), Vm.max(0))
c = Vm.mean(0)
import bpy
views = {"q": ((5.2, 4.4, 1.6), (-1.2, 0, 1.1), 38), "s": ((-2, 14, 1.4), (-2, 0, 1.25), 70), "f": ((11, 0.0, 1.5), (0, 0, 1.3), 100), "r": ((-9.5, 4.5, 1.9), (-2.4, 0, 1.2), 40)}
for k, (e, t, l) in views.items():
    scene.camera(sc, e, t, l); print(k, scene.render(sc, f"{out}_{k}.png", 800, 450, 12))
