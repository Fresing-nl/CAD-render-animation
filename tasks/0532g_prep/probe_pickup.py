"""Prep 0532g probe 7: where the quadrant's groove is against the cable round the moment it takes it (frames 140-150)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
import numpy as np, bpy
sc = S.start(); made = S.animate(sc, S.set_up(sc))
from fresing_render.blender import paths, paths_sea
keep = {}; o = paths._draw
def draw(scene, item, rel, first, ref=None):
    r = o(scene, item, rel, first, ref)
    if first is not None: keep["res"] = paths._STATE["drawn"][item.name][2]
    return r
paths._draw = draw
bpy.ops.fresing.anim_build()
r = keep["res"]; m = r["scale"]; it = paths.find(sc, made["cable"]); k = paths._wheel_indices(it).index(made["quadrant"])
q = S.part(sc, "QUADRANT"); M = np.array(it.part.matrix_world)
for f in (140, 144, 146, 147, 148, 149, 150, 155):
    sc.frame_set(f); bpy.context.view_layer.update()
    W = q.matrix_world; o_ = np.array(sc.objects["QUADRANT"].matrix_world.translation)
    p = r["points"][f - 1] @ M[:3, :3].T + M[:3, 3]
    c = paths._wheels(it)[k]; ob = c.id_data
    cen = np.array(paths_sea.wheel_centres(it, f)) if hasattr(paths_sea, "wheel_centres") else None
    from fresing_render.blender import joints
    piv = np.array([1.2 - 4.2, 0.0, 3.7 + joints.get_value(joints.find(sc, "Quadrant up"))])
    A, d = p[:-1], p[1:] - p[:-1]; w = np.clip(((piv - A) * d).sum(1) / np.maximum((d * d).sum(1), 1e-18), 0, 1); n = A + w[:, None] * d - piv
    j = int(np.linalg.norm(n, axis=1).argmin())
    print("frame", f, "centre", np.round(piv, 2).tolist(), "cable nearest the centre", round(float(np.linalg.norm(n[j])), 3), "at angle from straight up", round(float(np.degrees(np.arctan2(-n[j][0], n[j][2]))), 1), "wrap", np.round(np.degrees(r["wrap"][f - 1]), 1).tolist(), "hang", int(r["sea"]["hang"][f - 1]), "radius", round(float(c.radius), 3))
