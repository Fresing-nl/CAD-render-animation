"""The masts of the forklifts and warehouse trucks (task 0891c), drawn with 0891b's ``machine_kit``: rails of rolled channel one in the other, their ties,
rollers, chain wheels and brackets, the carriage and the side shift. Heights and what goes how far: ``masts.py`` (0891a), the same rules.

One ``stand(v, base, o)`` makes them all; ``o`` = a ``Way``: where it turns (a truck's front axle, or not at all), whether it slides out, whether the
lifting cylinders stand behind the rails or one stands in the middle. Every arm that uses it has an id of its own.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..machine_frame import Arm, Field, Number, Option, Shape
from ..machine_arm import Line, Move, Node, Put, Ram, Rig, hose, over
from . import _lift as L
from ._kit import back_of
from ._lift import FLAT, FRONT, SIDE, TOP, K, arc, bolt, both, cast, circle, drawn, ext, few, join, less, pin, plate_, rbox, rect, revolve, rounded, slab, soft, tube, turned
from .masts import CARRIAGE, lifts as lifts_of, lowered

GAP = .012                                                     # each section stands this much in front of the one round it: their ties pass each other


@dataclass(frozen=True)
class Way:
    """Numbers of one truck's mast. ``deep``, ``wall`` = a rail's section; ``wide`` = over all; ``plate`` = the carriage's width."""
    n: int
    free: str
    lift: float
    s: float                                                   # 1 = a truck of 3.5 t
    deep: float
    wall: float
    wide: float
    plate: float
    foot: float = .07
    tilt: tuple = ()                                           # (x, z) it turns about, () = it stands upright
    cylinders: tuple = ()                                      # the tilting ones: (x, y, z of the foot, z on the mast, radius)
    reach: bool = False                                        # it stands on a carriage that slides out
    middle: bool = False                                       # one lifting cylinder in the middle (an older or a small one)
    side: bool = True
    nod: bool = False                                          # the forks tilt on the carriage, not the mast
    ears: float = 0.0                                          # half the width of the ears it turns on, 0 = as wide as the mast


def height(o: Way) -> float:
    return lowered(o.n, "full" if o.n > 2 else o.free, o.lift, o.s)


