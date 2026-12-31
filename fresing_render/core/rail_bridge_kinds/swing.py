"""Two arms that turn together on a round pier; drawn closed."""

import math

import numpy as np

from .. import rail_bridge_shapes as B
from ..rail_work_mesh import rect, tube
from ..rail_work_row import Kind
from . import half_through as H

KIND = Kind("swing", "Swing bridge", "Two steel arms turn together on a round pier in the middle to let ships pass on both sides. It is drawn closed.", "bridge",
            (("green", "Green"), ("grey", "Grey"), ("blue", "Blue-grey"), ("red", "Dark red"), ("rust", "Bare, rusty")), 0.0, "", (0.0, 0.0),
            decks=("timber", "ballast"), least=24.0, most=90.0, years=(1870, 9999), countries=("nl", "us"), for_what=("water",), posts="past")
WIDER, PIER, piers = H.WIDER, "round", True
beside, carrying = H.beside, H.carrying


def beam(s, span):
    return H.FLOOR


def supports(s):
    return [0.0, 0.5 * s.length, s.length]


def build(m, s, at, under, ground):
    a, b = B._ends(s, 0.0, s.length)
    arm = 0.5 * (b - a)
    low, top = float(np.clip(arm / 13.0, 1.35, 2.2)), float(np.clip(arm / 6.5, 2.4, 5.0))
    x = np.array([0.0, 0.36, 0.47, 0.53, 0.64, 1.0])
    B.walled(m, s, a, b, beside(s) + 0.26, H.FLOOR, under, x, np.array([low, low + 0.52 * (top - low), top, top, low + 0.52 * (top - low), low]), corner=0.45 * low)
    # the round pier: a ring of rollers on a track, the drum under the arms
    o, t, left = B.place(s, 0.5 * s.length)
    e, w = float(carrying(s, np.array([0.5 * s.length]))[0].max()), float(carrying(s, np.array([0.5 * s.length]))[0].min())
    c = o + left * (0.5 * (e + w))
    r = 0.5 * (e - w) + 0.15
    z = float(o[2]) - under
    g = float(B._low(s, ground, 0.5 * s.length, w - 1.0, e + 1.0, r).min())
    k = 32
    ang = np.linspace(0, 2 * math.pi, k + 1)[:-1]
    ring = lambda q: np.stack([q * np.cos(ang), q * np.sin(ang)], 1)                            # noqa: E731
    B._column(m, c, t, left, [(ring(r + 1.25), g - 1.5), (ring(r + 0.95), z - 1.75)], "wall")
    B._column(m, c, t, left, [(ring(r + 1.05), z - 1.77), (ring(r + 1.12), z - 1.70), (ring(r + 1.12), z - 1.45), (ring(r + 1.00), z - 1.36)], "concrete")
    B._column(m, c, t, left, [(ring(r + 0.18), z - 1.37), (ring(r + 0.18), z - 1.27)], "rail")
    B._column(m, c, t, left, [(ring(r + 0.14), z - 0.93), (ring(r + 0.14), z - 0.86), (ring(r), z - 0.86), (ring(r), z - 0.02), (ring(r + 0.16), z - 0.02), (ring(r + 0.16), z + 0.02)], "steel")
    d = np.cos(ang)[:, None] * left + np.sin(ang)[:, None] * t
    P = c * [1, 1, 0] + d * r + B.Z * (z - 1.10)
    m.bars(P - d * 0.13, P + d * 0.13, tube(0.165, 12), B.Z, "rail", smooth=True)
    m.bars(P + d * 0.22, np.roll(P, -1, 0) + np.roll(d, -1, 0) * 0.22, rect(0.02, 0.10), B.Z, "steel")
    m.boxes(c * [1, 1, 0] + d * (r + 0.02) + B.Z * (z - 0.45), d * 0.06, np.cross(B.Z, d) * 0.008, B.Z * 0.40, "steel")
    # a wooden guard in the water before and behind it, and a hut
    for sg in (1.0, -1.0):
        y = np.linspace(r + 2.2, r + 2.2 + 0.20 * s.length, 7)
        P = c * [1, 1, 0] + (left * sg) * y[:, None]
        top_ = min(z - 0.9, g + 3.4)
        if top_ - g > 1.0:
            for d_ in (-0.9, 0.9):
                f = np.linspace(1.0, 0.25, 7)[:, None]
                q = P + t * d_ * f
                m.bars(q + B.Z * (g - 1.5), q + B.Z * top_, tube(0.16, 10), t, "timber", smooth=True)
                m.bars(q[:-1] + B.Z * (top_ - 0.25), q[1:] + B.Z * (top_ - 0.25), rect(0.12, 0.28), B.Z, "timber")
                m.bars(q[:-1] + B.Z * (top_ - 0.95), q[1:] + B.Z * (top_ - 0.95), rect(0.12, 0.28), B.Z, "timber")
            m.bars(P - t * f * 0.9 + B.Z * (top_ - 0.4), P + t * f * 0.9 + B.Z * (top_ - 0.4), rect(0.2, 0.2), B.Z, "timber")
