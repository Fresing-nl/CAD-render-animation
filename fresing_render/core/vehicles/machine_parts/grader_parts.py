"""The grader (task 0891g): a long neck that bends over the blade, the front axle whose wheels lean, the rear half with the engine and the wheels in pairs.

All of it is drawn where it stands with every joint at zero. The numbers belong to a 16 t; ``s`` = ``n["big"]`` = this one's size against that.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, m3, rbox
from . import earth_cabs as C
from ._kit import Bench, Body, Extra, Move, Node, Put, Ram, Run, Shape, hose
from .dozer_parts import RIP, ripper
from .loader_bodies import ladder, rail
from .roller_parts import aim
from .roller_road import lamp
from .site_shell import grip, latch, letters, shell, z_at

ASKS = ("rear", "nose", "under", "floor", "deck", "seat", "room", "width", "wheelbase", "waist", "tyre_r", "tyre_w", "arm", "face", "lifts", "n", "top")


@dataclass(frozen=True)
class Look:
    nose: float = .12                                                 # how round the hood is behind
    fall: float = .16
    edge: float = .038
    old: bool = False


NOW, OLD = Look(), Look(.02, .02, .014, True)


def places(v) -> dict:
    n = dict(v.n)
    s, d, r = n["big"], n["wheelbase"] - v.wheelbase, v.tyre_r
    y = round(v.width / 2 - v.tyre_w / 2, 4)                          # the wheels' middle
    zc = round(r * .985, 4)
    xc = v.seat[0] + v.room[0] / 2                                    # the cab's front
    end, tip = n["circle"] - n["ring"] + v.face + n["edge"], v.arm[0] - .54 * s      # the ring's back; its front stays behind the drawbar's nose, on a short one it is smaller
    ring = min(n["ring"], (tip - end) / 2)
    circle = end + ring
    return {"s": s, "d": d, "y": y, "zc": zc, "lean": round(y - .61 * v.tyre_w - .185 * s, 4), "zp": round(zc + .105 * s, 4), "xc": xc, "xb": v.seat[0] - v.room[0] / 2, "circle": circle, "ring": ring, "rise": max(circle + ring, n["circle"] + n["ring"]) + .18 * s, "edge": v.face, "blade": n["blade"], "high": n["high"],
            "pair": -v.wheelbase + n["pair"] / 2, "half": n["pair"] / 2, "case": round(y - v.tyre_w / 2 - .055 * s, 4), "yoke": circle + .20 * s, "neck": .165 * s, "zt": v.floor + .36 * s, "zu": v.floor - .005, "zj": .5 * (v.under + v.floor) + .16 * s}


def neck(v, p) -> tuple:
    """The neck's outline from the nose to the joint: (its top line, its under line), both from the front backwards."""
    s, xc = p["s"], p["xc"]
    zt, zu = p["zt"], p["zu"]
    up = -.30 * s                                                     # where it begins to rise
    a = p["rise"]                             # from here on it is high enough for the ring
    end = v.waist + .22 * s
    top = [(.44 * s, p["zp"] + .38 * s), (up, p["zp"] + .42 * s), (a, zt - .05 * s), (p["yoke"], zt), (xc + .42 * s, zt), (xc + .035, zt - .10 * s), (xc + .035, v.floor - .05), (end, v.floor - .06)]
    low = [(.44 * s, p["zp"] + .10 * s), (up - .10 * s, p["zp"] + .12 * s), (a - .02 * s, zu - .02 * s), (xc + .34 * s, zu), (xc - .02 * s, zu - .42 * s), (end, p["zj"] - .24 * s)]
    return top, low


def far(parts, *small) -> list:
    """In traffic the small ones named here are left out."""
    return [q for q in parts if not (K.light() and any(n in q.name for n in small))]


