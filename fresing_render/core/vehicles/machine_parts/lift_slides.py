"""How the sections of a boom slide in each other (task 0891d, round 2), for boom lifts, spiders and trailer lifts: the wear pads in a section's mouth, the shoes at the heel of the one that
slides in it, the bright lanes they rub, the stops, the cylinder inside that pushes the first slide, and the open end behind where one sees it.

Every pad is worked out from the BORE: it sits on the inside of the outer section with its shim and ends ``CLEAR`` before the inner one. ``pads`` gives the numbers, ``mouth`` draws them."""
from __future__ import annotations

import math

import numpy as np

from ._lift import BOTH, FRONT, bolt, cross, few, prism, rbox, rounded, slab, solid
from ._tele import collar, light_tube, shape

CLEAR = .001                             # metres a pad runs clear of the section that slides over it: service books shim them to less than a millimetre
LONG, DEEP = .050, .004                  # a pad along the boom, and how far behind the mouth's edge it ends


def wall(h) -> float:
    """How thick a section's plates are."""
    return round(max(.006, h * .035), 4)


def flats(h, w, form="box", r=None) -> tuple:
    """The flat stretches of a section's outside, seen in (y, z) about its middle: (half the top's, half the bottom's, a side's from, a side's to)."""
    r = min(h, w) * .15 if r is None else r
    if form == "eight":
        c = min(h, w) * .24
        return w / 2 - r, w / 2 - .8 * c - .35 * r, -h / 2 + c + .35 * r, h / 2 - r
    return w / 2 - r, w / 2 - r, -h / 2 + r, h / 2 - r


def lane(h, w, form="box", r=None) -> tuple:
    """The lane a side pad rubs, low on a section's flank: (z of its middle, how wide)."""
    _t, _b, z0, z1 = flats(h, w, form, r)
    b = min(.065, .22 * h, (z1 - z0) * .45)
    return round(z0 + b / 2 + .004, 5), round(b, 5)


def pads(h, w, t, inner, form="box", r=None, heel=False) -> list:
    """The pads between a section ``h`` x ``w`` with walls ``t`` and the one inside it, ``inner`` = (h, w): [(which way it is pressed: (y, z), its middle across that, how wide, the gap, how thick
    pad and shim are together), …] – two on every flat. ``heel`` = the shoes on the inner one's end instead: one on a flat's each end, the clearance on the bore's side."""
    (hi, wi), B = inner, flats(h - 2 * t, w - 2 * t, form, max((min(h, w) * .15 if r is None else r) - t, .002))
    I, out = flats(hi, wi, form, r), []
    for q, k in ((1, 0), (-1, 1)):
        gap, half = (h - hi) / 2 - t, min(B[k], I[k])
        b = min(.070 if heel else .075, half * .72)
        out += [((0, q), e * (half - b / 2 - .002), b, gap, gap - CLEAR) for e in BOTH]
    gap, (z, b) = (w - wi) / 2 - t, lane(hi, wi, form, r)
    z1 = min(B[3], I[3]) - .004
    b = min(b, .075)
    low = max(z, B[2] + b / 2 + .002)
    for q in BOTH:
        out += [((q, 0), low, b, gap, gap - CLEAR)] + ([((q, 0), z1 - b / 2, b, gap, gap - CLEAR)] if z1 - b - (low + b / 2) > .012 else [])
    return out


def mouth(m, x, h, w, t, inner, form="box", r=None, grow=.010, mat="body", long=.09, screws=True):
    """A section's mouth, ending at ``x``: the thick ring round it, and inside on its bore the pads with their steel shims; their screws are in the ring."""
    collar(m, x, h, w, mat, form, long=long, grow=grow, r=r, pads=False)
    if m.light:
        return
    x1 = x - DEEP
    for (gy, gz), at, b, gap, thick in pads(h, w, t, inner, form, r):
        if thick < .0015:
            continue
        shim = min(.004, thick * .28) if m.close else 0.0
        bore = (w if gy else h) / 2 - t
        for name, stuff, a, c in (("WEAR PAD", "headliner", bore - thick, bore - shim), ("PAD SHIM", "steel", bore - shim, bore)):
            if c - a < .0004:
                continue
            mid, size = (a + c) / 2, c - a
            m.add(rbox(name, stuff, (LONG, size, b) if gy else (LONG, b, size), (x1 - LONG / 2, gy * mid, at) if gy else (x1 - LONG / 2, at, gz * mid), min(.0015, size * .3) if m.close else 0, 1 if m.close else 0))
        if m.close and screws:
            d = max(.007, min(.012, b * .16))
            for e in BOTH:
                p = at + e * min(b * .26, .022)
                m.add(*bolt((x1 - LONG / 2, gy * (w / 2 + grow), p) if gy else (x1 - LONG / 2, p, gz * (h / 2 + grow)), (0, gy, gz), d))


def rubbed(m, x0, x1, h, w, form="box", r=None):
    """The two lanes on a slide's flanks where the side pads run: the paint gone to a dull grey, a thin bright edge on both sides."""
    if m.light:
        return
    z, b = lane(h, w, form, r)
    for q in BOTH:
        m.add(rbox("RUB LANE", "grey", (x1 - x0, .0006, b), ((x0 + x1) / 2, q * w / 2, z), 0, 0))
        m.add(*few([rbox("RUB LANE", "steel", (x1 - x0, .0007, .0025), ((x0 + x1) / 2, q * w / 2, z + e * (b / 2 + .001)), 0, 0) for e in BOTH]))