def stand(v, base, o: Way) -> Rig:
    free, lift, s, L_ = "full" if o.n > 2 else o.free, o.lift, o.s, height(o) - o.foot
    f = 0.0 if free == "small" else height(o) - CARRIAGE * s
    each = lift / 2 if free == "small" else (lift - f) / (o.n - 1)
    x0 = v.face - back_of(v) - .040 * s - .018 - o.deep         # the outer rails' back
    nodes, puts, rams, lines, marks = [], [], [], [], []

    def up(p):
        a = p["lift"]
        return (a / 2, a / 2) if free == "small" else (max(a - f, 0.0) / (o.n - 1), min(a, f))
    on = base
    if o.reach:
        nodes.append(Node("reach", "Mast carriage", base, (x0, 0.0, .2), "slide", lambda p, at: p["reach"], (1.0, 0.0, 0.0)))
        on = "reach"
    tx, tz = o.tilt or (x0, o.foot)
    nodes.append(Node("mast", "Mast", on, (tx, 0.0, tz), "y", (lambda p, at: p["tilt"]) if o.tilt else (lambda p, at: 0.0)))
    inner = o.wide - 2 * (o.n - 1) * (o.wall + .006) - 2 * o.wall
    for k in range(o.n):
        w, x, z0 = o.wide - 2 * k * (o.wall + .006), x0 + GAP * k, o.foot + .004 * k
        name = "mast" if k == 0 else f"mast_{k + 1}"
        if k:
            nodes.append(Node(name, f"Mast, section {k + 1}", "mast" if k == 1 else f"mast_{k}", (x, 0.0, z0), "slide", lambda p, at: up(p)[0]))
        puts.append(Put("lm_rails", {"high": round(L_ - .016 * k, 4), "wide": round(w, 4), "long": round(o.deep - GAP * k, 4), "thick": round(o.wall, 4), "part": k, "count": o.n, "r": round(s, 3), "bend": 2.0 if o.reach else 1.0 if o.middle else 0.0}, name, (x, 0.0, z0), "arm"))
        marks.append((name, (x, 0.0, z0 + L_ - .016 * k)))
    last = "mast" if o.n == 1 else f"mast_{o.n}"
    nodes.append(Node("carriage", "Fork carriage", last, (v.face, 0.0, o.foot), "slide", lambda p, at: up(p)[1] if o.n > 1 else p["lift"]))
    head = "carriage"
    if o.nod:
        nodes.append(Node("nod", "Forks tilted", head, (v.face - back_of(v) - .02, 0.0, .05 + .06 * s), "y", lambda p, at: p["tilt"]))
        head = "nod"
    if o.side:
        nodes.append(Node("side", "Side shift", head, (v.face, 0.0, o.foot + .2), "slide", lambda p, at: p["side"], (0.0, 1.0, 0.0)))
        head = "side"
    b, look = v.face - back_of(v), {"high": round(.46 * s, 3), "thick": round(.040 * s, 3), "r": round(s, 3)}
    # The upper fork bar swings back about the low pin by up to 27 mm.
    # Set the front edge back on a tilting carriage, preserving roller centres.
    setback = .017 if o.reach else 0.
    puts += [Put("lm_carriage", {**look, "drop": setback, "wide": round(min(o.plate, inner * 1.25), 3), "long": round(o.deep * .72 + .018, 3), "bend": round(inner, 3)}, "carriage", (b, 0.0, .05), "arm"),
             Put("lm_plate", {**look, "wide": round(o.plate, 3), "bend": round(inner, 3), "drop": 1.0 if o.side and not o.reach else 0.0}, head, (b, 0.0, .05), "arm")]
    # ---- cylinders
    r = .026 * s + .004
    if o.n > 1:
        if o.middle:
            rams.append(Ram("lift", "Lifting cylinder", ("mast", (x0 + o.deep * .45, 0.0, o.foot + .05)), ("mast_2", (x0 + o.deep * .45, 0.0, o.foot + L_ - .10 * s)), r * 1.25))
        else:
            xc, y = x0 - r - .024, o.wide / 2 - o.wall * .55
            for q, t in ((1, "left"), (-1, "right")):
                rams.append(Ram(f"lift_{t}", f"Lifting cylinder, {t}", ("mast", (xc, q * y, o.foot + .05)), ("mast_2", (xc, q * y, o.foot + L_ - .06)), r))
                puts.append(Put("lm_bracket", {"long": round(x0 - xc, 3), "r": round(r, 4), "part": 0, "bend": round(o.wall * .95 + .006, 4), "thick": round(o.wall, 4)}, "mast_2", (xc, q * y, o.foot + L_ - .06), "arm", (1, q)))
                puts.append(Put("lm_bracket", {"long": round(x0 - xc + .02, 3), "r": round(r, 4), "part": 1, "bend": 0.0, "thick": 0.0}, "mast", (xc, q * y, o.foot + .05), "arm"))
                puts.append(Put("lm_bracket", {"long": round(x0 - xc + .012, 3), "r": round(r, 4), "part": 2, "bend": 0.0, "thick": 0.0}, "mast", (xc, q * y, o.foot + (L_ - each) * .5 + .1 if o.n > 1 else 1.0), "arm"))
    if o.cylinders:
        fx, y, fz, mz, cr = o.cylinders
        for q, t in ((1, "left"), (-1, "right")):
            rams.append(Ram(f"tilt_{t}", f"Tilting cylinder, {t}", (base, (fx, q * y, fz)), ("mast", (x0 - .030 - cr, q * y, mz)), cr))
        puts.append(Put("lm_pivot", {"long": round(x0 - tx, 3), "wide": round(o.wide, 3), "r": round(.060 * s + .012, 3), "thick": round(.012 * s + .006, 3), "bend": round(o.ears or o.wide / 2 - o.wall * .5, 3), "sizes": (round(y, 4), round(mz - tz, 4), round(x0 - .030 - cr - tx, 4), round(cr, 4), round(v.tyre_r, 3))}, "mast", (tx, 0.0, tz), "arm"))
        puts.append(Put("lm_foot", {"wide": round(y, 4), "r": round(cr, 4), "long": round(max(v.nose - fx, .03), 3)}, base, (fx, 0.0, fz), "arm"))
        puts.append(Put("lm_anchor", {"long": round(.022 - .018 * s - .004, 4), "r": round(s, 3), "part": 2, "bend": 0.0}, "mast", (x0 - .022, y - .05, o.foot + .30 * s), "arm"))
        lines.append(hose("tilt_hose", "Hose to the mast", base, (base, (fx + .06, y - .05, fz - .10)), (1, 0, -.3), ("mast", (x0 - .022, y - .05, o.foot + .30 * s)), (-1, 0, -.4), .010, 1.14))
    # ---- chains and hoses
    rc = min(o.deep * .27, .085)
    xw = x0 + o.deep * .60

    names = ["mast", *(f"mast_{k + 1}" for k in range(1, o.n)), "carriage"]
    bar = b - setback - .040 * s - .002 - .018 * s - .004 - max(0, (s - 1) * .02)         # the back of the carriage's upper bar

    def low(at):                                               # a chain's fixed end: on a lug at the section's foot, under the ones inside it
        return o.foot + .004 * names.index(at) + .046

    def held(at, x, y, z, steel, kind="chain"):
        """What a chain or a hose ends on at (x, y, z): a lug that reaches to the steel at x = ``steel``."""
        puts.append(Put("lm_anchor", {"long": round(steel - x, 4), "r": round(s, 3), "part": 0 if kind == "chain" else 1, "bend": 1.0 if at != "carriage" else 0.0}, at, (x, y, z), "arm"))

    def reeve(name, a, w, c, y, zb, kind, more, wide=0.0, r=rc, end=(xw + rc)):
        zw, za = o.foot + L_ - .09 * s - .02 - .016, low(a)
        if wide:
            puts.append(Put("lm_wheel", {"r": round(r, 4), "wide": round(wide, 4), "part": 0}, w, (xw, y, zw), "arm"))
        held(a, xw - r, y, za, x0 + GAP * names.index(a) + (.006 if a != "mast" else -.004), kind)
        if c != "carriage":
            held(c, end, y, zb, x0 + GAP * names.index(c) + .006, kind)
        lines.append(Line(name, "Chain" if kind == "chain" else "Hose", a, lambda at, p: over(tuple(at(a, (xw - r, y, za), a)), [(tuple(at(w, (xw, y, zw), a)[[0, 2]]), r, 1)], tuple(at(c, (end, y, zb), a)), 13), kind, more))
    link = {"wide": round(.024 * s + .004, 4), "thick": round(.011 * s + .001, 4)}
    ys = max(inner / 2 - max(.046 * s, .058), .06)
    if o.n == 1:
        pass
    elif free == "small":
        for q, t in ((1, "l"), (-1, "r")):
            reeve(f"chain_{t}", "mast", "mast_2", "carriage", q * ys, .05 + .44 * s, "chain", link, .030 * s)
        yh = min(ys * .45, .13 * s)
        puts.append(Put("lm_wheel", {"r": round(rc, 4), "wide": .056, "part": 1}, "mast_2", (xw, yh, o.foot + L_ - .09 * s - .036), "arm"))
        for q in (1, -1):
            reeve(f"mast_hose_{'l' if q > 0 else 'r'}", "mast", "mast_2", "carriage", yh + q * .0125, .05 + .38 * s, "hose", {"r": .009})
            held("carriage", xw + rc, yh + q * .0125, .05 + .38 * s, bar, "hose")
    else:
        for k in range(o.n - 2):
            for q, t in ((1, "l"), (-1, "r")):
                reeve(f"chain_{k + 1}{t}", names[k], names[k + 1], names[k + 2], q * (ys - k * .045 * s), low(names[k + 2]), "chain", link, .030 * s)
        zt = o.foot + L_ * .40
        nodes.append(Node("free", "Free lift", last, (xw, 0.0, zt), "slide", lambda p, at: up(p)[1] / 2))
        rams.append(Ram("free_lift", "Free lift cylinder", (last, (xw, 0.0, o.foot + .04)), ("free", (xw, 0.0, o.foot + f / 2 + .42 * s)), .034 * s))
        zw = o.foot + f / 2 + .42 * s + rc + .012
        c = s * min(1.0, max(.35, (ys - (o.n - 3) * .045 * s - .022 * s) / (.108 * s)))
        puts.append(Put("lm_wheel", {"r": round(rc, 4), "wide": round(.20 * c, 4), "part": 2}, "free", (xw, 0.0, zw), "arm"))
        zl = o.foot + .004 * (o.n - 1) + .10
        for y_, kind, more, nm in ((.055 * c, "chain", link, "free_chain_l"), (-.055 * c, "chain", link, "free_chain_r"), (.086 * c, "hose", {"r": .008}, "free_hose")):
            held(last, xw - rc, y_, zl, x0 + GAP * (o.n - 1) + .006, kind)
            held("carriage", xw + rc, y_, .05 + .38 * s, bar, kind)
            lines.append(Line(nm, "Chain" if kind == "chain" else "Hose", last, lambda at, p, y_=y_: over((xw - rc, y_, zl), [(tuple(at("free", (xw, y_, zw), last)[[0, 2]]), rc, 1)], tuple(at("carriage", (xw + rc, y_, .05 + .38 * s), last)), 13), kind, more))
    return Rig([], nodes, puts, rams, lines, (head, (v.face, 0.0, 0.0)), marks)


