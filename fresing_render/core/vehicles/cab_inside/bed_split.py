"""Full detail · Reclining head section."""
from ..kit import Door, Model, rbox, tube
from ._bed import pad
from ._furniture import fitting


def make(v):
    out = []
    y = .37*v.hand
    pad(out, v, -.316*v.hand, 1.368, .7, .158)
    pad(out, v, .687*v.hand, .626, .7, .158, "head")
    for x in (.084, .687):
        out.append(tube("HEAD HINGE", "steel", [(x-.026, y, .155), (x+.026, y, .155)], .009, 12))
        out.append(rbox("RATCHET", "alu", (.023, .077, .034), (x, y, .019), .005, 1))
    return Model(out, doors={"head": Door((0, y, .158), "x", 26*v.hand)})


MODULE = fitting("bed_split", "Reclining head section", "in_bunk_low", make, "cab_basket")
