"""Common fixings, material choices and measuring tools for the cab finish."""

from functools import partial

import numpy as np

from .. import kit
from ..cab_room import Inner
from ..spec import Field, Option


def finishes(slot, make, labels, asks=(), colours=("grey", "trim", "brass"), moving=None):
    """Three independent families per slot. The seam or inlay can also be ordered separately."""
    names = {
        "grey": "Graphite",
        "trim": "Stone",
        "brass": "Brass",
        "alu": "Aluminium",
        "wood": "Wood",
        "dark": "Charcoal",
        "wear_red": "Red",
        "wear_blue": "Blue",
        "headliner": "Ivory",
    }
    out = []
    for i, (style, label, colour) in enumerate(zip(("work", "comfort", "show"), labels, colours)):
        options = tuple(Option(c, names[c]) for c in dict.fromkeys((colour, *colours, "wear_red", "wear_blue")))
        out.append(
            Inner(
                f"{style}_{slot}",
                f"{style.title()} – {label}",
                partial(make, style=style),
                slot=f"in_{slot}",
                asks=asks,
                weight=3 - i,
                moving=moving or {},
                fields=(Field("accent", "Trim colour", options),),
            )
        )
    return tuple(out)


def screw(name, x, y, z, down=False):
    """Flanged Torx head with a dark socket. z is the bearing face."""
    d = -1 if down else 1
    return [
        kit.tube(name, "steel", [(x, y, z), (x, y, z + d * 0.003)], 0.006, 12),
        kit.tube(name + " SOCKET", "dark", [(x, y, z + d * 0.003), (x, y, z + d * 0.0033)], 0.0025, 6),
    ]


def surface(grid):
    """Bilinear interpolation on the survey grid. Positive and negative y have the same crown."""
    grid = np.asarray(grid)
    xs, ys, z = grid[:, 0, 0], grid[0, :, 1], grid[:, :, 2]

    def at(x, y):
        u = np.interp(x, xs, np.arange(len(xs)))
        v = np.interp(np.abs(y), ys, np.arange(len(ys)))
        i, j = (np.minimum(u.astype(int), len(xs) - 2), np.minimum(v.astype(int), len(ys) - 2))
        a, b = u - i, v - j
        return (1 - a) * ((1 - b) * z[i, j] + b * z[i, j + 1]) + a * ((1 - b) * z[i + 1, j] + b * z[i + 1, j + 1])

    return at


def sheet(name, mat, shape, point):
    vertices, faces, _ = kit.box_cage(*shape, point)
    return kit.part(name, mat, vertices, kit.tris(faces))
