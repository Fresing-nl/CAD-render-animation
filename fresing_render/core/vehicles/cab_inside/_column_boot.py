"""Tapered folds on a rectangular fixing plate."""
from .driver_controls import box, mm, rod
from ..cab_room import loft
from .. import kit


def draw(ps, start, end, mat):
    ps.append(rod("BOOT CORE", "chassis", [start, end], 23))
    ps.append(box("BOOT FLANGE", "black", end, (170, 155, 9), 4))
    mid = start*.28 + end*.72
    rings = []
    for i in range(13):
        t = i/12
        w = 71 - 23.5*t - 8*(i % 2)
        c = end*(1-t) + mid*t
        rings.append(mm([c + (x, y, 0) for x, y in kit.rect(-w-5, -w, w+5, w, 9, 3)]))
    ps.append(kit.true_sides(loft("COLUMN BOOT", mat, rings)))
