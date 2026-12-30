"""Between the control house and the spuds of a dredger with a cutter (task 0890e3): what drives her. On a small one a low housing with the engine and the pump in it, on a large one pump, gear and
engines in the open. The pipe that carries off the sand runs over it and on to her stern."""
import math

import manifold3d as m3
import numpy as np

from ...vehicles.kit import part
from .. import dredge_gear as D, fit as F, plain as PL, ship_kit as K, steel_house as S
from ..cabin import ccw
from ..hull import arrays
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
    return {"p": p, "k": p.k, "x0": -l + .10, "x1": l - .05, "w": min(v.wide / 2, .29 * v.beam, 2.4), "h": 2.32 + .5 * p.k - p.pipe - .16, "py": p.pipe_at[0], "pz": p.pipe_at[1]}


def _housing(v):
    q = housing(v)
    p, k, x0, x1, w, h = (q[a] for a in ("p", "k", "x0", "x1", "w", "h"))
    parts, many = [], []
    W = S.Walls([(x0, -w), (x1, -w), (x1, w), (x0, w)], 0, h, r=.06, mat="upper")
    L = x1 - x0
    if not K.light():
        for i in range(4):
            _o, _u, nn, long = W.edge(i)
            if abs(nn[1]) > .9:                                         # doors and louvres by turns
                n = max(2, int((long - .8) / 1.7))
                for j in range(n):
                    s = long * (j + .5) / n
                    if (j + (nn[1] > 0)) % 2:
                        W.louvre(i, s, .55, min(1.15, .62 * long / n), h - 1.0)
                    else:
                        W.door(i, s, .04)
            elif nn[0] < 0:
                W.louvre(i, long * .5, .5, long * .55, h - 1.05)
    parts += W.parts()
    many += W.many
    # a band under the roof with her name; the roof a little broader, with lids over what can be lifted out
    parts += [S.extruded("HOUSING BAND", "band", [(x0 - .01, -w - .01), (x1 + .01, -w - .01), (x1 + .01, w + .01), (x0 - .01, w + .01)], h - .34, h - .08), PL.slab("HOUSING ROOF", "deck", x0 - .06, x1, -w - .06, w + .06, h - .05, h + .015, .01)]
    r, y, z = p.pipe, q["py"], q["pz"]
    a = x1 - 1.6 * k                                                    # the pipe comes up out of the roof there
    if y > -w + r + .1:
        line = [(a, y, h - .3), (a, y, z), (-v.bed / 2, y, z)]
        foot = h
    else:                                                              # beside the housing, along her starboard side
        line = [(a, -w + .2, .55 * h), (a, y, .55 * h), (a, y, z), (-v.bed / 2, y, z)]
        foot = 0
    parts.append(D.tube("DISCHARGE PIPE", "funnel", D.bend(line, .7 * k + r, 5), r, 30))
    if K.light():
        return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))
    parts += [D.ring("PIPE FLANGE", "funnel", x, y, z, r * 1.28, .05, "body", 28) for x in np.arange(a - 1.3 * k - r - .2, x0 + .4, -3.2)]
    xs = np.arange(a - 1.8 * k - r, x0 + .3, -2.1)
    if foot:
        parts += _saddles(xs, y, z, r, foot)
    else:
        for x in xs[::1]:
            parts += [D.tube("PIPE POST", C, [(x, y, 0), (x, y, z - r)], .07, 12), PL.slab("PIPE SADDLE", C, x - .08, x + .08, y - r * .9, y + r * .9, z - r - .10, z - r * .80, .01), PL.slab("PIPE POST FOOT", C, x - .18, x + .18, y - .18, y + .18, 0, .03, 0)]
    # on the roof, on the other side of the pipe: exhausts, vents, a cooler with its fans, white boxes
    hi = w - .10
    lo = max(y + r + .16, -w + .3) if foot else -w + .3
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
    parts += F.ladder((x0 - .10, .55 * w, .05), (x0 - .10, .55 * w, h + .1), .38, "workgear") if x0 - .10 > -v.bed / 2 - .02 else []
    if not PL.plain():
        parts += S.pipes([(x1 - .1, w + .06, h - .5), (x0 + .4, w + .06, h - .5), (x0 + .4, w + .06, .1)], .028, 3, .075, "steel", (0, 0, 1))
        parts += [PL.slab("PIPE CLIP", "steel", x - .02, x + .02, w, w + .10, h - .54, h - .32, 0) for x in np.arange(x0 + .5, x1 - .1, 1.1)]
        parts += S.cabinet((x0, -.5 * w, .5), (.45, .18, .6), 180, "red") + F.lifebuoy((x1 - .5, -w, 1.3), (0, -1, 0))
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _housing_rooms(v):
    q = housing(v)
    p, w, h, r = q["p"], q["w"], q["h"], q["p"].pipe
    y, z = q["py"], q["pz"]
    out = [(q["x0"] - .10, q["x1"], -w - .15, w + .15, 0, h), (q["x0"], q["x1"], -w, w, h, h + 1.75), (-v.bed / 2, q["x1"] - .5, y - r * 1.4, y + r * 1.4, z - r * 1.4, z + r * 1.4)]
    if y <= -w + r + .1:
        out.append((-v.bed / 2 + .3, q["x1"] - 1.6 * p.k + r * 1.5, y - r * 1.4, -w + .2, 0, z + r * 1.4))
    return tuple(out)


