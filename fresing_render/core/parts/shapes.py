"""The shapes a part of the parts library is made of (task 0859a, study 0827). No Blender. **Millimetres and degrees.**

A part is a list of simple **pieces**. One recipe, two makers: ``mesh_of(pieces)`` = triangles with exact normals and the
CAD faces and axes the importer writes too (so joints, dimensions, cable paths and stickers see round faces and holes),
``step.solid(pieces)`` = an OpenCascade solid for a STEP file.

The pieces (each takes ``m=`` a 4 x 4 frame that puts it somewhere else, ``sides=`` its facets round – leave it out and
the size decides):

- ``Turn(outline, a0, a1)``: a closed (r, z) outline turned about z, all round or from a0 to a1 degrees.
- ``Plate(outline, z0, z1, holes, inner, turns)``: an (x, y) outline from z0 to z1. ``holes`` = round ones [(x, y, r)],
  ``inner`` = other cut-outs as outlines, ``turns=n`` = the outline is ONE n-th, repeated n times round z (a gear's tooth).
- ``Bend(r, R, deg, r_in)``: a round tube bent – starts at the origin along +z, turns towards +x with radius R.
- ``bar(points, r, bend)``: a round bar through points, its corners bent (a list of pieces).
- ``Copies(pieces, frames)``: the same pieces at several places; ``ring(n, r)`` gives frames on a circle.

Outlines: ``poly((x, y), (x, y, corner radius), …)``, ``circle(r, centre)``, or a list of ``line(a, b)``, ``arc(centre, r,
a0, a1)``, ``curve(points)`` joined end to end.

**Two pieces of one part may run into each other** (a web into its rim: the STEP side melts them together), but never let
two of them show a face in the same plane at the same place: that flickers in a render.
"""
from __future__ import annotations

import copy
import math

import numpy as np

EYE = np.eye(4)
Z = np.array((0.0, 0.0, 1.0))
O = np.zeros(3)
FULL = 359.999


class Impossible(ValueError):
    """These sizes give no shape (a hole outside its plate …). ``Kind.fix`` keeps settings away from it."""


def sides_for(r: float) -> int:
    """Facets round for a radius: as many as its size deserves, always a multiple of four."""
    return 16 if r < 4 else 24 if r < 15 else 48 if r < 80 else 72 if r < 400 else 96


# ---- the mesh being made ----------------------------------------------------------------------------------------------

class Geo:
    """Points ``v``, exact normals ``n``, triangles ``t``; per CAD face: first triangle, count, and its axis (origin,
    direction, radius – radius 0 = a face without an axis)."""
    __slots__ = ("v", "n", "t", "first", "count", "ao", "ad", "ar")

    def __init__(self, v, n, t, first, count, ao, ad, ar):
        self.v, self.n, self.t, self.first, self.count = v, n, t, first, count
        self.ao, self.ad, self.ar = ao, ad, ar

    def copies(self, mats) -> "Geo":
        """This at every one of ``mats`` (4 x 4), as one."""
        M = np.asarray(mats, float).reshape(-1, 4, 4)
        k, nv, nt, nf = len(M), len(self.v), len(self.t), len(self.first)
        R, o = M[:, :3, :3], M[:, :3, 3]
        turn = lambda a: np.einsum("kij,pj->kpi", R, a)
        step = np.arange(k)[:, None]
        return Geo((turn(self.v) + o[:, None]).reshape(-1, 3), turn(self.n).reshape(-1, 3),
                   (self.t[None] + (step * nv)[:, :, None]).reshape(-1, 3),
                   (self.first[None] + step * nt).ravel(), np.tile(self.count, k),
                   (turn(self.ao) + o[:, None]).reshape(-1, 3), turn(self.ad).reshape(-1, 3), np.tile(self.ar, k))


def join(geos) -> Geo:
    nv = np.cumsum([0] + [len(g.v) for g in geos])
    nt = np.cumsum([0] + [len(g.t) for g in geos])
    cat = lambda k: np.concatenate([getattr(g, k) for g in geos])
    return Geo(cat("v"), cat("n"), np.concatenate([g.t + a for g, a in zip(geos, nv)]),
               np.concatenate([g.first + a for g, a in zip(geos, nt)]), cat("count"), cat("ao"), cat("ad"), cat("ar"))


