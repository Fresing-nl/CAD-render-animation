"""The roller with two steel drums (task 0891g): two halves that hold a drum each in a yoke, the joint between them that bends, rocks and – on a large one –
slides sideways, the water that keeps the drums wet, the bars that scrape them.

The numbers belong to a 10 t; ``s`` = ``n["big"]`` = this one's size against that. A half is drawn about its own drum: ``d`` = +1 the front one, -1 the rear one.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import SIDE, TOP, cross, m3, prism, rbox
from ._kit import Bench, Body, Move, Node, Put, Ram, Run, Shape, hose
from .loader_bodies import ears, ladder, rail
from .roller_parts import aim, hub, scraper, wide
from .site_shell import grip, latch, letters, shell, tread, z_at

ASKS = ("rear", "nose", "under", "floor", "deck", "seat", "room", "width", "wheelbase", "waist", "tyre_r", "tyre_w", "lifts", "n", "exhaust")
ABOUT_X = np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])
FACING = np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]])


@dataclass(frozen=True)
class Look:
    nose: float = .20                                                 # how round the covers' upper outer edge is
    slope: float = .22                                                # how much the front one falls to its drum, for a look at it
    edge: float = .050
    yoke: str = "blackpaint"
    old: bool = False


NOW, OLD = Look(), Look(.05, .03, .016, "body", True)


def places(v) -> dict:
    n = dict(v.n)
    s = n["big"]
    R = v.tyre_r
    zc = R * .985
    z0 = zc + R + .055                                                # a cover's underside
    mid = min(zc + .16 * s, v.floor - .34 * s)                        # the joint's middle
    return {"s": s, "zc": zc, "z0": z0, "zj": mid, "up": mid + .17 * s, "lo": mid - .17 * s, "crab": n["crab"], "cyl": mid - .30 * s, "half": v.width / 2 - .045 * s, "y0": wide(v) + .014, "D": wide(v)}


def yoke(b, v, q, d):
    """What holds a drum: two cheeks down to its middle, a neck to the joint, two pairs of bars that scrape, two pipes that wet it."""
    p = places(v)
    s, R, W, D, zc, z0, y0 = p["s"], v.tyre_r, v.width / 2, p["D"], p["zc"], p["z0"], p["y0"]
    xa = 0.0 if d > 0 else -v.wheelbase
    near = X.near()
    X_ = lambda x: xa + d * x                                         # noqa: E731   x from the drum's middle, + = away from the joint
    top, r = .62 * R, .30 * R
    a = np.linspace(-math.pi, 0, pick(18, 8, 3))
    o = [(X_(top), z0 + .06 * s), (X_(-top), z0 + .06 * s), (X_(-top), z0 - .06 * s), *[(X_(r * math.cos(t)), zc + r * math.sin(t)) for t in a], (X_(top), z0 - .06 * s)]
    for e in BOTH:
        b.add(X.slab("DRUM CHEEK", q.yoke, K._ccw(np.array(o)), SIDE, *sorted((e * y0, e * (W - .012 * s))), pick(.006, 0, 0), seg=1))
        b.add(tube("AXLE STUB", "castiron", [(xa, e * (.9 * D - (.05 if R < .5 else .10) - .01), zc), (xa, e * (y0 + .01), zc)], .16 * R, pick(28, 12, 6)))
        b.add(*hub(xa, zc, W - .016 * s, W + .014 * s, .19 * R, e, "castiron" if q.old else "blackpaint"))
        if near:                                                      # ribs that stiffen a cheek, a pipe down to the motor
            b.add(*few(tube("HOSE", "hose", K.through([(X_(-.10 * R), e * (W + .006), zc + .10 * R), (X_(-.24 * R), e * (W + .012), zc + .42 * R), (X_(-.42 * R), e * (W + .006), zc + .80 * R), (X_(-.50 * R), e * (W - .004), z0 - .02)], .02), .010, 8)))
    # ---- the neck
    xw = v.waist + d * .20 * s
    h = .24 * s
    c = [(xw, p["lo"] - .07 * s), (xw, p["up"] + .09 * s), (xw + d * .10 * s, z0 + .06 * s), (X_(-.30 * R), z0 + .06 * s), (X_(-.30 * R), z0 + .012), (X_(-.56 * R), z0 + .004), (X_(-R - .05), zc + .48 * R), (X_(-R - .05), p["lo"] - .07 * s)]
    if d < 0:                                                         # this half's plates of the joint stand on its end
        c[0], c[1] = (v.waist - .24 * s, c[0][1]), (v.waist - .24 * s, c[1][1])
    if abs(c[0][0] - c[-1][0]) > .03:
        b.add(X.slab("NECK", q.yoke, X.less(K._ccw(rounded(c, [.02, .05 * s, .05 * s, 0, 0, .08 * s, .10 * s, .03], pick(5, 1, 1)))), SIDE, -h, h, pick(.010, 0, 0), seg=pick(3, 1, 1)))
    b.add(rbox("TOP PLATE", q.yoke, (2 * top, 2 * y0 + .02, .030 * s), (xa, 0, z0 + .030 * s), 0, 0))
    # ---- scrapers and water on both sides of the drum
    for way in BOTH:
        up = 50
        x, z = math.cos(math.radians(up)), math.sin(math.radians(up))
        ps = scraper(R, D - .02, way, up, arms=[-.6 * D, .6 * D], beam=(way * (R + .13) * x, R + .060 + .046 * s), mat="blackpaint")
        b.add(*[k.moved(t=(xa, 0, zc)) for k in ps if near or "BAR" in k.name])
        if near:
            xs, zs = xa + way * (R * .80), zc + R * .92 + .01
            b.add(tube("WATER PIPE", "zinc", [(xs, -D + .05, zs), (xs, D - .05, zs)], .012, pick(8, 4, 3)))
            m = max(4, round(D * 9))
            b.add(*few([X.turned("NOZZLE", "brass", [(0, 0), (.010, 0), (.007, .022), (0, .022)], 8).moved(aim((-way * .5, 0, -.85)), (xs, y, zs - .008)) for y in np.linspace(-D + .10, D - .10, m)]))
            b.add(*(rbox("PIPE BRACKET", "blackpaint", (.016, .024, z0 + .050 * s + .012 - zs), (xs, y, (z0 + .050 * s + .012 + zs) / 2), 0, 0) for y in (-.72 * D, .72 * D)))


def cover(b, v, q, d, P, rr, half, cut, **more):
    p = places(v)
    s = p["s"]
    cuts = []
    if cut and X.near():
        cuts = [m3.Manifold.cylinder(3.0, cut, cut, pick(120, 80, 16)).translate((v.waist, 0, 0))]
    b.add(*shell("WATER TANK" if d > 0 else "HOOD", "body", P, rr, half, q.edge * s, cuts=cuts, **more))


def front(q):
    @drawn
    def make(v):
        b, p = Bench(v), places(v)
        s, z0, half, near = p["s"], p["z0"] + .046 * p["s"], p["half"], X.near()
        yoke(b, v, q, 1)
        flange(b, v, q)
        # ---- the water tank over the drum, hollow behind so that the driver's place turns in it
        room = math.hypot(v.seat[0] + v.room[0] / 2 - v.waist, v.room[1] / 2) + .06 + .05 * s + p["crab"] * .75
        x0, x1 = v.waist + math.sqrt(max(room ** 2 - half ** 2, .01)), v.nose
        xm = v.waist + room
        zt = dict(v.n)["tank"]
        P = [(x0, z0), (x0, zt), (xm + .30 * (x1 - xm), zt), (x1 - .03 * s, zt - q.slope * s), (x1, z0)]
        e = q.edge * s
        rr = [1.2 * e, 1.2 * e, .35 * s, max(q.nose * s, 1.2 * e), 1.2 * e]
        big = rounded([(xm - .02, z0 + .07 * s), (x1 - .16 * s, z0 + .07 * s), (x1 - .16 * s, zt - q.slope * s - .02 * s), (xm + .10 * s, zt - .10 * s), (xm - .02, zt - .10 * s)], .04 * s, pick(5, 1, 1))
        cover(b, v, q, 1, P, rr, half, room, gaps=(big,))
        for y in BOTH if near else ():
            b.add(*few(X.slab("WATER GAUGE", "lens_white", rounded([(x1 - .10 * s, z0 + .10 * s), (x1 - .075 * s, z0 + .10 * s), (x1 - .075 * s, zt - q.slope * s - .10 * s), (x1 - .10 * s, zt - q.slope * s - .10 * s)], .012 * s, 4), SIDE, *sorted((y * (half - .004), y * (half + .003))), .002)))
        for y in ((.45 * half, -.45 * half) if s > .8 else (.4 * half,)) if near else ():
            b.add(*[k.moved(aim((0, 0, 1)), (xm + .22 * (x1 - xm), y, zt - .002)) for k in (X.turned("WATER CAP", "plastic", [(0, 0), (.070 * s + .01, 0), (.070 * s + .01, .020), (.058 * s + .01, .034), (0, .034)], pick(26, 10, 6)),)])
        for y in BOTH if s <= .8 else ():                             # (a small one's hood is too short for its name)
            b.add(*letters(name(v), .13 * s, ((xm + x1) / 2 - .04 * s, y * (half + .0008), z0 + .5 * (zt - q.slope * .6 * s - z0)), (0, y, 0)))
        # lamps in its nose
        zl = z0 + (zt - q.slope * s - z0) * .48
        for y in BOTH if near else ():
            lamp(b, x1 - .012 * s, y * (half - .17 * s), zl, y, s)
        if near:                                                      # its handle, eyes to tie it down by
            b.add(*grip((x1 - .05 * s, .14 * s, zt - q.slope * s - .055 * s), (x1 - .05 * s, -.14 * s, zt - q.slope * s - .055 * s), (.8, 0, .6), .010, .05) if not q.old and K.close() else ())
            b.add(*(X.slab("TIE DOWN EYE", q.yoke, rounded([(v.tyre_r * .5, z0 - .045 * s), (v.tyre_r * .5 + .10 * s, z0 - .045 * s), (v.tyre_r * .5 + .10 * s, z0 - .13 * s), (v.tyre_r * .5, z0 - .13 * s)], .03 * s, pick(4, 1, 1)), SIDE, *sorted((y * (v.width / 2 - .014 * s), y * (v.width / 2 + .004))), 0) for y in BOTH))
        b.boxes = [((x1 - xm, 2 * half, zt - z0 - .1 * s), ((x1 + xm) / 2, 0, (zt + z0) / 2 - .05 * s))]
        return b.done()
    return make


def name(v) -> str:
    return f"FR {v.lifts:.0f}" if v.lifts >= 3.5 else f"FR {v.lifts:.1f}"


def lamp(b, x, y, z, e, s):
    """A head lamp let into the front, the turn lamp outside it."""
    c = "L" if e > 0 else "R"
    w, h = .15 * s ** .5, .10 * s ** .5
    b.add(X.pressed("HEAD LAMP CASE", "plastic", [(y - w * .56, z - h * .62), (y + w * .56, z - h * .62), (y + w * .56, z + h * .62), (y - w * .56, z + h * .62)], .018, FACING, x - .03, x + .022, (.004, .010), pick(5, 2, 1), pick(3, 1, 1)))
    b.lamp("HEAD LAMP", f"dipped.{c}", "dipped", (.012, w * .90, h), (x + .019, y, z), (1, 0, 0), .008, "lens_glass")
    b.lamp("TURN LAMP", f"indicator_front.{c}", "indicator", (.016, w * .30, h), (x + .008, y + e * w * .70, z), (1, 0, 0), .006, "lens_amber", function="left" if e > 0 else "right")


def flange(b, v, q):
    """The front half's end at the joint: a round plate that rocks on the joint's."""
    p = places(v)
    s = p["s"]
    x = v.waist + .176 * s
    b.add(X.turned("FRAME FLANGE", q.yoke, [(0, x), (.200 * s, x), (.200 * s, x + .032 * s), (0, x + .032 * s)], pick(44, 18, 9)).moved(ABOUT_X, (0, 0, p["zj"])))
    b.add(*few([X.screw((x + .032 * s, .182 * s * math.cos(a), p["zj"] + .182 * s * math.sin(a)), (1, 0, 0), .014 * s) for a in np.radians(np.arange(15, 375, 30))]))


def rear(q):
    @drawn
    def make(v):
        b, p = Bench(v), places(v)
        s, z0, half, near = p["s"], p["z0"] + .046 * p["s"], p["half"], X.near()
        W = v.width / 2
        yoke(b, v, q, -1)
        # ---- the joint's plates and pins
        xf, r = v.waist - .22 * s, .042 * s
        for z in (p["up"], p["lo"]):
            for u in (.050 * s, -.050 * s):
                b.add(*ears("HINGE PLATE", q.yoke, xf, 0, .15 * s, z + u, .024 * s, v.waist, r))
            b.add(tube("HINGE PIN", "castiron", [(v.waist, 0, z - .085 * s), (v.waist, 0, z + .085 * s)], r, pick(22, 9, 5)))
            b.add(*few(X.slab("HINGE PIN CAP", "castiron", K.circle(v.waist, 0, r * 1.6, 24), TOP, z + .062 * s, z + .076 * s, .003), [X.screw((v.waist + r * 1.15 * math.cos(a), r * 1.15 * math.sin(a), z + .076 * s), (0, 0, 1), .011 * s) for a in np.radians(range(20, 380, 60))]))
        for z in (.045 * s, -.045 * s) if near else ():
            b.add(X.slab("CYLINDER FOOT", q.yoke, rounded([(xf - .16 * s, -.12 * s), (xf - .20 * s, -.35 * s), (xf - .30 * s, -.35 * s), (xf - .34 * s, -.12 * s)], .03 * s, pick(4, 1, 1)), TOP, p["cyl"] + z - .008 * s, p["cyl"] + z + .008 * s, 0))
        b.add(rbox("CYLINDER FOOT", q.yoke, (.20 * s, .10 * s, .16 * s), (xf - .25 * s, -.15 * s, p["cyl"] + .020 * s), 0, 0) if near else rbox("CYLINDER FOOT", q.yoke, (.2 * s, .2 * s, .1 * s), (xf - .25 * s, -.2 * s, p["cyl"] + .02 * s), 0, 0))
        b.add(tube("CYLINDER PIN", "castiron", [(xf - .25 * s, -.30 * s, p["cyl"] - .062 * s), (xf - .25 * s, -.30 * s, p["cyl"] + .062 * s)], .016 * s, pick(14, 6, 4)))
        # ---- the engine's hood over the rear drum
        xh, x0, zd = v.seat[0] - v.room[0] / 2 - .03, v.rear, v.deck
        P = [(xh, z0), (xh, zd), (x0 + .30 * s, zd - .03 * s), (x0 + .03 * s, zd - .14 * s), (x0, z0)] if not q.old else [(xh, z0), (xh, zd), (x0 + .03 * s, zd - .01), (x0, z0)]
        e = q.edge * s
        rr = [1.2 * e, 1.2 * e, .20 * s, max(q.nose * .8 * s, 1.2 * e), 1.2 * e] if not q.old else 1.3 * e
        xa, xb = x0 + .15 * s, xh - .06 * s
        big = rounded([(xa, z0 + .06 * s), (xb, z0 + .06 * s), (xb, zd - .10 * s), (xa, zd - .19 * s)], .04 * s, pick(5, 1, 1))
        h = zd - z0
        pk = [(xa + .09 * s, xa + .09 * s + (xb - xa) * .40, z0 + .13 * s, z0 + .13 * s + h * .38, 6)]
        b.add(*shell("HOOD", "body", P, rr, half, e, gaps=(big,), pockets=pk, back=(half * .62, z0 + .10 * s, zd - .24 * s, 8), top=(xh - .16 * s,)))
        for y in BOTH:
            if near:
                b.add(*latch(xb - .07 * s, y * half, z0 + .30 * s, y))
                b.add(rbox("REAR LAMP", "plastic", (.026, .10 * s + .02, .22 * s), (x0 - .004, y * half * .82, z0 + .24 * s), .008 if K.close() else 0, 1 if K.close() else 0))
                for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                    b.lamp("REAR LAMP", f"{nm}.{'L' if y > 0 else 'R'}", fn, (.010, .080 * s + .01, .058 * s), (x0 - .020, y * half * .82, z0 + (.17 + .070 * i) * s), (-1, 0, 0), .005, mm, **({"function": "left" if y > 0 else "right"} if fn == "indicator" else {}))
            b.add(*letters(name(v), .15 * s, ((pk[0][1] + xb) / 2 + .005 * s, y * (half + .0008), z0 + h * .60), (0, y, 0)) if s > .8 else ())
        # ---- the platform under the driver on its frame, steps up on both sides
        c1, c0, hw = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2, v.room[1] / 2
        zp = v.floor - .012
        b.add(X.slab("PLATFORM", "blackpaint", rounded([(c0 - .02, -hw - .02), (c1 + .015, -hw + .04), (c1 + .015, hw - .04), (c0 - .02, hw + .02)], .05, pick(5, 1, 1)), TOP, zp - .050, zp, pick(.004, 0, 0), seg=1))
        zn = min(p["z0"] + .06 * s, zp - .05)
        b.add(rbox("CAB BEAM", "chassis", (.14 * s, 2 * hw - .12, .07 * s), (v.waist - .34 * s, 0, zp - .045 - .035 * s), 0, 0), rbox("CAB POST", "chassis", (.12 * s, .40 * s, max(zp - .05 - p["up"] + .06 * s, .04)), (v.waist - .34 * s, 0, (zp - .05 + p["up"] - .06 * s) / 2), 0, 0),
              rbox("CAB BEAM", "chassis", (.10 * s, 2 * hw - .12, max(zp - .04 - p["z0"], .03)), (c0 + .06 * s, 0, (zp - .04 + p["z0"]) / 2), 0, 0))
        xs1 = v.waist - .18 * s
        xs0 = max(xs1 - .46 * s, -v.wheelbase + v.tyre_r + .09)
        lo = max(.34, .62 * p["zc"])
        if xs1 - xs0 > .18 and zp - lo > .3:
            for y in BOTH:
                b.add(*ladder(xs0, xs1, y * (hw - .04), lo, zp - .045, y, max(1, round((zp - lo) / .36))))
                b.add(rbox("STEP BRACKET", "chassis", (.05, hw - .10 - .20 * s, .04), (xs1 - .03, y * (hw - .10 + .20 * s) / 2, zp - .10 * s - .02), 0, 0))
        b.boxes = [((xh - x0, 2 * half, zd - z0), ((xh + x0) / 2, 0, (zd + z0) / 2)), ((c1 - c0, 2 * hw, .06), ((c0 + c1) / 2, 0, zp - .03))]
        del zn, W
        return b.done()
    return make


@drawn
def waist(v):
    """The joint's middle: eyes on the upright pins, and the plate the front half rocks on; on a large one two bars across on which that plate slides."""
    p = places(v)
    s, x, r = p["s"], v.waist, .042 * p["s"]
    out = []
    for z in (p["up"], p["lo"]):
        out.append(X.turned("JOINT EYE", "castiron", [(0, -.032 * s), (r * 1.9, -.032 * s), (r * 1.9, .032 * s), (0, .032 * s)], pick(30, 13, 7)).moved(aim((0, 0, 1)), (x, 0, z)))
        out.append(X.slab("JOINT", "castiron", [(x + .02, -r * 1.5), (x + .11 * s, -.12 * s), (x + .11 * s, .12 * s), (x + .02, r * 1.5)], TOP, z - .030 * s, z + .030 * s, pick(.005, 0, 0), seg=1))
    h = .12 * s + p["crab"]
    out.append(X.slab("JOINT", "castiron", [(x + .075 * s, p["lo"] - .034 * s), (x + .118 * s, p["lo"] - .034 * s), (x + .118 * s, p["up"] + .034 * s), (x + .075 * s, p["up"] + .034 * s)], SIDE, -h, h, pick(.006, 0, 0), seg=1))
    for z in (p["zj"] + .10 * s, p["zj"] - .10 * s) if p["crab"] else ():
        out.append(tube("SLIDE BAR", "chrome", [(x + .140 * s, -h - .02, z), (x + .140 * s, h + .02, z)], .020 * s, pick(18, 8, 4)))
        for e in BOTH:
            out.append(rbox("SLIDE FOOT", "castiron", (.075 * s, .030, .075 * s), (x + .130 * s, e * (h + .012), z), 0, 0))
    out.append(X.slab("JOINT", "castiron", [(x + .075 * s, p["cyl"] - .055 * s), (x + .118 * s, p["cyl"] - .055 * s), (x + .118 * s, p["lo"]), (x + .075 * s, p["lo"])], SIDE, -.12 * s, .06 * s, pick(.006, 0, 0), seg=1))
    for d in (.040, -.040):
        out.append(X.slab("CYLINDER EAR", "castiron", rounded([(x + .08 * s, -.08 * s), (x + .115 * s, -.10 * s), (x + .20 * s, -.24 * s), (x + .20 * s, -.325 * s), (x + .13 * s, -.325 * s), (x + .08 * s, -.20 * s)], .025 * s, pick(4, 1, 1)), TOP, p["cyl"] + (d - .009) * s, p["cyl"] + (d + .009) * s, 0))
    out.append(tube("CYLINDER PIN", "castiron", [(x + .165 * s, -.285 * s, p["cyl"] - .056 * s), (x + .165 * s, -.285 * s, p["cyl"] + .056 * s)], .016 * s, pick(14, 6, 4)))
    return out


