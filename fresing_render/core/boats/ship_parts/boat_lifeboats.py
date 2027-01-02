"""Lifeboats one sits inside (task 0892c): the closed one that hangs in a pair of davits, 5 to 15 m, and the one that falls free off a ramp, 6.5 to 12 m.

Each is one closed body for the water (``Plan`` lines up to the collar, drawn for one boat and drawn smaller or larger as a whole) with a ``Canopy`` on it: a skin given by
its outline from the side and its half breadth, on which doors, hatches, tapes and rails find their places. Sizes: ``tasks/0892/REF-boats.md``, part c.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .. import boat_kit as K, fit as F, hull as H
from ..boat_kit import box, by, close, cyl, light
from ..cabin import Ring
from ..model import Model, Move
from ..ship_forms import Area, Lined, Plan
from ..ship_frame import Drive, Hull, form
from ...vehicles import kit
from ...vehicles.kit import part, revolve, tube
from .boat_rubber import E, Hose, _out, _round, crew, fair, grid, lettered, pick, pipe, slab, soft
from .boat_rubber_cabin import wiper_on


# --------------------------------------------------------------------------------------------- the skin over her
class Canopy:
    """A closed roof over a boat: ``side`` = its outline seen from the side [(x, height over the collar)] from the stern round to the stem, ``half(x)`` = half its breadth at the
    collar, ``base(x)`` = the collar's height. Its cross sections are soft boxes, ``lean`` narrower at the top. ``at(x, a)``: ``a`` degrees, 0 = port, 90 = the top, 180 = starboard."""

    def __init__(self, side, half, base, lean=.16, power=.52, n=90):
        P = fair([(x, 0, z) for x, z in side], n)
        P[:, 2] = np.maximum(P[:, 2], 0)
        self.x, self.h = P[:, 0], P[:, 2]
        self.half, self.base, self.lean, self.p = half, base, lean, power
        self.b, self.z0 = E([half(x) for x in self.x]), E([base(x) for x in self.x])
        k = int(np.argmin(self.x)), int(np.argmax(self.x))
        self.mono = slice(k[0], k[1] + 1)                              # where x only grows: the part a place can be asked for

    def _sec(self, b, z0, h, a):
        a = np.radians(a)
        c, s = np.cos(a), np.sin(a)
        up = np.abs(s) ** self.p
        return b * np.sign(c) * np.abs(c) ** self.p * (1 - self.lean * up ** 1.5), z0 + h * up

    def at(self, x, a, off=0.0):
        """-> (point, normal)"""
        def of(x, a):
            q = self.mono
            b, z0, h = (float(np.interp(x, self.x[q], w[q])) for w in (self.b, self.z0, self.h))
            y, z = self._sec(b, z0, h, a)
            return E([x, float(y), float(z)])
        p = of(x, a)
        d = .02
        n = np.cross(of(x + d, a) - of(x - d, a), of(x, min(a + 1.0, 179.9)) - of(x, max(a - 1.0, .1)))
        n = n / max(np.linalg.norm(n), 1e-9)
        if n @ E([0, math.cos(math.radians(a)), math.sin(math.radians(a))]) < 0:
            n = -n
        return p + n * off, n

    def z(self, x, y=0.0):
        """Its height over a place (x, y)."""
        q = np.linspace(2, 90, 60)
        P = E([self.at(x, a)[0] for a in q])
        return float(np.interp(abs(y), P[::-1, 1], P[::-1, 2]))

    def place(self, x, a, side=1):
        """``place(s, t)`` about (x, a) for shapes and letters: ``s`` metres along her, to the right as one looks at it, ``t`` metres up round her."""
        A = np.linspace(1, 179, 180)
        P = E([self.at(x, q)[0] for q in A])
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        a0 = a if side > 0 else 180 - a
        l0 = float(np.interp(a0, A, L))

        def of(s, t):
            return self.at(x - s * side, float(np.interp(l0 + t * side, L, A)))
        return of

    def skin(self, name, mat, m, n):
        S = np.linspace(0, len(self.x) - 1, m).round().astype(int)
        A = np.degrees(np.linspace(0, math.pi, n))
        rows = []
        for i in S:
            y, z = self._sec(self.b[i], self.z0[i], self.h[i], A)
            rows.append(np.stack([np.full(n, self.x[i]), y, z], 1))
        V = E(rows)
        p = grid(name, mat, V, m, n, 62)
        return _out(p, (0, 0, 1))


FINE = lambda: by(.07, .11, .30)                                        # so fine is a flat shape cut where it lies on a bent skin                                                                # noqa: E731


def ring(place, outline, r=.014, mat="black", off=.008, name="HATCH SEAL"):
    """A round rubber along an outline on a skin."""
    P = E(outline, float)
    P = np.concatenate([a + np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / by(.12, .3, 1)) + 1))[:-1, None] * (b - a) for a, b in zip(P, np.roll(P, -1, 0))])
    return tube(name, mat, [place(*q)[0] + place(*q)[1] * off for q in P], r, by(8, 5, 4), closed=True)


