"""How the harbour and towing boats say their two modules (task 0892d): the hull with all that is fixed to her, the house with all on top of it. Both are drawn in the boat's own
coordinates by the same class of numbers (``geo(length, beam, depth, draught)``), so a door, a winch and a rail find each other in every size."""
import numpy as np

from .. import harbour_kit as G, boat_kit as K, fit as F, shared as S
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


def hull(i, label, geo, draw, extent, fields=(), far=None, ships=(5, 100), limits=(94000, 40000, 3600), name=None, stern=None, size=.42, port=.2, marks=(), logo=None, high=None, interior=None, shell=None, **kw) -> Hull:
    """``geo(L, B, D, T)`` has ``.form()``; ``draw(v, g, f, parts, moves, lamps)`` adds all that is fixed to her. ``high(g)`` = where her draught marks end. ``name`` / ``stern`` = f(g) -> (x, z) / (y, z)."""
    def make(v):
        g, f = geo_of(geo, v), form(v)
        M = f.solid((v.pick(80, 40, 12), v.pick(200, 90, 30)))
        if shell and v.level == "full":
            M = shell(g, M)
        V, T = arrays(M)
        parts, moves, lamps = [], {}, []
        if interior and v.level == "full":
            M = interior(g, M, parts, moves)
        parts[:0] = f.skin(M)
        draw(v, g, f, parts, moves, lamps)
        if name:
            W = [V], [T]
            for p in parts:
                if p.name == "BULWARK":
                    W[1].append(p.T + sum(len(q) for q in W[0]))
                    W[0].append(p.V)
            tree = F.tree_of(np.concatenate(W[0]), np.concatenate(W[1]))
            _names(parts, v, tree, name(g), stern(g) if stern else None, size, port)
            if marks and not K.light():
                for x in (q(g) for q in marks):
                    for s in (1, -1):
                        parts += F.draught_marks(tree, x, -f.draught, (high(g) if high else f.deck(x) - .25) - .34, s)
        return Model(K.dressed(K.seen(parts + G.held(parts))), (V, T), lamps, moves, logo(g, f) if logo else [])

    def ext(v):
        return extent(geo_of(geo, v), form(v))
    return Hull(i, label, make, form=lambda v: geo_of(geo, v).form(), family="one", ships=ships, asks=kw.pop("asks", ASKS), size=lambda v: (v.length, v.beam, v.depth), extent=ext, limits=limits, fields=tuple(fields), weight=0,
                distant=(lambda v: far(v, geo_of(geo, v))) if far else None, **kw)


def house(i, label, geo, draw, span, rooms, tonnes, eye, fields=(), far=None, ships=(5, 100), limits=(100000, 42000, 3600), high=.4, asks=(), logo=None, wide=None, **kw) -> House:
    """``span(g)`` = (from x, to x); ``rooms(v, g)`` = its boxes in her coordinates; ``eye(g)`` = (x, z) of the wheelhouse windows. It is drawn in her coordinates and moved to its own zero."""
    def zero(v, g):
        a, b = span(g)
        return (a + b) / 2, 0.0, getattr(g, "stand", g.main)                       # the deck she stands on

    def make(v):
        g = geo_of(geo, v)
        parts, moves, lamps = [], {}, []
        draw(v, g, parts, moves, lamps)
        x, y, z = zero(v, g)
        return shifted(Model(K.dressed(K.seen(parts + G.held(parts))), (), lamps, moves, logo(g) if logo else []), (-x, -y, -z))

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
                 eye=lambda v: (eye(geo_of(geo, v))[0] - zero(v, geo_of(geo, v))[0], eye(geo_of(geo, v))[1] - zero(v, geo_of(geo, v))[2]), mass=lambda v: tonnes(geo_of(geo, v)), high=lambda v: high * size(v)[2], limits=limits,
                 fields=tuple(fields), distant=distant if far else None, **kw)


def _names(parts, v, tree, bow, stern, h, port_h):
    """Her name on both bows and with the home port on the stern, in whole letters; where there is no plate under a letter nothing is painted."""
    if K.light():
        return
    for text, size, place in [(v.name, h, F.on_side(tree, bow[0], bow[1], s)) for s in (1, -1)] + ([(v.name, h * .72, F.on_stern(tree, stern[0], stern[1] + port_h * 1.5)), (v.port, port_h, F.on_stern(tree, *stern))] if stern else []):
        try:
            parts += K.letters(text, size, place)
        except TypeError:                                                                                   # (a ray that met nothing)
            continue


def brim(parts, x, r):
    """The top of a wheelhouse's roof at height ``r``: (half its breadth at ``x``, where it ends aft)."""
    V = np.concatenate([np.asarray(p.V, float) for p in parts if p.name == "ROOF"])
    V = V[V[:, 2] > r - .03][:, :2]
    V = V[V[:, 1] > -.01]
    V = V[np.lexsort((V[:, 1], V[:, 0]))]
    u = np.unique(V[:, 0].round(2))
    H = np.array([[q, V[np.abs(V[:, 0] - q) < .011, 1].max()] for q in u])
    x = min(max(x, H[0, 0]), H[-1, 0])
    best = max((a[1] + (b[1] - a[1]) * (x - a[0]) / max(b[0] - a[0], 1e-9) for a in H for b in H if a[0] <= x <= b[0]), default=H[:, 1].max())
    return float(best), float(H[0, 0])


