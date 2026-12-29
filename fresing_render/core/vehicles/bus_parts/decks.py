"""The sides of a bus with two decks (task 0888d): the painted belt between the decks, on a coach black round the front down to a curve, the grille beside the engine.
Drawn like every bay (``sides.py``), which hands over to this file."""
from __future__ import annotations

import numpy as np

from ..bus_kit import SKIRT, LOW, Tile, box, circle, cross, m3, rounded
from ..van_kit import through
from ._kit import flat

SWOOP = .150                            # metres the black's rear edge comes forward on its way down


def belt(v) -> bool:
    """Is this bay the panel between the decks?"""
    return v.decks > 1 and v.z0 > v.skirt + .5 and v.z1 < v.upper_z + 1.0


def rounded_to(points, r, n):
    return rounded(points, r, n)


def black(v):
    """The black round a coach's front in this bay: an outline, None = none here."""
    if v.fore <= .005:
        return None
    x, z0, z1 = -v.fore, v.z0, v.z1
    n = v.pick(8, 4, 1)
    edge = through([(x + SWOOP, z0), (x + .62 * SWOOP, z0 + .30 * (z1 - z0)), (x + .22 * SWOOP, z0 + .68 * (z1 - z0)), (x, z1 - .02)], .04) if v.near else [(x + SWOOP, z0), (x, z1)]
    whole = cross(rounded([(.5, z0), (.5, z1 + .3), (x, z1 + .3), *map(tuple, np.asarray(edge)[::-1])], [0] * (3 + len(edge)), 1)) ^ cross(box(0, -v.length, z0, z1, 0, 1))
    if whole.is_empty():
        return None
    if v.near and v.fore < v.length:                                   # a wide soft corner where the paint meets the upper panes
        r, m = .13, 2 * n + 2
        a = np.linspace(0, np.pi / 2, m)
        c = [(x - .004, z1), *[(x - r + r * np.cos(t), z1 - r + r * np.sin(t)) for t in a], (x - r, z1)]
        whole = (whole + cross(c)) ^ cross(box(0, -v.length, z0, z1, 0, 1))
    return whole


def between(v):
    """The belt: on a coach one long sheet, on a city bus panels as long as the bays; the wall inside beside the seats of the upper deck."""
    b, L = Tile(v), v.length
    b.behind(0, -L, v.z0 - .02, v.z1 + .02)
    k = black(v)
    hole = [] if k is None else [k]
    whole = cross(box(0, -L, v.z0, v.z1, 0, 1))
    if k is not None:
        b.sheet("BELT BLACK", "gloss", max(k.to_polygons(), key=len), 0, gap=0 if v.fore > L else .004, lip=v.fore <= L)
    if k is None or not (whole - k).is_empty():
        b.sheet("BELT PANEL", "body", box(0, -L, v.z0 + .003, v.z1 - .003, 0, 1), 0, hole, gap=0 if v.build == "coach" else .005, lip=v.build != "coach" or k is not None, bow=.0012)
    b.inner("LINING", "interior", 0, -L, v.upper_z, v.z1)
    return b.done()


def grille(b, v):
    """The side panel beside the engine: a field of slats the bus breathes through. Its sheet, with what lies under it."""
    L, near = v.length, b.near
    x0, x1 = -.10, -L + .10
    z0, z1 = LOW + .055, v.z1 - .09
    o = box(x0, x1, z0, z1, .035)
    b.behind(0, -L, LOW - .02, v.z1 + .02, [o])
    b.sheet("SKIRT PANEL", "body" if v.build == "coach" else SKIRT, box(0, -L, v.z0, LOW, 0, 1), low=True, bow=.0008)
    b.sheet("SIDE PANEL", "body", box(0, -L, LOW, v.z1, 0, 1), 0, [o])
    b.sheet("ENGINE GRILLE", "dark", o, -.050, gap=0, lip=False)
    if near:
        b.ring("ENGINE GRILLE", "body", o, [(-.047, -.010), (.002, -.010), (.003, -.004), (-.002, .002), (-.047, .002)], n=0)
        n = v.pick(12, 7, 0)
        c = cross(o).offset(-.006, m3.JoinType.Miter, 2.0)
        for k in range(n):
            z = z0 + .035 + (z1 - z0 - .07) * k / (n - 1)
            hit = (c ^ cross(box(5, -5, z - .003, z + .003, 0, 1))).bounds()
            b.strip("ENGINE GRILLE", "body", [(hit[2], z), (hit[0], z)], [(-.044, .022), (-.041, .025), (-.004, -.010), (-.007, -.014)])
    b.add(flat("FLOOR", "grey", [(0, .60, v.floor_z), (-L, .60, v.floor_z), (-L, v.half - .03, v.floor_z), (0, v.half - .03, v.floor_z)][::-1]))
    b.inner("LINING", "interior", 0, -L, v.floor_z, v.z1)
    if v.close:
        b.sheet("FLAP LOCK", "black", circle(-L / 2, v.z1 - .045, .012, 14), .002, gap=0, r=.001, depth=.003)
    return b.done()
