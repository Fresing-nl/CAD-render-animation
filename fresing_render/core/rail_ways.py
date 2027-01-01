"""Roads and buildings give way to a railway track (task 0904c). No Blender.

* ``clip(rails, mesh)``: a road's drawn ribbon (``roads.mesh``'s dictionary) without what lies on a track's bed: cut along both sides of it (a
  ribbon lies on the ground as drawn: it climbs the bank up to the bed). What is well above (a road's bridge) or below a track stays whole.
* ``uncover(terrain, rails, mask, tx, ty)``: the ground's faces a ribbon hides, without those of a track's bed: it must be seen.
* ``near_key(rails, rect)``: what of the tracks a ribbon there is drawn from.
* ``at(rails, X, Y)``: the tracks whose bed covers one of these places (what a building stands on).

A real level crossing is 0904e's: it puts its panels where ``clip`` left the bed free."""

from __future__ import annotations

import numpy as np

from . import rail_net as N
from . import rail_track as RT

OVER, BELOW = N.APART_HIGH, 4.0      # m a track lies over / under a road before the road passes it untouched
UNDER = 0.08                         # m a ribbon still goes under a paved track's edge
SKIRT = 0.25                         # m a cut edge is closed downwards: nobody looks in under the road
WIDE = 14.0                          # m beyond the bed a face's far corner is still measured


def half(bed) -> float:
    """Half the width a ribbon keeps off: the paving of a paved track, else its level strip."""
    return RT.PAVED - UNDER if bed.track.type.bed == "street" else bed.sec.half


def _beds(rails, rect, more: float = 0.0) -> list:
    rails._ready()
    out = []
    for b in rails._beds:
        r = b.boxes()
        if ((r[:, 0] <= rect[2] + more) & (r[:, 2] >= rect[0] - more) & (r[:, 1] <= rect[3] + more) & (r[:, 3] >= rect[1] - more)).any():
            out.append(b)
    return out


def near_key(rails, rect) -> str:
    import hashlib
    h, beds = hashlib.sha1(), _beds(rails, rect)
    if not beds:
        return ""
    for b in beds:
        for k in b.key():
            h.update(k if isinstance(k, bytes) else repr(k).encode())
    return h.hexdigest()


def at(rails, X, Y) -> list:
    """The tracks (``rail_net.Laid``) whose bed, on the ground, covers one of the places."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    if not X.size:
        return []
    out = []
    for b in _beds(rails, (X.min(), Y.min(), X.max(), Y.max())):
        m, o, past = b.track.line.locate(X, Y, far=half(b) + 1.0)
        on = (np.abs(o) <= half(b)) & (past <= 0.0)
        if on.any() and (not b.gaps or (b.off_gap(m[on]) <= 0.0).any()):
            out.append(b.track)
    return out


def uncover(t, rails, mask, tx: int, ty: int):
    """``mask`` (row = y, column = x) without the faces of the tracks' beds. A paved track covers its ground itself, and beside it the
    ribbon does: nothing is shown again for one."""
    X, Y = t.grid(t.tile_window(tx, ty))
    bed = np.zeros(X.shape, bool)
    for b in _beds(rails, (X.min(), Y.min(), X.max(), Y.max())):
        if b.track.type.bed != "street":
            m, o, past = b.track.line.locate(X, Y, far=half(b) + 1.0)
            on = (np.abs(o) < half(b)) & (past <= 0.0)
            bed |= on & (b.off_gap(np.where(on, m, 0.0)) <= 0.0) if b.gaps else on
    return mask & ~(bed[:-1, :-1] | bed[1:, :-1] | bed[:-1, 1:] | bed[1:, 1:])


def clip(rails, m: dict) -> dict:
    """``m`` cut along both sides of every track's bed on it; the same dictionary when nothing lies on it."""
    co = np.asarray(m["co"], float)
    if not len(co):
        return m
    polys = None
    lo, hi = co.min(0), co.max(0)
    for b in _beds(rails, (lo[0], lo[1], hi[0], hi[1])):
        w = half(b)
        if polys is None:                                  # (faces as lists only once a track is near)
            polys = _Polys(m)
        ms, o, past = b.track.line.locate(polys.co[:, 0], polys.co[:, 1], far=w + 6.0 + WIDE)
        near = np.isfinite(o)
        if not (near & (np.abs(o) < w + 6.0)).any():
            continue
        k = np.where(near, ms, 0.0)
        z = b.level(k)[0]
        dz = np.where(near, z - polys.co[:, 2], np.inf)
        off = near & (past <= 0.0)
        if b.gaps:
            off &= b.off_gap(k) <= 0.0
        polys.cut(o, w, near, off & (dz < OVER) & (dz > -BELOW))
    return m if polys is None or not polys.changed else polys.out(m)


