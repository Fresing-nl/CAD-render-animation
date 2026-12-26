"""What one walks behind (task 0891g): a roller with two small drums and a vibrating plate. Both carry the same engine – under a closed cover, or open in a cage of
tube – and are led by a handle on a hinge that folds up for the way there.

``n``: ``way`` (x from, x to, half width, height of its underside) of the frame the engine stands on; ``bar`` = the handle's (hinge x, z, its end x, z, half width)."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, rbox
from ..machines import bent
from ._kit import Bench, Body, Extra, Move, Node, Put, Rig, Run, Shape, hose
from .roller_parts import aim, hub, scraper, wide
from .site_shell import grip, latch, letters, shell

ASKS = ("rear", "nose", "under", "deck", "width", "wheelbase", "tyre_r", "tyre_w", "lifts", "n")


def places(v) -> dict:
    n = dict(v.n)
    d, k = (n["wheelbase"] - v.wheelbase, 1.0) if v.lifts > .55 else (0.0, v.wheelbase / n["wheelbase"])         # longer than its class: a roller grows behind, a plate all over
    x = lambda i: n[i] * k + (0.0 if i == "x1" else d)                # noqa: E731
    return {"s": n["big"], "x0": x("x0"), "x1": x("x1"), "w": n["half"] + (v.width - n["width"]) / 2, "z": n["bed"], "hx": x("hx"), "hz": n["hz"], "ex": x("ex"), "ez": n["ez"], "hw": n["hw"], "flat": n["flat"], "D": wide(v)}


def name(v) -> str:
    return f"FR {v.lifts * 1000:.0f}"


# --------------------------------------------------------------------------------------------- the engine
def closed(b, v, p, bow=None):
    """The engine under a cover: louvres on both sides, a grille behind, a cap and a handle on it."""
    x0, x1, w, z0, zt, s = p["x0"] + .02, p["x1"] - .02, p["w"] - .02, p["z"] + .010, v.deck, p["s"]
    L, h, e = x1 - x0, zt - z0, .020 * s + .004
    P = [(x1, z0), (x1 - .05 * L, zt - .16 * h), (x1 - .24 * L, zt), (x0 + .10 * L, zt), (x0, zt - .14 * h), (x0, z0)]
    o = rounded([(x0 + .09 * L, z0 + .09 * h), (x1 - .16 * L, z0 + .09 * h), (x1 - .25 * L, zt - .15 * h), (x0 + .09 * L, zt - .19 * h)], .03, pick(5, 1, 1))
    pk = [(x0 + .14 * L, x0 + .44 * L, z0 + .17 * h, z0 + .60 * h, 6)]
    b.add(*shell("HOOD", "body", P, [1.3 * e, .10 * L, .12 * L, .08 * L, .08 * L, 1.3 * e], w, e, gaps=(o,), pockets=pk, back=(w * .62, z0 + .16 * h, z0 + .62 * h, 7)))
    for y in BOTH:
        xa, xb = (x0 + .46 * L, x1 - .21 * L) if bow is None else (bow + .022, x1 - .19 * L)        # between the louvres (or the bow it is lifted by) and the cover's seam
        b.add(*letters(name(v), min(.17 * h, (xb - xa) / 4.2), ((xa + xb) / 2, y * (w + .0008), z0 + .44 * h), (0, y, 0)))
        if X.near():
            b.add(*latch(x1 - .23 * L, y * w, z0 + .17 * h, y))
    if X.near():
        b.add(*[q.moved(aim((0, 0, 1)), (x1 - .40 * L, .35 * w, zt - .002)) for q in (X.turned("TANK CAP", "plastic", [(0, 0), (.034, 0), (.034, .020), (.028, .026), (0, .026)], pick(24, 10, 5)),)])
        xe, ye = x0 + .24 * L, -.42 * w                               # the exhaust: a short pipe out of the cover, bent back
        b.add(*few(X.slab("EXHAUST COLLAR", "steel", K.circle(xe, ye, .030, 24), TOP, zt - .002, zt + .004, .001)), tube("EXHAUST", "worn", bent([(xe, ye, zt - .01), (xe, ye, zt + .050), (xe - .055, ye, zt + .072)], .030, pick(7, 2, 1)), .016, pick(16, 7, 4)))
    b.boxes += [((L, 2 * w, h), ((x0 + x1) / 2, 0, (z0 + zt) / 2))]


def motor(b, v, p):
    """The engine in the open: block with its fins, starter, tank, silencer in its guard, air filter; round it the cage it is lifted by."""
    x0, x1, w, z0, zt, s = p["x0"] + .03, p["x1"] - .03, p["w"] - .03, p["z"], v.deck, p["s"]
    L, h, xc = x1 - x0, zt - z0, (x0 + x1) / 2
    near, cl = X.near(), K.close()
    r = .013 * s + .003
    k = min(L / .5, h / .40, w / .19)                                 # the engine against one that fills half a metre
    fr = .02 if cl else 0
    b.add(rbox("ENGINE BLOCK", "alu", (.22 * k, .17 * k, .17 * k), (xc, 0, z0 + .095 * k), fr, 2 if cl else 0))
    b.add(rbox("ENGINE FOOT", "blackpaint", (.26 * k, .22 * k, .020), (xc, 0, z0 + .010), 0, 0))
    b.add(X.turned("STARTER", "blackpaint", [(0, .07 * k), (.105 * k, .07 * k), (.105 * k, .120 * k), (.090 * k, .135 * k), (0, .135 * k)], pick(40, 14, 7)).moved(t=(xc, 0, z0 + .125 * k)))
    if near:
        c = (xc + .125 * k, 0, z0 + .15 * k)                          # the cylinder leans forward, thin fins round it
        T = K._turn((0, 0, 1)) if False else np.array([[math.cos(.45), 0, math.sin(.45)], [0, 1.0, 0], [-math.sin(.45), 0, math.cos(.45)]])
        b.add(rbox("CYLINDER BLOCK", "alu", (.15 * k, .085 * k, .10 * k), (0, 0, 0), 0, 0).moved(T, c))
        b.add(*[rbox("FIN", "alu", (.0045 * k, .125 * k, .135 * k), (d * k, 0, 0), 0, 0).moved(T, c) for d in np.linspace(-.05, .075, pick(9, 5, 1))])
        b.add(*few(tube("SPARK PLUG", "rubber", [tuple(np.array(c) + T @ np.array(q) * k) for q in ((.074, 0, .02), (.110, 0, .03), (.120, 0, .06))], .009 * k, 8)))
        for i in range(12) if cl else ():                             # slots in the starter's cover, its pull cord
            a = math.radians(30 * i)
            b.add(rbox("STARTER SLOT", "ink", (.030 * k, .002, .007 * k), (0, 0, 0), 0, 0).moved(np.array([[math.cos(a), 0, -math.sin(a)], [0, 1.0, 0], [math.sin(a), 0, math.cos(a)]]), (xc + .062 * k * math.cos(a), .1355 * k, z0 + .125 * k + .062 * k * math.sin(a))))
        b.add(rbox("PULL GRIP", "rubber", (.055 * k, .020, .016), (xc - .05 * k, .106 * k, z0 + .222 * k), .005 if cl else 0, 1 if cl else 0))
        b.add(rbox("AIR FILTER", "plastic", (.10 * k, .085 * k, .10 * k), (xc - .10 * k, -.095 * k, z0 + .19 * k), .014 * k if cl else 0, 2 if cl else 0))
        b.add(rbox("SILENCER", "worn", (.13 * k, .065 * k, .095 * k), (xc + .06 * k, -.115 * k, z0 + .21 * k), .018 * k if cl else 0, 2 if cl else 0))
        g = [rbox("SILENCER GUARD", "steel", (.145 * k, .003, .009 * k), (xc + .06 * k, -.158 * k, z0 + (.168 + .021 * i) * k), 0, 0) for i in range(5)] + [rbox("SILENCER GUARD", "steel", (.008, .045 * k, .10 * k), (xc + d * k, -.137 * k, z0 + .21 * k), 0, 0) for d in (-.008, .128)]
        b.add(*g)
    tz = z0 + min(.235 * k + .015, h - .115 * k - r)                  # the tank on top of the block
    b.add(X.pressed("FUEL TANK", "body", [(-.115 * k, -.10 * k), (.10 * k, -.10 * k), (.10 * k, .10 * k), (-.115 * k, .10 * k)], .035 * k, TOP, tz, tz + .085 * k, (.018 * k, .026 * k), pick(7, 2, 1), pick(5, 1, 1)).moved(t=(xc - .02 * k, 0, 0)))
    b.add(rbox("TANK FOOT", "blackpaint", (.10 * k, .12 * k, max(tz - z0 - .175 * k, .02)), (xc - .02 * k, 0, (tz + z0 + .175 * k) / 2), 0, 0))
    if near:
        b.add(*[q.moved(aim((0, 0, 1)), (xc - .06 * k, 0, tz + .084 * k)) for q in (X.turned("TANK CAP", "plastic", [(0, 0), (.027, 0), (.027, .016), (.022, .022), (0, .022)], pick(24, 10, 5)),)])
    for y in BOTH:                                                    # the cage: two hoops, bars between them
        ye = y * (w - r)
        b.add(tube("CAGE", "body", bent([(x0 + r, ye, z0), (x0 + r + .03 * L, ye, zt - r), (x1 - r - .03 * L, ye, zt - r), (x1 - r, ye, z0)], .06 * s + .02, pick(8, 3, 1)), r, pick(14, 7, 4)))
        for x in (x0 + r, x1 - r) if near else ():
            b.add(rbox("CAGE FOOT", "body", (.07, 2 * r + .012, .008), (x, ye, z0 + .004), 0, 0), *few([X.screw((x + d, ye, z0 + .008), (0, 0, 1), .009) for d in (-.026, .026)]))
        if near:
            b.add(*few(X.slab("NAME PLATE", "body", rounded([(xc - .16 * k, zt - .092 * s - r), (xc + .16 * k, zt - .092 * s - r), (xc + .16 * k, zt - r * .6), (xc - .16 * k, zt - r * .6)], .012, 4), SIDE, *sorted((y * (w - r - .003), y * (w - r + .003))), .001)))
            b.add(*letters(name(v), .046 * s, (xc, y * (w - r + .0036), zt - .046 * s - r * 1.9), (0, y, 0)))
    for x in (x0 + r + .025 * L, xc, x1 - r - .025 * L):
        b.add(tube("CAGE", "body", [(x, -w + r, zt - r - (.0 if x == xc else .005)), (x, w - r, zt - r - (.0 if x == xc else .005))], r * .9, pick(14, 7, 4)))
    b.boxes += [((.26 * k, .30 * k, h * .75), (xc, 0, z0 + .38 * h)), ((L, .03, .03), (xc, w - r, zt - r)), ((L, .03, .03), (xc, -w + r, zt - r))]


def on_top(b, v, p, cover, bow=None):
    closed(b, v, p, bow) if cover else motor(b, v, p)
    # ---- the eyes the handle hangs in, stops on both sides
    for y in BOTH:
        x, z, r = p["hx"], p["hz"], .034 * p["s"] ** .5
        ya = y * (p["hw"] + .014)
        o = rounded([(p["x0"] + .06, p["z"] + .004), (x + .02, z + r * 1.0), (x - r * .9, z + r * .4), (x - r * .5, z - r * .95), (p["x0"] - .002, p["z"] - .040)], [.01, r * .7, r * .6, r * .6, .01], pick(6, 1, 1))
        b.add(X.slab("HANDLE EAR", "blackpaint", K._ccw(np.array(o)), SIDE, *sorted((ya, ya + y * .008)), pick(.002, 0, 0), seg=1))
    b.add(tube("HANDLE PIN", "zinc", [(p["hx"], -p["hw"] - .030, p["hz"]), (p["hx"], p["hw"] + .030, p["hz"])], .009, pick(12, 6, 4)))
    b.add(*few([X.screw((p["hx"], y * (p["hw"] + .024), p["hz"]), (0, y, 0), .020, "zinc") for y in BOTH]))


# --------------------------------------------------------------------------------------------- the roller
def drums(cover):
    @drawn
    def make(v):
        b, p = Bench(v), places(v)
        s, R, D, W = p["s"], v.tyre_r, p["D"], v.width / 2
        zc, xr, zb = R * .985, -v.wheelbase, p["z"]
        near = X.near()
        a, c = .30 * R, .62 * R                                       # the side plates: both drums turn between them
        o = [(xr - c, zb), (xr - a, zc - a), (xr + a, zc - a), (xr + a + .22 * R, zc + .55 * R), (-a - .22 * R, zc + .55 * R), (-a, zc - a), (a, zc - a), (c, zb)]
        o = rounded(o, [.02, .27 * R, .27 * R, .15 * R, .15 * R, .27 * R, .27 * R, .02], pick(6, 1, 1))
        y0 = D + .012
        for e in BOTH:
            b.add(X.slab("DRUM CHEEK", "blackpaint", K._ccw(np.array(o)), SIDE, *sorted((e * y0, e * (W - .016))), pick(.003, 0, 0), seg=1))
            for x in (0.0, xr):
                b.add(tube("AXLE STUB", "castiron", [(x, e * (.9 * D - .05 - .01), zc), (x, e * (y0 + .01), zc)], .16 * R, pick(24, 10, 5)))
                b.add(*hub(x, zc, W - .017, W, .15 * R, e, "castiron"))
            if near:                                                  # the chain case along one side, plugs on it
                b.add(X.slab("CHAIN CASE", "body", K._ccw(np.array(rounded([(xr + .1 * R, zc + .62 * R), (-.1 * R, zc + .62 * R), (-.1 * R, zb - .02), (xr + .1 * R, zb - .02)], .03, pick(5, 1, 1)))), SIDE, *sorted((e * (W - .017), e * (W - .004))), pick(.004, 0, 0), seg=1))
                b.add(*few([X.screw((x, e * (W - .004), z), (0, e, 0), .010) for x in np.linspace(xr + .22 * R, -.22 * R, 4) for z in (zc + .70 * R, zb - .035)]))
        b.add(X.slab("BED", "blackpaint", rounded([(p["x0"], -W + .02), (p["x1"], -W + .02), (p["x1"], W - .02), (p["x0"], W - .02)], .03, pick(5, 1, 1)), TOP, zb - .012, zb, pick(.003, 0, 0), seg=1))
        b.add(rbox("BED", "blackpaint", (p["x1"] - p["x0"] - .10, 2 * D - .06, zb - .010 - (2 * R + .024)), ((p["x0"] + p["x1"]) / 2, 0, (zb - .010 + 2 * R + .024) / 2), 0, 0))
        for x, way in ((0.0, 1), (xr, -1)):                           # a scraper outside, one between the drums
            for w_, up in ((way, 52), (-way, 62)):
                q = math.radians(up)
                ps = scraper(R, D - .015, w_, up, arms=[-.7 * D, .7 * D], beam=(w_ * (R + .13) * math.cos(q) * .92, zb - zc - .006))
                b.add(*[k.moved(t=(x, 0, zc)) for k in ps if near or (w_ == way and "BAR" in k.name)])
        on_top(b, v, p, cover)
        if near:                                                      # the water tank in front of the engine is the bed's own; the pipes that wet the drums
            for x in (0.0, xr):
                b.add(tube("WATER PIPE", "zinc", [(x, -D + .03, 2 * R + .018), (x, D - .03, 2 * R + .018)], .009, pick(8, 4, 3)))
        b.boxes += [((p["x1"] - p["x0"], 2 * W - .04, zb - 2 * R - .02), ((p["x0"] + p["x1"]) / 2, 0, (zb + 2 * R + .02) / 2)), ((v.wheelbase + 2 * a, .012, R), (xr / 2, y0 + .006, zc + .2 * R)), ((v.wheelbase + 2 * a, .012, R), (xr / 2, -y0 - .006, zc + .2 * R))]
        return b.done()
    return make


# --------------------------------------------------------------------------------------------- the plate
@drawn
def base(v):
    """The plate itself, bent up in front and behind so that it does not dig in; on it the case with the weights that shake it, the feet of the rubber mounts."""
    p = places(v)
    s, L0, L1, W = p["s"], v.rear, v.nose, v.width / 2
    near, t, L = X.near(), .016 * s + .004, v.nose - v.rear
    up, back = .26 * L, .16 * L if p["flat"] else .26 * L             # how far each end is bent up
    lift, lb = .42 * up, .22 * back if p["flat"] else .42 * back
    under = [(L0, lb), (L0 + back, 0), (L1 - up, 0), (L1, lift)]
    a = rounded([(L0, lb), (L0 + back, 0), (L1 - up, 0), (L1, lift), (L1 - .004, lift + t), (L1 - up, t), (L0 + back, t), (L0 + .004, lb + t)], [.004, .12 * s, .12 * s, .004, .004, .10 * s, .10 * s, .004], pick(8, 2, 1))
    out = [X.slab("BASE PLATE", "castiron", K._ccw(np.array(a)), SIDE, -W, W, pick(.004, 0, 0), seg=1)]
    out += [X.slab("PLATE RIB", "castiron", K._ccw(np.array(rounded([(L0 + .5 * back, .5 * lb), (L0 + .6 * back, p["z"] * .42), (L1 - .75 * up, p["z"] * .42), (L1 - .20 * up, lift * .80), (L1 - up, .004), (L0 + back, .004)], .02, pick(4, 1, 1)))), SIDE, y - .007, y + .007, 0) for y in (-.52 * W, .52 * W)]
    xe, ze, r = L1 - up - .16 * L * (1 if p["flat"] else 1.3), .092 * s + .01, .066 * s   # the shaker
    out.append(tube("SHAKER", "castiron", [(xe, -.60 * W, ze), (xe, .60 * W, ze)], r, pick(36, 14, 7)))
    out.append(rbox("SHAKER FOOT", "castiron", (2.3 * r, 1.0 * W, ze), (xe, 0, ze / 2 + .004), 0, 0))
    for e in BOTH if near else ():
        out.append(X.turned("SHAKER COVER", "castiron", [(0, 0), (r * 1.12, 0), (r * 1.12, .012), (0, .016)], pick(36, 14, 6)).moved(aim((0, e, 0)), (xe, e * .60 * W, ze)))
        out += few([X.screw((xe + r * .92 * math.cos(q), e * (.60 * W + .012), ze + r * .92 * math.sin(q)), (0, e, 0), .011) for q in np.radians(range(0, 360, 60))])
    m, zm = .025 * s + .006, p["z"] - .045 * s - .012
    for x in (p["x0"] + .06, p["x1"] - .06):                          # rubber mounts between plate and engine bed
        for y in BOTH:
            ya = y * (p["w"] - .045)
            zf = max(0.0, lb * (L0 + back - x) / back, lift * (x - L1 + up) / up)
            out.append(X.turned("MOUNT FOOT", "castiron", [(0, zf + .004), (m * 1.5, zf + .004), (m * 1.1, zm), (0, zm)], pick(20, 8, 4)).moved(aim((0, 0, 1)), (x, ya, 0)))
            out.append(X.turned("RUBBER MOUNT", "rubber", [(0, zm), (m, zm), (m * 1.18, (zm + p["z"] - .012) / 2), (m, p["z"] - .012), (0, p["z"] - .012)], pick(20, 8, 4)).moved(aim((0, 0, 1)), (x, ya, 0)))
    m_ = X.Model(out) if hasattr(X, "Model") else None
    del m_, under
    return out


def plate(cover):
    @drawn
    def make(v):
        b, p = Bench(v), places(v)
        W, zb, near = p["w"], p["z"], X.near()
        b.add(X.slab("BED", "blackpaint", rounded([(p["x0"], -W), (p["x1"], -W), (p["x1"], W), (p["x0"], W)], .035, pick(6, 1, 1)), TOP, zb - .012, zb, pick(.003, 0, 0), seg=1))
        b.add(rbox("BED BEAM", "blackpaint", (p["x1"] - p["x0"] - .05, .030, .030), ((p["x0"] + p["x1"]) / 2, W - .10, zb - .026), 0, 0), rbox("BED BEAM", "blackpaint", (p["x1"] - p["x0"] - .05, .030, .030), ((p["x0"] + p["x1"]) / 2, -W + .10, zb - .026), 0, 0))
        on_top(b, v, p, cover, (p["x0"] + p["x1"]) / 2)
        if near:                                                      # the belt from the engine down to the shaker, in its guard
            L = v.nose - v.rear
            xe, ze, s = v.nose - .26 * L - .16 * L * (1 if p["flat"] else 1.3), .092 * p["s"] + .01, p["s"]
            xm = (p["x0"] + p["x1"]) / 2
            y = -.70 * v.width / 2 if p["flat"] else -.72 * v.width / 2
            o = rounded([(xe - .075 * s, ze + .02 * s), (xe + .075 * s, ze + .02 * s), (xm + .05 * s, zb + .16 * s), (xm - .05 * s, zb + .16 * s)] if xe > xm else [(xe - .075 * s, ze + .02 * s), (xe + .075 * s, ze + .02 * s), (xm + .06 * s, zb + .16 * s), (xm - .06 * s, zb + .16 * s)], .035 * s, pick(6, 1, 1))
            if not cover:
                b.add(X.slab("BELT GUARD", "blackpaint", K._ccw(np.array(o)), SIDE, y - .030, y + .012, pick(.006, 0, 0), seg=1))
        # ---- the lifting eye over the middle, on a hoop of its own
        if cover:
            xm = (p["x0"] + p["x1"]) / 2
            b.add(tube("LIFTING BOW", "blackpaint", bent([(xm, -W + .004, zb - .006), (xm, -W + .004, v.deck + .035), (xm, W - .004, v.deck + .035), (xm, W - .004, zb - .006)], .07, pick(8, 3, 1)), .012, pick(12, 6, 4)))
            b.add(X.slab("LIFTING EYE", "blackpaint", rounded([(xm - .05, v.deck + .030), (xm + .05, v.deck + .030), (xm + .035, v.deck + .105), (xm - .035, v.deck + .105)], .03, pick(5, 1, 1)), SIDE, -.006, .006, 0, holes=[K.circle(xm, v.deck + .072, .018, pick(20, 8, 0))] if near else []))
        b.boxes += [((p["x1"] - p["x0"], 2 * W, .04), ((p["x0"] + p["x1"]) / 2, 0, zb - .02))]
        return b.done()
    return make


# --------------------------------------------------------------------------------------------- the handle
def handle(loop):
    @drawn
    def make(v):
        """Two flat bars from the hinge, a bar with grips at the end: what makes it go, the throttle, the red button that stops it."""
        p = places(v)
        s, w = p["s"], p["hw"]
        A, B = np.array([p["hx"], p["hz"]]), np.array([p["ex"], p["ez"]])
        d = (B - A) / np.linalg.norm(B - A)
        g = np.array([-d[1], d[0]]) * (1 if d[0] < 0 else 1)
        g = g if g[1] > 0 else -g                                     # square to the handle, up
        L = np.linalg.norm(B - A)
        at = lambda u, f=0.0: tuple(A + d * u + g * f)                # noqa: E731
        near, r = X.near(), .013 * s + .004
        out = []
        P = lambda u, y, f=0.0: (at(u, f)[0], y, at(u, f)[1])         # noqa: E731
        for y in BOTH:
            out.append(tube("HANDLE BAR", "body" if loop else "blackpaint", bent([P(.02, y * w), P(.62 * L, y * w), P(L, y * (w + (.05 if loop else .0)), .06), *([P(L, 0, .06)] if loop else [])], .09, pick(8, 3, 1)), r, pick(14, 7, 4)))
            out.append(X.slab("HANDLE EYE", "castiron", K.circle(A[0], A[1], .024 * s ** .5 + .006, pick(24, 9, 5)), SIDE, y * w - .012, y * w + .012, 0))
            if near:
                q = (L, L - .13) if not loop else ()
                if q:
                    e = P(L, y * w, .06)
                    k = P(L - .15, y * w, .037)
                    out.append(tube("GRIP", "rubber", [k, tuple(np.array(e) + (np.array(e) - np.array(k)) * .06)], r + .005, pick(16, 8, 4)))
        out.append(tube("HANDLE CROSS TUBE", "body" if loop else "blackpaint", [P(.40 * L, -w), P(.40 * L, w)], r * .9, pick(12, 6, 4)))
        if not loop:
            out.append(tube("HANDLE CROSS TUBE", "blackpaint", [P(.80 * L, -w, .02), P(.80 * L, w, .02)], r * .9, pick(12, 6, 4)))
        if near:
            c = P(.80 * L, 0, .02 + (.030 if not loop else .02))      # the box with the switch, the hour meter, the stop button
            T = np.array([[d[0], 0, g[0]], [0, 1.0, 0], [d[1], 0, g[1]]])
            T[:, 1] = np.cross(T[:, 2], T[:, 0])
            if loop:
                out.append(tube("HANDLE CROSS TUBE", "body", [P(.80 * L, -w - .03, .02), P(.80 * L, w + .03, .02)], r * .8, pick(12, 6, 4)))
            out.append(rbox("CONTROL BOX", "plastic", (.10, min(.15, 2 * w - .04), .045), (0, 0, 0), .010 if K.close() else 0, 1 if K.close() else 0).moved(T, c))
            top = lambda x, y, z: tuple(np.array(c) + T @ np.array((x, y, z)))        # noqa: E731
            out += few(X.turned("STOP BUTTON", "gasred", [(0, 0), (.011, 0), (.011, .010), (.017, .012), (.017, .022), (0, .024)], 20).moved(aim(g[0] * np.array([1.0, 0, 0]) + g[1] * np.array([0, 0, 1.0])), top(.012, .038, .020)),
                       X.turned("HOUR METER", "ink", [(0, 0), (.020, 0), (.020, .004), (0, .004)], 24).moved(aim((g[0], 0, g[1])), top(.012, -.024, .020)),
                       X.turned("KEY SWITCH", "zinc", [(0, 0), (.010, 0), (.010, .008), (0, .008)], 14).moved(aim((g[0], 0, g[1])), top(-.030, .010, .020)))
            # the lever for forwards and backwards, the throttle's lever and its cable
            out.append(tube("TRAVEL LEVER", "zinc", bent([P(.80 * L, -.062, .03), P(.86 * L, -.062, .16), P(.90 * L, -.062, .165)], .03, pick(6, 2, 1)), .006, pick(8, 5, 3)))
            out += few(X.turned("LEVER KNOB", "rubber", [(0, -.016), (.012, -.012), (.016, 0), (.012, .012), (0, .016)], 16).moved(aim((d[0], 0, d[1])), P(.90 * L + .008, -.062, .165)))
            out.append(tube("CABLE", "hose", K.through([P(.76 * L, .02, .03), P(.60 * L, .4 * w, -.01), P(.44 * L, .8 * w, .022), P(.10 * L, .86 * w, .020)], pick(.02, .10, .2)), .0055, pick(8, 4, 3)))
        return out
    return make


def folds(shape, hi):
    def rig(v, base):
        p, f = places(v), {i: getattr(v, i) for i in ASKS}
        x, z = p["hx"], p["hz"]
        d = np.array([p["ex"] - x, p["ez"] - z])
        d /= np.linalg.norm(d)
        g = np.array([-d[1], d[0]]) * (-1 if d[0] < 0 else 1)
        w = .86 * p["hw"]
        a = (x + .10 * d[0] + .020 * g[0], z + .10 * d[1] + .020 * g[1])
        r = Rig([Move("handle", "Handle", -12.0, hi, "°", 1)], [Node("handle", "Handle", base, (x, 0.0, z), "y", lambda q, at: q["handle"])], [Put(shape, f, "handle", kind="arm")])
        r.lines.append(hose("hose_handle", "Cable to the engine", base, (base, (p["x0"] + .035, w, p["z"] + .06)), (-1, 0, .2), ("handle", (a[0], w, a[1])), (-d[0], 0, -d[1]), .0055, 1.05))
        r.marks = [("handle", (p["ex"], y * p["hw"], p["ez"] + .03)) for y in BOTH]
        return r
    return rig


def rows(v):
    b = round(wide(v) / 2, 4)
    return [(0.0, b, True, False, True, False), (-v.wheelbase, b, True, False, True, False)]


def small(v, rig):
    rig.puts = [q for q in rig.puts if q.kind != "axle"]
    for q in rig.puts:
        q.shape, q.v = "drum_hand", {**q.v, "tyre_w": wide(v)}
    for i, t in (("wheel_fl", "Front drum, left half"), ("wheel_fr", "Front drum, right half"), ("wheel_rl", "Rear drum, left half"), ("wheel_rr", "Rear drum, right half")):
        rig.nodes[i].name = t
    return rig


MODULES = (
    Body("hand_roller", "Engine under a cover", drums(True), weight=4, asks=ASKS), Body("hand_roller_open", "Engine in a cage of tube", drums(False), weight=2, asks=ASKS),
    Body("plate_top", "Engine under a cover", plate(True), weight=3, asks=ASKS), Body("plate_top_open", "Engine in a cage of tube", plate(False), weight=3, asks=ASKS),
    Run("hand_drums", "Two small drums", None, weight=1, asks=(*ASKS, "steer"), wheels=rows, steers=("skid",), shapes={"wheel": "drum_hand", "axle": "axle"}, more=small),
    Run("shake_plate", "Plate that shakes", base, weight=1, asks=ASKS, tracks=True, steers=("skid",)),
    Extra("handle_loop", "Handle, one round bar", None, weight=2, asks=ASKS, rig=folds("handle_loop", 60.0)), Extra("handle_grips", "Handle with two grips", None, weight=3, asks=ASKS, rig=folds("handle_grips", 60.0)),
    Shape("handle_loop", "Handle", handle(True), asks=ASKS), Shape("handle_grips", "Handle", handle(False), asks=ASKS))
del FRONT, grip
