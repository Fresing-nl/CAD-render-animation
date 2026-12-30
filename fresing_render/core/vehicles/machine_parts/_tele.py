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


def section(m, name, mat, x0, x1, h, w, t=.010, form="box", at=(0.0, 0.0), node="body", r=None, open_=(False, True), deep=.35):
    """One section. ``open_`` = its (rear, front) end hollow, seen ``deep`` metres into; the light run of it stays one flat plate a side."""
    n = 2 if m.light else 6 if m.close else 4
    o = shape(h, w, form, r, n) + np.asarray(at, float)
    if m.light:
        m.add(solid(name, mat, prism(cross(o), FRONT, x0, x1), 40, node))
        return
    M = prism(cross(o), FRONT, x0, x1)
    i = cross(shape(h - 2 * t, w - 2 * t, form, max((r if r is not None else min(h, w) * .15) - t, .002), n) + np.asarray(at, float))
    if open_[1]:
        M = M - prism(i, FRONT, max(x1 - deep, x0), x1 + .01)
    if open_[0]:
        M = M - prism(i, FRONT, x0 - .01, min(x0 + deep, x1))
    m.add(solid(name, mat, M, 24, node))


def collar(m, x, h, w, mat="body", form="box", at=(0.0, 0.0), node="body", long=.09, grow=.012, inner=None, r=None, pads=True):
    """The thick ring round a section's mouth, ending at ``x``; ``inner`` = (h, w) of the next section: wear pads fill what lies between, their screws outside."""
    n = 2 if m.light else 6 if m.close else 4
    o = shape(h + 2 * grow, w + 2 * grow, form, (min(h, w) * .15 if r is None else r) + grow, n) + np.asarray(at, float)
    M = prism(cross(o), FRONT, x - long, x)
    if not m.light:
        M = M - prism(cross(shape(h - .004, w - .004, form, r, n) + np.asarray(at, float)), FRONT, x - long - .01, x + .01)
    m.add(solid("BOOM COLLAR", mat, M, 24, node))
    if m.light or inner is None or not pads:
        return
    hi, wi = inner
    for s in (1, -1):
        gz, gy = (h - hi) / 2, (w - wi) / 2
        for q in (1, -1):
            if gz > .004:
                m.add(rbox("WEAR PAD", "plastic", (.05, w * .16, gz * .96), (x - .018, at[0] + q * w * .22, at[1] + s * (hi / 2 + gz / 2)), .002, 1, node))
        if gy > .004:
            m.add(rbox("WEAR PAD", "plastic", (.05, gy * .96, h * .18), (x - .018, at[0] + s * (wi / 2 + gy / 2), at[1] + h * .12), .002, 1, node))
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
