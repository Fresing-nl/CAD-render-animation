"""What the plain machine modules are drawn with (task 0891a): ``Bench`` of the trucks' modules and a few bodies."""
from __future__ import annotations

import math

import numpy as np

from ..chassis._kit import Bench, arc, markers                                       # noqa: F401
from ..kit import FRONT, SIDE, TOP, Model, bar, circle, cross, m3, plate, prism, rbox, rect, revolve, rounded, solid, tube          # noqa: F401
from ..machine_arm import Line, Move, Node, Put, Ram, Rig, angle_xz, hose, linked, over                            # noqa: F401
from ..machine_frame import Arm, Body, Coupler, Drive, Extra, Legs, Mount, Place, Run, Shape, Thing, Thumb, TiltHead, Tool, Under, Weight        # noqa: F401
from ..machines import bent, block                                                    # noqa: F401
from ..spec import Field, Number, Option                                              # noqa: F401


def yes(i, label, a="No", b="Yes"):
    return Field(i, label, (Option("no", a, 2), Option("yes", b, 1)))


def cast(v, name, mat, cut, r=.03, holes=()):
    """A body out of its views [(outline, frame, from, to)], its edges round at the two better levels; ``holes`` = solids cut out of it."""
    r = r if v.near else 0.0
    M = None
    for o, frame, a, b in cut:
        c = cross(o if v.near else np.asarray(o))
        p = prism(c.offset(-r, m3.JoinType.Miter, 4.0) if r else c.simplify(.01), frame, a + r, b - r)
        M = p if M is None else M ^ p
    if r:
        M = M.minkowski_sum(m3.Manifold.sphere(r, v.pick(16, 10, 6))).simplify(.0006)
    for h in holes:
        M = M - h
    return solid(name, mat, M, 38)


def arch(x, z, r, half, wide, n=28):
    """The room for a pair of wheels: solids to cut away, from ``half`` outwards."""
    c = cross(circle(x, z, r, n))
    return [prism(c, SIDE, half, half + wide), prism(c, SIDE, -half - wide, -half)]


def slab(v, name, mat, outline, half, y=0.0, bevel=.004, holes=()):
    """A plate standing along the machine, ``half`` thick to each side of ``y``."""
    return plate(name, mat, outline, SIDE, y - half, y + half, bevel if v.near else 0.0, holes=[circle(*h, 24) for h in holes] if v.near else ())


def box_tube(v, name, mat, x0, x1, high, wide, wall, r=.02):
    """A hollow beam along x, its middle at y = z = 0."""
    o = rounded([(-wide / 2, -high / 2), (wide / 2, -high / 2), (wide / 2, high / 2), (-wide / 2, high / 2)], r, v.pick(5, 3, 1)) if v.near else np.array([(-wide / 2, -high / 2), (wide / 2, -high / 2), (wide / 2, high / 2), (-wide / 2, high / 2)])
    c = cross(o)
    return solid(name, mat, prism(c - c.offset(-wall, m3.JoinType.Miter, 4.0), FRONT, x0, x1), 40)


def pinned(v, name, at, half, r, mat="castiron"):
    """A pin along y."""
    x, y, z = at
    return tube(name, mat, [(x, y - half, z), (x, y + half, z)], r, v.pick(20, 14, 6))


def back_of(v) -> float:
    """How far a tool reaches behind its x = 0 (the forks' front face): the shank and its hooks. What holds it ends there."""
    return .03 + .045 * tool_scale(v)


def hooks_at(v) -> tuple:
    """Where a tool's hooks grip what holds it: (to each side of the middle, the lower one's height, the upper one's)."""
    s = tool_scale(v)
    return .28 * s, .12 * s, .42 * s


def tool_scale(v) -> float:
    return max(.75, min(2.6, (v.lifts / 3.5) ** .45))


def frame_of(v) -> tuple:
    """(rear, front, half width) of the driver's place."""
    (x, y), (l, w) = v.seat, v.room
    return x - l / 2, x + l / 2, w / 2, y
