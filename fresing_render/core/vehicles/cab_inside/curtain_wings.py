"""Full detail · Short side wings."""
from ..kit import Model, rbox
from ._curtain import pleats
from ._furniture import fitting


def make(v):
    out = pleats(v, .155, .22, .42, side=True)
    for s in (-1, 1):
        out.append(rbox("WING TRACK", "alu", (.27, .025, .018),
                        (.155, s*min(v.half-.056, 1.042), -.022), .004, 1))
    return Model(out)


MODULE = fitting("curtain_wings", "Short side wings", "in_curtains", make, "cab_plush")
