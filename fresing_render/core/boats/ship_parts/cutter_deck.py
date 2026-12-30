"""Between the control house and the spuds of a dredger with a cutter (task 0890e3): what drives her. On a small one a low housing with the engine and the pump in it; on a large one both are under
her deck, and on it stand what gives them air and takes their smoke away, their hatch, a generator. The pipe that carries off the sand runs over it and on to her stern."""
import math

import numpy as np

from .. import cutter_gear as G, dredge_gear as D, fit as F, plain as PL, ship_kit as K, steel_house as S
from ..model import Model
from ..ship_frame import Deck, Field, Option
from ..ship_pontoon import TOWER, plan_of

E = np.array
C = D.C


def _exhaust(x, y, z, h, r, deep=1.0) -> list:
    """A silencer that stands, its pipe bent aft at the top."""
    out = [PL.tube("EXHAUST PIPE", "gear", D.bend([(x, y, z), (x, y, z + h), (x - 3.4 * r * deep, y, z + h + 1.2 * r)], 1.6 * r, 5), r, 12)]
    if not K.light():
        out += [D.cyl("SILENCER", "alu", (x, y, z + .22 * h), (x, y, z + .74 * h), 2.1 * r, 22), D.cyl("SILENCER", "alu", (x, y, z + .74 * h), (x, y, z + .80 * h), 2.1 * r, 22, r2=r), D.cyl("SILENCER", "alu", (x, y, z + .16 * h), (x, y, z + .22 * h), r, 22, r2=2.1 * r)]
        out += [D.cyl("SILENCER BAND", "steel", (x, y, z + h * t), (x, y, z + h * t + .04), 2.13 * r, 22) for t in (.32, .62)]
    return out


def _saddles(xs, y, z, r, foot) -> list:
    out = []
    for x in xs:
        out += [PL.slab("PIPE SADDLE", C, x - .07, x + .07, y - r - .06, y + r + .06, foot, z - .45 * r, .01), PL.slab("PIPE SADDLE FOOT", C, x - .16, x + .16, y - r - .14, y + r + .14, foot, foot + .03, 0)]
        out += [] if PL.plain() else [D.tube("PIPE STRAP", "steel", [(x, y + (r + .012) * math.cos(t), z + (r + .012) * math.sin(t)) for t in np.linspace(-.4, math.pi + .4, 11)], .022, 5)]
    return out


# ------------------------------------------------------------------------------------------------- the housing
def housing(v) -> dict:
    p = plan_of(v)
    l = v.bed / 2
    w, r, y = min(v.wide / 2, .29 * v.beam, 2.4), p.pipe, abs(p.pipe_at[0])
    if y - r - .12 < w < y + r + .10:                                   # (the pipe would run in its side wall: it is narrower, so the pipe passes beside it)
        w = y - r - .12
    return {"p": p, "k": p.k, "x0": -l + .10, "x1": l - .05, "w": w, "h": 2.32 + .5 * p.k - p.pipe - .16, "py": p.pipe_at[0], "pz": p.pipe_at[1]}


