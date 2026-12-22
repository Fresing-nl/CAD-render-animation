"""Study 0827 (PROTOTYPE): one recipe, two makers. A shape is a list of simple pieces (turned, plate with holes, bend);
each gives (1) triangles with exact normals and CAD faces + axes as the importer writes them, (2) an OpenCascade solid.
Metres. No booleans in the mesh: pieces of one part may overlap inside. The STEP side fuses them."""
import math

import numpy as np

SIDES = 48


class Geo:
    """v, n (points, exact normals), t (triangles), faces = [(first, count, axis or None)], axis = (o, d, r)."""
    __slots__ = ("v", "n", "t", "faces")

    def __init__(self, v, n, t, faces):
        self.v, self.n, self.t, self.faces = v, n, t, faces

    def at(self, m):
        m = np.asarray(m, float)
        R, o = m[:3, :3], m[:3, 3]
        fs = [(a, c, None if x is None else (R @ x[0] + o, R @ x[1], x[2])) for a, c, x in self.faces]
        return Geo(self.v @ R.T + o, self.n @ R.T, self.t, fs)


def join(geos):
    v, n, t, f, nv, nt = [], [], [], [], 0, 0
    for g in geos:
        v.append(g.v); n.append(g.n); t.append(g.t + nv)
        f += [(a + nt, c, x) for a, c, x in g.faces]
        nv += len(g.v); nt += len(g.t)
    return Geo(np.concatenate(v), np.concatenate(n), np.concatenate(t), f)


class _B:
    """Collects faces: each has its own points, so a sharp edge stays sharp and a round one takes exact normals."""
    def __init__(self):
        self.v, self.n, self.t, self.f, self.nv, self.nt = [], [], [], [], 0, 0

    def face(self, v, n, t, axis=None):
        v, n, t = np.asarray(v, float).reshape(-1, 3), np.asarray(n, float).reshape(-1, 3), np.asarray(t, int).reshape(-1, 3)
        # every triangle turned the way its normals say
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        w = np.cross(b - a, c - a)
        keep = (w * w).sum(1) > 1e-22
        t, w = t[keep], w[keep]
        flip = (w * n[t[:, 0]]).sum(1) < 0
        t[flip] = t[flip][:, ::-1]
        self.v.append(v); self.n.append(n); self.t.append(t + self.nv)
        self.f.append((self.nt, len(t), axis))
        self.nv += len(v); self.nt += len(t)

    def geo(self):
        return Geo(np.concatenate(self.v), np.concatenate(self.n), np.concatenate(self.t), self.f)


def _grid(a, b):
    """triangles of an a x b grid of points (row by row)"""
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij")
    p = (i * b + j).ravel()
    return np.concatenate((np.stack((p, p + b, p + b + 1), 1), np.stack((p, p + b + 1, p + 1), 1)))


# ---- 2D outlines: lists of segments ("line", a, b) · ("arc", c, r, a0, a1) · ("curve", points) ------------------------

def line(a, b):
    return ("line", np.asarray(a, float), np.asarray(b, float))


def arc(c, r, a0, a1):
    """degrees; from a0 to a1 either way round"""
    return ("arc", np.asarray(c, float), float(r), math.radians(a0), math.radians(a1))


def poly(*pts):
    """A closed outline of straight pieces. A point may be (x, y, r): that corner is rounded with radius r."""
    n, segs, ends = len(pts), [], []
    for i, p in enumerate(pts):
        q = np.asarray(p[:2], float)
        r = p[2] if len(p) > 2 else 0.0
        if not r:
            ends.append((q, q, None))
            continue
        a, b = np.asarray(pts[i - 1][:2], float) - q, np.asarray(pts[(i + 1) % n][:2], float) - q
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        half = math.acos(max(-1.0, min(1.0, float(a @ b)))) / 2
        d = min(r / math.tan(half), 0.499 * la, 0.499 * lb)
        r = d * math.tan(half)
        c = q + (a + b) / np.linalg.norm(a + b) * r / math.sin(half)
        s, e = q + a * d - c, q + b * d - c
        a0, a1 = math.atan2(s[1], s[0]), math.atan2(e[1], e[0])
        while a1 - a0 > math.pi: a1 -= 2 * math.pi
        while a1 - a0 < -math.pi: a1 += 2 * math.pi
        ends.append((q + a * d, q + b * d, ("arc", c, r, a0, a1)))
    for i in range(n):
        if ends[i][2] is not None:
            segs.append(ends[i][2])
        a, b = ends[i][1], ends[(i + 1) % n][0]
        if np.linalg.norm(b - a) > 1e-9:
            segs.append(("line", a, b))
    return segs


