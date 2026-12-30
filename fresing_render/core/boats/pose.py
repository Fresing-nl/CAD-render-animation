"""Where the parts of a boat that move are, for any setting of them (task 0890c round 3): the same sums as Blender's constraints do (``blender/boat_pieces.follow``).

``places(moves, {part: degrees or metres})`` = {part: (R, t)}: a point of the part drawn at rest at ``x`` is then at ``R x + t``. ``posed(model, values)`` = the model so.
"""
from __future__ import annotations

import math

import numpy as np

from .model import Model

E = np.array


def about(axis, degrees) -> np.ndarray:
    a, t = E(axis, float) / np.linalg.norm(axis), math.radians(degrees)
    k = E([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * k @ k


def swing(a, b) -> np.ndarray:
    """The smallest turn that brings direction a to direction b."""
    a, b = E(a, float) / np.linalg.norm(a), E(b, float) / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    k = E([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def frame(a, b) -> np.ndarray:
    """The axes a part that aims from a to b is drawn in: its y points to b."""
    y = (E(b, float) - a) / np.linalg.norm(E(b, float) - a)
    x = np.cross(y, (0, 0, 1.0) if abs(y[2]) < .9 else (1.0, 0, 0))
    x /= np.linalg.norm(x)
    return np.stack([x, y, np.cross(x, y)], 1)


def places(moves: dict, values: dict | None = None) -> dict:
    values, out = values or {}, {"body": (np.eye(3), np.zeros(3))}

    def at(n):
        if n in out:
            return out[n]
        q = moves[n]
        R, t = at(q.on)
        o, v = E(q.at, float), float(values.get(n, 0.0))
        c = R @ o + t                                                  # its own zero, carried along
        if q.how == "turn":
            R = R @ about(q.axis, v)
        elif q.how == "slide":
            c = c + R @ E(q.axis, float) * v
        elif q.how == "plumb":
            R = at(q.to)[0]
        elif q.how in ("aim", "reach"):
            Q, s = at(q.to)
            b = E(moves[q.to].at, float)
            was, now = R @ (b - o), Q @ b + s - c
            T = swing(was, now)
            if q.how == "reach":                                       # drawn out along the line, as thick as before
                y = (b - o) / np.linalg.norm(b - o)
                T = T @ R @ (np.eye(3) + (np.linalg.norm(now) / np.linalg.norm(was) - 1) * np.outer(y, y)) @ R.T
            R = T @ R
        elif q.how == "under":
            z = E(q.axis, float) / np.linalg.norm(q.axis)
            Q, s = at(q.to)
            d = R.T @ (Q @ E(moves[q.to].at, float) + s - c)           # in the axes of what it rides on
            c = c + R @ (d - z * (z @ d) + z * min(v, float(z @ d) - q.gap))
        out[n] = R, c - R @ o
        return out[n]
    for n in moves:
        at(n)
    return out


def posed(m: Model, values: dict | None = None) -> Model:
    P = places(m.moves, values)
    return Model([p.moved(P[p.node][0], P[p.node][1], node=p.node) if p.node in P else p for p in m.parts], m.hull, m.lamps, {}, m.logo, (), m.many)
