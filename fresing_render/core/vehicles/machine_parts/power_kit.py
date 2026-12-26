"""What generators, compressors, light towers and concrete pumps are made with (task 0891g): sheet-metal leaves that open, a diesel with all one sees of it, a
control panel, sockets, a towing bar with its jockey wheel, a road wheel.

No modules here. Everything is drawn in the machine's own metres, x forward, y left, z up; a function gives a list of parts.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, bar, circle, cross, m3, prism, rbox, solid
from ..machines import bent

ROUND = m3.JoinType.Round


# --------------------------------------------------------------------------------------------- small shapes
def spun(name, mat, prof, at=(0, 0, 0), to=(0, 1, 0), n=None, angle=32):
    """A turned part: [(radius, along ``to``)], closed by itself, standing at ``at``."""
    t = K.unit(*to)
    u = K.unit(*np.cross([0, 0, 1.0] if abs(t[2]) < .9 else [1.0, 0, 0], t))
    return X.turned(name, mat, prof, n or pick(28, 12, 6), angle).moved(np.stack([u, t, np.cross(u, t)], 1), at)


def turned_solid(prof, n):
    """What a line [(radius, height)] from the axis back to the axis encloses, turned about z: a solid to cut with."""
    q = np.asarray(prof, float)
    return X.m3.CrossSection([q if (np.roll(q[:, 1], -1) * q[:, 0] - np.roll(q[:, 0], -1) * q[:, 1]).sum() > 0 else q[::-1]]).revolve(int(n))


def drum(name, mat, r, a, b, at, to, e=.006, n=None):
    """A round body from ``a`` to ``b`` along ``to``, its rims broken."""
    e = min(e, r * .4, abs(b - a) * .3) if X.near() else 0
    return spun(name, mat, [(0, a), (r - e, a), (r, a + e), (r, b - e), (r - e, b), (0, b)] if e else [(0, a), (r, a), (r, b), (0, b)], at, to, n)


def box(name, mat, x0, x1, y0, y1, z0, z1, r=.006, seg=None):
    return rbox(name, mat, (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), r if X.near() else 0, seg if seg is not None else pick(3 if r >= .010 else 2, 1, 0) if r else 0)


def rect(x0, x1, z0, z1, r=.012, n=None):
    return rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], r, n or pick(5, 2, 1))


def folded(name, mat, pts, r, t, y0, y1, frame=SIDE, bevel=0.0) -> list:
    """A sheet ``t`` thick along the line ``pts``, each corner folded with the radius ``r``."""
    P = np.asarray(bent([(*p, 0.0) for p in pts], r, pick(5, 2, 1)), float)[:, :2] if X.near() else np.asarray(pts, float)
    return [X.slab(name, mat, K._ccw(np.concatenate([P, X.shifted(P, t)[::-1]])), frame, y0, y1, bevel, seg=1)]


def hinge(x, y, z, s, long=.09, out=.010, mat="blackpaint") -> list:
    """A door's hinge on a side that looks to ``s``: its pin stands upright, half before the edge."""
    if not X.near():
        return []
    ps = [tube("HINGE", mat, [(x, y + s * out * .5, z - long / 2), (x, y + s * out * .5, z + long / 2)], out, pick(10, 6, 4))]
    for q in BOTH if K.close() else ():
        ps.append(rbox("HINGE", mat, (.034, .005, long * .86), (x + q * .024, y + s * .0025, z), 0, 0))
        for e in BOTH:
            ps += X.screw((x + q * .028, y + s * .005, z + e * long * .27), (0, s, 0), .007, washer=False)
    return ps


def handle(x, y, z, s, wide=.075, high=.115) -> list:
    """A paddle latch let into a door: its dish, the paddle, the lock."""
    if not X.near():
        return []
    ps = [X.slab("DOOR LATCH", "blackpaint", rect(x - wide / 2, x + wide / 2, z - high / 2, z + high / 2, .014, pick(4, 1, 1)), SIDE, *sorted((y - s * .006, y + s * .006)), pick(.003, 0, 0), seg=1)]
    ps += few(X.slab("DOOR LATCH", "dark", rect(x - wide * .36, x + wide * .36, z - high * .10, z + high * .40, .008, 3), SIDE, *sorted((y + s * .0055, y + s * .0065)), 0),
              X.slab("DOOR LATCH", "plastic", rect(x - wide * .33, x + wide * .33, z - high * .20, z + high * .22, .007, 3), SIDE, *sorted((y + s * .006, y + s * .013)), .003),
              drum("DOOR LOCK", "zinc", .009, 0, .004, (x, y + s * .006, z - high * .34), (0, s, 0), .001, 14))
    return ps


def rivets(P, to, d=.007, mat="zinc") -> list:
    return [p for q in P for p in X.screw(q, to, d, mat, washer=False)] if K.close() else []


def sign(kind, size, at, to) -> list:
    """A sticker on a wall."""
    return [K.laid(p, K.against(at, to)) for p in K.sticker(kind, size)] if X.near() else []


