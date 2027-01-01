"""Full detail · Waisted mattress."""
import numpy as np
from ..kit import Model, tube
from ..looks.cab_materials import Choice
from ._sewn import panel
from ._trim import sheet
from ._bed import bedding
from ._furniture import fitting


def make(v):
    out = []
    # Carry every layer, including the binding, around the same radiused waist.
    def front(y):
        t = np.clip((.298-np.abs(y))/.18, 0, 1)
        return .701+.12*t**2*(3-2*t)

    ys = np.linspace(-1.009, 1.009, 113)
    for name, mat, bottom, top in (("BED DECK", "grey", 0., .022), ("MATTRESS", v.material, .022, .144)):
        def corner(i, j, k):
            return (.03 if not i else front(ys[j]), ys[j], (bottom, top)[k])
        out.append(sheet(name, mat, (2, len(ys), 2), corner))
    out.append(tube("TICKING WELT", "rail_linen", [(front(y), y, .122) for y in ys], .003, 8))

    def face(u, w):
        y = w-.993
        return np.stack((.046+u*(front(y)-.062)/.639, y, u*0+.148), -1)
    out.extend(panel("TICKING", Choice(v.material, "double", stitch=7), (.639, 1.986),
                     face, depth=.008, repeat=(.39, .36)))
    bedding(out, v, 0., 2., .671, .144, "body", .03)
    return Model(out)


MODULE = fitting("bed_waist", "Waisted mattress", "in_bunk_low", make, "cab_plain")
