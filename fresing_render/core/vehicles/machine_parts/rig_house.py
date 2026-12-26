"""What drill rigs and piling rigs stand on (task 0891g): tracks that go out, and the house that turns on them with its engine, winches, weight and cab.

Everything is measured on a 93 t rig (``REF-machines.md`` g) whose ring stands at x = -2.245; ``Spot`` brings those places to another size: ``big`` = its
size against that one. The mast and what it carries: ``rig_mast.py``, ``rig_drill.py``, ``rig_piling.py``. Metres; x forward, y left, z up.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, m3, prism, rbox, revolve, solid
from . import earth_cabs as C, site_tracks as T
from ._kit import Bench as Plain, Body, Move, Node, Place, Put, Rig, Run, Shape, Weight
from .loader_bodies import rail
from .site_shell import grip, latch, letters, shell

RING = -2.245                                                         # where the ring of the 93 t rig stands
BAY = .43                                                             # half the bay between cab and tank, where the mast's carrier and the winches are


def flat(*q) -> list:
    """Pieces out of lists and rows of any depth."""
    out = []
    for p in q:
        out += [p] if hasattr(p, "V") else [] if p is None else flat(*p)
    return out


def few(*q) -> list:
    """Only at Close-up."""
    return flat(*q) if K.close() else []


class Bench(Plain):
    """``_kit.Bench`` that takes lists of pieces."""
    def add(self, *q):
        self.out += flat(*q)


def tread(name, mat, x0, x1, y0, y1, z, t=.008, step=.17) -> list:
    """A walking plate, bars that keep one from slipping across it at Close-up (``site_shell.tread`` with a coarser pattern: these roofs are large)."""
    out = [rbox(name, mat, (x1 - x0, y1 - y0, t), ((x0 + x1) / 2, (y0 + y1) / 2, z - t / 2), 0, 0)]
    if K.close():
        nx, ny, c = max(1, int((x1 - x0) / step)), max(1, int((y1 - y0) / step)), math.sqrt(.5)
        for i in range(nx):
            for j in range(ny):
                q = 1 if (i + j) % 2 else -1
                p = rbox(name, mat, (.085, .011, .004), (0, 0, .0016), 0, 0)
                p.T = p.T[(p.V[p.T][:, :, 2] > .001).any(1)]
                out.append(p.moved(np.array([[c, -q * c, 0], [q * c, c, 0], [0, 0, 1.0]]), (x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny, z)))
    return out


class Spot:
    """Places of the 93 t rig on this one."""
    def __init__(self, v):
        self.n = dict(v.n)
        self.s, self.X0 = self.n["big"], v.ring[0] if getattr(v, "ring", None) else -v.wheelbase / 2

    def x(self, a):
        return round(self.X0 + (a - RING) * self.s, 4)

    def z(self, a):
        return round(a * self.s, 4)

    def p(self, a, y, z):
        return (self.x(a), round(y * self.s, 4), self.z(z))

    def o(self, pts):
        return [(self.x(a), self.z(c)) for a, c in pts]


# the pins of the carrier, on the 93 t rig: (x, z)
LOW_IN, LOW_OUT, TOP_IN, TOP_OUT = (-1.70, 1.85), (-.38, 2.13), (-1.90, 2.50), (-.58, 2.78)       # the lower and the upper arms, equally long
MAST, RAKE = (.0, 3.30), (-1.0, 2.70)                                 # what the mast leans about; the foot of the cylinders that lean it
LIFT = ((-1.75, 2.44), (-.52, 2.14))                                  # the cylinder that raises the carrier
DRUMS = ((-2.55, 2.12, .27, -.10), (-3.22, 2.06, .19, .10))           # x, z, radius of the bare drum, y of its rope: main and auxiliary winch
HOUSE = (-5.42, -3.62)                                                # the engine's house from .. to


# --------------------------------------------------------------------------------------------- on the ground
def _side(ps):
    """The left half of what ``site_tracks`` draws for both sides."""
    return ps[:len(ps) // 2]


@drawn
def track(v):
    """The left track with its frame, its middle at y = 0, and the two beams that slide in the middle frame's boxes."""
    n = dict(v.n)
    s, w = n["big"], v.tyre_w
    q = SimpleNamespace(wheelbase=v.wheelbase, width=w, tyre_r=v.tyre_r, tyre_w=w, level=v.level)
    k = v.tyre_r / .40
    b = Bench(v)
    b.add(*_side(T.chain(T.RIG)(q).parts), *_side(T.frames(q, T.RIG, step=((-v.wheelbase * .60, -v.wheelbase * .44),) if X.near() else ())))
    half = min(.165 * k, w * .42)
    for x in (-v.wheelbase / 2 + 1.02 * s, -v.wheelbase / 2 - 1.02 * s):
        z, long = .645 * s, n["beam"]
        b.add(X.slab("TRACK BEAM", "steel" if X.near() else "chassis", rounded([(-long, z - .13 * s), (-half + .02, z - .13 * s), (-half + .02, z + .13 * s), (-long, z + .13 * s)], .006, 1), FRONT, x - .11 * s, x + .11 * s, pick(.004, 0, 0), seg=1))
        if X.near():                                                  # where it is welded to the track's frame
            b.add(X.slab("TRACK BEAM FOOT", "chassis", [(-half - .10 * s, z - .15 * s), (-half + .02, z - .20 * s), (-half + .02, z + .19 * s), (-half - .10 * s, z + .15 * s)], FRONT, x - .15 * s, x + .15 * s, pick(.006, 0, 0), seg=1))
    b.boxes = [((v.wheelbase + 1.6 * v.tyre_r, w, 1.9 * v.tyre_r), (-v.wheelbase / 2, 0, v.tyre_r))]
    return b.done()


