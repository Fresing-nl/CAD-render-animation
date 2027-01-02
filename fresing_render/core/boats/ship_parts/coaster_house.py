"""The houses of the three coasters (task 0892e): the low one's bridge on its column, the straight one's three storeys with short wings, the wide one's round bridge with the lifeboat at the stern. Drawn in
the ship's own coordinates from ``coasters.py``'s numbers."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import box, by, cyl, light
from . import _offshore as O, coaster_gear as D
from ._harbour import house, lifted, pick, risen, slabs
from .coasters import SHIPS, Low, Straight, Wide

E = np.array


# --------------------------------------------------------------------------------------------- houses
def _tier(parts, moves, outline, z0, z1, windows, doors=(), edge=.35, rail=True, roof="deck", skip=(), gap=None):
    """One storey: ``windows`` = {direction: ((along the wall as a share, w, h), …)}, ``doors`` = ((direction, share, node, title), …). A walkway of ``edge`` metres stands out round its top; ``gap`` = (y, breadth) where its rail is open aft."""
    def work(c):
        for d, W in windows.items():
            i = G.facing(c, d)
            q = c.wall(0, i)
            for a, w, h in W:
                G.square(c, i, a * q.w, 1.62, w, h, .13, .05)
        for d, a, node, title in doors:
            i = G.facing(c, d)
            G.side_door(c, i, a * c.wall(0, i).w, .16, node, title, (.62, .84), .76, 1.85)
    p, mv = G.deckhouse(outline, z0, z1, work, edge=edge, roof=roof, r=.16)
    parts += p
    moves.update(mv)
    if rail and not light():
        T = [(*q, z1 + .04) for q in K.ring_out([tuple(q) for q in E(outline)], edge - .08)]
        T = [*T, T[0]]
        for a, b in zip(T, T[1:]):
            m = E([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2])
            if any(x0 < m[0] < x1 and y0 < m[1] < y1 for x0, x1, y0, y1 in skip):
                continue
            if gap and abs(a[0] - b[0]) < .01 and a[0] < outline[0][0] and a[0] < E(outline)[:, 0].min():
                s = 1 if b[1] > a[1] else -1
                parts += K.rail([a, (a[0], gap[0] - s * gap[1] / 2, a[2])], 1.0, step=1.5, feet=False) + K.rail([(a[0], gap[0] + s * gap[1] / 2, a[2]), b], 1.0, step=1.5, feet=False)
            else:
                parts += K.rail([a, b], 1.0, step=1.5, feet=False)


def _board(parts, text, x, y, z, w, h):
    """Her name on a board on both sides of the house, its middle at (x, z) on the wall at half breadth ``y``."""
    if text and not light():
        q = min(h * .62, w * .9 / (.85 * len(text)))
        for s in (1, -1):
            parts += K.boxed([box("NAME BOARD", "funnel", (w, .02, h), (x, s * y, z), .004)]) + K.letters(text, q, lambda a, b, s=s: ((x - s * a, s * (y + .011), z - q / 2 + b), (0, s, 0)))


def _craft(parts, moves, at, k, post, h, mat):
    """The rescue craft in its cradle, bow forward, and the davit at ``post`` whose hook hangs over the craft's eye."""
    x, y, z = at
    parts += ([] if light() else [p.moved(np.eye(3) * k, at) for p in O.cradle((0, 0, 0))]) + O.rescue_boat((x, y, z + (0 if light() else .10 * k)), 0, k)
    d = E([x - .2 * k - post[0], y - post[1]])
    turn, reach = math.degrees(math.atan2(d[1], d[0])), float(np.hypot(*d)) - .17
    p, mv = O.davit(post, turn, h, reach, mat)
    parts += p + O.davit_wire(post, turn, h, reach, z + 2.80 * k)
    moves.update(mv)


def _oct(x0, x1, w, cut_f, cut_a=.0):
    """Half breadth ``w``, the fore corners cut by ``cut_f`` = (x, y)."""
    a, b = cut_f
    O_ = [(x1, w - b), (x1 - a, w)]
    O_ += [(x0 + cut_a, w), (x0, w - cut_a)] if cut_a else [(x0, w)]
    return K.mirrored(O_)