# --------------------------------------------------------------------------------------------- shapes
@drawn("arm")
def rails(m, v):
    """One section. x = 0 its back, z = 0 its foot; ``part`` = 0 the outer one; ``bend`` = 1: one cylinder in the middle, its ties leave it free."""
    d, w, t, h, s, k = v.long, v.wide, v.thick, v.high, v.r, v.part
    f, web = t * .25, t * .27
    o = [(0, 0), (d, 0), (d, -t), (d - f, -t), (d - f * 1.25, -web), (f * 1.25, -web), (f, -t), (0, -t)] if m.near else [(0, 0), (d, 0), (d, -t), (0, -t)]
    m.two(slab("MAST RAIL", "blackpaint", np.array(o) + [0, w / 2], TOP, 0, h, .003))
    if m.close:                                                        # greased where the rollers run; a stop at the foot
        m.two(slab("RAIL GREASE", "greased", rect(f * 1.35, w / 2 - web - .0006, d - f * 1.35, w / 2 - web + .001, 0, 1), TOP, .03, h - .03, 0))
    wi = w - 2 * t + .02
    if k == 0:                                                         # its ties stand behind the rails
        y = w / 2 - .003
        h1 = h - .062                                                  # (the inner section's bracket stands over it)
        top = [(-y, h1 - .15 * s), (-y + t * 1.2, h1 - .15 * s), (-y + t * 1.2 + .05 * s, h1 - .085 * s), (y - t * 1.2 - .05 * s, h1 - .085 * s), (y - t * 1.2, h1 - .15 * s), (y, h1 - .15 * s), (y, h1), (-y, h1)]
        low = [(-y, .03), (y, .03), (y, .25 * s), (y - t * 1.2, .25 * s), (y - t * 1.2 - .06 * s, .17 * s), (-y + t * 1.2 + .06 * s, .17 * s), (-y + t * 1.2, .25 * s), (-y, .25 * s)]
        zm = h * .53
        mid = [(-y, zm - .07 * s), (-y + t * 1.3, zm - .07 * s), (-y + t * 1.3 + .05 * s, zm - .035 * s), (y - t * 1.3 - .05 * s, zm - .035 * s), (y - t * 1.3, zm - .07 * s), (y, zm - .07 * s), (y, zm + .07 * s), (y - t * 1.3, zm + .07 * s), (y - t * 1.3 - .05 * s, zm + .035 * s), (-y + t * 1.3 + .05 * s, zm + .035 * s), (-y + t * 1.3, zm + .07 * s), (-y, zm + .07 * s)]
        for q in (top, mid, low):
            m.add(slab("MAST TIE", "blackpaint", rounded(q, .02 * s, 3), FRONT, -.018 * s - .004, .001, .003) if m.near else rbox("MAST TIE", "blackpaint", (.02, w, np.ptp([a[1] for a in q])), (-.01, 0, np.mean([a[1] for a in q])), 0, 0))
        for z in (h1 - .045 * s, .09 * s):
            m.add(few([bolt((-.018 * s - .004, q * (y - t * .5), z), (-1, 0, 0), .009 * s + .002) for q in (1, -1)]))
    else:                                                              # a thin plate between the rails, top and bottom
        x = .0
        for z0, z1 in ((h - .075 * s, h - .004), (.05, .05 + .10 * s)):
            q = rounded([(-wi / 2, z0), (wi / 2, z0), (wi / 2, z1), (-wi / 2, z1)], .012, 3)
            m.add(slab("MAST TIE", "blackpaint", q, FRONT, x, x + .009, .002) if m.near else rbox("MAST TIE", "blackpaint", (.009, wi, z1 - z0), (x + .005, 0, (z0 + z1) / 2), 0, 0))
        m.two(slab("MAST GUSSET", "blackpaint", rounded([(.0, h - .16 * s), (.012, h - .16 * s), (d * .6, h - .012), (.0, h - .012)], .006, 3), SIDE, w / 2 - t - .008, w / 2 - t + .001, .001)) if m.near else None
    if m.near and v.bend == 2:
        # Side thrust at the head, running against the following web. The lower
        # load roller runs between the flanges of the preceding, deeper channel.
        if k < v.count - 1:
            radius = (t + .006 - web - .002) / 2
            y, z = w/2 - web - radius - .001, h - .11*s
            m.two(tube("SIDE GUIDE", "greased", [(d*.5-.011, y, z), (d*.5+.011, y, z)], radius, v.pick(32, 14, 6)),
                  pin((d*.25, y, z), (d*.75, y, z), .008),
                  [rbox("GUIDE EAR", "blackpaint", (.006, .033, .023), (xx, y+.01, z), .002, 1) for xx in (d*.30, d*.70)])
        if k:
            x, z = (d - GAP)/2, .073*s
            radius = (d + GAP)/2 - 1.25*f - .001
            m.two(tube("MAST ROLLER", "greased", [(x, w/2+.009, z), (x, w/2+.031, z)], radius, v.pick(36, 16, 6)),
                  pin((x, w/2-web, z), (x, w/2+.036, z), .010))
    elif m.near:
        rr = min(d * .33, .062 * s)
        if k < v.count - 1:
            m.two(turned("MAST ROLLER", "greased", [(0, -t * .20), (rr * .92, -t * .20), (rr, -t * .12), (rr, t * .12), (rr * .92, t * .20), (0, t * .20)], 30 if m.close else 14).moved(t=(d * .5, w / 2 - web - t * .22, h - .075 * s)))
        if k:
            m.two(turned("MAST ROLLER", "greased", [(0, -.007), (rr * .8, -.007), (rr * .8, .007), (0, .007)], 24 if m.close else 12).moved(t=(d * .5, w / 2 + .002, .075 * s)))
    for q in (1, -1):
        m.box(0, d, t / 2, 0, h, q * (w - t) / 2)


