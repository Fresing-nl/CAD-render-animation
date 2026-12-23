"""Ball ends of cylinders and rods (task 0857a) – no Blender.

A pin lets a cylinder turn one way; a ball lets it point any way. This module finds the ball in the round faces of a
part and says what a click hit:

- ``Face`` – one round face as its points (metres, any coordinates), the direction of its axis line and its area;
- ``balls(faces)`` – the balls of a part: every face (or several faces of one ball, a CAD program often cuts one in
  two) whose points all lie at one distance from one point. ``sure`` = enough of the ball is there (``SURE_SHARE`` of
  its surface) to be a ball end; the rounded corner of a block and a domed end are parts of a ball too: they are found,
  but not sure, and the app asks;
- ``frame`` – where a ball-ended cylinder stands: X from ball to ball, any direction, straight up too;
- the words: too long / too short with the name and how much, and "turned nearly right round".

**The rule (which way up it stays):** the barrel – or the rod of one part – turns the shortest way from how it was drawn
on the part its first ball sits in. It never spins about its own line. Only turned right round (180°) is there no
shortest way: ``TURN_WARN`` says so before it comes to that.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

SURE_SHARE = 0.18                 # of the whole ball's surface: a block's rounded corner is 1/8 of one, a socket ~ 1/2
SEEN_SHARE = 0.01                 # less of a ball than this is not called one at all
ARC = 0.02                        # x radius: how far a ball's side bulges beside the straight line of a cone
SAME = 2e-4                       # m: two balls with their centres this close sit in each other
REACH_TOL = 5e-5                  # m: too long / too short is said from here on (numbers in the scene are 32 bits)
TURN_WARN = math.radians(170.0)   # the shortest turn is not certain any more near 180°


class Face(NamedTuple):
    points: np.ndarray            # (n, 3)
    axis: np.ndarray              # the direction of its line (a unit vector)
    area: float
    index: int = 0                # which round face of the part


class Ball(NamedTuple):
    centre: np.ndarray
    radius: float
    share: float                  # how much of the ball's surface is there (0 … 1)
    faces: tuple                  # the round faces it is made of

    @property
    def sure(self) -> bool:
        return self.share >= SURE_SHARE


def fit(points, axis) -> tuple | None:
    """(centre, radius) of the ball all ``points`` lie on, or None (a pin, a cone, a ring: no ball)."""
    p = np.unique(np.asarray(points, float).reshape(-1, 3), axis=0)
    if len(p) < 8:
        return None
    m = p.mean(0)
    q = p - m
    size = float(np.abs(q).max())
    if size <= 0.0:
        return None
    x, _res, rank, s = np.linalg.lstsq(np.c_[2 * q / size, np.ones(len(q))], (q * q).sum(1) / size, rcond=None)
    if rank < 4 or s[-1] < 1e-4 * s[0]:                                   # flat, or one ring of points
        return None
    c = x[:3]                                                             # (scaled: both sides divided by size)
    r = math.sqrt(max(0.0, x[3] * size + float(c @ c)))
    if r <= 0.0:
        return None
    off = float(np.abs(np.linalg.norm(q - c, axis=1) - r).max())
    if off > 2e-6 + 2e-5 * r + 4e-7 * float(np.abs(p).max()):
        return None
    # the end circles of a plain pin or cone lie on a ball too: beside its axis a pin's side is a straight line, a
    # ball's an arc
    d = np.asarray(axis, float)
    n = float(np.linalg.norm(d))
    d = d / n if n > 0 else np.array((0.0, 0.0, 1.0))
    z = (q - c) @ d
    w = np.linalg.norm(q - c - z[:, None] * d, axis=1)
    if np.ptp(z) <= 1e-3 * r:
        return None
    if float(np.abs(np.polyval(np.polyfit(z, w, 1), z) - w).max()) < ARC * r and np.ptp(z) > 0.2 * r:
        return None
    if len(np.unique(np.round(z / r, 3))) < 3:                            # two rings of points: a pin's face
        return None
    return m + c, r


def balls(faces) -> list[Ball]:
    """The balls of a part, the most complete first."""
    got: list = []
    for f in faces:
        x = fit(f.points, f.axis)
        if x is None:
            continue
        c, r = x
        for g in got:
            if np.linalg.norm(g[0] - c) < 2e-5 + 1e-3 * r and abs(g[1] - r) < 2e-5 + 1e-3 * r:
                g[2] += f.area                                            # another piece of the same ball
                g[3].append(f.index)
                break
        else:
            got.append([c, r, f.area, [f.index]])
    out = [Ball(c, r, min(1.0, a / (4.0 * math.pi * r * r)), tuple(k)) for c, r, a, k in got]
    return sorted((b for b in out if b.share >= SEEN_SHARE),
                  key=lambda b: (-round(b.share, 1), *(round(float(x), 5) for x in b.centre)))


def partner(centre, radius: float, others) -> int:
    """Which of ``others`` (balls) the ball at ``centre`` sits in: the same middle, about the same size; the nearest
    middle first (``radius`` 0: any size). -1: none."""
    best, best_d = -1, math.inf
    for k, b in enumerate(others):
        d = float(np.linalg.norm(np.asarray(b.centre) - centre))
        if d < SAME and (radius <= 0 or abs(b.radius - radius) < 0.1 * radius + 1e-3) and d < best_d - 1e-9:
            best, best_d = k, d
    return best


def nearest(centre, found, within: float) -> int:
    """The sure ball of ``found`` nearest to ``centre``, at most ``within`` away. -1: none."""
    best, best_d = -1, within
    for k, b in enumerate(found):
        d = float(np.linalg.norm(np.asarray(b.centre) - centre))
        if b.sure and d <= best_d:
            best, best_d = k, d
    return best


def frame(p, q) -> tuple:
    """(x, y, z) unit vectors: x from ball ``p`` to ball ``q``, z as near to straight up as that allows (for one that
    stands upright: away from +Y). Raises ValueError when the balls are at the same place."""
    x = np.asarray(q, float) - np.asarray(p, float)
    n = float(np.linalg.norm(x))
    if n < 1e-9:
        raise ValueError("both balls are at the same place")
    x = x / n
    up = np.array((0.0, 0.0, 1.0)) if abs(x[2]) < 0.95 else np.array((0.0, 1.0, 0.0))
    y = np.cross(up, x)
    y /= np.linalg.norm(y)
    return tuple(map(float, x)), tuple(map(float, y)), tuple(map(float, np.cross(x, y)))


def turned(x_drawn, to_other) -> float:
    """How far it has turned from how it was drawn on its first part (rad, 0 … π)."""
    a, b = np.asarray(x_drawn, float), np.asarray(to_other, float)
    return math.atan2(float(np.linalg.norm(np.cross(a, b))), float(a @ b))


# ----------------------------------------------------------------------------------------------------- the words

def mm(v: float) -> str:
    """A length in mm for a fault: small ones with decimals ("0.08 mm"), big ones whole."""
    v = abs(v) * 1000.0
    return f"{v:.2f} mm" if v < 1.0 else f"{v:.1f} mm" if v < 100.0 else f"{v:.0f} mm"


def beyond(stroke: float, full: float, one_part: bool = False) -> float:
    """How far the balls are out of its reach (m): > 0 too far apart (it is too short), < 0 too near (it is too long),
    0 it fits. ``stroke`` = the distance now less the closed length (a rod of one part: less its own length)."""
    if one_part:
        full = 0.0
    if stroke > full + REACH_TOL:
        return stroke - full
    if stroke < -REACH_TOL:
        return stroke
    return 0.0


def short_words(over: float) -> str:
    """For the row in the side panel: "3.2 mm too short" ('' when it fits)."""
    return "" if not over else f"{mm(over)} too {'short' if over > 0 else 'long'}"


def reach_words(name: str, over: float, one_part: bool = False, at: str = "") -> str:
    """'' when it fits, else the whole sentence, with the name and by how much."""
    if not over:
        return ""
    what = f"'{name}' is {short_words(over)}{at}: "
    if over > 0:
        return what + ("its two balls are further apart than the rod is long" if one_part else
                       "its rod would have to come out further than its stroke")
    return what + ("its two balls are nearer together than the rod is long" if one_part else
                   "its rod is fully in and the balls are nearer still")


def turn_words(name: str, angle: float) -> str:
    """'' while the shortest turn is certain, else why it may jump."""
    if angle < TURN_WARN:
        return ""
    return (f"'{name}' has turned {math.degrees(angle):.0f}° from how it was drawn: nearly right round it can flip "
            "over, as there is no shortest way any more")
