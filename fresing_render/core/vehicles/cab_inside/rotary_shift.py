from ..kit import Door
from ._shift import selector
from .driver_controls import box, disc, legend, mm


def draw(ps, doors, v):
    x, y, z = v._got.get("dial_at", (190, 70*v.hand, 315))
    depth = v._got.get("dial_depth", 320)
    doors["selector"] = Door(tuple(mm((x, y, z))), "x", 60)
    ps.append(box("SELECTOR BRACKET", "black", (x+depth/2, y, z), (depth, 95, 96), 10, 3))
    ps.append(disc("DIAL BEZEL", "rim", (x, y, z), 38, 6, n=36))
    ps.append(disc("SELECTOR GRIP", v.material, (x-18, y, z), 32.5, 35, "selector", 40))
    ps.append(box("SELECTOR INDEX", "plate_white", (x-36, y, z+22), (2, 4, 12), node="selector"))
    ps.append(legend("GEARS", (x-1, y, z+41), "R N D", 9))


MODULE = selector("rotary_shift", "Dash rotary", draw)
