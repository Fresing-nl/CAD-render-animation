"""The deck of a container ship (task 0890d): hatches side by side between bridges of steel from which people lash the boxes, the bridges 1 to 4 floors high; plugs for the cold ones, ladders, stackers."""
import math

import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ..model import Model
from ..ship_frame import Deck, Number

E = np.array
G = "Deck"
BAY = 14.4
ROW = 2.5
TIER = 2.62


def _bays(v):
    n = max(1, int((v.bed + 1.3) / BAY))
    return [(k + .5) * BAY - n * BAY / 2 for k in range(n)]


def _rows(v) -> int:
    return int((v.wide + .06) / ROW)


def _top(v) -> float:
    return v.high + .62


def _bridge(v, x, parts, many, seed):
    """One bridge right across her: posts in pairs at every second gap between the rows, floors with rails, crossed stays, ladders, sockets for the cold ones."""
    n, w = _rows(v), v.wide / 2 - .05
    t0 = _top(v)
    floors = int(v.bridges)
    ys = [(q - n / 2) * ROW for q in range(0, n + 1, 2)]
    ys = sorted({round(max(-w + .15, min(w - .15, y)), 2) for y in [*ys, -w + .15, w - .15]})
    top = t0 + TIER * floors
    for y in ys:
        parts += [PL.slab("LASHING BRIDGE", "band", x + a - .13, x + a + .13, y - .10, y + .10, 0, top, 0) for a in (-.46, .46)]
    for q in range(floors + 1):
        z = t0 + TIER * q - (.0 if q else .0)
        parts.append(PL.slab("LASHING FLOOR", "gear", x - .58, x + .58, -w, w, z - .14, z, 0))
        if q:
            many += K.guard([(x - .55, -w + .03, z), (x - .55, w - .03, z)]) + K.guard([(x + .55, -w + .03, z), (x + .55, w - .03, z)])
        if K.light():
            continue
        if q < floors:
            for i, (a, b) in enumerate(zip(ys, ys[1:])):
                if i % 3 == seed % 3 and b - a > 2:                    # stays that keep it from racking
                    parts += [PL.tube("LASHING STAY", "band", [(x, a + .1, z), (x, b - .1, z + TIER - .15)], .055, 5), PL.tube("LASHING STAY", "band", [(x, b - .1, z), (x, a + .1, z + TIER - .15)], .055, 5)]
            for s in (-1, 1):
                y = s * (.55 * w + .4 * (q % 2))
                parts += F.ladder((x, y, z), (x, y, z + TIER + .9), .40, "crane")
        if q == 1 or floors == 0:                                      # the plugs
            parts += [PL.rbox("SOCKET BOX", "white", (.22, .5, .7), (x + .40, y + .5, z + .75), .03, 1) for y in ys[:-1][::2]]
    if not K.light():
        parts += [PL.rbox("TWISTLOCK BIN", "crane", (.7, 1.0, .75), (x, s * (w - 1.1), t0 + .38), .04, 1) for s in (-1, 1)] + F.lifebuoy((x + .60, .2 * w, t0 + TIER + .8), (1, 0, 0)) if floors else []


def _cells(v):
    n, w = _rows(v), v.wide / 2
    parts, many = [], []
    X = _bays(v)
    ph = n * ROW / 2
    k = 1 if n < 8 else 2 if n < 11 else 3 if n < 16 else 4             # hatch covers beside one another
    cuts = [round(q * n / k) * ROW - ph for q in range(k + 1)]
    for x in X:
        parts.append(PL.slab("COAMING", "gear", x - 6.30, x + 6.30, -min(ph, w - 1.1), min(ph, w - 1.1), 0, v.high, .03))
        parts += [PL.slab("HATCH COVER", "band", x - 6.36, x + 6.36, a + .04, b - .04, v.high + .04, v.high + .56, .04) for a, b in zip(cuts, cuts[1:])]
        if K.light():
            continue
        parts += [PL.slab("CONTAINER SHOE", "gear", x + a * 6.02 - .12, x + a * 6.02 + .12, (q - (n - 1) / 2) * ROW + s * 1.13 - .09, (q - (n - 1) / 2) * ROW + s * 1.13 + .09, v.high + .56, v.high + .60, 0) for a in (-1, 1) for q in range(n) for s in (-1, 1)] if v.close else []
        for s in (-1, 1):                                              # ribs of the frame, posts that carry the outermost row over the walk along the side
            many.append(("rib", {"high": round(v.high, 1), "tone": "gear"}, [(x + q, s * min(ph, w - 1.1), 0, s * math.pi / 2) for q in np.linspace(-5.4, 5.4, 6)]))
            if ph > w - 1.1:
                parts += [PL.slab("STANCHION", "gear", x + q - .14, x + q + .14, *sorted((s * (w - .35), s * (w - .08))), 0, v.high + .5, 0) for q in (-6.0, 6.0)]
    for i, (a, b) in enumerate(zip(X, X[1:])):
        if v.bridges:
            _bridge(v, (a + b) / 2, parts, many, i)
        elif not K.light():
            many.append(("fan", {"wide": 1.0, "high": 1.8}, [((a + b) / 2, s * .5 * w, 0, 0.0) for s in (-1, 1)]))
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _rooms(v):
    X = _bays(v)
    out = [(x - 6.4, x + 6.4, -v.wide / 2, v.wide / 2, 0, _top(v)) for x in X]
    if v.bridges:
        out += [((a + b) / 2 - .62, (a + b) / 2 + .62, -v.wide / 2, v.wide / 2, 0, _top(v) + TIER * v.bridges + 1.1) for a, b in zip(X, X[1:])]
    return tuple(out)


CELLS = Deck("lash_deck", "Hatches with lashing bridges", _cells, asks=("bed", "wide"), weight=0, least=BAY, ships=(90, 420), normal=1.6, whole=True, size=lambda v: (len(_bays(v)) * BAY - 1.6, v.wide, _top(v) + TIER * v.bridges), rooms=_rooms,
             floor=lambda v: (_bays(v)[0] - 6.4, _bays(v)[-1] + 6.4, _rows(v) * ROW / 2, _top(v)), mass=lambda v: .30 * v.bed * v.wide, posts=lambda v: () if v.bridges else tuple((a + b) / 2 for a, b in zip(_bays(v), _bays(v)[1:])),
             fields=(Number("bridges", "Lashing bridges, floors", 0, 4, 1, "", True, G), Number("high", "Height of the frames", .8, 5, .1, "m", True, G)),
             auto={"bridges": lambda f: float(np.clip(round(f["length"] / 112 - .4), 0, 4)), "high": lambda f: float(np.clip(.8 + .0045 * f["length"], 1.2, 2.6))})
MODULES = (CELLS,)
