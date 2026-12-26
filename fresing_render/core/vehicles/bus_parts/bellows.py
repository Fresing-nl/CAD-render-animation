"""The joint of a bus that bends (task 0888a, plain): its bellows and its turntable."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Shape
from ._kit import Bench, loft, rbox, revolve


def ring(half, z0, z1, r, n):
    """A round-cornered outline across the bus: (y, z), anticlockwise seen from behind."""
    out = []
    for cy, cz, a0 in ((half - r, z0 + r, 270), (half - r, z1 - r, 0), (-half + r, z1 - r, 90), (-half + r, z0 + r, 180)):
        out += [(cy + r * np.cos(t), cz + r * np.sin(t)) for t in np.radians(np.linspace(a0, a0 + 90, n))]
    return out[::-1]


def bellows(v):
    """Folds of rubber round the joint, outside and inside. x = 0 the joint's middle."""
    b, L = Bench(v), v.length
    n = v.pick(16, 10, 3)
    for name, mat, half, z0, z1, d in (("BELLOWS", "rubber", v.half - .06, v.skirt + .10, v.roof_z - .05, .07), ("BELLOWS INSIDE", "grey", .85, v.floor_z + .02, v.floor_z + v.ceiling - .12, -.05))[:2 if b.near else 1]:
        outline = np.array(ring(half, z0, z1, .22, v.pick(6, 4, 2)))
        mid = np.array([0, (z0 + z1) / 2])
        rings = []
        for k in range(2 * n + 1):
            x = L / 2 - L * k / (2 * n)
            s = 1 - (d / half if k % 2 else 0)
            q = (outline - mid) * s + mid
            rings.append(np.column_stack([np.full(len(q), x), q]))
        b.add(loft(name, mat, rings, 20) if d > 0 else turned(loft(name, mat, rings, 20)))
    b.boxes = [((L, 2 * v.half - .14, v.roof_z - v.skirt - .2), (0, 0, (v.roof_z + v.skirt) / 2))]
    return b.done()


def turned(p):
    """Seen from inside."""
    p.T, p.N = p.T[:, ::-1], -p.N
    return p


def turntable(v):
    b, z = Bench(v), v.floor_z
    b.add(revolve("TURNTABLE FLOOR", "trim", [(0, .004), (.68, .004), (.70, -.02), (.70, -.06), (0, -.06)], v.pick(48, 24, 8), "z").moved(t=(0, 0, z)), rbox("JOINT FRAME", "chassis", (v.length + .5, .9, .12), (0, 0, z - .14), .02 if v.close else 0, 1 if v.close else 0))
    return b.done()


MODULES = (Shape("bellows", "Bellows", bellows, asks=("length", "half", "skirt", "roof_z", "floor_z", "ceiling")), Shape("turntable", "Turntable", turntable, asks=("length", "floor_z")))