# --------------------------------------------------------------------------------------------- the front
def front(q):
    @drawn
    def make(v):
        b, p = Bench(v), places(v)
        s, h, near, xc, hw = p["s"], p["neck"], X.near(), p["xc"], v.room[1] / 2
        top, low = neck(v, p)
        rt, rl = [.05 * s, .30 * s, .45 * s, .2 * s, .10 * s, .04 * s, .02, .02], [.05 * s, .30 * s, .45 * s, .28 * s, .30 * s, .02]
        N = pick(8, 2, 1)
        o = rounded([*top, *low[::-1]], [*rt, *rl[::-1]], N)
        web = X.less(K._ccw(np.array(o)))
        O = np.array(o)

        def over(x):                                                  # the neck's upper line as it is drawn, its corners round
            a, c = O, np.roll(O, -1, 0)
            i = (a[:, 0] - x) * (c[:, 0] - x) <= 0
            d = np.where(np.abs(c[i, 0] - a[i, 0]) < 1e-9, 1.0, c[i, 0] - a[i, 0])
            return float((a[i, 1] + (c[i, 1] - a[i, 1]) * np.clip((x - a[i, 0]) / d, 0, 1)).max())
        if near:                                                      # (under its flanges, not in one plane with them)
            web = max(X.K.m3.CrossSection([web]).offset(-.005 * s, m3.JoinType.Miter, 4.0).to_polygons(), key=len)
        b.add(X.slab("NECK", "body", web, SIDE, -h + .012 * s, h - .012 * s, pick(.003, 0, 0), seg=1))
        # its flanges stand over the web: a box welded of four plates
        if near:
            t1 = X.K.m3.CrossSection([K._ccw(np.array(o))])
            inner = t1.offset(-.022 * s, m3.JoinType.Miter, 4.0)
            band = t1 - inner
            keep = X.cross([(p["xc"] + .05, -1.0), (.46 * s, -1.0), (.46 * s, 9.0), (p["xc"] + .05, 9.0)])
            b.add(X.solid("NECK FLANGE", "body", X.prism(band ^ keep, SIDE, -h, h), 30))
        # ---- the nose: a cast head with the pin the axle rocks on, a push plate in front
        zp, x1 = p["zp"], v.nose
        b.add(X.slab("NOSE", "body", rounded([(-.24 * s, zp + .12 * s), (.40 * s, zp + .12 * s), (.40 * s, zp + .36 * s), (-.24 * s, zp + .36 * s)], .05 * s, pick(5, 1, 1)), SIDE, -.21 * s, .21 * s, pick(.012, 0, 0), seg=2))
        for x in (.205 * s, -.205 * s):
            b.add(X.slab("AXLE EAR", "castiron", rounded([(-.13 * s, zp + .20 * s), (-.085 * s, zp - .085 * s), (.085 * s, zp - .085 * s), (.13 * s, zp + .20 * s)], [.01, .08 * s, .08 * s, .01], pick(7, 2, 1)), FRONT, x - .030 * s, x + .030 * s, pick(.004, 0, 0), seg=1))
        xo, zo = v.arm[0], v.arm[2]                                   # cheeks under the neck that hold the drawbar's ball
        for e in BOTH:
            b.add(X.slab("DRAWBAR EAR", "castiron", rounded([(xo + .13 * s, zp + .22 * s), (xo + .10 * s, zo - .08 * s), (xo - .09 * s, zo - .08 * s), (xo - .15 * s, zp + .38 * s)], [.01, .07 * s, .07 * s, .01], pick(6, 1, 1)), SIDE, *sorted((e * .070 * s, e * .115 * s)), pick(.004, 0, 0), seg=1))
        b.add(tube("AXLE PIN", "castiron", [(-.26 * s, 0, zp), (.26 * s, 0, zp)], .042 * s, pick(24, 10, 5)))
        b.add(rbox("PUSH PLATE", "body", (.032 * s, .92 * s, .30 * s), (x1 - .016 * s, 0, zp + .22 * s), .010 if K.close() else 0, 1 if K.close() else 0),
              rbox("PUSH PLATE FOOT", "body", (x1 - .38 * s - .02, .30 * s, .20 * s), ((x1 + .38 * s) / 2 - .01, 0, zp + .23 * s), 0, 0))
        if near:
            b.add(*(X.slab("TIE DOWN EYE", "body", rounded([(x1 - .035 * s, zp + .10 * s), (x1 - .035 * s, zp - .02 * s), (x1 - .13 * s, zp - .02 * s), (x1 - .16 * s, zp + .10 * s)], .035 * s, pick(4, 1, 1)), SIDE, y - .014, y + .014, 0, holes=[K.circle(x1 - .085 * s, zp + .035 * s, .024 * s, pick(18, 8, 4))] if K.close() else []) for y in (-.17 * s, .17 * s)))
            for y in BOTH:                                            # head lamps on short posts on the nose
                yl = .30 * s
                b.add(tube("LAMP POST", "blackpaint", [(.30 * s, y * yl, zp + .36 * s), (.30 * s, y * yl, zp + .47 * s)], .016 * s, pick(12, 6, 3)), rbox("LAMP POST", "blackpaint", (.05 * s, .20 * s, .018 * s), (.30 * s, y * .245 * s, zp + .352 * s), 0, 0))
                lamp(b, .32 * s, y * yl, zp + .51 * s, y, s)
        # ---- the yoke over the ring: two horns the lifting cylinders hang from, the arm the sideways one pushes from
        xy, zt = p["yoke"], p["zt"]
        zh, yh = zt + .57 * s, .60 * s
        oh = rounded([(0, zt - .30 * s), (.21 * s, zt - .30 * s), (yh + .06 * s, zt + .20 * s), (yh + .06 * s, zh + .02 * s), (yh - .06 * s, zh + .06 * s), (yh - .09 * s, zt + .28 * s), (.20 * s, zt + .04 * s), (0, zt + .04 * s)], [0, .06 * s, .18 * s, .05 * s, .06 * s, .16 * s, .10 * s, 0], pick(6, 1, 1))
        for e in BOTH:
            m = [(e * a, c) for a, c in oh]
            for x in (xy - .125 * s, xy + .085 * s):
                b.add(X.slab("CYLINDER YOKE", "body", K._ccw(np.array(m)), FRONT, x, x + .040 * s, pick(.004, 0, 0), seg=1))
            if near:
                b.add(rbox("CYLINDER YOKE", "body", (.18 * s, .020 * s, .24 * s), (xy, e * (yh - .10 * s), zt + .31 * s), 0, 0))
            b.add(tube("CYLINDER PIN", "castiron", [(xy - .14 * s, e * yh, zh - .03 * s), (xy + .14 * s, e * yh, zh - .03 * s)], .028 * s, pick(16, 7, 4)))
        for x in (xy - .307 * s, xy - .203 * s) if near else ():
            b.add(X.slab("CYLINDER EAR", "body", rounded([(-.10 * s, zt - .20 * s), (-.40 * s, zt - .24 * s), (-.43 * s, zt - .41 * s), (-.34 * s, zt - .42 * s), (-.10 * s, zt - .34 * s)], .04 * s, pick(4, 1, 1)), FRONT, x - .012 * s, x + .012 * s, 0))
        if near:
            b.add(tube("CYLINDER PIN", "castiron", [(xy - .33 * s, -.385 * s, zt - .36 * s), (xy - .18 * s, -.385 * s, zt - .36 * s)], .022 * s, pick(14, 6, 4)))
        # ---- under the cab: beams across, the floor's frame, a ladder behind the blade's reach
        xb, zf = p["xb"], v.floor
        for x in (xc - .16 * s, xb + .14 * s):
            b.add(rbox("CAB BEAM", "body" if q.old else "blackpaint", (.12 * s, 2 * hw - .04, .10 * s), (x, 0, zf - .085 - .05 * s + .035), 0, 0))
        xl0, xl1 = xb + .04, xb + .42 * s
        for e in BOTH:
            b.add(*ladder(xl0, xl1, e * (hw + .06 * s), .46 * s, zf - .05, e, max(3, round((zf - .5) / .36))))
            for z in (zf - .16 * s, zf - .60 * s) if near else ():
                b.add(rbox("STEP BRACKET", "blackpaint", (.05 * s, hw + .05 * s - h, .05 * s), ((xl0 + xl1) / 2 + .06, e * (hw + .05 * s + h) / 2 - e * .005, z), 0, 0))
        # ---- the joint: two plates on each side of the neck's end, the pins, the bending cylinders' feet
        xw, zj, r = v.waist, p["zj"], .062 * s
        for z in (zj + .20 * s, zj - .20 * s):
            b.add(X.slab("HINGE PLATE", "body", [(xw + .40 * s, -h * .98), (xw + .40 * s, h * .98), (xw, r * 2.0), (xw - r * 1.6, r * 1.2), (xw - r * 1.6, -r * 1.2), (xw, -r * 2.0)] if not near else K._ccw(X.cross([(xw + .40 * s, -h * .98), (xw + .40 * s, h * .98), *[(xw - r * 2 * math.cos(a), r * 2 * math.sin(a)) for a in np.linspace(math.pi / 2, -math.pi / 2, pick(20, 8, 3))]]).hull().to_polygons()[0]), TOP, z - .030 * s, z + .030 * s, pick(.005, 0, 0), seg=1))
        for e in BOTH if near else ():
            for z in (.052 * s, -.052 * s):
                b.add(X.slab("CYLINDER FOOT", "body", rounded([(xw + .54 * s, e * h * .9), (xw + .62 * s, e * .46 * s), (xw + .50 * s, e * .46 * s), (xw + .36 * s, e * h * .9)], [.01, .04 * s, .04 * s, .01], pick(5, 1, 1)), TOP, zj + z - .010 * s, zj + z + .010 * s, 0))
            b.add(tube("CYLINDER PIN", "castiron", [(xw + .56 * s, e * .40 * s, zj - .075 * s), (xw + .56 * s, e * .40 * s, zj + .075 * s)], .022 * s, pick(14, 6, 4)))
        if near:                                                      # the block the hoses from behind end at
            b.add(rbox("HOSE BLOCK", "zinc", (.09 * s, .13 * s, .06 * s), (xw + .375 * s, h + .055 * s, zj + .10 * s), 0, 0))
        # ---- its number, valves and pipes on the neck
        xm = (p["yoke"] + xc) / 2 + .03 * s
        for e in BOTH:
            b.add(*letters(f"FR {v.lifts:.0f}", .115 * s, (xm + .10 * s, e * (h - .012 * s + .0008), z_at(top, xm) - .18 * s), (0, e, 0)))
        if near:
            for k, y in enumerate((.055, .085, .115)):
                f = np.linspace(xc + .34 * s, -.46 * s, pick(34, 14, 4))              # along the neck's own line, from block to block
                b.add(tube("PIPE", "steel", [(x, y * s, over(x) + .016 * s) for x in f], .0085 * s, pick(8, 4, 3)))
            for x in (xc + .34 * s, -.46 * s):
                b.add(rbox("PIPE BLOCK", "zinc", (.06 * s, .13 * s, .045 * s), (x, .085 * s, over(x) + .016 * s), 0, 0))
            for x in (xc + .60 * s, (xy + p["circle"] + p["ring"]) / 2 + .1 * s, -.75 * s):
                b.add(rbox("PIPE CLAMP", "blackpaint", (.035, .10 * s, .022 * s), (x, .085 * s, over(x) + .016 * s), 0, 0))
        L = np.asarray(top[1:5])
        b.boxes = [((x0 - x1_, 2 * h, .36 * s), ((x0 + x1_) / 2, 0, (z0 + z1) / 2 - .16 * s)) for (x0, z0), (x1_, z1) in zip(L, L[1:])] + [((xc - xw, 2 * h, .5 * s), ((xc + xw) / 2, 0, zf - .32 * s))]
        return b.done()
    return make