@drawn("arm")
def carriage(m, v):
    """What runs in the rails: two cheeks with their rollers, two bars across, the chains' anchors. x = 0 the front of what hangs on it."""
    s, z, inner, t = v.r, v.high, v.bend, v.thick
    x1, x0 = -t - .002 - v.drop, -t - .018 - v.long
    y = inner / 2 - .020
    web = [(x0 + .03, z * .16), (x1, z * .05), (x1, z * 1.02), (x1 - .02, z * 1.22), (x0 + .07 * s, z * 1.22), (x0 + .03, z * 1.02)]
    if m.near:
        m.two(slab("CARRIAGE CHEEK", "blackpaint", rounded(web, [.02, .01, .02, .02, .04, .05], 6), SIDE, y - .020, y, .003, holes=[rounded([(x0 + .075 * s, z * .40), (x1 - .035 * s, z * .40), (x1 - .035 * s, z * .82), (x0 + .075 * s, z * .82)], .025 * s, 5)]))
    else:
        m.two(rbox("CARRIAGE CHEEK", "blackpaint", (x1 - x0 - .03, .02, z), ((x0 + x1) / 2, y - .01, z * .6), 0, 0))
    for zz, h in ((z * .20, .10 * s), (z * .86, .10 * s)):
        more = max(0, (s - 1) * .02)                                    # a big truck's are thicker, to the rear: the chains hang on them
        m.add(rbox("CARRIAGE BAR", "blackpaint", (.016 * s + .004 + more, min(v.wide, inner - .05), h), (x1 - .010 * s - .004 - more / 2, 0, zz), .004, 1 if m.near else 0))
    if m.near:
        rr = min(v.long * .42, .058 * s)
        for zz in (z * .30, z * 1.02):
            m.two(turned("CARRIAGE ROLLER", "greased", [(0, -.013), (rr * .92, -.013), (rr, -.008), (rr, .008), (rr * .92, .013), (0, .013)], 30 if m.close else 14).moved(t=(x0 + .02 + rr, y + .008, zz)))
        ya, xa = max(inner / 2 - max(.046 * s, .058), .06), x0 + .018 + .32 * (v.long - .018) / .72 + min(.27 * (v.long - .018) / .72, .085)
        m.two(rbox("CHAIN ANCHOR", "zinc", (.020 * s, .040 * s, .034 * s), (xa, ya, z * .955), .004, 1), few(tube("CHAIN ANCHOR", "zinc", [(xa, ya, z * .74), (xa, ya, z * .95)], .0075 * s, 10)),
              slab("CHAIN ANCHOR PLATE", "blackpaint", rect(min(x0 + v.long * .5, xa - .02 * s), ya - .032 * s, x1, inner / 2 - .034, .005, 2), TOP, z * .80, z * .84, .003))
    m.box(x0, x1, inner / 2 - .02, 0, z)


