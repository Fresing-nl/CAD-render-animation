"""Along the large van's sides (task 0903c): the strips, the wheel arches' edges, the cover over the sliding door's rail."""
from __future__ import annotations

import numpy as np

from ..kit import rect, revolve
from ..parts import dress, lamp_over, tagged
from ..slots import Part
from ..van_kit import grown, less, rounded
from ._large import FITS, LV, On


def side(v, slot, pair=True):
    """The whole side as long as this van; its wheels' openings are out of it."""
    t = v.rear + .073
    d = On(v, slot, wb=v.wheelbase, over=round(-t - v.wheelbase, 4), end=None, pair=pair)
    return d, t


def markers(d, v, t, lift):
    for k, x in enumerate([-.75, -2.55] + ([-3.37] if v.wheelbase > 4 else []) + [t + .42]):
        P, N = d.at(x, .560, "side")
        p = tagged(dress(d.s.S, "SIDE MARKER", "reflex_amber", P + N * (lift + .012), N, (.075, .032, .012), .003), f"side_{k + 1}.L", "face")
        d.out.append(p), d.lamps.append(lamp_over(f"side_{k + 1}.L", "side_marker", [p], (0, 1, 0)))


def strips(mat, lift, moulding=False):
    def make(v):
        d, t = side(v, "strips")
        for nm, o in LV.guards(v.wheelbase, t):
            d.s.cut(nm, d.left(d.s.by("side", o)), mat, **(dict(gap=.002, r=.005, lift=lift) if lift else dict(gap=-.007, r=.001, lift=.0012)), depth=.018)          # (flush: over the joint, so that none is seen)
        if moulding:
            for nm, o in LV.guards(v.wheelbase, t):
                a, b = narrow(o)
                if b - a > .06:
                    ends = np.linspace(a, b, max(2, int((b - a) / .12)))
                    P, N = d.s.line([(x, .560) for x in ends], "side")
                    from ..kit import bar
                    d.out.append(bar(nm, "black", P, [(-.004, -.030), (.008, -.029), (.014, -.018), (.015, 0), (.014, .018), (.008, .029), (-.004, .030)], N, angle=34))
        markers(d, v, t, .015 if moulding else lift)
        return d.done()
    return make


def narrow(o):
    """From where to where a strip 60 mm high fits into an outline."""
    P = np.asarray(o, float)
    Q = np.roll(P, -1, 0)
    x = [[a[0] + (z - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in zip(P, Q) if min(a[1], b[1]) <= z < max(a[1], b[1])] for z in (.532, .560, .588)]
    return max(min(q) for q in x) + .006, min(max(q) for q in x) - .006


def edge(mat, wide, out, bolts=False):
    """An edge laid on the lip round a wheel; the same at the rear wheel."""
    def make(v):
        d = On(v, "arches", end=-1.2, pair=True)
        d.s.gone(d.left(d.s.by("side", LV.opening(0), .5)), False)
        o = less(grown(LV.opening(0), .017), [(-2, -1), (2, -1), (2, .318), (-2, .318)], r=.001)
        i = int(np.argmin(np.where(o[:, 0] > 0, o[:, 1] - o[:, 0] * .01, 9)))
        o = np.roll(o, -i, 0)
        if o[1, 1] < .33:
            o = np.roll(o, -1, 0)
        o = o[o[:, 1] > .3185]
        from ..van_kit import through
        from ..kit import bar
        o = o if o[0, 0] > 0 else o[::-1]
        o = np.concatenate([[[o[0, 0], .322]], o, [[o[-1, 0], .322]]])
        o = o[np.concatenate([[True], np.linalg.norm(np.diff(o, axis=0), axis=1) > .004])]
        o = through(o, .016 if d.close else .035 if d.near else .12)
        P, N = d.s.line(o, "side")
        N = N * [.25, 1, .25]
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        w = wide / 2
        sec = [(-.008, -w), (out * .75, -w), (out, -w + .006), (out * .92, 0), (out * .55, w - .008), (.003, w), (-.008, w)]
        p = bar("ARCH TRIM", mat, P, sec, N, angle=34)
        d.out.append(p)
        if bolts and d.near:
            for q in np.linspace(.06, .94, 9) * (len(P) - 1):
                k = int(q)
                n = N[k] / np.linalg.norm(N[k])
                u = np.cross([0, 0, 1.0], n)
                u /= np.linalg.norm(u)
                d.out.append(revolve("ARCH BOLT", "stainless", [(0, .005), (.005, .0045), (.0085, .001), (.0085, -.004)], 14, "x").moved(np.stack([n, u, np.cross(n, u)], 1), P[k] + n * out * .90))
        return d.done()
    return make


def rail(mat, lift):
    """A cover over the rail: only a joint is seen; it moves up a little when the door runs."""
    def make(v):
        d, t = side(v, "railcover")
        o = rounded([(-3.056, 1.290), (-3.056, 1.348), (t + .34, 1.368), (t + .34, 1.310)], .006, 2)
        d.s.cut("DOOR RAIL", d.left(d.s.by("side", o)), mat, gap=.003, r=.006, depth=.020, lift=lift)
        return d.done()
    return make


SIDE = dict(fits=FITS, asks=("wheelbase", "rear"))
MODULES = (
    Part("strips_none", "None, smooth", strips("body", 0.0), slot="strips", **SIDE, weight=2),
    Part("strips_narrow", "Narrow", strips("body", 0.0, True), slot="strips", **SIDE, weight=4),
    Part("strips_painted", "Wide, painted", strips("body", .006), slot="strips", **SIDE, weight=3),
    Part("arches_black", "Black", edge("black", .054, .014), slot="arches", fits=FITS, beside=lambda v: .03, weight=2),
    Part("arches_wide", "Wide and black, bolted on", edge("black", .058, .040, True), slot="arches", fits=FITS, beside=lambda v: .05, weight=1),
    Part("arches_painted", "Painted", edge("body", .054, .014), slot="arches", fits=FITS, beside=lambda v: .03, weight=1),
    Part("rail_painted", "Painted cover", rail("body", .006), slot="railcover", **SIDE, weight=3),
    Part("rail_black", "Black cover", rail("black", .008), slot="railcover", **SIDE, weight=2),
)
del rect