# ------------------------------------------------------------------------------------------------- in the open
def works(v) -> dict:
    """Where pump, gear and engines stand: along her middle from the house aft, by what room there is."""
    p = plan_of(v)
    l, k = v.bed / 2, p.k
    w = v.wide / 2
    e = 1.02 * k
    x = l - .5
    pump = x - 1.35 * k                                                 # the pump's middle
    gear = pump - 1.55 * k
    eng1 = gear - 1.05 * k                                              # the engine begins
    end1 = max(eng1 - 4.3 * k, -l + .6)
    return {"p": p, "k": k, "l": l, "w": w, "e": e, "pump": pump, "gear": gear, "a": eng1, "b": end1, "y": .10 * w, "py": -w + p.pipe + .30, "zp": p.pipe_at[1], "yo": p.pipe_at[0]}


def _engine(x1, x0, y, k, z0=.0) -> list:
    """A diesel engine on its bed, its shaft end at x1: crank case, two banks of cylinders, covers, exhaust gathered on top, turbo chargers and a cooler with a fan behind."""
    L = x1 - x0
    w, c = .62 * k, z0 + 1.02 * k
    side = [(-w, z0 + .34 * k), (w, z0 + .34 * k), (w, c), (.80 * w, c + .30 * k), (-.80 * w, c + .30 * k), (-w, c)]
    cool = x0 + max(.16 * L, .57 * k)
    out = [PL.slab("ENGINE BED", C, x0, x1, y + s * .46 * k - .10 * k, y + s * .46 * k + .10 * k, z0, z0 + .30 * k, .01) for s in (-1, 1)]
    V, T = arrays(m3.CrossSection([ccw(side)]).extrude(x1 - .12 * k - cool - .25 * k).transform(E([[0, 0, 1.0, cool + .25 * k], [1.0, 0, 0, y], [0, 1.0, 0, 0]])))
    out.append(part("ENGINE", "orange", V, T, 25))
    out += [PL.slab("ENGINE COOLER", "gear", cool - .55 * k, cool, y - .85 * k, y + .85 * k, z0 + .26 * k, z0 + 2.05 * k, .03)]
    if K.light():
        return out
    n = 6 if not PL.plain() else 3
    a, b = cool + .50 * k, x1 - .45 * k
    step = (b - a) / n
    for i in range(n):
        x = a + (i + .5) * step
        for s in (-1, 1):
            q = PL.rbox("CYLINDER HEAD", "gear", (.80 * step, .40 * k, .34 * k), (0, 0, 0), .04 * k, 1)
            out.append(q.moved(D.about((1, 0, 0), -s * 35), (x, y + s * .46 * k, c + .42 * k)))
            out.append(PL.slab("CRANK DOOR", "gear", x - .32 * step, x + .32 * step, *sorted((y + s * w, y + s * (w + .03))), z0 + .48 * k, z0 + .84 * k, .01))
    out += [D.cyl("EXHAUST MANIFOLD", "steel", (a - .1 * k, y + s * .14 * k, c + .66 * k), (b, y + s * .14 * k, c + .66 * k), .11 * k, 14) for s in (-1, 1)]
    out += [D.cyl("TURBO", "steel", (a - .20 * k, y + s * .34 * k, c + .60 * k), (a + .16 * k, y + s * .34 * k, c + .60 * k), .24 * k, 22) for s in (-1, 1)]
    out += [D.cyl("AIR FILTER", "black", (a - .02 * k, y + s * .62 * k, c + .98 * k), (a + .52 * k, y + s * .62 * k, c + .98 * k), .19 * k, 20) for s in (-1, 1)]
    out += [D.tube("AIR PIPE", "gear", [(a - .02 * k, y + s * .34 * k, c + .60 * k), (a - .16 * k, y + s * .50 * k, c + .85 * k), (a - .02 * k, y + s * .62 * k, c + .98 * k)], .09 * k, 10, spline=4) for s in (-1, 1)]
    out += [across_x("COOLER FAN", "dark", cool - .56 * k, cool - .545 * k, y, z0 + 1.15 * k, .72 * k), D.tube("COOLER GUARD", "steel", [(cool - .57 * k, y + .74 * k * math.cos(t), z0 + 1.15 * k + .74 * k * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 29)[:-1]], .025, 5, closed=True)]
    out += [PL.slab("COOLER GUARD", "steel", cool - .585 * k, cool - .56 * k, y - .74 * k, y + .74 * k, z0 + 1.15 * k + g * k - .01, z0 + 1.15 * k + g * k + .01, 0) for g in np.linspace(-.42, .42, 3 if PL.plain() else 7)]
    out += [across_x("FLYWHEEL", "dark", x1 - .30 * k, x1 - .10 * k, y, z0 + .78 * k, .56 * k)]
    if not PL.plain():
        out += [D.tube("ENGINE PIPE", "steel", [(b, y + s * (w + .06), z0 + (.40 + .05 * j) * k), (cool + .1 * k, y + s * (w + .06), z0 + (.40 + .05 * j) * k)], .018, 5) for s in (-1, 1) for j in range(2)]
        out += [D.cyl("OIL FILTER", "white", (a + (.7 + .24 * j) * k, y - w - .12 * k, z0 + .52 * k), (a + (.7 + .24 * j) * k, y - w - .12 * k, z0 + .90 * k), .09 * k, 14) for j in range(3)]
    return out


