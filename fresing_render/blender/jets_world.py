"""What a jet of water meets (task 0898c): the shown shapes as *bodies* – what moves as one – and where the water sent at
each picture comes down on them.

A body's shapes stay where they are at the film's first picture; the water's way is carried into the body's own coordinates
at the very moment it is there. So a truck that drives through a jet is hit where it is then, and no shape is read twice.
Rays go to Blender's own trees (``ground_drag._Solid``), boxes first in NumPy: ``scene.ray_cast`` would ask every part."""

from __future__ import annotations

import numpy as np
from mathutils import Vector

from ..core import jets as J

NEAR = 0.3                        # m of its way in which the water passes its own part and what it comes out of
SEA_ROLES = ("sea", "sea_cut")
ROWS = 8                          # rows of landings a second


class World:
    """``skip`` = names of objects water passes (the jets' own shapes)."""

    def __init__(self, scene, skip=()):
        from . import ground_drag as G
        self.scene = scene
        self.g = G.Ground(scene, skip=skip)
        self.lo, self.hi, self.objs = self.g.lo, self.g.hi, self.g.objs
        self.mw = [ob.matrix_world.copy() if inst is None else None for ob, inst in self.objs]
        self.body = np.zeros(len(self.objs), np.int64)            # 0 = stands still
        self.D = {}                                               # body -> (F, 4, 4) its way against the first picture
        self.owner = {}                                           # body -> the object it rides on
        self.sea = None
        self.casts = 0

    # ---- what moves ----
    def movers(self, region=None) -> dict:
        """name -> object: what has to be read picture by picture to know where the shapes are."""
        from . import flex
        busy = flex._frame_work(self.scene)
        memo, out = {}, {}

        def own(o) -> bool:
            return o.animation_data is not None or bool(len(o.constraints))

        def mover(o):
            chain = []
            top = None
            while o is not None:
                if o.name in memo:
                    top = memo[o.name]
                    break
                chain.append(o)
                if own(o):
                    top = o
                    break
                o = o.parent
            for c in chain:
                memo[c.name] = top
            return top
        self.mover = [None] * len(self.objs)
        for i, (ob, _inst) in enumerate(self.objs):
            if ob.name not in busy:
                continue
            m = mover(ob)
            if m is not None:
                self.mover[i] = m.name
                out[m.name] = m
        return out

    def moving(self, places: dict) -> None:
        """``places``: mover's name -> (F, 4, 4) in the world, the first picture first."""
        ids = {}
        for i, name in enumerate(self.mover):
            M = places.get(name) if name else None
            if M is None:
                continue
            if name not in ids:
                D = M @ np.linalg.inv(M[0])
                still = np.abs(D - np.eye(4)).max() < 1e-4
                ids[name] = 0 if still else len(self.D) + 1
                if not still:
                    self.D[ids[name]] = D
                    self.owner[ids[name]] = name
            self.body[i] = ids[name]

    # ---- rays ----
    def solid(self, i):
        s = self.g.solids.get(i)
        if s is None:
            from . import ground_drag as G
            ob, inst = self.objs[i]
            s = (G._Solid(ob, self.mw[i], bvh=G._bvh(ob.data)) if inst is None and ob.type == "MESH" and not len(ob.modifiers)
                 else G._Solid(ob, self.mw[i], dg=self.g.dg) if inst is None else G._Solid(ob, inst[1], bvh=G._bvh(inst[0])))
            self.g.solids[i] = s
        return s

    def _one(self, s, p, q):
        """The first face between two points: (share of the way, direction) or None."""
        a, b = s.mi @ Vector(p), s.mi @ Vector(q)
        d = b - a
        L = d.length
        if L < 1e-9:
            return None
        self.casts += 1
        hit, loc, n, _i = s.cast(a, d / L)
        if not hit:
            return None
        f = (loc - a).length / L
        if f > 1.0:
            return None
        n = (s.mi.to_3x3().transposed() @ n).normalized()
        return f, np.array(n)

    def cast(self, body: int, o, d, far: float, any_body: bool = False):
        """(distance, direction) of the first shape of ``body`` along ``d`` from each of ``o`` (its rest coordinates);
        ``any_body``: of every body as it stands at the first picture, and which."""
        o, d = np.asarray(o, float), np.asarray(d, float)
        n = len(o)
        z, nn, on = np.full(n, np.inf), np.tile([0.0, 0, 1], (n, 1)), np.full(n, -1)
        if not n:
            return (z, nn, on) if any_body else (z, nn)
        e = o + d * far
        lo, hi = np.minimum(o, e), np.maximum(o, e)
        k = np.flatnonzero((self.lo <= hi.max(0)).all(1) & (self.hi >= lo.min(0)).all(1) & (any_body | (self.body == body)))
        for i in k.tolist():
            q = np.flatnonzero(((lo <= self.hi[i]) & (hi >= self.lo[i])).all(1))
            if len(q):
                s = self.solid(i)
                for c in q.tolist():
                    got = self._one(s, o[c], e[c])
                    if got is not None and got[0] * far < z[c]:
                        z[c], nn[c], on[c] = got[0] * far, got[1] * (1 if got[1] @ d < 0 else -1), self.body[i]
        if self.g.terrain is not None and (any_body or body == 0) and d[2] < -0.5:
            t = self.g.terrain
            x0, y0, x1, y1 = t.rect
            q = np.flatnonzero((o[:, 0] > x0) & (o[:, 0] < x1) & (o[:, 1] > y0) & (o[:, 1] < y1))
            if len(q):
                h = o[q, 2] - t.height(o[q, 0], o[q, 1])
                better = (h >= -0.5) & (h <= far) & (h < z[q])
                z[q[better]], on[q[better]] = np.maximum(h[better], 0), 0
        if (any_body or body == 0) and d[2] < -0.5 and self.g.terrain is None and not self._floor():
            h = o[:, 2] - self.g.floor                            # no ground is drawn: the floor's height
            q = (h >= -0.02) & (h <= far) & (h < z)
            z[q], on[q], nn[q] = np.maximum(h[q], 0), 0, (0, 0, 1)
        return (z, nn, on) if any_body else (z, nn)

    def _floor(self) -> bool:
        """Is there a drawn floor or ground at the floor's height?"""
        z = self.g.floor
        if getattr(self, "_drawn", None) is None:
            self._drawn = self._look(z)
        return self._drawn

    def _look(self, z: float) -> bool:
        return bool(((np.abs(self.hi[:, 2] - z) < 0.3) & ((self.hi[:, :2] - self.lo[:, :2]) > 20).all(1)).any()) if len(self.lo) else False

    # ---- where the water comes down ----
    def hits(self, paths: J.Paths, own=(), first: int = 0) -> J.Hits:
        """Every ray's first meeting. ``own`` = names of the parts the nozzle is on (passed near the nozzle)."""
        w = paths.way
        step = max(int(round(w.fps / ROWS)), 1) if not w.still else 1
        h = J.Hits.none(w.E, paths.R, step)
        e = h.rows(w.E)
        wet = w.on[e] > 0.002
        rows = np.flatnonzero(wet)
        if not len(rows):
            return h
        for r in e[rows]:
            paths.need(r, r)
        # fewer, longer pieces of the way where it is nearly straight
        T = np.r_[0:8, np.arange(8, J.STEPS, 2)]
        if T[-1] != J.STEPS - 1:
            T = np.r_[T, J.STEPS - 1]
        P = paths.P[e[rows]][:, :, T].astype(float)               # (K, R, S, 3) world
        age = paths.t[T]
        best = np.full((len(rows), paths.R), np.inf)              # piece + share
        far = np.linalg.norm(P - P[:, :, :1], axis=-1)
        a, b = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0)
        frames = np.clip(np.rint(e[rows][:, None] + age[None] * w.fps).astype(int), 0, w.E - 1)     # (K, S)
        for body in [0, *self.D]:
            idx = np.flatnonzero(self.body == body)
            Q = P
            if body:
                Di = np.linalg.inv(self.D[body])[np.minimum(frames, len(self.D[body]) - 1)]          # (K, S, 4, 4)
                Q = np.einsum("ksij,krsj->krsi", Di[..., :3, :3], P) + Di[:, None, :, :3, 3]
                a, b = Q.reshape(-1, 3).min(0), Q.reshape(-1, 3).max(0)
            idx = idx[(self.lo[idx] <= b).all(1) & (self.hi[idx] >= a).all(1)] if len(idx) else idx
            self._meet(h, rows, Q, far, idx, body, best, own)
            if not body:
                self._ground(h, rows, P, best)
        k, r = np.nonzero(np.isfinite(best))
        j = np.floor(best[k, r]).astype(int)
        f = best[k, r] - j
        h.age[rows[k], r] = age[j] * (1 - f) + age[np.minimum(j + 1, len(age) - 1)] * f
        return h

    def _meet(self, h, rows, Q, far, idx, body, best, own):
        if not len(idx):
            return
        A, B = Q[:, :, :-1], Q[:, :, 1:]
        lo, hi = np.minimum(A, B), np.maximum(A, B)
        some = []
        ulo, uhi = self.lo[idx].min(0), self.hi[idx].max(0)
        near = np.stack(np.nonzero((lo <= uhi).all(-1) & (hi >= ulo).all(-1)), 1)                    # (m, 3): row, ray, piece
        if not len(near):
            return
        nlo, nhi = lo[near[:, 0], near[:, 1], near[:, 2]], hi[near[:, 0], near[:, 1], near[:, 2]]
        for i in idx.tolist():
            q = np.flatnonzero((nlo <= self.hi[i]).all(1) & (nhi >= self.lo[i]).all(1))
            if len(q):
                some.append(np.c_[near[q], np.full(len(q), i)])
        if not some:
            return
        c = np.concatenate(some)
        c = c[np.lexsort((c[:, 2], c[:, 1], c[:, 0]))]
        for k, r, j, i in c.tolist():
            if j > best[k, r]:
                continue
            s = self.solid(i)
            if s.ob.name in own and far[k, r, j + 1] < NEAR:
                continue
            p, q = Q[k, r, j], Q[k, r, j + 1]
            got = self._one(s, p, q)
            if got is None:
                continue
            f, n = got
            d = q - p
            gone = far[k, r, j] + f * float(np.linalg.norm(d))
            if gone < 0.03 or (n @ d > 0 and gone < NEAR):        # out of the pipe it comes from
                continue
            if j + f < best[k, r]:
                best[k, r] = j + min(f, 0.9999)
                m = rows[k]
                h.n[m, r] = n if n @ d < 0 else -n
                h.on[m, r] = body
                h.at[m, r] = p + d * f

    def _ground(self, h, rows, P, best):
        """The terrain, the water's level, or – with nothing drawn there – the floor's height."""
        t = self.g.terrain
        levels = []
        if t is not None:
            x0, y0, x1, y1 = t.rect
            x, y = P[..., 0], P[..., 1]
            inside = (x > x0) & (x < x1) & (y > y0) & (y < y1)
            z = np.full(x.shape, -np.inf)
            z[inside] = t.height(x[inside], y[inside])
            levels.append((z, 0))
        sea = water_level(self.scene)
        self.sea = sea
        if sea is not None:
            levels.append((np.full(P.shape[:-1], sea), -1))
        elif t is None and not self._floor():
            levels.append((np.full(P.shape[:-1], self.g.floor), 0))
        for z, body in levels:
            gap = P[..., 2] - z
            under = (gap[..., 1:] <= 0) & (gap[..., :-1] > 0)
            some = under.any(-1)
            k, r = np.nonzero(some)
            j = under[k, r].argmax(-1)
            f = np.clip(gap[k, r, j] / np.maximum(gap[k, r, j] - gap[k, r, j + 1], 1e-9), 0, 0.9999)
            ok = np.isfinite(f) & (j + f < best[k, r])
            k, r, j, f = k[ok], r[ok], j[ok], f[ok]
            best[k, r] = j + f
            m = rows[k]
            h.n[m, r] = (0, 0, 1)
            h.on[m, r] = body
            h.at[m, r] = P[k, r, j] + (P[k, r, j + 1] - P[k, r, j]) * f[:, None]

    def ground(self, paths: J.Paths, h: J.Hits, cells: int = 36) -> J.Ground:
        """Heights under the jets, for the fine water: what stands still, from above."""
        e = h.rows(paths.way.E)
        P = paths.P[e[paths.way.on[e] > 0.002]]
        P = P[:: max(len(P) // 40, 1)].reshape(-1, 3)
        if not len(P):
            return J.Ground(0, 0, 1.0, np.full((1, 1), self.g.floor), self.g.floor)
        a, b = P.min(0) - 2.5, P.max(0) + 2.5
        cell = max(float((b - a)[:2].max()) / cells, 0.25)
        nx, ny = int((b[0] - a[0]) / cell) + 1, int((b[1] - a[1]) / cell) + 1
        x, y = np.meshgrid(a[0] + (np.arange(nx) + 0.5) * cell, a[1] + (np.arange(ny) + 0.5) * cell)
        o = np.stack([x.ravel(), y.ravel(), np.full(nx * ny, b[2])], 1)
        z, _n = self.cast(0, o, (0, 0, -1.0), b[2] - a[2] + 200)
        z = b[2] - z
        low = self.g.floor if self.sea is None else max(self.sea, self.g.floor)
        z[~np.isfinite(z)] = low
        if self.sea is not None:
            z = np.maximum(z, self.sea)
        return J.Ground(a[0], a[1], cell, z.reshape(ny, nx), low)


def water_level(scene) -> float | None:
    """The sea's level when the picture has a sea, or None."""
    from . import floaters
    return float(scene.get("fr_waterline_z", 0.0)) if floaters.sea_object() is not None else None
