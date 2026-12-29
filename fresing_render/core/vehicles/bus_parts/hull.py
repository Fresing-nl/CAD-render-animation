"""A bus from far away (task 0888a): one box a body, painted with this bus's own windows, doors and wheels. Nothing to make better per type."""
from __future__ import annotations

from ..bus_frame import Shape
from ..kit import Model
from ._kit import Bench, rbox, revolve


def hull(v):
    """Only its box and what its sides are painted like from far away: ``outline`` = the glass of the door side."""
    b, L, h = Bench(v), v.length, v.half
    z0, z1 = v.skirt, v.roof_z + v.fairing
    look = [rbox("HULL", "body", (L, 2 * h, z1 - z0), (-L / 2, 0, (z0 + z1) / 2), 0, 0)]
    for x0, x1, a, c, mat in v.outline:
        look.append(rbox("HULL GLASS", mat, (x0 - x1 - .02, 2 * h + .02, c - a), ((x0 + x1) / 2, 0, (a + c) / 2), 0, 0))
    for x, r, rim in v.wheels:
        for s in (1, -1):
            look += [revolve("HULL WHEEL", mat, [(0, s * (h + d)), (q, s * (h + d)), (q, 0)], 24).moved(t=(x, 0, r)) for mat, q, d in (("black", r + .10, .012), ("rubber", r, .014), ("alu", rim, .016))]
    for on, x in zip(v.ends, (0, -L)):
        for _z0, z, lo, hi in v.bands[1:] if on else ():
            look.append(rbox("HULL GLASS", "glass", (.02, 2 * h - .20, z - .10 - lo), (x, 0, (z - .10 + lo) / 2), 0, 0))
    look.append(rbox("HULL SKIRT", "black", (L + .01, 2 * h + .01, .05), (-L / 2, 0, z0 + .02), 0, 0))
    return Model([], boxes=[((L, 2 * h, z1 - z0), (-L / 2, 0, (z0 + z1) / 2))], look=look)


MODULE = Shape("hull", "From far away", hull, asks=("length", "half", "skirt", "edge", "roof_z", "fairing", "bands", "outline", "wheels", "ends"))
