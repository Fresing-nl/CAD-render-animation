"""Full detail · Dinette cushions."""
from ..kit import Door, Model, rbox
from ._bed import pad
from ._furniture import fitting


def make(v):
    out = []
    for s in (-1, 1):
        pad(out, v, s*.6, .498, .63, .139)
        out.append(rbox("BED DECK", "grey", (.63, .15, .022), (.345, s*.925, .011), .007, 2))
        out.append(rbox("END BOLSTER", v.material, (.63, .15, .12), (.345, s*.925, .082), .03, 3))
    pad(out, v, 0, .70, .63, .139, "bridge", back=.063)
    for y in (-.35, .35):
        out.append(rbox("INFILL SOCKET", "alu", (.61, .032, .022), (.353, y, .011), .004, 1))
    for s in (-1, 1):
        out.append(rbox("BENCH PLINTH", "grey", (.56, .424, v.base-.012),
                        (.35, s*.724, (.012-v.base)/2), .016, 2))
    return Model(out, doors={"bridge": Door((.353, 0, .01), "slide", (0, 0, .18))})


MODULE = fitting("bed_infill", "Dinette cushions", "in_bunk_low", make, "cab_smooth")
