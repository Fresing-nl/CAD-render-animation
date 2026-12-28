"""The engine's air at the side (task 0888c): slats in the last bay before the rear, as every bus with its engine at the back has them."""
from __future__ import annotations

from ..bus_frame import Side
from ..bus_kit import Tile, box
from ._kit import rbox
from .sides import BAY


RISE = .10                                                                           # metres the lower edge comes up from the last axle to the rear: a bus must get off a ferry


def louvre(v):
    """A panel with a field of slats, its lower edge rising to the rear; a bay too short for slats has only the edge."""
    b, L = Tile(v), v.length
    wide = min(.86, L - .22)
    c, z0, z1 = -L / 2, v.z0 + .34, min(v.z1 - .09, v.z0 + .92)
    hole = box(c + wide / 2, c - wide / 2, z0, z1, .035) if wide > .30 else None
    b.behind(0, -L, v.z0 + .12, v.z1 + .02, [hole] if hole is not None else [])
    b.sheet("SIDE PANEL", "body", [(-L, v.z0 + RISE), (0, v.z0), (0, v.z1), (-L, v.z1)], 0, [hole] if hole is not None else [], low=True, bow=.0014)
    b.inner("LINING", "interior", 0, -L, v.floor_z, v.z1)
    b.add(rbox("FLOOR", "grey", (L, .62, .03), (-L / 2, v.half - .36, v.floor_z - .015), 0, 0))
    if hole is None:
        return b.done()
    if not b.near:
        b.sheet("SIDE GRILLE", "dark", hole, lip=False)
        return b.done()
    b.sheet("SIDE GRILLE", "dark", hole, -.075, gap=0, lip=False)                             # what lies behind the slats
    b.ring("GRILLE FRAME", "body", hole, [(-.075, 0), (.0008, 0), (.0032, -.004), (.0032, -.011), (.0005, -.014)], n=0)
    n = max(4, round((z1 - z0) / .062))
    h = (z1 - z0) / n
    for k in range(n):                                                                         # each slat leans out and down: the rain stays out
        z = z0 + h * (k + .5)
        b.strip("GRILLE SLAT", "body", [(c + wide / 2 - .004, z), (c - wide / 2 + .004, z)], [(-.045, .50 * h), (-.040, .56 * h), (.0005, -.10 * h), (.0025, -.26 * h), (.0005, -.33 * h), (-.004, -.30 * h)])
    if v.close:
        for x in (c + wide / 2 - .05, c - wide / 2 + .05):
            b.sheet("FLAP LOCK", "black", box(x + .013, x - .013, z0 - .075, z0 - .049, .012), .002, gap=0, r=.001, depth=.003)
    if L > .9:
        b.lamp("SIDE MARKER", "side.L", "side_marker", (.095, .016, .032), (-.16, v.half + .001, v.z0 + .19), (0, 1, 0), .005, "reflex_amber")
    return b.done()


MODULES = (Side("louvre", "Slats for the engine's air", louvre, asks=BAY),)
