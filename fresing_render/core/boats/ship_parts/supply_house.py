"""The bridges of the supply ships and the anchor handler (task 0892e): all glass, wings over the sides, a coloured roof with the mast, bright exhausts, monitors and lamps on it. The flared
ship's white house of two storeys stands on her open fore deck (``supply.py``)."""
import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import box, by, cyl, light
from . import _offshore as O
from ._harbour import house, pick, slabs
from .supply import Axe, Back, Flared, Handler

E = np.array


def _outline(g):
    """The port half of her bridge at the window sill, from the middle of its front to the middle aft. The wings reach over her side, whatever her breadth."""
    a, c, w = g.back, g.front, g.b + g.wing
    if g.wing > 0:
        m = a + .36 * (c - a)
        return [(c, 1.95), (c - 2.4, 4.6), (m + 4.0, w - 2.9), (m + 2.7, w), (m - 1.4, w), (m - 2.7, w - 1.2), (m - 2.7, w - 2.1), (a + 1.2, 4.0), (a, 3.5)]
    return [(c, 2.3), (c - 1.1, 3.9), (c - 3.4, w), (a + 4.2, w), (a, 2.7)]


def _bridge(v, g, parts, moves, lamps):
    z, sill, head = g.bridge, g.bridge + .66, g.bridge + 2.34
    p, mv, r, T = G.bridge(_outline(g), z, sill, head, getattr(g, "crown", .78), .10, .26, "", panes=1.5, over=.22, fascia=g.fascia, slope=.34, helm=v.helm == "yes", chairs=2, desk=3.4, posts=.12)
    parts += p
    moves.update(mv)
    a, c, w = g.back, g.front, g.b + g.wing
    # the deck round it: a walk with its rail, plate under the wings
    x0 = g.step - g.lean + .12
    if g.wing > 0:
        m = a + .36 * (c - a)
        parts += [K.F.outward(G.slab("WING", "hull", [(m - 3.3, s * (g.b - 1.2)), (m - 3.3, s * (w - .55)), (m - 1.8, s * (w + .55)), (m + 3.1, s * (w + .55)), (m + 5.0, s * (g.b - 1.2))], z - .16, z - .02)) for s in (1, -1)]
        side = [(m - 1.7, w + .48), (m + 3.05, w + .48), (m + 4.7, g.b - .5), (c + .2, g.b * .80)]
        aft = [(m - 1.7, w + .48), (m - 3.2, w - .62), (m - 3.2, g.b - .16), (x0, g.b - .16)] if m - 3.2 > x0 + .3 else [(m - 1.7, w + .48), (m - 3.2, w - .62)]
    else:
        side, aft = [(x0, g.b - .16), (c - 2.0, g.b - .16), (c + .3, g.b * .90)], []
    if type(g) is Flared:                                                                               # the walk round her bridge is the roof of her cabins
        e = K.ring_out(K.mirrored(_storeys(g)[1]), .84)
        parts += K.rail([(*q, z) for q in e] + [(*e[0], z)], 1.05, step=1.5)
        return _top(v, g, parts, moves, lamps, r, T)
    P = lambda q: [(x, y, z) for x, y in q]                                                             # noqa: E731
    parts += G.both(K.rail(P(side), 1.05, step=1.5)) + (G.both(K.rail(P(aft), 1.05, step=1.4)) if len(aft) > 1 else [])
    y = w - .1 if g.wing <= 0 else g.b - .16
    parts += K.rail([(x0, y, z), (x0, .9 - g.b * .5, z)], 1.05, step=1.5) + K.rail([(x0, -.9 - g.b * .5, z), (x0, -y, z)], 1.05, step=1.2) if not (g.wing > 0 and a < x0 + 1.0) else []
    _top(v, g, parts, moves, lamps, r, T)


