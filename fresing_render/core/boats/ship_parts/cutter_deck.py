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
        line = [(a, y, .02), (a, y, z), (-v.bed / 2, y, z)]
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
    """The way out for pump and engine: a coaming, two white leaves on hinges that fold open to both ends, ribs on them, eyes to lift them off by, clamps, a black seal under them."""
    out = [PL.slab("HATCH COAMING", "funnel", x0, x1, y - b, y + b, 0, .22, .02), PL.slab("HATCH SEAL", "rubber", x0 - .01, x1 + .01, y - b - .01, y + b + .01, .215, .245, 0)]
    m = (x0 + x1) / 2
    for a, e, h in ((x0 - .05, m - .008, x0 - .05), (m + .008, x1 + .05, x1 + .05)):
        out += [PL.slab("HATCH LID", "upper", a, e, y - b - .05, y + b + .05, .24, .31, .015)] + [PL.slab("HATCH RIB", "upper", a + .10, e - .10, y + g * b - .04, y + g * b + .04, .31, .37, .01) for g in (-.62, 0, .62)]
        if K.light():
            continue
        out += [D.cyl("HATCH HINGE", "steel", (h, y + g * .6 * b - .11, .275), (h, y + g * .6 * b + .11, .275), .032, 10) for g in (-1, 1)] + [PL.slab("HATCH HINGE", "funnel", *sorted((h, h + (.05 if h > m else -.05))), y + g * .6 * b - .08, y + g * .6 * b + .08, .02, .25, .005) for g in (-1, 1)]
        out += [m_ for g in (-1, 1) for x in (a + .22, e - .22) for m_ in (PL.slab("LIFTING EYE", "dark", x - .07, x + .07, y + g * .31 * b - .05, y + g * .31 * b + .05, .31, .314, 0), D.tube("LIFTING EYE", "steel", [(x - .045, y + g * .31 * b, .312), (x - .03, y + g * .31 * b, .35), (x + .03, y + g * .31 * b, .35), (x + .045, y + g * .31 * b, .312)], .009, 5))]
        out += [m_ for g in (-1, 1) for x in (a + .30, e - .30) for m_ in (D.cyl("HATCH CLAMP", "steel", (x, y + g * (b + .075), .10), (x, y + g * (b + .075), .37), .013, 8), PL.slab("HATCH CLAMP", "steel", x - .035, x + .035, *sorted((y + g * (b + .0), y + g * (b + .10))), .31, .335, .004), PL.slab("HATCH CLAMP", "funnel", x - .03, x + .03, *sorted((y + g * b, y + g * (b + .095))), .09, .12, 0))]
    return out, []


def _stores(x0, x1, y, b, k) -> tuple:
    """What lies ready on deck: a locker for pins and shackles, spare teeth in a rack of timber, a hose on a reel, a coil of rope."""
    b = min(b, .50)
    out = [PL.slab("DECK LOCKER", "steel_blue", x0, x0 + 1.15, y - b * .66, y + b * .66, .08, .72, .02), PL.slab("LOCKER LID", "steel_blue", x0 - .02, x0 + 1.17, y - b * .70, y + b * .70, .72, .77, .015), PL.slab("LOCKER FOOT", "dark", x0 + .05, x0 + 1.10, y - b * .55, y + b * .55, 0, .09, 0)]
    out += [PL.slab("LOCKER CLASP", "steel", x0 + e - .03, x0 + e + .03, y - b * .70 - .012, y - b * .66, .58, .76, 0) for e in (.30, .85)]
    x = x0 + 1.50
    out += [PL.slab("TOOTH RACK", "timber", x, x + .62, y + g * b * .5 - .05, y + g * b * .5 + .05, 0, .12, .005) for g in (-1, 1)] + [PL.slab("TOOTH RACK", "timber", x + .02, x + .60, y + g * b * .72 - .02, y + g * b * .72 + .02, .10, .24, .005) for g in (-1, 1)]
    for i in range(4):
        out += [D.beam("SPARE TOOTH", "worn", (x + .09 + .145 * i, y - b * .55, .175), (x + .09 + .145 * i, y + b * .05, .175), .10, .10, (1.0, 0, 0)), D.beam("SPARE TOOTH", "steel", (x + .09 + .145 * i, y + b * .05, .175), (x + .09 + .145 * i, y + b * .55, .175), .10, .10, (1.0, 0, 0), "body", .06, .025)]
    x = x1 - .42
    out += [D.tube("ROPE COIL", "rope_new", [(x + r * math.cos(t), y + r * math.sin(t), .035 + .05 * j) for t in np.arange(20) * math.pi / 10], .028, 6, closed=True) for j, r in ((0, .34), (0, .285), (0, .23), (1, .325), (1, .27), (2, .30))]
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


