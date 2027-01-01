"""Full detail · Pull-out centre."""
from ..kit import Door, Model, rbox, tube
from ._bed import catch, pad
from ._furniture import fitting


def make(v):
    out = []
    pad(out, v, 0, 2.009, .56, .14, back=.038)
    for s in (-1, 1):
        pad(out, v, s*.63, .749, .12, .14, back=.598)
    for s in (-1, 1):
        out.append(rbox("TELESCOPIC RUNNER", "alu", (.272, .015, .024), (.581, s*.244, .039), .003, 1))
    pad(out, v, 0, .464, .12, .138, "extension", back=.598)
    # The centre slides out on seven slats. A loose insert fills the gap when parked.
    for i in range(-3, 4):
        out.append(rbox("BED SLIDE", "alu", (.28, .035, .012), (.548, i*.062, .009), .003, 1, "extension"))
    # Fold-over cushion hinges at the edge of the fixed pad.
    out.append(rbox("INFILL PAD", v.material, (.12, .455, .108), (.538, 0, .199), .019, 3, "insert"))
    out.append(tube("FOLD TAPE", "rail_linen", [(.598, y, .145) for y in (-.227, .227)], .004, 8))
    catch(out, .72, 0, "extension")
    return Model(out, doors={"extension": Door((.718, 0, .07), "slide", (.12, 0, 0)),
                             "insert": Door((.598, 0, .145), "y", -180)})


MODULE = fitting("bed_slide", "Pull-out centre", "in_bunk_low", make, "cab_pinstripe")
