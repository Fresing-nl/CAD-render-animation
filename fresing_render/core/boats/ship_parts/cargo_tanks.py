"""Decks of ships for liquids (task 0890d). A tanker: pipes in two groups along her middle, the crossing where the hoses go on with its valves, trays and names, a raised walk from the house to the bow, a hatch,
a vent and a washing hole for every tank, foam guns on their stands. A gas carrier: a high trunk with slanting edges or the covers of ball tanks, a dome with its valves on every tank, masts that let gas off high up,
the machine house, the crossing on its platform."""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part, revolve
from ..hull import arrays
from ..model import Model
from ..ship_frame import Deck, Field, Number, Option
from ..ship_goods import ball, bottom, fill, trunk

E = np.array
G = "Deck"


def _k(v) -> float:
    return float(np.clip((v.wide / 32) ** .5, .60, 1.25))


def _valve(x, y, z, r, up=1.0) -> list:
    """A valve in a pipe with its wheel."""
    return [PL.cyl("VALVE", "red", (x, y - .9 * r, z), (x, y + .9 * r, z), 1.55 * r, 14), PL.cyl("VALVE STEM", "steel", (x, y, z), (x, y, z + up), .035, 6), PL.tube("VALVE WHEEL", "red", [(x + .24 * math.cos(q), y + .24 * math.sin(q), z + up) for q in np.linspace(0, 2 * math.pi, 12, endpoint=False)], .020, 5, closed=True),
            PL.tube("VALVE WHEEL", "red", [(x - .24, y, z + up), (x + .24, y, z + up)], .014, 4)]


def _lines(ys, x0, x1, z, r, tone="silver", skip=()) -> list:
    """Pipes side by side along her, their flanges, the frames they lie on."""
    out = []
    for j, y in enumerate(ys):
        q = r * (1.0 if j % 3 else .72)
        out.append(PL.tube("CARGO PIPE", tone if j % 4 != 3 else "gear", [(x0, y, z + q), (x1, y, z + q)], q, 6 if K.light() else 14))
        if not K.light():
            out += [PL.cyl("PIPE FLANGE", "steel", (x - .07, y, z + q), (x + .07, y, z + q), 1.42 * q, 14) for x in np.arange(x0 + 4 + 1.1 * (j % 4), x1 - 2, 12.0)]
    if not K.light() and len(ys):
        a, b = min(ys) - .5, max(ys) + .5
        for x in np.arange(x0 + 1.5, x1 - .5, 4.5):
            if any(p < x < q for p, q in skip):
                continue
            out += [PL.slab("PIPE STAND", "gear", x - .10, x + .10, a, b, z - .16, z, 0)] + [PL.slab("PIPE STAND", "gear", x - .09, x + .09, y - .09, y + .09, 0, z - .16, 0) for y in (a + .15, b - .15)]
    return out


def _bends(ys, x0, x1, z, r, foot, tone="silver") -> list:
    """Where the pipes end each goes down through the deck, with a valve before the bend."""
    out = []
    for j, y in enumerate(ys):
        q = r * (1.0 if j % 3 else .72)
        for x, s in ((x0, -1), (x1, 1)):
            t = tone if j % 4 != 3 else "gear"
            out.append(PL.tube("CARGO PIPE", t, [(x - s * .05, y, z + q), (x + s * 2.4 * q, y, z + q), (x + s * 2.4 * q, y, foot)] if K.light() else F._soft([(x - s * .05, y, z + q), (x + s * 2.4 * q, y, z + q), (x + s * 2.4 * q, y, foot)], .2), q, 6 if K.light() else 14))
            if not K.light():
                out += _valve(x - s * 3.2 * q, y, z + q, q) + [PL.cyl("PIPE FLANGE", "steel", (x + s * 2.4 * q, y, foot), (x + s * 2.4 * q, y, foot + .14), 1.5 * q, 14)]
    return out


def _walk(y, x0, x1, z, parts, many, wide=1.1, gaps=(), legs=True) -> None:
    """A raised walk along her with rails on both sides; ``gaps`` = where stairs lead off it to port."""
    parts.append(PL.slab("WALKWAY", "steel", x0, x1, y - wide / 2, y + wide / 2, z - .10, z, 0))
    many += K.guard([(x0, y - wide / 2 + .04, z), (x1, y - wide / 2 + .04, z)])
    X = [x0, *[q for g in sorted(gaps) for q in (g - .55, g + .55)], x1]
    for a, b in zip(X[::2], X[1::2]):
        if b - a > .5:
            many += K.guard([(a, y + wide / 2 - .04, z), (b, y + wide / 2 - .04, z)])
    if K.light() or not legs:
        return
    for x in np.arange(x0 + 1.5, x1, 6.0):
        parts += [PL.slab("WALKWAY POST", "gear", x - .08, x + .08, y + s * (wide / 2 - .16) - .06, y + s * (wide / 2 - .16) + .06, 0, z - .1, 0) for s in (-1, 1)] + [PL.slab("WALKWAY POST", "gear", x - .06, x + .06, y - wide / 2 + .1, y + wide / 2 - .1, z - .26, z - .10, 0)]