@drawn("arm")
def shift(m, v):
    """The two bars the forks hang on, notched, and – ``drop`` = 1 – the cylinder that shifts them sideways. x = 0 their front."""
    s, z, w, t = v.r, v.high, v.wide, v.thick
    lo, hi = (.045 * s, .045 * s + .10 * s), (z - .045 * s - .055 * s, z + .006 * s)
    if m.light:
        for a, b in (lo, hi):
            m.add(rbox("FORK BAR", "blackpaint", (t * .7, w, b - a), (-t * .35, 0, (a + b) / 2), 0, 0))
        m.box(-t, 0, w / 2, 0, z)
        return
    n = int(w / 2 / (.076 * max(s, .8)))
    notch = [q for y in np.arange(-n, n + 1) * .076 * max(s, .8) if abs(y) < w / 2 - .03 for q in ((y - .007 * s, hi[1]), (y - .007 * s, hi[1] - .014 * s), (y + .007 * s, hi[1] - .014 * s), (y + .007 * s, hi[1]))] if m.close else []
    m.add(slab("FORK BAR", "blackpaint", np.array([(-w / 2, hi[0]), (w / 2, hi[0]), (w / 2, hi[1]), *notch[::-1], (-w / 2, hi[1])]), FRONT, -t * .72, 0, .003))
    m.add(slab("FORK BAR", "blackpaint", rect(-w / 2, lo[0], w / 2, lo[1], .004, 2), FRONT, -t * .72, 0, .003))
    yc = min(w / 2 - .055 * s, v.bend / 2 + .04 * s)
    m.two(slab("FORK BAR STRUT", "blackpaint", rounded([(yc - .035 * s, lo[1] - .02), (yc + .035 * s, lo[1] - .02), (yc + .025 * s, hi[0] + .02), (yc - .025 * s, hi[0] + .02)], .008, 3), FRONT, -t * .85, -t * .20, .003),
          plate_("FORK BAR END", "blackpaint", [(-t, lo[0] - .004), (.012 * s, lo[0] - .004), (.012 * s, lo[1] + .02 * s), (-t * .3, lo[1] + .06 * s), (-t * .3, hi[0] - .05 * s), (.012 * s, hi[0] - .01 * s), (.012 * s, hi[1] + .002), (-t, hi[1] + .002)], SIDE, w / 2 - .003, w / 2 + .014 * s, .003, round_=.012 * s),
          [q for zz in (sum(lo) / 2, sum(hi) / 2 - .01) for q in bolt((-t * .38, w / 2 + .014 * s, zz), (0, 1, 0), .010 * s + .002)])
    if v.drop:
        zz, x, ye = z * .60, max(-t * .95, -t + .013 * s), max(v.bend * .39, v.bend / 2 - .055)       # its rod's end: on the carriage's cheek
        yr = min(v.bend * .35, v.bend / 2 - .108 - .025 * s)           # its foot: clear of the other cheek, shifted and tilted back
        m.add(tube("SHIFT RAM", "blackpaint", [(x, -yr - .01, zz), (x, v.bend * .10, zz)], .024 * s, 20 if m.close else 10), tube("SHIFT RAM ROD", "chrome", [(x, v.bend * .09, zz), (x, ye + .01, zz)], .012 * s, 12), revolve("SHIFT RAM GLAND", "blackpaint", [(.013 * s, .010), (.025 * s, .010), (.028 * s, .004), (.028 * s, -.03), (.024 * s, -.036)], 18).moved(t=(x, v.bend * .10, zz)),
              rbox("SHIFT PLATE", "blackpaint", (.014, .05 * s, .09 * s), (max(x, -t + .008), ye, zz), .004, 1), rbox("SHIFT PLATE", "blackpaint", (.020, .05 * s, .09 * s), (x + .001, -yr, zz), .004, 1),
              *[rbox("SHIFT PLATE", "blackpaint", (.010, .044 * s, hi[0] + .012 - zz + .03 * s), (-t * .72 - .003, y, (hi[0] + .012 + zz - .03 * s) / 2), .002, 0) for y in (ye, -yr)])        # both hang on the upper bar