def circle(r, c=(0.0, 0.0)):
    return [arc(c, r, 0, 360)]


def _pts(seg, sides=SIDES):
    """(points, left-hand normals) along a segment"""
    k = seg[0]
    if k == "line":
        d = (seg[2] - seg[1]) / np.linalg.norm(seg[2] - seg[1])
        return np.stack((seg[1], seg[2])), np.tile((-d[1], d[0]), (2, 1))
    if k == "arc":
        _k, c, r, a0, a1 = seg
        n = max(2, int(math.ceil(abs(a1 - a0) / (2 * math.pi) * sides - 1e-6)) + 1)
        a = np.linspace(a0, a1, n)
        u = np.stack((np.cos(a), np.sin(a)), 1)
        return c + r * u, u * (-1.0 if a1 > a0 else 1.0)
    p = np.asarray(seg[1], float)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    return p, np.stack((-d[:, 1], d[:, 0]), 1)


def _loop(segs, sides=SIDES):
    """the outline's points once each"""
    return np.concatenate([_pts(s, sides)[0][:-1] for s in segs])


def _area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())


def _fill(loops):
    """triangles over the first loop less the others (indices into all points in a row)"""
    from mathutils.geometry import tessellate_polygon
    if len(loops) == 1 and len(loops[0]) == 4:
        return np.array(((0, 1, 2), (0, 2, 3)))
    return np.array(tessellate_polygon([[(float(x), float(y), 0.0) for x, y in q] for q in loops]), int)


# ---- the pieces -------------------------------------------------------------------------------------------------------

EYE = np.eye(4)
Z = np.array((0.0, 0.0, 1.0))
O = np.zeros(3)


class Turn:
    """A closed (r, z) outline turned about z, all round or from a0 to a1 degrees."""
    def __init__(self, segs, a0=0.0, a1=360.0, sides=SIDES, m=EYE):
        self.segs, self.a0, self.a1, self.sides, self.m = segs, a0, a1, sides, m

    def geo(self):
        b, loop = _B(), _loop(self.segs, 32)
        ccw = 1.0 if _area(loop) > 0 else -1.0
        full = abs(self.a1 - self.a0) >= 359.999
        k = max(2, int(math.ceil(abs(self.a1 - self.a0) / 360 * self.sides - 1e-6)) + 1)
        a = np.radians(np.linspace(self.a0, self.a1, k))
        cs, sn = np.cos(a), np.sin(a)
        for s in self.segs:
            p, q = _pts(s, 32)
            if (np.abs(p[:, 0]) < 1e-9).all():
                continue
            q = -q * ccw                                          # out of the material
            v = np.stack((p[:, 0, None] * cs, p[:, 0, None] * sn, np.repeat(p[:, 1, None], k, 1)), 2)
            n = np.stack((q[:, 0, None] * cs, q[:, 0, None] * sn, np.repeat(q[:, 1, None], k, 1)), 2)
            level = s[0] == "line" and abs(p[0, 1] - p[1, 1]) < 1e-9
            b.face(v, n, _grid(len(p), k), None if level else (O, Z, float(p[:, 0].max())))
        if not full:
            t = _fill([loop])
            for ang, sg in ((a[0], -1.0), (a[-1], 1.0)):
                v = np.stack((loop[:, 0] * math.cos(ang), loop[:, 0] * math.sin(ang), loop[:, 1]), 1)
                b.face(v, np.tile((-math.sin(ang) * sg, math.cos(ang) * sg, 0.0), (len(v), 1)), t)
        return b.geo().at(self.m)


class Plate:
    """An (x, y) outline with round holes [(x, y, r)] from z0 to z1."""
    def __init__(self, segs, z0, z1, holes=(), sides=SIDES, m=EYE, inner=()):
        self.segs, self.z0, self.z1, self.holes, self.sides, self.m = segs, min(z0, z1), max(z0, z1), holes, sides, m
        self.inner = list(inner)                                  # further cut-outs as outlines (a bore with a keyway)

    def _all(self):
        return [(self.segs, 1.0, self.sides)] + [(circle(r, (x, y)), -1.0, 20 if r < 0.02 else self.sides)
                                                 for x, y, r in self.holes] + [(s, -1.0, self.sides) for s in self.inner]

    def geo(self):
        b, loops = _B(), []
        for segs, sg, sides in self._all():
            loop = _loop(segs, sides)
            out = sg if _area(loop) > 0 else -sg
            loops.append(loop)
            for s in segs:
                p, q = _pts(s, sides)
                q = -q * out
                v = np.concatenate([np.column_stack((p, np.full(len(p), z))) for z in (self.z0, self.z1)])
                n = np.tile(np.column_stack((q, np.zeros(len(q)))), (2, 1))
                ax = (np.array((*s[1], 0.0)), Z, s[2]) if s[0] == "arc" else None
                b.face(v, n, _grid(2, len(p)), ax)
        t = _fill(loops)
        flat = np.concatenate(loops)
        for z, up in ((self.z0, -1.0), (self.z1, 1.0)):
            b.face(np.column_stack((flat, np.full(len(flat), z))), np.tile((0.0, 0.0, up), (len(flat), 1)), t.copy())
        return b.geo().at(self.m)