@drawn
def sleeves(v):
    """The two boxes across the machine the tracks' beams slide in, with their guide plates and grease lines."""
    n = dict(v.n)
    s = n["big"]
    b, y, z = Bench(v), n["sleeve"], .645 * s
    for q in BOTH:
        x = -v.wheelbase / 2 + q * 1.02 * s
        a, h, t = .145 * s, .165 * s, .022 * s
        o = cross([(-a, -h), (a, -h), (a, h), (-a, h)])
        M = prism(o - o.offset(-t, m3.JoinType.Miter, 4.0), [[1, 0, 0], [0, 0, 1], [0, 1, 0]], -y, y) if X.near() else prism(o, [[1, 0, 0], [0, 0, 1], [0, 1, 0]], -y, y)
        b.add(solid("TRACK SLEEVE", "chassis", M, 40).moved(t=(x, 0, z)))
        for e in BOTH if X.near() else ():
            o2 = o.offset(.018 * s, m3.JoinType.Miter, 4.0) - o.offset(-t * .8, m3.JoinType.Miter, 4.0)
            b.add(solid("SLEEVE COLLAR", "chassis", prism(o2, [[1, 0, 0], [0, 0, 1], [0, 1, 0]], y - .06 * s, y), 40).moved([[1, 0, 0], [0, e, 0], [0, 0, 1]] if e > 0 else [[-1, 0, 0], [0, -1, 0], [0, 0, 1]], (x, 0, z)))
            b.add(*few(X.screw((x + c * .08 * s, e * (y - .11 * s), z + h), (0, 0, 1), .024 * s, "castiron") for c in BOTH), *few(X.screw((x + c * .08 * s, e * (y - .11 * s), z + h), (0, 0, 1), .024 * s, "castiron") for c in ()))
    return b.done()


def spread(v, rig) -> Rig:
    """Both tracks as parts that slide out."""
    n = dict(v.n)
    y = round((v.width - v.tyre_w) / 2, 4)
    look = {"wheelbase": v.wheelbase, "tyre_r": v.tyre_r, "tyre_w": v.tyre_w, "n": v.n}
    nodes = [Node(f"track_{c}", f"{name} track", "body", (0.0, q * y, 0.0), "slide", lambda p, at: p["spread"], (0.0, float(q), 0.0)) for q, c, name in ((1, "l", "Left"), (-1, "r", "Right"))]
    puts = [Put("rig_track", look, f"track_{c}", (0.0, q * y, 0.0), "body", (1, q)) for q, c in ((1, "l"), (-1, "r"))]
    e = y + v.tyre_w / 2
    marks = [(f"track_{c}", (x, q * e, z)) for q, c in ((1, "l"), (-1, "r")) for x in (v.tyre_r, -v.wheelbase - v.tyre_r) for z in (.03, v.tyre_r)]
    return rig.add(Rig([Move("spread", OUT.label, 0.0, n["out"], "m", .05, n["out"])], nodes, puts, marks=marks))


OUT = Move("spread", "Tracks out", 0.0, .75, "m", .05, .70)


