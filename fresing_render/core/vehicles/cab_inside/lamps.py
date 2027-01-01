"""Cab switch for the dome. Low-level night strips come on with the position lamps."""

import math
from dataclasses import replace

import numpy as np

from ...lamps import Lamp
from ..kit import Model, rbox, tube
from ._trim import finishes, screw, surface


def make(v, style):
    crown = surface(v.canopy)
    x0, z0 = v.anchor
    out, lamps = [], []
    # The short housing uses the same switches, reading lights and screws.
    compact = x0 <= .11

    def lens(p, name, kind, at, w, h, tint, power=1.0):
        p.lamp = name + ":face"
        out.append(p)
        lamps.append(Lamp(name, kind, at, (0, 0, -1), w, h, colour=tint, round=False, power=power))

    out.append(rbox("DOME BASE", "black", (.068 if compact else .128, .346, .023), (0, 0, -0.030), 0.010, 3))
    out.append(rbox("DOME SURROUND", v.accent, (.062 if compact else .114, .332, .008), (0, 0, -0.044), 0.004, 2))
    warm = (1.0, 0.82, 0.58)
    lens(
        rbox("CAB DIFFUSER", "white_lamp", (.048 if compact else .078, .194, .009), (0, 0, -0.051), 0.004, 2),
        "cab_dome",
        "cab",
        (0, 0, -0.057),
        0.194,
        .048 if compact else .078,
        warm,
        8.0,
    )
    for k in range(-9, 10):
        out.append(rbox("DIFFUSER FLUTE", "lens_glass", (.041 if compact else .071, .002, .0015), (0, k * 0.009, -0.056), 0.0006, 1))
    night = {"work": (1.0, 0.36, 0.12), "comfort": (1.0, 0.61, 0.24), "show": (1.0, 0.055, 0.018)}[style]
    for s, suffix in ((1, "L"), (-1, "R")):
        y = s * 0.132
        out += screw("DOME SCREW", .025 if compact else .037, y, -0.048, down=True)
        out.append(rbox("LAMP SWITCH", "bezel", (0.035, 0.034, 0.009), (0, y, -0.051), 0.004, 2))
        lens(
            rbox("NIGHT STRIP", "lens_white", (0.007, 0.047, 0.004), (-.025 if compact else -.036, y, -0.049), 0.0015, 2),
            "cab_night." + suffix,
            "inside",
            (-.025 if compact else -.036, y, -0.052),
            0.047,
            0.007,
            night,
        )
        if style != "work":
            y = s * 0.48
            x = .024 if compact else 0.
            z = crown(x0, y) - z0
            out.append(tube("READING LIGHT RIM", v.accent, [(x, y, z - 0.045), (x, y, z - 0.012)], 0.041, 24))
            out.append(tube("READING LIGHT SEAL", "black", [(x, y, z - 0.049), (x, y, z - 0.045)], 0.034, 24))
            lens(
                tube("READING LENS", "white_lamp", [(x, y, z - 0.053), (x, y, z - 0.049)], 0.026, 24),
                "cab_map." + suffix,
                "cab",
                (x, y, z - 0.054),
                0.052,
                0.052,
                warm,
                3.0,
            )
    # Both the lens and its beam follow the roof rake. The rim seats in the foam.
    angle = math.atan2(crown(x0 + 0.06, 0) - crown(x0 - 0.06, 0), 0.12)
    c, s = math.cos(angle), math.sin(angle)
    turn = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
    out = [p.moved(turn) for p in out]
    lamps = [replace(q, at=tuple(turn @ q.at), aim=tuple(turn @ q.aim)) for q in lamps]
    return Model(out, lamps=lamps)


MODULES = finishes("lamps", make, ("dome and night lights", "reading pair", "red night lights"), ("canopy", "anchor"))
