"""Air deflectors (task 0903b): panels that carry the cab's sides on towards the body, short or long, and an adjustable one on a low roof. The slot is a strip behind the back wall
(x = 0 there) and, where the roof is low, the room over it; the right side is the left one's mirror image, so the one on the roof is drawn as its left half."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ._draw import Draw, colours, loft, rbox, sheet, smoothstep, tube

ASKS = ("outline", "bow", "lean")
MIDDLE = -1.19                                                                  # the truck's middle, from the slot's zero on the cab's side


def strip(d):
    """The strip behind the wall: (its rear end, its foot, its top)."""
    o = np.asarray(d.v.outline, float)
    foot, rear = o[:, 1].min(), o[:, 0].min()
    front = o[o[:, 1] < foot + .05][:, 0].max()
    at_front = o[np.abs(o[:, 0] - front) < .01][:, 1]
    return float(rear), float(foot), float(at_front.max())


def rise(o, t):
    return min(.62, float(o[:, 1].max()) - t - .10)


def side(d, reach, top=None, mat="body"):
    """A panel behind the cab's side: it leaves the wall flush and turns in towards the body, a rubber edge at its end, stays behind it."""
    v = d.v
    _r, foot, t = strip(d)
    t = (top or t) - .15
    m, n = v.pick(12, 7, 3), v.pick(9, 6, 3)
    xs = np.linspace(.014, -reach, n)
    zs = foot + .03 + (t - foot - .03) * np.linspace(0, 1, m)
    cut = lambda z: .15 * smoothstep((z - t + .34) / .34) + .05 * smoothstep((foot + .22 - z) / .19)                    # noqa: E731
    rows, edge = [], []
    for z in zs:
        x = np.minimum(xs, .014) * (1 - cut(z) / max(reach, .1))
        y = -.075 * np.clip(-x / .60, 0, 1) ** 1.5
        rows.append([np.array([q, d.at(0, z)[0] + w, z]) for q, w in sheet(np.stack([x, y], 1), -.022)])
        edge.append([x[-1], d.at(0, z)[0] + y[-1] - .011, z])
    d.free(loft("SIDE FAIRING", mat, rows, angle=35))
    e = np.array(edge)
    sec = [(-.045, -.005), (.004, -.012), (.004, .012), (-.045, .005)]
    d.free(loft("FAIRING EDGE", "rubber", [[p + [a, b, 0] for a, b in sec] for p in e], angle=35))
    if v.near:
        for z in (foot + .35, (foot + t) / 2, t - .35):
            y = d.at(0, z)[0]
            if v.close:
                d.free(tube("FAIRING PIN", "steel", [(-.62*reach, y-.034, z-.04),
                                                    (-.62*reach, y-.034, z+.04)], .012, 8),
                       rbox("FAIRING CLEVIS", "chassis", (.042, .057, .045),
                            (-.62*reach, y-.044, z), .005, 1),
                       rbox("FAIRING PAD", "rubber", (.014, .075, .076), (.002, y-.30, z), .004, 1))
            d.free(tube("FAIRING STAY", "black", [(-.02, y - .30, z), (-.62 * reach, y - .055, z)], .011, 7), rbox("FAIRING STAY FOOT", "black", (.02, .06, .06), (-.012, y - .30, z), .004, 1))
    return d


def short(v):
    d = Draw(v, "side")
    return side(d, min(.21, -strip(d)[0] - .05)).done()


def long(v):
    d = Draw(v, "side")
    r, _f, _t = strip(d)
    return side(d, min(.46, -r - .06)).done()


def roof(v):
    """A shell on the roof that lifts the air over a high body: it stands on a hinge in front and two struts with holes behind, so it can be set to the body's height. With short side panels."""
    d = Draw(v, "side")
    _r, _f, t = strip(d)
    o = np.asarray(v.outline, float)
    side(d, min(.21, -_r - .05), t)
    a1, top = o[:, 0].max(), t + .035
    x1, x0, h = a1 - .06, .02, rise(o, t)
    half = 1.02
    n, m = v.pick(15, 9, 5), v.pick(14, 8, 4)
    ys = np.linspace(0, half, n)
    s = np.linspace(0, 1, m)
    rows = []
    for y in ys:
        k = y / half
        front = x1 - .34 * k ** 3
        x = front + (x0 - front) * s
        z = top + .02 + h * (1 - .10 * k ** 4) * np.sin(s * np.pi / 2) ** 1.12
        q = sheet(np.stack([x, z], 1), .016)
        rows.append([(a, MIDDLE + y, b) for a, b in q])
    d.free(loft("ROOF DEFLECTOR", v.colour, rows, angle=35))
    # its cheek, down to the roof
    x = x1 - .34 + (x0 - x1 + .34) * s
    z = top + .02 + h * .90 * np.sin(s * np.pi / 2) ** 1.12
    cheek = [[(a, MIDDLE + half + w, top + .012 + (b - top - .012) * u) for u, w in ((0, 0), (1, 0), (1, -.016), (0, -.016))] for a, b in zip(x, z)]
    d.free(loft("ROOF DEFLECTOR", v.colour, cheek, angle=35))
    y = MIDDLE + .62
    d.free(rbox("ROOF DEFLECTOR FOOT", "black", (.14, .07, .05), (x1 - .16, y, top - .005), .010, 2))
    if v.near:
        d.free(tube("ROOF DEFLECTOR STRUT", "steel", [(x0 + .02, y, top - .01), (x0 + .10, y, top + .80 * h)], .013, 8), tube("ROOF DEFLECTOR STRUT", "steel", [(x0 + .46, y, top - .01), (x0 + .18, y, top + .72 * h)], .010, 8),
               rbox("ROOF DEFLECTOR FOOT", "black", (.09, .06, .05), (x0 + .02, y, top - .01), .008, 1), rbox("ROOF DEFLECTOR FOOT", "black", (.09, .06, .05), (x0 + .46, y, top - .01), .008, 1))
    return d.done()


AIR = dict(version=2, slot="deflectors", asks=ASKS, fields=(colours("body", "black", "grey"),))
MODULES = (
    Part("side_short", "Short side panels", lambda v: short(v), **{**AIR, "fields": ()}, fits=("truck", "now"), weight=2, gives=("side_fairings",)),
    Part("side_long", "Long side panels", lambda v: long(v), **{**AIR, "fields": ()}, fits=("truck", "long"), weight=2, gives=("side_fairings",)),
    Part("roof_adjustable", "Adjustable, on the roof", roof, **AIR, fits=("truck", "now"), wide=(.9, 2.0), high=(2.5, 3.2), weight=1.5, takes=("roof_rear",), above=lambda v: float(np.asarray(v.outline)[:, 1].max()) - .08, gives=("side_fairings",)),
)
