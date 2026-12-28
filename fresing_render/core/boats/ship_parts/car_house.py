"""A car carrier's house (task 0890b): a bridge right across the beam on the raised fore part of her box, its ends over the water, and one low row of cabins behind it."""
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ..model import Model
from ..ship_frame import House, Number
from . import heavy_house as H

E = np.array
G = "House"
STEP, DEEP = 1.15, 8.4                                                   # how high the bridge's floor lies over the deck; the bridge from back to front


def _bridge_at(v) -> tuple:
    """(back, front, half its breadth, half the breadth of its flat front, its floor)"""
    l, b = v.long / 2, v.beam / 2 + 1.7
    return l - 1.9 - DEEP, l - 1.9, b, b - 1.7, STEP + .06


def _high(v) -> float:
    return STEP + .06 + H.BRIDGE + .52


def _cabins(v, parts, many):
    """The low row of cabins: windows and doors, what hangs on its walls, its roof with rails and the housings of the air plant."""
    x0, x1, _b, _hf, _t = _bridge_at(v)
    l, w, h = v.long / 2, v.wide / 2, int(v.floors) * H.FLOOR + .1
    if x0 + l < 2.4:                                                    # (a short ship's crew lives under the bridge)
        return
    W = S.Walls([(-l, -w), (x0, -w), (x0, w), (-l, w)], 0, h - .08)
    size = (.85, .80) if v.panes == "large" else ()
    for i in range(4):
        _o, _u, n, L = W.edge(i)
        if n[0] > .9:
            continue
        for q in range(int(v.floors)):
            shut = []
            if q == 0:
                doors = (L * .24, L * .76) if n[0] < -.9 else (L * .5,)
                for s in doors:
                    W.door(i, s, .04)
                    shut.append((s, .9))
            W.row(i, q * H.FLOOR + S.SILL + S.HIGH / 2, 10 * i + q, shut, size)
    parts += W.parts()
    many += W.many
    if not K.light():
        parts += S.dress(W, int(v.floors), H.FLOOR, 31, thin=True)
    parts += S.deck_plate([(-l, -w), (x0, -w), (x0, w), (-l, w)], h, .16)
    many += K.guard([(x0 - .1, -w + .1, h), (-l + .1, -w + .1, h), (-l + .1, w - .1, h), (x0 - .1, w - .1, h)])
    if not K.light() and x0 + l > 5:
        for x, y in ((-.55, .45), (-.55, -.10), (-.15, .5)):            # the air plant, its ducts
            cx, cy = x * l, y * w
            parts += [PL.rbox("AIR PLANT", "upper", (2.6, 1.7, 1.25), (cx, cy, h + .75), .05, 2), PL.slab("AIR PLANT FOOT", "gear", cx - 1.2, cx + 1.2, cy - .8, cy + .8, h, h + .14, 0)]
            parts += [PL.cyl("AIR FAN", "dark", (cx + g, cy, h + 1.36), (cx + g, cy, h + 1.385), .48, 18) for g in (-.6, .6)] + F.louvre((cx - 1.31, cy, h + .75), 1.3, .8, 180, 6)
        for y in (-.62, -.30, .72):
            parts += F.vent((.05 * l, y * w, h), 1.1, .16, 0, "upper")
        parts += S.stairs(-l - 1.0 - .8, w - 1.4, 0, h, 1) if v.long > 40 else F.ladder((-l - .02, .5 * w, .2), (-l - .02, .5 * w, h + 1.0))
        parts += F.raft((-l + 1.0, -.72 * w, h + .4), 90) + F.raft((-l + 1.0, -.44 * w, h + .4), 90)


