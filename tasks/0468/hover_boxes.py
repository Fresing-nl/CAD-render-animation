"""Study 0468 prototype: the hover / click ray tests only the parts whose box the ray goes through.

    blender -b <ship.blend> --python tasks/0468/hover_boxes.py -- <out.json>

Today every mouse move of a click picker runs ``scene.ray_cast`` (``blender/hover.py`` ``cast``), which goes over every
object of the scene. The prototype keeps the parts' world boxes in numpy arrays (made once per model state: each unique
mesh's own box once, then 8 corners x every object's matrix in one go), tests the ray against all boxes at once (slab
test, numpy) and asks only the parts whose box it enters, nearest first, with ``Object.ray_cast`` – stopping as soon as
a hit is nearer than the next box. Compared with ``scene.ray_cast`` on the same rays: same part, time per ray.
"""
import json
import math
import random
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()


class Boxes:
    def __init__(self, scene):
        t0 = time.perf_counter()
        obs = [o for o in scene.objects if o.type == "MESH" and o.get("fr_kind") == "part" and o.visible_get()]
        self.obs = obs
        local = {}
        idx = np.empty(len(obs), np.int64)
        meshes = []
        for i, o in enumerate(obs):
            k = o.data.name
            j = local.get(k)
            if j is None:
                me = o.data
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                meshes.append((co.min(0), co.max(0)) if len(co) else (np.zeros(3), np.zeros(3)))
                j = local[k] = len(meshes) - 1
            idx[i] = j
        lo = np.array([m[0] for m in meshes])[idx]
        hi = np.array([m[1] for m in meshes])[idx]
        self.t_meshes = time.perf_counter() - t0
        t1 = time.perf_counter()
        M = np.array([np.array(o.matrix_world, dtype=np.float64) for o in obs])          # (n, 4, 4)
        self.t_matrices = time.perf_counter() - t1
        corners = np.stack([np.where(np.array([(c >> a) & 1 for a in range(3)], bool), hi, lo) for c in range(8)], 1)
        w = np.einsum("nij,nkj->nki", M[:, :3, :3], corners) + M[:, None, :3, 3]
        self.lo, self.hi = w.min(1), w.max(1)
        self.t_build = time.perf_counter() - t0

    def cast(self, origin, direction):
        o = np.array(origin, np.float64)
        d = np.array(direction, np.float64)
        d = d / np.linalg.norm(d)
        inv = 1.0 / np.where(np.abs(d) < 1e-12, 1e-12, d)
        t1 = (self.lo - o) * inv
        t2 = (self.hi - o) * inv
        tmin = np.minimum(t1, t2).max(1)
        tmax = np.maximum(t1, t2).min(1)
        ok = (tmax >= np.maximum(tmin, 0.0))
        cand = np.nonzero(ok)[0]
        order = cand[np.argsort(np.maximum(tmin[cand], 0.0))]
        best, best_t, tested = None, math.inf, 0
        for i in order:
            if max(tmin[i], 0.0) > best_t:
                break
            ob = self.obs[i]
            mi = ob.matrix_world.inverted()
            lo_ = mi @ Vector(origin)
            ld = (mi.to_3x3() @ Vector(direction)).normalized()
            ev = ob.evaluated_get(dg)
            hit, loc, _n, idx = ev.ray_cast(lo_, ld)
            tested += 1
            if hit:
                t = (ob.matrix_world @ loc - Vector(origin)).length
                if t < best_t:
                    best, best_t = ob, t
        return best, best_t, len(cand), tested


def rays(n=40, seed=3):
    """Rays as a person's mouse would make them: from a camera place round the ship, through a random part's middle."""
    rnd = random.Random(seed)
    parts = [o for o in sc.objects if o.get("fr_kind") == "part"]
    hub = next((o for o in parts if o.get("fr_name") == "WHEEL HUB WH-800"), parts[0])
    out = []
    for k in range(n):
        target = (hub if k < 8 else rnd.choice(parts)).matrix_world.translation
        a = rnd.uniform(0, 2 * math.pi)
        eye = target + Vector((math.cos(a), math.sin(a), 0.7)).normalized() * rnd.uniform(4.0, 40.0)
        out.append((eye, (target - eye).normalized()))
    return out


def main():
    res = {"objects": len(bpy.data.objects)}
    bx = Boxes(sc)
    res["boxes: parts"] = len(bx.obs)
    res["boxes: build s"] = round(bx.t_build, 3)
    res["boxes: meshes s / matrices s"] = [round(bx.t_meshes, 3), round(bx.t_matrices, 3)]
    rs = rays()
    for _o, _d in rs[:2]:                      # first calls build Blender's own trees: not counted
        sc.ray_cast(dg, _o, _d)
        bx.cast(_o, _d)
    t_scene, t_box, same, cands, tests = [], [], 0, [], []
    for o, d in rs:
        t0 = time.perf_counter()
        hit, _loc, _n, _i, ob, _m = sc.ray_cast(dg, o, d)
        t_scene.append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        b, _t, nc, nt = bx.cast(o, d)
        t_box.append(time.perf_counter() - t0)
        cands.append(nc)
        tests.append(nt)
        a = getattr(ob, "original", ob).name if hit and ob is not None else None
        bn = b.name if b is not None else None
        same += (a == bn)
        if a != bn:
            ka = bpy.data.objects[a].get("fr_kind", bpy.data.objects[a].type) if a else None
            res.setdefault("different", []).append([a, ka, bn])
    res["rays"] = len(rs)
    res["scene.ray_cast ms (mean / max)"] = [round(1000 * np.mean(t_scene), 2), round(1000 * max(t_scene), 2)]
    res["boxes ms (mean / max)"] = [round(1000 * np.mean(t_box), 2), round(1000 * max(t_box), 2)]
    res["boxes: candidates mean / parts tested mean"] = [round(float(np.mean(cands)), 1), round(float(np.mean(tests)), 1)]
    res["same part hit"] = f"{same} of {len(rs)}"
    print("HOVERBOX", json.dumps(res), flush=True)
    with open(OUT, "w") as fh:
        json.dump(res, fh, indent=1)


main()