class _Polys:
    """A mesh's faces as polygons, with what each point carries, while it is cut."""

    CARRIED = ("uv", "mark", "wear", "colour")

    def __init__(self, m):
        self.co = np.asarray(m["co"], float)
        self.keys = [k for k in self.CARRIED if k in m]
        self.vals = [np.asarray(m[k], float).reshape(len(self.co), -1) for k in self.keys]
        self.faces = [(list(map(int, f)), int(a)) for fs, ms in (("faces", "mat"), ("tris", "tri_mat")) if fs in m
                      for f, a in zip(m[fs], m[ms])]
        self.edges: list = []                              # (point, point, slot): cut there
        self.new: list = []                                # (point a, point b, share)
        self.made: dict = {}
        self.changed = False

    def cut(self, o, wide: float, near, off) -> None:
        """Takes the part with |o| < wide out of the faces that touch ``off``."""
        n = len(self.co)
        self.new, self.made = [], {}
        out = []
        touched = off & (np.abs(np.where(near, o, 1e9)) < 1e8)
        L, R = np.where(near, o - wide, 1e9), np.where(near, -o - wide, 1e9)
        for f, a in self.faces:
            if not touched[f].any() or not near[f].all():
                out.append((f, a))
                continue
            g = L[f] >= 0
            h = R[f] >= 0
            if g.all() or h.all():                         # wholly to one side of it
                out.append((f, a))
                continue
            self.changed = True
            for G in (L, R):
                p = self._side(f, G)
                if len(p) >= 3:
                    out.append((p, a))
                    cut = [i for i in p if i >= n]
                    if len(cut) == 2:
                        self.edges.append((*cut, a))
        self.faces = out
        if self.new:
            i, j, k = (np.array(c) for c in zip(*self.new))
            k = k.astype(float)[:, None]
            i, j = i.astype(int), j.astype(int)
            self.co = np.vstack([self.co, self.co[i] + k * (self.co[j] - self.co[i])])
            self.vals = [np.vstack([v, v[i] + k * (v[j] - v[i])]) for v in self.vals]
        assert len(self.co) == n + len(self.new)

    def _side(self, f, G) -> list:
        out = []
        for a, b in zip(f, f[1:] + f[:1]):
            if G[a] >= 0:
                out.append(a)
            if (G[a] >= 0) != (G[b] >= 0):
                i, j = (a, b) if a < b else (b, a)         # (two faces share the point on their edge)
                key = (i, j, G[i] >= 0)
                if key not in self.made:
                    self.made[key] = len(self.co) + len(self.new)
                    self.new.append((i, j, float(G[i] / (G[i] - G[j]))))
                out.append(self.made[key])
        return out

    def out(self, m) -> dict:
        n = len(self.co)
        used = np.zeros(n, bool)
        for f, _a in self.faces:
            used[f] = True
        for i, j, a in self.edges:                         # (a later cut may have taken the edge)
            if used[i] and used[j]:
                k = len(self.co)
                self.co = np.vstack([self.co, self.co[[j, i]] - (0.0, 0.0, SKIRT)])
                self.vals = [np.vstack([v, v[[j, i]]]) for v in self.vals]
                self.faces.append(([i, j, k, k + 1], a))
        used = np.zeros(len(self.co), bool)
        for f, _a in self.faces:
            used[f] = True
        to = np.cumsum(used) - 1
        quads, tris = ([], []), ([], [])
        for f, a in self.faces:
            f = [int(to[i]) for i in f]
            if len(f) == 4:
                quads[0].append(f)
                quads[1].append(a)
                continue
            for k in range(1, len(f) - 1):
                tris[0].append((f[0], f[k], f[k + 1]))
                tris[1].append(a)
        new = {**m, "co": self.co[used]}
        for k, v in zip(self.keys, self.vals):
            old = np.asarray(m[k])
            v = v[used] if old.ndim > 1 else v[used][:, 0]
            new[k] = np.round(v).astype(old.dtype) if old.dtype.kind in "iu" else v.astype(old.dtype)
        for (f, a), fs, ms, w in ((quads, "faces", "mat", 4), (tris, "tris", "tri_mat", 3)):
            new[fs] = np.array(f, np.int64).reshape(-1, w)
            new[ms] = np.array(a, np.int64)
        return new