class _Faces:
    """Collects CAD faces: each has its own points, so a sharp edge stays sharp and a round one takes exact normals."""

    def __init__(self):
        self.v, self.n, self.t, self.first, self.count, self.ax, self.nv, self.nt = [], [], [], [], [], [], 0, 0

    def add(self, v, n, t, axis=None):
        v, n = np.asarray(v, float).reshape(-1, 3), np.asarray(n, float).reshape(-1, 3)
        t = np.array(t, int).reshape(-1, 3)
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        w = np.cross(b - a, c - a)
        longest = np.maximum(((b - a) ** 2).sum(1), ((c - a) ** 2).sum(1))
        keep = (w * w).sum(1) > 1e-24 * longest * longest + 1e-30
        t, w = t[keep], w[keep]
        flip = (w * (n[t[:, 0]] + n[t[:, 1]] + n[t[:, 2]])).sum(1) < 0      # every triangle the way its normals say
        t[flip] = t[flip][:, ::-1]
        if not len(t):
            return
        self.v.append(v); self.n.append(n); self.t.append(t + self.nv)
        self.first.append(self.nt); self.count.append(len(t)); self.ax.append(axis or (O, Z, 0.0))
        self.nv += len(v); self.nt += len(t)

    def geo(self) -> Geo:
        if not self.v:
            raise Impossible("a piece without any size")
        return Geo(np.concatenate(self.v), np.concatenate(self.n), np.concatenate(self.t), np.array(self.first),
                   np.array(self.count), np.array([a[0] for a in self.ax], float),
                   np.array([a[1] for a in self.ax], float), np.array([a[2] for a in self.ax], float))


def _grid(a: int, b: int):
    """The triangles of an a x b grid of points (row by row)."""
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij")
    p = (i * b + j).ravel()
    return np.concatenate((np.stack((p, p + b, p + b + 1), 1), np.stack((p, p + b + 1, p + 1), 1)))


# ---- outlines ---------------------------------------------------------------------------------------------------------

def line(a, b):
    return ("line", np.asarray(a, float), np.asarray(b, float))


def arc(c, r, a0, a1):
    """Degrees; from a0 to a1, either way round."""
    return ("arc", np.asarray(c, float), float(r), math.radians(a0), math.radians(a1))


def curve(points):
    """A smooth curve through points (at least three)."""
    return ("curve", np.asarray(points, float))


def circle(r, c=(0.0, 0.0)):
    return [arc(c, r, 0, 360)]


def poly(*pts):
    """A closed outline of straight pieces. A point may be (x, y, r): that corner is rounded with radius r (as far as
    the sides beside it leave room)."""
    n, segs, ends = len(pts), [], []
    for i, p in enumerate(pts):
        q = np.asarray(p[:2], float)
        r = p[2] if len(p) > 2 else 0.0
        a, b = np.asarray(pts[i - 1][:2], float) - q, np.asarray(pts[(i + 1) % n][:2], float) - q
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if r <= 0 or la < 1e-9 or lb < 1e-9:
            ends.append((q, q, None))
            continue
        a, b = a / la, b / lb
        half = math.acos(max(-1.0, min(1.0, float(a @ b)))) / 2
        if half > math.pi / 2 - 1e-6 or half < 1e-6:                     # straight on, or straight back: no corner
            ends.append((q, q, None))
            continue
        d = min(r / math.tan(half), 0.499 * la, 0.499 * lb)
        r = d * math.tan(half)
        c = q + (a + b) / np.linalg.norm(a + b) * r / math.sin(half)
        s, e = q + a * d - c, q + b * d - c
        a0, a1 = math.atan2(s[1], s[0]), math.atan2(e[1], e[0])
        while a1 - a0 > math.pi:
            a1 -= 2 * math.pi
        while a1 - a0 < -math.pi:
            a1 += 2 * math.pi
        ends.append((q + a * d, q + b * d, ("arc", c, r, a0, a1)))
    for i in range(n):
        if ends[i][2] is not None:
            segs.append(ends[i][2])
        a, b = ends[i][1], ends[(i + 1) % n][0]
        if np.linalg.norm(b - a) > 1e-7:
            segs.append(("line", a, b))
    return segs


def hexagon(across_flats):
    c = across_flats / math.sqrt(3)
    return poly(*[(c * math.cos(math.radians(60 * k)), c * math.sin(math.radians(60 * k))) for k in range(6)])


