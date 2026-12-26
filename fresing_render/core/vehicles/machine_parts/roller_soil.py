"""The roller with one drum (task 0891g): the rear half with its engine, the joint in the middle that bends and rocks, the frame that holds the drum.

The numbers belong to a 12.5 t; ``s`` = ``n["big"]`` = this one's size against that.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import SIDE, TOP, rbox, revolve
from ._kit import Bench, Body, Move, Node, Put, Ram, Run, Shape, hose
from .loader_bodies import ears, fender, ladder, rail
from .roller_parts import aim, hub, scraper, wide as drum_half
from .site_shell import grip, latch, letters, shell, tread, z_at

ASKS = ("rear", "nose", "under", "floor", "deck", "seat", "room", "width", "wheelbase", "waist", "tyre_r", "tyre_w", "rear_r", "rear_w", "lifts", "n", "exhaust")


@dataclass(frozen=True)
class Look:
    fall: float = .13                                                 # how much the hood falls to the back
    drop: float = .42                                                 # from there down to its rear edge
    nose: float = .34
    lean: float = .13
    edge: float = .06
    tail: str = "greypaint"
    old: bool = False


NOW, OLD = Look(), Look(.0, .05, .05, .0, .018, "body", True)


def places(v) -> dict:
    """What the halves share: where the joint's plates lie, the frame's height."""
    s = dict(v.n)["big"]
    zr = v.tyre_r * .985
    return {"s": s, "zr": zr, "up": zr + .20 * s, "lo": zr - .20 * s, "xf": v.waist - .30 * s, "inner": v.width / 2 - v.rear_w - .035, "zw": v.rear_r * .985}


def rear(q):
    @drawn
    def make(v):
        b, p = Bench(v), places(v)
        s, W, xw, zw, R2 = p["s"], v.width / 2, -v.wheelbase, p["zw"], v.rear_r
        near = X.near()
        c1, c0 = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2          # the cab's front and back
        hw = v.room[1] / 2
        xh, x0, zd = c0 - .035, v.rear, v.deck
        yh = p["inner"] - .012
        yf = min(.205 * s, .235, yh - .05)
        zf = (zw + .13 * s, zw + .36 * s)                             # the frame over the axle
        # ---- the frame: two long plates, lower in front where the joint is
        o = [(p["xf"], p["lo"] - .13 * s), (p["xf"], zf[1]), (x0 + .20 * s, zf[1]), (x0 + .20 * s, zf[0]), (xw + .30 * s, zf[0]), (xw + R2 * .75, p["lo"] - .10 * s)]
        side = rounded(o, [.03, .03, .03, .03, .10, .10], pick(5, 1, 1))
        for e in BOTH:
            b.add(X.slab("REAR FRAME", "chassis", side, SIDE, *sorted((e * (yf - .024), e * yf)), pick(.004, 0, 0), seg=1))
        b.add(rbox("REAR FRAME", "chassis", (.035, 2 * yf, zf[1] - p["lo"] + .11 * s), (p["xf"] + .010, 0, (zf[1] + p["lo"] - .13 * s) / 2), 0, 0), rbox("ENGINE", "dark", (xh - x0 - .5 * s, 2 * yf - .07, .34 * s), ((xh + x0) / 2, 0, zf[1] + .02), 0, 0),
              rbox("PUMP", "castiron", (.36 * s, .9 * yf, .30 * s), (p["xf"] - .50 * s, 0, (p["up"] + p["lo"]) / 2 + .02), .03 if K.close() else 0, 1 if K.close() else 0), rbox("CROSS PLATE", "chassis", (.03, 2 * yf, .20 * s), (p["xf"] - .30 * s, 0, zf[0]), 0, 0),
              rbox("CROSS PLATE", "chassis", (.70 * s, 2 * yf - .04, .020), (p["xf"] - .34 * s, 0, p["lo"] - .08 * s), 0, 0))
        # ---- the joint: a pair of plates above, one below, the pins
        r = .050 * s
        for z in (p["up"] + .055 * s, p["up"] - .055 * s, p["lo"] + .055 * s, p["lo"] - .055 * s):
            b.add(*ears("HINGE PLATE", "chassis", p["xf"], 0, yf * .74, z, .026 * s, v.waist, r))
        for z in (p["up"], p["lo"]):
            h = .100 * s
            b.add(tube("HINGE PIN", "castiron", [(v.waist, 0, z - h), (v.waist, 0, z + h)], r, pick(24, 10, 5)))
            b.add(*few(X.slab("HINGE PIN CAP", "castiron", K.circle(v.waist, 0, r * 1.6, 24), TOP, z + .068 * s, z + .084 * s, .004), *[X.screw((v.waist + r * 1.2 * math.cos(a), r * 1.2 * math.sin(a), z + .084 * s), (0, 0, 1), .013 * s) for a in np.radians(range(20, 380, 60))]))
        ya, za = .30 * s, (p["up"] + p["lo"]) / 2
        for e in BOTH if near else ():                                # the steering cylinders' feet
            for d in (.052, -.052):
                b.add(X.slab("CYLINDER FOOT", "chassis", rounded([(p["xf"] - .03, e * .16 * s), (p["xf"] - .03, e * (ya + .06 * s)), (p["xf"] - .27 * s, e * (ya + .065 * s)), (p["xf"] - .34 * s, e * ya), (p["xf"] - .27 * s, e * .16 * s)], .04 * s, pick(4, 1, 1)), TOP, za + (d - .010) * s, za + (d + .010) * s, 0))
            b.add(tube("CYLINDER PIN", "castiron", [(p["xf"] - .26 * s, e * ya, za - .072 * s), (p["xf"] - .26 * s, e * ya, za + .072 * s)], .020 * s, pick(16, 7, 4)))
        # ---- the hood
        zb = zf[1] - .05 * s
        P = [(xh, zb), (xh, zd), (x0 + .52 * s, zd - q.fall * s), (x0 + q.lean * s, zd - (q.fall + q.drop) * s), (x0 + .02, zb)] if not q.old else [(xh, zb), (xh, zd), (x0 + .05 * s, zd - .02), (x0 + .02, zd - .06 * s), (x0 + .02, zb)]
        rr = [.075 * s, .075 * s, q.nose * 1.5 * s, q.nose * s, .10 * s] if not q.old else [.024, .03, .05, .03, .024]     # (never less than the rim's own round)
        za_, zt = zb + .10 * s, min(z_at(P, x0 + .55 * s), zd) - .13 * s
        xa = xh - .10 * s
        xm = x0 + .56 * s
        big = rounded([(xm, za_), (xa, za_), (xa, zd - .12 * s), (xm, z_at(P, xm) - .12 * s)], .05, pick(5, 1, 1))
        lo = zb + .16 * s
        pk = [(xa - .70 * s, xa - .12 * s, zw + R2 + .11, zd - .15 * s, 5)] if not q.old else [(xa - .16 * s - .20 * s * (i + 1), xa - .16 * s - .20 * s * i - .03 * s, lo, lo + .42 * s, 8) for i in range(4)]
        g = (yh * .80, zb + .14 * s, zd - (q.fall + q.drop) * s - .02 if not q.old else zd - .15 * s, 9)
        b.add(*shell("HOOD", "body", P, rr, yh, q.edge * s, gaps=(big,), pockets=pk, back=g, top=(xh - .30 * s,)))
        for e in BOTH:
            if near:
                b.add(*latch(xm + .10 * s, e * yh, zb + .34 * s, e), *latch(xa - .07 * s, e * yh, zb + .62 * s, e))
                b.add(*few([X.hinge((x, e * yh, z_at(P, x) - .125 * s), (1, 0, 0), (0, e, 0), .09, .009, .03) for x in (xm + .28 * s, xa - .28 * s)] if q.old else None))
            b.add(*letters(f"FR {v.lifts:.0f}", .19 * s, (xm + (.34 if not q.old else .42) * s, e * (yh + .0008), zd - (q.fall * .8 + .33) * s if not q.old else zd - .34 * s), (0, e, 0)))
        if K.close() and not q.old:                                   # a handle on the hood's rear edge
            b.add(*grip((x0 + .40 * s, .16, z_at(P, x0 + .40 * s) - .004), (x0 + .40 * s, -.16, z_at(P, x0 + .40 * s) - .004), (-.35, 0, 1), .010, .045))
        if q.old:
            b.add(revolve("AIR CLEANER", "blackpaint", [(0, .40 * s), (.09 * s, .39 * s), (.12 * s, .36 * s), (.12 * s, .27 * s), (.065 * s, .25 * s), (.065 * s, 0), (0, 0)], pick(28, 12, 6), "z").moved(t=(xh - .34 * s, .20 * s, zd - .01)))
        # ---- the cast tail behind the wheels, lamps, a hook to tow by
        x2 = xw - R2 - .07
        yt = W - .10 * s
        o = [(x0 - .02, -yt * .86), (x0 - .02, yt * .86), (x0 + .10 * s, yt), (x2, yt), (x2, -yt), (x0 + .10 * s, -yt)]
        z0, z1 = zf[0] - .22 * s, zf[1] - .055 * s
        b.add(X.pressed("TAIL WEIGHT", q.tail, o, [.09 * s, .09 * s, .12 * s, .06 * s, .06 * s, .12 * s], TOP, z0, z1, (.05 * s, .02) if not q.old else (.015, .015), pick(8, 4, 1), pick(5, 2, 1)))
        if near:
            for e in BOTH:
                y = e * yt * .74
                b.add(rbox("REAR LAMP", "plastic", (.05, .27, .10), (x0 - .034, y, z1 - .13 * s), .012 if K.close() else 0, 1 if K.close() else 0))
                for i, (nm, fn, mm) in enumerate((("indicator_rear", "indicator", "lens_amber"), ("stop", "stop", "lens_red"), ("tail", "tail", "lens_red"))):
                    b.lamp("REAR LAMP", f"{nm}.{'L' if e > 0 else 'R'}", fn, (.012, .070, .072), (x0 - .062, y + e * (.080 - .080 * i), z1 - .13 * s), (-1, 0, 0), .006, mm, **({"function": "left" if e > 0 else "right"} if fn == "indicator" else {}))
                b.add(*few(X.slab("REFLECTOR", "lens_red", K.circle(e * yt * .40, z1 - .13 * s, .032, 20), np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]]), x0 - .024, x0 - .015, .002)))
            b.add(*(X.slab("TOW EYE", q.tail, rounded([(x0 + .02, .11), (x0 - .09, .055), (x0 - .09, -.055), (x0 + .02, -.11)], [.01, .045, .045, .01], pick(6, 2, 1)), TOP, z - .010, z + .010, pick(.003, 0, 0), seg=1) for z in (z0 + .12 * s, z0 + .25 * s)), tube("TOW PIN", "zinc", [(x0 - .050, 0, z0 + .08 * s), (x0 - .050, 0, z0 + .29 * s)], .016, pick(12, 6, 4)))
        # ---- fenders over the rear wheels
        Rf = R2 + .075
        a0 = math.degrees(math.acos(min(.95, (c0 - .05 - xw) / Rf)))
        for e in BOTH:
            b.add(*fender("REAR FENDER", "body" if not q.old else "blackpaint", xw, zw, Rf, a0, 128 if not q.old else 100, e * (yh - .004), e * (W - .01)))
        # ---- under the driver: the platform on its feet, steps on the left, the tank on the right
        zp = v.floor - .012
        yo = W - .06
        xs = (xw + R2 + .07, p["xf"] - .16 * s)                       # free of the rear wheel, and of the front frame when it bends
        xp0, xp1 = c0 - .02, c1 + .03
        o = [(xp0, -hw - .02), (xp0, hw + .02), (xp0, yo), (xp0 + .55 * s, yo), (xp1, hw * .70), (xp1, -hw * .70), (xp0 + .55 * s, -yo), (xp0, -yo)]
        b.add(X.slab("PLATFORM", "blackpaint", rounded(o, [0, 0, .05, .08, .10, .10, .08, .05], pick(4, 1, 1)), TOP, zp - .055, zp, pick(.004, 0, 0), seg=1))
        for e in BOTH if near else ():
            y0_, y1_ = sorted((e * (hw + .035), e * (yo - .03)))
            if y1_ - y0_ > .10:
                b.add(*tread("WALKWAY", "greypaint", xp0 + .04, xp0 + .50 * s, y0_, y1_, zp + .005))
            b.add(*rail([(xp0 + .06, e * (yo - .025), zp - .02), (xp0 + .06, e * (yo - .025), zp + .78 * s), (xp0 + .42 * s, e * (yo - .025), zp + .78 * s), (xp0 + .42 * s, e * (yo - .025), zp - .02)], .016, .08))
        for x in (c0 + .22 * s, p["xf"] - .06):
            b.add(rbox("CAB POST", "chassis", (.10 * s, 2 * yf, max(zp - .05 - zf[1], .01) + .03), (x, 0, (zp - .05 + zf[1]) / 2), 0, 0))
        b.add(rbox("CAB BEAM", "chassis", (.09 * s, 2 * hw - .10, .08), (p["xf"] - .06, 0, zp - .09), 0, 0))
        z0 = max(.40, v.under - .06)
        if xs[1] - xs[0] > .16:
            for e in BOTH:
                if e > 0 or q.old:
                    b.add(*ladder(*xs, e * (yo - .07), z0, zp - .05, e, max(2, round((zp - z0) / .34))))
                    b.add(*(rbox("STEP BRACKET", "chassis", (.05, yo - yf - .10, .05), (x, e * (yo + yf - .10) / 2, zp - .10), 0, 0) for x in (xs[0] + .025, xs[1] - .025)))
                else:
                    b.add(X.pressed("TANK", "blackpaint", [(xs[0], z0 + .04), (xs[1], z0 + .04), (xs[1], zp - .062), (xs[0], zp - .062)], .05, SIDE, -yo + .02, -.40 * s, .025, pick(5, 2, 1), pick(3, 1, 1)))
                    b.add(*few(X.turned("TANK CAP", "zinc", [(0, 0), (.05, 0), (.05, .026), (.042, .036), (0, .036)], 20).moved(aim((0, -1, 0)), ((xs[0] + xs[1]) / 2, -yo + .021, zp - .20 * s))))
        for e in BOTH if near else ():                                # turn lamps on the rails
            x, y = xp0 + .42 * s, e * (yo - .025)
            b.add(rbox("TURN LAMP CASE", "plastic", (.06, .06, .13), (x + .036, y, zp + .62 * s), .008 if K.close() else 0, 1 if K.close() else 0))
            b.lamp("TURN LAMP", f"indicator_front.{'L' if e > 0 else 'R'}", "indicator", (.012, .048, .11), (x + .070, y, zp + .62 * s), (1, 0, 0), .006, "lens_amber", function="left" if e > 0 else "right")
        b.boxes = [((xh - x0, 2 * yh, zd - zb), ((xh + x0) / 2, 0, (zd + zb) / 2)), ((x2 - x0, 2 * yt, z1 - zf[0] + .2 * s), ((x0 + x2) / 2, 0, (zf[0] + z1) / 2 - .1 * s)), ((xp1 - xp0, 2 * yo, .10), ((xp0 + xp1) / 2, 0, zp - .06))]
        return b.done()
    return make


@drawn
def waist(v):
    """The cast middle of the joint: two eyes on the upright pins, a round flange in front that the drum's frame rocks on."""
    p = places(v)
    s, x = p["s"], v.waist
    r, zc = .050 * s, (p["up"] + p["lo"]) / 2
    out = []
    for z in (p["up"], p["lo"]):
        out.append(X.turned("JOINT EYE", "castiron", [(0, -.036 * s), (r * 1.75, -.036 * s), (r * 1.9, -.028 * s), (r * 1.9, .028 * s), (r * 1.75, .036 * s), (0, .036 * s)] if K.close() else [(0, -.036 * s), (r * 1.85, -.036 * s), (r * 1.85, .036 * s), (0, .036 * s)], pick(32, 14, 7)).moved(aim((0, 0, 1)), (x, 0, z)))
        out.append(X.slab("JOINT", "castiron", [(x + .02, -r * 1.5), (x + .13 * s, -.13 * s), (x + .13 * s, .13 * s), (x + .02, r * 1.5)], TOP, z - .034 * s, z + .034 * s, pick(.006, 0, 0), seg=1))
    out.append(X.slab("JOINT", "castiron", [(x + .085 * s, p["lo"] - .034 * s), (x + .135 * s, p["lo"] - .034 * s), (x + .135 * s, p["up"] + .034 * s), (x + .085 * s, p["up"] + .034 * s)], SIDE, -.10 * s, .10 * s, pick(.008, 0, 0), seg=1))
    R = np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])            # turned about y -> about x
    f = [(0, .13 * s), (.215 * s, .13 * s), (.222 * s, .137 * s), (.222 * s, .160 * s), (.18 * s, .160 * s), (.18 * s, .166 * s), (0, .166 * s)]
    out.append(X.turned("JOINT FLANGE", "castiron", f if K.close() else [f[i] for i in (0, 2, 3, 6)], pick(48, 18, 9)).moved(R, (x, 0, zc)))
    for i in range(12):
        a = math.pi * (i + .5) / 6
        out += few(X.screw((x + .13 * s, .195 * s * math.cos(a), zc + .195 * s * math.sin(a)), (-1, 0, 0), .016 * s))
    for e in BOTH:                                                    # the steering cylinders' ears
        for d in (.045, -.045):
            o = rounded([(x + .09 * s, e * .08 * s), (x + .13 * s, e * .08 * s), (x + .25 * s, e * .25 * s), (x + .25 * s, e * .335 * s), (x + .17 * s, e * .335 * s), (x + .09 * s, e * .20 * s)], .03 * s, pick(4, 1, 1))
            out.append(X.slab("CYLINDER EAR", "castiron", o, TOP, zc + (d - .010) * s, zc + (d + .010) * s, 0))
        out.append(tube("CYLINDER PIN", "castiron", [(x + .20 * s, e * .29 * s, zc - .064 * s), (x + .20 * s, e * .29 * s, zc + .064 * s)], .020 * s, pick(16, 7, 4)))
    return out


