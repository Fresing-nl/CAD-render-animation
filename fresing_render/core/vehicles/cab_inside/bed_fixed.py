"""Full detail · Fixed sprung mattress."""
from ..kit import Model, rbox, tube
from ._bed import pad
from ._furniture import fitting


def make(v):
    out = []
    pad(out, v, 0, 2., .7, .147)
    for s in (-1, 1):
        out.append(rbox("FIXED CLEAT", "alu", (.64, .022, .047), (.375, s*1.01, .024), .005, 2))
        for x in (.12, .62):
            out.append(tube("DECK RIVET", "steel", [(x, s*1.01, .046), (x, s*1.01, .05)], .007, 10))
    return Model(out)


MODULE = fitting("bed_fixed", "Fixed sprung mattress", "in_bunk_low", make, "cab_twill")
