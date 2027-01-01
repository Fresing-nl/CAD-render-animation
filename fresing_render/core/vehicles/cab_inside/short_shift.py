from ..kit import Door
from ._shift import selector
from .driver_controls import box, rod


def draw(ps, doors, v):
    ps.extend([box("SHIFT PLINTH", "black", (66, 0, 85), (165, 130, 170), 18, 3),
               box("SHIFT PLATE", "rim", (66, 0, 171), (146, 111, 8), 3),
               box("SHIFT SLOT", "dark", (66, 0, 175), (96, 30, 6), 3),
               rod("SELECTOR LINK", "steel", [(66, 0, 165), (66, 0, 303)], 12, 20, "selector"),
               box("SELECTOR GRIP", v.material, (62, 0, 306), (88, 59, 58), 25, 4, "selector"),
               box("THUMB RELEASE", "bezel", (64, -v.hand*29, 306), (46, 9, 24), 4, 3, "selector")])
    doors["selector"] = Door((.066, 0, .17), "y", 15)


MODULE = selector("short_shift", "Short console lever", draw)
