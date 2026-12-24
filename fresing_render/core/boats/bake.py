"""A boat's shape as plain arrays (task 0837c1; no Blender needed but its math module)."""
from __future__ import annotations

import numpy as np

from ..vehicles import kit
from . import looks, spec

NEAR, LIGHT, FAR = 80000, 8000, 400


def model(sp: dict, level: str = "near"):
    """The design's shape, "near" or "light"."""
    with kit.at_level(level):
        return spec.design_of(sp).make(sp, level)


def arrays(parts) -> tuple:
    """Parts as one mesh -> ({"V", "N", "T", "mat", "lamp"}, the lamps' faces' names)."""
    n, T = 0, []
    for p in parts:
        T.append(p.T + n)
        n += len(p.V)
    count = [len(p.T) for p in parts]
    names = sorted({p.lamp for p in parts if p.lamp})
    return {"V": np.concatenate([p.V for p in parts]).astype("f4"), "N": np.concatenate([p.N for p in parts]).astype("f4"), "T": np.concatenate(T).astype("i4"),
            "mat": np.repeat([looks.KEYS.index(p.mat) for p in parts], count).astype("i2"),
            "lamp": np.repeat([names.index(p.lamp) + 1 if p.lamp else 0 for p in parts], count).astype("i2")}, names


def triangles(m) -> int:
    return sum(len(p.T) for p in m.parts)