def _cross(xm, w, z, n, ys, zp, r, parts, k, step) -> None:
    """The crossing: ``n`` pipes from side to side, a reducer, a blind flange and a valve at every end, trays under them, sockets for the hoses, a rail to lay them on."""
    X = [xm + (i - (n - 1) / 2) * step for i in range(n)]
    for i, x in enumerate(X):
        parts.append(PL.tube("MANIFOLD", "silver", [(x, -w + 3.0 * k, z), (x, w - 3.0 * k, z)], r, 6 if K.light() else 16))
        if len(ys):
            y = ys[i % len(ys)]
            parts.append(PL.cyl("PIPE RISER", "silver", (x, y, zp + r), (x, y, z), .9 * r, 6 if K.light() else 14))
        for s in (-1, 1):
            e = s * (w - 3.0 * k)
            if K.light():
                continue
            parts += [PL.cyl("MANIFOLD REDUCER", "silver", (x, e, z), (x, e + s * .45, z), r, 16, r2=.78 * r), PL.cyl("PIPE FLANGE", "steel", (x, e + s * .45, z), (x, e + s * .58, z), 1.45 * r, 18), PL.cyl("PIPE FLANGE", "gear", (x, e + s * .59, z), (x, e + s * .66, z), 1.45 * r, 18)]
            parts += _valve(x, e - s * 1.5 * k, z, r) + [PL.slab("MANIFOLD STAND", "gear", x - .10, x + .10, *sorted((e - s * .15, e + s * .05)), z - 1.25, z - r, 0)]
    a, b = X[0] - 1.1 * k, X[-1] + 1.1 * k
    for s in (-1, 1):
        y0, y1 = sorted((s * (w - 1.2 * k), s * (w - 4.2 * k)))
        t = z - 1.35
        if K.light():
            parts.append(PL.slab("DRIP TRAY", "gear", a, b, y0, y1, t, t + .35, 0))
            continue
        parts += [PL.slab("DRIP TRAY", "gear", a, b, y0, y1, t, t + .08, 0), *(PL.slab("DRIP TRAY", "gear", a, b, y - .03, y + .03, t, t + .42, 0) for y in (y0, y1)), *(PL.slab("DRIP TRAY", "gear", x - .03, x + .03, y0, y1, t, t + .42, 0) for x in (a, b))]
        parts += [PL.slab("GRATING", "steel", a + .05, b - .05, y0 + .05, y1 - .05, t + .28, t + .32, 0)]
        e = s * (w - .75 * k)                                               # the round rail a hose bends over
        parts += [PL.cyl("HOSE RAIL", "gear", (a, e, z - .45), (b, e, z - .45), .16, 14)] + [PL.slab("HOSE RAIL POST", "gear", x - .10, x + .10, *sorted((e - s * .08, e + s * .08)), 0, z - .5, 0) for x in np.linspace(a + .3, b - .3, max(3, round((b - a) / 3)))]
        if t > .5:
            parts += [PL.slab("TRAY POST", "gear", x - .08, x + .08, y - .08, y + .08, 0, t, 0) for x in np.linspace(a + .3, b - .3, 4) for y in (y0 + .2, y1 - .2)]


def _foam(x, y, z, turn) -> list:
    """A foam gun on its stand."""
    a = math.radians(turn)
    d = E([math.cos(a), math.sin(a), 0])
    o = E([x, y, z])
    return [PL.cyl("FOAM STAND", "red", o, o + [0, 0, .95], .10, 12), PL.cyl("FOAM GUN", "red", o + [0, 0, .92], o + [0, 0, 1.15], .16, 14), PL.cyl("FOAM GUN", "red", o + [0, 0, 1.05] - d * .25, o + [0, 0, 1.55] + d * 1.35, .10, 14, r2=.065), PL.tube("FOAM WHEEL", "steel", [o + [0, 0, 1.0] - d * .35 + E([-d[1], d[0], 0]) * .20 * math.cos(q) + [0, 0, .20 * math.sin(q)] for q in np.linspace(0, 6.28, 10, endpoint=False)], .016, 5, closed=True)]


def _ends(v) -> tuple:
    return -v.bed / 2 + .3, v.bed / 2 - .3


def _lane(v) -> float:
    """Half the lane between the two groups of pipes: the crane's post stands in it."""
    return max(1.32, 1.6 * _k(v))


def _groups(v) -> tuple:
    """Where the pipes lie: two groups with a lane between them, the walk to port."""
    k, n = _k(v), int(v.lines)
    step = .92 * k
    half = _lane(v) + .25 * k
    st, po = n - n // 2, n // 2
    return [-(half + (i + .5) * step) for i in range(st)] + [half + (i + .5) * step for i in range(po)], half + po * step + .75