@drawn
def axle(v):
    """The front axle: an arched beam on the nose's pin; at its ends the eyes the wheels lean in."""
    p = places(v)
    s, zc, zp, yl = p["s"], p["zc"], p["zp"], p["lean"]
    a = [(-yl - .02 * s, zc - .075 * s), (-.30 * s, zp - .11 * s), (.30 * s, zp - .11 * s), (yl + .02 * s, zc - .075 * s), (yl + .02 * s, zc + .075 * s), (.30 * s, zp + .075 * s), (-.30 * s, zp + .075 * s), (-yl - .02 * s, zc + .075 * s)]
    o = rounded(a, [.07 * s, .20 * s, .20 * s, .07 * s, .07 * s, .20 * s, .20 * s, .07 * s], pick(6, 1, 1))
    out = [X.slab("FRONT AXLE", "body", o, FRONT, -.090 * s, .090 * s, pick(.014, 0, 0), seg=2)]
    for x in (-.134 * s, -.206 * s) if X.near() else ():                 # ears for the cylinder that leans the wheels, in front
        out.append(X.slab("CYLINDER EAR", "body", rounded([(-.09 * s, zp - .06 * s), (-.22 * s, zp - .06 * s), (-.20 * s, zc - .16 * s), (-.12 * s, zc - .16 * s)], .035 * s, pick(4, 1, 1)), FRONT, x - .008 * s, x + .008 * s, 0))
    if X.near():
        out += [rbox("CYLINDER EAR", "body", (.13 * s, .12 * s, .05 * s), (-.150 * s, -.155 * s, zp - .045 * s), 0, 0), tube("CYLINDER PIN", "castiron", [(-.120 * s, -.16 * s, zc - .125 * s), (-.222 * s, -.16 * s, zc - .125 * s)], .018 * s, pick(12, 6, 4))]
        for e in BOTH:                                                # ears for the steering cylinders, behind
            out += [X.slab("CYLINDER EAR", "body", rounded([(-.09 * s, e * .05 * s), (-.38 * s, e * .09 * s), (-.38 * s, e * .19 * s), (-.09 * s, e * .24 * s)], .035 * s, pick(4, 1, 1)), TOP, zc + (.155 + dz) * s - .008 * s, zc + (.155 + dz) * s + .008 * s, 0) for dz in (.045, -.045)]
            out.append(tube("CYLINDER PIN", "castiron", [(-.335 * s, e * .14 * s, zc + .093 * s), (-.335 * s, e * .14 * s, zc + .217 * s)], .018 * s, pick(12, 6, 4)))
    m = Model(out)
    m.boxes = [((.2 * s, 2 * yl, .16 * s), (0, 0, (zc + zp) / 2))]
    return m


