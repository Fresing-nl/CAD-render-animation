"""Container carrier (task 0883h; 10 to 24 ft and one that opens at its side: 0893c). ISO 668: 20 ft = 6.058, 10 ft = 2.991 m; 2.438 m wide, 2.591 or 2.896 m
high. A 24 ft one is 7.315 m long."""
from dataclasses import replace

import numpy as np

from ..trailer_walls import container, twist_locks
from ..truck_frame import Body, Field, Floor, Option
from ._open import GUARDED, ONE_PIECE, SUB, Bed, leaves, mark, strong, subframe

LONG, TEN, LONGEST = 6.058, 2.991, 7.315
Z = SUB + .08
DOORS = ("CONTAINER DOOR", "DOOR PANEL", "LOCK BAR", "LOCK HANDLE", "LOCK GUIDE")


def boxes_of(v):
    """[(from the front, length)] of what stands on it."""
    return {"none": [], "c10": [(.03, TEN)], "two10": [(.03, TEN), (.03 + LONG - TEN, TEN)], "c24": [(.03, LONGEST)]}.get(v.kind, [(.03, LONG)])


def locks(v):
    """Where the twist locks stand: under every container's corners."""
    return sorted({round(q, 4) for a, L in boxes_of(v) or [(.03, LONG)] for q in (a + .102, a + L - .102)} | ({.132, .03 + LONG - .102} if v.kind == "c10" else set()))


def side_leaves(s, a, L, high, is_open):
    """The left wall as four doors, two and two: shut, or folded back against the corners."""
    y, z0, z1 = 1.219 - .012, Z + .17, Z + high - .12
    s.m.parts = [p for p in s.m.parts if not (p.name == "CONTAINER WALL" and p.V[:, 1].min() > .9)]
    w = (L - .36) / 4
    for k in range(4):
        d0 = a + .18 + w * k
        corner, q = (a + .18, 1) if k < 2 else (a + L - .18, -1)
        n0 = s.count
        s.box("CONTAINER DOOR", "body", (d0 + .006, d0 + w - .006), (y - .045, y - .015), (z0, z1), .006)
        for z in np.linspace(z0 + .28, z1 - .28, 5) if s.near else ():
            s.box("DOOR PANEL", "body", (d0 + .09, d0 + w - .09), (y - .025, y - .007), (z - .15, z + .15), .010)
        for d in (d0 + .16, d0 + w - .16):
            s.tube("LOCK BAR", "galv", [(d, y + .004, z0 - .08), (d, y + .004, z1 + .05)], .0165, 8)
            s.box("LOCK HANDLE", "galv", (d - .02, d + .30) if d < d0 + w / 2 else (d - .30, d + .02), (y + .012, y + .026), (z0 + .90, z0 + .935), .006)
        for z in (z0 + .15, z0 + 1.15, z1 - .15) if s.near else ():
            e = d0 if k in (0, 1) else d0 + w
            s.box("DOOR HINGE", "galv", (e - .05, e + .05), (y - .01, y + .02), (z - .06, z + .06), .006)
        if is_open:                                                            # its own angle about the corner: both of a pair stand out side by side
            inner = k in (1, 2)
            for i in range(n0, s.count):
                p = s.m.parts[i]
                x = -p.V[:, 0]                                                  # (metres from the front wall)
                u = q * (x - (corner + q * w if inner else corner))             # along the leaf, from its own hinge
                out = y - p.V[:, 1]
                V = p.V.copy()
                if inner:
                    V[:, 0], V[:, 1] = -(corner - q * (.075 + out)), y + w - u
                else:
                    V[:, 0], V[:, 1] = -(corner - q * (-.0 + (.045 - out))), y + u
                N = p.N.copy()
                e1, e2 = -p.N[:, 0] * q, -p.N[:, 1]                                # normals along u and "out"
                N[:, 0], N[:, 1] = (q * e2, -e1) if inner else (-q * e2, e1)
                T = p.T
                a0, b0, c0 = (V[T[:, j]] for j in range(3))
                flip = float(np.einsum("ij,ij->", np.cross(b0 - a0, c0 - a0), N[T[:, 0]])) < 0
                s.m.parts[i] = replace(p, V=V, N=N, T=T[:, ::-1] if flip else T)


