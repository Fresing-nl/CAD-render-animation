"""Full detail · Lift-up rest."""
from ..kit import Door, Model, rbox, tube
from ._bed import catch, pad
from ._furniture import fitting


def make(v):
    out = []
    pad(out, v, 0, 2., .665, .09, "lift", back=.046)
    for s in (-1, 1):
        out.append(tube("LIFT PIVOT", "alu", [(.052, s*y, .09) for y in (.96, 1.033)], .009, 10))
        out.append(rbox("WALL SHOE", "grey", (.065, .018, .111), (.048, s*1.014, .056), .005, 2))
    # A wider central handhold between the seats brings the rest to 780 mm.
    pad(out, v, 0, .464, .115, .09, "lift", back=.711)
    catch(out, .827, 0, "lift")
    return Model(out, doors={"lift": Door((.052, 0, .09), "y", 42)})


MODULE = fitting("bed_lift", "Lift-up rest", "in_bunk_low", make, "cab_check")
