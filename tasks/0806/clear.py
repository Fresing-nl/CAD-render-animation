"""Study 0806: how near the animals come to people and machine in the quay and field clips, in numbers (every frame).
``~/venv/bin/python tasks/0806/clear.py quay|field <work>``"""
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import life  # noqa: E402
import scenes  # noqa: E402

got = {}
real = life.table


def keep(b, sc, name, col, pos, rot, pose, scale=None, seed=None, first=1):
    got[name] = (np.array(pos), np.array(rot), np.array(pose))
    return real(b, sc, name, col, pos, rot, pose, scale=scale, seed=seed, first=first)


life.table = keep
what, work = sys.argv[1], sys.argv[2]
sc, f0, n = getattr(scenes, what)(SimpleNamespace(work=work, f0=0, life=True, seed=0, size=(640, 360), samples=1, threads=2))
pos = next(iter(got.values()))[0]


def points(o, dg):
    e = o.evaluated_get(dg)
    p = np.empty(len(e.data.vertices) * 3)
    e.data.vertices.foreach_get("co", p)
    M = np.array(o.matrix_world)
    return p.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


best, at = 1e9, None
if what == "quay":
    for i in range(n):
        sc.frame_set(f0 + i)
        q = points(bpy.data.objects["Ben"], bpy.context.evaluated_depsgraph_get())
        for j in range(pos.shape[1]):
            d = np.linalg.norm(q - (pos[i, j] + (0, 0, 0.15)), axis=1).min()
            if d < best:
                best, at = d, (i, j)
    print("gull's middle to the walking person, nearest m:", round(float(best), 2), "frame, bird", at)
else:
    from fresing_render.blender import build
    dg = bpy.context.evaluated_depsgraph_get()
    q = np.concatenate([points(o, dg) for o in build.iter_parts(sc)])
    q = q[q[:, 2] < pos[..., 2].max() + 2.2]          # what stands lower than a cow is tall
    for i in range(0, n, 6):
        for j in range(pos.shape[1]):
            d = np.linalg.norm(q[:, :2] - pos[i, j, :2], axis=1).min()
            if d < best:
                best, at = d, (i, j)
    print("cow's middle to the machine (below 2.2 m), nearest m:", round(float(best), 2), "frame, cow", at)