def door(place, w, h, mat="tube", window=None, node="", moves=None, title="Door", left=True, dogs=True, thick=.030, handle=True):
    """A moulded door or hatch on a curved skin: a seal all round, the leaf proud of it, a pane, handles; with ``moves`` it turns about its edge."""
    n = by(5, 3, 1)
    out = lambda d, r: soft([(-w / 2 - d, -h / 2 - d), (w / 2 + d, -h / 2 - d), (w / 2 + d, h / 2 + d), (-w / 2 - d, h / 2 + d)], r + d, n)                     # noqa: E731
    r = min(.12, .3 * min(w, h))
    s = 1 if left else -1
    if light():
        fix = []
        leaf = K.patch(place, out(0, r), mat, .02, "HATCH")
    else:
        fix = K.patch(place, out(.028, r), "black", .008, "HATCH RIM", FINE())
        leaf = K.patch(place, out(0, r), mat, thick, "HATCH", FINE())
        leaf += [_wall(place, out(0, r), .0, thick, mat)]
        if window:
            a, b, c, d = window
            q = soft([(a, b), (c, b), (c, d), (a, d)], .05, n)
            leaf += K.patch(place, q, "dark", thick + .002, "HATCH PANE", FINE()) + K.patch(place, q, "glass", thick + .006, "HATCH PANE", FINE()) + [ring(place, q, .012, "black", thick + .004)]
        if handle:
            at = lambda u, t, o: place(u, t)[0] + place(u, t)[1] * o                                        # noqa: E731
            leaf += [tube("HATCH HANDLE", "steel", F._soft([at(s * w * .30, -.10, thick), at(s * w * .30, -.10, thick + .05), at(s * w * .30, .12, thick + .05), at(s * w * .30, .12, thick)], .03), .010, by(8, 5, 4))]
            if dogs and close():
                leaf += [tube("HATCH DOG", "steel", [at(u, t, thick + .012), at(u * 1.22, t, thick + .010)], .013, 6) for u, t in ((s * w * .44, h * .30), (s * w * .44, -h * .30))]
        if close():
            leaf += [tube("HATCH HINGE", "steel", [place(-s * (w / 2 + .015), t - .05)[0] + place(-s * w / 2, t)[1] * .02, place(-s * (w / 2 + .015), t + .05)[0] + place(-s * w / 2, t)[1] * .02], .014, 7) for t in (h * .28, -h * .28)]
    if moves is not None:
        a, b = place(-s * w / 2, -h * .3), place(-s * w / 2, h * .3)
        d = b[0] - a[0]
        for p in leaf:
            p.node = node
        moves[node] = Move(tuple((a[0] + b[0]) / 2 + a[1] * .02), tuple(d / np.linalg.norm(d)), "turn", *((-120.0, 0.0) if left else (0.0, 120.0)), title=title)
    return fix + leaf


def _wall(place, outline, d0, d1, mat):
    P = E(outline, float)
    a = E([place(*q)[0] + place(*q)[1] * d0 for q in P])
    b = E([place(*q)[0] + place(*q)[1] * d1 for q in P])
    p = grid("HATCH", mat, np.concatenate([a, b]), 2, len(P), 40, wrap=True)
    c = place(*P.mean(0))
    away = p.V[p.T].mean(1) - c[0]
    q = p.V[p.T]
    if np.einsum("ij,ij->", np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), away) < 0:
        p.T, p.N = p.T[:, ::-1], -p.N
    return p


def tapes(can, spots, mat="reflex", w=.05):
    """Short tapes and crosses of light-giving tape: [(x, angle, side, length, how)], how = "-", "|", "+"."""
    out = []
    for x, a, s, l, how in spots:
        q = can.place(x, a, s)
        if how in "-+":
            out += K.patch(q, [(-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2)], mat, .006, "TAPE", by(.1, .2, .2))
        if how in "|+":
            out += K.patch(q, [(-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2)], mat, .0065, "TAPE", by(.1, .2, .2))
    return out


def release_hook(at, turn=0.0, k=1.0):
    """The hook a lifeboat hangs on: a thick post, the hook's jaw with its latch and lever, the ring in it."""
    q = np.linspace(0, 2 * math.pi, by(18, 12, 6), endpoint=False)
    out = [slab("HOOK FOOT", "steel", [(-.17, 0), (.17, 0), (.17, .02), (-.17, .02)], -.12, .12, .005, .01), slab("HOOK SHOE", "black", [(-.15, .005), (.15, .005), (.17, -.17), (-.17, -.17)], -.10, .10, .008, .01),
           slab("HOOK POST", "steel", [(-.075, .01), (.075, .01), (.055, .24), (-.055, .24)], -.035, .035, .012, .015),
           slab("HOOK JAW", "steel", [(-.10, .22), (.08, .22), (.11, .32), (.04, .30), (.0, .28), (-.045, .32), (-.02, .40), (.03, .43), (.0, .47), (-.08, .44), (-.12, .34)], -.028, .028, .010, .02),
           slab("HOOK LATCH", "red", [(.055, .30), (.10, .32), (.05, .44), (.015, .43)], -.018, .018, .006, .01)]
    if not light():
        out += [tube("HOOK RING", "steel", np.stack([.012 + .055 * np.cos(q), 0 * q, .375 + .055 * np.sin(q)], 1), .017, by(8, 6, 4), closed=True), tube("HOOK CABLE", "black", fair([(-.09, .04, .30), (-.18, .05, .20), (-.17, .03, .02)], 7), .010, 6)]
    return F.turned([p.moved(np.eye(3) * k) for p in out], z=turn, t=at)