def _make(v):
    parts, many, moves, lamps = [], [], {}, []
    x0, x1, b, hf, t = at = _bridge_at(v)
    lamps.append(S.rooms_lit(parts, (0, 0, 2)))
    _cabins(v, parts, many)
    cut = b - hf
    P = [(x0, -b), (x1 - .85 * cut, -b), (x1, -hf), (x1, hf), (x1 - .85 * cut, b), (x0, b)]
    H._bridge(v, parts, many, lamps, moves, at=at)
    # what it stands on: a step of plate, brackets under the ends that hang over her side
    parts.append(S.extruded("BRIDGE STEP", "upper", E([(x0 + .12, -v.beam / 2 + .3), (x1 - .85 * cut, -v.beam / 2 + .3), (x1 - .12, -hf + .3), (x1 - .12, hf - .3), (x1 - .85 * cut, v.beam / 2 - .3), (x0 + .12, v.beam / 2 - .3)]), 0, t - .02))
    parts.append(S.extruded("BRIDGE DECK EDGE", "upper", S.offset(E(P), .10), t - .16, t + .02))
    for s in (-1, 1):
        at_ = (x1 - .85 * cut - .9, s * (b + .06), t + .55)
        lamps.append(F.nav(parts, "side.L" if s > 0 else "side.R", "side_red" if s > 0 else "side_green", (at_[0], s * (b + .22), at_[2]), d=.24, h=.30, board=True))
        parts.append(PL.slab("LAMP ARM", "upper", at_[0] - .3, at_[0] + .3, *sorted((s * (b - .05), s * (b + .40))), at_[2] - .22, at_[2] - .16, 0))
        if not K.light():
            for x in np.linspace(x0 + .8, x1 - .85 * cut - .6, 4):      # a drip edge, a lamp that shines down her side, steps to the wing door
                parts.append(PL.slab("WING BEAM", "upper", x - .04, x + .04, *sorted((s * (v.beam / 2 - .3), s * (b + .06))), t - .40, t - .14, 0))
            parts += [PL.slab("DOOR STEP", "gear", x0 - .02 - .30 * (3 - i), x0 + .3 - .30 * (3 - i), *sorted((s * (v.wide / 2 + 1.0), s * (v.wide / 2 + 2.0))), .24 * i, .24 * i + .06, 0) for i in range(1, 3)]
    # her front, seen from the bow: a deck to wash the panes from, with its rail
    parts += S.deck_plate([(x1 - .2, -hf), (x1 + 1.35, -hf * .97), (x1 + 1.35, hf * .97), (x1 - .2, hf)], t - .10, .10)
    many += K.guard([(x1 + 1.28, -hf * .96, t - .10), (x1 + 1.28, hf * .96, t - .10)])
    if not K.light():
        parts += [PL.slab("WASH DECK FOOT", "upper", x1 + .1, x1 + 1.2, y - .04, y + .04, 0, t - .2, 0) for y in np.linspace(-hf * .9, hf * .9, max(4, round(hf / 1.6)))]
    logo = [((x0 + .1, s * (b + .05), t + .5), (0, s, 0), 2.0, .8) for s in ()]
    return PL.trimmed(Model(S._joined(parts), (), lamps, moves, logo, (), K.gather([q for q in many if q[2]])))


def _rooms(v):
    x0, x1, b, hf, t = _bridge_at(v)
    l, w, h = v.long / 2, v.wide / 2, int(v.floors) * H.FLOOR
    top = _high(v)
    return ((-l - .5, x0, -w - .35, w + .35, 0, h + 2.2), (x0 - .75, x1 + 1.5, -v.beam / 2, v.beam / 2, 0, top), (x0 - 1.3, x1 + 2.15, -b - 1.8, b + 1.8, 1.02, top + .02), (x1 - 1.45, x1 + 1.0, -b, b, 1.02, top + 1.8), (x0 - 1.0, x0, w, v.beam / 2, 0, 1.0))


MODULE = House("car_bridge", "Bridge across her whole beam, cabins behind", _make, normal=1.7, places=("fore",), ships=(100, 270), share=.62, weight=0, asks=("beam",), rooms=_rooms, size=lambda v: (v.long, v.wide, _high(v)),
               roof=lambda v: (_bridge_at(v)[0] + .2, _bridge_at(v)[1] - 1.6, v.beam / 2 - .8, _high(v)), eye=lambda v: (_bridge_at(v)[1], STEP + 1.8), high=lambda v: 1.8, mass=lambda v: .12 * v.long * v.wide * 3 + 60,
               fields=(Number("floors", "Floors of cabins", 1, 3, 1, "", True, G), Number("wide", "Breadth of the cabins", 8, 34, .1, "m", True, G), Number("long", "Length", 11, 34, .1, "m", True, G), H.PANES),
               auto={"floors": lambda f: 1, "wide": lambda f: min(f["wide"], .62 * f["beam"]), "long": lambda f: float(np.clip(.105 * f["length"], 11.2, 26))})
