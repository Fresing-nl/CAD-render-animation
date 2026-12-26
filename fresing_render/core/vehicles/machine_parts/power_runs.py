"""What generators, compressors, light towers and towed concrete pumps stand on (task 0891g): a skid with pockets for a fork-lift's forks, or a towed chassis of one or
two axles with its bar, the head for the towing ball, a jockey wheel that winds up and down, mudguards and lamps.

``Plan.under`` is the height what stands on it begins at. The axle(s) stand round x = 0.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, rbox
from ..machines import bent
from ..parts import number_plate
from . import power_kit as P
from ._kit import Bench, Move, Node, Put, Rig, Run, Shape

ASKS = ("rear", "nose", "under", "width", "tyre_r", "tyre_w", "lifts", "wheelbase", "n")
HEAVY = 2.6                                                           # tonnes from which it has two axles
HEAD = .47                                                            # height of the towing ball
JOCKEY = (Move("jockey", "Jockey wheel wound up", 0.0, .22, "m", .01),)


def rails(v) -> float:
    """Half the distance between the chassis' two rails."""
    return min(.42, .36 * v.width)


def axles_at(v) -> tuple:
    return (.40, -.40) if v.lifts > HEAVY else (0.0,)


def rows(v) -> list:
    y = round(v.width / 2 + beside(v) + v.tyre_w / 2, 4)
    return [(x, y, True, False, False, False) for x in axles_at(v)]


def beside(v) -> float:
    """How far the wheels stand beside what is on it; less than 0 = they are let into its sides, it then has the lamps and what is over the wheels itself."""
    return dict(v.n).get("tuck", .045)


def bar_long(v) -> float:
    """How far the towing ball is before the machine's front."""
    return dict(v.n).get("bar", 1.20)


# --------------------------------------------------------------------------------------------- the skid
@drawn
def skid(v):
    """Two channels along it, the pockets for the forks through both, a cross beam at each end with an eye to lash it by."""
    b, x0, x1, h = Bench(v), v.rear, v.nose, v.under
    w = v.width / 2
    f = min(.42, .22 * (x1 - x0))                                     # half the distance of the pockets
    pw = .10
    m = (x0 + x1) / 2
    for s in BOTH:
        y0, y1 = sorted((s * (w - .012), s * (w - .075)))
        o = [(x0 + .10, 0), (x1 - .10, 0), (x1, .055), (x1, h), (x0, h), (x0, .055)]
        holes = [P.rect(m + q * f - pw, m + q * f + pw, .018, h - .022, .006, 1) for q in BOTH]
        b.add(X.slab("SKID", "blackpaint", rounded(o, [.02, .02, .01, .003, .003, .01], pick(4, 1, 1)), SIDE, *sorted((s * (w - .012), s * (w - .020))), 0, holes=holes if X.near() else ()))
        for z in (.004, h - .004) if X.near() else ():
            a = .10 if z < .01 else 0
            b.add(rbox("SKID", "blackpaint", (x1 - x0 - 2 * a - .004, y1 - y0, .008), (m, (y0 + y1) / 2, z), 0, 0))
        if K.close():
            b.add(*[p for q in BOTH for p in P.eye((x1 if q > 0 else x0) - q * .075, s * (w - .0085), h * .92, .030, .012, .014)])
    if X.near():
        for q in BOTH:                                                # the pockets: a tube right through, open at both ends
            c = m + q * f
            for z in (.017, h - .021):
                b.add(rbox("FORK POCKET", "greypaint", (2 * pw, 2 * w - .03, .005), (c, 0, z), 0, 0))
            for e in BOTH:
                b.add(rbox("FORK POCKET", "greypaint", (.005, 2 * w - .03, h - .034), (c + e * (pw - .001), 0, h / 2), 0, 0))
            b.add(rbox("SKID", "blackpaint", (.05, 2 * w - .06, h - .03), (m + q * ((x1 - x0) / 2 - .13), 0, h / 2 + .01), 0, 0))
    else:
        b.add(rbox("SKID", "blackpaint", (.6 * (x1 - x0), 2 * w - .1, h * .7), (m, 0, h / 2), 0, 0))
    b.boxes = [((x1 - x0, 2 * w, h), (m, 0, h / 2))]
    return b.done()