# --------------------------------------------------------------------------------------------- the boats' lines
class Egg(Lined):
    """Her lines drawn smaller or larger as a whole: a lifeboat has no straight middle to take metres out of. ``S(x)`` = where x of the drawn boat is; ``k`` across, ``ku`` up."""
    def __init__(self, plan, own, v):
        L = v.length - own["over"][0] - own["over"][1]
        q = L / plan.size[0]
        plan = replace(plan, lines=tuple(replace(n, pts=tuple((x * q, y, z) for x, y, z in n.pts)) for n in plan.lines), main=tuple(x * q for x in plan.main), spots={n: tuple((x * q, *r) for x, *r in w) for n, w in (plan.spots or {}).items()})
        super().__init__(plan, L, plan.size[1] * v.beam / own["wide"], v.depth, v.draught)
        self.q, self.k, self.own, self.whole = q, v.beam / own["wide"], own, v.beam

    def S(self, x):
        return x * self.q

    def deck(self, x) -> float:
        return self.Z(self.plan.deck)

    def areas(self) -> tuple:
        a, b = self.S(-.5), self.S(.5)
        return (Area("main", a, b, self.deck(0), self.edge(0)),)


def canopy(f, high):
    """Her roof: ``high`` = how many times as high as drawn."""
    return Canopy([(f.S(x), z * high) for x, z in f.own["side"]], lambda x: max(.0, f.edge(float(np.clip(x, f.stern, f.bow))) - .035 * f.k), lambda x: f.top(float(np.clip(x, f.stern, f.bow))) - .02, f.own.get("lean", .16), f.own.get("power", .52))


CLOSED = Plan((
    H.Line(((-4.08, .0, -.22), (-3.5, .0, -.72), (-2.4, .0, -.90), (.0, .0, -.95), (2.2, .0, -.92), (3.2, .0, -.72), (3.8, .0, -.24), (4.05, .0, .20)), .035, 3),
    H.Line(((-4.12, .34, .06), (-3.5, .70, -.34), (-2.4, 1.00, -.46), (.0, 1.13, -.50), (2.2, .98, -.46), (3.2, .62, -.22), (3.8, .23, .16), (4.08, .0, .40)), .045, 3),
    H.Line(((-4.15, .60, .62), (-3.5, 1.02, .62), (-2.4, 1.32, .62), (.0, 1.43, .62), (2.2, 1.27, .645), (3.2, .90, .68), (3.8, .47, .715), (4.17, .0, .73)))),
    .62, fine=(16, 40), main=(-.5, .5), spots={"prop": ((-3.72, .0, -.52, .30, -.10),)})
CLOSED_OWN = {"over": (.13, .13), "wide": 3.0, "side": ((-4.14, 0), (-4.13, .40), (-4.04, .80), (-3.72, 1.12), (-2.9, 1.28), (-1.0, 1.36), (1.0, 1.345), (2.5, 1.21), (3.35, .96), (3.86, .57), (4.09, .26), (4.16, 0))}

HOOKS = (-3.74, 3.56)                                                 # where her lifting hooks stand


def _closed_form(v):
    return Egg(CLOSED, CLOSED_OWN, v)


def _body(v, f, low, high_mat, m=(64, 36, 14), a=(150, 70, 24)):
    M = f.solid((v.pick(*m), v.pick(*a)))
    V, T = H.arrays(M)

    def sort(c, n):
        k = np.full(len(c), low, object)
        k[n[:, 2] > .9] = high_mat
        return k
    return V, T, H.faces(M, "HULL", sort, 40)


