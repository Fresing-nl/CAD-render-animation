"""Panels in metres from the rear bow. Spare width at the centre belongs
to the aisle, never to the two seat backs.
"""
import numpy as np
from ..kit import rbox, rect, tube
from ..looks.cab_materials import Choice
from ._sewn import panel


def pad(out, v, y, width, length, top, node="body", back=.030, base=0.):
    x = back+length/2
    out.append(rbox("BED DECK", "grey", (length, width, .022), (x, y, base+.011), .008, 2, node))
    out.append(rbox("MATTRESS", v.material, (length-.005, width-.004, top-base-.022),
                    (x, y, (top+base+.022)/2), .023, 4, node))
    ring = rect(back+.004, y-width/2+.004, back+length-.004, y+width/2-.004, .028, 6)
    out.append(tube("TICKING WELT", "rail_linen", [(a, b, top-.022) for a, b in ring],
                    .002, 7, node, closed=True))

    def face(u, w):
        return np.stack((back+.035+u, y-width/2+.036+w, u*0+top+.004), -1)
    out.extend(panel("TICKING", Choice(v.material, "double", stitch=7), (length-.07, width-.072), face,
                     node=node, depth=.008, repeat=(.39, .36)))


def catch(out, x, y, node="body"):
    out.append(rbox("BERTH CATCH", "black", (.013, .106, .036), (x, y, .021), .005, 2, node))
    out.append(rbox("RELEASE", "alu", (.009, .076, .019), (x+.008, y, .022), .004, 2, node))