@drawn
def carriage(v):
    """What slides on the joint's bars and carries the round plate."""
    p = places(v)
    s, x, z = p["s"], v.waist, p["zj"]
    if p["crab"]:
        a = [X.slab("CARRIAGE", "castiron", rounded([(-.13 * s, z - .15 * s), (.13 * s, z - .15 * s), (.13 * s, z + .15 * s), (-.13 * s, z + .15 * s)], .03 * s, pick(4, 1, 1)), FACING, x + .122 * s, x + .162 * s, pick(.004, 0, 0), seg=1)]
    else:
        a = []
    return [*a, X.turned("JOINT FLANGE", "castiron", [(0, x + (.155 if p["crab"] else .112) * s), (.200 * s, x + (.155 if p["crab"] else .112) * s), (.200 * s, x + .174 * s), (0, x + .174 * s)], pick(44, 18, 9)).moved(ABOUT_X, (0, 0, z))]


def rows(v):
    b = round(wide(v) / 2, 4)
    return [(0.0, b, True, False, True, False), (-v.wheelbase, b, True, False, True, False)]


ROCK, CRAB = Move("rock", "Front half rocks", -10.0, 10.0, "°", .5), Move("crab", "Drums side by side", -.17, .17, "m", .005)


def on_joint(drum, frame):
    def more(v, rig):
        p, f = places(v), {i: getattr(v, i) for i in ASKS}
        s, z, c = p["s"], round(p["zj"], 4), p["crab"]
        nodes = {}
        if c:
            nodes["crab"] = Node("crab", "Joint's slide", "front", (v.waist, 0.0, z), "slide", lambda q, at: q["crab"], (0.0, 1.0, 0.0))
            rig.moves.append(Move("crab", CRAB.label, -c, c, "m", .005))
        nodes["rock"] = Node("rock", "Front drum's frame", "crab" if c else "front", (v.waist, 0.0, z), "x", lambda q, at: q["rock"])
        rig.moves.append(ROCK if s > .8 else Move("rock", ROCK.label, -8.0, 8.0, "°", .5))
        for i, name in (("wheel_fl", "Front drum, left half"), ("wheel_fr", "Front drum, right half"), ("wheel_rl", "Rear drum, left half"), ("wheel_rr", "Rear drum, right half")):
            rig.nodes[i].name = name
            if i[6] == "f":
                rig.nodes[i].on = "rock"
        rig.nodes = {**nodes, **rig.nodes}
        rig.puts = [q for q in rig.puts if q.kind != "axle"]
        for q in rig.puts:
            q.shape, q.v = drum, {**q.v, "tyre_w": wide(v)}
        rig.puts += [Put("road_waist", f, "front", kind="body"), Put("road_carriage", f, "crab" if c else "front", kind="body"), Put(frame, f, "rock", kind="body")]
        rig.rams.append(Ram("steer", "Steering cylinder", ("body", (v.waist - .47 * s, -.30 * s, round(p["cyl"], 4))), ("front", (v.waist + .165 * s, -.285 * s, round(p["cyl"], 4))), .034 * s, (0, 0, 1)))
        rig.marks += [("rock", (v.tyre_r + .05 * s, e * v.width / 2, p["zj"])) for e in BOTH]               # the front half's corners swing out ahead
        for k, y in enumerate((.07, .13)):                            # oil and water for the front half, over the joint
            rig.lines.append(hose(f"hose_front_{k + 1}", ("Hose to the front drum", "Water to the front drum")[k], "body", ("body", (v.waist - .235 * s, y * s, p["up"] + .080 * s)), (1, 0, .35), ("rock", (v.waist + .22 * s, y * s, p["up"] + .10 * s)), (-1, 0, .35), .012 * s ** .5, 1.06))
        return rig
    return more


def run(i, label, drum, frame, weight):
    return Run(i, label, None, weight=weight, asks=(*ASKS, "steer"), wheels=rows, steers=("bent",), angle={"bent": 30.0}, shapes={"wheel": drum, "axle": "axle"}, moves=(ROCK, CRAB), more=on_joint(drum, frame))


MODULES = (
    Body("road_roller", "Today's", rear(NOW), weight=5, asks=ASKS), Body("road_roller_old", "Of the eighties", rear(OLD), weight=1, asks=ASKS), Shape("road_front", "Front half", front(NOW), asks=ASKS), Shape("road_front_old", "Front half", front(OLD), asks=ASKS),
    Shape("road_waist", "Joint", waist, asks=ASKS), Shape("road_carriage", "Joint's slide", carriage, asks=ASKS),
    run("road_drums", "Two smooth drums", "drum_road", "road_front", 5), run("road_split", "Two drums, each in two halves", "drum_split", "road_front", 2), run("road_old", "Two smooth drums, square cover", "drum_road", "road_front_old", 1))
del cross, prism, rail, tread, z_at
