"""The tall white block of a cargo ship (task 0890d): floors of cabins with their windows, open wings to her full beam, boats at its sides or none (she then has one on a slide), stairs outside at the
back; and the funnel on the casing of the engine room behind it, or far aft on its own. The pieces are those of ``heavy_house``; what makes it this ship's is its shape."""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part
from ..cabin import ccw
from ..model import Model
from ..ship_frame import Field, Funnel, House, Number, Option
from . import heavy_house as H

E = np.array
G = "House"


LINK = 2.62                                                             # from its back wall to the casing behind it


def _like(v):
    return H._Like(long=v.long, wide=v.wide, beam=v.beam, floors=int(v.floors) + 1, panes=v.panes, lift="none", tidy=True, walks=v.boats == "sides", words=(1, 2) if v.words == "yes" else ())


def _bridge_at(v) -> tuple:
    """(back, front, half its breadth, half the breadth of its flat front, its deck)"""
    l, w = v.long / 2, v.wide / 2
    hb = w - (2.2 if w > 9 else .9)
    return max(-l + 1.2, l - 10.2), l - 1.7, hb, max(.56 * w, hb - 2.6), H.top(_like(v)) + .06


def _total(v) -> float:
    return H.total(_like(v))


def _stairs(v, q, parts, many):
    """Outside at the back: a landing to every floor's door, flights between them from side to side."""
    b, _w, _s, _r = H.main(q)
    l, d = v.long / 2, 1.5
    n = int(v.floors)
    y0, y1 = max(-b + .3, -4.6), min(b - .3, 4.6)
    for k in range(1, n + 1):
        z = k * H.FLOOR
        if k < n:
            parts += S.deck_plate([(-l - d, y0), (-l, y0), (-l, y1), (-l - d, y1)], z, .10)
            if v.behind:                                               # a way over to the casing with the funnel
                parts += S.deck_plate([(-l - LINK, -.8), (-l - d + .02, -.8), (-l - d + .02, .8), (-l - LINK, .8)], z, .10)
                for g in (-1, 1):
                    many += K.guard([(-l - .05, y1 - .05 if g > 0 else y0 + .05, z), (-l - d + .06, y1 - .05 if g > 0 else y0 + .05, z), (-l - d + .06, .75 * g, z), (-l - LINK + .03, .75 * g, z)])
            else:
                many += K.guard([(-l - .05, y0 + .05, z), (-l - d + .06, y0 + .05, z), (-l - d + .06, y1 - .05, z), (-l - .05, y1 - .05, z)])
        if K.light() or k == n:
            continue
        s = 1 if k % 2 else -1                                         # steep, up along the wall
        a, e = -s * 1.6, s * .9
        for g in (.35, 1.05):
            parts.append(PL.tube("LADDER CHEEK", "upper", [(-l - .12 - g, a, z - H.FLOOR + .05), (-l - .12 - g, e, z)], .05, 5))
        parts += [PL.slab("LADDER STEP", "gear", -l - 1.17, -l - .47, a + (e - a) * t - .11, a + (e - a) * t + .11, z - H.FLOOR + H.FLOOR * t - .02, z - H.FLOOR + H.FLOOR * t + .02, 0) for t in np.linspace(.08, .94, 10)]
        parts += [PL.slab("LANDING STAY", "upper", -l - d + .1, -l, y - .04, y + .04, z - .34, z - .09, 0) for y in np.linspace(y0 + .2, y1 - .2, 4)]
        parts.append(PL.cyl("LANDING LAMP", "white", (-l - .02, y0 + .8, z + 2.2), (-l - .16, y0 + .8, z + 2.2), .11, 12))


