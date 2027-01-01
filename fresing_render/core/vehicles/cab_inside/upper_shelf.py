"""Full detail · Convertible luggage shelf."""
from ..kit import Model, Door, rbox, tube
from ._bed import pad
from ._furniture import fitting


def make(v):
    out = []
    pad(out, v, 0, 1.94, .80, .115)
    out.append(rbox("CARGO LIP", "cab_walnut", (.016, 1.94, .09), (.846, 0, .065), .006, 2, "lip"))
    for s in (-1, 1):
        out.append(tube("LIP HINGE", "alu", [(.846, s*y, .022) for y in (.84, .93)], .009, 12))
        out.append(rbox("SHELF END", "grey", (.808, .018, .124), (.442, s*.979, .062), .006, 1))
    return Model(out, doors={"lip": Door((.846, 0, .022), "y", -100)})


MODULE = fitting("upper_shelf", "Convertible luggage shelf", "in_bunk_high", make, "cab_herringbone")