def front(q, teeth=0):
    @drawn
    def make(v):
        """The drum's frame: two cheeks of welded box, a beam across in front and behind, the bars that scrape, the motors' housings."""
        b, p = Bench(v), places(v)
        s, R, W, D = p["s"], v.tyre_r, v.width / 2, 2 * drum_half(v)
        zc = p["zr"]
        xf, xr = R + .06, -R - .06                                    # the beams' inner faces
        tf, tr = .17 * s, .19 * s
        hf, hr = (.15 * s, .17 * s), (.22 * s, .24 * s)               # under and over the drum's middle
        y0 = D / 2 + .016
        wide = W - y0
        near = X.near()
        # ---- the cheeks, deeper round the drum's middle
        g = .30 * s
        low = K.through([(xr - tr * .5, zc - hr[0] + .02), (-g * 1.5, zc - .20 * s), (-g * .7, zc - .27 * s), (g * .7, zc - .27 * s), (g * 1.5, zc - .17 * s), (xf + tf * .5, zc - hf[0] + .02)], .04) if near else np.array([(xr - tr * .5, zc - hr[0]), (0, zc - .27 * s), (xf + tf * .5, zc - hf[0])])
        top = np.array([(xr - tr * .5, zc + hr[1] - .02), (-.45 * s, zc + hr[1] - .02), (.45 * s, zc + hf[1] - .02), (xf + tf * .5, zc + hf[1] - .02)])
        for e in BOTH:
            b.add(*[q_.moved(t=(0, e * (y0 + wide / 2), 0)) for q_ in X.box("DRUM CHEEK", top, low, wide, t=.012, lip=.007, plate=.014, ends=False, r=.003)])
            # the spindle it hangs on, down in the drum's end
            yi = drum_half(v) * .9 - (.05 if R < .5 else .10) - .01
            b.add(tube("AXLE STUB", "castiron", [(0, e * yi, zc), (0, e * (y0 + .02), zc)], .15 * R, pick(28, 12, 6)))
            b.add(*hub(0, zc, W - .009, W + .036 * s, .150 * s, e, "blackpaint"))
            if K.close():                                             # hoses to the motor, along the cheek's top
                yy = e * (y0 + wide * .55)
                b.add(tube("HOSE", "hose", K.through([(-.10 * s, e * (W + .014), zc + .03 * s), (-.24 * s, e * (W + .030), zc + .10 * s), (-.36 * s, e * (W + .012), zc + hr[1]), (-.46 * s, yy, zc + hr[1] + .010), (xr - .04, yy, zc + hr[1] + .012)], .02), .011, 8))
                b.add(rbox("HOSE CLAMP", "zinc", (.03, .035, .028), (-.60 * s, yy, zc + hr[1] + .006), .003, 1))
        # ---- the beams across
        n, g_ = pick(7, 3, 1), pick(5, 2, 1)
        e_ = .030 * s if not q.old else .010
        b.add(X.pressed("FRONT BEAM", "body", [(xf, zc - hf[0]), (xf + tf - .03 * s, zc - hf[0]), (xf + tf, zc - hf[0] + .06 * s), (xf + tf, zc + hf[1] - .05 * s), (xf + tf - .05 * s, zc + hf[1]), (xf, zc + hf[1])], [.036 * s, .05 * s, .05 * s, .05 * s, .05 * s, .036 * s], SIDE, -W, W, e_, n, g_),
              X.pressed("REAR BEAM", "body", [(xr - tr, zc - hr[0]), (xr, zc - hr[0]), (xr, zc + hr[1]), (xr - tr, zc + hr[1])], [.045 * s, .036 * s, .036 * s, .045 * s], SIDE, -W, W, e_, n, g_))
        # ---- the round flange behind it, on the joint's
        zj = (p["up"] + p["lo"]) / 2
        a0, a1 = v.waist + .167 * s, xr - tr + .01
        turn = np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])
        b.add(X.turned("FRAME FLANGE", "body", [(0, a0), (.222 * s, a0), (.222 * s, a0 + .030 * s), (.17 * s, a0 + .034 * s), (.17 * s, a1), (0, a1)], pick(48, 18, 9)).moved(turn, (0, 0, zj)))
        for i in range(12):
            a = math.pi * (i + .5) / 6
            b.add(*few(X.screw((a0 + .030 * s, .195 * s * math.cos(a), zj + .195 * s * math.sin(a)), (1, 0, 0), .016 * s)))
        # ---- the bars that keep it clean
        arms = [y for y in np.linspace(-D / 2 + .25, D / 2 - .25, 4)]
        r_ = R - (2 * R * .066 if teeth else 0)
        for way, x, z in ((1, xf + .02, zc + hf[1] - .05 * s), (-1, xr - .02, zc + hr[1] - .06 * s)):
            if teeth:
                b.add(*comb(r_, R, D / 2, way, zc, teeth, (x, z), arms))
            else:
                b.add(*[q_.moved(t=(0, 0, zc)) for q_ in scraper(R, D / 2 - .01, way, 27 if way > 0 else 30, arms=arms, beam=(x, z - zc))])
        # ---- eyes to tie it down by, reflectors, a step on the beam
        for e in BOTH if near else ():
            b.add(X.slab("LIFTING EYE", "body", rounded([(xf + .015, zc + hf[1] - .02), (xf + .015, zc + hf[1] + .055), (xf + .055, zc + hf[1] + .085), (xf + .095, zc + hf[1] + .055), (xf + .11, zc + hf[1] - .02)], [0, .03, .035, .03, 0], pick(6, 2, 1)), SIDE, *sorted((e * (W - .105), e * (W - .085))), pick(.003, 0, 0), seg=1, holes=[K.circle(xf + .058, zc + hf[1] + .045, .020, 14)] if K.close() else ()))
            b.add(*few(X.slab("REFLECTOR", "lens_amber", K.circle(e * (W - .14 * s), zc + .01, .032, 20), np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]]), xf + tf - .002, xf + tf + .008, .002)))
        b.boxes = [((.17 * s, 2 * W, .32 * s), (xf + tf / 2, 0, zc)), ((.19 * s, 2 * W, .46 * s), (xr - tr / 2, 0, zc)), *(((2 * R + .1, wide, .4 * s), (0, e * (y0 + wide / 2), zc)) for e in BOTH)]
        return b.done()
    return make


