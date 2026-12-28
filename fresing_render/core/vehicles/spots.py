"""Places for the user's own logo that no flat side has: round a drum, on a tank's end, on the flap behind the last wheel (task 0894b; no Blender).

A module says ``spots=lambda v: [Spot(…)]`` in its own coordinates. ``paint["logo_at"]`` names them by ``Spot.on`` beside "side", "cab" and "rear"; on a body with
a drum "side" means the drum. A spot on a part that moves (``node``) goes with it: a logo on a drum turns.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

NAMES = {"side": "Sides", "drum": "Drum", "cab": "Doors", "rear": "Rear", "tank": "Water tank", "flaps": "Mud flaps", "boom": "Arm", "hopper": "Hopper"}
OFF = .004                                              # metres off the skin: a round one has corners


@dataclass(frozen=True)
class Spot:
    on: str                             # of NAMES
    at: tuple                           # its middle, on the skin
    right: tuple                        # which way one reads, from outside
    up: tuple
    w: float                            # the room there, metres
    h: float
    form: tuple = ("flat",)             # ("round", radius) about an axis along ``right`` · ("dish", radius, depth) a tank's end
    node: str = "body"
    ground: str = ""                    # on which colour it stands, a name of ``paint.numbers``: a name without a picture is written so that it can be read there ("" = as on the drum or the sides)

    def moved(self, turn, at) -> "Spot":
        """Where the module stands on the vehicle: ``turn`` = (1 or -1, 1 or -1) along x and y. On the other side one reads the other way."""
        t = np.array([*turn, 1.0])
        flip = 1.0 if turn[0] * turn[1] > 0 else -1.0
        f = lambda q, k=1.0: tuple(round(float(c), 5) for c in np.asarray(q, float) * t * k)                       # noqa: E731
        return Spot(self.on, tuple(round(a + float(b), 5) for a, b in zip(f(self.at), at)), f(self.right, flip), f(self.up), self.w, self.h, self.form, self.node, self.ground)


def fits(s: Spot, aspect: float, size: float = 1.0) -> tuple:
    """Width and height of a picture there."""
    w = min(s.w, s.h * aspect) * min(1.0, max(.2, size))
    return w, w / aspect


def points(s: Spot, w: float, h: float, nu: int = 12, nv: int = 8) -> tuple:
    """A grid of points on the skin, w x h metres, row by row from the lower left -> (points, u, v)."""
    u, v = (a.ravel() for a in np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)))
    x, y = (u - .5) * w, (v - .5) * h
    right, up = np.asarray(s.right, float), np.asarray(s.up, float)
    out = np.cross(right, up)
    deep = np.zeros(len(u))
    if s.form[0] == "round":
        R = s.form[1]
        x, y, deep = x, R * np.sin(y / R), R * (np.cos(y / R) - 1)
    elif s.form[0] == "dish":
        R, d = s.form[1:]
        deep = d * (np.sqrt(np.maximum(0.0, 1 - (x * x + y * y) / R ** 2)) - 1)
    return np.asarray(s.at, float) + x[:, None] * right + y[:, None] * up + (deep + OFF)[:, None] * out, u, v
