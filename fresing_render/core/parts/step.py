"""A library part as a STEP file (task 0859a): the same recipe as the mesh, made of exact solids with OpenCascade. No
Blender; needs the bundled OCP. mm. ``write(kind, settings, path, name)`` is all that is needed: it can run in a program of
its own (a long export must not hold up the app: task 0859i)."""
from __future__ import annotations

import math

import numpy as np

from .shapes import FULL, Bend, Copies, Impossible, Plate, R, Turn, circle

GREY, BLACK = (0.45, 0.45, 0.46), (0.03, 0.03, 0.03)


def solid(pieces):
    """One OpenCascade shape of a part's pieces, melted together where they touch or run into each other."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire, BRepBuilderAPI_Transform
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol
    from OCP.collections import Array1_gp_Pnt
    from OCP.GC import GC_MakeArcOfCircle
    from OCP.GeomAPI import GeomAPI_PointsToBSpline
    from OCP.gp import gp_Ax1, gp_Ax2, gp_Circ, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

    from ...demo_model import geom as G

    def edge(s, P):
        if s[0] == "line":
            return BRepBuilderAPI_MakeEdge(P(s[1]), P(s[2]))
        if s[0] == "arc" and abs(s[4] - s[3]) > 2 * math.pi - 1e-6:
            c = P(s[1])
            x, y = gp_Vec(c, P(s[1] + (1, 0))), gp_Vec(c, P(s[1] + (0, 1)))
            return BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(c, gp_Dir(x.Crossed(y)), gp_Dir(x)), s[2]))
        if s[0] == "arc":
            q = [P(s[1] + s[2] * np.array((math.cos(x), math.sin(x)))) for x in (s[3], (s[3] + s[4]) / 2, s[4])]
            return BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(*q).Value())
        a = Array1_gp_Pnt(1, len(s[1]))
        for i, p in enumerate(s[1]):
            a.SetValue(i + 1, P(p))
        return BRepBuilderAPI_MakeEdge(GeomAPI_PointsToBSpline(a).Curve())

    def face(segs, P):
        w = BRepBuilderAPI_MakeWire()
        for s in segs:
            w.Add(edge(s, P).Edge())
        if not w.IsDone():
            raise Impossible("an outline that does not close")
        return BRepBuilderAPI_MakeFace(w.Wire(), True).Face()

    def moved(s, m):
        t = gp_Trsf()
        t.SetValues(*[float(v) for v in np.asarray(m)[:3].ravel()])
        return BRepBuilderAPI_Transform(s, t, True).Shape()

    def turned(segs, n):
        """One n-th of an outline, all round."""
        out = []
        for k in range(n):
            a = 2 * math.pi * k / n
            Q = np.array(((math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))))
            out += [("arc", s[1] @ Q, s[2], s[3] + a, s[4] + a) if s[0] == "arc" else (s[0], *(p @ Q for p in s[1:])) for s in segs]
        return out

    def shapes(p):
        """The solids of one piece."""
        if isinstance(p, Copies):
            base = [s for q in p.pieces for s in shapes(q)]
            return [moved(s, m) for m in p.mats for s in base]
        if isinstance(p, Turn):
            f = face(p.segs, lambda q: gp_Pnt(float(q[0]), 0.0, float(q[1])))
            axis = gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))
            if abs(p.a1 - p.a0) >= FULL:
                return [moved(BRepPrimAPI_MakeRevol(f, axis).Shape(), p.m)]
            return [moved(BRepPrimAPI_MakeRevol(f, axis, math.radians(p.a1 - p.a0)).Shape(), p.m @ R("z", p.a0))]
        if isinstance(p, Bend):
            ring = lambda r: BRepPrimAPI_MakeRevol(face(circle(r), lambda q: gp_Pnt(float(q[0]), float(q[1]), 0.0)),
                                                   gp_Ax1(gp_Pnt(p.R, 0, 0), gp_Dir(0, 1, 0)), math.radians(p.deg)).Shape()
            return [moved(BRepAlgoAPI_Cut(ring(p.r), ring(p.r_in)).Shape() if p.r_in else ring(p.r), p.m)]
        if isinstance(p, Plate):
            up = lambda segs, a, b: BRepPrimAPI_MakePrism(face(segs, lambda q: gp_Pnt(float(q[0]), float(q[1]), a)), gp_Vec(0, 0, b - a)).Shape()
            s = up(turned(p.segs, p.turns) if p.turns > 1 else p.segs, p.z0, p.z1)
            cuts = [up(c, p.z0 - 1, p.z1 + 1) for c in p.cuts()]
            return [moved(G.cut(s, *cuts) if cuts else s, p.m)]
        raise TypeError(f"{type(p).__name__} is no piece of a part")

    every = [s for p in (pieces if isinstance(pieces, (list, tuple)) else [pieces]) for s in shapes(p)]
    return every[0] if len(every) == 1 else G.fuse(*every)


def assembly(kind, s, name=""):
    """The part as ``demo_model/geom.py``'s tree: its sub-assemblies, each body a part of its own, named and coloured."""
    from OCP.TopAbs import TopAbs_ShapeEnum
    from OCP.TopExp import TopExp_Explorer

    from .. import ral
    from ...demo_model import geom as G
    top = G.Asm(name or kind.label)
    for asm, ps in kind.parts(kind.settle(s).s).items():
        to = top
        if asm:
            to = G.Asm(asm)
            top.add(to)
        for n, (look, pieces) in ps.items():
            e, bodies = TopExp_Explorer(solid(pieces), TopAbs_ShapeEnum.TopAbs_SOLID), []
            while e.More():
                bodies.append(e.Current())
                e.Next()
            k = kind.look(look)
            c = ral.parse_colour(k.colour) if k.colour else None
            rgb = c[1] if c else BLACK if "rubber" in k.material else GREY
            for i, b in enumerate(bodies):
                to.add(G.Part(n if len(bodies) == 1 else f"{n} {i + 1}", b, rgb))
    return top


def write(kind, s, path, name="") -> int:
    """The STEP file (AP242, mm). Returns how many bodies it holds."""
    from ...demo_model import geom as G
    top = assembly(kind, s, name)
    G.write_step(top, str(path))
    return G.count_parts(top)