def comb(r0, R, half, way, zc, rows, beam, arms) -> list:
    """Teeth that reach between a pad drum's rows down to its shell."""
    out = []
    a = math.radians(24)
    n, u = np.array([way * math.cos(a), math.sin(a)]), np.array([-way * math.sin(a), math.cos(a)])
    c = np.array([0, zc])
    q = lambda f, g: tuple(c + n * f + u * g)                         # noqa: E731
    wide = half / rows
    for k in range(-rows, rows + 1):                                  # between the rows and at both ends
        y = np.clip(k * wide, -half + .02, half - .02)
        out.append(X.slab("SCRAPER TOOTH", "worn", K._ccw(np.array([q(r0 + .012, 0), q(R + .06, 0), q(R + .06, .012), q(r0 + .012, .007)])), SIDE, y - .012, y + .012, 0))
    out.append(X.slab("SCRAPER BAR", "blackpaint", K._ccw(np.array([q(R + .035, .012), q(R + .035, .028), q(R + .125, .028), q(R + .125, .012)])), SIDE, -half, half, 0))
    if X.near():
        e = np.array(q(R + .12, .02))
        for y in arms:
            d = np.array(beam) - e
            g = np.array([-d[1], d[0]]) / np.linalg.norm(d) * .035
            out.append(X.slab("SCRAPER BRACKET", "blackpaint", K._ccw(np.array([e - g, e + g, np.array(beam) + g, np.array(beam) - g])), SIDE, y - .006, y + .006, 0))
    return out