def _top(v, g, parts, moves, lamps, r, T):
    """What stands on the roof."""
    a, c, w = g.back, g.front, g.b + g.wing
    L = c - a
    x = a + .40 * L
    # a low casing with the bright pipes, the mast on it
    h0 = 1.7
    parts += [G.slab("ROOF CASING", g.fascia, [(x + 2.1, 1.0), (x + 1.3, 1.9), (x - 1.6, 2.1), (x - 2.6, 1.5), (x - 2.6, -1.5), (x - 1.6, -2.1), (x + 1.3, -1.9), (x + 2.1, -1.0)], r - .05, r + h0)]
    parts += O.exhausts((x - 1.0, 2.75, r - .05), 1, .24, 3.0, -1.3) + O.exhausts((x - 1.35, 0, r + h0 - .05), 3, .23, 1.9, -.95, .66) + O.exhausts((x - 1.0, -2.75, r - .05), 1, .24, 3.0, -1.3)
    parts += [box("EXHAUST FOOT", g.fascia, (.7, .7, .5), (x - 1.0, s * 2.75, r + .2), .05) for s in (1, -1)]
    p, mv, tip = O.tower(x + .35, r + h0 - .04, g.mast, (2.2, 1.6), (.80, .70), "house", 2, -.7)
    parts += p
    moves.update(mv)
    if not light():
        q = O.wall_of(x + .1, r, 3.0, h0, 90, 2.02)
        parts += K.louvre(q, .35, .35, 1.0, 1.0)
        parts += K.dome((c - .32 * L, -1.6, r - .02), .50, 1.35) + K.dome((c - .32 * L, 2.0, r - .02), .28, .62) + F.horn((c - 1.1, .7, r)) + K.mushroom((a + 1.1, 1.0, r)) + K.mushroom((a + 1.3, -.9, r), .07, .3)
        parts += K.whip((c - 1.6, 1.7, r), 3.6, (-.25, 0)) + K.whip((a + .8, -2.2, r), 5.2, (-.5, 0)) + K.whip((a + .8, 2.2, r), 4.2, (-.5, 0))
        parts += [q_ for s in (1, -1) for q_ in K.camera((c - .4, s * 1.2, r - .01))]
        O_ = [(q_[0], q_[1]) for q_ in K.ring_out(T, -.30)]                                                # a rail along the front half of the roof
        F_ = [q_ for q_ in O_ if q_[0] > a + .55 * L]
        F_ = sorted([q_ for q_ in F_ if q_[1] <= 0], key=lambda q_: q_[0]) + sorted([q_ for q_ in F_ if q_[1] > 0], key=lambda q_: -q_[0])
        parts += K.rail([(*q_, r - .01) for q_ in F_], 1.0, (.5,), 1.5, .020, feet=False)
    if v.fire == "yes":
        parts += G.monitor((c - .22 * L, 3.0, r - .02), 14, 1.25) + G.monitor((c - .22 * L, -3.0, r - .02), -14, 1.25)
    for n, y in (("search_p", 1), ("search_s", -1)):
        q, mv = F.search(parts, n, (c - .55, y * 1.5, r - .02), .20, n)
        lamps.append(q)
        moves[n] = mv.get(n) or mv["search"]
    sx = a + .36 * L + .6 if g.wing > 0 else c - 4.2
    lamps += O.ship_lights(parts, (sx, w + .42, g.bridge + 2.5), tuple(tip + [.12, 0, -.55]), (g.step - g.lean - .02, 0, g.bridge - .45), tuple(tip + [0, 0, .12]), (c - .10, 0, r + .12), tuple(tip + [.10, .55, -2.6]))
    parts.append(cyl("LAMP POST", "house", (c - .12, 0, r - .05), (c - .12, 0, r + .10), .05))
    parts += [K.tube("LAMP POST", "house", [tuple(tip + [.10, .55, -2.8]), tuple(tip + [.10, .55, -1.2])], .025, by(8, 6, 4)), K.tube("LAMP POST", "house", [tuple(tip + [.10, .55, -2.75]), tuple(tip + [0, 0, -2.75])], .025, by(8, 6, 4)), K.tube("LAMP POST", "house", [tuple(tip + [.10, .55, -1.3]), tuple(tip + [0, 0, -1.3])], .025, by(8, 6, 4))]
    lamps += O.spread_floods(parts, ((a - .05, 1.6, r + .15, (-1, .15, -.75)), (a + .9, 3.6 if g.wing > 0 else 2.6, r + .15, (-1, .5, -.7)), (sx - 1.0, w - .4, r + .15, (.1, 1, -.8)), (c - .3, 2.0, r + .15, (1, .25, -.5))))


