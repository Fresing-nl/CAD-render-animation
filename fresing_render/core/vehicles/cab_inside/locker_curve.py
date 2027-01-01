"""Full detail · Bowed showcase."""
import numpy as np
from ..cab_room import loft
from ..kit import Model, rbox, tube
from ._furniture import fitting


def make(v):
    z = v.high-.48
    out = []
    # Bend the rim and all three panes to the same template, 140 mm return.
    def nose(y):
        return .454+.14*(y/.775)**2

    def bent(name, mat, a, b, low, high, depth=None):
        def ring(y):
            front = nose(y)
            back = front-depth if depth else .084
            return [(back, y, z+low), (back, y, z+high), (front, y, z+high), (front, y, z+low)]
        out.append(loft(name, mat, [ring(y) for y in np.linspace(a, b, 49)]))

    for h in (0, .452):
        bent("BOWED CORNICE", v.material, -.775, .775, h, h+.028)
        out.append(tube("INLAID STRIP", "cab_brushed", [(nose(y), y, z+h+.014)
                        for y in np.linspace(-.775, .775, 55)], .003, 8))
    for a, b in ((-.755, -.277), (-.257, .257), (.277, .755)):
        bent("DISPLAY GLASS", "cab_clear", a, b, .028, .452, .006)
        out.append(tube("DISPLAY SPOT", "white_lamp", [(.29, (a+b)/2, z+h) for h in (.444, .452)], .034, 18))
    for y in (-.765, -.267, .267, .765):
        bent("MULLION", v.material, y-.01, y+.01, .028, .452)
    out.append(rbox("MIRROR BACK", "mirror", (.012, 1.55, .424), (.09, 0, z+.24), .003, 1))
    return Model(out)


MODULE = fitting("locker_curve", "Bowed showcase", "in_lockers_rear", make, "cab_cherry_lacquered")