class Bend:
    """A round tube bent: starts at the origin along +z, turns towards +x with radius R through ``deg``."""
    def __init__(self, r, R, deg, r_in=0.0, sides=SIDES, m=EYE):
        self.r, self.R, self.deg, self.r_in, self.sides, self.m = r, R, deg, r_in, sides, m

    def geo(self):
        b = _B()
        k = max(3, int(math.ceil(self.deg / 7.5)) + 1)
        a = np.radians(np.linspace(0, self.deg, k))
        c = np.linspace(0, 2 * math.pi, self.sides + 1)
        ca, sa, cc, sc = np.cos(a)[:, None], np.sin(a)[:, None], np.cos(c)[None], np.sin(c)[None]
        n = np.stack((-ca * cc, np.repeat(sc, k, 0), sa * cc), 2)       # cc = 1: away from the bend's centre
        mid = np.stack((self.R * (1 - ca), 0 * ca, self.R * sa), 2)
        t = _grid(k, self.sides + 1)
        for r, sg in ((self.r, 1.0), (self.r_in, -1.0)):
            if r > 0:
                b.face(mid + r * n, sg * n, t)
        return b.geo().at(self.m)


class Copies:
    """The same pieces at several places."""
    def __init__(self, pieces, mats):
        self.pieces, self.mats = pieces, [np.asarray(m, float) for m in mats]

    def geo(self):
        g = join([p.geo() for p in self.pieces])
        return join([g.at(m) for m in self.mats])


def T(x=0.0, y=0.0, z=0.0):
    m = np.eye(4); m[:3, 3] = (x, y, z)
    return m