@drawn
def knuckle(v):
    """What leans, the left one, its pin at 0: a fork that holds the wheel's upright pin, an arm down to the bar between both."""
    s, L = v.r / .05, v.long                                          # ``long`` = out to the wheel's middle
    if K.light():
        return [rbox("LEAN KNUCKLE", "castiron", (.3 * s, L + .05 * s, .2 * s), (0, L / 2, 0), 0, 0)]
    out = [X.slab("LEAN KNUCKLE", "castiron", rounded([(-.075 * s, -.10 * s), (.055 * s, -.10 * s), (.055 * s, .10 * s), (-.075 * s, .10 * s)], .035 * s, pick(4, 1, 1)), FRONT, x - .020 * s, x + .020 * s, 0) for x in (-.132 * s, .132 * s)]
    out.append(rbox("LEAN KNUCKLE", "castiron", (.30 * s, .040 * s, .20 * s), (0, .072 * s, 0), 0, 0))
    out += [rbox("LEAN KNUCKLE", "castiron", (.13 * s, L - .02 * s, .045 * s), (0, (L + .10 * s) / 2, z), 0, 0) for z in (.088 * s, -.088 * s)]
    out.append(tube("LEAN PIN", "castiron", [(-.17 * s, 0, 0), (.17 * s, 0, 0)], .030 * s, pick(16, 7, 4)))
    if X.near():
        out += [X.slab("LEAN ARM", "castiron", rounded([(-.045 * s, .02 * s), (.06 * s, .02 * s), (.045 * s, -v.drop - .045 * s), (-.045 * s, -v.drop - .045 * s)], .035 * s, pick(5, 1, 1)), FRONT, x - .014 * s, x + .014 * s, 0) for x in (.134 * s, -.134 * s)]
        out.append(tube("LEAN BAR PIN", "castiron", [(-.205 * s, 0, -v.drop), (.195 * s, 0, -v.drop)], .018 * s, pick(12, 6, 4)))
        out.append(tube("KING PIN", "castiron", [(0, L, -.125 * s), (0, L, .115 * s)], .034 * s, pick(16, 7, 4)))
    return out


@drawn
def king(v):
    """What turns with a steered wheel, its upright pin at 0: the hub's stub, the arm the steering cylinder pushes."""
    s, w = v.r / .05, v.wide
    out = [rbox("HUB", "castiron", (.13 * s, .13 * s, .120 * s), (0, 0, 0), .02 if K.close() else 0, 1 if K.close() else 0), tube("HUB", "castiron", [(0, 0, 0), (0, w, 0)], .055 * s, pick(20, 9, 5))]
    if X.near():
        o = rounded([(.055 * s, w), (.055 * s, -.055 * s), (-.10 * s, -.06 * s), (-.27 * s, -v.long - .05 * s), (-.38 * s, -v.long - .02 * s), (-.37 * s, -v.long + .06 * s), (-.16 * s, w)], [.02 * s, .05 * s, .04 * s, .04 * s, .04 * s, .04 * s, .06 * s], pick(5, 1, 1))
        out += [X.slab("STEERING ARM", "castiron", o, TOP, *((.155 + e * .045) * s - .009 * s, (.155 + e * .045) * s + .009 * s), 0) for e in BOTH]
        out.append(tube("KING PIN", "castiron", [(0, w - .030 * s, .05 * s), (0, w - .030 * s, .215 * s)], .028 * s, pick(16, 7, 4)))
        out.append(tube("STEERING PIN", "castiron", [(-.335 * s, -v.long, .091 * s), (-.335 * s, -v.long, .219 * s)], .016 * s, pick(12, 6, 4)))
    return out


