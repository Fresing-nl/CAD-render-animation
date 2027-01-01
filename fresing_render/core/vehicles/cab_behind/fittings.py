"""Small hardware common to the door, head and entry assemblies (1017c2)."""
from dataclasses import replace

import numpy as np

from ..cab_room import Inner
from ..kit import tube, part
from ..spec import Field, Option


def families(slot, draw, asks, moving=None):
    finish = Field("finish", "Metal finish", (Option("usual", "As supplied"), Option("body", "Cab colour"),
                                             Option("blackpaint", "Black"), Option("stainless", "Stainless steel")))
    return tuple(Inner(slot + "_" + style, label, draw, slot=slot, weight=weight, asks=asks, fields=(finish,), moving=moving or {})
                 for style, label, weight in (("work", "Work truck", 3), ("comfort", "Comfort", 2), ("show", "Show truck", 1)))


def materials(v):
    style = v._module.id.split("_")[-1]
    metal = {"work": "galv", "comfort": "greypaint", "show": "body"}[style] if v.finish == "usual" else v.finish
    return style, metal, "chrome" if style == "show" else "alu"


def fastener(parts, name, at, direction):
    """Flat washer and hex head. The fixing face is at 'at'."""
    d = np.array(direction, float)
    parts.append(tube(name + " WASHER", "steel", [at, at + d * .0014], .009, 10))
    parts.append(tube(name + " BOLT", "zinc", [at + d * .0014, at + d * .0054], .0065, 6))


def fitted(parts, grid, axis):
    """Form on the measured pressing. Apply the same offset to hardware and its fixing points."""
    xs, ys, h = map(np.asarray, grid)
    points = np.concatenate([p.V for p in parts])
    x, y = points[:, 0], np.abs(points[:, 1]) if axis == 2 else points[:, 2]

    def cell(a, u):
        i = np.clip(np.searchsorted(a, u) - 1, 0, len(a) - 2)
        return i, np.clip((u - a[i]) / (a[i + 1] - a[i]), 0, 1)
    i, u = cell(xs, x)
    j, w = cell(ys, y)
    points[:, axis] += ((1 - u) * ((1 - w) * h[i, j] + w * h[i, j + 1]) +
                        u * ((1 - w) * h[i + 1, j] + w * h[i + 1, j + 1]))
    out, start = [], 0
    for p in parts:
        stop = start + len(p.V)
        if p.name.endswith((" BOLT", " WASHER", " SPINDLE", " PULLEY")):
            # Do not bend circular fittings with the stamping.
            delta = np.zeros(3)
            delta[axis] = np.mean(points[start:stop, axis] - p.V[:, axis])
            q = p.moved(t=delta)
        else:
            q = part(p.name, p.mat, points[start:stop], p.T, 35, p.node)
        out.append(replace(q, lamp=p.lamp))
        start = stop
    return out


def middle(parts, name):
    v = next(p.V for p in parts if p.name == name)
    return tuple((v.max(0) + v.min(0)) / 2)
