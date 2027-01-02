"""Steering hardware at Full. The drag link is a rigid rod between
two balls. The drop arm swings about Y until that distance is recovered.
The second steering axle has its own powered track rod on the beam.
"""

import math

import numpy as np

from ..kit import tube
from . import _steel as S
from ._steel import rbox
from .springs import pin_y, tie_height


def balls(v):
    s = v.plumbed
    pivot = (0.50, s * 0.633, v.frame_z - 0.17)
    tip = (0.50, s * 0.633, v.frame_z - 0.385)
    horn = (0.015, s * (pin_y(v) - 0.136), v.axle_z + 0.169)
    return pivot, tip, horn


def primary(b, v):
    s, z = v.plumbed, v.frame_z
    knuckle = "knuckle.L" if s > 0 else "knuckle.R"
    a, p, q = balls(v)
    y = s * 0.51
    b.add(
        rbox("STEERING GEAR", "castiron", (0.30, 0.17, 0.17), (0.52, y, z - 0.16), 0.028, 2),
        S.turned(
            "SECTOR SHAFT",
            "steel",
            [(0, 0), (0.049, 0), (0.049, 0.15), (0.030, 0.17), (0, 0.17)],
            (0.50, y, z - 0.17),
            (0.50, s, z - 0.17),
            16,
        ),
        S.bolts(
            "STEERING GEAR BOLT",
            "steel",
            [(x, s * 0.59, z - h) for x in (0.399, 0.62) for h in (0.11, 0.21)],
            (0, s, 0),
            0.026,
            0.018,
        ),
        tube("COLUMN INPUT", "steel", [(0.52, y, z - 0.11), (0.565, y, z + 0.016), (0.636, s * 0.549, z + 0.147)], 0.020, 12),
        S.turned(
            "COLUMN BOOT",
            "rubber",
            [
                (0, 0),
                (0.038, 0),
                (0.045, 0.018),
                (0.035, 0.032),
                (0.045, 0.046),
                (0.035, 0.060),
                (0.044, 0.075),
                (0.030, 0.103),
                (0, 0.103),
            ],
            (0.52, y, z - 0.11),
            (0.565, y, z + 0.016),
            16,
        ),
        tube("DROP ARM", "castiron", [a, p], [0.043, 0.028], 14, "pitman"),
        S.bolts("DROP ARM NUT", "steel", [a], (0, s, 0), 0.052, 0.049, "pitman"),
        tube(
            "STEERING HORN",
            "castiron",
            [(0, s * (pin_y(v) + 0.026), v.axle_z + 0.085), (0, s * (pin_y(v) - 0.040), v.axle_z + 0.159), q],
            0.022,
            12,
            knuckle,
        ),
        tube("DRAG LINK", "chassis", [p, q], 0.018, 14, "drag"),
    )
    for tip, other in ((p, q), (q, p)):
        b.add(
            S.turned(
                "DRAG LINK END",
                "castiron",
                [
                    (0, -0.021),
                    (0.018, -0.021),
                    (0.029, -0.011),
                    (0.029, 0.020),
                    (0.023, 0.038),
                    (0.023, 0.061),
                    (0.018, 0.070),
                    (0, 0.070),
                ],
                tip,
                other,
                14,
                node="drag",
            ),
            S.bolts("BALL STUD", "zinc", [tip], (0, 0, 1), 0.030, 0.038, "drag"),
        )
    # Pump and return at the valve body behind the two axial hoses.
    for i in range(2):
        u = 0.477 + 0.044 * i
        b.add(
            tube(
                "STEERING RETURN" if i else "STEERING PRESSURE",
                "rubber",
                [
                    (0.05, s * u, z - 0.075),
                    (0.024, s * u, z - 0.04),
                    (-0.012, s * 0.443, z + 0.027 + i * 0.025),
                    (-0.11, s * 0.34, z + 0.046 + i * 0.03),
                    (-0.19, s * 0.265, z - 0.022 + i * 0.03),
                ],
                0.010,
                8,
                spline=3,
            )
        )


def helper(b, v):
    # The motor drives the collar of the track rod through the screw.
    # Housing on the axle, sliding collar on the moving rod.
    z = tie_height(v) - 0.045
    x = -0.20
    b.add(
        S.turned(
            "STEERING SERVO",
            "castiron",
            [(0.026, 0), (0.041, 0), (0.046, 0.016), (0.046, 0.27), (0.052, 0.274), (0.052, 0.302), (0.026, 0.307)],
            (x, -0.15, z),
            (x, 1, z),
            16,
            node="beam",
        ),
        tube("SERVO MOTOR", "black", [(x - 0.068, -0.137, z), (x - 0.068, 0.070, z)], 0.038, 16, "beam"),
        rbox("SERVO REDUCTION", "alu", (0.138, 0.090, 0.108), (x - 0.034, 0.094, z), 0.015, 2, "beam"),
        tube("SERVO SCREW", "chrome", [(x, -0.38, z), (x, 0.38, z)], 0.024, 14, "track_rod"),
    )
    b.add(
        rbox("SERVO JUNCTION", "black", (0.078, 0.106, 0.05), (0, 0.319, v.frame_z - 0.295), 0.006, 1),
        rbox("SERVO BRACKET", "chassis", (0.048, 0.116, 0.01), (0, 0.388, v.frame_z - 0.275), 0.002, 1),
        tube(
            "SERVO FEED",
            "black",
            [(0, 0.446, v.frame_z - 0.205), (0, 0.446, v.frame_z - 0.306), (0, 0.37, v.frame_z - 0.306)],
            0.007,
            8,
            spline=3,
        ),
    )
    for s in (-1, 1):
        b.add(
            tube("ACTUATOR FOOT", "castiron", [(x, s * 0.125, z), (-0.04, s * 0.125, v.axle_z - 0.025)], 0.021, 10, "beam"),
            S.turned(
                "SERVO COLLAR",
                "steel",
                [(0, 0), (0.031, 0), (0.031, 0.035), (0, 0.035)],
                (x, s * 0.36, z),
                (x, s, z),
                12,
                node="track_rod",
            ),
            rbox("STEERING CONTROL", "black", (0.074, 0.042, 0.098), (0, s * 0.446, v.frame_z - 0.156), 0.008, 1),
        )


def movement(pivots, hand, moved):
    """Solve the drop-arm circle against the moving steering ball.
    The second rotation is a rigid change of direction, with no scaling.
    """
    from ...vehicle_rig import Y, turn, turn_about

    a, p, q = np.asarray(pivots)
    wheel = moved["axle1.knuckle." + ("L" if hand > 0 else "R")]
    end = wheel[:3, :3] @ q + wheel[:3, 3]
    x, y, z = end - a
    r = a[2] - p[2]
    reach = np.linalg.norm(q - p)
    co = (reach**2 - x * x - y * y - z * z - r * r) / (2 * r * math.hypot(x, z))
    if abs(co) > 1 + 1e-8:
        raise ValueError("The drag link cannot reach the steering arm.")
    angle = math.atan2(x, z) + math.acos(np.clip(co, -1, 1))
    arm = turn_about(a, Y, angle)
    start = arm[:3, :3] @ p + arm[:3, 3]
    u, w = (q - p) / reach, (end - start) / reach
    normal = np.cross(u, w)
    sine = np.linalg.norm(normal)
    rotation = turn(normal / sine, math.atan2(sine, u @ w)) if sine > 1e-10 else np.eye(3)
    drag = np.eye(4)
    drag[:3, :3], drag[:3, 3] = rotation, start - rotation @ p
    moved.update({"axle1.pitman": arm, "axle1.drag": drag})
