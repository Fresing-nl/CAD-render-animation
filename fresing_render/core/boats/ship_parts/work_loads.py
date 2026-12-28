"""What a work ship carries (task 0890e1): the parts of wind turbines."""
import math

import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K
from ..model import Model
from ..ship_frame import Field, Load, Number, Option

E = np.array
G = "Load"


def nacelle(L=10.0, node="body") -> list:
    """The head of a turbine, its middle at the origin, the rotor's hub to +x."""
    w, h = .40 * L, .42 * L
    ring = lambda x, a, b, r: [(x, *q) for q in _round(a, b, r)]          # noqa: E731
    out = [O.lofted("NACELLE", "white", [ring(-.5 * L, .74 * w, .70 * h, .3), ring(-.46 * L, .92 * w, .90 * h, .4), ring(-.1 * L, w, h, .4), ring(.36 * L, .98 * w, .96 * h, .5), ring(.43 * L, .80 * w, .80 * h, .7)], 34, node)]
    r = .30 * L * .62
    t = np.linspace(0, 1, 8)
    hub = [(0, .43 * L), (r * .92, .43 * L), (r, .47 * L), *[(r * math.cos(q * math.pi / 2 * .98), .56 * L + .9 * r * math.sin(q * math.pi / 2)) for q in t]]
    hub[-1] = (0, hub[-1][1])
    out.append(F.outward(F.revolve("NACELLE HUB", "white", hub, 10 if K.light() else 28, "x", 40, node)))
    if not K.light():
        for a in (0, 2.094, 4.189):
            u = E([0, math.sin(a), math.cos(a)])
            c = E([.56 * L, 0, 0])
            out += [PL.cyl("NACELLE BLADE ROOT", "steel", c + u * .80 * r, c + u * 1.10 * r, .42 * r, 20, node), PL.cyl("NACELLE BLADE ROOT", "dark", c + u * 1.10 * r, c + u * 1.11 * r, .34 * r, 18, node)]
        out += [PL.slab("NACELLE COOLER", "gear", -.44 * L, -.40 * L, -.36 * w, .36 * w, .44 * h, .44 * h + .22 * L, .02, node), PL.slab("NACELLE HATCH", "white", -.1 * L, .06 * L, -.2 * w, .2 * w, .50 * h, .515 * h, .01, node), PL.cyl("NACELLE FOOT", "steel", (.05 * L, 0, -.60 * h), (.05 * L, 0, -.46 * h), .27 * L * .7, 28, node)]
        out += O.railing([(-.36 * L, -.42 * w, .49 * h), (.28 * L, -.42 * w, .49 * h), (.28 * L, .42 * w, .49 * h), (-.36 * L, .42 * w, .49 * h), (-.36 * L, -.42 * w, .49 * h)], 1.1, 1.4, node)
    return out


def _round(a, b, r) -> list:
    from ...vehicles.kit import rounded
    return [tuple(q) for q in rounded([(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)], min(r, .45 * min(a, b)), 2 if K.light() or PL.plain() else 4)]