def _oil(v):
    k, w = _k(v), v.wide / 2
    a, b = _ends(v)
    parts, many = [], []
    ys, yw = _groups(v)
    zp, r = .95 * k, .27 * k
    zc = zp + 2 * r + .75 * k + .25
    n = max(3, int(v.hoses))
    step = 1.75 * k
    span = n * step / 2 + 1.2 * k
    parts += _lines(ys, a + 1.6, b - 1.6, zp, r) + _bends(ys, a + 1.6, b - 1.6, zp, r, 0)
    _cross(0, w, zc, n, ys, zp, .31 * k, parts, k, step)
    zw = zc + .9 * k + .25
    m = max(2, int(v.tanks))
    X = np.linspace(a, b, m + 1)
    down = [a + .8, .5 * a, .5 * b, b - .8]                              # (one at each end: to the house's door and to the foredeck)
    _walk(yw, a, b, zw, parts, many, gaps=[x - .1 for x in down])
    if K.light():
        return Model(S._joined(parts), many=K.gather(many))
    for x in down:                                                       # stairs off the walk
        n_ = max(4, round(zw / .24))
        run = .85 * zw
        y0 = yw + .55
        parts += [PL.tube("STAIR CHEEK", "gear", [(x + q, y0, zw - .05), (x + q, y0 + run, .05)], .05, 5) for q in (-.45, .45)] + [PL.slab("STAIR STEP", "steel", x - .43, x + .43, y0 + run * t - .12, y0 + run * t + .12, zw * (1 - t) - .02, zw * (1 - t) + .02, 0) for t in (np.arange(n_) + .5) / n_]
        parts += [PL.tube("STAIR RAIL", "rail", [(x + q, y0, zw + .95), (x + q, y0 + run, 1.0), (x + q, y0 + run, .05)], .022, 6) for q in (-.47, .47)]
    for i in range(m):                                                    # what every tank has, on both sides
        c, d = (X[i] + X[i + 1]) / 2, X[i + 1] - X[i]
        for s in (-1, 1):
            y = s * .60 * w
            x = c + .10 * d
            if abs(x) < span + 1.2:
                x = math.copysign(span + 1.4, x if abs(x) > .1 else 1)
            parts += [PL.cyl("TANK HATCH", "gear", (x, y, 0), (x, y, .85 * k), .62 * k, 22), PL.cyl("TANK HATCH LID", "red", (x, y, .85 * k), (x, y, .97 * k), .72 * k, 22, bevel=.04), PL.rbox("TANK HATCH ARM", "steel", (1.2 * k, .10, .08), (x + .3 * k, y, 1.02 * k), .01, 0)]
            x2 = x - 1.9 * k                                               # its vent: a high pipe with a head
            parts += [PL.cyl("TANK VENT", "upper", (x2, y, 0), (x2, y, 2.4), .11 * k, 12), PL.cyl("TANK VENT HEAD", "red", (x2, y, 2.3), (x2, y, 2.75), .24 * k, 16, r2=.15 * k), PL.tube("TANK VENT STAY", "upper", [(x2, y, 1.7), (x2 - .7, y, 0)], .035, 5)]
            for q in (1.7, 2.9):                                           # holes for the washing machines
                parts += [PL.cyl("CLEANING PORT", "gear", (x + q * k, y * 1.15, 0), (x + q * k, y * 1.15, .30), .28 * k, 16), PL.cyl("CLEANING PORT", "steel", (x + q * k, y * 1.15, .30), (x + q * k, y * 1.15, .62), .12 * k, 12)]
            parts += [PL.tube("TANK BRANCH", "silver", [(x - .9 * k, y * .86, .02), (x - .9 * k, y * .86, zp + r), (x - .9 * k, ys[0 if s < 0 else -1] if s < 0 else yw - .8, zp + r)], .16 * k, 10, spline=0)]
        if i % 2 == 0 and i:                                               # foam guns stand over the walk
            z = zw
            parts += _foam(X[i], yw - .2 + 1.2, z - .02, 60) + [PL.slab("FOAM FLOOR", "steel", X[i] - .6, X[i] + .6, yw + .55, yw + 1.6, z - .10, z - .02, 0), PL.slab("FOAM POST", "gear", X[i] - .09, X[i] + .09, yw + 1.35, yw + 1.53, 0, z - .1, 0)]
    for i in range(1, m):                                                 # the frames of her deck lie on top of it: low beams across between the tanks
        for s in (-1, 1):
            parts.append(PL.slab("DECK FRAME", "deck", X[i] - .10, X[i] + .10, *sorted((s * (yw + 1.9), s * (w - 1.6))), 0, .28, 0))
    for s in (-1, 1):
        y = s * (w - 2.4)
        parts += [p for x0, x1 in ((a + 1, -span - .6), (span + .6, b - 1)) for p in (PL.tube("DECK PIPE", "red", F.deck_run([(x0, y, .32), (x1, y, .32)]), .10, 8), PL.tube("DECK PIPE", "upper", F.deck_run([(x0, y - s * .32, .28), (x1, y - s * .32, .28)]), .06, 8))]
        for i in range(m):
            x = X[i] + .8
            if abs(x) > span + 2:
                parts += S.cabinet((x, y - s * .9, 0), (.75, .38, 1.05), 90 * s, "red") + [PL.cyl("HYDRANT", "red", (x + 1.2, y, .3), (x + 1.2, y, 1.0), .07, 12), PL.cyl("HYDRANT HEAD", "red", (x + 1.06, y, .98), (x + 1.34, y, .98), .09, 12)]
    parts += [PL.rbox("SLOP HOUSE", "upper", (3.0 * k, 2.2 * k, 2.3), (a + 3.0, -.62 * w, 1.15), .05, 2)] + S.cabinet((a + 3.0, -.62 * w - 1.1 * k, .3), (.8, .1, 1.7), -90, "upper")
    many.append(("fan", {"wide": 1.0, "high": 2.0}, [(a + 6.0, -.62 * w, 0, 0.0), (b - 3.0, -.55 * w, 0, 0.0)]))
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _oil_rooms(v):
    k, w = _k(v), v.wide / 2
    a, b = _ends(v)
    ys, yw = _groups(v)
    zc = .95 * k + .54 * k + .75 * k + .25
    span = max(3, int(v.hoses)) * 1.75 * k / 2 + 1.2 * k
    x = _hose_post(v)
    out = [(a, x - 1.25, min(ys) - .6, yw + .6, 0, zc + .9 * k + 1.4), (x + 1.25, b, min(ys) - .6, yw + .6, 0, zc + .9 * k + 1.4), (x - 1.25, x + 1.25, _lane(v), yw + .6, 0, zc + 2), (x - 1.25, x + 1.25, min(ys) - .6, -_lane(v), 0, zc + 1),
           (-span, span, -w + .5, w - .5, 0, zc + 1.2), (a + .5, a + 7, -.62 * w - 1.6, -.62 * w + 1.4, 0, 2.6)]
    out += [(a, b, *sorted((s * .50 * w, s * .72 * w)), 0, 2.8) for s in (-1, 1)] + [(q - .6, q + .6, yw, yw + 3.6 * k + 1, 0, zc + 2.2) for q in (a + .8, .5 * a, .5 * b, b - .8)]
    X = np.linspace(a, b, int(v.tanks) + 1)
    out += [(q - .9, q + .9, yw, yw + 2.3, 0, zc + 3.4) for q in X[2:-1:2]]                                              # the foam guns
    for s in (-1, 1):                                                    # pipes along her sides with their hydrants, the frames across the deck
        y = s * (w - 2.4)
        out += [(x0, x1, *sorted((y - s * .5, y + s * .2)), 0, .3) for x0, x1 in ((a, -span), (span, b))] + [(q + .3, q + 2.3, *sorted((y - s * 1.2, y + s * .2)), 0, 1.2) for q in X[:-1] if abs(q + .8) > span + 2] + [(q - .15, q + .15, *sorted((s * (yw + 1.9), s * (w - 1.6))), 0, .28) for q in X[1:-1]]
    return tuple(out)


