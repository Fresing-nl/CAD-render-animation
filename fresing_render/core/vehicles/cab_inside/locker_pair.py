"""Full detail · Sliding doors."""
from ..kit import Door, Model, rbox
from ._locker import case
from ._furniture import fitting


def make(v):
    out = case(v, .36, 0, .006, .315, 1.12, .30, -1)
    doors = {}
    for s, node in ((-1, "left"), (1, "right")):
        x = .027+s*.008
        out.append(rbox("SLIDER", v.material, (.011, .556, .273), (x, s*.27, .156), .004, 2, node))
        out.append(rbox("FLUSH PULL", "black", (.003, .024, .106), (x-.006, s*.492, .156), .001, 1, node))
        doors[node] = Door((x, 0, .156), "slide", (0, -s*.506, 0))
        out.append(rbox("DOUBLE CHANNEL", "alu", (.036, 1.12, .011), (.028, 0, .156+s*.142), .003, 1))
    return Model(out, doors=doors)


MODULE = fitting("locker_pair", "Sliding doors", "in_lockers_front", make, "cab_maple")