def _span(g):
    return g.back, g.front


def _rooms(v, g):
    a, c, w, z, r = g.back, g.front, g.b + max(g.wing, 0) + .75, g.bridge, g.bridge + 2.95
    L = c - a
    x = a + .40 * L
    m = a + .36 * L
    out = [(min(a, g.step - g.lean) - .5, c + .5, -g.b - .2, g.b + .2, z - .2, r + .1), (a - .3, c + .4, -3.6, 3.6, r - .2, r + 1.65)]
    e = min(a, g.step - g.lean)
    out.append((e - .3, e + 1.4, -.3, .3, z - .9, z))                    # the stern light under the edge of her deck
    if g.wing > 0:
        out.append((m - 3.6, m + 5.3, -w, w, z - .2, r + .6))
    else:
        out.append((a - .3, c + .3, -w, w, r - .2, r + .7))
    return out + [(x - 3.2, x + 3.2, -3.2, 3.2, r - .2, r + 3.8), (x - 1.8, x + 2.9, -1.7, 1.7, r, r + 1.7 + g.mast + 2.2), (a - .1, a + 1.8, -2.4, 2.4, r - .1, r + 5.4), (c - 2.1, c - 1.2, 1.5, 1.9, r - .1, r + 3.8)]


def _far(v, g):
    a, c, w, z = g.back, g.front, g.b + max(g.wing, 0), g.bridge
    x = a + .40 * (c - a)
    return slabs(("GLASS BAND", "frame", a, c - .5, 4.2, z, z + 2.4), ("GLASS BAND", "frame", a + .2 * (c - a), a + .6 * (c - a), w, z, z + 2.4), ("ROOF", g.fascia, a, c, 4.4, z + 2.4, z + 2.9), ("ROOF", g.fascia, a + .2 * (c - a), a + .6 * (c - a), w, z + 2.4, z + 2.9), ("MAST", "house", x - .6, x + .6, .6, z + 2.9, z + 8), ("MAST", "house", x - .3, x + .1, .2, z + 8, z + 4.5 + g.mast))


# --------------------------------------------------------------------------------------------- the flared ship's house
def _storeys(g):
    w, a, c = g.b - 1.15, g.step + .15, g.X(46.4)
    return [(c, 2.3), (c - 1.7, 3.9), (c - 3.8, w), (a, w)], [(c - .5, 2.25), (c - 2.2, 3.8), (c - 4.2, w), (a, w)]


def _white(v, g, parts, moves, lamps):
    """Two storeys of cabins on the fore deck, the bridge on them."""
    A = g.A
    w = g.b - 1.15
    a, c = g.step + .15, g.X(46.4)
    one, two = _storeys(g)
    for k, (half, z) in enumerate(((one, A), (two, A + 2.8))):
        def work(q, k=k):
            for d in ((1, 0), (.7, .7), (.7, -.7), (0, 1), (0, -1), (-1, 0)):
                i = G.facing(q, d)
                u = q.wall(0, i)
                doors = (k == 0 and d[0] == -1, k == 0 and d[0] == 0, k == 1 and d[0] == -1)
                at = u.w * .28 if doors[0] or doors[2] else .85 if (d[1] > 0) else u.w - .85
                if any(doors):
                    G.side_door(q, i, at, .12, f"door_{'ab'[k]}_{'f' if d[0] > 0 else 'a' if d[0] < 0 else 'p' if d[1] > 0 else 's'}", "Door", (.60, .84), .80, 1.85)
                n = max(1, int(u.w / 1.9))
                for j in range(n):
                    s = u.w * (j + .5) / n
                    if not any(doors) or abs(s - at) > .95:
                        G.square(q, i, s, 1.62, .66, .84, .12)
        p, mv = G.deckhouse(K.mirrored(half), z, z + 2.8, work, r=.14, edge=.95, roof="deck", rim=True)
        parts += p
        moves.update(mv)
    z = A + 2.8                                                                                          # the walk round the second storey
    e = K.ring_out(K.mirrored(one), .85)
    parts += K.rail([(*q, z + .05) for q in e] + [(*e[0], z + .05)], 1.05, step=1.5, low=False)
    if not light():
        parts += [box("DECK POST", "house", (.08, .08, 2.76), (x, s * (w + .74), A + 1.38), .01, seg=0) for x in np.linspace(a + .4, c - 4.2, 4) for s in (1, -1)]
    parts += K.stairs((a + 2.0, g.b - .62, A), (a + 5.2, g.b - .62, z + .02), .62, 11, "house") if g.b - w > 1.1 else []
    # rescue craft and rafts abaft on the deck, funnel casings
    y = g.b - 1.55
    x = g.step - 3.2
    del x, y
    parts += O.rafts((a + 2.6, w - .7 + .0, A + 5.62), 2, 0) + O.rafts((a + 2.6, -w + .7, A + 5.62), 2, 0)
    _bridge(v, g, parts, moves, lamps)


