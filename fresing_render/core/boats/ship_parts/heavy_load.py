"""A jacket for a platform, lying on a heavy transport ship (task 0890b): four legs, braces on every side; under it steel beams on timber, tubes welded from
its legs to the deck so that it stays there at sea, posts it was guided by when she came up under it."""
import math

import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part
from ..model import Model
from ..ship_frame import Load, Number

E = np.array
G = "Load"
CRIB = 1.45                                                             # timber and beam under a leg


def _sizes(v):
    """Length, breadth at its foot and at its head, the legs' radius, how many bays."""
    L = min(v.long, v.bed - 6)
    a = min(v.across, v.wide - 5.0)
    return L, a, .52 * a, max(.45, .034 * a), max(3, round(L / (.80 * a)))


def _jacket(v):
    L, a, b, r, n = _sizes(v)
    n8 = 6 if K.light() else 18 if v.close else 12
    z0 = .06 + CRIB + r
    half = lambda x: a / 2 + (b - a) / 2 * (x + L / 2) / L              # noqa: E731  (its foot lies aft)

    def leg(x, s, t):
        h = half(x)
        return E([x, s * h, z0 + (0 if t < 0 else 2 * h)])
    # bays that grow shorter towards its head
    q = np.cumsum([0, *[1.0 * .86 ** k for k in range(n)]])
    X = -L / 2 + 3 + q / q[-1] * (L - 7)
    parts = []
    corner = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    paint = X[-2]                                                        # its head is painted, the rest is bare steel
    for s, t in corner:
        parts += [PL.tube("JACKET LEG", "rusty", [leg(-L / 2, s, t), leg(paint, s, t)], r, n8), PL.tube("JACKET LEG", "yellow", [leg(paint, s, t), leg(L / 2, s, t)], r, n8)]
        if not K.light():
            for x in X:                                                  # thicker where the braces meet it
                parts.append(PL.tube("JACKET NODE", "yellow" if x > paint - .1 else "rusty", [leg(x - 1.5 * r - .5, s, t), leg(x + 1.5 * r + .5, s, t)], r * 1.07, n8))
            parts.append(PL.cyl("JACKET LEG INSIDE", "dark", leg(L / 2 - .3, s, t), leg(L / 2 + .01, s, t), r * .9, n8))
            parts += [PL.slab("LIFTING EYE", "yellow", L / 2 - 2.6, L / 2 - 1.2, s * half(L / 2) - .06, s * half(L / 2) + .06, leg(L / 2, s, t)[2] + r - .1, leg(L / 2, s, t)[2] + r + 1.0, .02)] if t > 0 else []
    face = [(0, 1), (1, 2), (2, 3), (3, 0)]
    k5 = 4 if K.light() else 10
    for i, x in enumerate(X):
        m = "yellow" if x > paint - .1 else "rusty"
        for p, o in face:
            parts.append(PL.tube("JACKET BRACE", m, [leg(x, *corner[p]), leg(x, *corner[o])], .42 * r, k5))
        if i in (0, len(X) - 1) and not K.light():
            parts += [PL.tube("JACKET BRACE", m, [leg(x, *corner[p]), leg(x, *corner[p + 2])], .36 * r, k5) for p in (0, 1)]
        if i + 1 < len(X):
            for p, o in face:
                y = X[i + 1]
                A, B, C, D = leg(x, *corner[p]), leg(y, *corner[o]), leg(x, *corner[o]), leg(y, *corner[p])
                parts += [PL.tube("JACKET BRACE", m if x > paint - .1 else "rusty", [A, B], .46 * r, k5), PL.tube("JACKET BRACE", m if x > paint - .1 else "rusty", [C, D], .46 * r, k5)]
                if not K.light():
                    # blocks of zinc along the braces below the water line it will have
                    for g in (.22, .36, .64, .78) if x < paint - .1 else ():
                        for P, Q in ((A, B), (C, D)):
                            d = (Q - P) / np.linalg.norm(Q - P)
                            c = P + (Q - P) * g + E([0, 0, .0])
                            side = np.cross(d, [0, 0, 1.0])
                            side /= max(1e-6, np.linalg.norm(side))
                            up = np.cross(side, d) * (.46 * r + .20)
                            parts.append(PL.tube("JACKET ANODE", "anode", [c + up - d * .8, c + up + d * .8], .11, 4))
                            parts += [] if PL.plain() else [PL.tube("ANODE FOOT", "anode", [c + d * g_ + up * .6, c + d * g_ + up], .035, 5) for g_ in (-.55, .55)]
    if not K.light():                                                   # pile sleeves at its foot, plates it will stand on
        for s, t in corner:
            c = leg(-L / 2 + 2.6, s, t)
            for g in (-1, 1):
                o = E([0, s * (1.9 * r + .5) if g > 0 else 0, t * (1.9 * r + .5) if g < 0 else 0]) * 1.0
                if t < 0 and g < 0:
                    continue
                parts += [PL.tube("PILE SLEEVE", "rusty", [c + o - [2.4, 0, 0], c + o + [2.2, 0, 0]], .82 * r, n8), PL.cyl("PILE SLEEVE INSIDE", "dark", c + o - [2.42, 0, 0], c + o - [2.3, 0, 0], .72 * r, n8)]
                parts += [PL.tube("PILE SLEEVE STAY", "rusty", [c + [q, 0, 0], c + o + [q, 0, 0]], .3 * r, 6) for q in (-1.5, 1.5)]
        # a walkway and a ladder on the painted head
        zt = leg(L / 2, 1, 1)[2] + r
        parts += [PL.slab("JACKET WALKWAY", "grating" if False else "gear", X[-2], X[-1], half(X[-1]) + r - .1, half(X[-1]) + r + 1.0, z0 + half(X[-1]), z0 + half(X[-1]) + .08, 0)]
        del zt
    # ---- what it lies on, and what holds it
    lo = [x for x in X] if len(X) < 7 else list(X[::2])
    for x in lo:
        h = half(x)
        w = h + 2.4
        if K.light():
            parts.append(PL.slab("CRIBBING", "gear", x - .6, x + .6, -w, w, .06, .06 + CRIB, 0))
            continue
        for y0 in np.arange(-w, w - .1, 2.4):                            # timber under the beam
            parts.append(PL.slab("TIMBER", "timber", x - 1.1, x + 1.1, y0 + .06, min(w, y0 + 2.3), .06, .06 + .32, .015))
        z = .38
        t1, t2 = .06, .06 + CRIB - .10
        parts += [PL.slab("CRIB BEAM", "gear", x - .55, x + .55, -w, w, a_, b_, 0) for a_, b_ in ((z, z + .06), (t2 - .06, t2))] + [PL.slab("CRIB BEAM", "gear", x + g - .03, x + g + .03, -w + .04, w - .04, z + .05, t2 - .05, 0) for g in (-.30, .30)]
        parts += [PL.slab("CRIB RIB", "gear", x - .52, x + .52, y - .02, y + .02, z + .05, t2 - .05, 0) for y in np.arange(-w + .5, w, 1.3)]
        del t1
        for s in (-1, 1):                                                # saddles, stays welded to the deck both ways
            c = leg(x, s, -1)
            for g in (-.42, .42):
                P = [(s * (h - 1.35 * r), t2 - .02), (s * (h + 1.35 * r), t2 - .02), *[(s * (h + 1.12 * r * math.cos(q)), c[2] + 1.12 * r * math.sin(q)) for q in np.linspace(-.35, -math.pi + .35, 9)]]
                from ..cabin import ccw
                import manifold3d as m3
                V, T = K.arrays(m3.CrossSection([ccw(P)]).extrude(.08).rotate([90, 0, 90]).translate([x + g, 0, 0]))
                parts.append(part("SADDLE", "gear", V, T, 30))
            for d, e in ((1, .0), (-1, .0)):
                foot = E([x + d * 3.4, s * (h + e), .10])
                parts += [PL.tube("SEA FASTENING", "band", [foot, c + [d * 1.1, 0, -.5 * r]], .29, 16), PL.slab("DOUBLER", "gear", foot[0] - .75, foot[0] + .75, foot[1] - .60, foot[1] + .60, .055, .10, 0)]
            foot = E([x + .95, s * (h + 3.4), .10])
            if abs(foot[1]) < v.wide / 2 - .2:
                parts += [PL.tube("SEA FASTENING", "band", [foot, c + [.95, s * .7 * r, .3 * r]], .29, 16), PL.slab("DOUBLER", "gear", foot[0] - .60, foot[0] + .60, foot[1] - .75, foot[1] + .75, .055, .10, 0)]
    if not K.light():
        for x, y in zip(lo, lo[1:]):                                     # wires crossed between the beams, a turnbuckle in each, down to eyes on the deck
            m = (x + y) / 2
            for s in (-1, 1):
                for g in (-1, 1):
                    top_ = leg(m + g * 1.2, s, -1) + [0, s * .8 * r, .6 * r]
                    foot = E([m - g * 2.6, s * min(half(m) + r + 2.2, v.wide / 2 - .3), .12])
                    q = foot + (top_ - foot) * .22
                    parts += [PL.tube("LASHING", "steel", [foot, top_], .032, 6), PL.tube("TURNBUCKLE", "gear", [q, q + (top_ - foot) * .12], .075, 8), PL.slab("LASHING EYE", "gear", foot[0] - .22, foot[0] + .22, foot[1] - .03, foot[1] + .03, .05, .34, .01)]
                if PL.plain():
                    continue
                round_ = np.linspace(.2 - math.pi / 2, math.pi * 1.45, 12)
                parts += [PL.tube("LASHING", "steel", [leg(m + g * 1.2, s, -1) + [0, s * (r + .03) * math.cos(t), (r + .03) * math.sin(t)] for t in round_], .035, 5) for g in (-1, 1)]
        for s in (-1, 1):                                                # guide posts beside its foot
            for x in (X[0] - .5, X[1] + 2.0):
                y = s * min(half(x) + r + 1.6 + .8, v.wide / 2 - 1.2)
                parts += [PL.cyl("GUIDE POST", "crane", (x, y, .06), (x, y, 9.5), .55, 24), PL.cyl("GUIDE POST", "band", (x, y, 9.5), (x, y, 10.1), .55, 24, r2=.2)] + [part("GUIDE POST FIN", "crane", *K.arrays(_fin(x, y, g)), 30) for g in range(4)]
                parts.append(PL.cyl("GUIDE POST FENDER", "rubber", (x, y, 6.6), (x, y, 8.6), .72, 24))
    return PL.trimmed(Model([p for p in S._joined(parts)]))