def _hose_post(v) -> float:
    k = _k(v)
    return -(max(3, int(v.hoses)) * 1.75 * k / 2 + 1.2 * k + 1.4)


def _oil_cargo(v):
    return fill(v.inside, v.bed, .86 * v.wide, -(v.depth - bottom(v.depth)), -.4)


OIL = Deck("ship_tanks", "Tank deck: pipes, crossing, raised walk", _oil, asks=("bed", "wide", "depth"), cargo=_oil_cargo, weight=0, normal=1.8, fine=1.4, least=24, whole=True, ships=(70, 400), size=lambda v: (v.bed, v.wide - .6, 4.8 * _k(v) + 1.5), floor=lambda v: None, mass=lambda v: .07 * v.bed * v.wide, far="deck", rooms=_oil_rooms,
           posts=lambda v: (_hose_post(v),), fields=(Number("lines", "Pipes", 3, 14, 1, "", True, G), Number("hoses", "Pipes in the crossing", 3, 9, 1, "", True, G), Number("tanks", "Tanks one behind the other", 3, 10, 1, "", True, G), Field("inside", "In the tanks", (Option("oil", "Oil"), Option("petrol", "Petrol", .5), Option("empty", "Nothing", .3)), True, G)),
           auto={"lines": lambda f: float(np.clip(round(2 + f["beam"] / 6.5), 4, 10)), "hoses": lambda f: float(np.clip(round(1.5 + f["beam"] / 9), 3, 7)), "tanks": lambda f: float(np.clip(round(f["bed"] / 21), 3, 8))})


# --------------------------------------------------------------------------------------------- gas
# As fractions of the trunk height, shared by the cover and the space for liquid inside.
UPRIGHT, END_INSET, SIDE_INSET = .28, .8, .95


def _trunk_high(v) -> float:
    return v.across * .125 + .9 if v.kind == "trunk" else 0.0


def _trunk_top(v) -> float:
    """Half the breadth of its flat top."""
    return .5 * v.across - SIDE_INSET * _trunk_high(v)


def _cells(v) -> list:
    """[(from, to)] of the tanks."""
    a, b = _ends(v)
    X = np.linspace(a, b, int(v.tanks) + 1)
    return list(zip(X, X[1:]))


def _radius(v) -> float:
    c = _cells(v)[0]
    return min(v.across / 2, (c[1] - c[0]) / 2 - .9)


def _ball(v) -> tuple:
    """How high the round cover begins over the deck, and its height as a share of its radius."""
    return .13 * _radius(v), .95


def _ball_houses(v) -> list:
    """Between two balls, in the corners at her sides: [(x, side, length, breadth, height, number)]."""
    r, w, C, xm = _radius(v), v.wide / 2, _cells(v), _mid(v)
    out = []
    for i, (p, _q) in enumerate(C[1:]):
        wide = min(5.6, .30 * r)
        yi = w - 1.9 - wide                                             # its inner corner, a metre clear of the covers
        room = 2 * ((C[0][1] - C[0][0]) / 2 - math.sqrt(max(0, (r + 1.6) ** 2 - yi ** 2)))
        for s in (-1, 1):
            if abs(p - xm) > .1 and room > 4 and (i + (s > 0)) % 3 != 2:
                out.append((p, s, min(room, 11.0 if s > 0 else 7.0), wide, 3.9 if s > 0 else 3.0, 2 * i + (s > 0)))
    return out


def _mid(v) -> float:
    """Where the crossing is: between two tanks."""
    X = [q[1] for q in _cells(v)[:-1]]
    return min(X, key=abs) if X else 0.0


def _mast(x, y, z, high, parts) -> None:
    """A mast that lets gas off high over the deck: a pipe in a stand of legs, a floor with a rail, a head."""
    parts += [PL.tube("VENT MAST", "upper", [(x, y, z), (x, y, z + high)], [.42, .26], 6 if K.light() else 16), PL.cyl("VENT MAST HEAD", "red", (x, y, z + high), (x, y, z + high + 1.1), .46, 8 if K.light() else 18, r2=.34)]
    if K.light():
        return
    parts += [PL.tube("VENT MAST LEG", "upper", [(x + 1.5 * math.cos(q), y + 1.5 * math.sin(q), z), (x + .25 * math.cos(q), y + .25 * math.sin(q), z + .62 * high)], .085, 8) for q in (.5, 2.6, 4.7)]
    zf = z + .70 * high
    parts += [PL.cyl("VENT MAST FLOOR", "steel", (x, y, zf - .06), (x, y, zf), 1.05, 18)] + [PL.tube("VENT MAST RAIL", "rail", [(x + math.cos(q), y + math.sin(q), zf + h) for q in np.linspace(0, 2 * math.pi, 16, endpoint=False)], .022, 5, closed=True) for h in (.55, 1.05)] + [PL.cyl("VENT MAST RAIL", "rail", (x + math.cos(q), y + math.sin(q), zf), (x + math.cos(q), y + math.sin(q), zf + 1.05), .022, 5) for q in np.linspace(0, 2 * math.pi, 8, endpoint=False)]
    parts += F.ladder((x - .55, y, z + .1), (x - .38, y, zf + 1.0), .42) + [PL.cyl("MAST LAMP", "white", (x + .5, y, zf - .15), (x + .5, y, zf - .35), .13, 12)]