def _top(v, g, parts, moves, lamps, x0, x1, w, r, high, side, aft, mat="gear", node=None, foot=None):
    """On the bridge roof: rail, mast with radars, domes, search lights, horn, whips, lights."""
    down = v.mast == "down"
    if not light():
        T = [(x1 - .5, -w + 1.2, r), (x1 - .5, w - 1.2, r), (x1 - 1.3, w - .35, r), (x0 + .3, w - .35, r), (x0 + .3, -w + .35, r), (x1 - 1.3, -w + .35, r), (x1 - .5, -w + 1.2, r)]
        parts += K.rail(T, .95, (.5,), 1.5, .020, feet=False)
        parts += K.dome((x0 + 1.2, -w * .55, r - .02), .42, .95) + K.dome((x0 + 2.2, w * .60, r - .02), .26, .55) + K.mushroom((x1 - 1.2, w * .3, r), .07, .30) + K.mushroom((x1 - 1.2, -w * .2, r), .07, .30) + F.horn((x1 - .9, -w * .35, r)) + K.camera((x1 - .1, w * .3, r - .05))
        parts += K.whip((x0 + .5, w - .6, r), 5.2, (-.5, 0), .022) + K.whip((x0 + .5, -w + .6, r), 6.0, (-.6, 0), .022)
    for s, n in ((1, "search_p"), (-1, "search_s")):
        q, mv = F.search(parts, n, (x1 - .75, s * w * .62, r - .02), .19, n)
        lamps.append(q)
        moves[n] = mv.get(n) or mv["search"]
    mx = x0 + 1.5
    p, mv, at = D.mast_down("mast", (mx, 0, r - .02), high, mat, yards=(.50, .68, .85), title="Mast", angle=-84 if down else 0.0, down=-90, r=.15, foot=foot or .9)
    parts += p
    moves.update(mv)
    for k, h in enumerate((1.75, 3.1) if high > 5 else (1.6,)):                                             # radars on a frame of their own: they stay up when the mast is down
        parts += [box("RADAR POST", mat, (.09, .09, h), (mx + 1.05, s * (.42 - .16 * k), r + h / 2), .01) for s in (1, -1)] + K.shelf((mx + 1.15, 0, r + h), .75, 1.0, mat)
        got, mv = K.radar((mx + 1.2, 0, r + h + .012), 2.6 - .8 * k, "radar" + ("" if k == 0 else "_2"), 25 + 50 * k)
        parts += got
        moves.update(mv)
    lamps += O.ship_lights(parts, side, at(.90, .16), (aft[0], 0, aft[1]), at(1.0, .10), None, None)
    for k, (x, y, aim) in enumerate(((x1 - .15, w * .75, (1, .1, -.35)), (x0 + .10, w * .7, (-1, .2, -.6)))):
        lamps += O.spread_floods(parts, ((x, y, r + .10, aim),), .30, .21) if k == 0 else [K.flood(parts, f"flood.{'ps'[s < 0]}.aft", (x, s * y, r + .10), (aim[0], s * aim[1], aim[2]), .30, .21) for s in (1, -1)]


