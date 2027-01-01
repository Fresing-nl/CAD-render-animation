"""Formed headlining, trimmed at the brow. The central strip carries the lamp fasteners."""

import itertools
import math

import numpy as np

from .. import kit
from ..kit import Model, tube
from ._trim import finishes, sheet, surface


def make(v, style):
    height = surface(v.canopy)
    start, end = v.canopy[0][0][0], v.canopy[-1][0][0]
    half = min(0.84, v.wide / 2 - 0.045)
    out = []
    # Short bays at the ends. Lap joints over the bows, with the binding proud of the cloth.
    n = max(2, round((end - start) / 0.43))
    cuts = np.linspace(start, end, n + 1)
    mat = {"work": "trim", "comfort": "headliner", "show": "rail_linen"}[style]
    for i, (a, b) in enumerate(itertools.pairwise(cuts)):
        xs = np.linspace(a + 0.002, b - 0.002, 13)
        ys = np.linspace(-half, half, 49)
        z = height(xs[:, None], ys)

        # Depress the face into the foam along the two families of diamond seams.
        def point(j, k, face, xs=xs, ys=ys, z=z):
            x, y = xs[j], ys[k]
            gap = 0.003 if face else 0.019
            if not face and style == "show":
                gap += 0.008 * abs(math.sin((x + y) * 22) * math.sin((x - y) * 22))
            return x, y, z[j, k] - gap

        out.append(sheet(f"HEADLINING BAY {i + 1}", mat, (len(xs), len(ys), 2), point))
        if i:
            out.append(tube(f"ROOF BINDING {i}", v.accent, [(a, y, h - 0.016) for y, h in zip(ys, height(a, ys))], 0.004, 8))
        for sign in (-1, 1):
            y = sign * (half - 0.029)
            x = (a + b) / 2
            top = height(x, y)
            out.append(tube("ROOF BUTTON", v.accent, [(x, y, top - 0.026), (x, y, top - 0.007)], 0.009, 12))
    for sign in (-1, 1):
        for offset in (0, 0.036) if style == "show" else (0,):
            y = sign * (half - 0.006 - offset)
            out.append(tube("HEADLINING EDGE", v.accent, [(x, y, height(x, y) - 0.019) for x in np.linspace(start, end, 38)], 0.005, 8))
    from ..cab_behind.roof import opening
    cut = kit.cutter(opening(*v.vent), kit.TOP, -1., 1.)()
    for i, p in enumerate(out):
        if not p.name.startswith(("HEADLINING BAY", "ROOF BINDING")):
            continue
        if abs(p.V[:, 0].mean()-v.vent[0]) < v.vent[1]/2+np.ptp(p.V[:, 0])/2:
            out[i] = kit.solid(p.name, p.mat, kit.manifold(p)-cut)
    return Model(out)


MODULES = finishes("roof", make, ("formed liner", "padded liner", "quilted liner"), ("canopy", "vent"), ("grey", "trim", "brass"))