@drawn
def low(v):
    """The middle frame between the tracks and the ring the house turns on."""
    s, L = dict(v.n)["big"], v.wheelbase
    b, x, y = Bench(v), -L / 2, dict(v.n)["sleeve"]
    z = v.ring[2]
    P = [(x - 1.24 * s, .52 * s), (x - .95 * s, .40 * s), (x + .95 * s, .40 * s), (x + 1.24 * s, .52 * s), (x + 1.24 * s, .84 * s), (x + .80 * s, z - .13 * s), (x - .80 * s, z - .13 * s), (x - 1.24 * s, .84 * s)]
    b.add(X.pressed("MIDDLE FRAME", "chassis", P, .04 * s, SIDE, -.60 * s, .60 * s, .014 * s, pick(3, 1, 1), pick(2, 1, 1)))
    r = .74 * s
    prof = [(0, z - .15 * s), (r + .10 * s, z - .15 * s), (r + .10 * s, z - .11 * s), (r + .02 * s, z - .10 * s), (r + .02 * s, z - .065 * s), (r + .075 * s, z - .06 * s), (r + .075 * s, z), (0, z)]
    b.add(revolve("SLEW RING", "forged", prof, pick(64, 32, 12), "z").moved(t=(x, 0, 0)))
    if X.near():
        for i in range(24) if K.close() else ():
            a = i * math.pi / 12
            b.add(*X.screw((x + (r + .06 * s) * math.cos(a), (r + .06 * s) * math.sin(a), z - .11 * s), (0, 0, 1), .024 * s, "castiron", washer=False))
        for q in BOTH:                                                # gussets from the frame out to the boxes; the hoses to both track motors
            for e in BOTH:
                b.add(X.slab("FRAME GUSSET", "chassis", [(.58 * s, .84 * s), (y - .10 * s, .80 * s), (y - .10 * s, .775 * s), (.58 * s, .775 * s)], FRONT, x + q * 1.02 * s - .10 * s, x + q * 1.02 * s + .10 * s, 0).moved([[1, 0, 0], [0, 1, 0], [0, 0, 1]]) if e > 0 else
                      X.slab("FRAME GUSSET", "chassis", [(-.58 * s, .84 * s), (-y + .10 * s, .80 * s), (-y + .10 * s, .775 * s), (-.58 * s, .775 * s)][::-1], FRONT, x + q * 1.02 * s - .10 * s, x + q * 1.02 * s + .10 * s, 0))
        b.add(rbox("TOW HOOK", "castiron", (.10 * s, .16 * s, .10 * s), (x + 1.27 * s, 0, .62 * s), .012, 1), rbox("TOW HOOK", "castiron", (.10 * s, .16 * s, .10 * s), (x - 1.27 * s, 0, .62 * s), .012, 1))
    b.boxes = [((2.4 * s, 2 * y, .5 * s), (x, 0, .64 * s))]
    return b.done()


# --------------------------------------------------------------------------------------------- the house
@dataclass(frozen=True)
class Look:
    edge: float = .055                                                # how round the covers' rims are
    fall: float = .16                                                 # how much lower the tank's house is in front
    frame: str = "greypaint"
    house: str = "body"
    bars: int = 9
    doors: int = 2


NOW, OLD = Look(), Look(.016, .0, "body", "body", 12, 3)


def doors(x0, x1, z0, z1, n) -> list:
    """The outlines of ``n`` doors beside each other."""
    w = (x1 - x0) / n
    return [(x0 + i * w + .012, x0 + (i + 1) * w - .012, z0, z1) for i in range(n)]