def _pts(seg, sides=None):
    """(points, left-hand normals) along one segment."""
    if seg[0] == "line":
        d = (seg[2] - seg[1]) / np.linalg.norm(seg[2] - seg[1])
        return np.stack((seg[1], seg[2])), np.tile((-d[1], d[0]), (2, 1))
    if seg[0] == "arc":
        _k, c, r, a0, a1 = seg
        n = max(2, int(math.ceil(abs(a1 - a0) / (2 * math.pi) * (sides or sides_for(r)) - 1e-6)) + 1)
        a = np.linspace(a0, a1, n)
        u = np.stack((np.cos(a), np.sin(a)), 1)
        return c + r * u, u * (-1.0 if a1 > a0 else 1.0)
    p = seg[1]
    d = np.gradient(p, axis=0, edge_order=2 if len(p) > 2 else 1)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    return p, np.stack((-d[:, 1], d[:, 0]), 1)


def outline_points(segs, sides=None):
    """The points of a closed outline, once each."""
    return np.concatenate([_pts(s, sides)[0][:-1] for s in segs])


def area(p) -> float:
    """Of a closed outline's points; negative = clockwise."""
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())


def _fill(loops):
    """Triangles over the first loop less the others, as indices into all their points in a row."""
    if len(loops) == 1 and len(loops[0]) == 4:
        q = loops[0]
        e = np.roll(q, -1, 0) - q
        w = np.roll(e, -1, 0)
        c = e[:, 0] * w[:, 1] - e[:, 1] * w[:, 0]
        if (c > 0).all() or (c < 0).all():
            return np.array(((0, 1, 2), (0, 2, 3)))
    from manifold3d import triangulate
    index, turned, k = [], [], 0
    for i, q in enumerate(loops):
        ids = np.arange(k, k + len(q))
        k += len(q)
        if (area(q) > 0) != (i == 0):                                    # outside anticlockwise, holes clockwise
            q, ids = q[::-1], ids[::-1]
        turned.append(np.ascontiguousarray(q)); index.append(ids)
    return np.concatenate(index)[np.asarray(triangulate(turned), int)]


# ---- the pieces -------------------------------------------------------------------------------------------------------

class Turn:
    """A closed (r, z) outline turned about z, all round or from ``a0`` to ``a1`` degrees."""

    def __init__(self, segs, a0=0.0, a1=360.0, sides=None, m=EYE):
        self.segs, self.a0, self.a1, self.sides, self.m = segs, a0, a1, sides, np.asarray(m, float)

    def geo(self) -> Geo:
        b, loop = _Faces(), outline_points(self.segs)
        if loop[:, 0].min() < -1e-6:
            raise Impossible("a turned outline crosses its own axis")
        ccw = 1.0 if area(loop) > 0 else -1.0
        sides = self.sides or sides_for(float(loop[:, 0].max()))
        k = max(2, int(math.ceil(abs(self.a1 - self.a0) / 360 * sides - 1e-6)) + 1)
        a = np.radians(np.linspace(self.a0, self.a1, k))
        cs, sn = np.cos(a), np.sin(a)
        for s in self.segs:
            p, q = _pts(s)
            if (np.abs(p[:, 0]) < 1e-7).all():
                continue
            q = -q * ccw                                                 # out of the material
            v = np.stack((p[:, 0, None] * cs, p[:, 0, None] * sn, np.repeat(p[:, 1, None], k, 1)), 2)
            n = np.stack((q[:, 0, None] * cs, q[:, 0, None] * sn, np.repeat(q[:, 1, None], k, 1)), 2)
            level = s[0] == "line" and abs(p[0, 1] - p[1, 1]) < 1e-7
            b.add(v, n, _grid(len(p), k), None if level else (O, Z, float(p[:, 0].max())))
        if abs(self.a1 - self.a0) < FULL:
            t = _fill([loop])
            for ang, sg in ((a[0], -1.0), (a[-1], 1.0)):
                v = np.stack((loop[:, 0] * math.cos(ang), loop[:, 0] * math.sin(ang), loop[:, 1]), 1)
                b.add(v, np.tile((-math.sin(ang) * sg, math.cos(ang) * sg, 0.0), (len(v), 1)), t)
        return b.geo().copies([self.m])


