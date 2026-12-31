"""Trim panels cut back to the door and window reveals, including the crew doors."""

import itertools

import numpy as np

from ..kit import Model, rbox, tube
from ._trim import finishes, sheet, surface


def make(v, style):
    wall = surface([[(x, z, y) for z, y in section] for x, section in v.skin])
    out = []
    holes = []
    for _, loop in v.openings:
        x, z = np.transpose(loop)
        holes.append((x.min() - 0.012, x.max() + 0.012, z.min() - 0.012, z.max() + 0.012))
    # Work in bands. A quarter glass cuts only its own band, leaving a broad kick panel below.
    top = min(v.high - 0.08, max(d for a, b, c, d in holes) + 0.18)
    levels = sorted({0.015, top, *(k for a, b, c, d in holes for k in (c, d) if 0.015 < k < top)})
    last = v.skin[-1][0]
    mat = {"work": "interior", "comfort": "trim", "show": "rail_linen"}[style]
    count = 0

    def panel(x0, x1, z0, z1):
        nonlocal count
        if x1 - x0 < 0.028 or z1 - z0 < 0.032:
            return
        xs = np.linspace(x0 + 0.002, x1 - 0.002, 9)
        zs = np.linspace(z0 + 0.002, z1 - 0.002, 9)
        y = np.minimum(wall(xs[:, None], zs), v.wide / 2) - 0.009
        if y.min() < 0.80:
            return
        count += 1
        face = []
        name = f"SIDE TRIM {count}"
        face.append(sheet(name, mat, (9, 2, 9), lambda i, j, k: (xs[i], y[i, k] - 0.013 * (1 - j), zs[k])))
        face.append(tube(name + " SEAM", v.accent, [(x, yy - 0.013, zs[0] + 0.012) for x, yy in zip(xs, y[:, 0])], 0.0024, 6))
        for i, k in ((1, 1), (7, 7)):
            yy = y[i, k] - 0.013
            face.append(tube(name + " CLIP", "bezel", [(xs[i], yy - 0.002, zs[k]), (xs[i], yy + 0.021, zs[k])], 0.006, 10))
        if x1 - x0 > 0.16 and z1 - z0 > 0.14:
            x, z = xs[4], zs[4]
            yy = y[4, 4] - 0.013
            face.append(rbox(name + " OUTLET", "black", (0.116, 0.009, 0.074), (x, yy - 0.002, z), 0.004, 1))
            for k in range(-2, 3):
                face.append(rbox(name + " VANE", v.accent, (0.096, 0.005, 0.004), (x, yy - 0.008, z + k * 0.011), 0.001, 1))
        out.extend(p.moved(name=p.name + " LEFT") for p in face)
        out.extend(p.mirrored(name=p.name + " RIGHT") for p in face)

    for low, high in itertools.pairwise(levels):
        start = v.skin[0][0]
        for a, b, c, d in sorted(holes):
            if low < d and high > c:
                panel(start, min(a, last), low, high)
                start = max(start, b)
        panel(start, last, low, high)
    return Model(out)


MODULES = finishes("linings", make, ("kick panels", "padded panels", "contrast seams"), ("skin", "openings"), ("grey", "wood", "brass"))
