"""What stands on the two ends of an inland ship (task 0890d): at the bow the anchor winches, bollards, the mast that folds down for bridges; at the stern the winch of the stern anchor, bollards, a
small boat on its davit, a flag staff."""
import math

import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Number, Thing
from .heavy_gear import chain, drum_winch

E = np.array
G = "Bow and stern"
SCALE = Number("scale", "Size", .5, 1.4, .05, "", True, G)


def _auto(f):
    return round(float(np.clip(f["beam"] / 11.4, .50, 1.15)) * 20) / 20


def _mast(k) -> float:
    """How high her folding mast is. Rhine rules, 3.08: its lamp 5 m over the water (4 m on a ship up to 40 m) and 1 m over the side lamps."""
    return min(5.2, 1.6 + 4.2 * k)


def _coil(x, y, z=0.0, r=.42, turns=4) -> list:
    return [PL.tube("ROPE COIL", "rope", [(x + r * math.cos(a) * (1 - .03 * i), y + r * math.sin(a), z + .045 + .075 * i) for i in range(turns) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .038, 5)]


def _fore(v):
    k = v.scale
    parts, many, moves, lamps = [], [], {}, []
    q = .46 * k
    for s in (1, -1):
        g = drum_winch((0, .95 * k, 0), q, 1, 1)
        parts += g if s > 0 else [p.mirrored() for p in g]
        yc = s * (.95 * k - .75 * q)
        parts += chain((.55 * q, yc, 1.30 * q), (1.35 * k, yc, .24 * k), .42 * k) + [PL.cyl("CHAIN PIPE", "black", (1.30 * k, yc, .27 * k), (1.62 * k, yc, .02), .17 * k, 8 if K.light() else 18), PL.slab("CHAIN STOPPER", "gear", .86 * k, 1.12 * k, yc - .17 * k, yc + .17 * k, 0, .30 * k, .02)]
    h = _mast(k)
    m = -1.75 * k
    n0 = len(parts)                                                       # the mast: it folds aft about a pin over its foot
    parts += [PL.cyl("FOREMAST", "upper", (m, 0, .75), (m, 0, h), .075 * k, 7 if K.light() else 16, r2=.05 * k), PL.tube("MAST YARD", "upper", [(m, -.7 * k, .86 * h), (m, .7 * k, .86 * h)], .028, 7)]
    if not K.light():
        parts += [PL.tube("MAST STAY", "steel", [(m, 0, .8 * h), (m - .02, s * .16, .8)], .010, 4) for s in (-1, 1)] + [PL.cyl("WEIGHT", "black", (m, -.16, .52), (m, .16, .52), .20, 14)]
        parts += F.whip((m, .6 * k, .86 * h), 1.2) + [PL.rbox("CAMERA", "black", (.18, .09, .09), (m + .12, -.45 * k, .86 * h + .10), .02, 1), PL.tube("HALYARD", "rope", [(m + .06, .5 * k, .86 * h), (m + .07, .12, .9)], .008, 4)]
    lamps.append(F.nav(parts, "masthead.fore", "masthead", (m + .02, 0, h + .14), d=.16, h=.2))
    if not K.light():
        lamps.append(F.flood(parts, "flood.bow", (m - .1, 0, .70 * h), (-1, 0, -.35), .28, .2))
    for p in parts[n0:]:
        p.node = "bow_mast"
    moves["bow_mast"] = Move((m, 0, .75), (0, 1, 0), "turn", -88, 0, title="Mast at the bow folds")
    parts += [K.side("MAST FOOT", "upper", [(m - .22, 0), (m + .22, 0), (m + .13, .92), (m - .13, .92)], *sorted((s * .20, s * .24))) for s in (-1, 1)] + [PL.cyl("MAST PIN", "steel", (m, -.28, .75), (m, .28, .75), .035, 10)]
    if K.light():
        return Model(S._joined(parts), lamps=lamps, moves=moves)
    many += [("bitts", {"high": round(max(.3, .5 * k), 1)}, [(x * k, s * y * k, 0, 0.0) for x, y in ((-1.2, 2.65), (1.55, 2.05)) for s in (-1, 1)])]
    parts += [PL.rbox("STORE HATCH", "upper", (.95 * k, .95 * k, .42 * k), (-.85 * k, .0, .21 * k), .03, 1), PL.rbox("STORE HATCH LID", "upper", (1.05 * k, 1.05 * k, .07), (-.85 * k, 0, .45 * k), .02, 1), PL.tube("HATCH GRIP", "steel", [(-.85 * k - .15, .3 * k, .47 * k + .02), (-.85 * k - .15, .3 * k, .47 * k + .09), (-.85 * k + .15, .3 * k, .47 * k + .09), (-.85 * k + .15, .3 * k, .47 * k + .02)], .012, 5)]
    parts += F.vent((-2.1 * k, 1.35 * k, 0), .8, .11, 180, "upper") + F.vent((-2.1 * k, -1.35 * k, 0), .8, .11, 180, "upper") + _coil(.35 * k, -2.55 * k, r=.36) + _coil(-2.2 * k, 2.2 * k, r=.40, turns=3)
    parts += [PL.cyl("BELL", "bronze", (m + .30, 0, 1.35), (m + .30, 0, 1.55), .11, 14, r2=.05), PL.tube("BELL ARM", "steel", [(m, 0, 1.62), (m + .30, 0, 1.62), (m + .30, 0, 1.54)], .012, 5)]
    c = (m + .02, .52 * k, .62 * h)                                      # the black ball she shows at anchor, stowed low
    parts += [PL.cyl("ANCHOR BALL", "black", (c[0], c[1], 1.0), (c[0], c[1], 1.03), .28, 18), PL.rbox("ROPE BOX", "timber", (.9 * k, .55 * k, .5 * k), (-.3 * k, 2.55 * k, .25 * k), .03, 1)]
    parts += S.cabinet((-2.3 * k, .55 * k, 0), (.5, .3, .8), 180, "red")
    hx = -3.55 * k                                                       # the hood over the way down to the store, a reel of wire, two timber fenders, a bench
    parts += [K.side("STORE HOOD", "upper", [(hx - .75, 0), (hx + .75, 0), (hx + .75, 1.05), (hx - .35, 1.75), (hx - .75, 1.75)], 1.0 * k, 1.0 * k + 1.0), PL.slab("STORE HOOD EDGE", "band", hx - .80, hx - .30, 1.0 * k - .05, 1.0 * k + 1.05, 1.75, 1.80, .01)]
    many += [("door", {}, [(hx - .76, 1.0 * k + .5, -.18, math.pi)])]
    parts += [PL.cyl("WIRE REEL", "winch", (hx, -1.9 * k + d, .62), (hx, -1.9 * k + d + .05, .62), .52, 20) for d in (0, .9)] + [PL.cyl("WIRE", "steel", (hx, -1.9 * k + .05, .62), (hx, -1.9 * k + .9, .62), .36, 18)] + [K.side("REEL FOOT", "winch", [(hx - .4, 0), (hx + .4, 0), (hx + .06, .66), (hx - .06, .66)], -1.9 * k + d - .06, -1.9 * k + d) for d in (0, .99)]
    parts += [PL.cyl("TIMBER FENDER", "timber", (hx - .9, s * 3.55 * k, .14), (hx + 1.0, s * 3.35 * k, .14), .13, 10) for s in (-1, 1)]
    return PL.trimmed(Model(S._joined(parts), lamps=lamps, moves=moves, many=K.gather(many)))


def _fore_rooms(v):
    k = v.scale
    return (-4.5 * k - .4, 2.1 * k, -2.95 * k - .08, 2.95 * k + .08, 0, 1.85), (-2.0 * k, -1.4 * k, -.8 * k, .8 * k, 0, _mast(k) + .8), (-4.5 * k - .3, -4.5 * k + 2.4, -3.85 * k, 3.85 * k, 0, .35)


FORE = Thing("river_foredeck", "Anchor winches and folding mast", _fore, where="fore", ships=(30, 140), normal=1.5, size=lambda v: (9.0 * v.scale, 5.9 * v.scale, _mast(v.scale) + .4), rooms=_fore_rooms,
             fields=(SCALE,), auto={"scale": _auto}, mass=lambda v: 5 * v.scale ** 3, far="gear")


def _boat(l, node="body") -> list:
    """An open work boat of light metal, upside up on its davit: a shell with a thickness, benches, a small engine."""
    from ...vehicles.kit import part
    b, d = .36 * l, .15 * l
    X = np.linspace(-.5, .5, 9)                                          # sections: keel, chine, gunwale; the inside skin follows 4 cm within
    half = np.interp(X, [-.5, -.2, .1, .35, .5], [.42, .5, .48, .27, .015]) * b
    top = d + .05 * l * np.clip(X + .1, 0, 1) ** 1.5 * 2
    keel = np.interp(X, [-.5, .2, .42, .5], [0, 0, .04 * l, .11 * l])
    rows = []
    for q in (0.0, .035):
        y0, z0 = np.maximum(half - q, .004), keel + q
        xs = X * l - q * np.sign(X) * (np.abs(X) > .45)
        rows += [np.stack([np.stack([xs, s * y0 * a, z0 + (top - z0) * c], 1) for s, a, c in ((-1, 1, 1), (-1, .80, .22), (0, 0, 0), (1, .80, .22), (1, 1, 1))], 1)]
    V = np.concatenate([r.reshape(-1, 3) for r in rows])
    n, m = len(X), 5
    T = []

    def quad(a, c, e, g):
        T.extend([(a, c, e), (a, e, g)])
    for i in range(n - 1):
        for j in range(m - 1):
            a = i * m + j
            quad(a, a + 1, a + m + 1, a + m)
            quad(n * m + a, n * m + a + m, n * m + a + m + 1, n * m + a + 1)
        for j in (0, m - 1):                                              # the gunwale
            a = i * m + j
            quad(*((a, a + m, n * m + a + m, n * m + a) if j == 0 else (a, n * m + a, n * m + a + m, a + m)))
    for i in (0, n - 1):                                                  # the transom, the stem
        for j in range(m - 1):
            a = i * m + j
            quad(*((a, n * m + a, n * m + a + 1, a + 1) if i == 0 else (a, a + 1, n * m + a + 1, n * m + a)))
    out = [part("WORK BOAT", "alu", V, E(T), 28, node)]
    out += [PL.slab("BOAT BENCH", "timber", x - .13, x + .13, -.40 * b, .40 * b, .62 * d, .62 * d + .03, .005, node=node) for x in (-.30 * l, .02 * l)]
    out += [PL.rbox("BOAT ENGINE", "black", (.26, .24, .36), (-.5 * l - .10, 0, d + .22), .06, 2, node=node), PL.rbox("BOAT ENGINE LEG", "black", (.10, .07, .62), (-.5 * l - .10, 0, d - .22), .02, 1, node=node)]
    return out


def _aft(v):
    k = v.scale
    parts, many, moves, lamps = [], [], {}, []
    g = drum_winch((-.45 * k, -.70 * k, 0), .36 * k, 1, 1)                 # the stern anchor's winch
    parts += g
    parts += chain((-.65 * k, -.97 * k, .47 * k), (-1.9 * k, -.97 * k, .10 * k), .36 * k)
    xb, yb, zb, l = .55 * k, 1.75 * k, .62, 3.4 * k
    n0 = len(parts)
    parts += [p.moved(E([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]]), E([xb - .2, .0, 0])) for p in ()]
    parts += [p.moved(t=(-.35 * k, yb, zb)) for p in _boat(l)]
    lash = parts[n0:]
    for p in lash:
        p.node = "work_boat"
    parts += [PL.cyl("DAVIT", "crane", (-.35 * k + .1, yb - 1.05 * k, 0), (-.35 * k + .1, yb - 1.05 * k, 2.2 * k), .075, 6 if K.light() else 14), PL.tube("DAVIT", "crane", [(-.35 * k + .1, yb - 1.05 * k, 2.1 * k), (-.35 * k + .1, yb - .7 * k, 2.55 * k), (-.35 * k + .1, yb, 2.65 * k)], .06, 5 if K.light() else 10)]
    parts.append(PL.tube("DAVIT WIRE", "steel", [(-.35 * k + .1, yb, 2.62 * k), (-.35 * k + .1, yb, zb + .75)], .012, 4))
    moves["work_boat"] = Move((0, 0, 0), (0, 0, 1), "slide", 0, .9 * k, title="Work boat, lifted")
    if K.light():
        return Model(S._joined(parts), moves=moves)
    parts += [PL.rbox("BOAT CRADLE", "timber", (.12, 1.0 * k, .24), (x * k, yb, .12), .01, 0) for x in (-1.2, .5)] + [PL.rbox("BOAT CRADLE", "timber", (.10, .12, .5), (x * k, yb + s * .36 * k, .34), .01, 0) for x in (-1.2, .5) for s in (-1, 1)]
    parts += [PL.tube("BOAT SLING", "rope", [(-.35 * k + .1, yb, zb + .75), (-.35 * k + a * l, yb + b, zb + .15 * l)], .010, 4) for a, b in ((-.42, .4 * k), (-.42, -.4 * k), (.38, 0))]
    for p in parts[-3:]:
        p.node = "work_boat"
    many += [("bitts", {"high": round(max(.3, .5 * k), 1)}, [(-.2 * k, -2.75 * k, 0, 0.0)])]
    parts += _coil(-1.1 * k, -2.2 * k, r=.38) + _coil(1.05 * k, .15 * k, r=.34, turns=3)
    parts += [PL.tube("FLAG STAFF", "timber", [(-1.65 * k, 0, 0), (-2.15 * k, 0, 2.5)], .028, 8), PL.rbox("GAS LOCKER", "white", (.55, 1.1, .85), (1.2 * k, -1.2 * k, .43), .03, 1), PL.rbox("ENGINE HATCH", "deck", (1.0 * k, .9 * k, .22), (.85 * k, -.0, .11), .03, 1)]
    return PL.trimmed(Model(S._joined(parts), moves=moves, many=K.gather(many)))


AFT = Thing("river_sterndeck", "Stern anchor winch and work boat", _aft, where="aft", ships=(30, 140), normal=1.5, size=lambda v: (4.4 * v.scale, 6.3 * v.scale, 2.8 * v.scale), rooms=lambda v: ((-2.25 * v.scale, 1.6 * v.scale, -1.4 * v.scale, 2.5 * v.scale, 0, 2.8 * v.scale), (-1.6 * v.scale, 1.2 * v.scale + .4, -3.1 * v.scale, 2.5 * v.scale, 0, 1.0), (-2.3 * v.scale - .2, -1.6 * v.scale, -.2, .2, 0, 2.7)),
            fields=(SCALE,), auto={"scale": _auto}, mass=lambda v: 3 * v.scale ** 3, far="gear")
MODULES = (FORE, AFT)
