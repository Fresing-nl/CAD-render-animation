"""Full detail · Lift-up header."""
from ..kit import Door, Model, rbox, tube
from ._locker import case, handle
from ._furniture import fitting


def make(v):
    out = case(v, .372, 0, .006, .34, .61, .32, -1)
    out.append(rbox("HEADER FLAP", v.material, (.018, .604, .308), (.022, 0, .164), .007, 2, "flap"))
    for s in (-1, 1):
        out.append(tube("HEADER HINGE", "steel", [(.021, s*y, .316) for y in (.16, .248)], .008, 12))
    handle(out, .012, 0, .054, "flap", -1)
    return Model(out, doors={"flap": Door((.021, 0, .316), "y", -75)})


MODULE = fitting("locker_flap", "Lift-up header", "in_lockers_front", make, "cab_walnut")