# --------------------------------------------------------------------------------------------- the towed chassis
def more(v, rig) -> Rig:
    d, z = bar_long(v), HEAD
    xb, yj = v.nose + d, -.128
    xj = xb - .47
    puts = [Put("power_chassis", {k: getattr(v, k) for k in ASKS}, "body", kind="weight"),
            Put("power_jockey", {"high": round(z + .0, 3), "r": .10, "wide": .062}, "jockey", (xj, yj, z), "arm")]
    nodes = [Node("jockey", "Jockey wheel", "body", (xj, yj, z), "slide", lambda p, at: p["jockey"], (0.0, 0.0, 1.0))]
    marks = [("body", (xb + .040, 0, z))]
    if beside(v) > 0:
        y = v.width / 2 + beside(v) + .010 + v.tyre_w
        marks += [("body", (v.rear - .062, 0, v.under - .15)), ("body", (0, y, .4)), ("body", (0, -y, .4))]
    return rig.add(Rig(JOCKEY, nodes, puts, marks=marks))


@drawn
def chassis(v):
    b = Bench(v)
    r, w, h, yr, x0, x1 = v.tyre_r, v.tyre_w, v.under, rails(v), v.rear, v.nose
    zh, xb, zb, W = r * .985, v.nose + bar_long(v), HEAD, v.width / 2
    big = v.lifts > HEAVY
    H = .12 if big else .09
    xs = axles_at(v)
    galv = "galv"
    # ---- rails, bent in to the bar; cross members
    xa = xb - .52
    for s in BOTH:
        b.add(P.box("CHASSIS RAIL", galv, x0 + .02, x1 - .10, s * yr - .024, s * yr + .024, h - H, h, .004))
        A, B, C = np.array([x1 - .16, s * yr, h - H / 2]), np.array([x1 + .05, s * yr * .92, h - H / 2 - .01]), np.array([xa, s * .062, zb])
        b.add(tube("DRAWBAR", galv, K.through([A, B, B + (C - B) * .2, C], pick(.04, .095, .5)) if X.near() else [A, C], .036 if big else .030, pick(14, 6, 4)))
        b.add(P.box("DRAWBAR PLATE", galv, xa - .02, xa + .12, s * .058 - .005, s * .058 + .005, zb - .05, zb + .05, pick(.003, 0, 0)))
    for x in (x0 + .05, (x0 + x1) / 2 - .3, x1 - .13) if X.near() else (x0 + .05,):
        b.add(P.box("CROSS MEMBER", galv, x - .022, x + .022, -yr, yr, h - H + .012, h - .010, pick(.003, 0, 0)))
    b.add(P.box("DRAWBAR PLATE", galv, xa - .16, xa - .02, -.090, .115, zb + .030, zb + .037, .002)) if X.near() else None
    b.add(*P.coupling(xb, zb, 1.0, v.lifts > .76))
    xj, yj = xb - .47, -.128
    b.add(*P.jockey_sleeve(xj, yj, zb), *([P.box("JOCKEY BRACKET", galv, xj - .035, xj + .035, yj + .032, -.045, zb - .045, zb + .045, .004)] if X.near() else []))
    # ---- the axle's square tube on its seats, its trailing arms are the axle's
    yw = W + beside(v) + w / 2
    for xc in xs:
        xt, zt = xc + .16, zh + .06
        low = zt + .02 > h - H                                        # a low one has the tube over its rails
        b.add(P.box("AXLE TUBE", galv, xt - .04, xt + .04, -(yw - w / 2 - .055), yw - w / 2 - .055, zt - .04, zt + .04, .010))
        for s in BOTH if X.near() else ():
            o = rounded([(xt - .075, h - .002), (xt + .075, h - .002), (xt + .055, max(zt + .02, h + .03)), (xt - .055, max(zt + .02, h + .03))] if low else [(xt - .075, h - H + .002), (xt + .075, h - H + .002), (xt + .055, zt - .02), (xt - .055, zt - .02)], .012, pick(3, 1, 1))
            for e in BOTH if K.close() else (1,):
                b.add(X.slab("AXLE SEAT", galv, o, SIDE, *sorted((s * yr + e * .030, s * yr + e * .024)), 0))
            b.add(P.box("AXLE SEAT", galv, xt - .085, xt + .085, s * yr - .045, s * yr + .045, h - H - .006, h - H + .001, 0))
            for q in BOTH:
                b.add(*few(X.screw((xt + q * .068, s * (yr + .036), h - H - .006), (0, 0, -1), .012)))
    # ---- mudguards on two brackets each
    R = r + .055
    tucked = beside(v) < 0
    y0, y1 = W + .020, W + beside(v) + .010 + w
    c0, c1 = max(xs), min(xs)
    for s in () if tucked else BOTH:
        if big:
            line = np.concatenate([K.arc(c0, zh, R, 12, 82, pick(12, 5, 1)), K.arc(c1, zh, R, 98, 168, pick(12, 5, 1))])
            sec_w = (y1 - y0) / 2
            b.add(X.bar("MUDGUARD", "blackpaint", np.stack([line[:, 0], np.full(len(line), s * (y0 + y1) / 2), line[:, 1]], 1), [(-.02, -sec_w), (0, -sec_w), (.004, -sec_w + .01), (.004, sec_w - .01), (0, sec_w), (-.02, sec_w), (-.02, sec_w - .004), (-.004, sec_w - .006), (-.004, -sec_w + .006), (-.02, -sec_w + .004)], np.stack([np.gradient(line[:, 1]), 0 * line[:, 0], -np.gradient(line[:, 0])], 1) * 1.0, angle=30))
        else:
            b.add(*[p.moved(t=(0, 0, zh)) for p in P.wing(R, *sorted((s * y0, s * y1)))])
        for xe, a in ((c0, 24), (c1, 156)) if X.near() else ():
            px, pz = xe + (R - .010) * math.cos(math.radians(a)), zh + (R - .010) * math.sin(math.radians(a))
            b.add(tube("MUDGUARD ARM", galv, bent([(px, s * (yr + .02), h - H + .02), (px, s * (W - .02), h - H + .01), (px, s * (y0 + .02), pz), (px, s * (y1 - .03), pz)], .035, pick(8, 3, 1)), .010, pick(8, 4, 3)))
    # ---- behind: the lamps' bar, the number, two triangles; a wedge for each wheel
    xr, zl = x0 - .015, h - .15
    yl = y1 - .10
    if X.near() and not tucked:
        for s in BOTH:
            b.add(P.box("LAMP ARM", galv, xr - .004, x0 + .06, s * yr - .020, s * yr + .020, zl - .02, h - H + .03, .003))
        b.add(P.box("LAMP BAR", galv, xr - .006, xr + .002, -yl - .08, yl + .08, zl - .065, zl + .065, .002))
    for s in () if tucked else BOTH:
        P.rear_light(b, xr - .050, s * (yl - .035), zl, s)
        b.add(*P.triangle(xr - .006, s * (yl - .24), zl, size=.12))
        b.add(rbox("SIDE REFLECTOR", "reflex_amber", (.09, .006, .036), (x1 - .22, s * (yr + .027), h - H / 2), 0, 0)) if X.near() else None
    if X.near():
        b.add(*number_plate((x0 + .026, 0, h - H / 2) if tucked else (xr - .007, 0, zl), (-1, 0, 0)))
    b.boxes = [((x1 - x0, 2 * yr, H), ((x0 + x1) / 2, 0, h - H / 2)), ((xb - x1, .08, .08), ((xb + x1) / 2, 0, (zb + h) / 2)), *(((2 * R, w, r), (0, s * yw, zh + r * .5)) for s in BOTH)]
    return b.done()