def _housing(v):
    q = housing(v)
    p, k, x0, x1, w, h = (q[a] for a in ("p", "k", "x0", "x1", "w", "h"))
    parts, many = [], []
    W = S.Walls([(x0, -w), (x1, -w), (x1, w), (x0, w)], 0, h, r=.06, mat="upper")
    L = x1 - x0
    r, y, z = p.pipe, q["py"], q["pz"]
    a = x1 - 1.6 * k                                                    # the pipe comes up there: out of the roof, or out of the side
    aside = y < -w
    if not K.light():
        for i in range(4):
            o, u, nn, long = W.edge(i)
            if abs(nn[1]) > .9:                                         # doors and louvres by turns
                n = max(2, int((long - .8) / 1.7))
                for j in range(n):
                    s = long * (j + .5) / n
                    if aside and nn[1] < 0 and abs(o[0] + u[0] * s - a) < .55 + r * 1.3:
                        continue
                    if (j + (nn[1] > 0)) % 2 or aside and nn[1] < 0:       # (the pipe on its stands runs before that wall)
                        W.louvre(i, s, .55, min(1.15, .62 * long / n), h - 1.0)
                    else:
                        W.door(i, s, .04)
            elif nn[0] < 0:
                W.louvre(i, long * .5, .5, long * .42, h - 1.05)
    parts += W.parts()
    many += W.many
    # a band under the roof with her name; the roof a little broader, with lids over what can be lifted out
    parts += [S.extruded("HOUSING BAND", "band", [(x0 - .01, -w - .01), (x1 + .01, -w - .01), (x1 + .01, w + .01), (x0 - .01, w + .01)], max(2.14, h - .34), h - .06), PL.slab("HOUSING ROOF", "deck", x0 - .06, x1, -w - .06, w + .06, h - .05, h + .015, .01)]
    if not aside:
        line = [(a, y, h - 1.2), (a, y, z), (-v.bed / 2, y, z)]
        foot = h
    else:                                                              # beside the housing, along her starboard side
        line = [(a, -w + 1.4, .50 * h), (a, y, .50 * h), (a, y, z), (-v.bed / 2, y, z)]
        foot = 0
    parts.append(D.tube("DISCHARGE PIPE", "funnel", D.bend(line, 1.75 * r + .1 * k, 6), r, 30))
    if K.light():
        return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))
    parts += [D.ring("PIPE FLANGE", "funnel", x, y, z, r * 1.28, .05, "body", 28) for x in np.arange(a - 2.2 * r - .2 * k - .2, x0 + .4, -3.2)]
    parts += [D.cyl("PIPE FLANGE", "funnel", (a, -w, .5 * h), (a, -w - .05, .5 * h), r * 1.3, 28) if aside else D.cyl("PIPE FLANGE", "funnel", (a, y, h), (a, y, h + .05), r * 1.3, 28)]
    xs = np.arange(a - 2.6 * r - .4 * k, x0 + .3, -2.1)
    if foot:
        parts += _saddles(xs, y, z, r, foot)
    else:
        parts += [m for x in xs for m in G.stand(x, y, z, r, k)]
    # on the roof, on the other side of the pipe: exhausts, vents, a cooler with its fans, white boxes
    hi = w - .10
    lo = max(y + r * 1.3 + .10, -w + .3) if foot else -w + .3
    m = (lo + hi) / 2
    if hi - lo > .5:
        for i in range(2 if L > 4 else 1):
            parts += _exhaust(x0 + .24 * L + .62 * i, m, h, 1.35, .085)
        g = min(.42, (hi - lo) / 2)
        parts += [PL.slab("COOLER", "white", x0 + .48 * L, x0 + .48 * L + 1.3, m - g, m + g, h, h + .52, .02)] + [q_ for j in (0, 1) for q_ in (D.cyl("COOLER FAN", "dark", (x0 + .48 * L + .35 + .6 * j, m, h + .515), (x0 + .48 * L + .35 + .6 * j, m, h + .53), .8 * g if g < .33 else .27, 20),)]
        parts += S.cabinet((x0 + .72 * L, m, h), (.6, .5, .55), 90, "white")
        parts += F.vent((x0 + .30, m, h), .35, .09, 180, "upper")
    if lo > -w + .5 or foot:                                            # the free side
        parts += [PL.slab("ROOF LID", "deck", x0 + L * f, x0 + L * f + .8, -hi, -(r + .2) + min(0, y), h, h + .07, .02) for f in (.12, .40, .66)] if foot and y == 0 else []
    parts += F.ladder((x0 - .10, .76 * w, .05), (x0 - .10, .76 * w, h + .1), .38, "workgear") if x0 - .10 > -v.bed / 2 - .02 else []
    if not PL.plain():
        parts += S.pipes([(x1 - .1, w - .02, h + .06), (x0 + .15, w - .02, h + .06)], .028, 3, .075, "steel", (0, -1, 0))        # small pipes on the roof's edge, over the doors
        parts += [PL.slab("PIPE CLIP", "steel", x - .02, x + .02, w - .20, w + .02, h + .01, h + .04, 0) for x in np.arange(x0 + .5, x1 - .1, 1.1)]
        n = max(2, int((L - .8) / 1.7))                                 # (between a door and a grille)
        parts += S.cabinet((x0, -.76 * w, .5), (.42, .18, .6), 180, "red") + F.lifebuoy((x1 - L / n, w, 1.3), (0, 1, 0), .24)
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _housing_rooms(v):
    q = housing(v)
    p, w, h, r = q["p"], q["w"], q["h"], q["p"].pipe
    y, z = q["py"], q["pz"]
    out = [(q["x0"] - .10, q["x1"], -w - .15, w + .15, 0, h), (q["x0"], q["x1"], -w, w, h, h + 1.75), (-v.bed / 2, q["x1"] - .5, y - r * 1.4, y + r * 1.4, z - r * 1.4, z + r * 1.4)]
    if y < -w:
        out.append((-v.bed / 2 + .3, q["x1"] - 1.6 * p.k + r * 1.5, y - r * 1.4, -w + .2, 0, z + r * 1.4))
    return tuple(out)


