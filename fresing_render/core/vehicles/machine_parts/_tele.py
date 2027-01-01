"""Booms of sections that slide in each other (task 0891d), as telehandlers and boom lifts have them: the section's shape, its collar and pads, plates and eyes on it.

A section is drawn along x from ``x0`` to ``x1``, its middle line at (y, z). ``form`` = its cross section: "box" (four plates, round corners), "eight" (the lower
corners cut off, as heavy booms), "u" (a flat top, a bent belly: today's telehandlers). All of it goes onto a ``_lift.Sheet``."""
from __future__ import annotations

import math

import numpy as np

from . import _lift as L
from ._lift import FRONT, K, SIDE, bolt, cross, few, prism, rbox, rounded, slab, solid, tube  # noqa: F401
from ..kit import FRONT as _F, flats_keep  # noqa: F401


def shape(h, w, form="box", r=None, n=6):
    """The outline of a section ``h`` high, ``w`` wide, in (y, z) about its middle."""
    r = min(h, w) * .15 if r is None else r
    y, z = w / 2, h / 2
    if form == "eight":
        c = min(h, w) * .24
        return rounded([(-y, -z + c), (-y + c * .8, -z), (y - c * .8, -z), (y, -z + c), (y, z), (-y, z)], [r * .7, r * .7, r * .7, r * .7, r, r], n)
    if form == "u":
        c = w * .36
        return rounded([(-y, -z + c), (-y + c * .45, -z + c * .22), (-y + c, -z), (y - c, -z), (y - c * .45, -z + c * .22), (y, -z + c), (y, z), (-y, z)], [r * 2, r * 2.4, r * 2, r * 2, r * 2.4, r * 2, r, r], n)
    return rounded([(-y, -z), (y, -z), (y, z), (-y, z)], r, n)


def light_tube(name, mat, x0, x1, h, w, t, at=(0.0, 0.0), node="body", frame=FRONT):
    """Four flat walls and open ends. At 32 triangles even the small arms keep their bore after thinning."""
    def outline(y, z):
        return cross(np.array([(-y, -z), (y, -z), (y, z), (-y, z)]) + at)
    ring = outline(w / 2, h / 2) - outline(w / 2 - t, h / 2 - t)
    return solid(name, mat, prism(ring, frame, x0, x1), 40, node)


def section(m, name, mat, x0, x1, h, w, t=.010, form="box", at=(0.0, 0.0), node="body", r=None, open_=(False, True), deep=.35):
    """One section. ``open_`` = its (rear, front) end hollow, seen ``deep`` metres into; the light run of it stays one flat plate a side."""
    if m.light:
        m.add(light_tube(name, mat, x0, x1, h, w, t, at, node))
        return
    n = 6 if m.close else 4
    o = shape(h, w, form, r, n) + np.asarray(at, float)
    M = prism(cross(o), FRONT, x0, x1)
    i = cross(shape(h - 2 * t, w - 2 * t, form, max((r if r is not None else min(h, w) * .15) - t, .002), n) + np.asarray(at, float))
    if open_[1]:
        M = M - prism(i, FRONT, max(x1 - deep, x0), x1 + .01)
    if open_[0]:
        M = M - prism(i, FRONT, x0 - .01, min(x0 + deep, x1))
    m.add(solid(name, mat, M, 24, node))


def side_pads(h, w, form) -> tuple:
    """Where a section ``h`` high runs on the pads beside it: near its flank's upper and lower end, ((height over its middle, how high), …)."""
    low = {"box": .15 * min(h, w), "eight": .24 * min(h, w), "u": .36 * w}[form]
    b = .11 * h
    return (h / 2 - .15 * min(h, w) - .6 * b, b), (-h / 2 + low + .7 * b, b)