def rows(v):
    b = round((v.width - v.rear_w) / 2 - .012, 4)
    return [(0.0, round(drum_half(v) / 2, 4), True, False, True, False), (-v.wheelbase, b, False, False, True, False)]


ROCK = Move("rock", "Drum's frame rocks", -12.0, 12.0, "°", .5)


def on_joint(drum, frame):
    """The front wheels are the drum's halves; they and the frame hang on the joint, that rocks."""
    def more(v, rig):
        p, f = places(v), {i: getattr(v, i) for i in ASKS}
        node = Node("rock", "Drum's frame", "front", (v.waist, 0.0, round((p["up"] + p["lo"]) / 2, 4)), "x", lambda q, at: q["rock"])
        for i, name in (("wheel_fl", "Drum, left half"), ("wheel_fr", "Drum, right half")):
            rig.nodes[i].on, rig.nodes[i].name = "rock", name
        rig.nodes = {"rock": node, **rig.nodes}
        rig.puts = [q for q in rig.puts if not (q.kind == "axle" and q.at[0] == 0.0)]
        for q in rig.puts:
            if q.on in ("wheel_fl", "wheel_fr"):
                q.shape, q.v = drum, {**q.v, "tyre_w": drum_half(v)}
        rig.puts += [Put("soil_waist", f, "front", kind="body"), Put(frame, f, "rock", kind="body")]
        rig.moves.append(ROCK)
        s, z = p["s"], round((p["up"] + p["lo"]) / 2, 4)
        for e, side in ((1, "left"), (-1, "right")):
            rig.marks.append(("rock", (v.tyre_r + .06 + .17 * s, e * v.width / 2, p["zr"])))              # the frame's corners swing out ahead
            rig.rams.append(Ram(f"steer_{side}", f"Steering cylinder, {side}", ("body", (p["xf"] - .26 * s, e * .30 * s, z)), ("front", (v.waist + .20 * s, e * .29 * s, z)), .038 * s, (0, 0, 1)))
        for k, y in enumerate((-.05, .05)):                           # oil for the drum's motors, over the joint
            rig.lines.append(hose(f"hose_drum_{k + 1}", "Hose to the drum", "body", ("body", (p["xf"] + .03, y * s * 1.6, p["up"] + .115 * s)), (1, 0, .45), ("rock", (-v.tyre_r - .06 - .19 * s, y * s * 2.4, p["zr"] + .20 * s)), (-1, 0, .35), .014, 1.05))
        return rig
    return more


def run(i, label, drum, frame, wheel, weight):
    return Run(i, label, None, weight=weight, asks=(*ASKS, "steer"), wheels=rows, steers=("bent",), angle={"bent": 35.0}, shapes={"wheel": wheel, "axle": "earth_axle"}, moves=(ROCK,), more=on_joint(drum, frame))


MODULES = (
    Body("soil_roller", "Today's", rear(NOW), weight=5, asks=ASKS), Body("soil_roller_old", "Of the eighties", rear(OLD), weight=1, asks=ASKS), Shape("soil_waist", "Joint", waist, asks=ASKS), Shape("soil_front", "Drum's frame", front(NOW), asks=ASKS),
    Shape("soil_front_pads", "Drum's frame, comb between the pads", front(NOW, 5), asks=ASKS), Shape("soil_front_old", "Drum's frame", front(OLD), asks=ASKS),
    run("soil_smooth", "Smooth drum", "drum_soil", "soil_front", "block_wheel", 5), run("soil_pads", "Drum with pads", "drum_pads", "soil_front_pads", "bar_wheel", 3), run("soil_old", "Smooth drum, painted rims", "drum_soil", "soil_front_old", "old_wheel", 1))