def _dome(x, y, z, r, parts, k) -> None:
    """A tank's dome: a drum with a flange, pipes, valves, its cover, a rail round its top."""
    parts += [PL.cyl("GAS DOME", "gas_white", (x, y, z - .05), (x, y, z + 1.5 * k), r, 10 if K.light() else 32), PL.cyl("GAS DOME LID", "steel", (x, y, z + 1.5 * k), (x, y, z + 1.72 * k), 1.12 * r, 10 if K.light() else 32)]
    if K.light():
        return
    parts += [PL.cyl("GAS DOME BOLT", "gear", (x + 1.05 * r * math.cos(q), y + 1.05 * r * math.sin(q), z + 1.70 * k), (x + 1.05 * r * math.cos(q), y + 1.05 * r * math.sin(q), z + 1.80 * k), .06, 6) for q in np.arange(20) * math.pi / 10]
    t = z + 1.72 * k
    for q, h, d in ((.4, .9, .20), (1.9, 1.3, .16), (3.3, .8, .22), (4.7, 1.1, .16)):
        p = E([x + .55 * r * math.cos(q), y + .55 * r * math.sin(q), t])
        o = p + [.75 * r * math.cos(q), .75 * r * math.sin(q), h * k]
        parts += [PL.tube("GAS PIPE", "silver", [p, p + [0, 0, h * k], o, o - [0, 0, h * k + 1.3 * k]], d * k, 12, spline=3)] + [PL.cyl("PIPE FLANGE", "steel", p + [0, 0, .25], p + [0, 0, .37], 1.6 * d * k, 14)]
        parts += _valve(p[0], p[1], t + .72 * h * k, d * k * .8, .55)


