"""Houses of bigger ships (task 0890a): floors one above the other with real windows, walks and stairs, the bridge with its wings on top."""
import math

import numpy as np

from .. import fit as F, ship_kit as K
from ...vehicles.kit import rbox, tube
from ..cabin import Cabin, Ring
from ..model import Model
from ..ship_frame import Field, House, Number, Option

G = "House"
STEP = 2.9


def high(v) -> float:
    return STEP if v.beam > 11 else 2.45


def top(v) -> float:
    """The bridge's floor."""
    return (int(v.floors) - 1) * high(v)


def bridge(v) -> tuple:
    """The bridge room: from, to, half its breadth."""
    l = min(.80 * v.long, max(5.0, .62 * v.long), 14.0)
    x1 = v.long / 2 - (.3 if v.style != "sleek" else .04 * v.long + .6)
    return x1 - l, x1, min(v.wide / 2 - (.6 if v.wide > 8 else .15), 11.0 if v.bridge != "closed" else 99)


def reach(v) -> float:
    """How far out its wings go."""
    return bridge(v)[2] if v.bridge == "none" else max(v.wide, v.beam) / 2


def total(v) -> float:
    return top(v) + high(v) + .15


def _rooms(v):
    t = top(v)
    l, w = v.long / 2, v.wide / 2
    x0, x1, wb = bridge(v)
    lean = .30 if v.style != "sleek" else .55
    low = [(-l, l, -w, w, 0.0, max(t, .5))] if t > 0 else []
    r = reach(v)
    shut = v.bridge == "closed"                                         # closed wings have a roof, open ones a breastwork
    wing = [(x1 - WING - .2, x1 + (lean + .05 if shut else .1), -r - .5, r + .5, t - .3, total(v) + .02 if shut else t + 1.8)] if v.bridge != "none" and r > w and t > 0 else []
    return (*low, (min(x0 - .35, -l if t == 0 else x0), max(x1 + lean + .45, l if t == 0 else 0), -max(w, wb + .4), max(w, wb + .4), t, total(v) + .02), *wing)


WING = 3.6


def _outline(v, k):
    """The floor's walls: the sleek front leans back floor by floor and has cut corners."""
    l, w = v.long / 2, v.wide / 2
    back = -l + (1.6 if v.long > 9 else 1.15)
    if v.style == "sleek":
        f = l - .05 * v.long * k / max(1, v.floors - 1)
        c = min(.22 * v.wide, 3.5)
        return [(back, -w), (f - c, -w), (f, -w + c), (f, w - c), (f - c, w), (back, w)]
    return [(back, -w), (l - .3, -w), (l - .3, w), (back, w)]