def heel(m, x, outer, t, h, w, form="box", r=None):
    """The shoes on a slide's rear end, its edge at ``x``: bolted on, they run in the bore of the section round it (``outer`` = its height and width, ``t`` its walls)."""
    if not m.close:
        return
    for (gy, gz), at, b, gap, thick in pads(*outer, t, (h, w), form, r, heel=True):
        if thick < .0015 or gy and at > 0:                              # low on the flanks and on both ends of top and bottom
            continue
        a = (w if gy else h) / 2
        m.add(rbox("HEEL SHOE", "plastic", (.070, thick, min(b, .045)) if gy else (.070, min(b, .045), thick), (x + .045, gy * (a + thick / 2), at) if gy else (x + .045, at, gz * (a + thick / 2)), min(.002, thick * .3), 1))


def stops(m, x, h, w):
    """Two tabs on a slide's top that come against the mouth of the section behind when it is all the way in; ``x`` = that mouth's edge as it is in."""
    if m.close:
        m.add(*(rbox("SLIDE STOP", "body", (.012, min(.035, w * .22), .012), (x + .0075, q * w * .24, h / 2 + .005), .002, 1) for q in BOTH))


def box(m, name, x0, x1, h, w, t, form="box", front=.05, rear=0.0, r=None, mat="body"):
    """One section from ``x0`` to ``x1`` that is hollow: ``front`` metres deep from its front end, ``rear`` from its rear end; what is left between them is closed."""
    if m.light and (front or rear):
        m.add(light_tube(name, mat, x0, x1, h, w, t))
        return
    n = 2 if m.light else 6 if m.close else 4
    M = prism(cross(shape(h, w, form, r, n)), FRONT, x0, x1)
    if not m.light:
        i = cross(shape(h - 2 * t, w - 2 * t, form, max((r if r is not None else min(h, w) * .15) - t, .002), n))
        if front:
            M = M - prism(i, FRONT, max(x1 - front, x0 + .001), x1 + .01)
        if rear:
            M = M - prism(i, FRONT, x0 - .01, min(x0 + rear, x1 - .001))
    m.add(even(solid(name, mat, M, 40 if m.light else 24, "body")))


def even(p):
    """A straight bar shines the same from end to end: along each of its long edges one direction (by the triangles alone the two ends differ, and a round corner looks twisted)."""
    k = np.round(p.V[:, 1:], 5)
    side = np.abs(p.N[:, 0]) < .2
    _u, of = np.unique(np.concatenate([k, np.round(p.N[:, 1:] * 4)], 1)[side], axis=0, return_inverse=True)
    of = of.ravel()
    n = np.stack([np.bincount(of, p.N[side][:, j] * (j > 0)) for j in range(3)], 1)
    p.N = p.N.copy()
    p.N[side] = (n / np.linalg.norm(n, axis=1, keepdims=True))[of]
    return p


# --------------------------------------------------------------------------------------------- the cylinder inside
def push_r(h, w, most=.075) -> float:
    """How thick the cylinder is that lies inside all slides, by the room in the last one ``h`` x ``w``: beside it, and over it for its ports, its pipe and – on a thick one – the valve that holds the load."""
    t = wall(h)
    r = min(most, w / 2 - t - .008, (h / 2 - t - .003) / 1.50)
    return round(r if r < .045 else max(.0449, min(r, (h / 2 - t - .042) / 1.49)), 4)


def push_long(way, r) -> float:
    """From pin to pin when it is in: long enough that its rod stays held at the end of its ``way``. The biggest booms' would be over 12 m from pin to pin when it is out: shorter, with two or three tubes in each other."""
    return round(min((way + .03 + 2.4 * r) / .9 + .02, 11.9 - way), 4)


def _keyhole(r, a, k):
    """A round hole for the barrel with a slot over it – and under it: it lies either way up – for its pipe."""
    c, b = r + .0015, .32 * r
    z, t = min(1.44 * r, a * .72 - .006), math.acos(.32 * r / c)
    u = np.linspace(-t, t, max(4, k // 2))
    side = [(c * math.cos(x), c * math.sin(x)) for x in u]
    return [*side, (b, z), (-b, z), *[(-y, -q) for y, q in side], (-b, -z), (b, -z)]


def yoke(m, x, h, w, t, r, form="box"):
    """The frame at the first slide's rear end that holds the cylinder's barrel by its neck: the slide goes where the barrel goes. ``r`` = the barrel's radius."""
    if m.light:
        return
    from ._lift import circle
    a, b = h / 2 - t + .001, w / 2 - t + .001
    rr = max((min(h, w) * .15) - t, .004)
    k = 24 if m.close else 10
    m.add(slab("PUSH YOKE", "chassis", rounded([(-b, -a * .72), (b, -a * .72), (b, a * .72), (-b, a * .72)], rr, 3), FRONT, x, x + .016, .001, holes=[_keyhole(r, a, k)]))
    m.add(*few([slab("PUSH NECK", "zinc", circle(0, 0, r + .009, 24), FRONT, x - .012, x + .002, .001, holes=[circle(0, 0, r + .0015, 24)])]) if min(a * .72, b) > r + .012 else ())
