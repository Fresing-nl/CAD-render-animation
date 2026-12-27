"""The dumpers on rubber tracks (task 0891f): the tracks themselves, the small one that is walked behind, the one whose whole top turns.

The numbers belong to ``k`` = 1, as the site dumper's; each size says its own ``k``.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, cross, plate, prism, rbox, solid
from ..machines import bent
from ._kit import Bench, Body, Field, Option, Place, Run, Shape
from .bodies import SIZES
from .earth_cabs import SITE
from .runs import loop
from .loader_bodies import grille, louvres
from ..kit import Model
from .earth_cabs import SITE


def hood(b, k, xh, xr, zt, zb, yh, badge):
    """The cover over the engine from ``xh`` to its back ``xr``: its grille and lamps there, louvres and the badge on its sides."""
    e, near, n, g = .050 * k, X.near(), pick(10, 4, 1), pick(6, 2, 1)
    P = [(xh, zb), (xh, zt), (xr + .16 * k, zt - .10 * k), (xr + .02 * k, zt - .30 * k), (xr + .03 * k, zb)]
    far = .3 * k
    P_ = [(xh + far, zb - far), (xh + far, zt + far * .10 / max((xh - xr) / k - .16, .1)), P[2], P[3], (P[4][0] + .02 * k, zb - far)]
    rr = [e, e, .16 * k, .20 * k, e]
    M = X.cushion(P_, rr, SIDE, -yh, yh, e, n, g) ^ m3.Manifold.cube((5, 4, zt - zb + 2)).translate((xh - 5, -2, zb))
    gz0, gz1, gy, long = zb + .07 * k, zt - .38 * k, yh - .15 * k, xh - xr
    la, lz = (xr + .22 * k, xr + min(max(.50 * k, .33), long - .10 * k)), (zb + .10 * k, zb + max(.32 * k, .17))
    slats = near and la[1] - la[0] > .12
    if near:
        M = M - prism(cross(rounded([(-gy, gz0), (gy, gz0), (gy, gz1), (-gy, gz1)], .04 * k, pick(6, 2, 1))), FRONT, xr - .2, xr + .10 * k)
    for s in BOTH if slats else ():
        M = M - prism(cross(rounded([(la[0], lz[0]), (la[1], lz[0]), (la[1], lz[1]), (la[0], lz[1])], .015, pick(4, 1, 1))), SIDE, *sorted((s * yh - s * .024, s * yh + s * .1)))
        b.add(*louvres("LOUVRE", *la, *lz, 5, s * yh, s))
    if K.close():                                                     # the seam where it opens, its two hinges on top
        x, zm = xh - .032 * k - .004, (zb + zt) / 2
        M = M - ((M - M.translate((0, 0, -zm)).scale((1, 1 - .008 / yh, 1 - .016 / (zt - zb))).translate((0, 0, zm))) ^ m3.Manifold.cube((.005, 4, 4)).translate((x - .0025, -2, zb + .004)))
        z = zt - .10 * k * (xh - x) / (xh - xr - .16 * k)
        for s in BOTH:
            b.add(X.slab("HOOD HINGE", "blackpaint", rounded([(x - .045, s * yh * .55 - .03), (x + .018, s * yh * .55 - .03), (x + .018, s * yh * .55 + .03), (x - .045, s * yh * .55 + .03)], .008, 3), TOP, z - .006, z + .005, .002), tube("HOOD HINGE", "blackpaint", [(x, s * yh * .55 - .032, z + .006), (x, s * yh * .55 + .032, z + .006)], .007, 10))
    b.add(X.true(solid("HOOD", "body", M, 32), X.Curve(P_, rr, SIDE, -yh, yh, e)))
    b.add(*grille(xr + .045 * k, -gy, gy, gz0, gz1, -1, 0, 7))
    if K.close():
        for s in BOTH:
            b.add(*X.badge(badge, xh - min(long - .20 * k, .72 * k), xh - .06 * k, zt - .27 * k, zt - .12 * k, s * yh, s, .105 * k))
            b.add(X.slab("COVER LATCH", "blackpaint", rounded([(xh - .09 * k, zb + .10 * k), (xh - .05 * k, zb + .10 * k), (xh - .05 * k, zb + .17 * k), (xh - .09 * k, zb + .17 * k)], .008, 3), SIDE, *sorted((s * (yh - .003), s * (yh + .006))), .003))
    if near:
        for s in BOTH:
            y, h = s * (gy + (yh - gy) * .48), .052 * k
            for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                b.lamp("REAR LAMP", f"{nm}.{'L' if s > 0 else 'R'}", fn, (.016, .070 * k, h), (xr + .030 * k, y, gz0 + .06 * k + i * (h + .008)), (-1, 0, 0), .006, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))


def weight(b, k, xr, xc, yw, zu, zc):
    """The cast weight under the hood, with its towing pin."""
    near, n, g = X.near(), pick(10, 4, 1), pick(6, 2, 1)
    if near:
        b.add(X.pressed("COUNTERWEIGHT", "greypaint", [(xr, -yw), (xc, -yw), (xc, yw), (xr, yw)], .07 * k, TOP, zu, zc, .028 * k, n, g))
        jaw = rounded([(xr + .02, -.09 * k), (xr + .02, .09 * k), (xr - .075 * k, .06 * k), (xr - .075 * k, -.06 * k)], .02, 2)
        b.add(*(X.slab("TOW JAW", "castiron", jaw, TOP, zu + z * k, zu + (z + .025) * k, pick(.004, 0, 0), seg=1) for z in (.10, .20)), tube("TOW PIN", "steel", [(xr - .038 * k, 0, zu + .07 * k), (xr - .038 * k, 0, zu + .29 * k)], .014 * k, pick(14, 7, 4)))
    else:
        b.add(X.slab("COUNTERWEIGHT", "greypaint", [(xr, -yw), (xc, -yw), (xc, yw), (xr, yw)], TOP, zu, zc, 0))


def posts(b, k, xp1, yl, zl, zp, zf):
    """Beside the shield: the head lamps on posts that are the hand rails too."""
    for s in BOTH if X.near() else ():
        y, c = s * yl, "L" if s > 0 else "R"
        b.add(tube("HAND RAIL", "blackpaint", bent([(xp1 - .05, y, zp - .02), (xp1 - .05, y, zl + .07), (xp1 - .22, y, zl + .07), (xp1 - .22, y, zf + .58), (xp1 - .05, y, zf + .52)], .06, pick(7, 6, 1)), .015, pick(10, 6, 3)))
        m = Model([])
        with X.level("close" if K.close() else "light"):
            K.work_lamp(m, f"dipped.{c}", (xp1 + .055, y - s * .02, zl), (1, 0, -.03), (.15, .11, .05), "dipped", bow=False)
        b.out += m.parts
        b.lamps += m.lamps
        b.add(rbox("LAMP ARM", "blackpaint", (.07, .03, .03), (xp1 - .015, y - s * .01, zl), 0, 0), rbox("TURN LAMP CASE", "plastic", (.05, .05, .09), (xp1 - .01, y + s * .035, zl - .10), 0, 0))
        b.lamp("TURN LAMP", f"indicator_front.{c}", "indicator", (.012, .042, .08), (xp1 + .018, y + s * .035, zl - .10), (1, 0, 0), .004, "lens_amber", function="left" if s > 0 else "right")




# ------------------------------------------------------------------------------------------------- the tracks
def along(L, r, grow, m):
    """``m`` places at equal steps along a track's line: (x, z, its direction, what is outside)."""
    P = loop(L, r, grow, 40)
    Q = np.vstack([P, P[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    for q in (np.arange(m) + .5) * d[-1] / m:
        i = min(int(np.searchsorted(d, q)) - 1, len(P) - 1)
        c = Q[i] + (Q[i + 1] - Q[i]) * (q - d[i]) / max(d[i + 1] - d[i], 1e-9)
        o = c - np.array([np.clip(c[0], -L, 0), r])
        o = o / np.linalg.norm(o)
        yield c, np.array([[o[1], 0, o[0]], [0, 1.0, 0], [-o[0], 0, o[1]]])


def wheel(name, r, w, web, hub, n):
    """A cast wheel lying along y: a rim ``w`` wide, a thinner web, a hub."""
    e = .10 * r
    return X.revolve(name, "castiron", [(0, -hub), (.24 * r, -hub), (.28 * r, -web), (r - 2.2 * e, -web), (r - 1.6 * e, -w), (r - .4 * e, -w), (r, -w + e), (r, w - e), (r - .4 * e, w), (r - 1.6 * e, w), (r - 2.2 * e, web), (.28 * r, web), (.24 * r, hub), (0, hub)], n, "y", 40)


@drawn
def rubber_tracks(v):
    """Two rubber belts with their lugs, the toothed wheel that drives behind, the idler on its spring in front, rollers on a frame between."""
    b, near = Bench(v), X.near()
    L, r, w = v.wheelbase, v.tyre_r, v.tyre_w
    y0, g = (v.width - w) / 2, r / .33
    lug, t = .030 * g, .026 * g
    n = pick(18, 7, 3)
    out, in_ = loop(L, r, -lug, n), loop(L, r, -lug - t, n)
    b.add(plate("RUBBER TRACK", "rubber", out if near else loop(L, r, 0, n), SIDE, y0 - w / 2 + .004, y0 + w / 2 - .004, 0, holes=[in_] if near else ()))
    if near:
        m = 2 * round((2 * L + 2 * math.pi * r) / (.105 * g * pick(1, 2, 2)) / 2)
        shape = rounded([(-.030 * g, -.29 * w), (.022 * g, -.29 * w), (.034 * g, .25 * w), (.034 * g, .29 * w), (-.018 * g, .29 * w)], 0, 1)
        for i, (c, R) in enumerate(along(L, r, -lug, m)):
            for s in BOTH if K.close() else (1 if i % 2 else -1,):     # two rows, the one half a step behind the other
                if K.close() and (i + (s > 0)) % 2:
                    continue
                q = X.slab("TRACK LUG", "rubber", shape * [1, -s], K.FLAT, -.004, lug, pick(.006 * g, 0, 0), seg=1)
                b.add(q.moved(R, (c[0], y0 + s * .195 * w, c[1])))
        if K.close():
            for c, R in along(L, r, -lug - t, m):
                b.add(rbox("TRACK GUIDE", "rubber", (.045 * g, .075 * w, .045 * g), (0, 0, -.018 * g), 0, 0).moved(R, (c[0], y0, c[1])))
        q, nt = r - lug - t - .003, 14
        a = np.linspace(0, 2 * math.pi, 4 * nt, endpoint=False)
        rr = np.where(np.arange(4 * nt) % 4 < 2, q, q * .87)
        b.add(X.slab("SPROCKET", "castiron", np.stack([-L + rr * np.cos(a), r + rr * np.sin(a)], 1), SIDE, y0 - .035 * w, y0 + .035 * w, 0),
              X.revolve("TRACK MOTOR", "chassis", [(0, -.40 * w), (q * .50, -.40 * w), (q * .50, .20 * w), (q * .62, .20 * w), (q * .62, .28 * w), (q * .46, .33 * w), (q * .44, .44 * w), (q * .38, .47 * w), (0, .47 * w)], pick(36, 14, 6), "y", 40).moved(t=(-L, y0, r)))
        b.add(*few([X.screw((-L + q * .54 * math.cos(u), y0 + .30 * w - .02 * w, r + q * .54 * math.sin(u)), (0, 1, 0), .017 * g) for u in np.arange(9) * 2 * math.pi / 9]))
        b.add(wheel("IDLER", q, .20 * w, .06 * w, .30 * w, pick(40, 16, 6)).moved(t=(0, y0, r)))
        # the frame: a box with a sloping top, its fork to the idler, the rollers under it
        rw = .30 * r
        z0, z1 = lug + t + rw * 1.35, r * 1.32
        xa, xb = -L + q * .75, -q * 1.10
        b.add(X.pressed("TRACK FRAME", "greypaint", [(xa, z0), (xb, z0), (xb, z1 - .30 * r), (xb - .35 * r, z1), (xa + .30 * r, z1), (xa, z1 - .22 * r)], .05 * g, SIDE, y0 - .24 * w, y0 + .24 * w, .022 * g, pick(6, 2, 1), pick(3, 1, 1)))
        for s in BOTH:
            b.add(X.slab("IDLER FORK", "chassis", rounded([(xb - .1 * r, r - .16 * r), (.13 * r, r - .16 * r), (.13 * r, r + .16 * r), (xb - .1 * r, r + .16 * r)], .10 * r, pick(6, 2, 1)), SIDE, *sorted((y0 + s * .29 * w, y0 + s * .34 * w)), pick(.003, 0, 0), seg=1))
        b.add(tube("IDLER PIN", "castiron", [(0, y0 - .36 * w, r), (0, y0 + .36 * w, r)], .16 * q, pick(18, 8, 4)))
        if K.close():
            b.add(X.slab("GREASE COVER", "greypaint", rounded([(xb - .72 * r, z0 + .18 * r), (xb - .20 * r, z0 + .18 * r), (xb - .20 * r, z0 + .52 * r), (xb - .72 * r, z0 + .52 * r)], .03 * g, 4), SIDE, y0 + .24 * w - .002, y0 + .24 * w + .006, .002))
            b.add(*few([X.screw((x, y0 + .24 * w + .006, z), (0, 1, 0), .010 * g) for x in (xb - .66 * r, xb - .26 * r) for z in (z0 + .24 * r, z0 + .46 * r)]))
        count = max(3, round((L - 2 * q * .7) / (.62 * r)))
        for x in np.linspace(-L + q * 1.12, -q * 1.12, count):
            for s in BOTH:
                b.add(X.revolve("TRACK ROLLER", "castiron", [(0, 0), (rw, 0), (rw, .10 * w), (rw * .82, .13 * w), (rw * .82, .19 * w), (0, .19 * w)], pick(22, 9, 5), "y", 40).moved(t=(x, y0 + (.06 * w if s > 0 else -.25 * w), lug + t + rw + .003)))
            b.add(tube("ROLLER PIN", "castiron", [(x, y0 - .33 * w, lug + t + rw), (x, y0 + .33 * w, lug + t + rw)], rw * .34, pick(12, 6, 4)))
            for s in BOTH if K.close() else ():
                b.add(X.slab("ROLLER BRACKET", "chassis", rounded([(x - rw * .5, lug + t + rw * .5), (x + rw * .5, lug + t + rw * .5), (x + rw * .9, z0 + .02), (x - rw * .9, z0 + .02)], rw * .3, 3), SIDE, *sorted((y0 + s * .27 * w, y0 + s * .31 * w)), 0))
        rc = .22 * r                                                  # the one on top that keeps the belt from hanging down
        b.add(X.revolve("TRACK ROLLER", "castiron", [(0, -.17 * w), (rc, -.17 * w), (rc, .17 * w), (0, .17 * w)], pick(20, 9, 5), "y", 40).moved(t=(-L / 2, y0, 2 * r - lug - t - rc - .003)), rbox("ROLLER POST", "chassis", (.10 * r, .10 * w, 2 * r - lug - t - rc - z1 + .02), (-L / 2, y0 - .20 * w, (2 * r - lug - t - rc + z1) / 2), 0, 0))
    else:                                                             # from far: the frame and the two wheels, a little proud of the belt
        ya, yb = y0 + w / 2 - .02, y0 + w / 2 + .002
        b.add(X.slab("TRACK FRAME", "greypaint", [(-L + .8 * r, .45 * r), (-.8 * r, .45 * r), (-.8 * r, 1.3 * r), (-L + .8 * r, 1.3 * r)], SIDE, ya, yb, 0), *(X.slab("IDLER", "castiron", K.circle(x, r, .66 * r, 7), SIDE, ya, yb, 0) for x in (0, -L)))
    b.out += [p.mirrored() for p in b.out]
    b.boxes = [((L + 1.6 * r, w, 1.9 * r), (-L / 2, s * y0, r)) for s in BOTH]
    return b.done()


# ------------------------------------------------------------------------------------------------- the small one, walked behind
def places(v) -> dict:
    """What its parts share: the hood's front, its back, its underside, the frame's top, half the frame's width, half the hood's."""
    n = dict(v.n)
    k = n["k"]
    top = v.arm[2] - .10 * k
    return {"k": k, "xh": n["tub0"] - .05, "xr": v.rear + n["bars"], "zb": max(top, 2 * v.tyre_r) + .035, "top": top, "yf": v.width / 2 - v.tyre_w - .06, "yh": v.width / 2 - .05}


@drawn
def small_body(v):
    b, near = Bench(v), X.near()
    p = places(v)
    k, xh, xr, zb, top, yf, yh = (p[q] for q in ("k", "xh", "xr", "zb", "top", "yf", "yh"))
    r, L, y0 = v.tyre_r, v.wheelbase, (v.width - v.tyre_w) / 2
    zu, x1 = v.under, v.arm[0] + .12 * k
    # the frame between the tracks and what joins it to them
    for s in BOTH:
        b.add(X.slab("FRAME", "chassis", rounded([(xr + .05, top - .10), (x1 - .02, top - .10), (x1, top - .06), (x1, top), (xr + .05, top)], .012, 1), SIDE, *sorted((s * (yf - .012), s * yf)), pick(.003, 0, 0), seg=1))
    b.add(rbox("FRAME", "chassis", (.012, 2 * yf, .10), (x1 - .010, 0, top - .05), 0, 0), X.slab("FRAME", "chassis", [(xh - .02, -yf), (x1, -yf), (x1, yf), (xh - .02, yf)], TOP, top - .008, top, 0))
    for x in (-.24 * L, -.70 * L):
        b.add(tube("CROSS TUBE", "chassis", [(x, -y0 + .10 * v.tyre_w, r * 1.05), (x, y0 - .10 * v.tyre_w, r * 1.05)], .035 + .02 * k, pick(18, 7, 4)))
        if near:
            b.add(*(rbox("CROSS BRACKET", "chassis", (.13, .010, top - r + .01), (x, s * (yf - .03), (top + r) / 2 - .01), 0, 0) for s in BOTH))
    b.add(rbox("OIL TANK", "blackpaint", (.34 * L, 1.7 * yf, top - zu - .04), (-.47 * L, 0, (top + zu) / 2), pick(.02, 0, 0), pick(5, 1, 1)))
    # the plate under the engine over both tracks, the hood
    b.add(X.slab("ENGINE PLATE", "chassis", rounded([(xr + .015, -yh - .01), (xh + .01, -yh - .01), (xh + .01, yh + .01), (xr + .015, yh + .01)], .04, pick(5, 1, 1)), TOP, zb - .022, zb - .004, pick(.004, 0, 0), seg=1))
    b.add(rbox("ENGINE FOOT", "chassis", (abs(xr - xh) * .72, 2 * yf, max(zb - top + .02, .02)), ((xh + xr) / 2, 0, (zb + top) / 2 - .02), 0, 0))
    hood(b, k, xh, xr, v.deck, zb, yh, f"FR {round(v.lifts * 10):02d}")
    if near:
        # a guard before the hood against what falls out of the tub, the exhaust on the left, the cap of its tank
        b.add(X.slab("HOOD GUARD", "blackpaint", rounded([(-yh + .02, zb), (yh - .02, zb), (yh - .02, v.deck + .02), (-yh + .02, v.deck + .02)], .05, pick(6, 2, 1)), FRONT, xh + .004, xh + .012, pick(.003, 0, 0), seg=1))
        x, z = xh - .16, v.deck - .012
        b.add(tube("EXHAUST", "steel", bent([(x, .55 * yh, z - .03), (x, .55 * yh, z + .11), (x - .02, .55 * yh + .09, z + .14)], .05, pick(7, 5, 1)), .019, pick(16, 8, 4)), X.revolve("EXHAUST FOOT", "blackpaint", [(0, 0), (.036, 0), (.036, .010), (.022, .016), (0, .016)], pick(20, 14, 4), "z", 40).moved(t=(x, .55 * yh, z)))
        b.add(X.revolve("TANK CAP", "blackpaint", [(0, 0), (.034, 0), (.034, .022), (.028, .030), (0, .030)], pick(22, 9, 4), "z", 40).moved(t=(x - .04, -.55 * yh, z)))
        b.add(*(tube("LIFTING EYE", "castiron", bent([(xr + .14, s * (yh + .004), zb - .03), (xr + .14, s * (yh + .05), zb - .03), (xr + .24, s * (yh + .05), zb - .03), (xr + .24, s * (yh + .004), zb - .03)], .03, pick(5, 2, 1)), .009, pick(10, 5, 3)) for s in BOTH))
    b.boxes = [((xh - xr, 2 * yh, v.deck - zb), ((xh + xr) / 2, 0, (v.deck + zb) / 2)), ((x1 - xh, 2 * yf, .16), ((x1 + xh) / 2, 0, top - .08))]
    return b.done()


@drawn
def walk_bars(v):
    """What one steers it with walking behind: two bars with their grips and brake levers, the panel with the tub's lever between them; a step to stand on."""
    b, near = Bench(v), X.near()
    p = places(v)
    xr, zt, y = p["xr"], v.deck, min(.29, p["yh"] - .05)
    end, z = v.rear, max(1.00, zt + .13)
    for s in BOTH:
        line = [(xr + .05, s * (y - .04), zt - .17), (xr - .10, s * (y - .04), zt - .10), (xr - .22, s * y, z - .01), (end, s * y, z)]
        b.add(tube("HANDLE BAR", "blackpaint", bent(line, .10, pick(7, 3, 1)), .016, pick(14, 6, 4)))
        b.add(tube("GRIP", "rubber", [(end + .135, s * y, z - .001), (end - .004, s * y, z)], .021, pick(16, 7, 4)))
        if near:
            b.add(tube("BRAKE LEVER", "alu", bent([(end + .165, s * y, z + .012), (end + .150, s * y, z + .046), (end + .02, s * y, z + .056)], .02, pick(6, 5, 1)), .006, pick(8, 4, 3)), rbox("LEVER CLAMP", "plastic", (.035, .048, .048), (end + .172, s * y, z + .004), pick(.008, 0, 0), pick(2, 1, 1)))
            b.add(tube("BRAKE CABLE", "rubber", [(end + .19, s * y, z + .010), (xr - .17, s * (y - .03), z - .01), (xr - .08, s * (y - .06), zt - .04), (xr + .06, s * (y - .10), zt - .03)], .0045, pick(8, 4, 3), spline=pick(8, 4, 1)))
    b.add(tube("HANDLE BAR", "blackpaint", [(xr - .19, -y, z - .055), (xr - .19, y, z - .055)], .013, pick(12, 6, 4)))
    # the panel, leaning to who walks behind
    w = y - .08
    P = [(xr + .30, zt - .05), (xr + .27, zt + .11), (xr + .02, zt + .05), (xr - .03, zt - .03), (xr + .02, zt - .12)]
    b.add(X.pressed("PANEL", "plastic", P, [.02, .05, .04, .03, .03], SIDE, -w, w, .022, pick(7, 3, 1), pick(4, 1, 1)))
    if near:
        c, s_ = K.unit(-.25, 0, -.06), K.unit(-.06, 0, .25)
        on = lambda a, yy, up=0.0: np.array([xr + .24, yy, zt + .103]) + c * a + s_ * up            # noqa: E731
        for yy, a, h, m in ((-.07, .06, .15, "ink"), (.0, .06, .15, "ink"), (.10, .10, .11, "lens_red")):
            b.add(*few(X.slab("LEVER GATE", "blackpaint", [(-.045, -.012), (.045, -.012), (.045, .012), (-.045, .012)], K.FLAT, -.004, .003, 0).moved(np.stack([c, [0, 1.0, 0], s_], 1), on(a, yy))))
            tip = on(a, yy, h) + [.02, 0, 0]
            b.add(tube("LEVER", "zinc", [on(a, yy, -.01), tip], .006, pick(8, 4, 3)), X.revolve("LEVER KNOB", "plastic" if m == "ink" else "gasred", [(0, -.022), (.013, -.020), (.019, -.004), (.017, .012), (.009, .020), (0, .021)], pick(16, 8, 4), "z", 60).moved(t=tip))
        if K.close():
            b.add(*(X.revolve("SWITCH", "gasred" if i == 2 else "ink", [(0, 0), (.011, 0), (.011, .010), (.008, .014), (0, .014)], 14, "z", 50).moved(np.stack([c, [0, 1.0, 0], s_], 1), on(.18, -.12 + i * .06, .002)) for i in range(4)))
    if v.step == "step":
        z0, x0 = v.under + .06, xr - .04
        b.add(X.slab("STEP", "blackpaint", rounded([(x0 - .30, -.24), (x0, -.24), (x0, .24), (x0 - .30, .24)], .03, pick(4, 1, 1)), TOP, z0, z0 + .012, pick(.003, 0, 0), seg=1))
        if near:
            b.add(rbox("STEP TREAD", "rubber", (.26, .42, .008), (x0 - .155, 0, z0 + .015), 0, 0))
        for s in BOTH:
            b.add(X.slab("STEP ARM", "blackpaint", rounded([(x0 - .27, z0 - .004), (x0 + .02, z0 - .004), (xr + .10, p["zb"] - .02), (xr + .02, p["zb"] - .02), (x0 - .03, z0 + .05), (x0 - .27, z0 + .03)], .012, pick(3, 1, 1)), SIDE, *sorted((s * .24, s * .25)), 0))
    b.boxes = [((.5, 2 * y, .10), ((xr + end) / 2, 0, z))]
    return b.done()


# ------------------------------------------------------------------------------------------------- the one whose top turns
@drawn
def under(v):
    """Between the tracks: a box with four arms to the tracks' frames, the ring its top turns on."""
    b, near = Bench(v), X.near()
    k = dict(v.n)["k"]
    x, _y, z = v.ring
    r, L, y0, w = v.tyre_r, v.wheelbase, (v.width - v.tyre_w) / 2, v.tyre_w
    n = pick(56, 22, 7)
    R, zr = .46 * k, z - .075
    b.add(X.revolve("TURNING RING", "castiron", [(.7 * R, 0), (R, 0), (R, .022), (R * .97, .026), (R * .97, z - zr - .004), (.7 * R, z - zr - .004), (.7 * R, 0)], n, "z", 40).moved(t=(x, 0, zr)))
    if near:
        b.add(*few([X.screw((x + R * .985 * math.cos(a), R * .985 * math.sin(a), zr + .024), (0, 0, 1), .012) for a in np.arange(18) * math.pi / 9]))
    b.add(X.slab("UNDERCARRIAGE", "chassis", K.circle(x, 0, R * 1.06, pick(48, 20, 8)), TOP, zr - .14, zr, pick(.006, 0, 0), seg=1))
    for s in BOTH:
        for q in BOTH:
            xe = x + q * .30 * L
            o = [(x + q * .10 * k, s * R * .60), (x + q * R * .75, s * R * .30), (xe + q * .10 * k, s * (y0 - .20 * w)), (xe - q * .12 * k, s * (y0 - .20 * w))]
            b.add(X.slab("UNDERCARRIAGE", "chassis", rounded(K._ccw(np.array(o)), .02, pick(3, 1, 1)), TOP, r * .95, r * .95 + .13, pick(.006, 0, 0), seg=1))
    b.add(rbox("UNDERCARRIAGE", "chassis", (1.5 * R, 1.3 * R, zr - .10 - v.under), (x, 0, (zr - .10 + v.under) / 2), pick(.02, 0, 0), pick(2, 1, 1)))
    return b.done()


@drawn
def upper(v):
    """What turns: the frame with the tub's beams in front, the platform with its rail, the hood and the cast weight."""
    b, near = Bench(v), X.near()
    k, W = dict(v.n)["k"], v.width / 2
    zd = v.ring[2] + .004                                             # its underside
    L, wide = v.room
    xp1, xp0 = v.seat[0] + L / 2, v.seat[0] - L / 2
    zf, xr, zp, half = v.floor, v.rear, v.floor - .012, wide / 2
    yf, x1, top = .30 * k, v.arm[0] + .12 * k, v.arm[2] - .10 * k
    n, g = pick(10, 4, 1), pick(6, 2, 1)
    xh, zb, yh = xp0 - .02, zf - .03 * k, W - .16
    b.add(X.slab("UPPER FRAME", "chassis", rounded([(xr + .10, -.62 * W), (xp1, -.62 * W), (v.ring[0] + .55 * k, -yf - .02), (x1, -yf - .02), (x1, yf + .02), (v.ring[0] + .55 * k, yf + .02), (xp1, .62 * W), (xr + .10, .62 * W)], .03, pick(4, 1, 1)), TOP, zd, zd + .028, pick(.004, 0, 0), seg=1))
    for s in BOTH:
        b.add(X.slab("UPPER FRAME", "chassis", rounded([(xh, zd + .02), (x1, zd + .02), (x1, top), (xp1 + .12, top), (xp1, zp - .03), (xh, zp - .03)], .02, pick(3, 1, 1)), SIDE, *sorted((s * (yf - .016), s * (yf + .010))), pick(.004, 0, 0), seg=1))
    b.add(X.slab("UPPER FRAME", "chassis", [(xp1 + .12, -yf), (x1, -yf), (x1, yf), (xp1 + .12, yf)], TOP, top - .014, top, 0), rbox("UPPER FRAME", "chassis", (.016, 2 * yf, top - zd - .02), (x1 - .012, 0, (top + zd) / 2 + .01), 0, 0))
    hood(b, k, xh, xr, v.deck, zb, yh, f"FR {round(v.lifts * 10):02d}")
    weight(b, k, xr, xr + .52 * k, W - .10, zd + .001, zb - .008)
    # the platform, its skirts with a step let in, the shield and the rails with the lamps
    o = [(xh, -half), (xp1, -half), (xp1, half), (xh, half)]
    b.add(X.slab("PLATFORM", "chassis", rounded(o, .03, pick(4, 1, 1)) if near else o, TOP, zp - .022, zp, pick(.004, 0, 0), seg=1))
    if near:
        b.add(rbox("STEP TREAD", "rubber", (xp1 - xh - .10, 2 * half - .10, .006), ((xp1 + xh) / 2, 0, zp + .003), 0, 0))
    for s in BOTH:
        a, z0, z1 = s * (half - .02), zd + .012, zp - .02
        x0 = xr + .52 * k + .03
        if near:
            hole = rounded([(xp1 - .52, z0 + .035), (xp1 - .14, z0 + .035), (xp1 - .14, z1 - .02), (xp1 - .52, z1 - .02)], .03, pick(5, 1, 1))
            b.add(solid("SKIRT", "body", prism(cross(rounded([(x0, z0), (xp1 - .01, z0), (xp1 - .01, z1), (x0, z1)], .02, pick(4, 1, 1))) - cross(hole), SIDE, *sorted((a, a - s * .012))), 32))
            b.add(rbox("STEP", "blackpaint", (.44, .16, .012), (xp1 - .33, a - s * .09, z0 + .030), 0, 0), rbox("STEP", "blackpaint", (.44, .012, z1 - z0), (xp1 - .33, a - s * .17, (z0 + z1) / 2), 0, 0))
        else:
            b.add(X.slab("SKIRT", "body", [(x0, z0), (xp1 - .01, z0), (xp1 - .01, z1), (x0, z1)], SIDE, *sorted((a, a - s * .012)), 0))
    zs, ys = zf + .42, .46 * k + .06
    if v.place != "site_cab":                                         # a cab has its own front
        b.add(X.pressed("SHIELD", "body", [(-ys, zp - .01), (ys, zp - .01), (ys - .03, zs), (-ys + .03, zs)], [.02, .02, .09, .09], FRONT, xp1 - .055, xp1 - .012, .014, n, g) if near else rbox("SHIELD", "body", (.04, 2 * ys, zs - zp), (xp1 - .035, 0, (zs + zp) / 2), 0, 0))
    posts(b, k, xp1, half - .06, max(dict(v.n)["tub"] + .14 * k, zf + .75), zp, zf)
    b.boxes = [((xh - xr, 2 * yh, v.deck - zb - .04), ((xh + xr) / 2, 0, (v.deck + zb) / 2 - .02)), ((x1 - xr, 2 * yf, .2), ((x1 + xr) / 2, 0, zd + .1))]
    return b.done()


MODULES = (
    Run("rubber_tracks", "Rubber tracks", rubber_tracks, weight=5, asks=("wheelbase", "width", "tyre_r", "tyre_w"), tracks=True, steers=("skid",)),
    Body("track_small", "Engine behind the tub", small_body, weight=5, asks=(*SIZES, "n", "lifts")), Body("track_upper", "Hood behind the driver", upper, weight=5, asks=(*SIZES, "n", "lifts", "ring", "top", "place"), base="track_under"),
    Shape("track_under", "Between the tracks", under, asks=(*SIZES, "n", "ring")),
    Place("walk_bars", "Handle bars to walk behind", walk_bars, weight=4, asks=("rear", "width", "deck", "n", "arm", "tyre_r", "tyre_w", "under"), roof=False, high=lambda v: max(1.06, v.deck + .27), gives=("walk",),
          fields=(Field("step", "Step to stand on", (Option("none", "None", 3), Option("step", "Folded out", 1))),)))