def side_house(b, name, x0, x1, y, half, z0, z1, n, sides, q, slats=(0, 1, 2), front=None, slope=0.0) -> None:
    """One covered box on the frame, with ``n`` doors in the sides ``sides``: a gap round each, slats in it, hinges, a latch and a handle."""
    s = b.s
    e = q.edge * s
    P = [(x0, z0), (x1, z0), (x1, z1 - slope), (x1 - min(.5 * s, .4 * (x1 - x0)), z1), (x0, z1)] if slope else [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    lo = max(.015, e + .004)                                         # (sharper than the rim and its rows fold)
    rr = [lo, lo, max(.10 * s, lo), .20 * s, max(.05 * s, lo)] if slope else [lo, lo, max(.06 * s, lo), max(.04 * s, lo)]
    D = doors(x0 + .05 * s, x1 - .05 * s, z0 + .07 * s, z1 - (slope + .11) * s, n)
    gaps = [rounded([(a, c), (d, c), (d, f), (a, f)], .03 * s, pick(4, 1, 1)) for a, d, c, f in D]
    pockets = [(a + .13 * s, d - .13 * s, c + (.20 if i % 2 else .42) * (f - c), f - .10 * s, q.bars) for i, (a, d, c, f) in enumerate(D) if d - a > .4 * s and i in slats]
    b.add(*shell(name, q.house, P, rr, half, e, y, gaps, pockets, front=front, sides=sides))
    for a, d, c, f in D if K.close() else ():
        for u in sides:
            yo = y + u * half
            for h in (c + .16 * (f - c), f - .16 * (f - c)):
                b.add(*X.hinge((d - .004 * s, yo + u * .001, h), (0, 0, 1), (0, u, 0), .10 * s, .009 * s, .034 * s))
            b.add(*latch(a + .06 * s, yo, c + .30 * (f - c), u))


def house(q):
    @drawn
    def make(v):
        g = Spot(v)
        b = Bench(v)
        s, x, z = g.s, g.x, g.z
        b.s = s
        near = X.near()
        W, zr, zf = g.n.get("house", v.width) / 2 - .02, v.ring[2], z(1.50)
        deck, bay = v.deck, BAY * s
        x0, x1 = x(HOUSE[0]), x(HOUSE[1])
        cab = v.seat[0] - v.room[0] / 2                               # the cab's rear
        front = x(-.62)
        # ---- the frame: two box beams that carry the mast, plates across, the sills under the covers
        for e in BOTH:
            o = [(x0 - .30 * s, zr + .06 * s), (x(-3.2), zr + .004), (x(-1.2), zr + .004), (front + .10 * s, zr + .10 * s), (front + .10 * s, zf - .02), (x0 - .30 * s, zf - .02)]
            b.add(*(p.moved(t=(0, e * .40 * s, 0)) for p in X.box("HOUSE FRAME", np.array(o)[[5, 4]], np.array(o)[[0, 1, 2, 3]], .26 * s, mat=q.frame)))
            P = [(-.075 * s, -.16 * s), (0, -.16 * s), (0, .02 * s), (-.075 * s, .02 * s)]
            b.add(X.slab("SILL", "blackpaint", [(e * (W + a), zf - .02 + c) for a, c in (P if e > 0 else P[::-1])], FRONT, x0 - .20 * s, (v.seat[0] + v.room[0] / 2 - .25 * s) if e > 0 else front + .06 * s, pick(.008, 0, 0), seg=1))
        b.add(X.slab("HOUSE FLOOR", q.frame, [(x0 - .30 * s, -W + .02), (front + .04 * s, -W + .02), (front + .04 * s, bay - .02), (cab - .06 * s, bay - .02), (cab - .06 * s, W - .02), (x0 - .30 * s, W - .02)], TOP, zf - .035 * s, zf - .012, 0))
        for xc in (x(-1.55), x(-2.95)) if near else ():
            b.add(rbox("HOUSE FRAME", q.frame, (.10 * s, 2 * W - .20 * s, .15 * s), (xc, 0, zf - .13 * s), 0, 0))
        # ---- the engine's house over the whole width behind, the tank and valves in front right, a low box behind the cab
        side_house(b, "ENGINE HOUSE", x0, x1, 0.0, W, zf, deck, q.doors, BOTH, q)
        side_house(b, "TANK HOUSE", x1 + .012, front, -(W + bay) / 2, (W - bay) / 2, zf, deck - .04 * s, 3 if q.doors > 2 else 2, (-1,), q, slats=(0,), front=((W - bay) / 2 - .16 * s, zf + .20 * s, deck - .62 * s, 6) if q.fall else None, slope=q.fall * s)
        zb = zf + .56 * s
        if cab - .10 * s - x1 > .3:
            side_house(b, "TOOL BOX", x1 + .012, cab - .09 * s, (W + bay) / 2, (W - bay) / 2, zf, zb, 1, (1,), q, slats=())
        for a, c, y0, y1, h in ((x0 + .10 * s, x1 - .10 * s, -W + .10 * s, W - .10 * s, deck), (x1 + .10 * s, front - .62 * s, -W + .10 * s, -bay - .06 * s, deck - .04 * s), (x1 + .10 * s, cab - .16 * s, bay + .06 * s, W - .08 * s, zb)):
            if c - a > .2:
                b.add(*tread("WALKWAY", "blackpaint", a, c, y0, y1, h + .007))
        # ---- up to it: rungs on the left, a way up onto the roof, railings round the roof
        r = .019 * s ** .5
        zt = deck + 1.0 * s ** .5
        yo = W - .05 * s
        runs = [[(x1 - .06 * s, yo), (x0 + .08 * s, yo)], [(x0 + .06 * s, yo), (x0 + .06 * s, .56 * s)], [(x0 + .06 * s, -.56 * s), (x0 + .06 * s, -yo)],        # (open where the mast lies down)
                [(x0 + .08 * s, -yo), (front - .84 * s, -yo)]]
        for R in runs:
            (xa, ya), (xb, yb) = R
            L = math.hypot(xb - xa, yb - ya)
            m = max(2, round(L / (1.25 * s)) + 1)
            foot = deck + .006 if xb < x1 + .01 or ya > 0 else deck - .034 * s
            P = [(xa + (xb - xa) * t, ya + (yb - ya) * t) for t in np.linspace(0, 1, m)]
            b.add(*rail([(*P[0], foot - .01), (*P[0], zt), (*P[-1], zt), (*P[-1], foot - .01)], r, .09, mat="signal" if q.fall else "body"))
            if near:
                b.add(tube("HAND RAIL", "signal" if q.fall else "body", [(*P[0], (foot + zt) / 2), (*P[-1], (foot + zt) / 2)], r * .8, pick(8, 4, 3)))
                b.add(*(tube("HAND RAIL", "signal" if q.fall else "body", [(*p, foot - .01), (*p, zt)], r, pick(8, 4, 3)) for p in P[1:-1]))
                b.add(*few(rbox("RAIL FOOT", "blackpaint", (.085 * s, .085 * s, .010), (*p, foot + .003), 0, 0) for p in P))
        if near:
            xl = x1 - .30 * s                                         # rungs beside the engine's house
            for i, h in enumerate(np.arange(zb + .12 * s, deck - .05, .29 * s)):
                b.add(rbox("RUNG", "blackpaint", (.05 * s, .36 * s, .022), (x1 + .06 * s, (W + bay) / 2 + .08 * s, h), 0, 0), *(rbox("RUNG", "blackpaint", (.055 * s, .018, .022), (x1 + .03 * s, (W + bay) / 2 + .08 * s + e * .17 * s, h), 0, 0) for e in BOTH))
            for i, h in enumerate((v.floor - .28 * s, zf - .52 * s)[:2]):
                b.add(*tread("STEP", "blackpaint", xl + .42 * s, xl + .98 * s, W - .24 * s, W + .01, h))
                b.add(*(rbox("STEP", "blackpaint", (.022, .10 * s, zf - .10 * s - h), (a, W - .12 * s, (zf - .10 * s + h) / 2), 0, 0) for a in (xl + .43 * s, xl + .97 * s)) if i else ())
            b.add(*grip((x1 + .10 * s, W - .06 * s, zb), (x1 + .10 * s, W - .06 * s, zb + .5 * s), (0, .001, 0), .013))
        # ---- what stands in the bay: brackets for the arms, the winches' cheeks, the valves with their pipes
        brackets(b, g, q)
        # ---- lamps: two in front on the tank's house, two behind on the railing
        if near:
            m = Model([])
            K.work_lamp(m, "work.front", (front - .62 * s, -(W + bay) / 2, deck + .045 * s), (1, 0, -.15), size=(.15, .11, .06))
            ym = -W - .10 * s                                         # the right mirror on a bow, on the tank's house
            b.add(tube("MIRROR ARM", "blackpaint", [(front - .30 * s, -W + .06 * s, deck - .30 * s), (front - .20 * s, ym + .06 * s, deck - .24 * s), (front - .12 * s, ym, deck - .10 * s), (front - .12 * s, ym, deck + .10 * s), (front - .12 * s, ym, deck + .28 * s)], .012, pick(10, 6, 3), spline=pick(6, 5, 1)),
                  X.pressed("MIRROR CASE", "plastic", [(front - .10 * s, deck - .12 * s), (front - .05 * s, deck - .12 * s), (front - .05 * s, deck + .26 * s), (front - .10 * s, deck + .26 * s)], .02, SIDE, ym - .09 * s, ym + .09 * s, .015, pick(4, 1, 1), pick(3, 1, 1)),
                  rbox("MIRROR GLASS", "mirror", (.004, .145 * s, .34 * s), (front - .101 * s, ym, deck + .07 * s), 0, 0))
            for e in BOTH:
                K.work_lamp(m, f"work.rear.{'L' if e > 0 else 'R'}", (x0 + .02, e * (W - .22 * s), zt + .08 * s), (-1, 0, -.25), size=(.15, .11, .06))
            b.out += m.parts
            b.lamps += m.lamps
        b.add(*letters(f"FR {v.lifts:.0f}", (.24 if q.doors < 3 else .165) * s, (x1 + (front - x1) * (.74 if q.doors < 3 else .81), -W - .0008, (zf + deck) / 2 + .02 * s), (0, -1, 0)))
        b.boxes = [((x1 - x0, 2 * W, deck - zf), ((x0 + x1) / 2, 0, (deck + zf) / 2)), ((front - x1, W - bay, deck - zf), ((front + x1) / 2, -(W + bay) / 2, (deck + zf) / 2)), ((front - x0, 1.1 * s, zf - zr), ((front + x0) / 2, 0, (zf + zr) / 2))]
        return b.done()
    return make


def brackets(b, g, q) -> None:
    """The towers of the mast's carrier, the cheeks of both winches and the pipes along the bay."""
    s, x, z = g.s, g.x, g.z
    zf = z(1.48)
    n = pick(8, 3, 1)
    for e in BOTH:                                                    # one plate to each side: both arms and the cylinder are pinned to it
        o = rounded(g.o([(-2.35, 1.48), (-1.38, 1.48), (-1.56, 1.98), (-1.60, 2.36), (-1.78, 2.64), (-2.00, 2.64), (-2.12, 2.36)]), [0, 0, .14 * s, .14 * s, .13 * s, .13 * s, .3 * s], n)
        b.add(X.slab("CARRIER TOWER", q.frame, o, SIDE, *sorted((e * .335 * s, e * .375 * s)), pick(.005, 0, 0), seg=1))
        if X.near():
            b.add(X.slab("CARRIER TOWER", q.frame, rounded(g.o([(-2.02, 1.48), (-1.94, 1.48), (-1.94, 2.30), (-2.02, 2.20)]), .01, 1), SIDE, *sorted((e * .30 * s, e * .337 * s)), 0))
        for c, (px, pz) in enumerate((LOW_IN, TOP_IN)) if X.near() else ():
            b.add(X.boss("CARRIER TOWER BOSS", (x(px), e * .362 * s, z(pz)), .030 * s, (.115 if c == 0 else .085) * s, mat=q.frame))
        if X.near():
            b.add(*flat(X.pin("CARRIER PIN", (x(LOW_IN[0]), 0, z(LOW_IN[1])), .405 * s, .055 * s, e, 60, side=(e,))) if e > 0 else (), *(flat(X.pin("CARRIER PIN", (x(TOP_IN[0]), 0, z(TOP_IN[1])), .402 * s, .042 * s, e, 110, side=(e,))) if e > 0 else ()))
    for i, (dx, dz, r, _y) in enumerate(DRUMS):                       # the winches' frames
        w = (.31 if i == 0 else .27) * s
        R = r + .13
        for e in BOTH:
            o = rounded(g.o([(dx - R * 1.05, 1.48), (dx + R * 1.05, 1.48), (dx + R * .62, dz + .02), (dx + .15, dz + .14), (dx - .15, dz + .14), (dx - R * .62, dz + .02)]), [0, 0, .12 * s, .10 * s, .10 * s, .12 * s], n)
            b.add(X.slab("WINCH FRAME", "blackpaint", o, SIDE, *sorted((e * (w + .015), e * (w + .040))), pick(.004, 0, 0), seg=1))
            if X.near():
                b.add(X.turned("WINCH HUB", "greypaint", [(0, 0), (.125 * s, 0), (.125 * s, .022 * s), (.105 * s, .032 * s), (0, .034 * s)] if e > 0 else [(0, -.034 * s), (.105 * s, -.032 * s), (.125 * s, -.022 * s), (.125 * s, 0), (0, 0)], pick(28, 12, 6)).moved(t=(x(dx), e * (w + .040), z(dz))))
                b.add(*few(X.screw((x(dx) + .105 * s * math.cos(t), e * (w + .062), z(dz) + .105 * s * math.sin(t)), (0, e, 0), .016 * s, "zinc", washer=False) for t in np.arange(8) * math.pi / 4))
        b.add(rbox("WINCH FRAME", "blackpaint", (.05 * s, 2 * w + .04, .10 * s), (x(dx + R * .84), 0, zf + .05 * s), 0, 0))
    if X.near():                                                      # valves behind the tower, pipes to them
        b.add(rbox("VALVE BLOCK", "castiron", (.30 * s, .30 * s, .16 * s), (x(-1.18), 0, zf + .08 * s), .008, 1))
        for i in range(5):
            y = (-.12 + .06 * i) * s
            b.add(rbox("VALVE", "greypaint", (.20 * s, .042 * s, .09 * s), (x(-1.18), y, zf + .20 * s), .004, 1))
            b.add(*few(*X.pipe([(x(-1.04), y, zf + .10 * s), (x(-.90), y, zf + .10 * s), (x(-.86), y - .10 * s, zf + .03 * s), (x(-.70), y - .10 * s, zf + .03 * s)], .011 * s, .03 * s) if i % 2 == 0 else ()))


@drawn
def drum(v):
    """A winch's drum along y with its rope wound on, its middle at 0; ``sizes`` = (bare radius, half width, rope)."""
    r, w, d = v.sizes
    n = pick(40, 20, 8)
    R = r + 5.0 * d
    out = []
    for e in BOTH:
        p = [(r * .5, w - .030), (R * 1.13, w - .022), (R * 1.13, w - .006), (r * .5, w)]
        out.append(X.turned("WINCH DRUM", "castiron", p if e > 0 else [(a, -c) for a, c in p[::-1]], n))
    if X.near():
        m = int((2 * w - .06) / (2.05 * d)) if K.close() else 0
        rope = [(R - d + d * math.cos(t), -w + .032 + d * (1 + 2.05 * i) - d * math.sin(t)) for i in range(m) for t in np.linspace(math.pi * .45, -math.pi * .45, 3)] if m else [(R, -w + .032), (R, w - .032)]
        out.append(X.turned("WOUND ROPE", "steel", [(r * .8, -w + .031), *rope, (r * .8, w - .031)], n, 50))
        for t in np.arange(6) * math.pi / 3 if K.close() else ():
            out.append(rbox("WINCH DRUM", "castiron", (R * .5, .012, .022), (0, 0, 0), 0, 0).moved(X.laying((0, 1, 0)), (0, w + .003, 0)).moved(np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]), (0, 0, 0)))
    else:
        out.append(X.turned("WOUND ROPE", "steel", [(0, -w + .03), (R, -w + .03), (R, w - .03), (0, w - .03)], n))
    m = Model(flat(out))
    m.boxes = [((2 * R, 2 * w, 2 * R), (0, 0, 0))]
    return m