def _house(v):
    h, n, t = high(v), int(v.floors), top(v)
    l, w = v.long / 2, v.wide / 2
    parts, many, moves, lamps = [], [], {}, []
    back = _outline(v, 0)[0][0]
    for k in range(n - 1):
        P = _outline(v, k)
        z = k * h
        parts.append(K.plate("HOUSE", "house", P, z, z + h))
        for a, b in zip(P, P[1:] + P[:1]):
            aft = a[0] == b[0] == back
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if k == 0 and not aft and v.beam > 15:                      # the lowest floor at the sides: portholes
                many += K.windows(a, b, z + 1.65, .5, .5, 3.6, 1.5, "round")
            elif L > 2.6 and not (aft and k == 0):
                many += K.windows(a, b, z + 1.55, .75 if h < 2.8 else .9, .85 if h < 2.8 else 1.1, 2.2 if h < 2.8 else 2.7, 1.1)
        # the walk behind it, with its stairs
        if k:
            parts.append(K.slab("WALK", "deck", -l, back + .05, -w, w, z - .12, z))
            many += K.guard([(back, w - .05, z), (-l + .06, w - .05, z), (-l + .06, -w + .05, z), (back, -w + .05, z)])
        many += K.door((back - .01, -.28 * w, z), math.pi) + K.door((back - .01, .28 * w, z), math.pi)
        run = min(h * .95, w - 1.0)
        s = 1 if k % 2 else -1
        y = s * (w - .5)
        if run > 1.4:
            parts += K.stair((back - .75, y - s * run, z), (back - .75, y, z + h), .7)
        if not K.light():
            parts.append(K.slab("DECK EDGE", "house", back, _front(P) + .12, -w - .12, w + .12, z + h - .16, z + h - .02, .03) if v.style != "sleek" else
                         K.plate("DECK EDGE", "house", [(x + (.10 if x > 0 else 0), y + .10 * np.sign(y)) for x, y in P], z + h - .16, z + h - .02))
    # the deck the bridge stands on, and its wings
    x0, x1, wb = bridge(v)
    r = reach(v)
    if n > 1:
        f = _front(_outline(v, n - 2))
        parts.append(K.slab("BRIDGE DECK", "deck", -l, f + .1, -w, w, t - .1, t + .02))
        for s in (-1, 1):
            many += K.guard([(x1 - (WING if v.bridge != "none" else -.2), s * (w - .06), t), (-l + .06, s * (w - .06), t)])
        many += K.guard([(-l + .06, -w + .06, t), (-l + .06, w - .06, t)])
    c = min(.18 * wb, 1.6)
    lean = .30 if v.style != "sleek" else .55

    def ring(z, out):
        return Ring(z, ((x0, -wb), (x1 - c + out, -wb - out * .4), (x1 + out, -wb + c), (x1 + out, wb - c), (x1 - c + out, wb + out * .4), (x0, wb)))
    sill = 1.05
    C = Cabin([ring(t, 0), ring(t + sill, 0), ring(t + h, lean)], .10, open_to=t + .9)
    pane = 1.35 if h > 2.6 else 1.0
    for i, w0 in ((0, x1 - c - x0), (1, c * 1.4), (2, 2 * (wb - c)), (3, c * 1.4), (4, x1 - c - x0), (5, 2 * wb)):
        if w0 < .7:
            continue
        m = max(1, int(w0 / pane))
        C.row(1, i, m if not K.light() else min(m, 5), .06, .74, .02 if m > 1 else .06, .12 * pane / w0, r=.05, frit=.03)
    parts += C.parts()
    roof = t + h
    parts.append(K.slab("BRIDGE ROOF", "house", x0 - .3, x1 + lean + .25, -wb - .35, wb + .35, roof - .02, roof + .15, .05))
    if not K.light():
        parts += [tube("ROOF RAIL", "rail", [(x0, s * wb, roof + .15), (x0, s * wb, roof + .55), (x1, s * wb, roof + .55), (x1, s * wb, roof + .15)], .025, 6) for s in (-1, 1)]
        for y in np.linspace(-wb * .8, wb * .8, max(3, int(wb))):
            parts.append(tube("CONSOLE", "dark", [(x1 - .9, y - .5, t + 1.0), (x1 - .9, y + .5, t + 1.0)], .22, 6))
    side_at = (x1 - .6, r - .1, t + 1.55)
    if v.bridge != "none":
        a, b = x1 - WING, x1
        for s in (-1, 1):
            y0, y1 = (wb, r)
            if y1 - y0 < .8:
                continue
            lo, hi = sorted((s * y0, s * y1))
            parts.append(K.slab("WING", "house", a, b, lo, hi, t - .14, t + .02, .04))
            if v.bridge == "closed" and y1 - y0 > 2.2:
                W = Cabin([Ring(t, ((a, lo), (b, lo), (b, hi), (a, hi))), Ring(t + sill, ((a, lo), (b, lo), (b, hi), (a, hi))), Ring(t + h - .1, ((a, lo), (b + lean * .8, lo), (b + lean * .8, hi), (a, hi)))], .08, open_to=t + .9)
                m = max(1, int((hi - lo) / pane))
                for i, q in ((0, 2), (1, m), (2, 2), (3, m)):
                    W.row(1, i, q, .06, .80, .03, .12 / q, r=.05, frit=.03)
                parts += W.parts()
                parts.append(K.slab("BRIDGE ROOF", "house", a - .15, b + lean, lo - .1, hi + .1, t + h - .12, t + h + .02, .04))
            else:                                                      # an open wing: a closed breastwork, a box for the controls
                parts += [K.slab("WING", "house", b - .06, b, lo, hi, t, t + 1.15), K.slab("WING", "house", a, a + .06, lo, hi, t, t + 1.15), K.slab("WING", "house", a, b, s * y1 - .03, s * y1 + .03, t, t + 1.15)]
                if not K.light():
                    parts.append(rbox("WING CONSOLE", "house", (.5, .5, 1.1), (b - .5, s * (y1 - .6), t + .55), .05, 1))
            if y1 > v.wide / 2 + 1.5 and t > 3:                        # props under it
                for x in (a + .4, b - .4):
                    parts.append(tube("WING STAY", "house", [(x, s * (v.wide / 2 - .05), t - min(2.4, .45 * (y1 - v.wide / 2) + 1)), (x, s * (y1 - .5), t - .12)], .10, 4 if K.light() else 8))
    lamps += [F.nav(parts, "side.L", "side_red", side_at, d=.22, h=.28, board=True), F.nav(parts, "side.R", "side_green", (side_at[0], -side_at[1], side_at[2]), d=.22, h=.28, board=True)]
    for s in (-1, 1):                                                  # what holds them on the walls
        y = s * abs(side_at[1])
        parts.append(K.slab("LAMP ARM", "house", side_at[0] - .12, side_at[0] + .12, *sorted((y + s * .1, y - s * .55)), side_at[2] - .24, side_at[2] - .15, 0))
        parts += [K.slab("LAMP ARM", "house", *sorted(q), s * wb * .6 - .04, s * wb * .6 + .04, z - .16, z - .08, 0) for q, z in (((x0 - .42, x0 + .1), roof - .1), ((x1 + .1, x1 + lean + .42), roof - .05))]
        lamps += [F.flood(parts, f"flood.aft.{s}", (x0 - .35, s * wb * .6, roof - .1), (-1, 0, -.7), .4, .3), F.flood(parts, f"flood.fore.{s}", (x1 + lean + .35, s * wb * .6, roof - .05), (1, 0, -.7), .4, .3)]
    return Model(parts, (), lamps, moves, [((_front(_outline(v, 0)) + .02, 0, .55 * t), (1, 0, 0), .5 * v.wide, .4 * t)] if t > 3 else [], (), K.gather(many))


