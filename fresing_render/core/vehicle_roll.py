"""How far every wheel of a vehicle turns while it drives (task 0847g) – no Blender.

``core/vehicle_rig.py`` says how the wheels hang on the vehicle, a drive says where the vehicle is at every picture. ``rolled`` joins the
two: a wheel turns exactly as far as its own middle goes the way the wheel looks, so its rim never slips – on the flat, in a bend, over a
hill, while the body dips or leans and while its arms swing. It asks nothing about the drive but the places, so it holds for every kind of
it, backwards too. What a wheel is dragged sideways (an axle that does not steer, in a bend) turns nothing.

A joint's value is how far the wheel turns *against what carries it* (the body, the upright, the trailing arm). What the carrier itself
turns about the axle is taken off: a car that dips its nose while it stands does not roll.
"""

from __future__ import annotations

import numpy as np

from . import vehicle_rig as V


def _turns(p, axis, angle: np.ndarray) -> np.ndarray:
    """(n, 4, 4) ``vehicle_rig.turn_about`` for many angles."""
    a = V.unit(axis)
    K = np.array([[0.0, -a[2], a[1]], [a[2], 0.0, -a[0]], [-a[1], a[0], 0.0]])
    s, c = np.sin(angle)[:, None, None], np.cos(angle)[:, None, None]
    out = np.zeros((len(angle), 4, 4))
    R = np.eye(3) + s * K + (1.0 - c) * (K @ K)
    out[:, :3, :3], out[:, 3, 3] = R, 1.0
    out[:, :3, 3] = np.asarray(p, float) - R @ np.asarray(p, float)
    return out


def carried(plan: list, key: str, values: dict, n: int) -> np.ndarray:
    """(n, 4, 4): where what carries the joint ``key`` stands against the CAD pose, in the vehicle's frame, at the leaders' ``values``
    (key -> n numbers; missing = 0): ``vehicle_rig.place`` for many moments, only the joints under this one."""
    by = {j.key: j for j in plan}

    def value(j):
        if not j.leader:
            return np.broadcast_to(np.asarray(values.get(j.key, 0.0), float), (n,))
        x = np.broadcast_to(np.asarray(values.get(j.leader, 0.0), float), (n,))
        return j.ratio * x if j.xs is None else np.interp(x, j.xs, j.ys)
    out = np.broadcast_to(np.eye(4), (n, 4, 4))
    at = by[key].base
    while at:
        j = by[at]
        v = value(j)
        if j.kind == "ROTATE":
            M = _turns(j.at, j.axis, v)
        else:
            M = np.tile(np.eye(4), (n, 1, 1))
            M[:, :3, 3] = np.outer(v, V.unit(j.axis))
        out, at = M @ out, j.base
    return out


def _turned_about(R: np.ndarray, a: np.ndarray) -> np.ndarray:
    """How far each small turn ``R`` (n, 3, 3) turns about ``a``, rad."""
    w = 0.5 * np.stack([R[:, 2, 1] - R[:, 1, 2], R[:, 0, 2] - R[:, 2, 0], R[:, 1, 0] - R[:, 0, 1]], -1)      # sin(angle) x axis
    s = np.linalg.norm(w, axis=1)
    angle = np.arctan2(s, 0.5 * (np.trace(R, axis1=1, axis2=2) - 1.0))
    return (w @ a) * np.where(s > 1e-9, angle / np.where(s > 1e-9, s, 1.0), 1.0)


def rolled(place: np.ndarray, plan: list, key: str, values: dict, r: float) -> np.ndarray:
    """(n,) rad the wheel of the roll joint ``key`` has turned since the first picture, + = forward. ``place`` (n, 4, 4) = the vehicle's
    frame at every picture (its scale, a mirrored one too, falls out), ``r`` = the tyre's radius in that frame."""
    n = len(place)
    if n < 2:
        return np.zeros(n)
    j = next(q for q in plan if q.key == key)
    B = carried(plan, key, values, n)
    M = place @ B
    X = np.linalg.solve(M[:-1], M[1:])                              # what carries the wheel: from one picture to the next
    R, at, a = X[:, :3, :3], np.asarray(j.at, float), V.unit(j.axis)
    way = R @ at + X[:, :3, 3] - at                                 # the wheel's middle, seen from what carries it
    ahead = np.cross(np.broadcast_to(a, (n, 3)), B[:, 2, :3])       # the way it looks: square to its axle and to the body's up
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    then = np.einsum("nij,nj->ni", R, ahead[1:])
    mid = ahead[:-1] + then
    mid /= np.linalg.norm(mid, axis=1, keepdims=True)
    half = 0.5 * np.arccos(np.clip(np.einsum("ni,ni->n", ahead[:-1], then), -1.0, 1.0))
    arc = np.where(half > 1e-5, half / np.where(half > 1e-5, np.sin(half), 1.0), 1.0)                  # the chord -> the arc
    along = np.einsum("ni,ni->n", way, mid)
    up = np.einsum("ni,ni->n", way, np.cross(mid, a))
    up = np.clip(up, -np.abs(along), np.abs(along))                 # (a wheel that is lifted or bounces does not roll)
    metres = np.sign(along) * np.hypot(along, up) * arc
    return np.r_[0.0, np.cumsum(metres / r - _turned_about(R, a))]