def _alongside(v, q, parts, many):
    """On the deck beside her cabins: rafts on their cradles at the edge, lockers and vents along the wall, a fire hose."""
    b, w, step, _r = H.main(q)
    l = v.long / 2
    if K.light() or w - b < 1.3:
        return
    for s in (-1, 1):
        n = max(1, min(4, int((step + l - 1.2) / 2.1)))
        for i in range(n if v.boats == "none" else 0):
            parts += F.raft((-l + 1.4 + 2.0 * i, s * (w - .42), .22), 0, 1.45, .36)
            parts += [PL.slab("RAFT BED", "upper", -l + .75 + 2.0 * i, -l + 2.05 + 2.0 * i, *sorted((s * (w - .80), s * (w - .04))), .14, .22, .01), *[PL.slab("RAFT BED", "upper", -l + .85 + 2.0 * i + g, -l + .95 + 2.0 * i + g, *sorted((s * (w - .75), s * (w - .10))), 0, .15, 0) for g in (0, 1.0)]]
        parts += F.vent((-l + .45, s * (b + .30), 0), 1.0, .14, 90 * s, "upper") + F.vent((-l + .95, s * (b + .30), 0), 1.2, .11, 90 * s, "upper")
        parts += [PL.cyl("BOTTLE", "red" if i % 2 else "white", (-l + 1.5 + .30 * i, s * (b + .20), .03), (-l + 1.5 + .30 * i, s * (b + .20), 1.40), .12, 12, bevel=.05) for i in range(3)]


def _make(v):
    parts, many, moves, lamps = [], [], {}, []
    q = _like(v)
    lamps.append(S.rooms_lit(parts, (0, 0, 4)))
    H._block(q, parts, many)
    if v.boats == "sides":
        H._boat_decks(q, parts, many, moves, lamps)
    if H._galleries(q) and v.boats == "sides":
        H._side_work(q, parts, many)
    _stairs(v, q, parts, many)
    _alongside(v, q, parts, many)
    H._wings(q, parts, many, lamps)
    H._bridge(q, parts, many, lamps, moves, at=_bridge_at(v))
    l, t = v.long / 2, H.top(q)
    b, w, _s, _r = H.main(q)
    if not K.light():
        x0 = _bridge_at(v)[0]
        if x0 + l > 3.5:                                               # on the free deck behind the bridge: air plant, a dome, vents
            parts += [PL.rbox("AIR PLANT", "upper", (1.8, 2.6, 1.3), (-l + 1.6, y * b, t + .75), .05, 2) for y in (-.5, .5)] + [PL.cyl("AIR FAN", "dark", (-l + 1.6, y * b + g, t + 1.40), (-l + 1.6, y * b + g, t + 1.425), .45, 18) for y in (-.5, .5) for g in (-.6, .6)]
        if v.words == "yes" and v.floors >= 4 and w > 7:               # what stands on every tanker's front
            for text, z, h in (("NO SMOKING", 2.36, 1.30), ("SAFETY FIRST", 1.38, 1.05)):
                parts += F.letters(text, h, lambda a, c, z=z: ((l + .012, a, z * H.FLOOR + .10 + c), (1, 0, 0)), "red", "HOUSE WORDS")
    return PL.trimmed(Model(S._joined(parts), (), lamps, moves, [((l + .06, 0, .60 * t), (1, 0, 0), .9 * w, .30 * t)], (), K.gather([p for p in many if p[2]])))


def _rooms(v):
    q = _like(v)
    b, w, step, r = H.main(q)
    l, t = v.long / 2, H.top(q)
    x0, x1, hb, _hf, _t = _bridge_at(v)
    T = _total(v)
    out = [(-l, l + .55, -w - .4, w + .4, 0, t), (-l - 1.7, -l, -min(b, 4.7), min(b, 4.7), 0, t + 1.2)]
    if v.boats == "sides" and r - b > 3:
        out += [(-l, step + 2.0, -r + 1.3, r - 1.3, 0, 1.1), (-l, step + 2.0, -r - .45, r + .45, 1.05, H.FLOOR + 3.6), (-l - .5, l + .2, -r - .3, r + .3, H.FLOOR, H.FLOOR + 9.0)]
    out += [(-l - .05, l + 1.6, -r - .7, r + .7, t - 1.6 - .56 * (r - w), t + 2.6), (min(x0 - .8, -l - .3), x1 + 2.2, -hb - 1.9, hb + 1.9, t, T - .18), (x1 - 2.2, x1 + 2.2, -hb - 1.9, hb + 1.9, t, T + 1.9), (x0 - .8, x0 + .2, -hb - 1.9, hb + 1.9, t, T + 1.4),
            *((x0 - .8, x1 + 2.2, *sorted((s * (hb + 1.9), s * (hb - .3))), t, T + 1.4) for s in (-1, 1))]
    if v.behind:                                                          # the ways over to the casing
        out.append((-l - LINK, -l - 1.6, -.9, .9, 2.6, t - 2.75))
    if v.boats == "sides" and r - b > 3:
        out.append((step + 1.9, step + 2.9, -r + 1.3, r - 1.3, 0, 1.1))
    return tuple(out)