# ---- low
def _low_house(v, g, parts, moves, lamps):
    a, c, w, z0, z1, X = g.back, g.front, g.w, g.stand, g.block, g.X
    rise = 2.6
    q = w - .55
    # the fixed part: a low deck house over the engine, its casing aft of the bridge
    _tier(parts, moves, _oct(a, c - .5, q, (.6, .8)), z0, z1 - .28, {(0, 1): ((.30, .42, .42), (.62, .42, .42)), (0, -1): ((.38, .42, .42), (.70, .42, .42))}, (((-1, 0), .87, "door_low", "Door to the cabins"),), .06, False)
    h = [(X(6.4), -g.Y(2.3)), (a + .02, -g.Y(2.3)), (a + .02, g.Y(1.9)), (X(6.4), g.Y(1.9))]
    _tier(parts, moves, h, z0, z0 + 2.15, {}, (((-1, 0), .72, "door_engine", "Door to the engine room"),), .08, True, skip=((a - .6, a + .6, -9, 9),))
    if not light():
        for s in (1, -1):
            f_ = O.wall_of((X(6.4) + a) / 2 + s * .4, z0, 2.4, 2.1, 90 * s, (g.Y(1.9) if s > 0 else -g.Y(2.3)))
            parts += K.louvre(f_, .1, .55, .95, 1.2) + K.louvre(f_, 1.25, .55, .95, 1.2)
        parts += O.rafts((X(8.0), -g.Y(3.8), z0), 1, 0)
    parts += O.exhausts((X(8.6), g.Y(-1.0), z0 + 2.15), 2, .17, 1.7, -.5, .5)
    _craft(parts, moves, (X(7.9), g.Y(3.95), z0), .80, (X(4.3), g.Y(3.6), z0), 3.5, "house")
    # the bridge: rides up and down on a column
    P_, M_, La = [], {}, []
    half = [(c + .1, w * .52), (c - .75, w * .84), (c - 1.7, w * .90), (c - 1.9, w), (a + .15, w)]
    p, mv, r, _T = G.bridge(half, z1, g.sill, g.sill + 1.12, .26, .0, .16, "aft", door_y=1.2, panes=1.45, over=.16, fascia="funnel", helm=v.helm == "yes")
    P_ += p
    M_.update(mv)
    _top(v, g, P_, M_, La, a, c, w - .2, r, 7.6, (a + 1.2, w + .08, g.sill - .40), (a - .06, g.sill + .9), "house", foot=.7)
    if not light():
        P_ += [box("BRIDGE STEP", "deck", (.95, 1.7, .06), (a - .30, 1.2, z1 + .10), .01), *K.rail([(a + .12, .40, z1 + .13), (a - .72, .40, z1 + .13), (a - .72, 2.0, z1 + .13)], 1.0, step=1.2, feet=False)]
        # the way up to it: a ladder on the house, and one that hangs under the bridge and slides up in front of it
        P_ += F.ladder((a - .30, 2.30, z0 + .20), (a - .30, 2.30, z1 + 1.13), .40) + [box("BRIDGE STEP", "deck", (.30, .50, .05), (a - .14, 2.29, z1 + .10), .008)]
        parts += F.ladder((a - .12, 2.30, z0), (a - .12, 2.30, z1 - .26), .46)
        _board(P_, v.name, c - 2.8, w + .012, z1 + .52, 1.7, .42)
    up = rise if v.lift == "up" else 0.0
    P_, M_ = lifted(P_, M_, "bridge", up, "Bridge, up and down", rise, (0, 0, z1))
    parts += P_
    moves.update(M_)
    lamps += risen(La, up)
    m = (a + c) / 2 - .2
    parts += [box("BRIDGE COLUMN", "house", (2.2, 2.4, 3.05), (m, 0, z1 - 1.47 + up), .04, "bridge"), *(box("BRIDGE GUIDE", "gear", (.12, .20, 3.0), (m + s * 1.14, q, z1 - 1.45 + up), .01, "bridge") for s in (1, -1) for q in (.8, -.8))]
    if light():
        return
    top = z1 - .23                                                                                       # what stays on the house: a collar round the column, shoes on its guides, the rams' glands
    parts += [box("BRIDGE COLLAR", "house", (2.75, .12, .16), (m, s * 1.29, top + .07), .01) for s in (1, -1)] + [box("BRIDGE COLLAR", "house", (.12, 2.7, .16), (m + s * 1.32, 0, top + .07), .01) for s in (1, -1)]
    parts += [box("BRIDGE SHOE", "steel", (.18, .34, .20), (m + s * 1.24, q, top + .09), .01) for s in (1, -1) for q in (.8, -.8)]
    for s in (1, -1):
        parts += [cyl("LIFT GLAND", "gear", (m, s * 1.55, top - .02), (m, s * 1.55, top + .18), .14, by(18, 10, 6)), cyl("LIFT RAM", "steel", (m, s * 1.55, z1 - 2.9 + up), (m, s * 1.55, z1 + .05 + up), .075, by(18, 10, 6)).moved(node="bridge")]
    q = m - 1.10                                                                                         # its oil and power: hoses clipped to the column, in a loop up into the bridge
    parts.append(box("HOSE SLOT", "black", (.40, .62, .012), (q - .42, 0, top + .012), .002))
    for y in (-.2, 0, .2):
        parts += [p.moved(node="bridge") for p in K.hose([(q - .04, y, z1 - 2.7 + up), (q - .04, y, z1 - 1.25 + up), (q - .30, y, z1 - .85 + up), (q - .42, y, z1 - .40 + up), (q - .34, y, z1 + .03 + up)], .035)]


