"""Counts parts that go through each other while an exploded view plays – for the tests of task 1000a, and on purpose
WITHOUT the app's own ways, clash check or placing: it takes the built film as Blender plays it (``frame_set``, each
part's ``matrix_world``), makes closed solids of the meshes and lets ``manifold3d`` cut every pair whose boxes meet.

Two counts per pair and frame, both against the closed assembly (the frame given as ``closed``):

* ``new``   the pair shares no volume when closed and does at this frame (the brief's count);
* ``more``  the pair shares some when closed (a thread in its tapped hole, two round faces of other facets) and shares
  clearly more at this frame – a pin that leaves sideways through its bore is no excuse.

Touching is no overlap: a film of ``SKIN`` over half the smaller part's surface is let go (32-bit places, sliding faces).
"""

from __future__ import annotations

import bpy
import manifold3d as m3
import numpy as np

SKIN = 2e-5          # m
SAME = 2e-6          # m: a pair whose places against each other are the closed ones is as when closed


class Solid:
    def __init__(self, ob):
        me = ob.data
        n = len(me.vertices)
        co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co)
        me.calc_loop_triangles()
        tri = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", tri)
        co, tri = co.reshape(-1, 3), tri.reshape(-1, 3)
        q, first, inv = np.unique(np.round(co / 1e-6).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        co, tri = co[first], inv.reshape(-1)[tri]
        tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
        self.co, self.tri = co.astype(float), tri
        c = np.cross(self.co[tri[:, 1]] - self.co[tri[:, 0]], self.co[tri[:, 2]] - self.co[tri[:, 0]])
        self.area = float(np.linalg.norm(c, axis=1).sum() / 2.0)
        self.lo, self.hi = self.co.min(axis=0), self.co.max(axis=0)
        self.man = m3.Manifold(m3.Mesh(co.astype(np.float32), tri.astype(np.uint32)))
        self.good = self.man.status() == m3.Error.NoError and self.man.volume() > 0
        self.volume = self.man.volume() if self.good else 0.0


def parts(scene, under=None) -> list:
    out = []
    for o in scene.objects:
        if o.type == "MESH" and o.get("fr_kind") in ("part", "assembly") and len(o.data.polygons) and not o.hide_viewport:
            p = o
            while under is not None and p is not None and p != under:
                p = p.get("fr_cad_parent") if isinstance(p.get("fr_cad_parent"), bpy.types.Object) else p.parent
            if under is None or p is not None:
                out.append(o)
    return out


def _boxes(sol, W):
    c = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)])
    pts = np.where(c[None], np.array([s.hi for s in sol])[:, None], np.array([s.lo for s in sol])[:, None])
    p = np.einsum("nij,nkj->nki", W[:, :3, :3], pts) + W[:, None, :3, 3]
    return p.min(axis=1), p.max(axis=1)


class Count:
    def __init__(self, scene, obs, solids=None):
        self.scene, self.obs = scene, obs
        self.names = [o.get("fr_name") or o.name for o in obs]
        kept = {} if solids is None else solids
        self.sol = []
        for o in obs:
            if o.data.name not in kept:
                kept[o.data.name] = Solid(o)
            self.sol.append(kept[o.data.name])
        self.memo: dict = {}
        self.closed_rel: dict = {}
        self.closed_vol: dict = {}
        self.tests = 0

    def places(self):
        return np.array([np.array(o.matrix_world) for o in self.obs], float)

    def shared(self, i, j, rel) -> float:
        """The volume the two share with ``j`` at ``rel`` in ``i``'s frame."""
        key = (i, j, tuple(np.round(rel[:3].reshape(-1), 6)))
        v = self.memo.get(key)
        if v is None:
            self.tests += 1
            both = self.sol[i].man ^ self.sol[j].man.transform(rel[:3])
            v = self.memo[key] = max(0.0, float(both.volume()))
        return v

    def close(self, W) -> None:
        self.Wc = W

    def at(self, W) -> list:
        """[(i, j, volume now, volume closed)] of the pairs that share clearly more than when closed."""
        lo, hi = _boxes(self.sol, W)
        n = len(self.obs)
        hit = np.all(lo[:, None] < hi[None] - 1e-6, axis=2) & np.all(lo[None] < hi[:, None] - 1e-6, axis=2)
        out = []
        inv = np.linalg.inv(W)
        for i, j in zip(*np.nonzero(np.triu(hit, 1))):
            a, b = self.sol[i], self.sol[j]
            if not (a.good and b.good):
                continue
            rel = inv[i] @ W[j]
            rc = self.closed_rel.get((i, j))
            if rc is None:
                rc = self.closed_rel[(i, j)] = np.linalg.inv(self.Wc[i]) @ self.Wc[j]
            if np.abs(rel - rc).max() < SAME:
                continue
            eps = SKIN * min(a.area, b.area) / 4.0 + 1e-12
            v = self.shared(i, j, rel)
            if v <= eps:
                continue
            v0 = self.closed_vol.get((i, j))
            if v0 is None:
                v0 = self.closed_vol[(i, j)] = self.shared(i, j, rc)
            if v0 <= eps or v > 1.5 * v0 + eps:
                out.append((int(i), int(j), v, v0 if v0 > eps else 0.0))
        return out


def film(scene, f0: int, f1: int, closed: int, under=None, parts_=None, sub: int = 1) -> dict:
    """The built film's frames ``f0`` … ``f1`` (``sub`` places a frame): {"new": n, "more": n, "pairs": {(a, b):
    [frames]}, …}."""
    obs = parts_ if parts_ is not None else parts(scene, under)
    c = Count(scene, obs)
    scene.frame_set(closed)
    c.close(c.places())
    new = more = 0
    pairs: dict = {}
    for k in range((f1 - f0) * sub + 1):
        f, s = f0 + k // sub, (k % sub) / sub
        scene.frame_set(f, subframe=s)
        for i, j, v, v0 in c.at(c.places()):
            if v0 > 0.0:
                more += 1
            else:
                new += 1
            pairs.setdefault((c.names[i], c.names[j], i, j, v0 > 0.0), []).append((round(f + s, 2), v * 1e9))
    return {"new": new, "more": more, "pairs": pairs, "parts": len(obs), "tests": c.tests,
            "bad": sum(1 for s in c.sol if not s.good)}