def _white_rooms(v, g):
    return [(g.step - .1, g.X(46.4) + 1.2, -g.b - .05, g.b + .05, g.A, g.A + 5.7), (g.step - .8, g.X(46.4) + 1.2, -g.b - .05, g.b + .05, g.A + 2.6, g.A + 5.7), *_rooms(v, g)]


def _white_far(v, g):
    w, c = g.b - 1.15, g.X(46.4)
    return slabs(("HOUSE", "house", g.step, c - 2.2, w, g.A, g.bridge)) + _far(v, g)


for _c, _w, _m in ((Axe, 1.40, 7.6), (Back, 1.10, 7.2), (Flared, -1.75, 6.4), (Handler, -2.35, 7.0)):
    _c.wing, _c.mast = _w, _m
Axe.fascia, Back.fascia, Flared.fascia, Handler.fascia = "house", "house", "funnel", "house"


def _indoors(cls):
    def rooms(v):
        g = cls(v.length, v.beam, v.depth, v.draught)
        m = (g.back + g.front) / 2
        z = g.bridge + 2.0 - g.stand
        return [(d, y, z, 160) for d in (-.25 * (g.front - g.back), .2 * (g.front - g.back)) for y in (-2.4, 2.4)] + ([(a - m, y, g.A + h - g.stand, 110) for a in (g.step + 2, g.X(43)) for y in (-3.5, 3.5) for h in (2.2, 5.0)] if cls is Flared else [])
    return rooms


def INDOORS(v):
    return _indoors({"supply_axe_bridge": Axe, "supply_back_bridge": Back, "supply_flared_house": Flared, "handler_bridge": Handler}[v._module.id])(v)


HELM = pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House")
FIRE = pick("fire", "Fire monitors", (("yes", "Two"), ("no", "None", .7)), "House")
KW = dict(over=True, limits=(66000, 25000, 2300), fields=(FIRE, HELM), high=.22)
MODULES = (
    house("supply_axe_bridge", "Bridge with wings over her sides", Axe, _bridge, _span, _rooms, lambda g: 62 * g.k, lambda g: (g.front - 1.0, g.bridge + 1.6), ships=(66, 98), far=_far, **KW),
    house("supply_back_bridge", "Bridge with wings, on the bow that leans back", Back, _bridge, _span, _rooms, lambda g: 62 * g.k, lambda g: (g.front - 1.0, g.bridge + 1.6), ships=(68, 100), far=_far, **KW),
    house("supply_flared_house", "White house of two storeys and a bridge", Flared, _white, lambda g: (g.step, g.X(46.4)), _white_rooms, lambda g: 120 * g.k, lambda g: (g.front - 1.0, g.bridge + 1.6), ships=(50, 78), far=_white_far, **{**KW, "limits": (86000, 33000, 3200), "high": .35}),
    house("handler_bridge", "Bridge of the anchor handler", Handler, _bridge, _span, _rooms, lambda g: 55 * g.k, lambda g: (g.front - 1.0, g.bridge + 1.6), ships=(56, 82), far=_far, **KW),
)