def aerial(x0, w, r, high=3.0, side=1):
    """The room of a whip aerial that ``roof`` puts up."""
    return x0 - .40, x0 + .62, *sorted((side * (w - .75), side * (w - .25))), r - .05, r + high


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


def roof(parts, moves, lamps, x0, x1, w, r, mast, high, side=None, search=1, radars=1, yards=None, floods=3, tow=0, whips=1, down=False, domes=1, mat="house", work=False):
    """What stands on a wheelhouse's roof from ``x0`` to ``x1``, ``w`` = half its breadth, ``r`` its height: mast at ``mast`` = (x, height of its foot) and ``high`` metres tall, side lights
    on the roof's brim at x = ``side``, stern light and towing light at its after end, flood and search lights, horn, aerials. ``down`` = the mast lies aft on its hinge. ``tow`` = so many towing lights in the mast."""
    import math
    from ...vehicles import kit
    E = np.array
    mx, mz = mast
    p, mv, tip = G.ladder_mast((mx, 0, mz), high, .40, *((yards,) if yards else ()), mat=mat, radars=radars, fold=down)
    tip = E(tip)
    if down:
        a = math.radians(-83)
        R, at = E([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]), E([mx, 0, mz + .05])
        p = [q.moved(R, at - R @ at, node=q.node) for q in p if not q.name.startswith(("RADAR", "MAST SHELF", "MAST BRACKET"))]
        mv, tip = {}, E([mx + .25, 0, mz + 1.3])
        parts.append(K.cyl("MAST", mat, (mx + .25, 0, r - .02), (mx + .25, 0, mz + 1.25), .05))
    parts += p
    moves.update(mv)
    L = x1 - x0
    for k in range(search):
        s = (1,) if search == 1 else (1, -1)                                        # (clear of the radar in the middle)
        n = "search" if search == 1 else f"search_{'ps'[k]}"
        a = len(parts)
        q, mv = F.search(parts, n, (x1 - .55, s[k] * w * .55, r - .02), .16, n)
        lamps.append(q)
        moves[n] = mv.get(n) or mv["search"]
        del a
    if not K.light():
        parts += F.horn((x1 - .9, -w * .35, r)) + K.camera((x1 - .25, w * .3, r - .01)) + K.mushroom((x0 + .5, -w * .5, r)) + K.mushroom((x0 + .5, w * .2, r), .09, .22)
    for k in range(whips):
        parts += K.whip((x0 + .45, (w - .5) * (1, -1)[k % 2], r), 2.9 - .5 * k, (-.25, 0))
    if domes:
        parts += K.dome((x0 + .45 * L, -w * .62, r - .02), .22, .48)
    sx = side if side is not None else x0 + .7 * L                                                                   # on the brim of the roof: nothing stands before them
    sy, end = brim(parts, sx, r)
    sy, sz, aft = sy - .05, r + .17, (end + .05, .42 if down else 0.0, r + .15)
    with kit.at_level("close" if K.close() else "light"):
        lamps += S.lights(parts, (sx, sy, sz), tuple(tip + [.10, 0, -.40]), aft, tuple(tip + [0, 0, .12]), (mx + .02, .70, mz + (yards[-1][0] if yards else .8) * high - 1.36) if work and not down else None)
        if work and not down:                                                                              # they hang on a rod from the upper yard
            z = mz + (yards[-1][0] if yards else .8) * high
            parts.append(K.tube("LAMP ROD", mat, [(mx - .03, .70, z - 1.48), (mx - .03, .70, z)], .016, 6))
        if tow and not down:
            lamps += tow_lights(parts, tip + [.10, 0, -.40], n=tow)
        if tow:
            lamps.append(F.nav(parts, "towing", "towing", (aft[0], aft[1], aft[2] + .45), (-1, 0, 0), function="tow"))
    for s in (1, -1):
        for n, (x, y, aim) in enumerate(((x1 - .12, w * .72, (1, .2 * s, -.45)), (x0 + .12, w * .72, (-1, .2 * s, -.6)), ((x0 + x1) / 2, brim(parts, (x0 + x1) / 2, r)[0] - .06, (0, s, -.7)))[:floods]):
            lamps.append(K.flood(parts, f"flood.{'ps'[s < 0]}.{n}", (x, s * y, r + .10), aim, .24, .17))
    return tip


def lifted(parts, moves, node, up, title, reach, at=(0, 0, 0), slim=()):
    """These parts and what moves on them ride on ``node``, a slide straight up; they are drawn ``up`` metres higher. ``reach`` = how far it goes."""
    out = [p.moved(t=(0, 0, up), node=node if p.node == "body" else p.node) for p in parts]
    from dataclasses import replace
    got = {n: replace(m, at=(m.at[0], m.at[1], m.at[2] + up), on=node if m.on == "body" else m.on) for n, m in moves.items()}
    from ..model import Move
    got[node] = Move(tuple(at), (0, 0, 1), "slide", -up, reach - up, title=title)
    return out, got


def risen(lamps, up):
    from dataclasses import replace
    return [replace(p, at=(p.at[0], p.at[1], p.at[2] + up)) for p in lamps]