HOUSE = House("cargo_house", "Tall white block with open wings", _make, normal=1.65, places=("aft", "middle", "fore"), ships=(60, 420), share=.74, weight=0, asks=("beam", "behind"), rooms=_rooms, size=lambda v: (v.long + 3.5, v.wide, _total(v)),
              roof=lambda v: (_bridge_at(v)[0] + .3, _bridge_at(v)[1] - 2.4, _bridge_at(v)[2] - .4, _total(v) - .17), eye=lambda v: (_bridge_at(v)[1], H.top(_like(v)) + 1.8), high=lambda v: .45 * _total(v), mass=lambda v: .10 * v.long * v.wide * _total(v) + 30,
              fields=(Number("floors", "Floors under the bridge", 2, 16, 1, "", True, G), Number("wide", "Breadth", 7, 50, .1, "m", True, G), Number("long", "Length", 7, 24, .1, "m", True, G), H.PANES, Field("boats", "Lifeboats", (Option("none", "None at its sides"), Option("sides", "One on each side")), True, G),
                      Field("words", "NO SMOKING on its front", (Option("no", "No"), Option("yes", "Yes")), True, G)),
              auto={"floors": lambda f: float(np.clip(round(2.6 + f["length"] / 60), 3, 12)), "wide": lambda f: min(f["wide"], .72 * f["beam"]) if f["beam"] > 20 else .80 * f["beam"], "long": lambda f: float(np.clip(5.5 + .038 * f["length"], 8, 16))})


