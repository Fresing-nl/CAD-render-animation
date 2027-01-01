"""Full detail · Folding bunk."""
from ..kit import Model, Door, rbox, tube
from ._bed import pad
from ._furniture import fitting


def make(v):
    out = []
    pad(out, v, 0, 1.9, .7, .12, "lift")
    for s in (-1, 1):
        out.append(tube("FOLD PIVOT", "alu", [(.047, y*s, .12) for y in (.88, 1.026)], .011, 16))
        out.append(rbox("FOLD BRACKET", "grey", (.083, .027, .154), (.055, .986*s, .064), .008, 2))
        out.append(rbox("SIDE LEDGE", "alu", (.68, .09, .021), (.38, .964*s, -.011), .005, 2))
    return Model(out, doors={"lift": Door((.047, 0, .12), "y", 38)})


MODULE = fitting("upper_fold", "Folding bunk", "in_bunk_high", make, "cab_herringbone")