def _low_rooms(v, g):
    a, c, w, z0, up = g.back, g.front, g.w, g.stand, 2.6 if v.lift == "up" else 0
    r = g.sill + 1.4 + up
    X = g.X
    out = [(a - .2, c + .5, -w - .35, w + .35, z0, r + .05), (X(1.8), a + .1, -g.Y(4.6), g.Y(5.4), z0, z0 + 4.4), (a - .8, a, -w, w, z0, r), (a, c, -1.5, 1.5, z0 - .6, z0 + 1)]
    return out + [(a - .9, c + .3, -w, w, r - .1, r + 9.2) if v.mast != "down" else (a - 8.6, c + .3, -w, w, r - .4, r + 7)]


# ---- box
def _box_house(v, g, parts, moves, lamps):
    X, Y, z0, z1, z2, w = g.X, g.Y, g.stand, g.z1, g.z2, g.w
    a, c = g.back, g.front
    sq = lambda *s: tuple((q, .52, .68) for q in s)                                                         # noqa: E731
    _tier(parts, moves, _oct(a, c, w, (1.6, 1.5), .5), z0, z1, {(0, 1): sq(.10, .28, .46, .82), (0, -1): sq(.18, .54, .72, .90), (1, 0): sq(.2, .5, .8), (-1, 0): sq(.24,)}, (((0, 1), .64, "door_main_p", "Door"), ((0, -1), .36, "door_main_s", "Door"), ((-1, 0), .7, "door_aft", "Door aft")), .55, gap=(.6, .85))
    b1, w1 = X(5.6), w - .75
    _tier(parts, moves, _oct(b1, c - .3, w1, (1.4, 1.4)), z1 + .04, z2 - 1.72, {(0, 1): sq(.62, .80), (0, -1): sq(.2, .4, .8), (1, 0): sq(.25, .75), (-1, 0): sq(.12, .88)}, (((0, 1), .30, "door_boat", "Door to the boat deck"),), .10, False)
    _tier(parts, moves, _oct(b1 + .8, c - .3, w1 - .1, (1.5, 1.5)), z2 - 1.70, z2, {(0, 1): (), (1, 0): ()}, (), .75, True, skip=((c - 3.5, c + 3, -9, 9),))
    # the bridge with short wings
    x1 = X(15.4)
    half = [(x1, Y(1.7)), (x1 - 1.05, Y(3.7)), (x1 - 2.4, Y(4.35)), (X(10.2), Y(4.35)), (X(9.4), Y(3.4))]
    p, mv, r, _T = G.bridge(half, z2 + .04, g.sill, g.sill + 1.45, .55, .30, .32, "aft", door_y=1.1, panes=1.25, over=.28, fascia="funnel", slope=.18, front=x1 - .50, helm=v.helm == "yes")
    parts += p
    moves.update(mv)
    _top(v, g, parts, moves, lamps, X(9.6), x1 - .2, Y(4.0), r, 6.8, (X(11.8), Y(4.35) + .52, g.sill + 1.62), (X(9.3) - .28, g.sill + 1.0), "gear")
    # funnel casing behind the bridge, its pipes
    ax, aw = X(5.9), 1.25
    p, _ = G.deckhouse([(ax, -aw), (ax + 2.6, -aw), (ax + 2.6, aw), (ax, aw)], z2 + .04, z2 + 3.1, None, mat="funnel", edge=.05, roof="black", rim=True)
    parts += p + O.exhausts((ax + 1.2, 0, z2 + 3.1), 3, .20, 1.5, -.45, .55)
    if not light():
        for s in (1, -1):
            parts += K.louvre(O.wall_of(ax + 1.3, z2 + .4, 2.0, 2.0, 90 * s, s * aw), .15, .5, 1.7, 1.1)
    # stairs outside, from deck to deck on the after side
    if not light():
        parts += K.stairs((a - 2.1, .6, z0), (a - .50, .6, z1 + .04), .75, 11, "gear") + K.stairs((b1 - .48, Y(2.7), z1 + .06), (b1 - .48, -Y(.6), z2 - 1.68), .7, 10, "gear") + F.ladder((b1 + .70, -Y(2.4), z2 - 1.66), (b1 + .70, -Y(2.4), z2 + .95), .42)
        parts += [box("LANDING", "deck", (.95, 1.0, .05), (b1 - .46, -Y(.6) - .48, z2 - 1.70), .008), box("LANDING ARM", "house", (.9, .06, .10), (b1 - .45, -Y(.6) - .30, z2 - 1.77), .005), box("LANDING ARM", "house", (.9, .06, .10), (b1 - .45, -Y(.6) - .80, z2 - 1.77), .005)]
        parts += K.rail([(b1 - .88, -Y(.6) - .05, z2 - 1.675), (b1 - .88, -Y(.6) - .92, z2 - 1.675), (b1 - .1, -Y(.6) - .92, z2 - 1.675)], 1.0, step=1.0, feet=False) + K.rail([(b1 + .06, Y(2.9), z2 - 1.68), (b1 + .06, -Y(.4), z2 - 1.68)], 1.0, step=1.3, feet=False) + K.rail([(b1 + .06, -Y(.6) - .98, z2 - 1.68), (b1 + .06, -Y(3.3), z2 - 1.68)], 1.0, step=1.3, feet=False)
        parts += O.rafts((X(9.5), -(w - .15), z1 + .04), 2, 0)
        for y in (1, -1):
            parts += K.buoy((X(8.6), y * (w + .45), z1 + .60), (0, y, .2), .34)
        _board(parts, v.name, X(9.2), w1 - .08, z2 - .42, 3.0, .52)
        for s in (1, -1):
            parts += K.louvre(O.wall_of(X(12.0), z2 - 1.7, 1.4, 1.6, 90 * s, s * (w1 - .1)), .2, .35, 1.0, .95)
    # the rescue craft on the boat deck, to port
    _craft(parts, moves, (X(7.6), w - .30, z1 + .04), .80, (X(11.0), w - .15, z1 + .04), 3.4, "crane")