# --------------------------------------------------------------------------------------------- the funnel on its casing
def _funnel(v):
    l, w, h, c = v.long / 2, v.wide / 2, v.high, v.legs
    parts, many = [], []
    f0 = _foot_high(v)
    if f0:
        _foot(v, f0, parts, many)
    if c > .5:                                                         # the engine room's casing: doors, louvres in rows, a gallery round its top
        n = max(1, round(c / 2.9))
        W = S.Walls([(-l - .6, -w - 1.0), (l + .6, -w - 1.0), (l + .6, w + 1.0), (-l - .6, w + 1.0)], 0, c - .1)
        if not K.light():
            W.door(3, w + 1.0, f0 + .04, .4)
            if v.behind:
                for q in range(1, n):
                    W.door(1, w + 1.0, 2.9 * q + .04, .04)
            for i in (0, 2):
                for q in range(1 if n > 1 else 0, n):
                    if q * 2.9 < f0 - .1:
                        continue
                    for s in np.arange(1.6, 2 * l + .2, 2.6):
                        if (q + int(s)) % 3:
                            W.louvre(i, s, q * 2.9 + .8, 1.5, 1.4)
            for q in range(1 + round(f0 / 2.9), n):
                W.louvre(3, w + 1.0, q * 2.9 + .8, min(2.0, 1.4 * w), 1.3)
        parts += W.parts()
        many += W.many
        if not K.light():
            parts += S.dress(W, n, 2.9, 17, thin=True)
        g = l + (.55 if v.behind else 1.0)                              # (its front edge keeps clear of the ways over from the house)
        parts += S.deck_plate([(-l - 1.3, -w - 1.7), (g, -w - 1.7), (g, w + 1.7), (-l - 1.3, w + 1.7)], c, .14)
        many += K.guard([(-l - 1.2, -w - 1.6, c), (g - .1, -w - 1.6, c), (g - .1, w + 1.6, c), (-l - 1.2, w + 1.6, c), (-l - 1.2, -w - 1.6, c)])
        many += [("hoop", {}, [(-l - .62, -.55 * w, f0 + .2 + 3 * i, math.pi) for i in range(int((c - f0 - .3) / 3))])]
    top = c + h
    lean = .16 * h
    side = [(-l, c), (l, c), (l - .35 * lean, c + .55 * h), (l - lean, top), (-l - .25 * lean, top)]
    B = m3.CrossSection([ccw(E(side))]).extrude(2 * w).rotate([90, 0, 0]).translate([0, w, 0])
    e = .28 * w                                                        # its corners off
    plan = m3.CrossSection([ccw(E([(-l - lean, -w + e), (-l - lean + e, -w), (l - e, -w), (l, -w + e), (l, w - e), (l - e, w), (-l - lean + e, w), (-l - lean, w - e)]))]).extrude(top + 1)
    B = B ^ plan
    black, z1, z2, z3 = c + .86 * h, c + .46 * h, c + .74 * h, None
    del z3
    for z0, zb, tone in ((c, z1, "funnel"), (z1, z2, "band"), (z2, black, "funnel"), (black, top, "black")):
        a, _rest = B.split_by_plane([0, 0, 1], z0)
        _up, a = a.split_by_plane([0, 0, 1], zb)
        V, T = K.arrays(a)
        parts.append(part("FUNNEL", tone, V, T, 30))
    parts.append(PL.slab("FUNNEL LIP", "black", -l - .25 * lean - .08, l - lean + .08, -w + .1, w - .1, top - .10, top + .06, .02))
    n = max(2, round((2 * l - lean) / 1.7))
    for i in range(n):
        for s in (-1, 1) if w > 1.2 else (0,):
            r = min(.40, .20 * w + .08) * (1 if i % 3 else 1.25)
            x, y = -l + .9 + (2 * l - lean - 1.6) * i / max(1, n - 1), s * .45 * w
            a = np.linspace(0, .85 if v.pipes == "bent" else .22, 3 if K.light() else 7)
            up = top + (.6 if v.pipes == "bent" else 1.25)
            path = [(x, y, top - .1), (x, y, up), *[(x - .9 * (1 - math.cos(q)), y, up + .9 * math.sin(q)) for q in a[1:]]]
            parts.append(PL.tube("EXHAUST", "black" if i % 2 else "steel", path, r, 6 if K.light() else 20, caps=False))
            parts.append(PL.tube("EXHAUST INSIDE", "dark", [E(path[-1]) + (E(path[-2]) - E(path[-1])) * .5, E(path[-1])], r * .93, 6 if K.light() else 16))
    if not K.light():
        for s in (-1, 1):                                              # slats in its flanks, the owner's sign on the band: three bars
            for x in np.arange(-l + 1.1, l - lean - .4, 1.7):
                parts += F.louvre((x, s * (w + .02), c + .10 * h), 1.2, .24 * h, 90 * s, 7, "funnel")
            parts += _sign(v.sign, .26 * h, -.3 * lean, (z1 + z2) / 2, s * w)
        many += [("hoop", {}, [(-l - .02 - .0, .35 * w, c + .2 + 3 * i, math.pi) for i in range(int(.8 * h / 3))])]
    return PL.trimmed(Model(S._joined(parts), logo=[((-.3 * lean, s * (w + .03), (z1 + z2) / 2), (0, s, 0), .9 * l, .24 * h) for s in (1, -1)], many=K.gather([q for q in many if q[2]])))