def across_x(name, mat, x0, x1, y, z, r, n=30):
    return D.cyl(name, mat, (x0, y, z), (x1, y, z), r, n)


def _works(v):
    q = works(v)
    p, k, l, w, y, py = (q[a] for a in ("p", "k", "l", "w", "y", "py"))
    r = p.pipe
    parts, many = [], []
    # the pump: a round house on its feet, the pipe comes up out of the hull before it and leaves it upwards to the side
    x, z = q["pump"], 1.10 * k
    R = 1.02 * k
    yp = y - .15 * k
    parts += [across_x("DREDGE PUMP", "funnel", x - .36 * k, x + .36 * k, yp, z, R, 40), across_x("DREDGE PUMP", "funnel", x + .36 * k, x + .50 * k, yp, z, .74 * k, 34)]
    parts += [D.tube("SUCTION PIPE", "funnel", D.bend([(x + 1.05 * k, yp, -.05), (x + 1.05 * k, yp, z), (x + .45 * k, yp, z)], .55 * k, 4), r, 26)]
    parts += _engine(q["a"], q["b"], y - .15 * k, k)
    parts += [PL.rbox("GEAR CASE", "gear", (1.1 * k, 1.35 * k, 1.35 * k), (q["gear"], yp, .82 * k), .08 * k, 2), PL.slab("GEAR BED", C, q["gear"] - .62 * k, x + .5 * k, yp - .78 * k, yp + .78 * k, 0, .16 * k, .02), across_x("PUMP SHAFT", "steel", q["a"] - .2 * k, x, yp, .82 * k, .14 * k, 18)]
    # the pipe: from the pump's top out to starboard, up, along her side, in again to where it leaves her
    zp, yo = q["zp"], q["yo"]
    top = z + R - r
    line = [(x, yp, top), (x, py + .9 * k + r, top), (x - .25 * k, py, top + .35 * k), (x - 1.0 * k - r, py, zp), (-l + 2.0 * k + abs(yo - py), py, zp), (-l + .75 * k, yo, zp), (-l, yo, zp)]
    path = D.bend(line, .75 * k + .5 * r, 5)
    parts.append(D.tube("DISCHARGE PIPE", "funnel", path, r, 30))
    if K.light():
        return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))
    parts += [across_x("PUMP BOLT", "steel", x + .36 * k, x + .42 * k, yp + .90 * R * math.cos(t), z + .90 * R * math.sin(t), .045 * k, 6) for t in np.arange(0 if PL.plain() else 18) * math.pi / 9]
    parts += [PL.slab("PUMP FOOT", C, x - .30 * k, x + .30 * k, yp + s * .72 * k - .12 * k, yp + s * .72 * k + .12 * k, .14 * k, .75 * k, .02) for s in (-1, 1)]
    a, b = x - 1.3 * k - r, -l + 2.2 * k + abs(yo - py)
    parts += [D.ring("PIPE FLANGE", "funnel", xx, py, zp, r * 1.28, .05, "body", 28) for xx in np.linspace(a - .1, b + .1, max(2, round((a - b) / 3.4) + 1))]
    for xx in np.linspace(a - .7, b + .5, max(2, round((a - b) / 3.2) + 1)):
        parts += [PL.slab("PIPE POST", C, xx - .07, xx + .07, py + s * (r + .02) - .07, py + s * (r + .02) + .07, 0, zp - .2 * r, .01) for s in (-1, 1)] + [PL.slab("PIPE SADDLE", C, xx - .07, xx + .07, py - r - .09, py + r + .09, zp - r - .16, zp - r - .01, .01)]
        parts += [PL.slab("PIPE POST FOOT", C, xx - .18, xx + .18, py + s * (r + .02) - .16, py + s * (r + .02) + .16, 0, .03, 0) for s in (-1, 1)]
    # the exhaust: from the engine up into silencers that lie on a frame over it, bent up at their ends
    h = 2.55 * k
    yy = y - .15 * k
    fx = q["b"] + .16 * (q["a"] - q["b"])
    x0, x1 = fx + .55 * k, q["a"] - .4 * k
    parts += [PL.slab("EXHAUST FRAME", C, xx - .05, xx + .05, yy + s * .98 * k - .05, yy + s * .98 * k + .05, 0, h, 0) for xx in (x0, x1) for s in (-1, 1)] + [PL.slab("EXHAUST FRAME", C, xx - .05, xx + .05, yy - 1.03 * k, yy + 1.03 * k, h - .06, h + .06, 0) for xx in (x0, x1)]
    for s in (-1, 1):
        ys = yy + s * .48 * k
        parts += [across_x("SILENCER", "alu", x0 - .2 * k, x1 + .1 * k, ys, h + .36 * k, .29 * k, 24), D.tube("EXHAUST PIPE", "gear", D.bend([(x1 - .4 * k, yy + s * .14 * k, 1.70 * k), (x1 - .4 * k, yy + s * .20 * k, h - .25 * k), (x1 - .4 * k, ys, h + .10 * k)], .2 * k, 3), .11 * k, 12)]
        parts += [D.tube("EXHAUST PIPE", "gear", D.bend([(x0 - .15 * k, ys, h + .36 * k), (x0 - .62 * k, ys, h + .36 * k), (x0 - .62 * k, ys, h + 1.35 * k), (x0 - 1.05 * k, ys, h + 1.55 * k)], .28 * k, 4), .12 * k, 14)]
    # to port: white cabinets in a row, a small set for her own power in its box, a day tank on legs
    yw = w - .42
    n = max(2, int((2 * l - 2.4) / 1.3))
    xs = l - 1.2 - 1.12 * np.arange(min(n, 5))
    side = yw - .32 > yy + 1.1 * k + .5
    if side:
        for i, xx in enumerate(xs):
            parts += [PL.slab("SWITCH CABINET", "white", xx - .5, xx + .5, yw - .30, yw + .30, .08, 1.95 if i % 3 else 1.60, .02), PL.slab("CABINET FOOT", "dark", xx - .46, xx + .46, yw - .26, yw + .26, 0, .09, 0)]
            parts += [PL.slab("CABINET DOOR", "white", xx - .46, xx + .46, yw - .325, yw - .30, .14, 1.50, .008), PL.slab("CABINET HANDLE", "black", xx + .32, xx + .36, yw - .35, yw - .32, .8, 1.0, 0)]
        xg = xs[-1] - 2.0
        if xg - 1.2 > -l + .4:
            parts += [PL.slab("GENERATOR SET", "funnel", xg - 1.15, xg + 1.15, yw - .45, yw + .32, .10, 1.72, .04), PL.slab("GENERATOR BED", C, xg - 1.2, xg + 1.2, yw - .48, yw + .34, 0, .11, 0)] + F.louvre((xg - .5, yw - .45, .45), .8, .9, -90, 6, "funnel") + F.louvre((xg + .55, yw - .45, .45), .8, .9, -90, 6, "funnel") + _exhaust(xg - .8, yw - .05, 1.72, .75, .05)
    parts += [D.cyl("DAY TANK", "casing", (-l + .95 * k, yo + 1.6 * k, .55), (-l + .95 * k, yo + 1.6 * k, 1.75), .42 * k, 28)] if v.bed > 9 else []
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _works_rooms(v):
    q = works(v)
    k, l, w, r = q["k"], q["l"], q["w"], q["p"].pipe
    lo, hi = sorted((q["py"], q["yo"]))
    return ((q["b"] - .1, l + .05, -w + .02, w - .02, 0, 2.55 * k + 1.9 * k), (-l, q["b"], -w, w, 0, 1.9), (-l, q["b"] + .3, lo - r * 1.4, hi + r * 1.4, 0, q["zp"] + r * 1.4), (-l + .1, l, w - .95, w, 0, 2.6))


def is_open(v) -> bool:
    return v.kind == "open" or v.kind == "usual" and v.length >= TOWER and v.bed >= 7.0


MODULE = Deck("cutter_deck", "Pump and engine, the pipe to her stern", lambda v: _works(v) if is_open(v) else _housing(v), normal=2.4, fine=1.3, ships=(14, 75), least=2.6, centred=True, weight=0, floor=lambda v: None, asks=("length", "beam", "tall", "cuts", "wide", "bed"),
              rooms=lambda v: _works_rooms(v) if is_open(v) else _housing_rooms(v), needs=(("cuts", "This pump and its pipe belong to a dredger with a cutter"),),
              size=lambda v: (v.bed, v.wide, 4.6 * plan_of(v).k) if is_open(v) else (v.bed, 2 * housing(v)["w"], housing(v)["h"] + 1.75),
              mass=lambda v: 62 * plan_of(v).k ** 3 if is_open(v) else .46 * v.bed * 2 * housing(v)["w"] * housing(v)["h"], high=lambda v: .9, far="casing",
              fields=(Field("kind", "Pump and engine", (Option("usual", "As is usual for her length"), Option("housed", "In a low housing"), Option("open", "In the open")), True, "Deck"),))