def _box_rooms(v, g):
    X, Y, z0, w = g.X, g.Y, g.stand, g.w
    r = g.sill + 2.0
    return [(g.back - 2.1, g.front + .6, -w - 1.1, w + 1.3, z0, g.z1 + 4.2), (X(5.4), X(15.4) + .8, -w - .2, w + .2, g.z1, r + .1), (X(5.4), X(8.8), -1.6, 1.6, r - 1, g.z2 + 4.9),
            (X(9.0), X(15.4) + .5, -Y(4.6), Y(4.6), r - .1, r + 8.2) if v.mast != "down" else (X(1.0), X(15.4) + .5, -Y(4.6), Y(4.6), r - .1, r + 7.0)]


# ---- wide
def _wide_house(v, g, parts, moves, lamps):
    X, Y, z0, z1, z2, w = g.X, g.Y, g.stand, g.z1, g.z2, g.w
    a, c = g.back, g.front
    sq = lambda *s: tuple((q, .62, .72) for q in s)                                                         # noqa: E731
    _tier(parts, moves, _oct(a, c, w - .9, (.9, 2.6)), z0, z1, {(0, 1): sq(.35, .80), (0, -1): sq(.2, .65), (1, 0): sq(.2, .5, .8), (1, 1): sq(.5,), (1, -1): sq(.5,)}, (((-1, 0), .25, "door_main_p", "Door aft"), ((0, -1), .42, "door_main_s", "Door")), 1.0, skip=((a - 3, a + .3, -9, 9),))
    _tier(parts, moves, _oct(a + .3, c - .1, w - 1.5, (.9, 2.4)), z1 + .04, z2, {(0, 1): sq(.25, .72), (0, -1): sq(.25, .72), (1, 0): sq(.25, .75), (1, 1): sq(.5,), (1, -1): sq(.5,)}, (((-1, 0), .3, "door_boat", "Door to the boat deck"),), .9, skip=((c - 4, c + 3, -9, 9),))
    # the after deck of the house on pillars, the funnel on it
    d0, d1, d2 = X(1.9), X(2.4), X(5.65)                                                                 # to port it is broader: the rescue craft stands there
    parts += [box("BOAT DECK", "house", (a + .3 - d0, 2 * Y(4.5), .16), ((a + .3 + d0) / 2, 0, z1 - .04), .02), box("BOAT DECK TOP", "deck", (a + .1 - d0, 2 * Y(4.5) - .3, .03), ((a + .1 + d0) / 2, 0, z1 + .05), 0, seg=0)]
    parts += [box("BOAT DECK", "house", (d2 - d1, Y(1.5), .16), ((d1 + d2) / 2, Y(5.2), z1 - .04), .02), box("BOAT DECK TOP", "deck", (d2 - d1 - .1, Y(1.5), .03), ((d1 + d2) / 2 + .05, Y(5.2) - .15, z1 + .05), 0, seg=0), cyl("PILLAR", "house", (X(3.6), Y(5.5), z0), (X(3.6), Y(5.5), z1 - .1), .10, by(16, 9, 5))]
    parts += [cyl("PILLAR", "house", (x, s * Y(4.2), z0), (x, s * Y(4.2), z1 - .1), .10, by(16, 9, 5)) for x in (d0 + .4, (d0 + a) / 2) for s in (1, -1)]
    if not light():
        parts += K.rail([(a - .98, -Y(4.4), z1 + .06), (d0 + .1, -Y(4.4), z1 + .06), (d0 + .1, Y(4.4), z1 + .06), (d1 + .1, Y(4.4), z1 + .06), (d1 + .1, Y(5.85), z1 + .06), (d2, Y(5.85), z1 + .06)], 1.0, step=1.5, feet=False) + K.rail([(a - .92, -5.42, z1 + .06), (a - .92, -(w + .0), z1 + .06)], 1.0, step=1.5, feet=False)
        parts += K.stairs((a - 2.95, -5.0, z0), (a - .98, -5.0, z1 + .06), .75, 12, "gear") + K.stairs((X(4.2), -Y(3.4), z1 + .08), (a + .32, -Y(3.4), z2 + .04), .75, 12, "gear")
        parts += O.rafts((X(10.0), -(w - .55), z1 + .04), 2, 0)
        for y in (1, -1):
            parts += K.buoy((X(8.8), y * (w - .02), z1 + .60), (0, y, .2), .34)
    fx, fw = X(3.0), 1.35
    p, _ = G.deckhouse([(fx, -fw), (fx + 2.7, -fw), (fx + 2.7, fw), (fx, fw)], z1 + .06, z2 + 3.4, None, mat="house", edge=.05, roof="black", rim=False)
    parts += p + [box("FUNNEL BAND", "funnel", (2.74, 2 * fw + .04, 1.5), (fx + 1.35, 0, z2 + 1.9), .03)] + O.exhausts((fx + 1.4, 0, z2 + 3.4), 3, .21, 1.3, -.3, .6)
    if not light():
        for s in (1, -1):
            parts += K.louvre(O.wall_of(fx + 1.35, z1 + .5, 2.2, 2.0, 90 * s, s * fw), .2, .3, 1.8, 1.4)
    # the bridge: a ring of leaning glass over a narrower void
    x1 = X(14.0)
    half = [(x1, Y(2.1)), (x1 - 1.0, Y(4.4)), (x1 - 2.6, Y(5.3)), (X(9.2), Y(5.3)), (X(8.3), Y(4.3))]
    p, mv, r, _T = G.bridge(half, z2 + .04, g.sill, g.sill + 1.35, .62, .75, .34, "aft", door_y=1.5, panes=1.4, over=.30, fascia="funnel", slope=.05, front=x1 - .70, helm=v.helm == "yes")
    parts += p
    moves.update(mv)
    _top(v, g, parts, moves, lamps, X(8.5), x1 - .2, Y(5.0), r, 6.0, (X(11.2), Y(5.3) + .58, g.sill + 1.70), (X(8.2) - .30, g.sill + 1.0), "gear")
    # a closed lifeboat to fall free over the stern stands to starboard, the rescue craft to port
    parts += D.free_fall((X(4.5), Y(2.6), z1 + .06), 32, 5.0)
    _craft(parts, moves, (X(4.25), Y(4.95), z1 + .06), .70, (X(7.6), w - .45, z1 + .04), 3.3, "crane")


