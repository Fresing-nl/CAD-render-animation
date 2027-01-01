"""Wheel arch edges (task 0903b): a narrow lip, a wide moulding, a steel one with bolts. Each follows the edge the cab has: the outline's outer line, and its inner one back."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ._draw import FORE, Draw, bar, colours, studs

ASKS = ("outline", "bow", "lean")


def along(d, share):
    """The line at ``share`` of the edge's width, 0 = at the wheel: (n, 2)."""
    o = np.asarray(d.v.outline, float)
    k = len(o) // 2
    outer, inner = o[:k], o[k:][::-1]
    q = inner + share * (outer - inner)
    return q if d.v.near else q[np.unique(np.linspace(0, k - 1, 6).astype(int))]


def width(d):
    o = np.asarray(d.v.outline, float)
    k = len(o) // 2
    return float(np.linalg.norm(o[:k] - o[k:][::-1], axis=1).mean())


def moulded(d, name, mat, line, section, thin=.0):
    """A section (out, away from the wheel) along a line; ``thin`` = how much lower it is at its ends."""
    P = np.column_stack([np.zeros(len(line)), line])
    t = np.gradient(P, axis=0)
    away = np.cross(FORE, t)
    c = np.asarray(d.v.outline, float).mean(0) - [0, .5]
    s = 1.0 if np.einsum("ij,ij->i", away[:, 1:], line - c).mean() > 0 else -1.0
    p = bar(name, mat, P, [(q, s * w) for q, w in section], FORE, angle=30)
    if thin:
        n = len(section)
        u = np.linspace(-1, 1, len(line))
        k = (1 - thin * np.abs(u) ** 5)
        # (auto-smoothing splits points: each belongs to the nearest station)
        near = ((p.V[:, None, 1:] - line[None]) ** 2).sum(-1).argmin(1)
        p.V = p.V.copy()
        p.V[:, 0] = np.where(p.V[:, 0] > 0, p.V[:, 0] * k[near], p.V[:, 0])
        del n
    d.put(p)
    return p


def narrow(v):
    """A slim lip."""
    d = Draw(v, "side")
    w = width(d)
    moulded(d, "ARCH FLARE", v.colour, along(d, .10), [(-.050, -.012), (.014, -.012), (.022, -.004), (.022, .010), (.012, .030), (.0, .045), (-.012, .045)], .5)
    moulded(d, "ARCH FLARE SEAL", "rubber", along(d, .10 + .048 / w), [(-.006, -.004), (.004, -.002), (.004, .003), (-.006, .005)])
    return d.done()


def wide(v):
    """A full moulding that covers wide tyres: a flat outer face, a rounded shoulder back to the cab."""
    d = Draw(v, "side")
    w = width(d)
    moulded(d, "ARCH FLARE", v.colour, along(d, .0), [(-.060, .004), (.042, .004), (.050, .012), (.050, .30 * w), (.044, .48 * w), (.027, .78 * w), (.004, .97 * w), (-.012, .97 * w)], .45)
    return d.done()


def bolted(v):
    """A steel edge, folded and bolted on."""
    d = Draw(v, "side")
    w = width(d)
    moulded(d, "ARCH FLARE", v.colour, along(d, .0), [(-.060, .004), (.036, .004), (.042, .010), (.042, .40 * w), (.036, .44 * w), (.010, .50 * w), (.010, .92 * w), (-.006, .92 * w)])
    if v.near:
        L = along(d, .71)
        at = L[np.linspace(1, len(L) - 2, 7).astype(int)]
        d.put(studs("ARCH FLARE BOLT", "steel", at, .011, .018))
    return d.done()


ARCH = dict(slot="arches", asks=ASKS, fits=("truck", "now"))
MODULES = (
    Part("arch_narrow", "Narrow", narrow, **ARCH, weight=2, fields=(colours("black", "body"),)),
    Part("arch_wide", "Wide", wide, **ARCH, weight=2, beside=lambda v: .018, fields=(colours("black", "body", "grey"),)),
    Part("arch_bolted", "Steel, bolted", bolted, **ARCH, weight=1, beside=lambda v: .011, fields=(colours("grey", "body", "black"),)),
)