@drawn
def bar(v):
    """The bar that ties both leaning knuckles together: from one pin to the other."""
    L, r = v.long / 2, v.r
    return [tube("LEAN BAR", "blackpaint", [(0, -L + .03, 0), (0, L - .03, 0)], r, pick(16, 7, 4)), *(X.slab("LEAN BAR", "castiron", K.circle(e * L, 0, r * 1.7, pick(24, 9, 5)), FRONT, -.018, .018, 0) for e in BOTH)]


# --------------------------------------------------------------------------------------------- the rear half
def rear(q):
    @drawn
    def make(v):
        b, p = Bench(v), places(v)
        s, near, xw, zj, h = p["s"], X.near(), v.waist, p["zj"], p["neck"]
        x0, xp, zc = v.rear, p["pair"], p["zc"]
        yf, z0, z1 = .27 * s, p["zj"] - .26 * s, p["zj"] + .26 * s
        # ---- its frame: two long plates, a head with the joint's plates, the bumper that is its counterweight
        xh = xw - .20 * s
        o = rounded([(xh, z0), (xh, z1), (x0 + .05, z1), (x0 + .05, z0 + .12 * s), (xp - .5 * s, z0 + .02 * s)], .04 * s, pick(4, 1, 1))
        for e in BOTH:
            b.add(X.slab("REAR FRAME", "body" if q.old else "chassis", K._ccw(np.array(o)), SIDE, *sorted((e * (yf - .028 * s), e * yf)), pick(.004, 0, 0), seg=1))
        b.add(rbox("REAR FRAME", "body" if q.old else "chassis", (.05 * s, 2 * yf, z1 - z0), (xh - .02 * s, 0, zj), 0, 0))
        r = .062 * s
        for z in (zj + .20 * s, zj - .20 * s):
            for u in (.062 * s, -.062 * s):
                b.add(*C_ears("HINGE PLATE", xh - .01, yf * .82, z + u, .042 * s, xw, r))
            b.add(tube("HINGE PIN", "castiron", [(xw, 0, z - .105 * s), (xw, 0, z + .105 * s)], r, pick(24, 10, 5)))
            b.add(*few(X.slab("HINGE PIN CAP", "castiron", K.circle(xw, 0, r * 1.5, 24), TOP, z + .083 * s, z + .100 * s, .004), [X.screw((xw + r * 1.1 * math.cos(a), r * 1.1 * math.sin(a), z + .100 * s), (0, 0, 1), .014 * s) for a in np.radians(range(20, 380, 60))]))
        for e in BOTH if near else ():                                # where the bending cylinders push
            for z in (.052 * s, -.052 * s):
                b.add(X.slab("CYLINDER EAR", "body" if q.old else "chassis", rounded([(xh - .06 * s, e * (yf - .01)), (xh - .08 * s, e * .50 * s), (xh - .24 * s, e * .50 * s), (xh - .34 * s, e * (yf - .01))], [.01, .04 * s, .05 * s, .01], pick(5, 1, 1)), TOP, zj + z - .010 * s, zj + z + .010 * s, 0))
            b.add(tube("CYLINDER PIN", "castiron", [(xh - .16 * s, e * .44 * s, zj - .075 * s), (xh - .16 * s, e * .44 * s, zj + .075 * s)], .022 * s, pick(14, 6, 4)))
        zp = z0 + .10 * s                                             # the case the pairs of wheels rock on
        b.add(tube("REAR AXLE", "castiron", [(xp, -p["case"] + .20 * s, zc), (xp, p["case"] - .20 * s, zc)], .135 * s, pick(32, 14, 7)))
        b.add(X.slab("AXLE SEAT", "castiron", rounded([(xp - .26 * s, zc + .02), (xp + .26 * s, zc + .02), (xp + .32 * s, z0 + .06 * s), (xp - .32 * s, z0 + .06 * s)], .04 * s, pick(4, 1, 1)), SIDE, -yf - .03 * s, yf + .03 * s, 0))
        del zp
        W = min(1.55 * s, v.width * .62)
        b.add(X.slab("BUMPER", "body" if q.old else "blackpaint", rounded([(x0, -W / 2), (x0 + .26 * s, -W / 2), (x0 + .26 * s, W / 2), (x0, W / 2)], [.10 * s, 0, 0, .10 * s], pick(14, 1, 1)), TOP, z0 + .10 * s, z1 + .02 * s, pick(.014, 0, 0), seg=2))
        # ---- the hood over the engine, between the wheels
        half = min(.53 * s, p["case"] - .14 * s)
        xa, xe, zb, zd = xw - .42 * s, x0 + .10 * s, z1 + .012, v.deck
        e = q.edge * s
        P = [(xa, zb), (xa, zd), (xe + .42 * s, zd - q.fall * .5 * s), (xe + .05 * s, zd - q.fall * s - .06 * s), (xe, zb)]
        rr = [1.2 * e, 1.6 * e, .5 * s, max(q.nose * s, 1.2 * e), 1.2 * e]
        L = xa - xe
        H = zd - zb
        o1 = rounded([(xa - .10 * s, zb + .06 * s), (xa - .47 * L, zb + .06 * s), (xa - .47 * L, z_at(P, xa - .47 * L) - .09 * s), (xa - .10 * s, zd - .09 * s)], .04 * s, pick(5, 1, 1))
        o2 = rounded([(xa - .50 * L, zb + .06 * s), (xe + .20 * s, zb + .06 * s), (xe + .20 * s, z_at(P, xe + .20 * s) - .13 * s), (xa - .50 * L, z_at(P, xa - .50 * L) - .10 * s)], .04 * s, pick(5, 1, 1))
        pk = [(xe + .32 * s, xa - .56 * L, zb + .16 * s, zb + .16 * s + .50 * H, 8)]
        b.add(*shell("HOOD", "body", P, rr, half, e, gaps=(o1, o2), pockets=pk, back=(half * .76, zb + .12 * s, zd - q.fall * s - .20 * s, 11), top=(xa - .485 * L,)))
        for y in BOTH:
            b.add(*letters(f"FR {v.lifts:.0f}", .21 * s, (xa - .27 * L - .02, y * (half + .0008), zb + .47 * H), (0, y, 0)))
            if near:
                b.add(*latch(xa - .15 * s, y * half, zb + .26 * s, y), *latch(xa - .53 * L, y * half, zb + .26 * s, y))
                b.add(*few([X.hinge((x, y * half, z_at(P, x) - .055 * s), (1, 0, 0), (0, y, 0), .09, .009, .03) for x in (xa - .16 * L, xa - .38 * L, xa - .60 * L, xe + .45 * s)]))
                yl = y * (half - .085 * s)
                b.add(rbox("REAR LAMP", "plastic", (.030, .12 * s, .30 * s), (xe + .006, yl, zb + .26 * s), .010 if K.close() else 0, 1 if K.close() else 0))
                for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                    b.lamp("REAR LAMP", f"{nm}.{'L' if y > 0 else 'R'}", fn, (.012, .095 * s, .080 * s), (xe - .012, yl, zb + (.17 + .092 * i) * s), (-1, 0, 0), .006, mm, **({"function": "left" if y > 0 else "right"} if fn == "indicator" else {}))
        # ---- on it: the exhaust, the air intake, rails to hold on to
        xo, yo = xa - .30 * s, -.24 * s
        if near:
            b.add(*few(X.slab("EXHAUST COLLAR", "steel", K.circle(xo, yo, .085 * s, 32), TOP, zd - .004, zd + .008, .002)))
            b.add(X.turned("SILENCER", "blackpaint", [(0, -.01), (.070 * s, -.01), (.070 * s, .348 * s), (.043 * s, .37 * s), (0, .37 * s)], pick(44, 14, 6)).moved(aim((0, 0, 1)), (xo, yo, zd)))
            from ..machines import bent
            b.add(tube("EXHAUST", "worn", bent([(xo, yo, zd + .35 * s), (xo, yo, zd + .58 * s), (xo - .14 * s, yo, zd + .70 * s)], .09 * s, pick(8, 3, 1)), .040 * s, pick(20, 9, 5)))
            b.add(X.turned("AIR INTAKE", "plastic", [(0, -.01), (.045 * s, -.01), (.045 * s, .13 * s), (.098 * s, .15 * s), (.105 * s, .16 * s), (.105 * s, .265 * s), (.095 * s, .285 * s), (0, .285 * s)], pick(48, 14, 6)).moved(aim((0, 0, 1)), (xo - .06 * s, .24 * s, zd)))
            if K.close():
                b.add(*(rbox("INTAKE SLOT", "ink", (.002, .010 * s, .05 * s), (0, 0, 0), 0, 0).moved(np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]]), (xo - .06 * s + .1052 * s * math.cos(a), .24 * s + .1052 * s * math.sin(a), zd + .215 * s)) for a in np.radians(range(0, 360, 20))))
            for y in BOTH:
                ya, c0, c1 = y * (half - .05 * s), xe + .62 * s, xa - .52 * s
                b.add(*rail([(c0, ya, z_at(P, c0) - .01), (c0, ya, zd + .11 * s), (c1, ya, zd + .11 * s), (c1, ya, zd - .01)], .014 * s, .07 * s))
        if K.close():
            b.add(*few([k.moved(aim((0, 0, 1)), (xe + .80 * s, 0, z_at(P, xe + .80 * s) - .004)) for k in (X.turned("RADIATOR CAP", "blackpaint", [(0, 0), (.05, 0), (.05, .02), (.04, .03), (0, .03)], 26),)]))
        # ---- the fuel tank behind the cab, across
        b.add(X.slab("HITCH", "castiron", rounded([(x0 + .02, -.09 * s), (x0 - .10 * s, -.06 * s), (x0 - .10 * s, .06 * s), (x0 + .02, .09 * s)], [0, .045 * s, .045 * s, 0], pick(6, 1, 1)), TOP, z0 + .17 * s, z0 + .20 * s, 0), X.slab("HITCH", "castiron", rounded([(x0 + .02, -.09 * s), (x0 - .10 * s, -.06 * s), (x0 - .10 * s, .06 * s), (x0 + .02, .09 * s)], [0, .045 * s, .045 * s, 0], pick(6, 1, 1)), TOP, z0 + .28 * s, z0 + .31 * s, 0),
              tube("HITCH PIN", "zinc", [(x0 - .055 * s, 0, z0 + .14 * s), (x0 - .055 * s, 0, z0 + .37 * s)], .020 * s, pick(14, 6, 4)))
        b.boxes = [((L, 2 * half, H), ((xa + xe) / 2, 0, (zb + zd) / 2)), ((xh - x0, 2 * yf, z1 - z0), ((xh + x0) / 2, 0, zj))]
        return b.done()
    return make