# --------------------------------------------------------------------------------------------- the weight behind
def weight(q):
    @drawn
    def make(v):
        g = Spot(v)
        b = Bench(v)
        s, W, x1 = g.s, g.n.get("house", v.width) / 2, g.x(HOUSE[0]) - .015
        x0, zf = v.rear, v.ring[2] + .10 * s
        z1 = v.deck + .02 * s
        cut = (.42, .30) if q.fall else (.22, .16)
        o = [(x1, -W + .01), (x1, W - .01), (x0 + cut[1] * s, W - .01), (x0, W - cut[0] * s), (x0, -W + cut[0] * s), (x0 + cut[1] * s, -W + .01)]
        rim = (.07 if q.fall else .035) * s                           # (no corner of the outline is sharper than the rim is round, or its rows fold)
        rr = [rim + .008, rim + .008, *([.30 * s] * 4 if q.fall else [.06] * 4)]
        m = 2 if q.fall or not X.near() else 3                                        # cast slabs on each other
        Z = np.linspace(zf, z1, m + 1) if m > 2 else np.array([zf, zf + (z1 - zf) * .40, z1])
        for i, (a, c) in enumerate(zip(Z, Z[1:])):
            b.add(X.pressed("COUNTERWEIGHT", "greypaint" if i == 0 and q.fall else "body", o, rr, TOP, a, c - .006, (.02 * s, rim if i == m - 1 else .02 * s), pick(14, 5, 1), pick(5, 3, 1)))
        if X.near():
            for e in BOTH:                                            # lifting eyes, tail lamps, the bolts that hold it
                b.add(tube("LIFTING EYE", "castiron", [((x0 + x1) / 2, e * W * .5 - .07 * s, z1 - .02), ((x0 + x1) / 2, e * W * .5 - .07 * s, z1 + .06 * s), ((x0 + x1) / 2, e * W * .5 + .07 * s, z1 + .06 * s), ((x0 + x1) / 2, e * W * .5 + .07 * s, z1 - .02)], .018 * s, pick(8, 5, 3)))
                b.lamp("REAR LAMP", f"tail.{'L' if e > 0 else 'R'}", "tail", (.014, .15 * s, .07 * s), (x0 - .001, e * (W - (cut[0] + .28) * s), Z[1] + .16 * s), (-1, 0, 0), .006, "lens_red")
                b.add(rbox("REAR LAMP CASE", "plastic", (.012, .19 * s, .11 * s), (x0 + .001, e * (W - (cut[0] + .28) * s), Z[1] + .16 * s), .004, 1))
            b.add(rbox("CAMERA", "plastic", (.06, .08, .06), (x0 + .02, 0, z1 + .02), .010, 2), *few(rbox("REFLECTOR", "reflex_amber", (.006, .30 * s, .05 * s), (x0 - .002, e * W * .42, Z[0] + .10 * s), 0, 0) for e in BOTH))
        b.add(*letters(f"FR {v.lifts:.0f}", min(.30 * s, .62 * (Z[-1] - Z[-2])), (x0 - .0008, 0, (Z[-2] + Z[-1]) / 2 - (0 if q.fall else .01)), (-1, 0, 0)))
        b.boxes = [((x1 - x0, 2 * W, z1 - zf), ((x0 + x1) / 2, 0, (zf + z1) / 2))]
        return b.done()
    return make