def _gas(v):
    k, w = _k(v), v.wide / 2
    a, b = _ends(v)
    parts, many = [], []
    h, xm, r = _trunk_high(v), _mid(v), _radius(v)
    top_a, top_b = a + END_INSET * h, b - END_INSET * h
    C = _cells(v)
    zp = h + .75 * k
    if v.kind == "trunk":
        y1, y0 = .5 * v.across, _trunk_top(v)                    # the trunk: slanting sides, sloping ends
        z1 = UPRIGHT * h
        P = [(x, y, z) for x in (a, b) for y in (-y1, y1) for z in (0, z1)] + [(x, y, h) for x in (top_a, top_b) for y in (-y0, y0)]
        V, T = arrays(m3.Manifold.hull_points(P))
        parts.append(part("TRUNK", "gas_white", V, T, 25))
        parts.append(PL.slab("TRUNK DECK", "deck", top_a + .1, top_b - .1, -y0 + .1, y0 - .1, h, h + .02, 0))
        if not K.light():                                                  # its sides: seams, a rim at the foot, stairs up, holes to look in
            n_ = max(6, round((b - a) / 5.0))
            for x in np.linspace(a + 1, b - 1, n_ + 1):
                parts += [PL.tube("TRUNK SEAM", "gas_white", [(x, s * (y1 + .02), .05), (x, s * (y1 + .02), z1), (min(max(x, top_a), top_b), s * (y0 + .02), h + .01)], .055, 4) for s in (-1, 1)]
            parts += [PL.tube("TRUNK SEAM", "gas_white", [(a, s * (y1 + .02), z1), (b, s * (y1 + .02), z1)], .06, 5) for s in (-1, 1)]
            for i, (c0, c1) in enumerate(C):
                for s in (-1, 1):
                    x = c0 + (.62 if s > 0 else .44) * (c1 - c0)
                    if abs(x - xm) < 10 * k:
                        x += math.copysign(10 * k, x - xm)
                    f0, f1 = E([x, s * (y1 + .75), .1]), E([x, s * (y0 - .1), h + .35])
                    parts += [PL.tube("STAIR CHEEK", "gear", [f0 + [q, 0, 0], f1 + [q, 0, 0]], .06, 5) for q in (-.45, .45)] + [PL.slab("STAIR STEP", "steel", x - .43, x + .43, *sorted((f0[1] + (f1[1] - f0[1]) * t - .13, f0[1] + (f1[1] - f0[1]) * t + .13)), f0[2] + (f1[2] - f0[2]) * t - .02, f0[2] + (f1[2] - f0[2]) * t + .02, 0) for t in np.linspace(.05, .97, max(5, round(h / .30)))]
                    parts += [PL.tube("STAIR RAIL", "rail", [f0 + [q, 0, 0], f0 + [q, 0, 1.0], f1 + [q, 0, 1.0], f1 + [q, 0, 0]], .022, 6) for q in (-.47, .47)]
        many += K.guard([(top_a + .2, s * (y0 - .15), h) for s in (-1, 1)]) + [g for s in (-1, 1) for g in K.guard([(top_a + .2, s * (y0 - .15), h), (xm - 9 * k, s * (y0 - .15), h)]) + K.guard([(xm + 9 * k, s * (y0 - .15), h), (top_b - .2, s * (y0 - .15), h)])]
        ys = [(i - 2) * .85 * k for i in range(5)]
        zw, yw = h + 2.6 * k + .3, 4.6 * k
        parts += _lines(ys, top_a + 1.8, top_b - 1.8, zp, .26 * k) + _bends(ys, top_a + 1.8, top_b - 1.8, zp, .26 * k, h)
        if not K.light():
            for x0, x1 in C[1:]:                                            # where one tank ends
                parts.append(PL.slab("DECK SEAM", "gear", x0 - .06, x0 + .06, -y0 + .3, y0 - .3, h, h + .06, 0))
        for x0, x1 in C:
            x = x0 + .30 * (x1 - x0)
            _dome(x, -.42 * y0, h, 1.55 * k, parts, k)
            _dome(x + 5.6 * k, -.42 * y0, h, 1.1 * k, parts, k)
            _mast(x + .34 * (x1 - x0), -.40 * y0, h, 11.0 * k, parts)
            if not K.light():
                parts += _foam(x - 3.2 * k, .62 * y0, h, 40) + S.cabinet((x + 2, .70 * y0, h), (.75, .38, 1.05), 90, "red")
        wc, tray = w - .3, h + 1.6 * k
    else:
        ys = []
        t = np.linspace(0, math.pi / 2, 5 if K.light() else 16)
        z0, q9 = _ball(v)
        zt = z0 + q9 * r
        zw, yw = zt + .9, 0.0
        for i, (x0, x1) in enumerate(C):
            x = (x0 + x1) / 2
            o = r * .985
            parts.append(F.outward(revolve("TANK COVER", "gas_white", [(0, 0), (r + .25, 0), (r + .25, .35), (r, .45), (r, z0), *[(o * math.cos(q), z0 + q9 * r * math.sin(q)) for q in t[1:-1]], (0, zt)], 14 if K.light() else v.pick(72, 48, 14), "z", 35)).moved(t=(x, 0, 0)))
            parts.append(PL.cyl("TANK HEAD", "gas_white", (x, 0, zt - .6), (x, 0, zt + .75), .11 * r + .4, 10 if K.light() else 28))
            if not K.light():
                for q in t[3:-2:3]:                                        # its welded rings
                    c, z = r * math.cos(q) + .02, z0 + q9 * r * math.sin(q)
                    parts.append(PL.tube("TANK SEAM", "gas_white", [(x + c * math.cos(g), c * math.sin(g), z) for g in np.linspace(0, 2 * math.pi, 48, endpoint=False)], .045, 4, closed=True))
                g = np.linspace(.03, 1.40, 26)                              # a ladder up its side with rails
                for s in (-1, 1):
                    parts.append(PL.tube("TANK LADDER", "rail", [(x + s * .30, -(r + .16) * math.cos(q), z0 + q9 * (r + .16) * math.sin(q)) for q in g], .03, 5))
                    parts.append(PL.tube("TANK LADDER RAIL", "rail", [(x + s * .42, -(r + 1.0) * math.cos(q), z0 + q9 * (r + 1.0) * math.sin(q)) for q in g], .022, 5))
                parts += [PL.tube("TANK LADDER", "rail", [(x - .30, -(r + .16) * math.cos(q), z0 + q9 * (r + .16) * math.sin(q)), (x + .30, -(r + .16) * math.cos(q), z0 + q9 * (r + .16) * math.sin(q))], .018, 4) for q in np.linspace(.03, 1.40, int(4.6 * r))]
                many.append(("rib", {"high": 1.0, "tone": "house"}, [(x + (r + .02) * math.cos(q), (r + .02) * math.sin(q), .4, q) for q in np.arange(24) * math.pi / 12 if abs(math.sin(q) + 1) > .1]))
            _mast(x + .22 * r, .30 * r, z0 + q9 * r * math.sqrt(1 - .22 ** 2 - .30 ** 2) - .3, 8.0 * k, parts)
        # the bridge of pipes and the walk that runs over all of them, from the house to the foremost tank: it lies on their tops
        mids = [(c[0] + c[1]) / 2 for c in C]
        x0, x1 = a + .1, mids[-1] + .34 * r
        parts += [PL.tube("GAS PIPE", "silver", [(x0, y, zw + .45), (x1, y, zw + .45)], q * k, 6 if K.light() else 14) for y, q in ((-1.3, .30), (-2.05, .34), (-2.75, .22), (-3.25, .22))]
        free, zl = math.sqrt(1 - (1 - 2.6 / (q9 * r)) ** 2) * r if 2.6 < q9 * r else r, zw - 2.0      # so far from a tank's middle its cover lies under the lower beams
        beams = ((-3.5, -3.3), (.72, .92))
        parts += [PL.slab("PIPE BEAM", "gear", x0, x1, y0, y1, zw - .30, zw, 0) for y0, y1 in beams]
        for m in mids:                                                      # its feet on the covers
            for q in (-.30 * r, .30 * r):
                parts += [PL.slab("BRIDGE FOOT", "gear", m + q - .14, m + q + .14, y0, y1, z0 + q9 * r * math.sqrt(max(0, 1 - .30 ** 2 - (.5 * (y0 + y1) / r) ** 2)) - .15, zw - .25, 0) for y0, y1 in beams]
        for g0, g1 in zip([a - free, *mids], mids):                          # between two tanks a frame of beams carries it
            p, q = g0 + free, g1 - free
            if q - p < 3:
                continue
            n_ = max(2, round((q - p) / 3.2))
            X = np.linspace(p, q, n_ + 1)
            for y0, y1 in beams:
                y = (y0 + y1) / 2
                parts.append(PL.slab("PIPE BEAM", "gear", p, q, y0, y1, zl - .12, zl + .10, 0))
                if K.light():
                    continue
                parts += [PL.tube("PIPE FRAME STAY", "gear", [(X[i], y, zl if i % 2 else zw - .2), (X[i + 1], y, zw - .2 if i % 2 else zl)], .075, 6) for i in range(n_)] + [PL.tube("PIPE FRAME STAY", "gear", [(x, y, zl), (x, y, zw - .2)], .055, 5) for x in X]
            if not K.light():
                parts += [PL.slab("PIPE BEAM TIE", "gear", x - .06, x + .06, -3.4, .9, zl - .06, zl + .06, 0) for x in X]
        L = [(xm, s * 3.4 * k, 0) for s in (-1, 1)]                          # one stand, where the pipes to the crossing come down
        T = [(xm, -3.4, zl), (xm, .82, zl)]
        parts += [PL.tube("PIPE FRAME", "gear", [p, q], .24, 6 if K.light() else 12) for p, q in zip(L, T)]
        if not K.light():
            for t0, t1 in ((.12, .40), (.40, .68), (.68, .94)):
                A, D = ([E(p) + (E(q) - p) * f for f in (t0, t1)] for p, q in zip(L, T))
                parts += [PL.tube("PIPE FRAME STAY", "gear", [A[0], D[0]], .10, 8), PL.tube("PIPE FRAME STAY", "gear", [A[0], D[1]], .08, 7)]
            parts += [PL.slab("PIPE BEAM TIE", "gear", x - .08, x + .08, -3.4, .9, zw - .12, zw, 0) for x in np.arange(x0 + 1, x1, 3.0)]
        for x, s, long, wide, high, i in _ball_houses(v):                    # in the corners between them: the compressors, motors, stores
            Q = S.Walls([(x - long / 2, min(s * (w - 1.9), s * (w - 1.9 - wide))), (x + long / 2, min(s * (w - 1.9), s * (w - 1.9 - wide))), (x + long / 2, max(s * (w - 1.9), s * (w - 1.9 - wide))), (x - long / 2, max(s * (w - 1.9), s * (w - 1.9 - wide)))], 0, high)
            if not K.light():
                Q.door(3, .5 * wide, .04, .3)
                out = 0 if s < 0 else 2
                for q in np.arange(1.5, long - 1.2, 2.6):
                    Q.louvre(out, q, .9, 1.6, 1.4) if (i + int(q)) % 3 else Q.window(out, q, 1.55, .6, .6)
            parts += Q.parts()
            many += Q.many
            if not K.light():
                y = s * (w - 1.9 - wide / 2)
                many.append(("fan", {"wide": 1.3, "high": 1.4}, [(x + q * long, y, high, 0.0) for q in ((-.25, .2) if i % 2 else (.0,))]))
                parts += [PL.tube("GAS PIPE", "silver", F._soft([(x + q, y - s * wide * .5, 1.2), (x + q, y - s * (wide * .5 + .9), 1.2), (x + q, y - s * (wide * .5 + .9), .02)], .2), .16, 10) for q in (-1.1, -.5, .6)]
                parts += _foam(x + (long / 2 + 1.6) * (1 if i % 2 else -1), s * (w - 2.6), 0, 40) + S.cabinet((x - (long / 2 + 1.4) * (1 if i % 2 else -1), s * (w - 1.7), 0), (.75, .38, 1.05), 90 * s, "red")
        wc, tray = w - .3, 2.4 * k
    _walk(yw, top_a + 1 if h else a + .1, top_b - 1 if h else x1, zw, parts, many, 1.2, legs=False)
    if v.kind == "trunk" and not K.light():
        parts += [PL.slab("WALKWAY POST", "gear", x - .09, x + .09, y - .07, y + .07, h, zw - .1, 0) for x in np.arange(top_a + 2, top_b - 1, 6.0) for y in (yw - .42, yw + .42)]
    zc = tray + 1.35
    n = 5
    G0 = []
    if v.kind == "trunk":
        _cross(xm, wc, zc, n, ys, zp, .30 * k, G0, k, 2.0 * k)
        G0 = [p for p in G0]
    else:                                                                # between two balls: a frame of its own, its pipes drop down from the bridge
        n = 4
        step = min(2.0 * k, (_cells(v)[0][1] - _cells(v)[0][0] - 2 * r + .3 * r) / 4)
        _cross(xm, wc, zc, n, [], 0, .30 * k, G0, k, step)
        G0 += [PL.tube("GAS PIPE", "silver", [(xm + (i - 1.5) * .6, -1.3 - .6 * i, zw + .4), (xm + (i - 1.5) * .6, -1.3 - .6 * i, zc)], .24 * k, 6 if K.light() else 12) for i in range(4)]
        G0 += [PL.tube("MANIFOLD", "silver", [(xm - 1.5 * step, -2.2, zc), (xm + 1.5 * step, -2.2, zc)], .26 * k, 6 if K.light() else 14)]
    parts += G0
    if not K.light():                                                    # the platform beside the crossing, stairs, lamps; the machine house on deck
        q = n * 1.0 * k + 1.2 * k
        if v.kind == "trunk":
            parts += [PL.slab("MANIFOLD FLOOR", "steel", xm - q, xm + q, *sorted((s * (wc - 4.4 * k), s * (wc - 7.2 * k))), tray - .08, tray, 0) for s in (-1, 1)]
            parts += [PL.slab("MANIFOLD FLOOR POST", "gear", x - .10, x + .10, s * y - .10, s * y + .10, 0 if y > _trunk_top(v) else h - .05, tray - .08, 0) for s in (-1, 1) for x in np.linspace(xm - q + .3, xm + q - .3, 4) for y in (wc - 4.6 * k, wc - 7.0 * k)]
            many += [g for s in (-1, 1) for g in K.guard([(xm - q, s * (wc - 7.2 * k), tray), (xm + q, s * (wc - 7.2 * k), tray)])]
    if v.kind == "trunk":
        # the machine house stands on the trunk, aft to port
        x0 = a + .30 * (xm - a)
        L, W, H = 19 * k, min(9.0 * k, _trunk_top(v) - yw - 1.9), 4.2 * k + .6
        y = (_trunk_top(v)) - .6 - W / 2
        if W > 2.4:
            Q = S.Walls([(x0, y - W / 2), (x0 + L, y - W / 2), (x0 + L, y + W / 2), (x0, y + W / 2)], h, h + H)
            if not K.light():
                for s_ in np.arange(1.5, L - 1, 3.2):
                    Q.louvre(0, s_, h + .8, 1.8, 1.5)
                    Q.louvre(2, s_ + .8, h + .8, 1.8, 1.5)
                Q.door(3, W / 2, h + .04, .4)
            parts += Q.parts()
            many += Q.many
            if not K.light():
                many.append(("fan", {"wide": 1.6, "high": 1.6}, [(x0 + q * L, y, h + H, 0.0) for q in (.2, .5, .8)]))
                many += K.guard([(x0 + .1, y - W / 2 + .1, h + H), (x0 + L - .1, y - W / 2 + .1, h + H), (x0 + L - .1, y + W / 2 - .1, h + H), (x0 + .1, y + W / 2 - .1, h + H), (x0 + .1, y - W / 2 + .1, h + H)])
    if not K.light():
        for s in (-1, 1):
            y = s * (w - .7)
            parts += [p for x0, x1 in ((a + 1, xm - 8 * k), (xm + 8 * k, b - 1)) for p in (PL.tube("DECK PIPE", "red", F.deck_run([(x0, y, .32), (x1, y, .32)]), .10, 8),)]
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _gas_high(v) -> float:
    return _trunk_high(v) + 12.2 * _k(v) if v.kind == "trunk" else _ball(v)[0] + _ball(v)[1] * _radius(v) + 9.2 * _k(v)