def C_ears(name, x0, half, z, t, xw, r) -> list:
    from .loader_bodies import ears
    return ears(name, "chassis", x0, 0, half, z, t, xw, r)


@drawn
def tandem(v):
    """The case between two rear wheels, the left one; at 0 the axle it rocks on: chains run in it to both wheels."""
    s, L, y0, y1, w = v.r / .20, v.long, 0.0, v.wide, v.track         # ``track`` = from the case's inside out to the wheels' discs
    a = np.linspace(-math.pi / 2, math.pi / 2, pick(16, 6, 2))
    r = .165 * s
    o = [(L + r * math.cos(t), r * math.sin(t)) for t in a] + [(0, .215 * s)] + [(-L - r * math.cos(t), -r * math.sin(t)) for t in a] + [(0, -.215 * s)]
    o = X.cross(o).hull().to_polygons()[0]
    out = [X.slab("CHAIN CASE", "body", K._ccw(np.array(o)), SIDE, y0, y1, pick(.016, 0, 0), seg=2), X.turned("REAR AXLE", "castiron", [(0, -.20 * s), (.165 * s, -.20 * s), (.165 * s, -.02 * s), (.205 * s, -.004), (.205 * s, .01), (0, .01)], pick(36, 15, 7))]
    for x in (L, -L):
        out.append(tube("AXLE STUB", "castiron", [(x, y1 - .01, 0), (x, w, 0)], .095 * s, pick(24, 10, 5)))
        out += few(X.turned("CASE COVER", "body", [(0, 0), (.135 * s, 0), (.135 * s, .010), (.12 * s, .016), (0, .016)], 40).moved(aim((0, 1, 0)), (x, y1 - .001, 0)), [X.screw((x + .118 * s * math.cos(t), y1 + .012, .118 * s * math.sin(t)), (0, 1, 0), .015 * s) for t in np.radians(range(0, 360, 45))])
    if K.close():
        out += X.flat([X.screw((x, -.0, z), (0, -1, 0), .016 * s) for x in (-.40 * L, .40 * L) for z in (.13 * s, -.13 * s)])
    m = Model(far(out, "AXLE STUB"))
    m.boxes = [((2 * L + .3 * s, y1, .36 * s), (0, y1 / 2, 0))]
    return m