@drawn("arm")
def pivot(m, v):
    """What the mast turns on: an ear on each side round the front axle (0), and the ears its tilting cylinders pull at."""
    r, X, t, y = v.r, v.long, v.thick, v.bend
    yt, zt, xt, c, R = v.sizes
    o = np.concatenate([arc(0, 0, r, 80, 280, 18 if m.near else 6), [(X * .6, -r * 1.05), (X + .004, -r * 1.5), (X + .004, r * 1.9), (X * .6, r * 1.05)]])
    m.two(slab("MAST EAR", "blackpaint", o, SIDE, y - t, y + t, .004))
    if m.light:
        return
    m.two(turned("MAST EAR CAP", "blackpaint", [(0, t + .010), (r * .62, t + .010), (r * .72, t + .004), (r * .72, -t - .004), (0, -t - .004)], 28 if m.close else 14).moved(t=(0, y, 0)), few([bolt((r * .55 * np.cos(a), y + t + .010, r * .55 * np.sin(a)), (0, 1, 0), .008) for a in np.radians((45, 135, 225, 315))]))
    lug = np.concatenate([arc(xt, zt, c * 1.05, 90, 270, 12), [(X + .003, zt - c * 1.8), (X + .003, zt + c * 1.8)]])
    for q in (1, -1):
        m.two(slab("TILT LUG", "blackpaint", lug, SIDE, yt + q * c * 1.25 - .006, yt + q * c * 1.25 + .006, .002))
    m.two(pin((xt, yt - c * 1.5, zt), (xt, yt + c * 1.5, zt), c * .42), slab("TILT LUG", "blackpaint", rect(yt - c * 1.7, zt - c * 2, max(v.wide / 2 - .004, yt + c * 1.7), zt + c * 2, .008, 3), FRONT, X - .008, X + .004, .002))


