"""Full detail · Open header."""
from ..kit import Model, rbox
from ._locker import case
from ._furniture import fitting


def make(v):
    out = case(v, .257, 0, .005, .245, .55, .16, -1)
    out.append(rbox("SHELF LIP", "cab_brushed", (.012, .55, .04), (.012, 0, .033), .004, 2))
    out.append(rbox("GRIP MAT", "cab_ribbed", (.217, .514, .004), (.132, 0, .023), .002, 1))
    return Model(out)


MODULE = fitting("locker_open", "Open header", "in_lockers_front", make, "cab_fine")
