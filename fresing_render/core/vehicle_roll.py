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


class Moving:
    """Every joint of a plan (``vehicle_rig.plan``) at many moments at once: ``vehicle_rig.place`` for arrays."""

    def __init__(self, plan: list):
        self.plan = plan
        self.keys = [j.key for j in plan]
        self.at = np.array([np.asarray(j.at, float) for j in plan]).reshape(-1, 3)
        a = self.axis = np.array([V.unit(j.axis) for j in plan]).reshape(-1, 3)
        self.turns = np.array([j.kind == "ROTATE" for j in plan], bool)
        o = np.zeros(len(plan))
        self.K = np.stack([np.stack([o, -a[:, 2], a[:, 1]], -1), np.stack([a[:, 2], o, -a[:, 0]], -1), np.stack([-a[:, 1], a[:, 0], o], -1)], 1)
        self.KK = self.K @ self.K
        self.index = {k: i for i, k in enumerate(self.keys)}
        base = np.array([self.index.get(j.base, -1) for j in plan], int)
        depth = np.zeros(len(plan), int)
        for i, b in enumerate(base):                                   # (a base stands before what rides on it)
            depth[i] = depth[b] + 1 if b >= 0 else 0
        self.levels = [(np.nonzero(depth == d)[0], base[depth == d]) for d in range(int(depth.max(initial=0)) + 1)]

    def values(self, values: dict, n: int) -> np.ndarray:
        """(joints, n) from the leaders' ``values`` (key -> n numbers or one; missing = 0)."""
        out = np.zeros((len(self.plan), n))
        for i, j in enumerate(self.plan):
            x = values.get(j.leader or j.key, 0.0)
            out[i] = x if not j.leader else j.ratio * np.asarray(x) if j.xs is None else np.interp(x, j.xs, j.ys)
        return out

    def places(self, values: dict, n: int) -> np.ndarray:
        """(joints + 1, n, 4, 4): where each joint's parts stand against the CAD pose, in the vehicle's frame; the last one = the body,
        so that ``[-1]`` is what a joint on the body stands on."""
        v = self.values(values, n)
        out = np.zeros((len(self.plan) + 1, n, 4, 4))
        out[..., 3, 3] = 1.0
        out[-1, :, :3, :3] = np.eye(3)
        own = out[:-1]
        s, c = np.where(self.turns[:, None], np.sin(v), 0.0)[..., None, None], np.where(self.turns[:, None], np.cos(v), 1.0)[..., None, None]
        R = np.eye(3) + s * self.K[:, None] + (1.0 - c) * self.KK[:, None]
        own[..., :3, :3] = R
        own[..., :3, 3] = np.where(self.turns[:, None, None], self.at[:, None] - np.einsum("jnab,jb->jna", R, self.at),
                                   v[..., None] * self.axis[:, None])
        for at, base in self.levels[1:]:
            out[at] = out[base] @ out[at]
        return out


def carried(plan: list, key: str, values: dict, n: int) -> np.ndarray:
    """(n, 4, 4): where what carries the joint ``key`` stands against the CAD pose, in the vehicle's frame, at the leaders' ``values``
    (key -> n numbers; missing = 0): ``vehicle_rig.place`` for many moments, only the joints under this one."""
    by, chain = {j.key: j for j in plan}, []
    at = by[key].base
    while at:
        chain.insert(0, by[at])
        at = by[at].base
    return Moving(chain).places(values, n)[len(chain) - 1]


def _turned_about(R: np.ndarray, a: np.ndarray) -> np.ndarray:
    """How far each small turn ``R`` (…, 3, 3) turns about ``a``, rad."""
    w = 0.5 * np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1)      # sin(angle) x axis
    s = np.linalg.norm(w, axis=-1)
    angle = np.arctan2(s, 0.5 * (np.trace(R, axis1=-2, axis2=-1) - 1.0))
    return (w * a).sum(-1) * np.where(s > 1e-9, angle / np.where(s > 1e-9, s, 1.0), 1.0)


def rolled(place: np.ndarray, plan: list, key: str, values: dict, r: float) -> np.ndarray:
    """(n,) rad the wheel of the roll joint ``key`` has turned since the first picture, + = forward. ``place`` (n, 4, 4) = the vehicle's
    frame at every picture (its scale, a mirrored one too, falls out), ``r`` = the tyre's radius in that frame."""
    n = len(place)
    if n < 2:
        return np.zeros(n)
    j = next(q for q in plan if q.key == key)
    B = carried(plan, key, values, n)
    return np.r_[0.0, np.cumsum(turned(place[None], B[None], np.asarray(j.at, float)[None], V.unit(j.axis)[None], np.array([r]))[0])]


def cross(a, b) -> np.ndarray:
    """``np.cross`` of rows of three, without its checks (it is asked for every wheel at every picture while somebody drives)."""
    return np.stack([a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1], a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2],
                     a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]], -1)


def turned(place, B, at, axis, r) -> np.ndarray:
    """(wheels, n - 1): how far each wheel turns from one moment to the next. ``place`` (1, n, 4, 4) = the vehicle's frame, ``B`` (wheels, n, 4,
    4) = what carries each wheel, in it; ``at``, ``axis`` (wheels, 3), ``r`` (wheels,) = the wheels in the CAD pose."""
    M = place @ B
    X = np.linalg.solve(M[:, :-1], M[:, 1:])                        # what carries the wheel: from one moment to the next
    R, at, a, r = X[..., :3, :3], at[:, None], axis[:, None], np.asarray(r, float)[:, None]
    way = (R @ at[..., None])[..., 0] + X[..., :3, 3] - at          # the wheel's middle, seen from what carries it
    ahead = cross(a, B[..., 2, :3])                                 # the way it looks: square to its axle and to the body's up
    ahead = ahead / np.linalg.norm(ahead, axis=-1, keepdims=True)
    then = (R @ ahead[:, 1:, :, None])[..., 0]
    mid = ahead[:, :-1] + then
    mid /= np.linalg.norm(mid, axis=-1, keepdims=True)
    half = 0.5 * np.arccos(np.clip((ahead[:, :-1] * then).sum(-1), -1.0, 1.0))
    arc = np.where(half > 1e-5, half / np.where(half > 1e-5, np.sin(half), 1.0), 1.0)                  # the chord -> the arc
    along = (way * mid).sum(-1)
    up = (way * cross(mid, a)).sum(-1)
    up = np.clip(up, -np.abs(along), np.abs(along))                 # (a wheel that is lifted or bounces does not roll)
    metres = np.sign(along) * np.hypot(along, up) * arc
    return metres / r - _turned_about(R, a)