def _gas_rooms(v):
    k, w, h = _k(v), v.wide / 2, _trunk_high(v)
    a, b = _ends(v)
    xm = _mid(v)
    if v.kind == "trunk":
        y0 = _trunk_top(v)
        q = 8.5 * k
        x0 = a + .30 * (xm - a)
        out = [(a, b, -.5 * v.across, .5 * v.across, 0, h), (a, b, -max(y0, 2.2), max(y0, 4.6 * k + 1.2), h, h + 4.5), (xm - q, xm + q, -w + .3, w - .3, 0, h + 4.4 * k + 1), (x0 - .3, x0 + 19 * k + .3, 0, y0, h, h + 4.2 * k + 3.3)]
        out += [(c + (.30 + .34) * (d - c) - 1.1, c + (.30 + .34) * (d - c) + 1.3, -.40 * y0 - 1.3, -.40 * y0 + 1.3, h, h + 12.2 * k + .3) for c, d in _cells(v)]                      # the vent masts
        return (*out, *((x, z, *sorted((s * (w - 1.0), s * (w - .4))), 0, .5) for s in (-1, 1) for x, z in ((a, xm - q), (xm + q, b))), *((a, b, *sorted((s * p, s * (p + q))), g, g + t) for s in (-1, 1) for p, q, g, t in ((.5 * v.across, .9, 0, 3), (y0, .4, h, .6))))
    r = _radius(v)
    out = [((c[0] + c[1]) / 2 - f * r - .3, (c[0] + c[1]) / 2 + f * r + .3, -g * r - .3, g * r + .3, 0, .13 * r + .97 * r * z) for c in _cells(v) for f, g, z in ((1, .45, .55), (.92, .92, .45), (.45, 1, .55), (.6, .6, 1.0))]
    return (*out, *((x - l / 2 - .1, x + l / 2 + .1, *sorted((s * (w - 1.8), s * (w - 2.0 - d))), 0, h_ + 1.6) for x, s, l, d, h_, _i in _ball_houses(v)), (a + 2.2, b, -3.6 * k - .4, 3.6 * k + .4, 0, 1.08 * r + 3), (xm - 5.5 * k, xm + 5.5 * k, -w + .3, w - .3, 0, 5.2 * k), *(((c[0] + c[1]) / 2 - 1, (c[0] + c[1]) / 2 + .22 * r + 1.6, 0, .3 * r + 1.6, 0, _gas_high(v)) for c in _cells(v)))