def collar(m, x, h, w, mat="body", form="box", at=(0.0, 0.0), node="body", long=.09, grow=.012, inner=None, r=None, pads=True):
    """The thick ring round a section's mouth, ending at ``x``; ``inner`` = (h, w) of the next section: wear pads fill what lies between, their screws outside."""
    if m.light:
        m.add(light_tube("BOOM COLLAR", mat, x - long, x, h + 2 * grow, w + 2 * grow, grow, at, node))
        return
    n = 6 if m.close else 4
    o = shape(h + 2 * grow, w + 2 * grow, form, (min(h, w) * .15 if r is None else r) + grow, n) + np.asarray(at, float)
    M = prism(cross(o), FRONT, x - long, x)
    M = M - prism(cross(shape(h - .004, w - .004, form, r, n) + np.asarray(at, float)), FRONT, x - long - .01, x + .01)
    m.add(solid("BOOM COLLAR", mat, M, 24, node))
    if inner is None or not pads:
        return
    if m.close:                                                        # the paint is gone from the rim the next section comes out of
        rim = lambda e: cross(shape(h - .004 + e, w - .004 + e, form, r, n) + np.asarray(at, float))                       # noqa: E731
        m.add(solid("COLLAR EDGE", "worn", prism(rim(.007) - rim(0), FRONT, x - .0004, x + .0006), 24, node))
    hi, wi = inner
    for s in (1, -1):
        gz, gy = (h - hi) / 2, (w - wi) / 2
        for q in (1, -1):
            if gz > .004:
                m.add(rbox("WEAR PAD", "plastic", (.05, w * .16, gz * .96), (x - .018, at[0] + q * w * .22, at[1] + s * (hi / 2 + gz / 2)), .002, 1, node))
        for zz, b in side_pads(hi, wi, form) if gy > .004 else ():
            m.add(rbox("WEAR PAD", "plastic", (.05, gy * .96, b), (x - .018, at[0] + s * (wi / 2 + gy / 2), at[1] + zz), .002, 1, node))
        for q in (.30, -.30):
            m.add(*bolt((x - long / 2, at[0] + q * w * .75, at[1] + s * (h / 2 + grow)), (0, 0, s), .012, node=node))
            m.add(*bolt((x - long / 2, at[0] + s * (w / 2 + grow), at[1] + h * .12 + q * h * .4), (0, s, 0), .012, node=node))


def pipes(m, x0, x1, y, z, n=2, r=.009, gap=.028, side=1, node="body", every=.75, mat="blackpaint"):
    """Steel pipes along a section's side, held by clamps."""
    if m.light:
        return
    m.add(*(tube("BOOM PIPE", mat, [(x0, y + side * (r + .006), z + k * gap), (x1, y + side * (r + .006), z + k * gap)], r, 10 if m.close else 6, node) for k in range(n)))
    k = max(2, round((x1 - x0) / (every if m.close else 2 * every)))
    m.add(*(rbox("PIPE CLIP", "plastic", (.035, .030, (n - 1) * gap + .036), (x, y + side * .012, z + (n - 1) * gap / 2), .004, 1, node) for x in np.linspace(x0 + .12, x1 - .12, k)))


def ears(m, x, z, y, thick, r, pin, foot, mat="body", node="body", wide=None, name="BOOM EAR", up=-1):
    """Two plates that hold a pin at (x, z): ``y`` = their middle from the boom's, ``foot`` = the height where they are welded on, ``up`` -1 = they hang below."""
    w = wide or 2.6 * r
    o = rounded([(x - w, foot), (x - r * .9, z + up * r * .55), (x, z + up * r), (x + r * .9, z + up * r * .55), (x + w, foot)], [0, r * .7, r * .8, r * .7, 0], 5 if m.close else 3)
    for s in (1, -1):
        m.add(slab(name, mat, o, SIDE, s * y - thick / 2, s * y + thick / 2, .003, node))
    m.add(K.pin((x, -y - thick / 2 - .012, z), (x, y + thick / 2 + .012, z), pin, node=node))