def slats(name, x0, x1, z0, z1, n, y, s, deep=.030, mat="blackpaint") -> list:
    """Bent slats in an opening of a side that looks to ``s``, the dark behind: rain runs off them."""
    ps = [X.slab(name, "dark", [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], SIDE, *sorted((y - s * deep, y - s * (deep - .002))), 0)]
    if not X.near():
        return ps
    k = pick(n, max(3, n // 3), 1)
    h = (z1 - z0) / k
    for i in range(k):
        z = z0 + h * i
        o = np.array([(-deep + .003, z + h * .78), (-.003, z + h * .12), (-.0005, z + h * .12), (-.0005, z + h * .24), (-deep + .003, z + h * .90)]) * [s, 1]
        ps.append(X.slab(name, mat, o, FRONT, x0, x1, 0).moved(t=(0, y, 0)))
    return ps


# --------------------------------------------------------------------------------------------- a door, a flap
def leaf(v0, L, H, t=.034, pocket=(), n=12, mat="body", s=1, latch=True, lines=(), inside="seal", hinges=(.14, .86), swing=1) -> list:
    """A door's leaf from its hinge's line at x = 0 to ``L``, its outside at y = 0 (it looks to ``s``), from z = 0 to ``H``: the sheet folded round its edge, the
    foam on its inside, louvres in ``pocket`` = (from, to along it; from, to up it) as shares."""
    del v0
    x0, x1 = .004, L - .004
    o = [(x0, .004), (x1, .004), (x1, H - .004), (x0, H - .004)]
    if not X.near():
        return [X.slab("DOOR", mat, o, SIDE, *sorted((0, -s * t)), 0)]
    e = .006
    M = X.cushion(o, .010, SIDE, *sorted((0, -s * t)), (e, 0) if s < 0 else (0, e), pick(5, 2, 1), pick(4, 1, 1))
    c = X.Curve(o, .010, SIDE, *sorted((0, -s * t)), (e, 0) if s < 0 else (0, e))
    out = []
    if pocket:
        a, b, lo, hi = pocket[0] * L, pocket[1] * L, pocket[2] * H, pocket[3] * H
        M = M - prism(cross(rect(a, b, lo, hi, .012)), SIDE, *sorted((-s * (t + .01), s * .1)))
        out += slats("LOUVRE", a - .001, b + .001, lo - .001, hi + .001, n, 0, s, t)
    for q in lines if K.close() else ():                              # pressed lines
        M = M - prism(cross(rect(.09 * L, .91 * L, q * H, q * H + .006, .002, 1)), SIDE, *sorted((-s * .002, s * .1)))
    out.append(X.true(solid("DOOR", mat, M, 32), c))
    out.append(X.slab("DOOR LINING", inside, rect(x0 + .03, x1 - .03, .034, H - .034, .012), SIDE, *sorted((-s * (t + .008), -s * (t - .002))), 0)) if not pocket else None
    if pocket:                                                        # the lining runs round the louvres
        M = cross(rect(x0 + .03, x1 - .03, .034, H - .034, .012)) - cross(rect(a - .012, b + .012, lo - .012, hi + .012, .012))
        out.append(solid("DOOR LINING", inside, prism(M, SIDE, *sorted((-s * (t + .008), -s * (t - .002)))), 40))
    for q in hinges:
        out += hinge(0.0, 0.0, q * H, s, min(.09, .3 * H))
    if latch:
        out += handle(L - .075, 0.0, H * .52, s)
    return [p for p in out if p is not None]


# --------------------------------------------------------------------------------------------- the engine
def engine(x, y, z, s=1.0, cyl=4, mat="greypaint", hot=1, fan=True) -> list:
    """A water-cooled diesel: ``x`` = its flywheel's face, the fan in front of it, ``z`` = its crankshaft, ``hot`` = the side of its exhaust. ``s`` 1 = 4 to 5 litres."""
    if not X.near():
        return []
    L = engine_long(s, cyl)
    b = lambda name, m, x0, x1, y0, y1, z0, z1, r=.008: box(name, m, x + x0, x + x1, y + y0 * s, y + y1 * s, z + z0 * s, z + z1 * s, r * s, pick(3 if r >= .010 else 2, 0, 0))      # noqa: E731
    h, out = hot, []
    P = lambda name, m, o, r, w0, w1, e: out.append(X.pressed(name, m, [(x + a, z + c * s) for a, c in o], [q * s for q in r], SIDE, y + w0 * s, y + w1 * s, e * s, pick(6, 1, 1), pick(3, 1, 1)))      # noqa: E731
    out += [b("ENGINE BLOCK", mat, 0, L, -.155, .155, -.10, .27), b("CYLINDER HEAD", mat, .012, L - .012, -.135, .135, .272, .385, .006)]
    P("OIL PAN", "blackpaint", [(.03, -.085), (.03, -.27), (.42 * L, -.27), (.60 * L, -.185), (L - .02, -.185), (L - .02, -.085)], [.01, .05, .09, .09, .04, .01], -.125, .125, .030)
    P("ROCKER COVER", "blackpaint", [(.03, .383), (L - .03, .383), (L - .03, .46), (L - .06 * s, .49), (.06 * s, .49), (.03, .46)], [.004, .004, .03, .03, .03, .03], -.095, .095, .026)
    out.append(drum("FLYWHEEL HOUSING", mat, .235 * s, -.09 * s, .004, (x, y, z), (1, 0, 0), .014 * s, pick(36, 14, 6)))
    # ---- in front: pulleys, belt, water pump, fan, the small generator
    xf = x + L
    out += [b("FRONT COVER", mat, L - .002, L + .030 * s, -.125, .125, -.08, .25, .012), drum("CRANK PULLEY", "castiron", .085 * s, 0, .05 * s, (xf + .025 * s, y, z), (1, 0, 0), .004, pick(28, 12, 6)), drum("FAN PULLEY", "castiron", .060 * s, 0, .05 * s, (xf + .025 * s, y, z + .27 * s), (1, 0, 0), .004, pick(24, 12, 6))]
    gy, gz = -h * .20 * s, .19 * s
    out += [drum("CHARGING GENERATOR", "alu", .064 * s, -.115 * s, .022 * s, (xf + .02 * s, y + gy, z + gz), (1, 0, 0), .010 * s, pick(24, 10, 6)), drum("BELT PULLEY", "castiron", .034 * s, .02 * s, .05 * s, (xf + .02 * s, y + gy, z + gz), (1, 0, 0), .003, pick(18, 10, 6)),
            box("GENERATOR BRACKET", "castiron", xf - .06 * s, xf + .02 * s, y - h * .13 * s, y + gy, z + gz - .09 * s, z + gz - .05 * s, 0)]
    if K.close():
        c = [((y, z), .085 * s), ((y + gy, z + gz), .034 * s), ((y, z + .27 * s), .060 * s)]
        out.append(belt("BELT", c, xf + .050 * s, .016 * s))
    if fan:
        xb = xf + .095 * s
        out.append(drum("FAN HUB", "plastic", .065 * s, -.02 * s, .03 * s, (xb, y, z + .27 * s), (1, 0, 0), .006, pick(20, 10, 6)))
        for i in range(pick(7, 5, 0)):
            a = 2 * math.pi * i / pick(7, 5, 1)
            c, q = math.cos(a), math.sin(a)
            R = np.array([[.5, .86, 0], [-.86 * c, .5 * c, -q], [-.86 * q, .5 * q, c]])
            p = X.slab("FAN", "plastic", rounded([(-.05 * s, .05 * s), (.05 * s, .05 * s), (.065 * s, .235 * s), (-.065 * s, .235 * s)], .02 * s, pick(3, 1, 1)), np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), -.003, .003, 0)
            out.append(p.moved(R, (xb + .005, y, z + .27 * s)))
    # ---- the hot side: manifold, turbo, its pipe up; the cold side: the intake, filters, injection
    ym = h * .165 * s
    out.append(tube("EXHAUST MANIFOLD", "castiron", [(x + .06 * s, y + h * .168 * s, z + .325 * s), (xf - .05 * s, y + h * .168 * s, z + .325 * s)], .036 * s, pick(14, 6, 4)))
    n = cyl
    for i in range(n) if K.close() else ():
        xi = x + L * (i + .5) / n
        out += [box("EXHAUST MANIFOLD", "castiron", xi - .032 * s, xi + .032 * s, y + h * .13 * s, y + h * .19 * s, z + .292 * s, z + .358 * s, .006), *X.screw((xi + .04 * s, y + h * .136 * s, z + .325 * s), (0, h, 0), .010, "castiron", washer=False)]
    xt = x + .42 * L
    out += [spun("TURBOCHARGER", "castiron", [(0, -.045 * s), (.055 * s, -.045 * s), (.080 * s, -.022 * s), (.080 * s, .012 * s), (.050 * s, .034 * s), (0, .034 * s)], (xt - .06 * s, y + h * .22 * s, z + .43 * s), (1, 0, 0), pick(26, 10, 6)),
            spun("TURBOCHARGER", "alu", [(0, -.030 * s), (.050 * s, -.030 * s), (.076 * s, -.012 * s), (.076 * s, .016 * s), (.045 * s, .040 * s), (0, .040 * s)], (xt + .07 * s, y + h * .22 * s, z + .43 * s), (1, 0, 0), pick(26, 10, 6)),
            tube("TURBOCHARGER", "castiron", [(xt - .05 * s, y + h * .22 * s, z + .43 * s), (xt + .06 * s, y + h * .22 * s, z + .43 * s)], .034 * s, pick(14, 8, 5)), tube("TURBO FOOT", "castiron", [(xt - .06 * s, y + h * .20 * s, z + .33 * s), (xt - .06 * s, y + h * .22 * s, z + .42 * s)], .030 * s, pick(12, 6, 4))]
    P("INTAKE", "alu", [(.06 * s, .29), (L - .05 * s, .29), (L - .05 * s, .365), (.06 * s, .365)], [.02, .02, .02, .02], *sorted((-h * .13, -h * .215)), .018)
    for k, (dx, r, long, m) in enumerate(((.20, .046, .15, "white"), (.36, .040, .13, "blackpaint"))):
        a = (x + dx * s, y - h * .205 * s, z + .20 * s)
        out += [drum("FILTER HEAD", "alu", r * 1.05 * s, -.002, .035 * s, a, (0, 0, 1), .004, pick(20, 8, 5)), box("FILTER HEAD", "alu", a[0] - .03 * s, a[0] + .03 * s, y - h * .15 * s, a[1], a[2] + .002, a[2] + .032 * s, 0),
                drum("OIL FILTER" if k == 0 else "FUEL FILTER", m, r * s, -long * s, 0, a, (0, 0, 1), .008 * s, pick(22, 8, 5))]
    out.append(drum("STARTER", "blackpaint", .048 * s, 0, .19 * s, (x + .002, y - h * .185 * s, z + .0 * s), (1, 0, 0), .008 * s, pick(20, 8, 5)))
    if K.close():
        out.append(drum("STARTER", "blackpaint", .026 * s, .02 * s, .13 * s, (x + .002, y - h * .185 * s, z + .070 * s), (1, 0, 0), .004, 16))
        rail_ = [(x + .10 * s, y - h * .15 * s, z + .41 * s), (xf - .08 * s, y - h * .15 * s, z + .41 * s)]
        out.append(tube("FUEL RAIL", "zinc", rail_, .012 * s, 10))
        for i in range(n):
            xi = x + L * (i + .5) / n
            out += [tube("INJECTOR", "zinc", [(xi, y - h * .105 * s, z + .385 * s), (xi, y - h * .105 * s, z + .435 * s)], .011 * s, 8), tube("FUEL PIPE", "zinc", bent([(xi - .02 * s, y - h * .15 * s, z + .415 * s), (xi - .02 * s, y - h * .15 * s, z + .465 * s), (xi, y - h * .105 * s, z + .465 * s), (xi, y - h * .105 * s, z + .43 * s)], .018 * s, 4), .0035, 6)]
            out += [drum("CORE PLUG", "zinc", .024 * s, 0, .003, (xi, y - h * .155 * s, z + .10 * s), (0, -h, 0), .001, 16)]
            out += [box("BLOCK RIB", mat, x + L * (i + 1) / n - .006 - (.01 if i == n - 1 else 0), x + L * (i + 1) / n + .006 - (.01 if i == n - 1 else 0), y - .163 * s, y + .163 * s, z - .07 * s, z + .24 * s, 0)]
            for e in BOTH:
                out += X.screw((xi, y + e * .101 * s, z + .393 * s), (0, 0, 1), .009, "zinc", washer=False)
        for i in range(10):
            a = 2 * math.pi * (i + .5) / 10
            out += X.screw((x - .008, y + .222 * s * math.cos(a), z + .222 * s * math.sin(a)), (1, 0, 0), .011, "zinc", washer=False)
        out += [drum("OIL CAP", "blackpaint", .030 * s, 0, .022, (x + L * .72, y, z + .489 * s), (0, 0, 1), .004, 20), tube("DIPSTICK", "zinc", [(x + L * .55, y - h * .165 * s, z - .05 * s), (x + L * .55, y - h * .18 * s, z + .24 * s)], .006, 6), tube("DIPSTICK", "signal", [(x + L * .55, y - h * .18 * s, z + .24 * s), (x + L * .55, y - h * .18 * s, z + .285 * s)], .010, 8),
                *K.hose([(x + .20 * s, y - h * .24 * s, z + .22 * s), (x + .27 * s, y - h * .27 * s, z + .26 * s), (x + .40 * s, y - h * .24 * s, z + .225 * s)], .007), tube("WATER HOSE", "hose", bent([(xf - .05 * s, y + .06 * s, z + .40 * s), (xf + .02 * s, y + .06 * s, z + .52 * s), (xf + .10 * s, y + .06 * s, z + .52 * s)], .05 * s, 6), .024 * s, 14)]
        out += [tube("WIRES", "plastic", bent([(x + .04 * s, y - h * .17 * s, z + .26 * s), (x + L * .5, y - h * .175 * s, z + .255 * s), (xf - .06 * s, y - h * .175 * s, z + .24 * s)], .03, 4), .010, 8)]
    return out


def engine_long(s, cyl) -> float:
    return (.135 * cyl + .07) * s


def belt(name, wheels, x, wide):
    """A belt round three pulleys ((y, z), radius) that stand on the front: the outline of their hull."""
    H = m3.CrossSection.batch_hull([m3.CrossSection([circle(c[0], c[1], r + .004, 24)]) for c, r in wheels])
    return solid(name, "rubber", prism(H - H.offset(-.007, ROUND, 2.0, 24), FRONT, x - wide / 2, x + wide / 2), 40)


def cooler(x, y, z0, z1, w, t=.07, way=1) -> list:
    """A radiator from ``z0`` to ``z1``, 2 ``w`` wide, its frame, its core, the ring round the fan behind it."""
    if not X.near():
        return []
    out = [box("COOLER", "dark", x, x + way * t, y - w + .02, y + w - .02, z0 + .03, z1 - .06, 0), box("COOLER TANK", "alu", x - way * .004, x + way * (t + .004), y - w, y + w, z1 - .062, z1, .010), box("COOLER TANK", "alu", x - way * .004, x + way * (t + .004), y - w, y + w, z0, z0 + .032, .008)]
    for q in BOTH:
        out.append(box("COOLER FRAME", "blackpaint", x - way * .006, x + way * (t + .006), y + q * (w - .022), y + q * w, z0 + .02, z1 - .04, 0))
    if K.close():
        for z in np.arange(z0 + .045, z1 - .07, .022):
            out.append(box("COOLER CORE", "greypaint", x - way * .002, x + way * (t + .002), y - w + .022, y + w - .022, z, z + .007, 0))
        out.append(drum("COOLER CAP", "zinc", .026, 0, .018, (x + way * t / 2, y + w * .55, z1 - .002), (0, 0, 1), .003, 18))
    r = min(w - .02, (z1 - z0) / 2 - .05)
    out.append(spun("FAN RING", "plastic", [(r, 0), (r + .014, 0), (r + .014, .08), (r, .08)], (x - way * .078, y, (z0 + z1) / 2 - .015), (way, 0, 0), pick(36, 14, 6)))
    out.append(solid("FAN RING", "plastic", prism(cross([(y - w + .01, z0 + .02), (y + w - .01, z0 + .02), (y + w - .01, z1 - .03), (y - w + .01, z1 - .03)]) - cross(circle(y, (z0 + z1) / 2 - .015, r, 36)), FRONT, *sorted((x - way * .008, x - way * .002))), 40))
    return out


def battery(x, y, z, s=1.0) -> list:
    if not X.near():
        return []
    a, b, h = .30 * s, .175 * s, .19 * s
    out = [box("BATTERY", "blackpaint", x - a / 2, x + a / 2, y - b / 2, y + b / 2, z, z + h * .82, .006), box("BATTERY LID", "greypaint", x - a / 2 - .003, x + a / 2 + .003, y - b / 2 - .003, y + b / 2 + .003, z + h * .82, z + h, .010)]
    if K.close():
        for q, m, c in ((1, "lens_red", "red_hose"), (-1, "ink", "hose")):
            out += [drum("BATTERY POLE", m, .016, 0, .022, (x + q * a * .36, y + b * .22, z + h), (0, 0, 1), .003, 14), tube("BATTERY CABLE", c, bent([(x + q * a * .36, y + b * .22, z + h + .016), (x + q * a * .36, y - b * .3, z + h + .03), (x + q * a * .36, y - b * .62, z + h - .02), (x + q * a * .36, y - b * .62, z + .02)], .04, 5), .009, 8)]
        out.append(tube("BATTERY CLAMP", "zinc", [(x, y - b / 2 - .012, z + h + .004), (x, y + b / 2 + .012, z + h + .004)], .006, 6))
    return out


# --------------------------------------------------------------------------------------------- what one works it with
def panel(at, to, w, h, gauges=3, stop=True, up=(0, 0, 1)) -> list:
    """A control panel in the plane that looks ``to``, ``w`` wide and ``h`` high round ``at``: the screen, keys, gauges, the key, the red knob."""
    if not X.near():
        return []
    W = K.against(at, to, up)
    lay = lambda ps: [K.laid(p, W) for p in X.flat(ps)]               # noqa: E731
    o = lambda x0, x1, y0, y1, r=.006: rect(x0, x1, y0, y1, r, pick(3, 1, 1))                                   # noqa: E731
    s = min(w / .56, h / .30)
    out = [X.slab("PANEL", "greypaint", o(-w / 2, w / 2, -h / 2, h / 2, .010), K.FLAT, -.012, 0, 0)]
    a = -.10 * s
    out += [X.slab("PANEL SCREEN", "blackpaint", o(a - .115 * s, a + .115 * s, -.075 * s, .105 * s, .010), K.FLAT, 0, .018 * s, pick(.004, 0, 0), seg=1), X.slab("SCREEN", "gloss", o(a - .070 * s, a + .070 * s, .0, .085 * s, .004), K.FLAT, .018 * s, .0188 * s, 0)]
    if K.close():
        for i in range(5):
            out.append(X.slab("PANEL KEY", ("gasred", "mark_green", "plastic", "plastic", "plastic")[i], o(a + (-.090 + .039 * i) * s, a + (-.066 + .039 * i) * s, -.055 * s, -.030 * s, .004), K.FLAT, .018 * s, .022 * s, .001, seg=1))
        for i in range(3):
            out.append(X.slab("SCREEN PICTURE", "alu", o(a - .060 * s, a + (-.01 + .02 * i) * s, (.068 - .022 * i) * s, (.074 - .022 * i) * s, .001), K.FLAT, .0188 * s, .0192 * s, 0))
        for i in range(gauges):
            c = (.075 * s + .072 * s * i, .070 * s, 0)
            if c[0] > w / 2 - .035 * s:
                break
            out += [spun("GAUGE", "blackpaint", [(0, 0), (.030 * s, 0), (.030 * s, .010 * s), (.025 * s, .010 * s), (.025 * s, .007 * s), (0, .007 * s)], c, (0, 0, 1), 22), drum("GAUGE", "white", .0248 * s, .0070 * s, .0074 * s, c, (0, 0, 1), 0, 20), rbox("GAUGE", "ink", (.003 * s, .020 * s, .0008), (c[0] - .004 * s, c[1] + .005 * s, .0078 * s), 0, 0)]
        for i in range(3):
            out.append(drum("PANEL LAMP", ("lens_red", "lens_amber", "mark_green")[i], .008 * s, 0, .006 * s, (.070 * s + .030 * s * i, .008 * s, 0), (0, 0, 1), .002, 12))
        out += [drum("KEY SWITCH", "zinc", .014 * s, 0, .008 * s, (.080 * s, -.050 * s, 0), (0, 0, 1), .002, 16), rbox("KEY SWITCH", "ink", (.005 * s, .022 * s, .016 * s), (.080 * s, -.050 * s, .012 * s), 0, 0)]
        for q in BOTH:
            for e in BOTH:
                out += X.screw((q * (w / 2 - .012), e * (h / 2 - .012), 0), (0, 0, 1), .005, washer=False)
    if stop:
        out += knob((.165 * s, -.055 * s, 0), (0, 0, 1), s)
    return lay(out)


def knob(at, to, s=1.0) -> list:
    """The red knob that stops it, on its yellow ring."""
    return [drum("STOP RING", "signal", .036 * s, 0, .004 * s, at, to, 0, pick(24, 10, 6)), spun("STOP KNOB", "gasred", [(0, 0), (.013 * s, 0), (.013 * s, .016 * s), (.022 * s, .018 * s), (.024 * s, .026 * s), (.018 * s, .034 * s), (0, .036 * s)], at, to, pick(22, 8, 5))] if X.near() else []


def socket(at, to, r, mat, up=(0, 0, 1)) -> list:
    """A round industrial socket with its lid closed over it: a flange, a slanting sleeve, the lid with its hinge above."""
    if not X.near():
        return []
    W = K.against(at, to, up)
    c = K.unit(0, -.34, .94)
    b = np.array([0, 0, .006])
    ps = [X.slab("SOCKET", "greypaint", rect(-1.25 * r, 1.25 * r, -1.25 * r, 1.25 * r, .3 * r, pick(3, 1, 1)), K.FLAT, 0, .010, 0), drum("SOCKET", "greypaint", 1.02 * r, -.2 * r, .75 * r, b, c, .004, pick(24, 10, 6)), spun("SOCKET LID", mat, [(0, .75 * r), (1.16 * r, .75 * r), (1.16 * r, 1.0 * r), (1.0 * r, 1.12 * r), (0, 1.16 * r)], b, c, pick(26, 10, 6))]
    if K.close():
        h = b + c * .92 * r + np.array([0, .94, .34]) * 1.18 * r
        ps += [tube("SOCKET LID", mat, [h - [.45 * r, 0, 0], h + [.45 * r, 0, 0]], .10 * r, 8), rbox("SOCKET LID", mat, (.34 * r, .34 * r, .16 * r), tuple(b + c * .95 * r - np.array([0, .94, .34]) * 1.2 * r), 0, 0)]
        for q in BOTH:
            for e in BOTH:
                ps += X.screw((q * 1.02 * r, e * 1.02 * r, .010), (0, 0, 1), .005, washer=False)
    return [K.laid(p, W) for p in ps]


def eye(x, y, z, w=.075, t=.018, r=.028, along=(1, 0, 0), mat="blackpaint") -> list:
    """A lifting eye: a plate with a hole, its top at ``z``; it stands ``w`` * 1.6 high."""
    h = w * 1.6
    F = SIDE if abs(along[0]) > .5 else FRONT
    u = x if abs(along[0]) > .5 else y
    o = rounded([(u - w, z - h), (u + w, z - h), (u + w * .62, z), (u - w * .62, z)], [.004, .004, w * .5, w * .5], pick(8, 3, 1))
    c = y if F is SIDE else x
    return [X.slab("LIFTING EYE", mat, o, F, c - t / 2, c + t / 2, pick(.003, 0, 0), seg=1, holes=(circle(u, z - w * .62, r, pick(24, 10, 6)),) if X.near() else ())]


# --------------------------------------------------------------------------------------------- on the road
def road_tyre(R, w, q) -> list:
    """A small road tyre: four ribs, their edges cut, round side walls."""
    b, H = w / 2, R - q
    if not X.near():
        return [X.turned("TYRE", "rubber", [(q, -.85 * b), (R, -.85 * b), (R, .85 * b), (q, .85 * b)], 9, 45)]
    half = [(q - .004, .74), (q + .010, .84), (q + .024, .88), (q + .30 * H, .985), (q + .48 * H, 1.0), (q + .66 * H, .985), (q + .80 * H, .93), (R - .016, .85), (R - .006, .76)]
    if not K.close():
        half = [half[i] for i in (0, 2, 4, 6, 8)]
    d = min(.008, .03 * R)
    top = [(R - .002, .56), (R - .002 - d, .54), (R - .002 - d, .46), (R - .001, .44), (R, .10), (R - d, .08), (R - d, 0)] if K.close() else [(R, .4), (R, 0)]
    P = [(r, v * b) for r, v in half + top]
    ps = [X.turned("TYRE", "rubber", [(r, -y) for r, y in P[:-1]] + P[::-1], pick(56, 24, 10), 30)]
    if K.close():                                                     # the cuts across its shoulders
        n = 44
        c = X.slab("TYRE BLOCK", "rubber", [(-.35 * 2 * math.pi * R / n, .60 * b), (.35 * 2 * math.pi * R / n, .60 * b), (.35 * 2 * math.pi * R / n, .93 * b), (-.35 * 2 * math.pi * R / n, .93 * b)], K.FLAT, -.004, .0045, 0)
        c.T = c.T[(c.V[c.T][:, :, 2] > -.0035).any(1)]
        fall = lambda v: np.interp(np.abs(v) / b, [.56, .76, .85, .93], [.002, .006, .016, .075 * H / .11 * .5])                                      # noqa: E731
        for e in BOTH:
            o = c if e > 0 else c.moved(np.diag([1.0, -1.0, 1.0]))
            ps.append(K._around(K._wrapped(o, R, fall), n))
    return ps


def road_rim(R, w, q, mat="rim_satin", nuts=5) -> list:
    """A pressed steel rim: its flange, the well, the dished disc with holes round it, the nuts, the hub's cap."""
    b = w / 2
    n = pick(48, 20, 9)
    d = .4 * w - (.05 if R < .5 else .10)
    if not X.near():
        return [X.turned("RIM", mat, [(0, d + .01), (0, -.1 * w), (q, -.1 * w), (q, .70 * b)], n, 45)]
    f = [(q - .004, -b * .70), (q + .012, -b * .84), (q - .010, -b * .80), (q - .040, -.02), (q * .80, d - .030), (q * .80, d - .024), (q - .034, 0), (q - .016, b * .60), (q - .006, b * .78), (q + .010, b * .88), (q + .016, b * .84), (q - .002, b * .72)]
    if not K.close():
        f = [f[i] for i in (0, 1, 2, 4, 5, 7, 9)]
    out = [X.turned("RIM", mat, f, n, 11)]
    disc = [(0, d - .018), (q * .34, d - .018), (q * .50, d + .014), (q * .62, d + .018), (q * .84, d - .031), (q * .84, d - .026), (q * .63, d + .025), (q * .50, d + .021), (q * .34, d - .012), (0, d - .012)]
    D = X.turned("RIM", mat, disc if K.close() else [disc[i] for i in (0, 1, 3, 4, 5, 6, 8, 9)], n, 30)
    if K.close():
        M = turned_solid(disc, 64).rotate((-90, 0, 0))
        k = 10
        for i in range(k):
            a = 2 * math.pi * i / k
            M = M - prism(cross(circle(q * .71 * math.cos(a), q * .71 * math.sin(a), q * .060, 12)), SIDE, d - .06, d + .06)
        D = solid("RIM", mat, M, 12)
    out.append(D)
    out.append(X.turned("HUB CAP", "blackpaint", [(0, d - .013), (q * .20, d - .013), (q * .19, d + .020), (q * .15, d + .030), (0, d + .032)], pick(24, 10, 6)))
    out.append(X.turned("BRAKE DRUM", "castiron", [(0, d - .10), (q * .74, d - .10), (q * .74, d - .040), (0, d - .030)], pick(32, 12, 8)))
    if K.close():
        for i in range(nuts):
            a = 2 * math.pi * (i + .25) / nuts
            out += X.screw((q * .285 * math.cos(a), d - .012, q * .285 * math.sin(a)), (0, 1, 0), .016, "zinc")
        out.append(tube("VALVE", "seal", [(q * .80, d - .02, 0), (q * .77, d + .018, 0)], .0045, 6))
    return out


def wing(R, y0, y1, t=.004, a0=8, a1=172, mat="plastic", flat=0.0) -> list:
    """A mudguard round a wheel at (0, 0): one pressed sheet, its rims turned down, its outside in the middle a little raised."""
    n = pick(30, 12, 5)
    P = K.arc(0, 0, R, a0, a1, n)
    w = abs(y1 - y0) / 2
    sec = [(-.022, -w), (0, -w), (.006, -w + .012), (.006, w - .012), (0, w), (-.022, w), (-.022, w - t), (-t, w - t - .004), (-t, -w + t + .004), (-.022, -w + t)] if X.near() else [(0, -w), (0, w), (-.02, w), (-.02, -w)]
    N = (P - 0) / R
    up = np.stack([N[:, 0], 0 * N[:, 0], N[:, 1]], 1)
    del flat
    return [bar("MUDGUARD", mat, np.stack([P[:, 0], np.full(len(P), (y0 + y1) / 2), P[:, 1]], 1), sec, up, angle=30)]


def rear_light(b, x, y, z, s, high=.10, wide=.22) -> None:
    """A trailer's rear lamp: stop and tail in one, the turn lamp outside, in one housing; the triangle beside it."""
    e = "L" if s > 0 else "R"
    if X.near():
        b.add(box("LAMP HOUSING", "plastic", x - .004, x + .045, y - wide / 2, y + wide / 2, z - high / 2, z + high / 2, .010))
    w = wide / 3 - .006
    for i, (nm, kind, mat, fn) in enumerate((("indicator_rear", "indicator", "lens_amber", "left" if s > 0 else "right"), ("tail", "tail", "lens_red", ""), ("stop", "stop", "lens_red", ""))):
        b.lamp("REAR LAMP", f"{nm}.{e}", kind, (.014, w, high - .018), (x - .010, y + s * (wide / 3) * (1 - i), z), (-1, 0, 0), .006, mat, **({"function": fn} if fn else {}))


def triangle(x, y, z, to=(-1, 0, 0), size=.14) -> list:
    if not X.near():
        return []
    o = rounded([(-.5 * size, -.42 * size), (.5 * size, -.42 * size), (0, .46 * size)], .10 * size, pick(4, 2, 1))
    return [K.laid(p, K.against((x, y, z), to)) for p in (X.slab("REFLECTOR", "lens_red", o, K.FLAT, 0, .006, 0), *few(X.slab("REFLECTOR", "plastic", K.grown(o, -.10 * size), K.FLAT, .006, .0064, 0)))]


def coupling(x, z, s=1.0, braked=True) -> list:
    """The head that goes over the towing ball, its middle at x: a pressed shell with its handle; ``braked`` (over 750 kg) bellows behind it, the overrun brake's
    housing and its lever, else a plain square bar."""
    r = .034 * s
    if not X.near():
        return [box("COUPLING", "castiron", x - .42, x + .05, -.05, .05, z - .05, z + .06, 0)]
    out = [spun("COUPLING", "castiron", [(.026, -.030), (r + .010, -.030), (r + .012, .010), (r, .032), (.012, .044), (0, .044)], (x, 0, z), (0, 0, 1), pick(28, 12, 6)),
           X.pressed("COUPLING", "castiron", [(x - .16, z - .026), (x - .01, z - .022), (x - .01, z + .034), (x - .16, z + .030)], .012, SIDE, -.032, .032, .012, pick(4, 1, 1), pick(3, 1, 1))]
    H = [(x - .09, 0, z + .030), (x - .11, 0, z + .062), (x - .16, 0, z + .080), (x - .25, 0, z + .072)]
    out.append(tube("COUPLING HANDLE", "blackpaint", K.through(H, pick(.012, .03, .2)), .013, pick(10, 5, 3)))
    if not braked:
        out.append(box("COUPLING BAR", "galv", x - .64, x - .145, -.030, .030, z - .030, z + .030, pick(.006, 0, 0)))
        for q in (-.19, -.24) if K.close() else ():
            for e in BOTH:
                out += X.screw((x + q, e * .030, z), (0, e, 0), .012)
        return out
    out.append(tube("COUPLING BAR", "zinc", [(x - .15, 0, z), (x - .30, 0, z)], .024, pick(16, 8, 5)))
    k = pick(7, 2, 1)
    prof = [(0, 0)] + [q for i in range(k) for q in ((.030, i * .13 / k), (.041, (i + .5) * .13 / k))] + [(.030, .13), (0, .13)]
    out.append(spun("BELLOWS", "rubber", prof, (x - .30, 0, z), (1, 0, 0), pick(20, 11, 5), 60))
    out += [X.pressed("OVERRUN HOUSING", "castiron", [(x - .56, z - .045), (x - .30, z - .040), (x - .29, z + .036), (x - .34, z + .050), (x - .56, z + .050)], .014, SIDE, -.052, .052, .012, pick(4, 1, 1), pick(3, 1, 1))]
    # the hand brake beside the housing, lying back
    out += [tube("HAND BRAKE", "blackpaint", bent([(x - .40, .064, z), (x - .43, .064, z + .10), (x - .72, .064, z + .150)], .05, pick(6, 5, 1)), .010, pick(10, 5, 3)), tube("HAND BRAKE", "gasred", [(x - .72, .064, z + .150), (x - .83, .064, z + .169)], .015, pick(12, 6, 4)), drum("HAND BRAKE", "castiron", .028, .050, .075, (x - .40, 0, z), (0, 1, 0), .003, pick(18, 8, 5))]
    if K.close():
        out += [tube("BREAKAWAY CABLE", "red_hose", K.through([(x - .46, -.055, z + .03), (x - .34, -.085, z - .04), (x - .20, -.075, z - .055), (x - .06, -.052, z - .010), (x - .02, -.038, z + .01)], .02), .0035, 6), tube("BRAKE ROD", "zinc", [(x - .44, .020, z - .055), (x - .80, .020, z - .055)], .006, 8), box("BRAKE ROD", "zinc", x - .47, x - .41, .008, .032, z - .070, z - .040, .003)]
        for q in (-.52, -.34):
            for e in BOTH:
                out += X.screw((x + q, e * .052, z + .020), (0, e, 0), .012)
    return out


def jockey(z, r=.10, wide=.06) -> list:
    """The jockey wheel's inner tube with its fork and wheel, drawn from the clamp's middle at 0; the ground is ``z`` below."""
    if not X.near():
        return [X.turned("JOCKEY WHEEL", "rubber", [(0, -wide / 2), (r, -wide / 2), (r, wide / 2), (0, wide / 2)], 8).moved(t=(-.05, 0, r - z)), tube("JOCKEY TUBE", "galv", [(0, 0, 2 * r - z + .04), (0, 0, -.05)], .024, 5)]
    c = (-.05, 0, r - z)
    out = [tube("JOCKEY TUBE", "galv", [(0, 0, 2 * r - z + .035), (0, 0, .06)], .024, pick(18, 8, 5))]
    b, e = .006, wide / 2
    out.append(X.turned("JOCKEY WHEEL", "rubber", [(r * .62, -e), (r - .012, -e), (r, -e * .5), (r, e * .5), (r - .012, e), (r * .62, e)], pick(36, 14, 8), 28).moved(t=c))
    out.append(X.turned("JOCKEY WHEEL", "rim_satin", [(0, -e * 1.05), (r * .20, -e * 1.05), (r * .20, -b), (r * .55, -b), (r * .64, -e * .9), (r * .64, e * .9), (r * .55, b), (r * .20, b), (r * .20, e * 1.05), (0, e * 1.05)], pick(30, 12, 8), 28).moved(t=c))
    for q in BOTH:
        y = q * (e + .010)
        out.append(X.slab("JOCKEY FORK", "galv", rounded([(c[0] - .022, c[2] - .02), (c[0] + .022, c[2] - .02), (.030, 2 * r - z + .045), (-.030, 2 * r - z + .045)], .018, pick(4, 1, 1)), SIDE, y - .003, y + .003, 0))
        out += X.screw((c[0], y + q * .003, c[2]), (0, q, 0), .013)
    out.append(box("JOCKEY FORK", "galv", -.030, .030, -e - .013, e + .013, 2 * r - z + .036, 2 * r - z + .044, 0))
    return out


def jockey_sleeve(x, y, z, high=.30) -> list:
    """What holds the jockey wheel on the bar: its outer tube, the clamp with its handle, the crank on top."""
    if not X.near():
        return [tube("JOCKEY SLEEVE", "galv", [(x, y, z - .10), (x, y, z + high)], .030, 5)]
    out = [spun("JOCKEY SLEEVE", "galv", [(.0255, -.12), (.030, -.12), (.030, high), (.0255, high)], (x, y, z), (0, 0, 1), pick(20, 8, 5)), drum("JOCKEY HEAD", "blackpaint", .034, high - .002, high + .035, (x, y, z), (0, 0, 1), .006, pick(20, 8, 5)),
           spun("JOCKEY CLAMP", "castiron", [(.0302, -.032), (.044, -.032), (.044, .032), (.0302, .032)], (x, y, z), (0, 0, 1), pick(22, 8, 5)),
           tube("JOCKEY CRANK", "zinc", bent([(x, y, z + high + .03), (x, y, z + high + .055), (x - .13, y, z + high + .065)], .02, pick(4, 1, 1)), .007, pick(8, 5, 3)), tube("JOCKEY CRANK", "plastic", [(x - .125, y, z + high + .060), (x - .125, y, z + high + .145)], .013, pick(12, 6, 4))]
    if K.close():
        out += [tube("JOCKEY CLAMP", "blackpaint", [(x + .05, y + .02, z), (x + .05, y + .13, z + .02)], .007, 8), drum("JOCKEY CLAMP", "castiron", .012, -.03, .03, (x + .05, y + .02, z), (0, 1, 0), .002, 10)]
    return out


def drum_(name, x, s, w, z) -> tuple:
    """A drain's plug in a tray's side."""
    return (drum(name, "zinc", .016, 0, .006, (x, s * (w - .010), z), (0, s, 0), .001, 6),)


def handle_x(x, y, z, way=1) -> list:
    """``handle`` on a wall that looks forward (``way`` 1) or back."""
    R = np.array([[0, float(way), 0], [-float(way), 0, 0], [0, 0, 1.0]])
    return [p.moved(R, (x, y, z)) for p in handle(0, 0, 0, 1)]


def handle_flat(x, y, z, wide=.14) -> list:
    """A round-bar grip lying on a lid."""
    from ..machines import bent as _bent
    return [tube("LID GRIP", "zinc", _bent([(x, y - wide / 2, z - .004), (x, y - wide / 2, z + .038), (x, y + wide / 2, z + .038), (x, y + wide / 2, z - .004)], .018, pick(5, 1, 1)), .007, pick(10, 5, 4))]


def pipe_clamp(at, way, r) -> list:
    """The clamp over two pipes' ends: two halves with ears, a lever that snaps it shut."""
    n = pick(36, 14, 7)
    out = [spun("PIPE CLAMP", "castiron", [(r, -.034), (r + .016, -.034), (r + .024, -.022), (r + .024, .022), (r + .016, .034), (r, .034)], at, way, n)]
    if K.close():
        x, y, z = at
        o = rounded([(y + r + .010, z - .032), (y + r + .060, z - .024), (y + r + .060, z + .024), (y + r + .010, z + .032)], .010, 4)
        out += [X.slab("PIPE CLAMP", "castiron", o, FRONT, x - .020, x + .020, .003, seg=1), X.slab("PIPE CLAMP", "castiron", [(2 * y - a, b) for a, b in o], FRONT, x - .020, x + .020, .003, seg=1)]
        out += [tube("CLAMP LEVER", "zinc", bent([(x, y - r - .050, z - .02), (x, y - r - .062, z + .05), (x, y - .55 * r, z + r + .045), (x, y + .1 * r, z + r + .058)], .05, 5), .009, 10), drum("PIPE CLAMP", "zinc", .010, -.026, .026, (x, y + r + .042, z), (1, 0, 0), .001, 12)]
    return out


def reducing(name, mat, line, radii, n):
    """A pipe along ``line`` whose radius changes: solid ends."""
    line = np.asarray(line, float)
    t = np.gradient(line, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    side = np.cross(np.tile([0, 0, 1.0], (len(line), 1)), t)
    side /= np.linalg.norm(side, axis=1)[:, None]
    up = np.cross(t, side)
    q = np.arange(n) * 2 * math.pi / n
    V = np.concatenate([p + r * (np.outer(np.cos(q), s) + np.outer(np.sin(q), u)) for p, r, s, u in zip(line, radii, side, up)] + [line[:1], line[-1:]])
    m = len(line)
    F = [f for i in range(m - 1) for j in range(n) for f in ((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n), (i * n + j, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))]
    F += [(m * n, (j + 1) % n, j) for j in range(n)] + [(m * n + 1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n) for j in range(n)]
    return solid(name, mat, X.m3.Manifold(X.m3.Mesh64(V, np.array(F, np.uint64))), 40)