def _gas_cargo(v):
    if v.kind == "trunk":
        a, b = _ends(v)
        h = _trunk_high(v)
        return trunk(v.inside, b - a, .84 * v.wide, -(v.depth - bottom(v.depth) - .8), h - 1., (a + b) / 2,
                     shoulder=UPRIGHT * h, end_slope=END_INSET / (1 - UPRIGHT), across=v.across, side_slope=SIDE_INSET / (1 - UPRIGHT))
    r = _radius(v) - .8                                                  # (the tank in its thick coat)
    return tuple(c for a, b in _cells(v) for c in ball(v.inside, (a + b) / 2, max(_ball(v)[0], r + bottom(v.depth) - v.depth), r))


GAS = Deck("ship_gas", "Gas tanks: trunk or balls", _gas, asks=("bed", "wide", "depth"), cargo=_gas_cargo, weight=0, normal=1.8, fine=1.6, least=30, whole=True, ships=(85, 340), size=lambda v: (v.bed, v.wide - .6, _gas_high(v)), floor=lambda v: None, mass=lambda v: .20 * v.bed * v.across, high=lambda v: .25 * _gas_high(v), far="gas_white", rooms=_gas_rooms,
           fields=(Field("kind", "Tanks", (Option("trunk", "Under a raised trunk"), Option("balls", "Balls under round covers")), True, G), Number("tanks", "How many", 2, 6, 1, "", True, G), Number("across", "Breadth", 6, 55, .1, "m", True, G), Field("inside", "In the tanks", (Option("lng", "Natural gas, cold"), Option("lpg", "Propane or butane", .5), Option("empty", "Nothing", .3)), True, G)),
           auto={"tanks": lambda f: float(np.clip(round(f["bed"] / (1.15 * f["wide"])), 2, 5)), "across": lambda f: min(.94 * f["wide"], f["wide"] - 5.0)})
MODULES = (OIL, GAS)