def cradle(s, L, places, z, style="tube", w=2.50):
    """A frame without a floor: cross beams where the locks are, long tubes outside."""
    subframe(s, .04, L - .04)
    h = w / 2
    for d in places:
        s.box("LOCK BEAM", "chassis", (d - .075, d + .075), (-h, h), (SUB + .001, z - .013), .010)
        if s.near:
            s.box("LOCK BEAM FOOT", "chassis", (d - .11, d + .11), (.33, .46), (SUB - .02, SUB + .012), .004, both=True)
            s.bolts([(d + q, .395, SUB + .012) for q in (-.09, .09)], "z")
    s.box("OUTER RAIL", "chassis", (.02, L - .02), (h - .06, h), (z - .13, z - .03), .012, both=True)
    s.box("END BEAM", "chassis", (L - .06, L), (-h + .061, h - .061), (z - .13, z - .03), .010)
    s.box("END BEAM", "chassis", (0, .06), (-h + .061, h - .061), (z - .13, z - .03), .010)
    mark(s, L, h + .002, z - .092)
    s.tape(.1, L - .1, z - .045, h + .001)


def make(v):
    s, L = Bed(v), v.length
    at = locks(v)
    cradle(s, L, at, Z)
    twist_locks(s, at, Z)
    if s.near:                                                                    # corner guides at the front, a step on the left
        s.side_plate("CORNER GUIDE", "chassis", [(-.0, Z - .05), (.022, Z - .05), (.022, Z + .20), (-.0, Z + .14)], (.98, 1.18))
        for d in np.linspace(1.2, L - 1.2, 4):
            s.box("CRADLE MEMBER", "chassis", (d - .03, d + .03), (.44, 1.185), (.04, Z - .05), .005, both=True)
    if v.kind != "none":
        high = 2.896 if v.kind == "high" else 2.591
        for a, long in boxes_of(v):
            n0 = s.count
            container(s, a, long, Z, high)
        leaves(s, n0, DOORS, a + long - .02, 2.438 / 2 - .10, "body_door", 262.0)      # (of two, the front one's doors have no room)
        if v.kind == "side20":
            side_leaves(s, a, long, high, v.doors in ("side", "open"))
    share = {"body_door_l": 1.0, "body_door_r": 1.0} if v.kind != "none" and v.doors == "open" else None
    return s.finish([(0, L, 1.25, .02, Z - .02)] + [(a, a + q, 1.219, Z, Z + (2.896 if v.kind == "high" else 2.591)) for a, q in boxes_of(v)], share)


def check(v, lay):
    if v.doors == "side" and v.kind != "side20":
        yield "This container has no doors in its side", ("body_doors", "body_kind")


def _wide(v):
    if v.kind == "none" or v.doors == "closed":
        return 2.51
    return 5.40 if v.kind == "side20" else 3.0


MODULE = Body("container", "Container carrier", make, weight=2, length=(6.15, 7.5, .05, 6.15), asks=("bed",), usual=GUARDED, needs=ONE_PIECE, gives=("container",),
              fields=(Field("kind", "Container", (Option("c20", "20 ft", 4), Option("high", "20 ft, high", 1), Option("none", "None", 1),
                                                    Option("two10", "Two of 10 ft", .5), Option("c10", "One of 10 ft", .3), Option("c24", "24 ft", .3), Option("side20", "20 ft, opens at the side", .3))),
                      Field("doors", "Container doors", (Option("closed", "Closed", 1), Option("open", "Open", 0), Option("side", "Only its side open", 0)))), check=check, grows=lambda v: 7.40 if v.kind == "c24" else 0.0,
              high=lambda v: Z + {"high": 2.905, "none": .22}.get(v.kind, 2.60), mass=lambda v: .9 + {"none": 0, "c10": 1.3, "two10": 2.6, "c24": 2.7, "side20": 2.9}.get(v.kind, 2.2), least=lambda v: 4.0,
              width=_wide, standing=lambda v: v.doors != "closed" and v.kind != "none", reach=lambda v: .06,
              floor=lambda v: Floor(Z, 0.0, -v.length, 2.5, tuple((-d, k * 1.13) for d in (.132, .03 + LONG - .102) for k in (1, -1)), 6.0) if v.kind == "none" else Floor(Z + .15, -.10, -.03 - LONG + .10, 2.33, strong(LONG), 1.0))