# ------------------------------------------------------------------------------------------------- under her deck
def _air(x0, x1, y, b, k) -> tuple:
    """A white box a man high through which the engine room breathes: grilles all round, a door to go down."""
    h = 2.25
    W = S.Walls([(x0, y - b), (x1, y - b), (x1, y + b), (x0, y + b)], 0, h, r=.05, mat="upper")
    for i in range(4):
        _o, _u, n, L = W.edge(i)
        if n[0] < -.9 and 2 * b > 1.2:
            W.door(i, L / 2, .04)
        elif L > .9:
            m = max(1, round(L / 1.35))
            for j in range(m):
                W.louvre(i, L * (j + .5) / m, .60, min(1.05, .78 * L / m), 1.25)
    out = W.parts() + [PL.slab("AIR HOUSING", "upper", x0 - .06, x1 + .06, y - b - .06, y + b + .06, h - .03, h + .05, .02)]
    out += [PL.slab("AIR HOUSING FOOT", "dark", x0 - .02, x1 + .02, y - b - .02, y + b + .02, 0, .07, 0)] + [D.cyl("LIFTING EYE", "steel", (x, y + s * (b - .15), h + .05), (x, y + s * (b - .15), h + .14), .03, 8) for x in (x0 + .15, x1 - .15) for s in (-1, 1)]
    return out, W.many


def _silencer(x0, x1, y, b, k) -> tuple:
    """The engine's silencer, lying on a white base, and two pipes with bent necks at its aft end."""
    r = min(.42 * k, b - .12)
    z = .52 + r + .06
    out = [PL.slab("SILENCER BASE", "upper", x0 + .75, x1, y - b * .8, y + b * .8, 0, .50, .02)] + F.louvre(((x0 + .75 + x1) / 2, y - b * .8, .08), .9, .34, -90, 4, "upper")
    a = x0 + .80 + .30 * k
    out += [across_x("SILENCER", "alu", a, x1 - .15, y, z, r, 32), D.cyl("SILENCER", "alu", (a, y, z), (a - .22 * k, y, z), r, 32, r2=.6 * r), D.cyl("SILENCER", "alu", (x1 - .15, y, z), (x1 - .02, y, z), r, 32, r2=.6 * r)]
    out += [across_x("SILENCER BAND", "steel", x - .03, x + .03, y, z, r + .012, 32) for x in np.linspace(a + .3, x1 - .5, 3)] + [PL.slab("SILENCER FOOT", C, x - .05, x + .05, y - .7 * r, y + .7 * r, .48, z - .6 * r, 0) for x in (a + .3, x1 - .5)]
    for s in (-1, 1):                                                  # up, over and a little down again, so no rain runs in
        q, e, h = .10 * k, y + s * .24 * k, 2.55 * k + .25
        xe = a - .22 * k - .10
        out.append(D.tube("EXHAUST PIPE", "gear", D.bend([(a, e, z), (xe - .06, e, z), (xe - .06, e, h), (xe - .06 - .52 * k, e, h), (xe - .06 - .52 * k, e, h - .30 * k)], .20 * k, 6), q, 16))
    return out, []


def _hatchway(x0, x1, y, b, k) -> tuple:
    """The engine room's hatch: a coaming with two lids that come off to lift an engine out."""
    out = [PL.slab("HATCH COAMING", "funnel", x0, x1, y - b, y + b, 0, .42, .02)]
    m = (x0 + x1) / 2
    for a, e in ((x0 - .05, m - .02), (m + .02, x1 + .05)):
        out += [PL.slab("HATCH LID", "workgear", a, e, y - b - .05, y + b + .05, .42, .50, .015)] + [PL.slab("HATCH RIB", "workgear", a + .06, e - .06, y + g * b - .03, y + g * b + .03, .50, .56, 0) for g in (-.5, .5)]
        out += [D.cyl("LIFTING EYE", "steel", (x, y + g * (b - .15), .50), (x, y + g * (b - .15), .58), .04, 8) for x in (a + .2, e - .2) for g in (-1, 1)]
        out += [PL.slab("HATCH CLAMP", "steel", (a + e) / 2 - .05, (a + e) / 2 + .05, *sorted((y + g * (b + .03), y + g * (b + .09))), .30, .52, .005) for g in (-1, 1)]
    return out, []


