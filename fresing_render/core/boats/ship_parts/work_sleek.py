"""The house of an offshore service ship (task 0890e1): it goes with the bow – round in front, every floor a step further back –, boats on davits in a recess at both sides, a broad bridge
that also looks aft over the working deck, slim exhausts at its back corners; a helicopter deck over the bow on the larger ones. Drawn for any breadth and length.
"""
from dataclasses import replace

import manifold3d as m3
import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K, steel_house as S
from ..cabin import ccw
from ..model import Model
from ..ship_frame import Field, House, Number, Option
from .heavy_house import BRIDGE, FLOOR
from .work_house import EAVE, BOAT, G, _boats, bridge, helideck, landings, stacks, rungs

E = np.array
STEP = .55                                                              # m a floor's front stands behind the one under it


def heli(v) -> bool:
    return v.heli == "yes" and v.floors > 3


def top(v) -> float:
    return (int(v.floors) - 1) * FLOOR


def plan(v) -> dict:
    l, w, n = v.long / 2, v.wide / 2, int(v.floors)
    half, out, tall = O.davit_room(BOAT)
    low = 1 if n < 5 else 2                                              # floors over the full breadth; the boats stand on their roof
    boats = w - out - .1 > .34 * w and 2 * half + 9 < v.long and n - 1 > low
    b = w - out - .1 if boats else w - 1.2
    step = -l + 2 * half + 1.4 if boats else -l + .30 * v.long
    x1 = l - STEP * (n - 1) - 1.6
    R = float(np.clip(.52 * v.wide, 8.0, 11.5))
    c = min(.72 * l, 9.0)
    return dict(l=l, w=w, r=w, b=b, step=step, door=-l + .30 * (2 * l - c), pipe=l - c - 1.0, low=low, boats=boats, x1=x1, x0=max(x1 - 8.8, -l + 3.7), hb=min(w - .9, 9.6), tall=tall, R=R, hx=l + .5 * R, hz=top(v) + BRIDGE + 1.1)


def total(v) -> float:
    return plan(v)["hz"] + .3 if heli(v) else top(v) + BRIDGE + .75


def nose(D, back, w, q, x=None):
    """A floor's outline: its round front ``q`` steps back, its rear at ``back``."""
    x = D["l"] - STEP * max(0, q - 1) if x is None else x
    c = min(.36 * 2 * D["l"], 9.0)
    return [(back, -w), (x - c, -w), (x - .42 * c, -.80 * w), (x - .10 * c, -.46 * w), (x, -.16 * w), (x, .16 * w), (x - .10 * c, .46 * w), (x - .42 * c, .80 * w), (x - c, w), (back, w)]


