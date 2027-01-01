"""What a jet of water meets (task 0898c): the shown shapes as *bodies* – what moves as one – and where the water sent at
each picture comes down on them.

A body's shapes stay where they are at the film's first picture; the water's way is carried into the body's own coordinates
at the very moment it is there. So a truck that drives through a jet is hit where it is then, and no shape is read twice.
Rays go to Blender's own trees (``ground_drag._Solid``), boxes first in NumPy: ``scene.ray_cast`` would ask every part."""

from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import jets as J

NEAR = 0.3                        # m of its way in which the water passes its own part …
PIPE = 0.12                       # … and the wall of another one it comes out of
TINY = 1e-9
SHARED = "FR vehicle detail"       # the modifier of blender/vehicles.py
SEA_ROLES = ("sea", "sea_cut")
ROWS = 8                          # rows of landings a second


class World:
    """``skip`` = names of objects water passes (the jets' own shapes)."""

    def __init__(self, scene, skip=()):
        from . import ground_drag as G
        self.scene, self.skip = scene, set(skip)
        self.g = G.Ground(scene, skip=skip)
        self.lo, self.hi, self.objs = self.g.lo, self.g.hi, self.g.objs
        more = [(ob, piece) for ob, got in pieces(scene, self.g.dg).items() if ob.name not in self.skip and ob.visible_get() for piece in got]
        if more:                                                  # (the app's vehicles)
            box = [_box(me, M) for _ob, (me, M) in more]
            self.objs = self.g.objs = [*self.objs, *more]
            self.lo = np.concatenate([self.lo.reshape(-1, 3), [b[0] for b in box]])
            self.hi = np.concatenate([self.hi.reshape(-1, 3), [b[1] for b in box]])
        self.mw = [ob.matrix_world.copy() if inst is None else None for ob, inst in self.objs]
        flat = [i for i, m in enumerate(self.mw) if m is not None and abs(m.to_3x3().determinant()) < TINY]
        self.body = np.zeros(len(self.objs), np.int64)            # 0 = stands still, -9 = not there (it has no size)
        self.body[flat] = -9
        self.pres = {}                                            # number of a shape -> (F,) is it there at this picture?
        self.there = {}                                           # body -> the same
        self.rest = {}                                            # body -> the picture its shapes are read at (0: the first)
        self.D = {}                                               # body -> (F, 4, 4) its way against the first picture
        self.owner = {}                                           # body -> the object it rides on
        self.sea = None
        self.casts = 0

    # ---- what comes and goes ----
    def comes(self, frames: int) -> None:
        """What a film shows and hides (Show, Hide and Fade steps) stops the water only while it is there."""
        num: dict = {}
        for i, (ob, _inst) in enumerate(self.objs):
            num.setdefault(ob.name, []).append(i)
        from . import ground_drag as G
        from . import logic
        for o in self.scene.objects:
            if o.animation_data is None or o.type != "MESH":
                continue
            there = shown(o, frames)
            if there is None or there.all() or not G._is_ground(o) or o.name in self.skip:
                continue
            i = num.get(o.name)
            if i is None:
                if not there.any() or not len(o.data.polygons):
                    continue
                M = logic.world(o).copy()
                i = [self._more(o, M)]
            self.pres.update(dict.fromkeys(i, there))

    def _more(self, o, M) -> int:
        c = np.array([tuple(M @ Vector(v)) for v in o.bound_box])
        self.objs = [*self.objs, (o, None)]
        self.mw.append(M)
        self.lo = np.concatenate([self.lo.reshape(-1, 3), c.min(0)[None] - 1e-5])
        self.hi = np.concatenate([self.hi.reshape(-1, 3), c.max(0)[None] + 1e-5])
        self.body = np.append(self.body, 0 if abs(M.to_3x3().determinant()) > TINY else -9)
        return len(self.objs) - 1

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
        ids, ways = {}, {}
        E = max([len(M) for M in places.values()] or [1])
        for i, name in enumerate(self.mover):
            M = places.get(name) if name else None
            if M is not None and name not in ways:
                ways[name] = _way(M)
            D, big, r = ways.get(name, (None, None, 0))
            pres = self.pres.get(i)
            if big is not None:                                   # (it grows out of nothing, or shrinks to it)
                pres = big if pres is None else big[:len(pres)] & pres[:len(big)]
                if big.any() and (r or self.body[i] == -9) and self.objs[i][1] is None:
                    self._again(i, self.scene.objects[name], M[r])
            if D is None and pres is None or self.body[i] == -9:
                continue
            key = (name if D is not None else None, None if pres is None else pres.tobytes())
            if key not in ids:
                b = ids[key] = len(self.D) + 1
                self.D[b] = np.tile(np.eye(4), (E, 1, 1)) if D is None else D
                self.owner[b], self.rest[b] = key[0], r
                if pres is not None:
                    self.there[b] = pres
            self.body[i] = ids[key]

    def _again(self, i: int, mover, M) -> None:
        """The place of a shape that had no size at the first picture, from where its mover stands when it has one."""
        ob = self.objs[i][0]
        chain, o = [], ob
        while o is not None and o != mover:
            chain.append(o.matrix_parent_inverse @ o.matrix_basis)
            o = o.parent
        W = Matrix(np.asarray(M).tolist())
        for m in reversed(chain):
            W = W @ m
        if abs(W.to_3x3().determinant()) < TINY:
            self.body[i] = -9
            return
        c = np.array([tuple(W @ Vector(v)) for v in ob.bound_box])
        self.mw[i], self.body[i] = W, 0
        self.lo[i], self.hi[i] = c.min(0) - 1e-5, c.max(0) + 1e-5
        self.g.solids.pop(i, None)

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
        k = np.flatnonzero((self.lo <= hi.max(0)).all(1) & (self.hi >= lo.min(0)).all(1)
                           & (self.body != -9 if any_body else self.body == body))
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
        if (any_body or body == 0) and d[2] < -0.5 and water_level(self.scene) is None:
            h = o[:, 2] - self.base(o[:, 0], o[:, 1])             # nothing is drawn there: the floor's height
            q = (h >= -0.02) & (h <= far) & ~np.isfinite(z)
            z[q], on[q], nn[q] = np.maximum(h[q], 0), 0, (0, 0, 1)
        return (z, nn, on) if any_body else (z, nn)

    def base(self, x, y):
        """The ground where none is drawn: the floor's height, beside a terrain the height of its nearest edge."""
        t = self.g.terrain
        if t is None:
            return np.full(np.shape(x), self.g.floor)
        x0, y0, x1, y1 = t.rect
        return np.asarray(t.height(np.clip(x, x0 + 1e-3, x1 - 1e-3).ravel(), np.clip(y, y0 + 1e-3, y1 - 1e-3).ravel()), float).reshape(np.shape(x))

    def deepest(self, p) -> float:
        """m from the highest of the places ``p`` down to the lowest ground there may be."""
        low = [self.g.floor]
        sea = water_level(self.scene)
        t = self.g.terrain
        if sea is not None:
            low.append(sea)
        elif t is not None:
            x0, y0, x1, y1 = t.rect
            x, y = np.meshgrid(np.linspace(x0, x1, 40)[1:-1], np.linspace(y0, y1, 40)[1:-1])
            low.append(float(np.min(t.height(x.ravel(), y.ravel()))))
        return float(np.max(np.asarray(p)[:, 2]) - min(low)) + 1.0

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
            self._meet(h, rows, Q, far, idx, body, best, own, frames)
            if not body:
                self._ground(h, rows, P, best)
        if self.sea is None:
            self._level(h, rows, P, best, self.base(P[..., 0], P[..., 1]), 0, only=~np.isfinite(best))
        k, r = np.nonzero(np.isfinite(best))
        j = np.floor(best[k, r]).astype(int)
        f = best[k, r] - j
        h.age[rows[k], r] = age[j] * (1 - f) + age[np.minimum(j + 1, len(age) - 1)] * f
        return h

    def _meet(self, h, rows, Q, far, idx, body, best, own, frames):
        if not len(idx):
            return
        A, B = Q[:, :, :-1], Q[:, :, 1:]
        lo, hi = np.minimum(A, B), np.maximum(A, B)
        some = []
        ulo, uhi = self.lo[idx].min(0), self.hi[idx].max(0)
        near = np.stack(np.nonzero((lo <= uhi).all(-1) & (hi >= ulo).all(-1)), 1)                    # (m, 3): row, ray, piece
        there = self.there.get(body)
        if there is not None and len(near):
            near = near[there[np.minimum(frames[near[:, 0], near[:, 2]], len(there) - 1)]]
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
            if gone < 0.03 or (n @ d > 0 and gone < PIPE):        # out of the pipe it comes from
                continue
            if j + f < best[k, r]:
                best[k, r] = j + min(f, 0.9999)
                m = rows[k]
                h.n[m, r] = n if n @ d < 0 else -n
                h.on[m, r] = body
                h.at[m, r] = p + d * f

    def _ground(self, h, rows, P, best):
        """The terrain and the water's level."""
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
        for z, body in levels:
            self._level(h, rows, P, best, z, body)

    def _level(self, h, rows, P, best, z, body, only=None):
        """The water comes down on the heights ``z`` under its way."""
        gap = P[..., 2] - z
        under = (gap[..., 1:] <= 0) & (gap[..., :-1] > 0)
        some = under.any(-1) if only is None else under.any(-1) & only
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
        """Heights under the jets, for the fine water: what stands still, looked down on from the water – a roof over it
        is no ground."""
        e = h.rows(paths.way.E)
        row = np.flatnonzero(paths.way.on[e] > 0.002)
        row = row[:: max(len(row) // 40, 1)]
        P = paths.P[e[row]]
        P = P[paths.t[None, None] <= h.age[row][..., None] + 0.02] if len(row) else P.reshape(-1, 3)     # (as far as it flies)
        if not len(P):
            return J.Ground(0, 0, 1.0, np.full((1, 1), self.g.floor), self.g.floor)
        a, b = P.min(0) - 2.5, P.max(0) + 2.5
        cell = max(float((b - a)[:2].max()) / cells, 0.25)
        nx, ny = int((b[0] - a[0]) / cell) + 1, int((b[1] - a[1]) / cell) + 1
        x, y = np.meshgrid(a[0] + (np.arange(nx) + 0.5) * cell, a[1] + (np.arange(ny) + 0.5) * cell)
        top = _lowest(P, a, cell, nx, ny).ravel() + 0.05
        o = np.stack([x.ravel(), y.ravel(), top], 1)
        z, _n = self.cast(0, o, (0, 0, -1.0), b[2] - a[2] + 200)
        z = top - z
        low = self.g.floor if self.sea is None else max(self.sea, self.g.floor)
        if self.sea is None and self.g.terrain is not None:
            low = float(np.min(self.base(x, y)))
        z[~np.isfinite(z)] = low
        if self.sea is not None:
            z = np.maximum(z, self.sea)
        return J.Ground(a[0], a[1], cell, z.reshape(ny, nx), low)


def _way(M):
    """(way against its rest, (F,) has it a size – None: always –, the picture it rests at) of a mover; way None = it stands."""
    big = np.abs(np.linalg.det(M[:, :3, :3])) > TINY
    if not big.any():
        return None, big, 0
    r = int(big.argmax())
    if not big.all():
        near = np.flatnonzero(big)
        M = M[near[np.clip(np.searchsorted(near, np.arange(len(M))), 0, len(near) - 1)]]
    D = M @ np.linalg.inv(M[r])
    return (None if np.abs(D - np.eye(4)).max() < 1e-4 else D), (None if big.all() else big), r


def _lowest(P, a, cell, nx, ny):
    """(ny, nx) the lowest the water passes over each cell; where none does, as over the nearest one that has some."""
    top = np.full((ny, nx), np.inf)
    i = np.clip(((P[:, 0] - a[0]) / cell).astype(int), 0, nx - 1)
    j = np.clip(((P[:, 1] - a[1]) / cell).astype(int), 0, ny - 1)
    np.minimum.at(top, (j, i), P[:, 2])
    for _ in range(nx + ny):
        gap = ~np.isfinite(top)
        if not gap.any():
            break
        w = np.pad(top, 1, constant_values=np.inf)
        near = np.stack([w[:-2, 1:-1], w[2:, 1:-1], w[1:-1, :-2], w[1:-1, 2:]])
        top = np.where(gap, near.min(0), top)
    return top


def pieces(scene, dg=None, only=None) -> dict:
    """{object: [(mesh, its place)]} of what is drawn as copies of shared shapes – the app's vehicles: the object itself
    holds next to nothing. ``only`` = one object."""
    want = {o.name: o for o in ([only] if only is not None else scene.objects) if SHARED in o.modifiers}
    out: dict = {}
    if not want:
        return out
    dg = dg or bpy.context.evaluated_depsgraph_get()
    for i in dg.object_instances:
        if i.is_instance and i.parent is not None and i.parent.name in want and i.object.type == "MESH":
            me = i.object.original.data
            if len(me.polygons):
                out.setdefault(want[i.parent.name], []).append((me, i.matrix_world.copy()))
    return out


def _box(me, M):
    P = np.empty(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get("co", P)
    M = np.array(M, float)
    P = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    return P.min(0), P.max(0)


def shown(ob, frames: int):
    """(F,) whether a film shows ``ob`` at each picture, or None: nothing shows or hides it."""
    from . import machining
    fc = next((f for f in machining._fcurves(ob) if f.data_path == "hide_render"), None)
    return None if fc is None else np.array([fc.evaluate(e + 1) < 0.5 for e in range(frames)])


def water_level(scene) -> float | None:
    """The sea's level when the picture has a sea, or None."""
    from . import floaters
    return float(scene.get("fr_waterline_z", 0.0)) if floaters.sea_object() is not None else None
