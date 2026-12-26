"""Prep 0532g probe 5: the built project reopened; posing the same moments live; costs; the refused winch."""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
import numpy as np, bpy
sc = S.start(); made = S.animate(sc, S.set_up(sc))
from fresing_render.blender import paths, second_end, spool, joints, animation, paths_rollers
name = made["cable"]
assert bpy.ops.fresing.anim_build() == {"FINISHED"}
def tube(sc):
    it = paths.find(sc, name); dg = bpy.context.evaluated_depsgraph_get(); ob = it.part.evaluated_get(dg); me = ob.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); ob.to_mesh_clear(); return v.reshape(-1, 3)
fr = (1, 126, 280, 420, 530, 651); a = {}
for f in fr: sc.frame_set(f); bpy.context.view_layer.update(); a[f] = tube(sc)
vals = {}
for f in fr:
    sc.frame_set(f); vals[f] = {j.name: joints.get_value(j) for j in sc.fresing.joints}
p = os.path.join(sc.fresing.out_folder, "x.blend"); bpy.ops.wm.save_as_mainfile(filepath=p); bpy.ops.wm.open_mainfile(filepath=p)
sc = bpy.context.scene
for f in fr:
    sc.frame_set(f); bpy.context.view_layer.update(); b = tube(sc)
    print("reopened", f, len(b) == len(a[f]) and float(np.abs(b - a[f]).max()))
it = paths.find(sc, name); print("panel now:", it.problem, "| let go:", paths._let_goes(it), "| stations:")
from fresing_render.blender import lay_stations
try: 
    sc.frame_set(280); n = lay_stations.now(sc, it); print([(r["label"], r["pull"] and round(r["pull"], 2), r["r"] and round(r["r"], 2)) for r in n["stations"]])
except Exception as e: print("stations:", repr(e))
bpy.ops.fresing.anim_clear() ; bpy.context.view_layer.update()
for f in (126, 280, 420):          # the same poses by hand
    sc.frame_set(f)
    for j in list(sc.fresing.joints):
        if not j.follows: joints.set_value(j, vals[f][j.name])
    bpy.context.view_layer.update(); t = time.perf_counter(); paths._rebuild(sc, paths.find(sc, name)); t = time.perf_counter() - t
    bpy.context.view_layer.update(); b = tube(sc); A = a[f][:len(a[f]) // 20 * 20].reshape(-1, 20, 3).mean(1); B = b[:len(b) // 20 * 20].reshape(-1, 20, 3).mean(1)
    def off(p, l): e = l[1:] - l[:-1]; w = np.clip(((p - l[:-1]) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1); return float(np.linalg.norm(p - l[:-1] - w[:, None] * e, axis=1).min())
    d = [off(q, A) for q in B]
    print("posed", f, "verts", len(b), "farthest from the built one", round(max(d), 4), "ms", round(1000 * t, 1))
print(paths.set_keep_tight(sc, paths.find(sc, name), True))
r = paths._tighten(sc, paths.find(sc, name), paths._rel_now(paths.find(sc, name), paths._inputs_of(paths.find(sc, name))[1])[None], paths._inputs_of(paths.find(sc, name))[1], None, l := [])
print("winch:", l, r[1])
it = paths.find(sc, name); print("frame", sc.frame_current, "values", {j.name: (round(joints.get_value(j), 3), round(vals[420][j.name], 3)) for j in sc.fresing.joints if "Quad" in j.name or "Cable L" in j.name}, "start", np.round(b[0], 2), np.round(a[420][0], 2), "holds", [c.holds_at for c in it.contacts][-1])
print("range built", a[420].min(0), a[420].max(0), "posed", b.min(0), b.max(0))