# --------------------------------------------------------------------------------------------- the cab
CAB = C.Look(front=((.05, -.04), (.0, .10), (.0, .40), (.10, .93)), back=((.95, .93), (1.0, .50), (1.0, -.04)), round_=(.05, .8, .9, .09, .09, .8, .05), left=(("door", .04, .62, .03), ("pane", .67, .955, .34)), right=(("pane", .04, .60, .30), ("pane", .64, .955, .34)),
             rear=.34, posts=.058, over=(.04, .03, .02), high=.09, pad=False, mirrors=.15, lamps=1, seat=.56, lever=False)
CAB_OLD = C.Look(front=((.02, -.04), (.0, .04), (.0, .40), (.05, .93)), back=((.98, .93), (1.0, .42), (1.0, -.04)), round_=(.03, .3, .3, .05, .05, .3, .03), left=(("door", .035, .60, .02), ("pane", .665, .955, .40)), right=(("pane", .035, .50, .40), ("pane", .54, .955, .40)),
                 posts=.080, frame="body", roof="body", over=(.08, .05, .03), high=.08, pad=False, mirrors=.15, lamps=1, lever=False)


def guarded(look):
    """The cab with a grille of flat bars over its roof and before the roof's front, as what falls off a mast must not come through."""
    inner = C.cab(look)

    @drawn
    def make(v):
        m = inner(v)
        (x, y), (L, W) = v.seat, v.room
        x0, x1, h = x - L / 2 + .10, x + L / 2 - .16, v.top - .006
        if not X.near():
            return m
        m.parts = [p for p in m.parts if not (p.name.startswith("MIRROR") and p.V[:, 1].mean() < y)]       # on the right the mast moves
        up = .10
        ps = [tube("ROOF GUARD", "blackpaint", [(a, y + e * (W / 2 - .06), h - .02), (a, y + e * (W / 2 - .06), h + up)], .016, pick(8, 4, 3)) for a in (x0 + .06, x1 - .06) for e in BOTH]
        ps += [rbox("ROOF GUARD", "blackpaint", (x1 - x0, .030, .040), ((x0 + x1) / 2, y + e * (W / 2 - .06), h + up + .012), 0, 0) for e in BOTH]
        k = pick(11, 6, 3)
        ps += [rbox("ROOF GUARD", "blackpaint", (.010, W - .15, .034), (x0 + (x1 - x0) * i / k, y, h + up + .010), 0, 0) for i in range(k + 1)]
        m.parts += ps
        return m
    return make