def _wide_rooms(v, g):
    X, Y, z0, w = g.X, g.Y, g.stand, g.w
    r = g.sill + 2.0
    return [(X(-.7), g.front + 1.1, -w - .4, w + .5, z0, g.z1 + 5.7), (X(8.0), X(14.0) + .9, -w, w, g.z1, r + .1), (X(2.4), X(6.2), -1.7, 1.7, g.z1, g.z2 + 5.0),
            (X(7.6), X(14.0) + .6, -Y(5.3), Y(5.3), r - .1, r + 8.3) if v.mast != "down" else (X(.0), X(14.0) + .6, -Y(5.3), Y(5.3), r - .1, r + 7.0)]


def _house_far(v, g):
    a, c, w, z0, s = g.back, g.front, g.w, g.stand, g.sill
    up = 2.6 if getattr(v, "lift", "") == "up" else 0
    top = s + 1.6 + up
    return slabs(("HOUSE", "house", a, c, w - .5, z0, s + up), ("GLASS BAND", "frame", c - 4.6, c + .5, w - .3, s + up, s + up + 1.25), ("ROOF", "funnel", c - 4.8, c + .7, w - .2, s + up + 1.25, top + .1), ("MAST", "gear", c - 4.2, c - 3.9, .15, top, top + 7), ("FUNNEL", "funnel", a - .5, a + 1.6, 1.1, z0 + 2, s + .6))