@drawn("arm")
def foot(m, v):
    """The lugs on the chassis the tilting cylinders push from; ``long`` = to the machine's front."""
    r, y, d = v.r, v.wide, v.long
    if m.light:
        return
    lug = np.concatenate([arc(0, 0, r * 1.05, -90, 90, 12)[::1], [(-r * 1.2, r * 1.05), (-r * 1.6, -r * 2.4), (r * 1.0, -r * 2.4)]])
    for q in (1, -1):
        m.two(slab("TILT LUG", "chassis", lug, SIDE, y + q * r * 1.25 - .006, y + q * r * 1.25 + .006, .002))
    m.two(pin((0, y - r * 1.5, 0), (0, y + r * 1.5, 0), r * .42), rbox("TILT LUG", "chassis", (r * 3.4, r * 3.4, .014), (-r * .3, y, -r * 2.4), .003, 1))


@drawn("arm")
def bracket(m, v):
    """What holds a lifting cylinder: ``part`` 0 its rod to the section it pushes, 1 its foot on the outer mast, 2 a clamp half way up."""
    r, d = v.r, v.long
    if m.light:
        return
    if v.part == 0:
        y1, w = -v.bend, v.thick * .42                               # behind the outer rail inwards, then forward into the inner one
        o = [(-r * .95, r * .95), (-r * .95, -r * .95), (-r * .6, y1 - w), (d + GAP + .012, y1 - w), (d + GAP + .012, y1 + w), (d - .004, y1 + w), (d - .004, r * .95)]
        m.add(slab("LIFT BRACKET", "blackpaint", rounded(o, [r * .6, r * .5, .012, .002, .002, .006, r * .4], 5), TOP, r * .75, r * .75 + .022, .003), few([revolve("LIFT NUT", "zinc", [(0, .016), (.012, .016), (.015, .012), (.015, 0)], 6, "z", 20).moved(t=(0, 0, r * .75 + .022))]))
    elif v.part == 1:
        m.add(slab("LIFT FOOT", "blackpaint", rounded([(-r * 1.15, -r * 1.15), (d, -r * 1.3), (d, r * 1.3), (-r * 1.15, r * 1.15)], r * .5, 5), TOP, -r * 1.75, -r * 1.05, .003))
    else:
        m.add(slab("LIFT CLAMP", "blackpaint", rounded([(-r * 1.4, -r * 1.35), (d, -r * 1.35), (d, r * 1.35), (-r * 1.4, r * 1.35)], r * .6, 5), TOP, -.016, .016, .003, holes=[circle(0, 0, r * .99, 20)]), few([bolt((-r * 1.4, q * r * .95, 0), (-1, 0, 0), .006) for q in (1, -1)]))