def _sign(kind, k, x, z, y) -> list:
    """The owner's sign on the band, ``k`` high: made of plate, in her funnel's colour."""
    B = lambda *q: m3.CrossSection([ccw(E(q))])                       # noqa: E731
    if kind == "bars":
        got = [B((g * .42 * k - .21 * k, -.36 * k), (g * .42 * k + .01 * k, -.36 * k), (g * .42 * k + .27 * k, .36 * k), (g * .42 * k + .05 * k, .36 * k)) for g in (-1, 0, 1)]
    elif kind == "sun":                                                 # half a sun over the water's line, with three rays
        q = np.linspace(0, math.pi, 25)
        rays = [[(r * math.cos(t + d), r * math.sin(t + d) - .20 * k) for r, d in ((.42 * k, -.15), (.62 * k, -.10), (.62 * k, .10), (.42 * k, .15))] for t in (math.pi / 6, math.pi / 2, math.pi * 5 / 6)]
        got = [B(*np.stack([.32 * k * np.cos(q), .32 * k * np.sin(q) - .20 * k], 1)), B((-.62 * k, -.40 * k), (.62 * k, -.40 * k), (.62 * k, -.28 * k), (-.62 * k, -.28 * k)), *(B(*r) for r in rays)]
    elif kind == "arrow":
        got = [B((g * k - .30 * k, -.40 * k), (g * k - .04 * k, -.40 * k), (g * k + .26 * k, 0), (g * k - .04 * k, .40 * k), (g * k - .30 * k, .40 * k), (g * k, 0)) for g in (-.26, .20)]
    elif kind == "waves":
        q = np.linspace(-1, 1, 25)
        got = [m3.CrossSection([ccw(np.concatenate([np.stack([.62 * k * q, g * k + .09 * k * np.sin(math.pi * 2 * q) + .07 * k], 1), np.stack([.62 * k * q, g * k + .09 * k * np.sin(math.pi * 2 * q) - .07 * k], 1)[::-1]]))]) for g in (-.24, .0, .24)]
    else:
        return []
    a, b = sorted((y - math.copysign(.02, y), y + math.copysign(.025, y)))
    out = []
    for c in got:
        V, T = K.arrays(c.extrude(b - a).rotate([90, 0, 0]).translate([x, b, z]))
        out.append(part("FUNNEL SIGN", "funnel", V, T, 30))
    return out


def _foot_high(v) -> float:
    """How high the low house round the casing's foot is: two floors, one on a small ship, none where there is no room for it."""
    return 0.0 if v.foot < v.wide + 4 or v.legs < 4.5 else 5.8 if v.legs > 10 else 2.9


def _foot(v, h, parts, many):
    """The low house the casing stands in: workshops and stores; doors on deck, small windows over them, on its roof vents, fans, skylights and lockers."""
    l, w, c = v.long / 2 + .6, v.foot / 2, v.wide / 2 + 1.0
    W = S.Walls([(-l - .5, -w), (l, -w), (l, w), (-l - .5, w)], 0, h - .1)
    L = 2 * l + .5
    if not K.light():
        for i in (0, 2):
            W.door(i, .30 * L, .04, .3)
            W.louvre(i, .72 * L, .9, min(1.6, .3 * L), 1.3)
            if h > 4:
                W.row(i, 2.9 + S.SILL + S.HIGH / 2, 5 + i, way=S.columns, step=2.6)
        for t in (.16, .84):
            W.door(3, t * 2 * w, .04, .3)
        for t in (.30, .5, .70):
            W.louvre(3, t * 2 * w, .8, min(1.8, .1 * w + .8), 1.4)
        if h > 4:
            W.row(3, 2.9 + S.SILL + S.HIGH / 2, 11, way=S.columns, step=3.0)
    parts += W.parts()
    many += W.many
    parts += S.deck_plate([(-l - .7, -w - .2), (l + .1, -w - .2), (l + .1, w + .2), (-l - .7, w + .2)], h, .14)
    many += K.guard([(l, -c, h), (l, -w + .0, h), (-l - .6, -w + .0, h), (-l - .6, w - .0, h), (l, w - .0, h), (l, c, h)])
    if K.light():
        return
    parts += S.dress(W, round(h / 2.9), 2.9, 23, thin=True)
    m, r = (w + c) / 2, w - c                                           # the middle of the free roof beside the casing, and how wide it is
    for s in (-1, 1):
        if r > 2.4:
            parts += [PL.rbox("FAN HOUSE", "upper", (min(2.2, .4 * L), min(1.8, r - 1.0), 1.5), (.22 * L, s * m, h + .75), .05, 1), PL.cyl("FAN", "dark", (.22 * L, s * m, h + 1.5), (.22 * L, s * m, h + 1.53), min(.62, .2 * r), 20), PL.cyl("FAN RING", "upper", (.22 * L, s * m, h + 1.48), (.22 * L, s * m, h + 1.62), min(.70, .23 * r), 20)]
            parts += F.vent((-.24 * L, s * (m + .3), h), 1.1, .18, 180, "upper") + F.vent((-.24 * L, s * (m - .5), h), .9, .14, 180, "upper")
        parts += S.cabinet((-.05 * L, s * c, h + .5), (.8, .28, 1.0), 90 * s, "red") + F.lifebuoy((-l - .5, s * .24 * w * 2, 1.45), (-1, 0, 0))