def _generator(x0, x1, y, b, k) -> tuple:
    out = [PL.slab("GENERATOR SET", "funnel", x0 + .05, x1 - .05, y - b + .04, y + b - .04, .12, 1.72, .04), PL.slab("GENERATOR BED", C, x0, x1, y - b, y + b, 0, .13, 0)]
    out += [m for x in (.30, .72) for s in (-1, 1) for m in F.louvre((x0 + x * (x1 - x0), y + s * (b - .04), .45), .30 * (x1 - x0), .9, 90 * s, 6, "funnel")]
    return out + _exhaust(x0 + .5, y, 1.72, .75, .05), []


def _cooler(x0, x1, y, b, k) -> tuple:
    out = [PL.slab("COOLER", "white", x0, x1, y - b, y + b, .10, 1.05, .03), PL.slab("COOLER FOOT", "dark", x0 + .05, x1 - .05, y - b + .05, y + b - .05, 0, .11, 0)]
    r = min(.42 * (x1 - x0) / 2, .8 * b)
    out += [m for g in (.27, .73) for m in (D.cyl("COOLER FAN", "dark", (x0 + g * (x1 - x0), y, 1.045), (x0 + g * (x1 - x0), y, 1.06), r, 24), D.cyl("COOLER FAN", "steel", (x0 + g * (x1 - x0), y, 1.05), (x0 + g * (x1 - x0), y, 1.09), .25 * r, 12))]
    return out + F.louvre(((x0 + x1) / 2, y - b, .30), .7 * (x1 - x0), .55, -90, 6, "white"), []


def _tank(x0, x1, y, b, k) -> tuple:
    r = min(b - .05, (x1 - x0) / 2 - .05, .52)
    x = (x0 + x1) / 2
    out = [D.cyl("DAY TANK", "upper", (x, y, .35), (x, y, 1.85), r, 28), D.cyl("DAY TANK", "upper", (x, y, 1.85), (x, y, 1.93), r, 28, r2=.6 * r)] + [PL.slab("TANK LEG", C, x + s * .6 * r - .04, x + s * .6 * r + .04, y + g * .6 * r - .04, y + g * .6 * r + .04, 0, .4, 0) for s in (-1, 1) for g in (-1, 1)]
    return out + [D.tube("OIL PIPE", "steel", [(x + r - .03, y, .5), (x + r + .05, y, .5), (x + r + .05, y, .02)], .025, 6), D.cyl("TANK GLASS", "chrome", (x, y - r - .02, .6), (x, y - r - .02, 1.6), .018, 8)], []


def _cabinets(x0, x1, y, b, k) -> tuple:
    out = []
    for a, h in ((x0, 1.75), ((x0 + x1) / 2 + .02, 1.55)):
        e = a + (x1 - x0) / 2 - .02
        out += [PL.slab("SWITCH CABINET", "white", a, e, y - .30, y + .30, .08, h, .02), PL.slab("CABINET FOOT", "dark", a + .04, e - .04, y - .26, y + .26, 0, .09, 0), PL.slab("CABINET DOOR", "white", a + .05, e - .05, y - .325, y - .30, .14, h - .10, .008), PL.slab("CABINET HANDLE", "black", e - .14, e - .10, y - .35, y - .32, .8, 1.0, 0)]
    return out, []


ITEMS = {"air": (_air, 2.5, 2.35, 1), "silencer": (_silencer, 3.5, 3.6, 1), "hatch": (_hatchway, 2.2, .62, 1), "generator": (_generator, 2.4, 2.75, 0), "cooler": (_cooler, 1.6, 1.12, 0), "tank": (_tank, 1.2, 1.98, 0), "cabinets": (_cabinets, 1.5, 1.8, 0)}      # what makes it, how long, how high