def _floors(v, D, parts, many):
    l, w, b, step, low, n = D["l"], D["w"], D["b"], D["step"], D["low"], int(v.floors) - 1
    for q in range(n):
        z = q * FLOOR
        P = nose(D, -l, w, q) if q < low else [(-l, -b), (step, -b), *nose(D, step, w, q)[0:-1], (step, w), (step, b), (-l, b)]
        dress = "topside" if v.dress == "hull" and q < low else "upper"
        W = S.Walls(P, z - (.02 if q else 0), z + FLOOR - (.02 if q == n - 1 else 0), mat=dress)
        for i in range(len(W.P)):
            o, u, m, L = W.edge(i)
            aft, side = m[0] < -.9, abs(m[1]) > .9
            hung = []
            if side and q < low:                                         # nothing behind the pipes, the buoy, the locker
                hung = [(x, m[1] * w) for x in (D["pipe"] + .15, D["door"] + 1.4, D["door"] + 2.5, *((step - .9,) if D["boats"] else ()))]
            if aft and L > 4:
                hung = [(-l, y) for y in (-.73 * b - .5, -.73 * b + .5, .78 * b, .78 * b + .7)]
            if L < 1.8:
                continue
            if aft and L > 4 or abs(m[1]) > .999 and L > 5 and q == 0:
                at = L * .42 if aft else abs(D["door"] - o[0])
                W.door(i, at, z + .04, .4 if q == 0 else 0)
                hung = [*hung, tuple((o + u * at)[:2])]
            if aft and q == 0:
                for y in (.73 * b, -.73 * b):
                    W.louvre(i, abs(y - o[1]), 1.0, 1.8, 1.5)
                continue
            if m[0] > .3 and q in (1, n - 1):                            # day rooms and cabins of the officers look forward: broad panes, one beside the other
                k = max(1, int((L - .5) / 1.75))
                for c in (np.arange(k) - (k - 1) / 2) * min(2.1, L / k) + L / 2:
                    W.window(i, c, z + 1.72, 1.45, 1.15, .18)
                continue
            W.row(i, z + S.SILL + S.HIGH / 2, 5 + 31 * i + 7 * q, hung, step=2.4 if m[0] > .3 else 2.9)
        parts += W.parts()
        many += W.many
        if K.light():
            continue
        Q = [tuple(e) for e in W.P]
        c = m3.CrossSection([ccw(S.offset(Q, .10))])                       # a slim deck edge over every floor
        parts.append(S.extruded("HOUSE LEDGE", "band" if q == low - 1 and v.dress == "hull" else "upper", c - m3.CrossSection([ccw(S.offset(Q, -.30))]), z + FLOOR - .13, z + FLOOR + .05))
        if 1 <= q < n:                                                   # the step before it: a rail on the roof of the floor below
            inner, outer = P, nose(D, step, w, q - 1)
            del inner
            e = [p for p in outer if p[0] > D["l"] - 9.5]
            many += K.guard([(x - .22 * (1 if abs(y) < .5 * w else .6), y * .985, z + .05) for x, y in e[1:-1]]) if q > 1 else []
    if D["boats"]:                                                       # the deck the boats stand on
        parts += S.deck_plate([(-l - EAVE, -w - EAVE), (step, -w - EAVE), (step, w + EAVE), (-l - EAVE, w + EAVE)], low * FLOOR + .06, .24)
        many += K.guard([(-l + .1, -w + .1, low * FLOOR + .05), (-l + .1, -b + .1, low * FLOOR + .05)]) + K.guard([(-l + .1, w - .1, low * FLOOR + .05), (-l + .1, b - .1, low * FLOOR + .05)])


def _things(v, D, parts, many, lamps):
    """On the walls and in front: pipes, lockers, lifebuoys, lamps, ladders."""
    l, w, b, step, low, t = D["l"], D["w"], D["b"], D["step"], D["low"], top(v)
    if K.light():
        return
    if v.long > 17:                                                    # (the smallest have their stairs inside: the deck begins right behind the house)
        landings(l, b, int(v.floors), t, parts, many)
    for s in (-1, 1):
        if D["boats"]:                                                   # up to the deck the boats stand on
            many += [("hoop", {}, [(step - .9, s * w, z, s * np.pi / 2) for z in rungs(low * FLOOR + .6)])]
        parts += S.pipes([(D["pipe"] + .3, s * (w + .09), .1), (D["pipe"] + .3, s * (w + .09), low * FLOOR - .3)], .06, 3, .2, "topside" if v.dress == "hull" else "upper", (-1, 0, 0)) + S.cabinet((D["door"] + 2.5, s * w, .9), (.8, .25, .9), 90 * s) + F.lifebuoy((D["door"] + 1.4, s * w, 1.45), (0, s, 0))
        parts += S.cabinet((l, s * .10 * w, .9), (.7, .25, 1.0), 0, "red" if s > 0 else "white")
        parts += [PL.slab("WALL LAMP", "white", q - .16, q + .16, *sorted((s * w, s * (w + .15))), 2.45, 2.58, 0) for q in np.arange(-l + 2, step, 5.0)]


