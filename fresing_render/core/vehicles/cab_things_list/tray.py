"""Divided tray."""
from math import cos, sin

from .. import kit
from . import Thing
from ._draw import binding, mm, screw


def draw(d):
    d.box("TRAY BED", "black", (119, 264, 6), (0, 0, 3), 2)
    for s in (-1, 1):
        d.box("END WALL", d.tint, (116, 2.4, 23), (0, s*130, 13), 1)
        d.box("TRAY RIM", d.tint, (2.4, 259, 23), (s*57, 0, 13), 1)
    d.box("DIVIDER", "grey", (112, 3, 18), (0, 46, 14))
    # The textured centre stays sealed. A ring of the same near-black finish
    # takes dirt through the cab shader, leaving a cup mark as the cab ages.
    d.pipe("CUP REST", "vinyl", [(0, -62, 6), (0, -62, 6.84)], 39, 32)
    for i, count in ((0, 24), (28, 12)):
        a = [j*.147 for j in range(i, i+count)]
        outer = [(32*cos(t), -62+32*sin(t)) for t in a]
        inner = [((30+.5*sin(9*t))*cos(t), -62+(30+.5*sin(9*t))*sin(t)) for t in reversed(a)]
        d.parts.append(kit.plate("CUP STAIN", "bellows", mm(outer+inner), kit.TOP, .00682, .00687))
    for j in range(8):
        d.box("ANTI SLIP RIB", "seat", (2, 55, 1), (-42+12*j, 7, 6), .8, 1)
    binding(d, "ROLLED LIP", "grey", 115, 259, 24, 6, 1.35)
    for y in (-117, 117):
        screw(d, (0, y, 6), (0, 0, 1), 3)
    for i in range(3):
        d.lathe("COIN", "brass" if i%2 else "steel", [(0, 6), (11, 6), (11, 7.6), (0, 7.6)], (-26+i*24, 87, 0))


THING = Thing("Divided tray", "dash console bunk", (124, 272, 29), draw)