def _front(P):
    return max(x for x, _y in P)


def _t(v):
    return .10 * v.long * v.wide * high(v) * v.floors


def _make(id, label, style, floors, long, share, places, ships, weight, bridges, **kw):
    names = {"open": "Open wings", "closed": "Closed wings over the whole beam", "none": "No wings"}
    return House(id, label, _house, weight=weight, asks=("beam",), places=places, ships=ships, share=share, mass=_t, rooms=_rooms, size=lambda v: (v.long, v.wide, total(v)), roof=lambda v: (bridge(v)[0], bridge(v)[1], bridge(v)[2], total(v)),
                 eye=lambda v: (bridge(v)[1] - .5, top(v) + 1.7), high=lambda v: .45 * total(v),
                 fields=(Number("floors", "Floors with the bridge", *floors, 1, "", True, G), Number("wide", "Breadth", 2.4, 70, .1, "m", True, G), Number("long", "Length", *long, .1, "m", True, G),
                         Field("bridge", "Bridge", tuple(Option(b, names[b]) for b in bridges), True, G), Field("style", "Front", (Option(style, {"plain": "Upright", "sleek": "Leaning back"}[style]), *(Option(q, t, .2) for q, t in (("plain", "Upright"), ("sleek", "Leaning back")) if q != style)), True, G)), **kw)


MODULES = (
    _make("tower", "House with bridge", "plain", (2, 11), (6, 40), .8, ("aft", "fore", "middle", "side"), (45, 500), 1.0, ("open", "closed", "none"),
          auto={"floors": lambda f: round(2.0 + f["length"] / 38), "wide": lambda f: min(f["wide"], .78 * f["beam"]), "long": lambda f: float(np.clip(.075 * f["length"], 8, 17))}),
    _make("across", "House across the whole beam", "plain", (3, 12), (7, 30), 1.0, ("aft", "fore", "middle"), (90, 500), .4, ("closed", "open", "none"),
          auto={"floors": lambda f: round(3 + f["length"] / 45), "wide": lambda f: min(f["wide"], f["beam"] - 1.0), "long": lambda f: float(np.clip(.045 * f["length"], 9, 16))}),
    _make("sleek", "Long house at the bow", "sleek", (2, 9), (8, 45), .86, ("fore", "aft", "middle"), (30, 260), .6, ("closed", "none", "open"),
          auto={"floors": lambda f: round(2.3 + f["length"] / 42), "wide": lambda f: min(f["wide"], .84 * f["beam"]), "long": lambda f: float(np.clip(.17 * f["length"], 8, 34))}),
    _make("low", "Low wheelhouse", "plain", (1, 3), (4, 16), .72, ("aft", "fore", "middle"), (24, 150), .4, ("none", "open"),
          auto={"floors": lambda f: 2, "wide": lambda f: min(f["wide"], .74 * f["beam"]), "long": lambda f: float(np.clip(.09 * f["length"], 6, 11))}),
)