def _above(v, D, parts, many, lamps):
    """The deck round the bridge, the room behind it with panes aft, exhausts at both corners, lamps over the working deck."""
    l, w, b, step, t = D["l"], D["w"], D["b"], D["step"], top(v)
    n = int(v.floors) - 1
    P = [(-l, -b), (step, -b), *nose(D, step, w, n - 1)[0:-1], (step, w), (step, b), (-l, b)]
    parts += S.deck_plate(S.offset(P, EAVE), t + .06, .28)
    z = t + .06
    front = [p for p in P if p[0] > D["x1"] - 4]
    many += K.guard([(x - .15, y * .985, z) for x, y in front]) if len(front) > 1 else []
    many += K.guard([(-l + .1, -b + .1, z), (step + .1, -b + .1, z), (step + .1, -w + .1, z), (D["x0"], -w + .1, z)]) + K.guard([(-l + .1, b - .1, z), (step + .1, b - .1, z), (step + .1, w - .1, z), (D["x0"], w - .1, z)]) + K.guard([(-l + .1, -b + .1, z), (-l + .1, b - .1, z)])
    a0, a1, h = D["x0"] - 4.2, D["x0"] + .3, BRIDGE - .2                    # the after bridge
    y = min(D["hb"] - 1.2, b)
    if a0 > -l + 2.6:
        W = S.Walls([(a0, -y), (a1, -y), (a1, y), (a0, y)], z, z + h)
        for i in range(4):
            _o, _u, m, L = W.edge(i)
            if m[0] < -.9:
                k = max(2, int((L - .6) / 1.9))
                for c in (np.arange(k) - (k - 1) / 2) * (L - .5) / k + L / 2:
                    W.window(i, c, z + 1.80, min(1.65, (L - .5) / k - .22), 1.30, .10)
            elif abs(m[1]) > .9:
                W.window(i, .5 * L, z + 1.80, 1.5, 1.30, .10)
        parts += W.parts()
        many += W.many
        parts += [S.extruded("EYEBROW", "funnel", [(a0 - .8, -y - .3), (a1, -y - .3), (a1, y + .3), (a0 - .8, y + .3)], z + h, z + h + .26)]
        many += K.guard([(a1 - .2, -y, z + h + .26), (a0 - .6, -y, z + h + .26), (a0 - .6, y, z + h + .26), (a1 - .2, y, z + h + .26)])
        lamps += [F.flood(parts, f"flood.work.{i}", (a0 - .85, q * y, z + h + .12), (-1, 0, -.85), .55, .42) for i, q in enumerate((-.8, -.27, .27, .8))]
    for s in (-1, 1):
        stacks((-l + 1.9, s * (b - 1.05), z), 2, 3.0, parts, many, wide=1.9)
    if K.light():
        return
    for s in (-1, 1):
        x = D["x1"] - 3.0
        lamps.append(F.nav(parts, "side.L" if s > 0 else "side.R", "side_red" if s > 0 else "side_green", (x, s * (D["hb"] + .55), z + BRIDGE + .1), d=.24, h=.30, board=True))
        parts.append(PL.slab("LAMP ARM", "upper", x - .3, x + .3, *sorted((s * (D["hb"] - .3), s * (D["hb"] + .72))), z + BRIDGE - .12, z + BRIDGE - .06, 0))
    if a0 - (-l + 3.6) > 2.5:
        parts += [PL.rbox("DECK BOX", "upper", (1.9, 1.4, 1.2), (a0 - 1.8, 0, z + .6), .05, 1)] + F.vent((a0 - 1.6, 1.9, z), .8, .14, 180)


def _make(v):
    parts, many, moves, lamps = [], [], {}, []
    D = plan(v)
    lamps.append(S.rooms_lit(parts, (0, 0, 3)))
    _floors(v, D, parts, many)
    if D["boats"]:
        ps, ms, mv, z = [], [], {}, D["low"] * FLOOR + .05
        from .heavy_house import _Like
        _boats(_Like(floors=max(3, int(v.floors) - D["low"])), D, ps, ms, mv)
        parts += [p.moved(t=(0, 0, z), node=p.node) for p in ps]
        many += K.moved_many(ms, E([0, 0, z]))
        moves.update({n: replace(m, at=(m.at[0], m.at[1], m.at[2] + z)) for n, m in mv.items()})
    _things(v, D, parts, many, lamps)
    bridge(v, D, top(v), parts, many, lamps, moves)
    _above(v, D, parts, many, lamps)
    if heli(v):
        z = FLOOR + .06
        x = D["l"] - STEP - .4
        helideck((D["hx"], 0, D["hz"]), D["R"], [(x, s * .10 * D["R"], z) for s in (-1, 1)] + [(D["x1"] + .9, s * .42 * D["R"], top(v) + .06) for s in (-1, 1)], parts, many, lamps)
    logo = [((-D["l"] + .45 * (D["step"] + D["l"]), s * (D["w"] + .06), .55 * FLOOR + (FLOOR if D["low"] > 1 else 0)), (0, s, 0), 6.0, 1.7) for s in (1, -1)]
    return O.lean(Model(S._joined(parts), (), lamps, moves, logo, (), K.gather([q for q in many if q[2]])))