def R(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    m = np.eye(4); m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return m


def ring(n, r, z=0.0, start=0.0):
    """n places on a circle"""
    return [R("z", start + 360.0 * k / n) @ T(r, 0, z) for k in range(n)]


def along(a, d, side=None):
    """A frame at ``a`` whose z goes along ``d`` (x near ``side``)."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    s = np.asarray(side if side is not None else ((1.0, 0, 0) if abs(d[0]) < 0.9 else (0, 1.0, 0)), float)
    s = s - d * float(s @ d); s /= np.linalg.norm(s)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = s, np.cross(d, s), d, a
    return m


def bar(pts, r, bend=0.0, sides=16):
    """A round bar through the points, corners bent with radius ``bend``."""
    pts = [np.asarray(p, float) for p in pts]
    out, start = [], pts[0]
    for i in range(1, len(pts)):
        d = pts[i] - pts[i - 1]; u = d / np.linalg.norm(d)
        end = pts[i]
        turn = None
        if i < len(pts) - 1:
            w = pts[i + 1] - pts[i]; lw = np.linalg.norm(w); w /= lw
            ang = math.acos(max(-1.0, min(1.0, float(u @ w))))
            if ang > 1e-4:
                cut = min(max(bend, 1.02 * r) * math.tan(ang / 2), 0.49 * lw, 0.49 * np.linalg.norm(d))
                Rb = cut / math.tan(ang / 2)
                end = pts[i] - u * cut
                turn = Bend(r, Rb, math.degrees(ang), sides=sides, m=along(end, u, w))
        ln = float((end - start) @ u)
        if ln > 1e-6:
            out.append(Turn(poly((0, 0), (r, 0), (r, ln), (0, ln)), sides=sides, m=along(start, u)))
        if turn is not None:
            out.append(turn)
            end = pts[i] + w * cut
        start = end
    return out


# ---- the mesh of one part ---------------------------------------------------------------------------------------------

def mesh_of(pieces):
    """(v, n, t, face starts, axes, axis faces, axis radii) as ``blender/build.py`` puts them on a mesh"""
    g = join([p.geo() for p in pieces])
    starts, axes, triples, radii, seen = [], [], [], [], {}
    for a, c, x in g.faces:
        starts.append(a)
        if x is None or not c:
            continue
        o, d, r = x
        d = d if tuple(np.round(d, 6)) > (0, 0, 0) else -d
        o = o - d * float(o @ d)
        key = tuple(np.round(np.concatenate((o, d)), 6) + 0.0)
        i = seen.setdefault(key, len(axes))
        if i == len(axes):
            axes.append([*o, *d, r])
        axes[i][6] = max(axes[i][6], r)
        triples += [a, c, i]; radii.append(r)
    return g.v, g.n, g.t, starts + [len(g.t)], [float(v) for a in axes for v in a], triples, radii


# ---- the solid of one part (STEP out) ---------------------------------------------------------------------------------

def solid_of(pieces):
    """One OpenCascade shape (mm). Only when STEP is asked for: needs OCP."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire,
                                    BRepBuilderAPI_Transform)
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol
    from OCP.GC import GC_MakeArcOfCircle
    from OCP.GeomAPI import GeomAPI_PointsToBSpline
    from OCP.gp import gp_Ax1, gp_Ax2, gp_Circ, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
    from OCP.collections import Array1_gp_Pnt as TColgp_Array1OfPnt
    from fresing_render.demo_model import geom as G
    K = 1000.0

    def wire(segs, P):
        w = BRepBuilderAPI_MakeWire()
        for s in segs:
            if s[0] == "line":
                e = BRepBuilderAPI_MakeEdge(P(s[1]), P(s[2]))
            elif s[0] == "arc" and abs(s[4] - s[3]) > 6.28318:
                c = P(s[1])
                a, b = P(s[1] + (1, 0)), P(s[1] + (0, 1))
                e = BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(c, gp_Dir(gp_Vec(c, a).Crossed(gp_Vec(c, b))),
                                                           gp_Dir(gp_Vec(c, a))), s[2] * K))
            elif s[0] == "arc":
                q = [P(s[1] + s[2] * np.array((math.cos(x), math.sin(x)))) for x in (s[3], (s[3] + s[4]) / 2, s[4])]
                e = BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(*q).Value())
            else:
                arr = TColgp_Array1OfPnt(1, len(s[1]))
                for i, p in enumerate(s[1]):
                    arr.SetValue(i + 1, P(p))
                e = BRepBuilderAPI_MakeEdge(GeomAPI_PointsToBSpline(arr).Curve())
            w.Add(e.Edge())
        return w.Wire()

    def face(segs, P):
        return BRepBuilderAPI_MakeFace(wire(segs, P), True).Face()

    def one(p):
        if isinstance(p, Copies):
            base = [one(q) for q in p.pieces]
            return G.compound(*[mv(s, m) for m in p.mats for s in base])
        if isinstance(p, Turn):
            f = face(p.segs, lambda q: gp_Pnt(q[0] * K, 0.0, q[1] * K))
            ax = gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))
            full = abs(p.a1 - p.a0) >= 359.999
            s = BRepPrimAPI_MakeRevol(f, ax).Shape() if full else BRepPrimAPI_MakeRevol(f, ax, math.radians(p.a1 - p.a0)).Shape()
            return mv(s, p.m @ R("z", p.a0))
        if isinstance(p, Bend):
            c = lambda r: BRepPrimAPI_MakeRevol(face(circle(r), lambda q: gp_Pnt(q[0] * K, q[1] * K, 0)),
                                                gp_Ax1(gp_Pnt(p.R * K, 0, 0), gp_Dir(0, 1, 0)), math.radians(p.deg)).Shape()
            s = c(p.r) if not p.r_in else BRepAlgoAPI_Cut(c(p.r), c(p.r_in)).Shape()
            return mv(s, p.m)
        up = lambda segs, a, b: BRepPrimAPI_MakePrism(face(segs, lambda q: gp_Pnt(q[0] * K, q[1] * K, a * K)),
                                                      gp_Vec(0, 0, (b - a) * K)).Shape()
        s = up(p.segs, p.z0, p.z1)
        cuts = [circle(r, (x, y)) for x, y, r in p.holes] + p.inner
        if cuts:
            s = G.cut(s, *[up(c, p.z0 - 1e-3, p.z1 + 1e-3) for c in cuts])
        return mv(s, p.m)

    def mv(s, m):
        t = gp_Trsf()
        t.SetValues(*[float(v) for v in np.column_stack((m[:3, :3], m[:3, 3] * K)).ravel()])
        return BRepBuilderAPI_Transform(s, t, True).Shape()

    return G.compound(*[one(p) for p in pieces])