ITEMS = {"air": (_air, 2.5, 2.35, 1), "silencer": (_silencer, 3.5, 3.6, 1), "hatch": (_hatchway, 2.4, .42, 1), "generator": (_generator, 2.4, 2.75, 0), "cooler": (_cooler, 1.6, 1.12, 0), "tank": (_tank, 1.2, 1.98, 0), "cabinets": (_cabinets, 1.5, 1.8, 0), "stores": (_stores, 3.0, .85, 0)}      # what makes it, how long, how high


def works(v) -> dict:
    """The pipe along her, and what stands beside it in one or two rows with a way between them, from the house aft: ((what, x0, x1, y, half its breadth), …)"""
    p = plan_of(v)
    l, k, r = v.bed / 2, p.k, p.pipe
    w, yo = v.wide / 2, p.pipe_at[0]
    yi = yo + r * 1.3 + .50                                              # so far from the pipe one can walk past it
    b1, b0 = min(.70, (w - yi) / 2), .85
    b0 = .95 if (w - 2 * b1 - .02) - (yi + 1.9) > .75 else b0          # (a hatch 1.9 m broad where she has the breadth for it)
    y1 = w - b1 - .02
    two = (y1 - b1) - (yi + 2 * b0) > .75
    rows = [(y1, b1, ("air", "generator", "cooler", "tank", "cabinets", "stores")), (yi + b0, b0, ("hatch", "silencer", "stores", "cooler", "air"))] if two else [(y1, b1, ("air", "hatch", "silencer", "generator", "stores", "cooler", "tank"))]
    out = []
    for y, b, row in rows:
        x = l - .75
        for i in row:
            L = ITEMS[i][1]
            if b > .42 and x - L > -l + .45:
                out.append((i, x - L, x, y, b))
                x -= L + .80
    return {"p": p, "k": k, "l": l, "yo": yo, "zp": p.pipe_at[1], "up": l - .35 - 1.3 * r, "all": out}