def _rooms(v):
    D, t = plan(v), top(v)
    l, w, b, step, low = D["l"], D["w"], D["b"], D["step"], D["low"] * FLOOR
    zr = t + BRIDGE + .75
    out = [(-l - .2, l + .35, -w - .35, w + .35, 0, low + .1), (-l - (1.7 if v.long > 17 else .25), step, -b - 1.5, b + 1.5, 0, t), (step - .3, l + .1, -w - .3, w + .3, low, t + 1.3), (-l - .1, min(D["x0"] + 1, -l + 3.4), -b - .2, b + .2, t, t + 6.2)]
    out += [(-l - .2, step + .3, *sorted((s * (b - .1), s * (w + .3))), low - .1, low + D["tall"] + .1) for s in (1, -1)] if D["boats"] else [(-l - .2, step + .3, -w - .3, w + .3, low - .1, low + 1.3)]
    out += [(D["x0"] - 5.2, D["x1"] + 2.3, -D["hb"] - 1.9, D["hb"] + 1.9, t, zr - .16), (D["x1"] - 2.3, D["x1"] + 2.3, -D["hb"] - 1.9, D["hb"] + 1.9, zr - .2, zr + 1.9), (D["x0"] - 5.2, D["x0"] + .3, -D["hb"] - 1.9, D["hb"] + 1.9, zr - .2, zr + 1.2),
            *((D["x0"] - .9, D["x1"] + 2.3, *sorted((s * (D["hb"] + 1.9), s * (D["hb"] - .4))), zr - .2, zr + 1.2) for s in (1, -1))]
    a0 = D["x0"] - 4.2
    if a0 - (-l + 3.6) > 2.5:
        out.append((a0 - 2.9, a0, -1.3, 2.8, t, t + 1.8))
    if heli(v):
        R = D["R"] + 1.75
        out += [(D["hx"] - R, D["hx"] + R, -R, R, D["hz"] - 1.2, D["hz"] + .4), (D["x1"] - .2, l + .05, -.65 * D["R"], .65 * D["R"], FLOOR, D["hz"]), (l, D["hx"] + .3 * D["R"], -.65 * D["R"], .65 * D["R"], FLOOR + 2.0, D["hz"])]
    return tuple(out)


MODULE = House("work_sleek", "Round-fronted house with a bridge that looks both ways", _make, normal=1.7, places=("fore",), ships=(50, 200), share=.62, weight=0, asks=("beam",), rooms=_rooms, size=lambda v: (v.long, v.wide, total(v)), front=lambda v: v.long / 2 + .3,
               roof=lambda v: (plan(v)["x0"] + .3, plan(v)["x1"] - 2.3, plan(v)["hb"] - .4, top(v) + BRIDGE + .58), eye=lambda v: (plan(v)["x1"], top(v) + 1.8), high=lambda v: .45 * total(v), mass=lambda v: .085 * v.long * v.wide * top(v) + 40,
               fields=(Number("floors", "Floors with the bridge", 3, 8, 1, "", True, G), Number("wide", "Breadth", 9, 40, .1, "m", True, G), Number("long", "Length", 11.5, 44, .1, "m", True, G),
                       Field("heli", "Helicopter deck over the bow", (Option("no", "No"), Option("yes", "Yes", .6)), True, G),
                       Field("dress", "Broad lower floors", (Option("hull", "In the hull's colour, a stripe over them"), Option("white", "In the house's colour", .7)), True, G)),
               auto={"floors": lambda f: 5, "wide": lambda f: min(f["wide"], .97 * f["beam"]), "long": lambda f: float(np.clip(f["bed"] - 1.0 if f["bed"] < 18 else max(17.0, f["bed"] - 2.9), 11.5, 36)), "heli": lambda f: "yes" if f["beam"] > 21 else "no"})
