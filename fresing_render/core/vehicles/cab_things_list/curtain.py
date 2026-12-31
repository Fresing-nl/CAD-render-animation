"""Short gathered curtain."""
import numpy as np

from . import Thing
from ._draw import folded, finish, stitch


def draw(d):
    d.pipe("CURTAIN ROD", "steel", [(0, -109, 174), (0, 109, 174)], 3)
    def pleats(u, v):
        loose = 1-.34*np.exp(-((v-.35)*5)**2)
        return (13*np.cos(18*np.pi*u)*loose, (u-.5)*208*loose, 9+158*v+3*np.cos(u*18*np.pi)*(1-v))
    # Preserve the nine pleats and line the hems up with their edges.
    width, height = (37, 4) if d.crowded else (64, 8)
    folded(d, "GATHERED CLOTH", finish("cab_velour", "wear_red"), width, height, pleats, 1.4)
    for v, mat in ((0, "cab_honey"), (.034, d.tint)):
        d.pipe("HEM", mat, np.stack(pleats(np.linspace(0, 1, width), v), -1), 1.2, 5)
    for j in range(9):
        d.lathe("RUNNER", "brass", [(3.3, -1), (6, -1), (6, 1), (3.3, 1)], (0, (j-4)*23, 174), "y", True, 9)
        d.pipe("CURTAIN HOOK", "steel", [(0, (j-4)*23, 170), (-12, (j-4)*23, 163)], 1)
    d.box("TIE BACK", d.tint, (25, 150, 17), (0, 0, 65), 7)
    stitch(d, (-12.5,-63,68), (-12.5,63,68))


THING = Thing("Short gathered curtain", "pillar header visor", (56, 227, 180), draw)
