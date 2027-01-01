"""Full detail · Fridge drawer."""
from ..kit import Door, Model, rbox
from .bunk_storage import tray
from ._locker import handle
from ._cold import vent
from ._furniture import fitting


def make(v):
    out = []
    z = v.base-.263
    tray(out, "COLD DRAWER", "rail_linen", .142, .776, 0, .44, z, .25, .026, "slide")
    out.append(rbox("INSULATED FRONT", v.material, (.024, .44, .25), (.788, 0, z+.125), .01, 2, "slide"))
    out.append(rbox("COMPRESSOR", "grey", (.072, .36, .18), (.103, 0, z+.09), .012, 2))
    handle(out, .801, 0, z+.186, "slide")
    for s in (-1, 1):
        out.append(rbox("DRAWER SLIDE", "alu", (.65, .019, .039), (.412, s*.23, z+.039), .005, 2))
        out.append(rbox("BED PLINTH", "interior", (.563, .51, v.base-.012),
                        (.35, s*.689, v.base/2+.006), .011, 2))
    vent(out, .632, -.69, z+.031)
    out.append(rbox("BED CROSS MEMBER", "grey", (.1, 1.14, .01), (.34, 0, v.base-.006), .002, 1))
    return Model(out, doors={"slide": Door((.8, 0, z), "slide", (.179, 0, 0))})


MODULE = fitting("cold_drawer", "Fridge drawer", "in_cold", make, "cab_brushed")