@drawn("arm")
def wheel(m, v):
    """A wheel a chain (0), two hoses (1) or both (2) run over."""
    r, w = v.r, v.wide / 2 + .005
    n = 40 if m.close else 18 if m.near else 7
    if v.part == 1:
        m.add(turned("HOSE WHEEL", "plastic", [(.0, -w), (r + .012, -w), (r - .009, -w * .45), (r + .006, 0), (r - .009, w * .45), (r + .012, w), (0, w)], n))
    else:
        m.add(turned("CHAIN WHEEL", "castiron", [(.0, -w), (r + .010, -w), (r + .010, -w + .004), (r - .007, -w + .006), (r - .007, w - .006), (r + .010, w - .004), (r + .010, w), (0, w)], n))
    if m.near:
        m.add(pin((0, -w - .012, 0), (0, w + .012, 0), min(.013, r * .3)))
        z = r + .030
        for s in (1, -1):
            m.add(slab("CHAIN WHEEL LUG", "blackpaint", rounded([(-r * .55, -r * .5), (r * .55, -r * .5), (r * .6, r * .4), (r * .2, z), (-r * 2.02, z), (-r * 2.02, r * .95), (-r * 1.1, r * .3)], .008, 2), SIDE, s * (w + .006) - .004, s * (w + .006) + .004, .0015))


@drawn("arm")
def anchor(m, v):
    """What a chain (``part`` 0), a hose (1) or the hose from the chassis (2) ends on; 0 = its end, it comes from above. ``long`` = to the steel, forward or back; ``bend`` = 1: that steel
    is a tie at a section's foot, the lug turns up to it."""
    s, X = v.r, v.long
    if m.light:
        return
    if v.part == 2:                                                    # the hose to the mast: a block on a strap that stands on the lowest tie, x = ``long``
        m.add(rbox("HOSE BLOCK", "zinc", (.022, .032, .030), (.012, 0, 0), .003, 1), revolve("HOSE FITTING", "zinc", [(0, -.012), (.0125, -.012), (.0125, .003), (0, .003)], 6).moved(np.array(FRONT)),
              slab("HOSE STRAP", "blackpaint", rounded([(-.018, -.18 * s), (.018, -.18 * s), (.018, .020), (-.018, .020)], .006, 3), FRONT, X - .005, X + .001, .001))
        return
    w, q = (.013 * s + .004, 1 if X > 0 else -1)
    if v.part == 0:
        m.add(rbox("CHAIN ANCHOR", "zinc", (.014 * s + .004, .022 * s + .004, .012), (0, 0, .002), .002, 1), tube("CHAIN ANCHOR", "zinc", [(0, 0, -.030), (0, 0, 0)], .0055 * s + .001, 10))
        m.add(revolve("CHAIN ANCHOR NUT", "zinc", [(0, -.030), (.010 * s + .002, -.030), (.010 * s + .002, -.0215), (0, -.0215)], 6))
    else:
        w = .011
        m.add(revolve("HOSE FITTING", "zinc", [(0, -.024), (.0085, -.024), (.0085, -.012), (.0105, -.012), (.0105, .004), (0, .004)], 6))
    a, b = sorted((-q * w, X))
    m.add(slab("ANCHOR LUG", "blackpaint", [(a, -w), (b, -w), (b, w), (a, w)], TOP, -.020, -.008, .0015))
    if v.bend:
        m.add(rbox("ANCHOR LUG", "blackpaint", (.008, 2 * w, .036), (X - .001, 0, -.002), .001, 0))


# --------------------------------------------------------------------------------------------- the trucks' masts
def tall(v, n, free, s, room=None):
    """The lifting height that fits under the roof, when none is asked for."""
    room = room or min(v.top, 9 if v.door is None else v.door - .02)
    return float(np.floor((lifts_of(n, free, room, s) + 1e-6) / .05) * .05)


STAGES = Field("stages", "Sections", (Option("2", "Two", 5), Option("3", "Three", 4)))
FREE = Field("free", "Lifts without growing", (Option("small", "A little", 4), Option("full", "Full free lift", 2)))

SHAPES = tuple(Shape(i, t, fn, asks=a) for i, t, fn, a in (
    ("lm_rails", "Mast section", rails, ("high", "wide", "long", "thick", "part", "count", "r", "bend")), ("lm_carriage", "Fork carriage", carriage, ("high", "wide", "long", "thick", "r", "bend", "drop")), ("lm_plate", "Fork bars", shift, ("high", "wide", "thick", "r", "bend", "drop")),
    ("lm_pivot", "Mast's ears", pivot, ("long", "wide", "r", "thick", "bend", "sizes")), ("lm_foot", "Cylinder ears", foot, ("wide", "r", "long")), ("lm_bracket", "Cylinder bracket", bracket, ("long", "r", "part", "bend", "thick")), ("lm_wheel", "Chain wheel", wheel, ("r", "wide", "part")), ("lm_anchor", "Chain anchor", anchor, ("long", "r", "part", "bend"))))
MODULES = SHAPES
