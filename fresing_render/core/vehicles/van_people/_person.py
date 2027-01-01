"""Someone who sits (task 0887g): the app's own persons (``core/props_detail.py``, 0155) in clothes for a journey, seated, as a vehicle's parts.

``sitting(k, level)`` = passenger number k: what they sit on lies at z = 0, their hips at x = 0, they look along +x.
``driving(k, level, wheel)`` = the same with both hands on a steering wheel (its middle seen from the hips, its radius, how far it leans).
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from ... import props_detail as D
from ..kit import Part, auto_smooth, decimate

SHIRTS = ("shirt_blue", "shirt_white", "shirt_red", "shirt_green", "cloth_navy", "shirt_sand")
LEGS = ("jeans", "trousers_dark", "trousers_sand")
SMALL = {"close": .45, "near": .17}                              # the share of a person's triangles that is kept in a row of seats
SEATED = .085                                                     # the hip joint above what one sits on
STANDS = (1.75, 1.65, 1.85, 1.75)


def _pose(k: int) -> dict:
    """How passenger k sits: arms and head differ a little."""
    a = [(16, 38, 6, 0), (22, 30, 9, 14), (26, 34, 4, -10), (12, 40, 12, 6), (24, 26, 8, -18)][k % 5]
    return {"pelvis": (-9, 0, 0), "spine": (-3, 0, 0), "chest": (1, 0, 0), "neck": (6, 0, 0), "head": (4, 0, a[3]),
            "l_thigh": (80, 5 + k % 3 * 2, 0), "r_thigh": (80, 5, 0), "l_shin": 78, "r_shin": 74 + k % 2 * 8, "l_foot": 4, "r_foot": 2,
            "l_arm": (a[0], a[2], 0), "r_arm": (a[0] + 4, a[2], 0), "l_forearm": a[1], "r_forearm": a[1] - 6, "l_twist": 60, "r_twist": 60, "l_fingers": .3, "r_fingers": .3}


def _reach(chest, side, hand) -> tuple:
    """The arm's angles (forward, out, elbow) that bring the palm nearest to ``hand`` (the figure's own coordinates, before it is scaled)."""
    head, R, _tail = chest
    s = 1 if side == "l" else -1
    f, o, b = (q.ravel() for q in np.meshgrid(np.radians(np.arange(0, 100, 2.5)), np.radians(np.arange(-10, 50, 4)), np.radians(np.arange(0, 120, 4)), indexing="ij"))

    def turn(axis, a):
        c, q, z, e = np.cos(a), np.sin(a), 0 * a, 0 * a + 1
        return np.stack([e, z, z, z, c, -q, z, q, c] if axis == "x" else [c, z, q, z, e, z, -q, z, c], 1).reshape(-1, 3, 3)
    A = R @ (turn("x", -f) @ turn("y", -o * s))
    B = A @ turn("x", -b)
    at = head + R @ np.array([.172 * s, 0, .165]) + A @ [0, 0, -.29] + B @ [0, 0, -.335]
    k = int(np.argmin(np.linalg.norm(at - hand, axis=1) + .02 * np.abs(o)))
    return math.degrees(f[k]), math.degrees(o[k]), math.degrees(b[k])


def _parts(pose, k, level, high, keep, vest=False) -> tuple:
    shapes = D.person(high, pose, "OFFICE", False, False, k, D.DETAILED if level == "close" and keep > .5 else D.LIGHT)
    hip = _hip(pose, high)
    colour = {"cloth_shirt": SHIRTS[(k * 5 + k // 3 + 1) % len(SHIRTS)], "cloth_trousers": LEGS[(k * 2 + k // 4) % len(LEGS)], "boots_brown": "seat", "sole_rubber": "black"}
    by: dict = {}
    for sh in shapes:
        if sh.mat in ("hivis_yellow", "reflective") and not vest or not hasattr(sh, "rings"):
            continue
        V, T = _mesh(sh)
        got = by.setdefault(colour.get(sh.mat, sh.mat), [[], [], 0])
        got[0].append(V), got[1].append(T + got[2])
        got[2] += len(V)
    out = []
    for mat, (V, T, _n) in by.items():
        V, T = np.concatenate(V), np.concatenate(T)
        if mat in ("eye_dark", "lips", "belt") and level != "close":
            continue
        want = int(len(T) * keep)
        if keep < 1 and want > 8:
            V, T = decimate(V, T, want)[:2]
        V = np.stack([-V[:, 1], V[:, 0], V[:, 2]], 1) - [-hip[1], hip[0], hip[2] - SEATED * high / 1.75]     # (they look along -y there)
        out.append(Part("PERSON", mat, *auto_smooth(V, T, 70)))
    return tuple(out)


def _hip(pose, high):
    sk = D.skeleton(pose)
    _shapes, _sk, lift = D._raw_person(pose, "OFFICE", False, False, 0, D.LIGHT)
    return (np.array(sk["l_thigh"][0]) * [0, 1, 1] + [0, 0, lift]) * high / D.REST_HEIGHT


def _mesh(sh) -> tuple:
    R = np.array(sh.rings, float)
    k, n = R.shape[:2]
    V = R.reshape(-1, 3)
    i, j = np.arange(n), (np.arange(n) + 1) % n
    T = [q for a in range(k - 1) for q in (np.stack([a * n + i, a * n + j, (a + 1) * n + j], 1), np.stack([a * n + i, (a + 1) * n + j, (a + 1) * n + i], 1))]
    if sh.caps:
        c = len(V)
        V = np.concatenate([V, [R[0].mean(0), R[-1].mean(0)]])
        T += [np.stack([np.full(n, c), j, i], 1), np.stack([np.full(n, c + 1), (k - 1) * n + i, (k - 1) * n + j], 1)]
    T = np.concatenate(T)
    c = V[T] - V.mean(0)
    return V, T if np.einsum("ij,ij->", c[:, 0], np.cross(c[:, 1], c[:, 2])) > 0 else T[:, ::-1]


@lru_cache(64)
def sitting(k: int, level: str, child: bool = False) -> tuple:
    return _parts(_pose(k), k, level, 1.32 + .05 * (k % 3) if child else STANDS[k % 4], SMALL[level])


@lru_cache(16)
def driving(k: int, level: str, wheel=(.44, .42, .19, .5)) -> tuple:
    """``wheel`` = (ahead of the hips, above them, radius, lean from upright in radians)."""
    high = STANDS[k % 4]
    pose = {**_pose(0), "l_thigh": (74, 9, 0), "r_thigh": (76, 5, 0), "l_shin": 58, "r_shin": 46, "l_foot": -12, "r_foot": -18, "neck": (5, 0, 0), "head": (5, 0, 0), "l_fingers": .75, "r_fingers": .75, "l_twist": 30, "r_twist": 30}
    sk, q = D.skeleton(pose), D.REST_HEIGHT / high
    hip = np.array(sk["l_thigh"][0]) * [0, 1, 1]
    x, z, r, lean = wheel
    up = .10 * r / .19                                            # hands at ten to two
    for side, s in (("l", 1), ("r", -1)):
        y = math.sqrt(max(0, r * r - up * up))
        hand = hip + np.array([s * y, -(x - .02 + up * math.sin(lean)), z + up * math.cos(lean)]) * q
        f, o, b = _reach(sk["chest"], side, hand)
        pose[side + "_arm"], pose[side + "_forearm"] = (f, o, 0), b
    return _parts(pose, k, level, high, .9 if level == "close" else .5)


@lru_cache(8)
def lying(k: int, level: str) -> tuple:
    """Someone on their back: feet at x = 0, the head towards -x, on z = 0."""
    q = _parts({"l_arm": (4, 8, 0), "r_arm": (4, 8, 0), "l_forearm": 14, "r_forearm": 14, "l_thigh": (0, 4, 0), "r_thigh": (0, 4, 0)}, k, level, STANDS[k % 4], SMALL[level] * 1.3)
    low = min(p.V[:, 2].min() for p in q)
    q = [p.moved(t=(0, 0, -low)).moved([[0, 0, -1], [0, 1, 0], [1, 0, 0]]) for p in q]              # (up becomes back, ahead becomes up)
    low = min(p.V[:, 2].min() for p in q)
    return tuple(p.moved(t=(0, 0, -low)) for p in q)