def _legs(f):
    """The casing under it: the pipes end over the bridge's roof, or a good way over the deck where it stands alone."""
    return round(max(0.0, min(34.0, f["up"] - (.62 + .50 * _small(f)) * _high(f))) if f["up"] > 1 else float(np.clip(.045 * f["length"], 3, 18)), 1)


def _small(f):
    """1 for a coaster, 0 from 130 m on: a small ship's funnel ends at her bridge's roof."""
    return float(np.clip((130 - f["length"]) / 45, 0, 1))


def _high(f):
    return float(np.clip((3.2 + .024 * f["length"]) * (1 - .28 * _small(f)), 3, 12))


def _foot_wide(f):
    """The low house round it leaves a way at both sides; on its own among the boxes it has none."""
    return round(max(0.0, .80 * f["beam"] - 3.9 if f["beam"] < 20 else .60 * f["beam"]), 1) if f["behind"] else 0.0


def _funnel_rooms(v):
    w = max(v.wide + 3.6, v.foot + .4 if _foot_high(v) else 0) / 2
    top = v.legs + v.high + 2.4
    return ((-v.long / 2 - 1.4, v.long / 2 + (.6 if v.behind else 1.05), -w, w, 0, top),)


FUNNEL = Funnel("cargo_funnel", "Funnel on the engine room's casing", _funnel, weight=0, normal=1.6, ships=(60, 420), fields=(
    Number("long", "Length", 2, 16, .1, "m", True, G), Number("wide", "Breadth", 1.5, 12, .1, "m", True, G), Number("high", "Height", 2, 18, .1, "m", True, G), Number("legs", "Casing under it, height", 0, 34, .1, "m", True, G), Number("foot", "Low house round its foot, breadth", 0, 44, .1, "m", True, G),
    Field("sign", "Sign on it", (Option("bars", "Three bars"), Option("sun", "Half a sun"), Option("arrow", "Arrow heads"), Option("waves", "Waves"), Option("none", "None")), True, G), Field("pipes", "Its pipes", (Option("bent", "Bent aft"), Option("up", "Upright")), True, G)), asks=("behind",),
    auto={"long": lambda f: float(np.clip(2.4 + .019 * f["length"], 3, 11)), "wide": lambda f: float(np.clip((.14 * f["beam"] + .6) * (1 - .12 * _small(f)), 1.8, 8)), "high": _high, "legs": _legs, "foot": _foot_wide}, size=lambda v: (v.long + 2.8, max(v.wide + 3.6, v.foot + .4 if _foot_high(v) else 0), v.legs + v.high + 2.4), rooms=_funnel_rooms,
    mass=lambda v: .05 * v.long * v.wide * (v.high + v.legs), far="funnel")
MODULES = (HOUSE, FUNNEL)