# --------------------------------------------------------------------------------------------- the wheels
ROCK, LEAN, BEND, PAIRS = Move("rock", "Front axle rocks", -12.0, 12.0, "°", .5), Move("lean", "Front wheels lean", -16.0, 16.0, "°", .5), Move("bend", "Rear half bends", -25.0, 25.0, "°", .5), Move("pairs", "Rear pairs of wheels rock", -10.0, 10.0, "°", .5)


def rows(v):
    y = round(v.width / 2 - v.tyre_w / 2, 4)
    return [(0.0, y, True, v.steer == "front", False, False), (round(-v.wheelbase + dict(v.n)["pair"], 4), y, False, False, True, False), (-v.wheelbase, y, False, False, True, False)]


def on_joints(shape):
    def more(v, rig):
        p, f = places(v), {i: getattr(v, i) for i in ASKS}
        s, y, zc, yl, xp, zp = p["s"], p["y"], p["zc"], p["lean"], p["pair"], p["zp"]
        off, drop = y - yl, round(.215 * s, 4)
        level = lambda q: -math.degrees(math.asin(off * math.sin(math.radians(q["lean"])) / y))        # noqa: E731   leaning lifts one wheel and lowers the other: the axle follows the ground
        N = lambda i, name, on, at, how, val, way=(0.0, 0.0, 0.0): Node(i, name, on, tuple(round(c, 4) for c in at), how, val, way)     # noqa: E731
        nodes = {"rear_half": N("rear_half", "Rear half", "body", (v.waist, 0, p["zj"]), "z", lambda q, at: q["bend"]), "axle": N("axle", "Front axle", "body", (0, 0, zp), "x", lambda q, at: q["rock"] + level(q)),
                 "lean_bar": N("lean_bar", "Bar between the front wheels", "axle", (.16 * s, 0, zc - drop), "slide", lambda q, at: drop * math.sin(math.radians(q["lean"])), (0.0, 1.0, 0.0))}
        puts = [q for q in rig.puts if q.kind != "axle"]
        disc = .4 * v.tyre_w - (.05 if v.tyre_r < .5 else .10) - .025
        puts += [Put("grader_axle", f, "axle", kind="body"), Put("lean_bar", {"long": round(2 * yl, 4), "r": round(.024 * s, 4)}, "lean_bar", (.16 * s, 0, zc - drop), "axle"), Put(shape, f, "rear_half", kind="body")]
        for e, t, k in ((1, "left", "l"), (-1, "right", "r")):
            nodes["lean_" + k] = N("lean_" + k, f"Front wheel's knuckle, {t}", "axle", (0, e * yl, zc), "x", lambda q, at: q["lean"])
            nodes["pair_" + k] = N("pair_" + k, f"Rear pair, {t}", "rear_half", (xp, e * p["case"], zc), "y", lambda q, at, e=e: e * q["pairs"])
            puts += [Put("lean_knuckle", {"r": round(.05 * s, 4), "long": round(off, 4), "drop": drop}, "lean_" + k, (0, e * yl, zc), "axle", (1, e)), Put("king_hub", {"r": round(.05 * s, 4), "wide": round(disc, 4), "long": round(.46 * off + .06 * s, 4)}, "wheel_f" + k, (0, e * y, zc), "axle", (1, e)),
                     Put("tandem_case", {"r": round(.20 * s, 4), "long": round(p["half"], 4), "wide": round(-.20 * s + .05 * s + (y - v.tyre_w / 2) - p["case"] + .16 * s, 4), "track": round(y + disc - p["case"] + .20 * s, 4)}, "pair_" + k, (xp, e * (p["case"] - .20 * s), zc), "axle", (1, e))]
            w = rig.nodes["wheel_f" + k]
            w.on, w.name = "lean_" + k, f"Front wheel, {t}"
            for i, name in (("wheel_2" + k, f"Rear wheel in front, {t}"), ("wheel_r" + k, f"Rear wheel behind, {t}")):
                rig.nodes[i].on, rig.nodes[i].name = "pair_" + k, name
            arm = .46 * off + .06 * s
            rig.rams.append(Ram(f"steer_{t}", f"Steering cylinder, {t}", ("axle", (-.335 * s, e * .14 * s, zc + .155 * s)), ("wheel_f" + k, (-.335 * s, e * (y - arm), zc + .155 * s)), .026 * s, (0, 0, 1)))
            rig.rams.append(Ram(f"bend_{t}", f"Bending cylinder, {t}", ("body", (v.waist + .56 * s, e * .40 * s, p["zj"])), ("rear_half", (v.waist - .36 * s, e * .44 * s, p["zj"])), .040 * s, (0, 0, 1)))
        rig.rams.append(Ram("lean", "Leaning cylinder", ("axle", (-.170 * s, -.16 * s, zc - .125 * s)), ("lean_l", (-.176 * s, yl, zc - drop)), .028 * s, (1, 0, 0)))
        rig.nodes = {**nodes, **rig.nodes}
        rig.puts, rig.moves = puts, [*rig.moves, LEAN, ROCK, BEND, PAIRS]
        for k, yy in enumerate((.225, .260)):
            rig.lines.append(hose(f"hose_rear_{k + 1}", "Hose to the front", "rear_half", ("rear_half", (v.waist - .185 * s, yy * s, p["zj"] + .075 * s)), (1, 0, 0), ("body", (v.waist + .33 * s, (yy + .01) * s, p["zj"] + .10 * s)), (-1, 0, 0), .012 * s, 1.08))
            rig.lines.append(hose(f"hose_axle_{k + 1}", "Hose to the front axle", "body", ("body", ((-.19 + .06 * k) * s, .212 * s, zp + .27 * s)), (0, 1, 0), ("axle", (-.093 * s, (.28 + .05 * k) * s, zc + .5 * (zp - zc))), (-.4, 0, 1), .010 * s, 1.06))
        return rig
    return more


