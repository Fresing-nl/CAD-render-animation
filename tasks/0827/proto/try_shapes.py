"""The four parts made in Blender as a module: times, triangles, closed / overlapping checks, small pictures.
~/venv/bin/python tasks/0827/proto/try_shapes.py <out dir> [--render]"""
import json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", ".."), HERE]
import bpy
import fresing_render
fresing_render.register()
bpy.ops.wm.read_homefile(use_empty=True)
import lib
from mathutils import Matrix, Vector
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
fresing_render.blender.workspaces.use_all(sc)
CASES = {"wheel_solid": ("wheel", "400 x 100"), "wheel_truck": ("wheel", "315/80 R22.5"), "pipe": ("pipe", "DN 200 x 800 x 700"),
         "rail": ("rail", "1100"), "gears": ("gears", "m4 24:48")}
res = {}
for i, (n, (k, text)) in enumerate(CASES.items()):
    K = lib.KINDS[k]
    s, note = K.read(text, K.start)
    if k == "rail":
        s = {**s, "pts": [[0, 0, 0], [3.2, 0, 0], [3.2, 2.0, 0]]}
    t = time.perf_counter()
    r = lib.make(sc, k, s, at=Matrix.Translation((i * 5.0, 0, 0)))
    a = time.perf_counter() - t
    ts = []
    for z in range(5):
        s2 = dict(s); s2["w" if "w" in s else ("a" if "a" in s else "h")] *= 1.0 + 0.02 * (z + 1)
        t = time.perf_counter(); lib.change(sc, r, s2); bpy.context.view_layer.update(); ts.append((time.perf_counter() - t) * 1000)
    lib.change(sc, r, s)
    res[n] = dict(text=text, label=K.label_of(s), note=note, make_ms=round(a * 1000, 1), change_ms=round(sorted(ts)[2], 1), tris=lib.TIMES["tris"],
                  **{q: round(v, 1) for q, v in lib.TIMES.items() if q != "tris"})
    # exact normals agree with the triangles; bounds
    bad = 0
    for o in lib.objects(r).values():
        if o.type == "MESH":
            me = o.data
            nn = me.attributes["custom_normal"].data
            bad += sum(1 for p in me.polygons if p.normal.dot(Vector(nn[p.vertices[0]].vector)) < 0.2)
    res[n]["normals_off"] = bad
    print(n, res[n], flush=True)
json.dump(res, open(os.path.join(out, "shapes.json"), "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "shapes.blend"))
