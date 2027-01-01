"""Full detail · Roller shutter."""
from ..kit import Model, rbox, tube
from ._locker import case, handle
from ._furniture import fitting


def make(v):
    z = v.high-.43
    out = case(v, .083, 0, z, .25, .95, .43)
    out.append(tube("ROLLER", "alu", [(.263, y, z+.36) for y in (-.458, .458)], .051, 24))
    for k in range(16):
        out.append(rbox("TAMBOUR", v.material, (.011, .921, .021), (.326, 0, z+.026+k*.022), .003, 1))
    out.append(rbox("ROLL COVER", "trim", (.019, .938, .052), (.326, 0, z+.393), .006, 2))
    handle(out, .334, 0, z+.053, "body")
    return Model(out)


MODULE = fitting("locker_shutter", "Roller shutter", "in_lockers_rear", make, "cab_brushed")
