import numpy as np
from ..kit import Door
from ._shift import selector
from .driver_controls import mm, rod


def draw(ps, doors, v):
    x, y, z = v._got.get("column_at", (320, 390*v.hand, 400))
    pivot = np.array((x, y-39*v.hand, z))
    doors["selector"] = Door(tuple(mm(pivot)), "x", -v.hand*12)
    ps.append(rod("STALK SOCKET", "black", [(x, y, z), pivot], 18, 18))
    ps.append(rod("GEAR STALK", "grey", [pivot, pivot+(-26, -v.hand*76, -31), pivot+(-44, -v.hand*145, -31)],
                  9, 16, "selector"))
    ps.append(rod("SELECTOR GRIP", v.material, [pivot+(-44, -v.hand*k, -31) for k in (89, 165)], 18, 20, "selector"))


MODULE = selector("stalk_shift", "Column selector", draw)