def _cab(i, label, look, weight_):
    base = C._place(i, label, look, weight_)
    return Place(i, label, guarded(look), weight=weight_, asks=base.asks, mounts=base.mounts, gives=base.gives)


UP = ("n", "wheelbase", "width", "ring", "rear", "deck", "floor", "seat", "room", "lifts")
MODULES = (
    Run("rig_out", "Tracks that go out", sleeves, weight=4, asks=("wheelbase", "width", "tyre_r", "tyre_w", "n"), tracks=True, steers=("skid",), moves=(OUT,), more=spread),
    Shape("rig_track", "Track", track, asks=("wheelbase", "tyre_r", "tyre_w", "n")), Shape("rig_low", "Middle frame", low, asks=("wheelbase", "width", "tyre_r", "ring", "n")),
    Body("rig_house", "House with louvred doors", house(NOW), weight=4, asks=UP, base="rig_low"), Body("rig_house_old", "Square house of the eighties", house(OLD), weight=1, asks=UP, base="rig_low"),
    Weight("rig_weight", "Counterweight", weight(NOW), weight=4, asks=UP), Weight("rig_weight_old", "Counterweight in three slabs", weight(OLD), weight=1, asks=UP),
    _cab("rig_cab", "Cab with a roof guard", CAB, 4), _cab("rig_cab_old", "Square cab with a roof guard", CAB_OLD, 1), Shape("rig_drum", "Winch drum", drum, asks=("sizes",)))
