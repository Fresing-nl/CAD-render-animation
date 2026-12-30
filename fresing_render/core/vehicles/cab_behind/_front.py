"""Common fixings for the front service parts. Dimensions in metres."""
from functools import lru_cache, partial

from .. import kit
from ..cab_room import Inner
from ..spec import Field, Option


def groups(slot, make, asks):
    finishes = Field("finish", "Metal finish", (Option("usual", "As supplied"), Option("body", "Cab colour"),
                                               Option("blackpaint", "Black"), Option("stainless", "Stainless steel")))
    return tuple(Inner(slot + "_" + key, label, partial(make, grade=i), weight=4-i, slot=slot,
                       fields=(finishes,), asks=asks)
                 for i, (key, label) in enumerate((("work", "Work truck"), ("comfort", "Comfort"), ("show", "Show truck"))))


def finish(v, grade):
    return ("chassis", "alu_paint", "chrome")[grade] if v.finish == "usual" else v.finish


@lru_cache(128)
def _blank(size, radius):
    return kit.rbox("", "", size, r=radius, seg=1)


@lru_cache(64)
def _turned(radius, length, sides):
    bevel = min(.0015, length / 4, radius / 5)
    return kit.revolve("", "", [(0, 0), (radius, 0), (radius, length - bevel),
                                (radius - bevel, length), (0, length)], sides, "x")


class Assembly:
    def __init__(self):
        self.parts = []
        self.doors = {}

    def add(self, blank, name, mat, at, node):
        p = blank.moved(t=at, name=name, node=node)
        p.mat = mat
        self.parts.append(p)

    def box(self, name, mat, at, size, radius=.003, node="body"):
        self.add(_blank(size, radius), name, mat, at, node)

    def boss(self, name, mat, at, radius, length, sides=18, node="body"):
        """Turned along x, starting at its mounting face."""
        self.add(_turned(radius, length, sides), name, mat, at, node)

    def bolt(self, at, node="body"):
        x, y, z = at
        self.boss("CUP WASHER", "steel", at, .010, .002, 12, node)
        self.boss("HEX BOLT", "zinc", (x+.002, y, z), .0075, .006, 6, node)

    def line(self, name, mat, path, radius, node="body", smooth=3):
        self.parts.append(kit.tube(name, mat, path, radius, 10, spline=smooth, node=node))

    def model(self):
        return kit.Model(self.parts, doors=self.doors)