def run(i, label, wheel, half, weight):
    return Run(i, label, None, weight=weight, asks=(*ASKS, "steer"), wheels=rows, steers=("front",), angle={"front": 35.0}, shapes={"wheel": wheel, "axle": "axle"}, moves=(LEAN, ROCK, BEND, PAIRS), more=on_joints(half))


def tear(v, base):
    """The bulldozer's ripper, smaller and with more teeth, on the grader's rear half."""
    n = dict(v.n)
    s = n["big"]
    return ripper(SimpleNamespace(n=(("big", .74 * s), ("shanks", 7 if v.lifts > 20 else 5)), rear=v.rear + .02 * s, tyre_r=.60 * s, width=v.width, under=v.under), "rear_half")


GRADER = C.Look(front=((.07, -.03), (.0, .12), (.0, .46), (.07, .93)), back=((.94, .93), (1.0, .50), (1.0, -.03)), round_=(.05, .5, .9, .09, .09, .9, .05), panes=((1, 2), (2, 3)), left=(("door", .05, .66, .03), ("pane", .71, .955, .26)), right=(("pane", .05, .50, .08), ("pane", .54, .955, .26)),
                rear=.30, posts=.050, over=(.08, .05, .05), mirrors=.20, seat=.56, lamps=2)
SQUARE = C.Look(front=((.02, -.03), (.0, .06), (.0, .44), (.03, .93)), back=((.98, .93), (1.0, .44), (1.0, -.03)), round_=(.03, .3, .3, .04, .04, .3, .03), panes=((1, 2), (2, 3)), left=(("door", .035, .60, .02), ("pane", .665, .955, .40)), right=(("pane", .035, .50, .34), ("pane", .54, .955, .40)),
                rear=.40, posts=.070, frame="body", over=(.07, .05, .05), high=.075, pad=False, mirrors=.16, lamps=1)
W = ("sizes", "r", "long")
MODULES = (
    Body("grader_front", "Today's", front(NOW), weight=5, asks=ASKS), Body("grader_front_old", "Of the eighties", front(OLD), weight=1, asks=ASKS),
    Shape("grader_axle", "Front axle", axle, asks=ASKS), Shape("lean_knuckle", "Front wheel's knuckle", knuckle, asks=("r", "long", "drop")), Shape("king_hub", "Front wheel's hub", king, asks=("r", "long", "wide")), Shape("lean_bar", "Bar between the front wheels", bar, asks=("r", "long")),
    Shape("grader_rear", "Rear half", rear(NOW), asks=ASKS), Shape("grader_rear_old", "Rear half", rear(OLD), asks=ASKS), Shape("tandem_case", "Case between two rear wheels", tandem, asks=("r", "long", "wide", "track")),
    run("grader_wheels", "Six, the last four in pairs", "block_wheel", "grader_rear", 5), run("grader_wheels_old", "Six, painted rims", "old_wheel", "grader_rear_old", 1),
    C._place("grader_cab", "Cab, narrow, glass low down", GRADER, 5), C._place("grader_cab_old", "Cab of the eighties", SQUARE, 1),
    Extra("grader_ripper", "Ripper behind", None, weight=2, asks=ASKS, rig=tear, moves=RIP))
del grip, W