def _fin(x, y, g):
    import manifold3d as m3
    return m3.CrossSection([[(.5, 0), (1.7, 0), (.5, 3.0)]]).extrude(.08).rotate([90, 0, 0]).translate([0, .04, 0]).rotate([0, 0, 90 * g + 45]).translate([x, y, .06])


def _rooms(v):
    L, a, b, r, _n = _sizes(v)
    w = min(v.wide / 2, a / 2 + r + 4.4)
    return ((-L / 2 - 1.0, L / 2 + .8, -w, w, 0, .06 + CRIB + 2 * r + 1.2 + 2 * r), (-L / 2 - 1.0, L / 2 + .8, -max(a / 2 + 3 * r + .8, w), max(a / 2 + 3 * r + .8, w), 1.1, .06 + CRIB + a + 6 * r + 1.6))


MODULE = Load("jacket", "Jacket of a platform, lying down", _jacket, normal=2.4, asks=("bed", "wide"), weight=0, ships=(130, 300), size=lambda v: (_sizes(v)[0] + 2, _sizes(v)[1] + 6, _sizes(v)[1] + 8 * _sizes(v)[3]), rooms=_rooms, far="rusty",
              mass=lambda v: 2.7 * _sizes(v)[0] * _sizes(v)[1] * _sizes(v)[3], high=lambda v: .45 * _sizes(v)[1], close=True,
              fields=(Number("long", "Length", 20, 160, .5, "m", True, G), Number("across", "Breadth of its foot", 10, 40, .5, "m", True, G)), auto={"long": lambda f: float(min(.60 * f["bed"], 110)), "across": lambda f: float(np.clip(.62 * f["wide"], 12, 32))})

