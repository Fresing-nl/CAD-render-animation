"""The carriage drags the cable 3 m (0..2 s); then (2..4 s) the cable pays 0 / 0.001 / 1 m. Rollers' rim travel at 2 s and 4 s.
Then: the model moved by the app's own place.move after the cable was drawn - does the cable's free end go along?"""
from common import *
import numpy as np
import test_cable_carried_0768 as C
from fresing_render.blender import paths, place
fresh("test_carried.step")
for pay in (None, 0.001, 1.0):
    sc = C.load(TMP); it, _ = C.carried(sc); an = sc.fresing.animations[0]
    if pay is not None:
        b = an.blocks.add(); b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", it.joint, 2.0, 2.0, "LINEAR"; b.use_from, b.to_dist = True, pay
    animation.bake(sc, an); f2 = sc.frame_start + 50
    print("pay", pay, "at 2 s (carriage at", end=" "); sc.frame_set(f2); up(); print(round(joints.get_value(joints.find(sc, "Travel")), 3), "m):", [round(v*.15, 3) for v in C.values_at(sc, f2)], "at the end", [round(v*.15, 3) for v in C.values_at(sc, sc.frame_end)])
sc = C.load(TMP); it, _ = C.carried(sc); root = build.model_roots(sc)[0]
def ends():
    up(); c = paths.find(sc, "Carried"); dg = bpy.context.evaluated_depsgraph_get(); ev = c.part.evaluated_get(dg); me = ev.to_mesh()
    co = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", co); co = co.reshape(-1,3); W = np.array(root.matrix_world.inverted() @ c.part.matrix_world); w = co @ W[:3,:3].T + W[:3,3]; ev.to_mesh_clear()
    return "in the model's own coordinates x %.2f..%.2f y %.2f..%.2f" % (w[:,0].min(), w[:,0].max(), w[:,1].min(), w[:,1].max())
print("before the move", ends())
print("note:", repr(place.move(sc, [root], Matrix.Translation((0, 5, 0))))); print("after the model moved 5 m in y", ends())
c = paths.find(sc, "Carried"); print("status", {k: getattr(c, k) for k in ("status", "why", "note", "error") if hasattr(c, k)})