def _collar(f, r, mat="fender", s0=.02):
    """The rubber round her widest line, closed at her stern."""
    n = by(170, 90, 34)
    x = f.stern + (f.bow - f.stern) * np.sin(np.linspace(0, math.pi / 2, n // 2)) ** 1.0
    P = [(q, f.edge(min(q, f.bow - 1e-4)), f.top(q)) for q in x]
    P[-1] = (f.bow, 0.0, f.top(f.bow))
    y = P[0][1]
    aft = [(f.stern, t * y, P[0][2]) for t in np.linspace(.0, .85, 4)]
    half = [p for p in P[::max(1, len(P) // 26)][1:] if p[1] > .10]                                    # (two points at one place have no line through them)
    path = fair([*aft, *half, P[-1], *[(a, -b, c) for a, b, c in half[::-1]], *[(a, -b, c) for a, b, c in aft[::-1]]], n)
    return Hose(path, r)


def _loops(h, f, can, s0, s1, step, r=.011):
    """The line people in the water hold on to: bights under the collar, a float in each."""
    if light():
        return []
    n = max(2, int(round((s1 - s0) / step)))
    S = np.linspace(s0, s1, n + 1)
    out, way = [], []
    m = by(9, 5, 3)
    for a, b in zip(S[:-1], S[1:]):
        t = np.linspace(0, 1, m)[:-1]
        P, N = h.at(a + (b - a) * t, np.full(len(t), -35.0), .012)
        P = P - np.outer(.19 * 4 * t * (1 - t), [0, 0, 1.0])
        for p in P:                                                    # it lies against her side, not in it
            y = f.side(float(np.clip(p[0], f.stern + .02, f.bow - .02)), p[2]) + .025
            p[1] = np.sign(p[1]) * max(abs(p[1]), y) if abs(p[1]) > .12 else p[1]
        way.append(P)
        i = m // 2
        out.append(cyl("LINE FLOAT", "white", P[i] - [.05, 0, 0], P[i] + [.05, 0, 0], .026))
    way.append(h.at(S[-1:], -35.0, .012)[0])
    return [tube("GRAB LINE", "orange", np.concatenate(way), r, by(6, 4, 3))] + out


def _mould(can, x0, x1, angles, r=.018, mat="tube"):
    """The raised lines a moulded roof is stiffened with: along her, both sides, and round at each end."""
    n = by(60, 30, 8)
    out = [tube("MOULD LINE", mat, [can.at(x, a, .002)[0] for x in np.linspace(x0, x1, n)], r, by(8, 6, 4)) for q in angles for a in (q, 180 - q)]
    return out


def _under(f, k, x0=-3.4, x1=-1.2):
    """Her skeg, rubbing keel and the two bars along her bilge one can hold when she lies upside down."""
    X = f.S
    z = lambda x: f.under(x, 0)                                                                         # noqa: E731
    deep = f.Z(-.86)
    out = [slab("SKEG", "tube", [(X(x0), z(X(x0)) + .06), (X(x1), z(X(x1)) + .05), (X(x1), z(X(x1)) - .02), (X(x0) + .10, deep - .02), (X(x0) - .02, deep - .02)], -.05, .05, .02, .03)]
    q = np.linspace(X(-2.2), X(2.0), by(16, 9, 4))
    for s in (1, -1):
        P = [(x, s * (f.side(x, f.Z(-.40)) + .03), f.Z(-.40)) for x in q]
        out.append(F.outward(tube("BILGE BAR", "tube", P, .022, by(8, 5, 4))))
        if not light():
            out += [box("BILGE BLOCK", "tube", (.09, .07, .05), (x, s * (f.side(x, f.Z(-.40)) + .005), f.Z(-.40)), .01) for x in q[::by(3, 2, 2)]]
    return out


def _screw(v):
    """One propeller in a ring that turns with the helm."""
    x, y, z, r, top = v.spots[0]
    parts, moves = [], {}
    got, mv = F.propeller((x, y, z), r, 4, "screw", hand=1)
    parts += got
    moves.update(mv)
    ring_ = F.nozzle((x - .02, y, z), r * 1.10, r * .92)
    ring_ += [cyl("RUDDER STOCK", "steel", (x - .02, 0, z + r * 1.05), (x - .02, 0, max(top + .25, z + r * 1.3)), .035), slab("RUDDER", "tube", [(x - .30 * r, z - r), (x - 1.35 * r, z - .9 * r), (x - 1.25 * r, z + r), (x - .30 * r, z + r)], -.018, .018, .014, .05)]
    for p in ring_:
        p.node = "steering_ring"
    moves["steering_ring"] = Move((x + .02, 0, z), (0, 0, 1), "turn", -35, 35, title="Steering ring")
    parts += ring_ + [cyl("SHAFT TUBE", "tube", (x + .28 * r, 0, z), (x + 3.0 * r, 0, z + .04), .20 * r + .02)]
    return Model(parts, moves=moves)


# --------------------------------------------------------------------------------------------- the closed lifeboat
def _high(v):
    """How many times as high as drawn: standing height changes less than her length."""
    return float(np.interp(v.length, (5.0, 8.6, 12.0, 15.0), (.93, 1.0, 1.22, 1.38)))


def _tower(can, x, k, style, parts, moves, mat="tube"):
    """Where the helmsman looks out: a small house of glass, or one clear dome."""
    z = can.z(x)
    if style == "dome":
        n, m = by(24, 14, 8), by(7, 4, 2)
        parts += [cyl("DOME COAMING", mat, (x, 0, z - .20), (x, 0, z + .10), .36), cyl("DOME RING", "black", (x, 0, z + .09), (x, 0, z + .125), .375)]
        a = np.linspace(0, math.pi / 2, m + 1)
        parts.append(F.outward(revolve("DOME", "clear", [(.33 * math.cos(t), .12 + .34 * math.sin(t)) for t in a[:-1]] + [(.0, .46)], n, "z", 60)).moved(t=(x, 0, z)))
        if not light():
            parts.append(cyl("DOME DARK", "dark", (x, 0, z + .02), (x, 0, z + .112), .33))
        return z + .46
    l, w, h = .62 * min(1.25, .8 + .2 * k), .50 * min(1.3, .7 + .3 * k), .62
    m = lambda f, a, b: tuple(K.mirrored([(x + f, b * .55), (x + f - .16, b), (x + a, b)]))              # noqa: E731
    c = K.House([Ring(z - .30, m(l + .04, -l - .04, w + .05)), Ring(z + .16, m(l, -l, w)), Ring(z + h, m(l - .17, -l + .06, w - .07))], .09, .04, mat=mat, roof=mat)
    c.drop = .02
    kw = dict(rim=.028, r=.05, stand=.012)
    c.panes(1, 5, 1, .06, h - .24, .05, **kw)
    for i in (0, 4):
        c.panes(1, i, 1, .06, h - .24, .04, **kw)
    for i in (1, 3):
        c.panes(1, i, 2, .06, h - .24, .08, .08, **kw)
    c.panes(1, 2, 1, .06, h - .24, .10, **kw)
    parts += c.parts()
    crown = K.House([Ring(z + h - .01, m(l - .13, -l + .02, w - .035)), Ring(z + h + .035, m(l - .12, -l + .01, w - .025)), Ring(z + h + .075, m(l - .26, -l + .14, w - .15))], .10)
    parts.append(part("ROOF", mat, *H.arrays(crown._solid()), 40))
    return z + h + .075


def _lifeboat(v):
    f = _closed_form(v)
    k, S, hi = f.k, f.S, _high(v)
    low = "white" if v.lower == "white" else "tube"
    V, T, parts = _body(v, f, low, "tube")
    moves, lamps = {}, []
    can = canopy(f, hi)
    parts.append(can.skin("CANOPY", "tube", by(84, 44, 16), by(45, 25, 11)))
    h = _collar(f, .062 * min(1.4, k + .1))
    parts.append(_round(h, "COLLAR", "fender", by(14, 9, 5)))
    parts += _under(f, k)
    big = v.length > 7.4
    tx = S(-2.55)
    top = _tower(can, tx, k, v.tower, parts, moves)
    # hooks fore and aft, standing in a dark well of the roof
    for x, turn in ((S(HOOKS[1]), 0), (S(HOOKS[0]), 180)):
        z = can.z(x)
        q = can.place(x, 90, 1)
        if not light():
            parts += K.patch(q, soft([(-.30, -.22), (.30, -.22), (.30, .22), (-.30, .22)], .09, 4), "black", .012, "HOOK WELL", FINE())
        parts += release_hook((x, 0, z - .06), turn, 1.25 if k < 1.3 else 1.6)
    names = [(S(.75), 1), (S(-.75) if big else S(.75), -1)]
    dw, dh = .74, .90 * min(1.30, hi)
    for n, (x, s) in zip("ps", names):
        parts += door(can.place(x, 46, s), dw, dh, "tube", (-.20, .10, .20, .34), "door_" + n, moves, "Side door", left=s > 0)
    if big:                                                                                             # larger ones have two a side
        for n, (x, s) in zip("ps", ((S(-1.05), 1), (S(1.05), -1))):
            parts += door(can.place(x, 46, s), dw, dh, "tube", (-.20, .10, .20, .34), f"door_{n}_aft" if s > 0 else f"door_{n}_fore", moves, "Side door", left=s > 0)
    x = S(2.12)
    parts += door(can.place(x, 90, 1), .62, .62, "tube", None, "hatch_top", moves, "Roof hatch", dogs=False)
    q = lambda s, t: _stern(can, f, s, t - .10 * hi)                                                    # noqa: E731
    parts += door(q, .56 * min(1.3, k), .60, "tube", (-.14, -.06, .14, .16), "door_stern", moves, "Stern hatch", left=True, dogs=False)
    if light():
        lamps.append(F.nav(parts, "position", "round_white", (tx - .35, 0, top + .28), d=.06, h=.08, function="mast"))
        return Model(parts, (V, T), lamps, moves)
    parts += _loops(h, f, can, .62, h.L - .62, .78)
    parts += _mould(can, S(-3.3), S(2.9), (31, 71), .018) + [_out(grid("ROOF GRIT", "grit", E([[can.at(S(x), 90 + q, .004)[0] for q in np.linspace(-13, 13, 5)] for x in np.linspace(a, b, by(12, 6, 3))]), by(12, 6, 3), 5, 60), (0, 0, 1)) for a, b in ((-.45, .85), (1.40, 1.78), (2.48, 2.95))]
    # portholes along the side, rails on the roof, tapes
    for s in (1, -1):
        for x in ((-1.95, 1.9) if big else (-1.2, 2.0)) if s > 0 else ((-1.9, 2.2) if big else (-1.2, 2.0)):
            q = can.place(S(x), 48, s)
            o = soft([(-.17, -.12), (.17, -.12), (.17, .12), (-.17, .12)], .09, by(5, 3, 1))
            parts += K.patch(q, o, "dark", .003, "PORT PANE", FINE()) + K.patch(q, o, "glass", .006, "PORT PANE", FINE()) + [ring(q, o, .016, "black", .006, "PORT SEAL")]
        a = 66
        P = [can.at(S(x), a if s > 0 else 180 - a, d)[0] for x, d in ((-1.75, 0), (-1.70, .10), (-1.0, .10), (0, .10), (1.0, .10), (1.62, .10), (1.67, 0))]
        parts.append(tube("ROOF RAIL", "rail", F._soft(P, .05), .016, by(9, 6, 4)))
        parts += [tube("ROOF RAIL POST", "rail", [can.at(S(x), a if s > 0 else 180 - a, d)[0] for d in (0, .10)], .012, by(8, 5, 4)) for x in (-1.0, -.35, .35, 1.0)]
        P = [can.at(S(x), 24 if s > 0 else 156, d)[0] for x, d in ((2.85, 0), (2.9, .07), (3.4, .07), (3.45, 0))]
        parts += [tube("GRAB RAIL", "rail", F._soft(P, .04), .013, by(9, 6, 4))] if big else []                                          # (a short boat has no room for it beside her name)
        parts += lettered(v.name, .17 * k, can.place(S(2.10), 14, s), "black", off=.004)
    spots = [(S(x), a, s, .34, "-") for s in (1, -1) for x, a in ((-3.1, 20), (-1.9, 20), (3.45, 12), (.65, 14), (-.1, 78))]
    parts += tapes(can, spots + [(S(1.12), 90, 1, .62, "+"), (S(-.95), 90, 1, .62, "+")])
    if v.spray == "yes":                                                                                # pipes that keep her wet in burning oil
        for a in (56, 124):
            P = [can.at(S(x), a, .055)[0] for x in np.linspace(-3.1, 2.9, 14)]
            parts.append(tube("SPRAY PIPE", "steel", fair(P, by(50, 26, 8)), .014, by(8, 5, 4)))
            parts += [cyl("SPRAY HEAD", "bronze", can.at(S(x), a, .055)[0], can.at(S(x), a, .10)[0], .018) for x in np.linspace(-2.9, 2.7, 9)]
        for x in (-3.1, 2.9):
            parts.append(tube("SPRAY PIPE", "steel", fair([can.at(S(x), a, .055)[0] for a in np.linspace(56, 124, 7)], by(14, 9, 4)), .014, by(8, 5, 4)))
    # aft: the exhaust, vents, the lamp on its stick, a boarding ladder's bracket
    parts += K.mushroom((S(-.95), .30, can.z(S(-.95), .30) - .02), .055, .16, "tube") + K.mushroom((S(.30), -.30, can.z(S(.30), .30) - .02), .055, .16, "tube")
    parts += [cyl("EXHAUST", "steel", (f.stern + .06, -.24 * k, f.Z(.34)), (f.stern - .07, -.24 * k, f.Z(.33)), .045), pipe("LAMP STICK", "tube", [(tx - .30, 0, top - .03), (tx - .36, 0, top + .24)], .014)]
    lamps.append(F.nav(parts, "position", "round_white", (tx - .36, 0, top + .28), d=.06, h=.08, function="mast"))
    if v.hatch == "open":
        x = S(2.12)
        parts += crew((x, 0, can.z(x) - 1.02), 12, "POINTING", 2, 1.76)
    return Model(parts, (V, T), lamps, moves)


def _egg_far(v, f, high):
    can = canopy(f, high)
    return [can.skin("CANOPY", "tube", 9, 6)]


# --------------------------------------------------------------------------------------------- the one that falls free
FREE = Plan((
    H.Line(((-3.62, .0, -.40), (-2.8, .0, -.74), (-1.4, .0, -.84), (.6, .0, -.82), (2.1, .0, -.66), (3.1, .0, -.38), (3.78, .0, -.02), (4.10, .0, .22)), .03, 3),
    H.Line(((-3.66, .66, -.02), (-2.8, .88, -.36), (-1.4, 1.00, -.44), (.6, .98, -.42), (2.1, .76, -.26), (3.1, .43, -.02), (3.78, .14, .22), (4.13, .0, .36)), .04, 3),
    H.Line(((-3.70, 1.02, .50), (-2.8, 1.23, .50), (-1.4, 1.33, .50), (.6, 1.29, .50), (2.1, 1.04, .50), (3.1, .64, .50), (3.78, .24, .49), (4.16, .0, .48)))),
    .50, fine=(16, 40), main=(-.5, .5), spots={"prop": ((-3.34, .0, -.50, .29, -.20),)})
FREE_OWN = {"over": (.34, .05), "wide": 2.8, "lean": .20, "power": .56,
            "side": ((-3.69, 0), (-3.70, .55), (-3.66, 1.10), (-3.46, 1.52), (-3.0, 1.70), (-2.3, 1.72), (-1.5, 1.60), (-.4, 1.36), (1.0, 1.12), (2.2, .84), (3.1, .55), (3.75, .27), (4.08, .08), (4.15, 0))}


def _free_form(v):
    return Egg(FREE, FREE_OWN, v)


def _free_fall(v):
    """Long and pointed, a high stern with the helmsman's windows in it and the door one goes in by."""
    f = _free_form(v)
    k, S, hi = f.k, f.S, _high(v)
    V, T, parts = _body(v, f, "tube", "tube")
    moves, lamps = {}, []
    can = canopy(f, hi)
    parts.append(can.skin("CANOPY", "tube", by(90, 46, 16), by(45, 25, 11)))
    parts += _under(f, k, -2.9, -1.0)
    # the band round her widest line: hard, so that it takes the ramp's rollers
    h = _collar(f, .040 * min(1.4, k + .1))
    parts.append(_round(h, "COLLAR", "tube", by(12, 8, 5)))
    # the helmsman's cupola far aft
    x = S(-2.42)
    z = can.z(x)
    l, w, e = .60 * min(1.3, k + .1), .60 * min(1.3, k + .1), .46
    m = lambda fr, a, b: tuple(K.mirrored([(x + fr, b * .58), (x + fr - .20, b), (x + a, b)]))          # noqa: E731
    c = K.House([Ring(z - .42, m(l + .42, -l - .12, w + .10)), Ring(z + .02, m(l + .22, -l - .04, w + .02)), Ring(z + e, m(l - .10, -l + .04, w - .10))], .12, .04, mat="tube", roof="tube")
    c.drop = .02
    kw = dict(rim=.030, r=.06, stand=.012)
    c.panes(1, 5, 1, .08, e - .02, .07, **kw)
    for i in (0, 4):
        c.panes(1, i, 1, .08, e - .02, .06, **kw)
    for i in (1, 3):
        c.panes(1, i, 2, .08, e - .06, .12, .10, **kw)
    parts += c.parts()
    crown = K.House([Ring(z + e - .012, m(l - .08, -l + .02, w - .08)), Ring(z + e + .045, m(l - .08, -l + .02, w - .08)), Ring(z + e + .10, m(l - .28, -l + .20, w - .26))], .13)
    parts.append(part("ROOF", "tube", *H.arrays(crown._solid()), 45))
    top = z + e + .10
    # the door in the stern
    ys = f.edge(f.stern + .01)
    q = lambda s, t: _stern(can, f, s, t)                                                               # noqa: E731
    parts += door(q, .72, 1.10 * min(1.2, hi), "tube", (-.18, .12, .18, .38), "door_stern", moves, "Stern door", left=True)
    parts += door(can.place(S(.55), 90, 1), .62, .62, "tube", None, "hatch_top", moves, "Roof hatch", dogs=False)
    lamps.append(F.nav(parts, "position", "round_white", (x - .28, 0, top + .20), d=.06, h=.08, function="mast"))
    if light():
        return Model(parts, (V, T), lamps, moves)
    parts.append(pipe("LAMP STICK", "tube", [(x - .28, 0, top - .03), (x - .28, 0, top + .16)], .014))
    parts += _loops(h, f, can, .9, h.L - .9, .85) + _mould(can, S(-2.9), S(3.0), (27, 72), .018)
    for sgn in (1, -1):
        g = c.wall(1, 5)
        u = g.w * (.5 + sgn * .10)
        parts += wiper_on(g, (u, .045), (u + sgn * .14, (e + .06) / 2), e - .26) if close() else []
    z = f.top(f.stern)
    parts += [slab("STERN STEP", "tube", [(f.stern - .30, z - .02), (f.stern + .05, z - .10), (f.stern + .05, z + .02), (f.stern - .30, z + .02)], -.52, .52, .015, .02), _out(grid("STERN GRIT", "grit", E([[(f.stern - q, y, z + .024) for y in (-.46, .46)] for q in (.27, .02)]), 2, 2, 30), (0, 0, 1))]
    for s in (1, -1):
        for x0 in (-1.35, -.35, .75):
            g = can.place(S(x0), 40, s)
            o = soft([(-.15, -.10), (.15, -.10), (.15, .10), (-.15, .10)], .08, by(5, 3, 1))
            parts += K.patch(g, o, "dark", .003, "PORT PANE", FINE()) + K.patch(g, o, "glass", .006, "PORT PANE", FINE()) + [ring(g, o, .015, "black", .006, "PORT SEAL")]
        P = [can.at(S(x0), 62 if s > 0 else 118, d)[0] for x0, d in ((-1.20, 0), (-1.14, .09), (-.4, .09), (.5, .09), (1.5, .09), (2.02, .09), (2.08, 0))]
        parts.append(tube("ROOF RAIL", "rail", F._soft(P, .05), .016, by(9, 6, 4)))
        parts += [tube("ROOF RAIL POST", "rail", [can.at(S(x0), 62 if s > 0 else 118, d)[0] for d in (0, .09)], .012, by(8, 5, 4)) for x0 in (-.5, .2, .9, 1.5)]
        parts += lettered(v.name, .17 * k, can.place(S(1.35), 15, s), "black", off=.004)
        # what she slides on: a bar along her, low at her side
        t = np.linspace(S(-2.9), S(1.9), by(24, 14, 4))
        parts.append(F.outward(kit.bar("SLIDE BAR", "alu", [(a, s * f.side(a, f.Z(-.12)), f.Z(-.12)) for a in t], [(-.02, -.045), (.055, -.035), (.055, .035), (-.02, .045)], up=(0, s, 0))))
        # she is lifted back up by four lugs
        for x0 in (-2.7, 2.35):
            p, n = can.at(S(x0), 14 if s > 0 else 166)
            parts += [slab("LIFTING LUG", "steel", [(p[0] - .08, p[2] - .10), (p[0] + .08, p[2] - .10), (p[0] + .05, p[2] + .12), (p[0] - .05, p[2] + .12)], p[1] + s * .0, p[1] + s * .035, .006, .02), cyl("LIFTING PIN", "alu", (p[0], p[1] - s * .01, p[2] + .06), (p[0], p[1] + s * .05, p[2] + .06), .026)]
    parts += tapes(can, [(S(x0), a, s, .34, "-") for s in (1, -1) for x0, a in ((-2.9, 20), (-1.9, 20), (-.2, 18), (2.3, 20), (2.9, 24))] + [(S(1.45), 90, 1, .60, "+"), (S(-.85), 90, 1, .60, "+")])
    x = f.stern
    parts += [cyl("RELEASE HOOK", "steel", (x - .02, 0, f.Z(.10)), (x - .16, 0, f.Z(.10)), .05), slab("RELEASE JAW", "steel", [(x - .10, f.Z(.10) - .10), (x - .02, f.Z(.10) - .10), (x - .02, f.Z(.10) + .10), (x - .10, f.Z(.10) + .10)], -.10, .10, .01, .02), cyl("EXHAUST", "steel", (x + .06, -.5 * k, f.Z(.30)), (x - .05, -.5 * k, f.Z(.29)), .04)]
    parts.append(pipe("STERN RAIL", "rail", [(x + .02, .55 * ys / 1.0, f.top(x) + .30), (x - .07, .55 * ys, f.top(x) + .34), (x - .07, .55 * ys, f.top(x) + .95), (x + .02, .55 * ys, f.top(x) + .99)], .014, soft=.05))
    return Model(parts, (V, T), lamps, moves)


def _stern(can, f, s, t):
    """A place on her stern: ``s`` to the right as one looks at it from aft, ``t`` up from the middle of the door."""
    z = f.top(f.stern) + .62 * can.h.max() / 1.72 + t
    # her outline aft: the least x at that height
    P = np.column_stack([can.x, can.z0 + can.h])
    i = np.arange(len(P))[: int(np.argmax(P[:, 1])) + 1]
    x = float(np.interp(z, P[i, 1], P[i, 0]))
    d = float(np.interp(z + .05, P[i, 1], P[i, 0])) - float(np.interp(z - .05, P[i, 1], P[i, 0]))
    n = E([-.1, 0, d])
    return E([x, -s, z]), n / np.linalg.norm(n)


SHIPS = (5, 15.5)


def _extent(own, form_, high):
    def of(v):
        f = form_(v)
        return f.stern - own["over"][0] - .05, f.bow + own["over"][1], f.whole / 2 + .03, f.top(0) + high * _high(v), f.draught + .05
    return of


ASKS = ("length", "beam", "depth", "draught", "name", "port", "busy")
# (``family`` "tube": like a rubber boat's, her name lies on a skin that is no part of the body that floats)
MODULES = (
    Hull("lifeboat_closed_hull", "Closed lifeboat", _lifeboat, version=2, family="tube", form=_closed_form, ships=SHIPS, weight=0, asks=ASKS, size=lambda v: (v.length, v.beam, v.depth), extent=_extent(CLOSED_OWN, _closed_form, 2.65), distant=lambda v: _egg_far(v, _closed_form(v), _high(v)),
         fields=(pick("tower", "Where the helmsman looks out", (("cupola", "A small house of glass"), ("dome", "A clear dome", .6)), "Hull"), pick("lower", "Below the collar", (("orange", "In her colour"), ("white", "White", .5)), "Hull"),
                 pick("spray", "Pipes that keep her wet in a fire", (("no", "No"), ("yes", "Yes", .4)), "Hull"), pick("hatch", "Roof hatch", (("shut", "Shut"), ("open", "Somebody looks out", .3)), "Hull"))),
    Hull("lifeboat_free_fall_hull", "Lifeboat that falls free", _free_fall, version=2, family="tube", form=_free_form, ships=SHIPS, weight=0, asks=ASKS, size=lambda v: (v.length, v.beam, v.depth), extent=_extent(FREE_OWN, _free_form, 2.6), distant=lambda v: _egg_far(v, _free_form(v), _high(v))),
    Drive("lifeboat_screw", "One propeller in a steering ring", _screw, weight=0, asks=("spots",), what="prop", count=lambda v: 1, rooms=lambda v: tuple((x - 1.5 * r, x + 3.0 * r, y - 1.15 * r, y + 1.15 * r, z - 1.15 * r, max(t + .28, z + 1.35 * r)) for x, y, z, r, t in v.spots), mass=lambda v: .12, ships=SHIPS,
          high=lambda v: .01),
)