def keeper(m, at, side, r, turn=0.0, mat="blackpaint", node="body", most=9.0):
    """What stops a pin from turning and walking out: a flat plate let into its head, two bolts beside it; and the thrust washer under the head. ``at`` = where the pin leaves the plate on the side ``side`` (+1 left); ``most`` = how far the plate may reach."""
    if not m.near:
        return
    x, y, z = at
    c, s = math.cos(turn), math.sin(turn)
    e = lambda a, b: (x + a * c - b * s, z + a * s + b * c)                                                              # noqa: E731
    m.add(tube("PIN WASHER", "worn", [(x, y, z), (x, y + side * .004, z)], r * 1.65, 24 if m.close else 12, node))
    far = min(r * 1.9 + .062, most)
    o = rounded([e(r * .55, -.020), e(far, -.020), e(far, .020), e(r * .55, .020)], .008, 3)
    if not m.close:
        return
    m.add(slab("PIN KEEPER", mat, o, SIDE, *sorted((y + side * .004, y + side * .012)), .0015, node))
    for a in [q for q in (far - .050, far - .016) if q > r * 1.65 + .008] or [far - .014]:
        m.add(*bolt((e(a, 0)[0], y + side * .012, e(a, 0)[1]), (0, side, 0), .009, node=node))


def lanes(m, x0, x1, h, w, form="box", node="body", mat="worn"):
    """Where the pads of the section before (``collar``) have rubbed the paint off: narrow lanes along the flanks and the underside, from its rear to where it stays in sight."""
    if not m.near or x1 - x0 < .3:
        return
    for s in (1, -1):
        for z, b in side_pads(h, w, form):
            m.add(rbox("RUB LANE", mat, (x1 - x0, .0008, .62 * b), ((x0 + x1) / 2, s * (w / 2 + .0002), z), 0, 1, node))
        m.add(rbox("RUB LANE", mat, (x1 - x0, (.10 if form == "box" else .06) * w, .0008), ((x0 + x1) / 2, s * w * (.22 if form == "box" else .10), -h / 2 - .0002), 0, 1, node))


TIP = (.074, .038)                      # from a coupling's foot to where the tool's hose is put on: forward, out


def coupling(m, at, side=1, node="body", cap=False):
    """A quick coupling for what the tool needs, on a plate that stands along the machine (its outside at ``at``): a bent bracket, the socket that points forward, its hose back through the plate in a rubber ring.
    ``cap`` = nothing is put on: a dust cap."""
    if not m.near:
        return
    x, y, z = at
    out = lambda d: y + side * d                                                                                          # noqa: E731
    g = 16 if m.close else 8
    m.add(rbox("COUPLING BRACKET", "blackpaint", (.060, .006, .056), (x, out(.003), z), .002 if m.close else 0, 1, node), rbox("COUPLING BRACKET", "blackpaint", (.006, .056, .056), (x + .026, out(.032), z), .002 if m.close else 0, 1, node),
          tube("COUPLING", "zinc", [(x - .012, out(TIP[1]), z), (x + .060, out(TIP[1]), z)], .0145, g, node), tube("COUPLING CAP" if cap else "COUPLING SLEEVE", "lens_red" if cap else "steel", [(x + .050, out(TIP[1]), z), (x + TIP[0] + .004, out(TIP[1]), z)], .018, g, node))
    if m.close:
        m.add(tube("COUPLING NUT", "zinc", [(x + .029, out(TIP[1]), z), (x + .040, out(TIP[1]), z)], .021, 6, node),
              tube("COUPLING HOSE", "black", L.bent([(x - .010, out(TIP[1]), z), (x - .085, out(TIP[1]), z), (x - .085, out(-.012), z)], .034, 6), .009, 10, node), tube("GROMMET", "seal", [(x - .085, out(-.002), z), (x - .085, out(.006), z)], .016, 14, node))
