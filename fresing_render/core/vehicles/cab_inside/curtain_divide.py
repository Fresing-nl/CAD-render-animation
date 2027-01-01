"""Full detail · Bunk divider."""
from ..kit import Model, rbox
from ._curtain import pleats
from ._furniture import fitting


def make(v):
    out = pleats(v, 0, .15, min(v.high-.07, v.divider-.085))
    out.append(rbox("DIVIDER TRACK", "alu", (.032, 2*min(v.half-.044, 1.047), .019), (0, 0, -.021), .006, 2))
    return Model(out)


MODULE = fitting("curtain_divide", "Bunk divider", "in_curtains", make, "cab_pinstripe")