class Plate:
    """An (x, y) outline from ``z0`` to ``z1``, with round ``holes`` [(x, y, r)] and other cut-outs ``inner`` (outlines).
    ``turns=n``: ``segs`` is one n-th of the outline (anticlockwise, its end = its start turned by 360 / n), repeated."""

    def __init__(self, segs, z0, z1, holes=(), inner=(), turns=1, sides=None, m=EYE):
        self.segs, self.z0, self.z1 = segs, min(z0, z1), max(z0, z1)
        self.holes, self.inner, self.turns, self.sides, self.m = list(holes), list(inner), turns, sides, np.asarray(m, float)

    def cuts(self):
        """Every cut-out as an outline."""
        return [circle(r, (x, y)) for x, y, r in self.holes] + self.inner

    def _walls(self, b, segs, sign, sides=None):
        for s in segs:
            p, q = _pts(s, sides)
            v = np.concatenate([np.column_stack((p, np.full(len(p), z))) for z in (self.z0, self.z1)])
            n = np.tile(np.column_stack((q * sign, np.zeros(len(q)))), (2, 1))
            b.add(v, n, _grid(2, len(p)), (np.array((*s[1], 0.0)), Z, s[2]) if s[0] == "arc" else None)

    def _caps(self, b, flat, t):
        for z, up in ((self.z0, -1.0), (self.z1, 1.0)):
            b.add(np.column_stack((flat, np.full(len(flat), z))), np.tile((0.0, 0.0, up), (len(flat), 1)), t)

    def geo(self) -> Geo:
        if self.z1 - self.z0 < 1e-7:
            raise Impossible("a plate without any thickness")
        b, loops, tooth = _Faces(), [], None
        if self.turns > 1:
            tooth, first = self._one_turn()
            loops.append(first)
        else:
            loop = outline_points(self.segs, self.sides)
            loops.append(loop)
            self._walls(b, self.segs, -1.0 if area(loop) > 0 else 1.0, self.sides)
        for segs in self.cuts():
            loop = outline_points(segs)
            loops.append(loop)
            self._walls(b, segs, 1.0 if area(loop) > 0 else -1.0)
        self._caps(b, np.concatenate(loops), _fill(loops))
        g = b.geo()
        return (g if tooth is None else join([tooth, g])).copies([self.m])

    def _one_turn(self):
        """(one n-th copied n times, the circle inside it that the rest of the plate fills)"""
        n = self.turns
        part = np.concatenate([_pts(s, self.sides)[0][:-1] for s in self.segs] + [_pts(self.segs[-1], self.sides)[0][-1:]])
        inside = max([0.0] + [float(np.linalg.norm(outline_points(c), axis=1).max()) for c in self.cuts()])
        low = float(np.linalg.norm(part, axis=1).min())
        if inside >= 0.999 * low:
            raise Impossible("the hole is bigger than the part")
        rc = 0.5 * (inside + low) if inside > 0.5 * low else 0.75 * low
        k = max(2, int(math.ceil(sides_for(rc) / n)))
        while rc * math.cos(math.pi / (n * k)) < 0.5 * (rc + inside) and k < 64:       # its flats clear of the hole
            k += 1
        start = math.atan2(part[0, 1], part[0, 0])
        a = start + np.arange(n * k) * 2 * math.pi / (n * k)
        ring_ = rc * np.stack((np.cos(a), np.sin(a)), 1)
        b = _Faces()
        self._walls(b, self.segs, -1.0, self.sides)
        flat = np.concatenate((part, ring_[k:0:-1] if n * k > k else ring_[::-1], ring_[:1]))
        self._caps(b, flat, _fill([flat]))
        return b.geo().copies([R("z", 360.0 * i / n) for i in range(n)]), ring_