@drawn
def jockey(v):
    return Model(P.jockey(v.high, v.r, v.wide))


@drawn
def axle(v):
    """The trailing arms at both ends of the square tube, the stubs the hubs turn on."""
    t, w, out = max(v.track, .1), v.wide, []
    for s in BOTH:
        y = s * (t - .012)
        out.append(tube("HUB", "castiron", [(0, y - s * .02, 0), (0, s * (t + w), 0)], .034, pick(18, 8, 4)))
        if X.near():
            o = rounded([(-.05, -.045), (.05, -.05), (.21, .015), (.21, .105), (.11, .105), (-.05, .045)], .035, pick(5, 2, 1))
            out.append(X.slab("AXLE ARM", "castiron", o, SIDE, *sorted((y - s * .016, y + s * .016)), pick(.004, 0, 0), seg=1))
            out += few(X.screw((.16, y + s * .016, .06), (0, s, 0), .016))
    return Model(out)


@drawn
def wheel(v):
    R, w = v.tyre_r, v.tyre_w
    q = R * .56
    return Model([*P.road_tyre(R, w, q), *P.road_rim(R, w, q)])


MODULES = (
    Shape("power_wheel", "Road wheel", wheel, asks=("tyre_r", "tyre_w", "tyre", "driven")), Shape("power_axle", "Axle", axle, asks=("track", "r", "driven", "steered", "wide")),
    Shape("power_chassis", "Towed chassis", chassis, asks=ASKS), Shape("power_jockey", "Jockey wheel", jockey, asks=("high", "r", "wide")),
    Run("power_skid", "Skid with pockets for forks", skid, weight=3, asks=ASKS, tracks=True, steers=("skid",)),
    Run("power_trailer", "Towed, on wheels", None, weight=2, asks=ASKS, wheels=rows, steers=("skid",), shapes={"wheel": "power_wheel", "axle": "power_axle"}, moves=JOCKEY, more=more))

del FRONT, TOP
