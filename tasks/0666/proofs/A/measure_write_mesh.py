"""write_mesh's own steps on a scene with N other objects (one workshop part written again)."""
import sys
import time

import numpy as np

from _common import MW, W, bpy, scene, say

N = int(sys.argv[1]) if len(sys.argv) > 1 else 25000
sc = scene()
me = bpy.data.meshes.new("tri")
coll = bpy.data.collections.new("many")
for i in range(N):
    coll.objects.link(bpy.data.objects.new(f"o{i}", me))
sc.collection.children.link(coll)
bpy.context.view_layer.update()
MW.new_from(sc, W.example())
part = W.parts(MW.get(sc), detail="full", only={"wall wAB"})["wall wAB"]
m = MW.objects(sc)["wall wAB"].data
a = part.arrays()
n = len(a["co"])
steps = {}


def t(name, fn):
    t0 = time.perf_counter()
    fn()
    steps[name] = round(time.perf_counter() - t0, 4)


t("clear_geometry", m.clear_geometry)
t("vertices", lambda: (m.vertices.add(n), m.vertices.foreach_set("co", a["co"].ravel())))
t("loops", lambda: (m.loops.add(n), m.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32))))
t("polygons", lambda: (m.polygons.add(len(a["loop_total"])), m.polygons.foreach_set("loop_start", a["loop_start"])))
t("uv_layers.new", lambda: m.uv_layers.new(name="metres").data.foreach_set("uv", a["uv"].ravel()))
t("look_for x22", lambda: [MW._look_for(k, "") for k in W.KIND_IDS])
t("update", lambda: m.update(calc_edges=True))
t("validate", lambda: m.validate(clean_customdata=False))
t0 = time.perf_counter()
MW.write_mesh(m, part)
say("time", f"N={N}: write_mesh of one wall {time.perf_counter() - t0:.4f} s; steps {steps}")
