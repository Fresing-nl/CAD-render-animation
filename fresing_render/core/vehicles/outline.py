"""How far one level's outline is from a better one's (task 0885a; no Blender): the shapes' shadows on a plane from one side, compared.

``off(better, worse, view, pixel)`` -> ``Off``: how many metres the worse one falls short of the better one's outline (``short``: a corner cut off, a
hole, a thing that is not there) and stands out beyond it (``out``: a spike). What is thinner than ``pixel`` does not count: nobody sees it from
where the worse one is meant to be seen.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .kit import m3

VIEWS = {"side": (90.0, 0.0), "corner": (38.0, 5.0), "rear": (142.0, 5.0)}          # degrees round from the front, and up


@dataclass(frozen=True)
class Off:
    short: float
    out: float
    at: tuple = ()                      # where the worst place is: metres across and up in the view

    @property
    def most(self) -> float:
        return max(self.short, self.out)


def axes(view: str) -> tuple:
    """The two directions of the plane one looks at: across to the right, and up."""
    a, e = (math.radians(d) for d in VIEWS[view])
    to = np.array([math.cos(a) * math.cos(e), -math.sin(a) * math.cos(e), math.sin(e)])
    across = np.array([math.sin(a), math.cos(a), 0.0])
    return across, np.cross(to, across)


def shadow(parts, view: str):
    """The parts as one flat shape seen from there."""
    u, w = axes(view)
    if not parts:
        return m3.CrossSection()
    V = np.concatenate([p.V[p.T] for p in parts])
    P = np.stack([V @ u, V @ w], 2)
    d, e = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    a = d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]
    P[a < 0] = P[a < 0][:, ::-1]
    P = P[np.abs(a) > 1e-9]
    out = [m3.CrossSection(list(P[i:i + 400]), m3.FillRule.NonZero) for i in range(0, len(P), 400)]
    return m3.CrossSection.batch_boolean(out, m3.OpType.Add).simplify(5e-4)


def _beyond(a, b, pixel) -> tuple:
    """The furthest that ``a`` (without what is thinner than a pixel) reaches beyond ``b``, and where."""
    a = a.offset(-pixel / 2, m3.JoinType.Miter, 4.0).offset(pixel / 2, m3.JoinType.Miter, 4.0)
    edge = [np.stack([q, np.roll(q, -1, 0)], 1) for q in b.to_polygons()]
    if not edge:
        return (0.0, ()) if a.is_empty() else (math.inf, tuple(np.mean(a.to_polygons()[0], 0)))
    E = np.concatenate(edge)
    got, at = 0.0, ()
    for piece in (a - b).decompose():
        if piece.area() < pixel * pixel / 4:
            continue
        P = np.concatenate([_dense(q, pixel) for q in piece.to_polygons()])
        for i in range(0, len(P), 2000):
            d = _away(P[i:i + 2000], E)
            k = int(d.argmax())
            if d[k] > got:
                got, at = float(d[k]), tuple(float(c) for c in P[i + k])
    return got, at


def _dense(q, step):
    """An outline's corners and points between them."""
    r = np.roll(q, -1, 0)
    n = np.ceil(np.linalg.norm(r - q, axis=1) / (4 * step)).astype(int).clip(1, 40)
    k = np.repeat(np.arange(len(q)), n)
    t = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)) / n[k]
    return q[k] + (r - q)[k] * t[:, None]


def _away(P, E):
    """How far each point is from the nearest of the edges."""
    a, d = E[:, 0], E[:, 1] - E[:, 0]
    r = P[:, None] - a
    t = np.clip((r * d).sum(2) / np.maximum((d * d).sum(1), 1e-18), 0, 1)
    return np.sqrt(((r - t[..., None] * d) ** 2).sum(2)).min(1)


def off(better, worse, view: str, pixel: float = .010) -> Off:
    a, b = (p if isinstance(p, m3.CrossSection) else shadow(p, view) for p in (better, worse))
    s, o = _beyond(a, b, pixel), _beyond(b, a, pixel)
    return Off(s[0], o[0], s[1] if s[0] >= o[0] else o[1])