class Bend:
    """A round tube bent: starts at the origin along +z, turns towards +x with radius ``R`` through ``deg``."""

    def __init__(self, r, R, deg, r_in=0.0, sides=None, m=EYE):
        self.r, self.R, self.deg, self.r_in, self.sides, self.m = r, R, deg, r_in, sides, np.asarray(m, float)

    def geo(self) -> Geo:
        if self.deg < 1e-3 or self.r <= self.r_in or self.R <= self.r:
            raise Impossible("a bend tighter than its own tube")
        b, sides = _Faces(), self.sides or sides_for(self.r)
        k = max(3, int(math.ceil(self.deg / 7.5)) + 1)
        a = np.radians(np.linspace(0, self.deg, k))
        c = np.linspace(0, 2 * math.pi, sides + 1)
        ca, sa, cc, sc = np.cos(a)[:, None], np.sin(a)[:, None], np.cos(c)[None], np.sin(c)[None]
        n = np.stack((-ca * cc, np.repeat(sc, k, 0), sa * cc), 2)        # cc = 1: away from the bend's centre
        mid = np.stack((self.R * (1 - ca), 0 * ca, self.R * sa), 2)
        t = _grid(k, sides + 1)
        for r, sg in ((self.r, 1.0), (self.r_in, -1.0)):
            if r > 0:
                b.add(mid + r * n, sg * n, t)
        for i, sg in ((0, -1.0), (k - 1, 1.0)):                          # its two ends
            d = np.array((math.sin(a[i]), 0.0, math.cos(a[i]))) * sg
            rim = mid[i] + self.r * n[i]
            if self.r_in > 0:
                b.add(np.concatenate((rim, mid[i] + self.r_in * n[i])), np.tile(d, (2 * sides + 2, 1)), _grid(2, sides + 1))
            else:
                j = np.arange(sides)
                b.add(np.concatenate((rim, mid[i][:1])), np.tile(d, (sides + 2, 1)),
                      np.stack((j, j + 1, np.full(sides, sides + 1)), 1))
        return b.geo().copies([self.m])


class Copies:
    """The same pieces at several places (frames that move and turn, never mirror or scale)."""

    def __init__(self, pieces, mats):
        self.pieces, self.mats = list(pieces), [np.asarray(m, float) for m in mats]

    def geo(self) -> Geo:
        if not self.pieces or not self.mats:
            raise Impossible("copies of nothing")
        return join([p.geo() for p in self.pieces]).copies(self.mats)


# ---- frames -----------------------------------------------------------------------------------------------------------

