"""How the harbour and towing boats say their two modules (task 0892d): the hull with all that is fixed to her, the house with all on top of it. Both are drawn in the boat's own
coordinates by the same class of numbers (``geo(length, beam, depth, draught)``), so a door, a winch and a rail find each other in every size."""
import numpy as np

from .. import boat_kit as K, fit as F, shared as S
from ..boat_kit import box
from ..hull import arrays
from ..model import Model
from ..ship_frame import Field, House, Hull, Option, form, shifted

ASKS = ("length", "beam", "depth", "draught", "name", "port", "busy")


def pick(i, label, options, group="Hull"):
    """A choice: ((id, label, how often), …)."""
    return Field(i, label, tuple(Option(*q) for q in options), True, group)


def geo_of(cls, v):
    return cls(v.length, v.beam, v.depth, v.draught)


def hull(i, label, geo, draw, extent, fields=(), far=None, ships=(5, 100), limits=(94000, 40000, 3600), name=None, stern=None, size=.42, port=.2, marks=(), logo=None, **kw) -> Hull:
    """``geo(L, B, D, T)`` has ``.form()``; ``draw(v, g, f, parts, moves, lamps)`` adds all that is fixed to her. ``name`` / ``stern`` = f(g) -> (x, z) / (y, z)."""
    def make(v):
        g, f = geo_of(geo, v), form(v)
        M = f.solid((v.pick(80, 40, 12), v.pick(200, 90, 30)))
        V, T = arrays(M)
        parts, moves, lamps = f.skin(M), {}, []
        draw(v, g, f, parts, moves, lamps)
        if name:
            W = [V], [T]
            for p in parts:
                if p.name == "BULWARK":
                    W[1].append(p.T + sum(len(q) for q in W[0]))
                    W[0].append(p.V)
            S.names(parts, {"name": v.name, "port": v.port}, np.concatenate(W[0]), np.concatenate(W[1]), name(g), stern(g) if stern else None, size, port, keel=-f.draught, marks=[q(g) for q in marks], top=(lambda x: f.deck(x) - .25))
        return Model(K.dressed(K.seen(parts)), (V, T), lamps, moves, logo(g, f) if logo else [])

    def ext(v):
        return extent(geo_of(geo, v), form(v))
    return Hull(i, label, make, form=lambda v: geo_of(geo, v).form(), family="one", ships=ships, asks=kw.pop("asks", ASKS), size=lambda v: (v.length, v.beam, v.depth), extent=ext, limits=limits, fields=tuple(fields), weight=0,
                distant=(lambda v: far(v, geo_of(geo, v))) if far else None, **kw)


def house(i, label, geo, draw, span, rooms, tonnes, eye, fields=(), far=None, ships=(5, 100), limits=(100000, 42000, 3600), high=.4, asks=(), logo=None, wide=None, **kw) -> House:
    """``span(g)`` = (from x, to x); ``rooms(v, g)`` = its boxes in her coordinates; ``eye(g)`` = (x, z) of the wheelhouse windows. It is drawn in her coordinates and moved to its own zero."""
    def zero(v, g):
        a, b = span(g)
        return (a + b) / 2, 0.0, g.main

    def make(v):
        g = geo_of(geo, v)
        parts, moves, lamps = [], {}, []
        draw(v, g, parts, moves, lamps)
        x, y, z = zero(v, g)
        return shifted(Model(K.dressed(K.seen(parts)), (), lamps, moves, logo(g) if logo else []), (-x, -y, -z))

    def boxes(v):
        g = geo_of(geo, v)
        x, _y, z = zero(v, g)
        return tuple((a - x, b - x, c, d, e - z, h - z) for a, b, c, d, e, h in rooms(v, g))

    def distant(v):
        g = geo_of(geo, v)
        x, _y, z = zero(v, g)
        return [p.moved(np.eye(3), (-x, 0, -z)) for p in far(v, g)]

    def size(v):
        g = geo_of(geo, v)
        a, b = span(g)
        q = boxes(v)
        return b - a, wide(g) if wide else 2 * max(e[3] for e in q), max(e[5] for e in q)
    return House(i, label, make, ships=ships, weight=0, share=0, places=("middle",), asks=("length", "beam", "depth", "draught", "name", *asks), size=size, rooms=boxes, roof=lambda v: (0.0, 0.0, 0.0, size(v)[2]),
                 eye=lambda v: (eye(geo_of(geo, v))[0] - zero(v, geo_of(geo, v))[0], eye(geo_of(geo, v))[1] - geo_of(geo, v).main), mass=lambda v: tonnes(geo_of(geo, v)), high=lambda v: high * size(v)[2], limits=limits,
                 fields=tuple(fields), distant=distant if far else None, **kw)


def slabs(*B):
    """Plain blocks for far away: (name, material, x0, x1, half breadth or (y0, y1), z0, z1)."""
    out = []
    for n, m, x0, x1, y, z0, z1 in B:
        a, b = y if isinstance(y, tuple) else (-y, y)
        out.append(box(n, m, (x1 - x0, b - a, z1 - z0), ((x0 + x1) / 2, (a + b) / 2, (z0 + z1) / 2), 0))
    return out


def tow_lights(parts, mast, y=.0, n=2):
    """The lights of a boat that tows: ``n`` more white ones over each other in the mast (three when the tow is longer than 200 m)."""
    return [F.nav(parts, f"tow.{k}", "masthead", (mast[0], mast[1] + y, mast[2] - .55 * (k + 1)), function="tow", d=.10, h=.13) for k in range(n)]