def INDOORS(v):
    """The lamps in her bridge at dusk."""
    m = {"coaster_low_house": Low, "coaster_box_house": Straight, "coaster_wide_house": Wide}[v._module.id]
    g = m(v.length, v.beam, v.depth, v.draught)
    x = (g.front if m is Low else g.X(13.0)) - 1.6 - (g.back + g.front) / 2
    return [(d + x, y, g.sill + .95 - g.stand + (2.6 if getattr(v, "lift", "") == "up" else 0), 90) for d in (-1.2, .6) for y in (-1.8, 1.8)]


MAST = pick("mast", "Mast on the bridge", (("up", "Upright"), ("down", "Laid down aft", .1)), "House")
HELM = pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House")
LIFT = pick("lift", "The bridge is", (("down", "Down, for low bridges and in port"), ("up", "Up, to see over her cargo", .7)), "House")
END = dict(ships=SHIPS, over=True, limits=(78000, 31000, 3000), far=_house_far)
MODULES = (
    house("coaster_low_house", "Bridge that goes up and down", Low, _low_house, lambda g: (g.back, g.front), _low_rooms, lambda g: 55 * g.kb, lambda g: (g.front - 1.0, g.sill + .6), fields=(LIFT, MAST, HELM), **END),
    house("coaster_box_house", "House of three storeys, bridge with short wings", Straight, _box_house, lambda g: (g.back, g.front), _box_rooms, lambda g: 120 * g.kb, lambda g: (g.X(14.4), g.sill + .7), fields=(MAST, HELM), **END),
    house("coaster_wide_house", "House with a round bridge, lifeboat at the stern", Wide, _wide_house, lambda g: (g.back, g.front), _wide_rooms, lambda g: 130 * g.kb, lambda g: (g.X(13.0), g.sill + .7), fields=(MAST, HELM), **END),
)