def _valve(x, y, z, r, k) -> list:
    """In the pipe behind the pump: a piece of ribbed rubber that takes up her shaking, held by four rods, and a gate that shuts it. ``x`` = where it begins; aft."""
    if K.light():
        return []
    n = 14 if PL.plain() else 30
    ring = lambda a, b, q, m="funnel", name="PIPE FLANGE": across_x(name, m, a, b, y, z, q, n)       # noqa: E731
    L = .42
    prof = [(r + (.075 if i % 2 else .02), x - .05 - (L - .10) * i / 8) for i in range(9)][::-1]
    out = [F.outward(F.revolve("PIPE BELLOWS", "rubber", [(0, prof[0][1]), *prof, (0, prof[-1][1])], n, "x", 60)).moved(t=(0, y, z)), ring(x - .05, x, r * 1.36), ring(x - L, x - L + .05, r * 1.36)]
    out += [D.cyl("TIE ROD", "steel", (x + .05, y + r * 1.24 * math.cos(t), z + r * 1.24 * math.sin(t)), (x - L - .05, y + r * 1.24 * math.cos(t), z + r * 1.24 * math.sin(t)), .016, 8) for t in np.radians((45, 135, 225, 315))]
    a = x - L - .30
    w = .16 + .10 * k
    out += [ring(a, a + .05, r * 1.36), ring(a - w - .05, a - w, r * 1.36), across_x("GATE VALVE", "steel_blue", a - w, a, y, z, r * 1.22, n)]
    c, t = a - w / 2, z + r
    out += [PL.slab("GATE VALVE", "steel_blue", c - w * .36, c + w * .36, y - r * 1.05, y + r * 1.05, z, t + r * .95, .03), PL.slab("VALVE BONNET", "steel_blue", c - w * .5, c + w * .5, y - r * 1.18, y + r * 1.18, t + r * .95, t + r * .95 + .06, .01)]
    out += [PL.slab("VALVE YOKE", "steel_blue", c - .03, c + .03, y + s * .11 - .018, y + s * .11 + .018, t + r * .95 + .05, t + r * .95 + .42, 0) for s in (-1, 1)] + [PL.slab("VALVE YOKE", "steel_blue", c - .04, c + .04, y - .13, y + .13, t + r * .95 + .40, t + r * .95 + .45, 0)]
    h = t + r * .95 + .50
    g = .24
    out += [D.cyl("VALVE SPINDLE", "steel", (c, y, t + r * .95 + .05), (c, y, h + .34), .018, 10), D.tube("VALVE WHEEL", "red", [(c + g * math.cos(q), y + g * math.sin(q), h) for q in np.arange(20) * math.pi / 10], .016, 6, closed=True)]
    out += [D.tube("VALVE WHEEL", "red", [(c - g * math.cos(q), y - g * math.sin(q), h), (c + g * math.cos(q), y + g * math.sin(q), h)], .011, 5) for q in (0, math.pi / 3, 2 * math.pi / 3)] + [D.cyl("VALVE WHEEL", "red", (c, y, h - .03), (c, y, h + .03), .04, 12)]
    return out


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
    stand_at = np.linspace(e - .7, -l + .8, max(1, round((e + l) / 4.2)))
    if len(stand_at) > 1 and stand_at[0] - stand_at[1] > 2.4 + 2 * r:
        parts += _valve(stand_at[0] - .45, yo, zp, r, k)
    parts += [m for x in np.linspace(e - .7, -l + .8, max(1, round((e + l) / 4.2))) for m in G.stand(x, yo, zp, r, k)]
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _works_rooms(v):
    q = works(v)
    l, yo, zp, r = q["l"], q["yo"], q["zp"], q["p"].pipe * 1.42 + .02
    w = .30 * q["k"] + .14
    out = [(x0 - .10, x1 + .10, y - b - .10, y + b + .10, 0, ITEMS[i][2] * (q["k"] if i == "silencer" and q["k"] > 1 else 1)) for i, x0, x1, y, b in q["all"]]
    return (*out, (-l, q["up"] + r, yo - r, yo + r, zp - r - .4, zp + r + (.95 * q["p"].pipe + .75)), (-l + .3, q["up"] + r, yo - w, yo + w, 0, zp))


def is_below(v) -> bool:
    return v.kind == "below" or v.kind == "usual" and v.length >= TOWER and v.bed >= 7.0


MODULE = Deck("cutter_deck", "Pump and engine, the pipe to her stern", lambda v: _works(v) if is_below(v) else _housing(v), normal=2.4, fine=1.3, ships=(14, 75), least=2.6, centred=True, weight=0, floor=lambda v: None, asks=("length", "beam", "tall", "cuts", "wide", "bed"),
              rooms=lambda v: _works_rooms(v) if is_below(v) else _housing_rooms(v), needs=(("cuts", "This pump and its pipe belong to a dredger with a cutter"),),
              size=lambda v: (v.bed, v.wide, 3.4 * plan_of(v).k) if is_below(v) else (v.bed, 2 * housing(v)["w"], housing(v)["h"] + 1.75),
              mass=lambda v: 62 * plan_of(v).k ** 3 if is_below(v) else .46 * v.bed * 2 * housing(v)["w"] * housing(v)["h"], high=lambda v: -.8 if is_below(v) else .9, far="upper",
              fields=(Field("kind", "Pump and engine", (Option("usual", "As is usual for her length"), Option("housed", "In a low housing"), Option("below", "Under the deck: its air boxes, silencer and hatch on it")), True, "Deck"),))
