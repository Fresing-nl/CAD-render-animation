"""What the boats up to 45 m do alike (task 0890a): a hull drawn by its long lines with its fittings, a house drawn where it stood and moved to its own zero.

Both are drawn with the numbers of the boat as she was first drawn; ``Tools`` carries every point to where it is on a longer, wider or deeper one. A rail or a window band gets longer
with more posts and more windows; a bollard, a door or a radar keeps its size."""
import numpy as np

from .. import shared as S
from ..cabin import Ring
from ..hull import arrays
from ..model import Model
from ..ship_forms import Lined
from ..ship_frame import House, Hull, Number, form, shifted
from ...vehicles.kit import rbox

TWO, SMALL = (14, 45), (5, 24)


class Tools:
    """``A(x, y, z)`` = a point, ``P([…])`` = a line of points, ``box`` = ``rbox`` (longer than 2 m: it reaches to where its ends are now), ``ring`` = ``cabin.Ring``, ``n(5)`` = how many windows."""
    def __init__(self, at, more=1.0):
        self.at, self.more = at, more

    def A(self, x, y, z):
        return self.at(x, y, z)

    def P(self, pts):
        return [self.at(*p) for p in pts]

    def box(self, name, mat, size, at, *a, **k):
        if size[0] <= 2.0:
            return rbox(name, mat, size, self.at(*at), *a, **k)
        p, q = self.at(at[0] - size[0] / 2, at[1], at[2]), self.at(at[0] + size[0] / 2, at[1], at[2])
        return rbox(name, mat, (q[0] - p[0], *size[1:]), ((p[0] + q[0]) / 2, p[1], (p[2] + q[2]) / 2), *a, **k)

    def ring(self, z, outline):
        return Ring(z, tuple(self.at(x, y, z)[:2] for x, y in outline))

    def n(self, k):
        return max(1, round(k * self.more))


def hull(i, label, plan, gear, over, name, stern, keel=(), h=.42, port_h=.18, family="one", ships=TWO, logo=(), top=None, **kw) -> Hull:
    """``gear(v, f, t, parts, moves)`` adds what is fixed to her, drawn with ``t`` = ``Tools``. ``over`` = how far that stands out: (aft, fore, to each side, up over the deck, down).
    ``name`` = (x, height) on the bow, ``stern`` = its height there, ``keel`` = x of the draught figures, up to ``top(x)``."""
    def make(v):
        f = form(v)
        t = Tools(f.at, v.length / plan.size[0])
        M = f.solid((v.pick(80, 40, 12), v.pick(200, 90, 30)))
        V, T = arrays(M)
        parts, moves = f.skin(M), {}
        gear(v, f, t, parts, moves)
        if name:
            S.names(parts, {"name": v.name, "port": v.port}, V, T, (f.X(name[0]), f.Z(name[1])), (0, f.Z(stern)), h, port_h, keel=-f.draught, marks=[f.X(q) for q in keel],
                    top=(lambda x: f.top(x) - top) if top is not None else None)
        return Model(parts, (V, T), [], moves, [(f.at(*a), n, w, q) for a, n, w, q in logo])

    def extent(v):
        f = form(v)
        return f.stern - over[0], f.bow + over[1], f.beam / 2 + over[2], f.Z(plan.deck) + over[3], f.draught + over[4]
    return Hull(i, label, make, form=lambda v: Lined(plan, v.length, v.beam, v.depth, v.draught), family=family, ships=ships, asks=("length", "beam", "depth", "draught", "name", "port"),
                size=lambda v: (v.length, v.beam, v.depth), extent=extent, **kw)


def house(i, label, draw, foot, wide, deck, rooms, tonnes, eye, ships=TWO, long=None, cut=None, extra=None, auto=None, fields=(), logo=(), **kw) -> House:
    """``draw(v, t, parts, moves, lamps)`` draws it where it stood on the first boat, its foot from ``foot[0]`` to ``foot[1]`` on a deck ``deck`` high. ``rooms`` = its boxes there.
    ``long`` = (least, most, the length of boat it was drawn for): it can be longer – everything aft of ``cut`` moves aft (a box of its ``rooms`` too, unless it
    begins just aft of ``cut`` and not at the house's end).
    ``extra(v)`` = the same worked out from a choice of its own."""
    a, b = foot

    def more(v):
        return extra(v) if extra else (v.long - (b - a)) if long else 0.0

    def zero(v):
        return (a - more(v) + b) / 2

    def make(v):
        d = more(v)
        t = Tools(lambda x, y, z: (x - d if cut is not None and x < cut else x, y, z), 1 + d / (b - a))
        parts, moves, lamps = [], {}, []
        draw(v, t, parts, moves, lamps)
        return shifted(Model(parts, (), lamps, moves, [(t.A(*p), n, w, q) for p, n, w, q in logo]), (-zero(v), 0, -deck))

    def boxes(v):
        d, c = more(v), zero(v)
        return tuple(((x0 - d if cut is not None and (x0 < cut - 1.5 or x0 < cut and x0 < a + .6) else x0) - c, (x1 - d if cut is not None and x1 < cut else x1) - c, y0, y1, z0 - deck, z1 - deck)
                     for x0, x1, y0, y1, z0, z1 in (rooms(v) if callable(rooms) else rooms))
    top = max(q[5] for q in (rooms if not callable(rooms) else rooms(None))) - deck
    mine = (Number("long", "Length", long[0], long[1], .05, "m", True, "House"),) if long else ()
    auto = auto or {"long": lambda f: b - a + .30 * (f["length"] - long[2])} if long else {}
    return House(i, label, make, fields=(*mine, *fields), auto=auto, ships=ships, share=0, places=("middle",), size=lambda v: (b - a + more(v), wide, top), rooms=boxes,
                 roof=lambda v: (0.0, 0.0, 0.0, top), eye=lambda v: (eye[0] - zero(v), eye[1] - deck), mass=lambda v: tonnes * (1 + more(v) / (b - a)), high=lambda v: .35 * top, close=False, **kw)