def works(v) -> dict:
    """The pipe along her, and what stands beside it in one or two rows with a way between them, from the house aft: ((what, x0, x1, y, half its breadth), …)"""
    p = plan_of(v)
    l, k, r = v.bed / 2, p.k, p.pipe
    w, yo = v.wide / 2, p.pipe_at[0]
    yi = yo + r * 1.3 + .50                                              # so far from the pipe one can walk past it
    b1, b0 = min(.70, (w - yi) / 2), .85
    y1 = w - b1 - .02
    two = (y1 - b1) - (yi + 2 * b0) > .75
    rows = [(y1, b1, ("air", "generator", "cooler", "tank", "cabinets")), (yi + b0, b0, ("silencer", "hatch", "cooler", "air"))] if two else [(y1, b1, ("air", "silencer", "generator", "cooler", "tank"))]
    out = []
    for y, b, row in rows:
        x = l - .75
        for i in row:
            L = ITEMS[i][1]
            if b > .42 and x - L > -l + .45:
                out.append((i, x - L, x, y, b))
                x -= L + .80
    return {"p": p, "k": k, "l": l, "yo": yo, "zp": p.pipe_at[1], "up": l - .35 - 1.3 * r, "all": out}


def across_x(name, mat, x0, x1, y, z, r, n=30):
    return D.cyl(name, mat, (x0, y, z), (x1, y, z), r, n)


def _works(v):
    q = works(v)
    p, k, l, yo, zp, a = (q[i] for i in ("p", "k", "l", "yo", "zp", "up"))
    r = p.pipe
    parts, many = [], []
    parts.append(D.tube("DISCHARGE PIPE", "funnel", D.bend([(a, yo, -.05), (a, yo, zp), (-l, yo, zp)], 1.9 * r + .1 * k, 7), r, 30))      # up out of the pump room and straight aft
    for i, x0, x1, y, b in q["all"]:
        make, _long, _high, needed = ITEMS[i]
        if K.light() and not needed:
            continue
        got, more = make(x0, x1, y, b, k)
        parts += got
        many += more
    if K.light():
        return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))
    e = a - 2.4 * r - .2 * k
    parts += [D.cyl("PIPE FLANGE", "funnel", (a, yo, 0), (a, yo, .06), r * 1.45, 28), D.cyl("PIPE FLANGE", "funnel", (a, yo, .50), (a, yo, .60), r * 1.28, 28)]
    parts += [D.ring("PIPE FLANGE", "funnel", x, yo, zp, r * 1.28, .05, "body", 28) for x in np.linspace(e, -l + .1, max(2, round((e + l) / 4.5) + 1))]
    parts += [m for x in np.linspace(e - .7, -l + .8, max(1, round((e + l) / 4.2))) for m in G.stand(x, yo, zp, r, k)]
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _works_rooms(v):
    q = works(v)
    l, yo, zp, r = q["l"], q["yo"], q["zp"], q["p"].pipe * 1.42 + .02
    w = .30 * q["k"] + .14
    out = [(x0 - .10, x1 + .10, y - b - .10, y + b + .10, 0, ITEMS[i][2] * (q["k"] if i == "silencer" and q["k"] > 1 else 1)) for i, x0, x1, y, b in q["all"]]
    return (*out, (-l, q["up"] + r, yo - r, yo + r, zp - r - .4, zp + r), (-l + .3, q["up"] + r, yo - w, yo + w, 0, zp))


def is_below(v) -> bool:
    return v.kind == "below" or v.kind == "usual" and v.length >= TOWER and v.bed >= 7.0


MODULE = Deck("cutter_deck", "Pump and engine, the pipe to her stern", lambda v: _works(v) if is_below(v) else _housing(v), normal=2.4, fine=1.3, ships=(14, 75), least=2.6, centred=True, weight=0, floor=lambda v: None, asks=("length", "beam", "tall", "cuts", "wide", "bed"),
              rooms=lambda v: _works_rooms(v) if is_below(v) else _housing_rooms(v), needs=(("cuts", "This pump and its pipe belong to a dredger with a cutter"),),
              size=lambda v: (v.bed, v.wide, 3.4 * plan_of(v).k) if is_below(v) else (v.bed, 2 * housing(v)["w"], housing(v)["h"] + 1.75),
              mass=lambda v: 62 * plan_of(v).k ** 3 if is_below(v) else .46 * v.bed * 2 * housing(v)["w"] * housing(v)["h"], high=lambda v: -.8 if is_below(v) else .9, far="upper",
              fields=(Field("kind", "Pump and engine", (Option("usual", "As is usual for her length"), Option("housed", "In a low housing"), Option("below", "Under the deck: its air boxes, silencer and hatch on it")), True, "Deck"),))