def T(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def R(axis, deg):
    """A turn about "x", "y" or "z"."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    m = np.eye(4)
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return m


def ring(n, r, z=0.0, start=0.0):
    """``n`` frames on a circle about z, the first at ``start`` degrees."""
    return [R("z", start + 360.0 * k / n) @ T(r, 0, z) for k in range(int(n))]


def along(a, d, side=None):
    """A frame at ``a`` whose z goes along ``d`` (its x as near ``side`` as can be)."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    s = np.asarray(side if side is not None else ((1.0, 0, 0) if abs(d[0]) < 0.9 else (0, 1.0, 0)), float)
    s = s - d * float(s @ d)
    if np.linalg.norm(s) < 1e-9:
        return along(a, d)
    s /= np.linalg.norm(s)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = s, np.cross(d, s), d, a
    return m


def bar(pts, r, bend=0.0, sides=None):
    """A round bar through the points, its corners bent with radius ``bend`` (its middle line). A list of pieces."""
    pts = [np.asarray(p, float) for p in pts]
    out, start = [], pts[0]
    for i in range(1, len(pts)):
        d = pts[i] - pts[i - 1]
        ln = float(np.linalg.norm(d))
        if ln < 1e-6:
            continue
        u, end, turn = d / ln, pts[i], None
        if i < len(pts) - 1:
            w = pts[i + 1] - pts[i]
            lw = float(np.linalg.norm(w))
            ang = math.acos(max(-1.0, min(1.0, float(u @ w) / lw))) if lw > 1e-6 else 0.0
            if ang > 1e-4:
                w = w / lw
                cut = min(max(bend, 1.05 * r) * math.tan(ang / 2), 0.49 * lw, 0.49 * ln)
                Rb = cut / math.tan(ang / 2)
                if Rb > r:
                    end = pts[i] - u * cut
                    turn = Bend(r, Rb, math.degrees(ang), sides=sides, m=along(end, u, w))
        run = float((end - start) @ u)
        if run > 1e-6:
            out.append(Turn(poly((0, 0), (r, 0), (r, run), (0, run)), sides=sides, m=along(start, u)))
        start = end
        if turn is not None:
            out.append(turn)
            start = pts[i] + w * cut
    return out


# ---- the mesh of one part ---------------------------------------------------------------------------------------------

class Mesh:
    """What ``blender/parts.py`` writes: points (mm), normals, triangles, and the importer's face data in mm – ``starts``
    (each CAD face's first triangle, and the end), ``axes`` (origin, direction, largest radius), ``triples`` (first
    triangle, count, axis), ``radii`` (each triple's own radius)."""
    __slots__ = ("v", "n", "t", "starts", "axes", "triples", "radii")

    def __init__(self, v, n, t, starts, axes, triples, radii):
        self.v, self.n, self.t, self.starts, self.axes, self.triples, self.radii = v, n, t, starts, axes, triples, radii


def _cells(v, size):
    """Numbers to compare within ``size``: cells whose borders lie where no drawn size does."""
    return np.floor(np.asarray(v) / size + 0.3183099).astype(np.int64)


def mesh_of(pieces) -> Mesh:
    if not isinstance(pieces, (list, tuple)):
        pieces = [pieces]
    g = join([p.geo() for p in pieces])
    has = g.ar > 0
    o, d, r = g.ao[has], g.ad[has], g.ar[has]
    lead = np.where(np.abs(d[:, 0]) > 1e-6, d[:, 0], np.where(np.abs(d[:, 1]) > 1e-6, d[:, 1], d[:, 2]))
    d = d * np.where(lead < 0, -1.0, 1.0)[:, None]                       # one line, one direction
    o = o - d * (o * d).sum(1)[:, None]                                  # … and one point: the nearest to the origin
    key = np.concatenate((_cells(o, 1e-3), _cells(d, 1e-6)), 1)
    if len(key):
        _u, at, which = np.unique(key, axis=0, return_index=True, return_inverse=True)
        which = which.ravel()
        big = np.zeros(len(at))
        np.maximum.at(big, which, r)
        axes = np.concatenate((o[at], d[at], big[:, None]), 1)
        triples = np.stack((g.first[has], g.count[has], which), 1)
    else:
        axes, triples = np.zeros((0, 7)), np.zeros((0, 3), int)
    return Mesh(g.v, g.n, g.t, np.append(g.first, len(g.t)), axes, triples, r)


def volume(m: Mesh) -> float:
    """mm3, of the pieces one by one (where two run into each other it counts twice)."""
    a, b, c = m.v[m.t[:, 0]], m.v[m.t[:, 1]], m.v[m.t[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)


def flat(pieces) -> list:
    """The pieces with every ``Copies`` opened up: a list of ``Turn``, ``Plate`` and ``Bend``, each in its own place."""
    out = []
    for p in pieces if isinstance(pieces, (list, tuple)) else [pieces]:
        if isinstance(p, Copies):
            out += [_moved(q, m) for m in p.mats for q in flat(p.pieces)]
        else:
            out.append(p)
    return out


def _moved(p, m):
    q = copy.copy(p)
    q.m = np.asarray(m, float) @ p.m
    return q


def welded(m: Mesh) -> tuple:
    """(points, triangles) with the points of neighbouring faces made one."""
    _u, at, i = np.unique(_cells(m.v, 1e-3), axis=0, return_index=True, return_inverse=True)
    t = i.ravel()[m.t]
    return m.v[at], t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]


def crossed(p) -> bool:
    """Whether a closed outline runs through itself."""
    a = np.asarray(p, float)
    a = a[np.linalg.norm(np.roll(a, -1, 0) - a, axis=1) > 1e-7]
    b, n = np.roll(a, -1, 0), len(a)
    side = lambda p, q, r: ((q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0]))
    A, B = a[:, None], b[:, None]
    s1, s2 = side(A, B, a[None]), side(A, B, b[None])
    apart = np.abs(np.arange(n)[:, None] - np.arange(n)[None])
    far = (apart > 1) & (apart < n - 1)
    hit = (s1 * s2 < 0) & far
    return bool((hit & hit.T).any())


def open_edges(m: Mesh) -> int:
    """How many edges are not shared by exactly two triangles that run them opposite ways (0 = closed all round)."""
    _u, i = np.unique(_cells(m.v, 1e-3), axis=0, return_inverse=True)
    t = i.ravel()[m.t]
    n = int(t.max()) + 1
    e = np.concatenate((t[:, (0, 1)], t[:, (1, 2)], t[:, (2, 0)]))
    e = e[e[:, 0] != e[:, 1]]
    w = np.where(e[:, 0] < e[:, 1], 1, -1)
    k = np.minimum(e[:, 0], e[:, 1]) * n + np.maximum(e[:, 0], e[:, 1])
    _k, j = np.unique(k, return_inverse=True)
    return int((np.bincount(j.ravel(), w) != 0).sum())
