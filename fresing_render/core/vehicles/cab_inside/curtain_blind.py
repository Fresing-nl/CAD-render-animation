"""Full detail · Rear blind."""
import numpy as np
from ..kit import Model, rbox, tube
from ..looks.cab_materials import Choice
from ._sewn import panel
from ._furniture import fitting


def make(v):
    x = .102-v.deep
    out = [tube("ROLLER BLIND", "grey", [(x, y, -.072) for y in (-.43, .43)], .028, 18),
           rbox("BLIND WEIGHT", "alu", (.018, .808, .018), (x, 0, -.49), .006, 2)]
    out.extend(panel("REAR SHADE", Choice(v.material, "piping"), (.8, .42),
                     lambda u, w: np.stack((0*u+x, u-.40, w-.49), -1), depth=.006, repeat=(.37, .38)))
    return Model(out)


MODULE = fitting("curtain_blind", "Rear blind", "in_curtains", make, "cab_plain")
