"""The bow of a ship that carries sand (task 0890e2): the pipe her sand is pumped ashore through runs over the raised deck, through a small house, over the anchor winches and out over the stem; there a
floating line is coupled to it, or a nozzle throws the sand in a high arc. x = 0 is her stem at deck height, all of it stands behind that."""
import math
from types import SimpleNamespace

import manifold3d as m3
import numpy as np

from .. import dredge_gear as D, fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part
from ..cabin import ccw
from ..hull import arrays
from ..model import Model
from ..ship_frame import Field, Number, Option, Thing
from . import heavy_gear as HG

E = np.array
G = "Bow and stern"
FLOOR = 2.7


def plan(v) -> dict:
    k = float(np.clip((v.length / 192) ** .62, .54, 1.08))
    bed = v.bed
    long, wide = 6.4 * k + .6, min(.40 * v.beam, 10.5)                  # the small house
    x_w = -10.6 * k                                                     # the anchor winches
    back = min(-15.6 * k - .6, -.60 * bed)                              # the house's front
    back = max(back, -bed + long + 3.0 * k + 1.2)
    return {"k": k, "long": long, "wide": wide, "xw": x_w, "front": back, "back": back - long, "h": 2.35 + 1.15 * k, "r": .46 * k, "end": -bed + 1.2 + .9 * k, "bed": bed}


def _make(v):
    q = plan(v)
    parts, many, lamps = [], [], []
    _pipe(v, q, parts, many)
    _coupling(v, q, parts, many, lamps)
    _winches(v, q, parts, many)
    lamps.append(S.rooms_lit(parts, (q["back"] + 1, 0, 2)))
    _house(v, q, parts, many, lamps)
    return PL.trimmed(Model(S._joined(parts), (), lamps, {}, (), (), K.gather([a for a in many if len(a[2])])))


def _pipe(v, q, parts, many):
    k, h, r, x0 = q["k"], q["h"], q["r"], q["end"]
    n = 10 if K.light() else 26
    x1 = 2.6 * k
    parts.append(D.tube("BOW PIPE", "workpipe", D.bend([(x0, 0, 0), (x0, 0, h), (x1, 0, h)], 1.0 * k, 6), r, n))
    if K.light():
        return
    house = (q["back"] - .4, q["front"] + .4)
    for x in np.arange(x0 + 3 * k, x1 - 1.2 * k, 7.4 * k):
        if house[0] < x < house[1]:
            continue
        parts += [D.cyl("PIPE FLANGE", "workpipe", (x + g - .04, 0, h), (x + g + .04, 0, h), r * 1.28, n) for g in (-.05, .05)]
    for x in (x0 + 2.4 * k, house[0] - 1.0 * k, house[1] + 1.4 * k, q["xw"] + 6.4 * k):
        if x0 + 1.6 * k < x and not house[0] < x < house[1] and not (x < q["xw"] + 5.8 * k and x > q["xw"] - 3.0 * k):
            parts += [D.beam("PIPE STAND", "crane", (x, s * .95 * k, 0), (x, s * .42 * k, h - .3 * r), .22 * k, .26 * k) for s in (-1, 1)] + [PL.slab("PIPE STAND", "crane", x - .11 * k, x + .11 * k, -.66 * k, .66 * k, h - 1.35 * r, h - .92 * r, .01), D.cyl("PIPE STRAP", "crane", (x - .1 * k, 0, h), (x + .1 * k, 0, h), r * 1.10, n)]
    xv = x1 - 8.4 * k
    if xv > q["front"] + 1.5 * k or xv > house[1] + 1.0 * k:            # the gate that shuts the pipe, its two rams; beside it water under pressure, to wash the pipe out
        parts += [PL.rbox("BOW GATE", "crane", (.42 * k, 2.1 * r, 2.1 * r), (xv, 0, h), .05, 1), PL.slab("BOW GATE", "crane", xv - .2 * k, xv + .2 * k, -.55 * r, .55 * r, h + r, h + 3.2 * r, .03), PL.slab("BOW GATE", "crane", xv - .28 * k, xv + .28 * k, -1.2 * r, 1.2 * r, h + 3.1 * r, h + 3.4 * r, .02)]
        parts += [D.cyl("BOW GATE RAM", "chrome", (xv, s * .85 * r, h + .9 * r), (xv, s * .85 * r, h + 3.2 * r), .10 * k, 12) for s in (-1, 1)]
    yw = -1.35 * k
    parts += [D.tube("WASH PIPE", "workpipe", D.bend([(house[1] - .4, yw, h - .9 * k), (x1 - 5.6 * k, yw, h - .9 * k), (x1 - 4.9 * k, -.75 * r, h - .2 * k)], .5 * k, 4), .17 * k, 14), PL.rbox("WASH VALVE", "crane", (.34 * k, .5 * k, .5 * k), (x1 - 7.4 * k, yw, h - .9 * k), .04, 1), D.cyl("WASH WHEEL", "red", (x1 - 7.4 * k, yw, h - .52 * k), (x1 - 7.4 * k, yw, h - .48 * k), .24 * k, 18), D.cyl("WASH WHEEL", "steel", (x1 - 7.4 * k, yw, h - .7 * k), (x1 - 7.4 * k, yw, h - .46 * k), .04 * k, 8)]
    parts += [D.tube("DECK PIPE", m, F.deck_run([(q["front"] + .2, y, .28), (q["xw"] - 1.6 * k, y, .28)]), .055, 7) for y, m in ((1.25 * k, "red"), (1.45 * k, "gear"), (1.62 * k, "gear"))]


def _coupling(v, q, parts, many, lamps):
    """Over the stem: a platform that stands out, the end of the pipe in a ball that turns, a frame with a winch to lift the floating line."""
    k, h, r = q["k"], q["h"], q["r"]
    x0, x1, w, z = -3.4 * k, 3.6 * k, 2.3 * k, h - 1.35 * k
    n = 10 if K.light() else 30
    P = [(x0, -w), (x1 - 1.0 * k, -w), (x1, -w * .55), (x1, w * .55), (x1 - 1.0 * k, w), (x0, w)]
    slot = m3.CrossSection([ccw(P)]) - m3.CrossSection([[(1.6 * k, -.95 * k), (x1 + 1, -.95 * k), (x1 + 1, .95 * k), (1.6 * k, .95 * k)]])
    V, T = arrays(slot.extrude(.12).translate([0, 0, z - .12]))
    parts.append(part("BOW PLATFORM", "gear", V, T, 30))
    for s in (-1, 1):
        parts += [K.side("BOW PLATFORM BEAM", "crane", [(x0, z - .12), (x1 - .6 * k, z - .12), (x1 - .6 * k, z - .38 * k), (.6 * k, z - .80 * k), (x0, z - .80 * k)], *sorted((s * w * .80 - .06, s * w * .80 + .06)))]
        parts += [D.beam("BOW PLATFORM LEG", "crane", (x, s * w * .80, 0), (x, s * w * .80, z - .3 * k), .24 * k, .24 * k) for x in (x0 + .3, -1.0 * k - .2)]
    if v.end == "nozzle":                                              # it throws the sand: a bend upwards, narrowing
        a = math.radians(32)
        c = E([2.6 * k, 0, h])
        d = E([math.cos(a), 0, math.sin(a)])
        parts += [D.cyl("NOZZLE", "crane", c - [.25 * k, 0, 0], c + E([.15 * k, 0, 0]), r * 1.45, n), D.tube("NOZZLE", "workpipe", D.bend([c, c + [.8 * k, 0, 0], c + E([.8 * k, 0, 0]) + d * 1.0 * k], .8 * k, 6), r, n), D.cyl("NOZZLE", "workpipe", c + E([.8 * k, 0, 0]) + d * .9 * k, c + E([.8 * k, 0, 0]) + d * 3.0 * k, r, n, r2=r * .52)]
    else:
        c = E([2.75 * k, 0, h])
        parts += [D.cyl("COUPLING", "crane", c - [.55 * k, 0, 0], c - [.30 * k, 0, 0], r * 1.5, n), F.outward(F.revolve("COUPLING", "steel", [(0, -.42 * k), *[(.72 * k * math.cos(t), .55 * k * math.sin(t)) for t in np.linspace(-.8, .8, 7)], (0, .42 * k)], n, "x", 40)).moved(t=c), D.cyl("COUPLING", "crane", c + [.36 * k, 0, 0], c + [.62 * k, 0, 0], r * 1.62, n), D.cyl("COUPLING MOUTH", "dark", c + [.60 * k, 0, 0], c + [.625 * k, 0, 0], r * .95, n)]
        if not K.light():
            parts += [PL.rbox("COUPLING CLAW", "crane", (.55 * k, .16 * k, .30 * k), c + E([.62 * k, r * 1.55 * math.cos(t), r * 1.55 * math.sin(t)]), .03, 1) for t in np.arange(6) * math.pi / 3 + .3]
    # the frame over it
    top = z + max(4.3 * k, h - z + .75 * k + 1.9)
    for s in (-1, 1):
        parts += [D.beam("BOW FRAME", "crane", (.2 * k, s * w * .80, z), (1.9 * k, s * w * .42, top), .34 * k, .30 * k, (1, 0, 0)), D.beam("BOW FRAME", "crane", (x0 + .5 * k, s * w * .80, z), (1.7 * k, s * w * .42, top - .2 * k), .20 * k, .20 * k, (0, 1, 0))]
    parts.append(PL.slab("BOW FRAME", "crane", 1.55 * k, 2.15 * k, -w * .52, w * .52, top - .20 * k, top + .22 * k, .03))
    if K.light():
        return
    parts += D.wheel(1.95 * k, 0, top - .48 * k, .30 * k, .06 * k, along="y") + [PL.slab("BOW FRAME EYE", "crane", 1.75 * k, 2.15 * k, g * .16 * k - .03, g * .16 * k + .03, top - .75 * k, top, .02) for g in (-1, 1)]
    drum = E([x0 + 1.45 * k, w * .36, z])
    parts += [p.moved(t=drum) for p in D.hoist_winch(0, 0, .42 * k, 1)]
    hook = E([2.25 * k, 0, h + max(1.35 * k, .75 * k + .62)])
    parts += [D.tube("BOW ROPE", "steel", [drum + E([0, 0, .8 * k]), (1.75 * k, 0, top - .30 * k)], .022, 5), D.tube("BOW ROPE", "steel", [(2.24 * k, 0, top - .48 * k), hook], .022, 5), PL.rbox("HOOK BLOCK", "yellow", (.30, .20, .42), hook, .04, 1), D.tube("HOOK", "steel", [hook + E([.12 * math.cos(t), 0, -.36 + .12 * math.sin(t)]) for t in np.linspace(math.pi / 2, -math.pi, 8)], .035, 6)]
    many += K.guard([(x0, -w + .06, z), (x1 - 1.0 * k, -w + .06, z)]) + K.guard([(x0, w - .06, z), (x1 - 1.0 * k, w - .06, z)])
    parts += [D.tube("PLATFORM RAIL", "rail", [(x1 - 1.0 * k, s * (w - .06), z + g), (x1 - .06, s * (w * .55), z + g), (x1 - .06, s * .98 * k, z + g)], .022, 5) for s in (-1, 1) for g in (.55, 1.1)] + [D.tube("PLATFORM RAIL", "rail", [(x, s * y, z), (x, s * y, z + 1.1)], .022, 5) for s in (-1, 1) for x, y in ((x1 - .06, w * .55), (x1 - .06, .98 * k))]
    parts += K.stair((x0 - .8 * z, -w * .80, 0), (x0, -w * .80, z), .6) if tower(v) else F.ladder((x0 - .10, w * .55, .05), (x0 - .10, w * .55, z + 1.0), .45)
    for s in (-1, 1):
        lamps.append(F.flood(parts, f"flood.bow.{s}", (2.2 * k, s * w * .36, top + .32 * k), (.8, 0, -.6), .4, .3))


def tower(v) -> bool:
    return v.length > 150


def gear_size(v, q) -> float:
    return min(q["k"], .5 * v.beam * .74 / 8.1)


def _winches(v, q, parts, many):
    """Both anchor winches with their chains and all that lies about them: the foredeck of the heavy ship without its mast (the pipe runs there), painted as this ship is."""
    kg, x = gear_size(v, q), q["xw"]
    m = HG._foredeck(SimpleNamespace(scale=kg, high=6.0))
    for p in m.parts:
        if p.lamp or p.name.startswith(("FOREMAST", "MAST", "BELL", "LAMP", "FLOOD", "WINCH ROPE") if not K.light() else ("FOREMAST", "MAST", "LAMP")):
            continue
        if p.name.startswith("STORE HATCH") or kg < .8 and p.name.startswith(("VENT", "HOSE REEL", "HOSE", "ROPE BOX", "CRATE", "ANCHOR CRADLE", "ANCHOR FLUKE", "ANCHOR SHANK")):         # (the pipe and its house stand there)
            continue
        p.mat = "topside" if p.mat == "band" else p.mat
        parts.append(p.moved(t=(x, 0, 0), node=p.node))
    many += [(i, own, [(a + x, b, c, t) for a, b, c, t in P]) for i, own, P in m.many if i != "hoop"]
    if K.light():
        return
    # further back, beside the house: a mooring winch on each side, hatches to the stores, lockers, a hose box
    y = min(.5 * v.beam - 2.6 * q["k"], q["wide"] / 2 + 3.4 * q["k"])
    if y - q["wide"] / 2 < 2.4 * q["k"]:
        return
    k, xa = q["k"] * .72, q["back"] + .35 * q["long"]
    for s in (1, -1):
        reels = []
        g = HG.drum_winch((xa, y - 1.4 * k, 0), k, 1, 0, reels=reels)
        many.append(("rope_drum", {"size": round(k * 20) / 20}, [(a, s * b, c, .0) for a, b, c in reels]))
        parts += g if s > 0 else [p.mirrored() for p in g]
        parts += [PL.rbox("STORE HATCH", "laydeck", (1.8, 1.8, .7), (xa + 4.6 * k + .4, s * y, .35), .05, 1), PL.rbox("STORE HATCH LID", "crane", (1.9, 1.9, .10), (xa + 4.6 * k + .4, s * y, .75), .03, 1)]
        parts += F.vent((xa - 4.6 * k, s * (y + .72), 0), 1.2, .18, 180) + [PL.rbox("LOCKER", "upper" if s > 0 else "yellow", (1.8, .8, 1.2), (xa - 4.6 * k, s * y, .6), .04, 1)]


def _house(v, q, parts, many, lamps):
    """Two low floors the pipe runs through: stores below, the room from where the pipe is worked above, its front leaning back; the foremast on it."""
    x0, x1, w, h, k = q["back"], q["front"], q["wide"] / 2, q["h"], q["k"]
    two = v.length > 110
    W = S.Walls([(x0, -w), (x1, -w), (x1, w), (x0, w)], 0, FLOOR * (2 if two else 1) + .5)
    H = FLOOR * (2 if two else 1) + .5
    for i in range(4):
        o, u, nn, L = W.edge(i)
        ends = abs(nn[0]) > .9
        hole = [tuple((o + u * L * .5)[:2])] if ends else []
        if ends:
            W.door(i, L * (.22 if nn[0] > 0 else .78), .04, .5)
            shut = [*hole, tuple((o + u * L * (.22 if nn[0] > 0 else .78))[:2])]
        else:
            W.door(i, L * .5, .04, .5)
            W.louvre(i, L * .2, .8, 1.1, 1.3)
            shut = [tuple((o + u * L * s)[:2]) for s in (.5, .2)]
        W.row(i, S.SILL + S.HIGH / 2 - .05, 3 + i, shut)
        if two:
            W.row(i, FLOOR + .4 + S.SILL + S.HIGH / 2, 9 + i, [] if h + q["r"] < FLOOR + .8 else hole, (1.15, .9) if nn[0] < -.9 else (), step=1.9 if ends else 2.6)
    parts += W.parts()
    many += W.many
    parts += S.deck_plate([(x0 - .7, -w - .25), (x1 + .35, -w - .25), (x1 + .35, w + .25), (x0 - .7, w + .25)], H + .08, .12)
    many += K.guard([(*p, H + .08) for p in ((x0 - .6, -w - .15), (x1 + .25, -w - .15), (x1 + .25, w + .15), (x0 - .6, w + .15), (x0 - .6, -w - .15))])
    if not K.light():
        parts += [D.cyl("PIPE COLLAR", "upper", (x - .10, 0, h), (x + .10, 0, h), q["r"] * 1.35, 28) for x in (x0, x1)]
        parts += S.dress(W, 2 if two else 1, FLOOR, 7, [(x0, 0), (x1, 0)]) + F.lifebuoy((x0, -.72 * w, 1.45), (-1, 0, 0)) + S.cabinet((x0, .22 * w, .9), (.7, .25, .9), 180)
        many += [("hoop", {}, [(x0 - .02, .56 * w, 3 * i, math.pi) for i in range(int(H / 3) + 1)][:2 if two else 1]), ("fan", {"wide": 1.0, "high": 1.2}, [(x1 - 1.0, (.76 if tower(v) else .6) * w, H + .08, 0.0)])]
        # behind it: a hatch to the pump room, lockers, a small tank
        if x0 - q["end"] > 4.2:
            xm = x0 - 2.3
            parts += [PL.rbox("STORE HATCH", "laydeck", (2.4, 2.0, .7), (xm, .72 * w + .4, .35), .05, 1), PL.rbox("STORE HATCH LID", "crane", (2.5, 2.1, .10), (xm, .72 * w + .4, .75), .03, 1), PL.rbox("LOCKER", "upper", (2.2, .9, 1.5), (xm, -.72 * w - .5, .75), .04, 1), PL.rbox("LOCKER", "yellow", (.9, 1.1, 1.0), (xm - 1.9, -.72 * w - .5, .5), .04, 1)]
            parts += F.vent((xm - 1.6, .72 * w, 0), 1.0, .17, 180) + F.vent((xm - 1.6, .72 * w + .9, 0), 1.0, .17, 180)
    zz = H + .06
    if tower(v):                                                       # a third floor, narrow, its front leaning back: fans and the pumps' switches
        T3, wt = 3.5, .46 * w
        side = [(x0 + .5, H), (x1 - .7, H), (x1 - 2.1, H + T3), (x0 + 1.1, H + T3)]
        V, T = arrays(m3.CrossSection([ccw(side)]).extrude(2 * wt).rotate([90, 0, 0]).translate([0, wt, 0]))
        parts.append(part("FORE TOWER", "upper", V, T, 30))
        zz = H + T3
        many += K.guard([(x0 + 1.15, -wt + .05, zz), (x1 - 2.15, -wt + .05, zz), (x1 - 2.15, wt - .05, zz), (x0 + 1.15, wt - .05, zz), (x0 + 1.15, -wt + .05, zz)])
        if not K.light():
            for s in (-1, 1):
                parts += F.louvre(((x0 + x1) / 2 + .2, s * (wt + .02), H + .9), 1.5, 1.6, 90 * s, 4 if PL.plain() else 8, "upper") + F.lifebuoy((x0 + 1.5, s * wt, H + 1.4), (0, s, 0)) + S.pipes([(x1 - 1.55, s * (wt + .08), H), (x1 - 2.15, s * (wt + .08), zz - .3)], .05, 2, .16, "upper", (-1, 0, 0))
            many += [("hoop", {}, [(x0 + .78, 0, H + .1, math.pi)])]
    # the foremast
    m, h2 = (x0 + x1) / 2 - .3, v.high
    n = 8 if K.light() else 22
    parts += [D.cyl("FOREMAST", "crane", (m, 0, zz), (m, 0, zz + h2), .27, n, r2=.13), D.tube("MAST YARD", "crane", [(m, -1.5, zz + .82 * h2), (m, 1.5, zz + .82 * h2)], .06, 6), *[D.tube("MAST STAY", "crane", [(m - 1.7, s * 1.2, zz), (m, 0, zz + .52 * h2)], .08, 5 if K.light() else 10) for s in (-1, 1)], PL.slab("MAST SHELF", "crane", m - .1, m + .95, -.5, .5, zz + .66 * h2, zz + .66 * h2 + .07, .01)]
    lamps += [F.nav(parts, "masthead", "masthead", (m + .7, 0, zz + .66 * h2 + .32), d=.24, h=.3), F.nav(parts, "anchor", "round_white", (m, 0, zz + h2 + .18), d=.2, h=.25)]
    if not K.light():
        many += [("hoop", {}, [(m - .27, 0, zz + .1 + 3 * i, math.pi) for i in range(int(.66 * h2 / 3))])]
        lamps += [F.flood(parts, f"flood.fore.{s}", (m + .1, s * 1.4, zz + .82 * h2 - .2), (.6, s * .3, -.8), .4, .3) for s in (-1, 1)]
        # signs a ship shows by day when she cannot get out of the way: ball, diamond, ball, on the line up to the yard
        ys = -1.3
        parts += [D.tube("SIGNAL LINE", "rope", [(m, ys, zz + .05), (m, ys, zz + .82 * h2)], .012, 4)]
        if v.signs == "yes":
            for i, kind in enumerate(("ball", "diamond", "ball")):
                c = (m, ys, zz + .82 * h2 - .55 - .95 * i)
                a = np.linspace(-math.pi / 2, math.pi / 2, 9) if kind == "ball" else E([-1, 0, 1]) * math.pi / 2
                parts.append(F.outward(F.revolve("DAY SIGN", "black", [(max(0.0, .30 * math.cos(t)), .30 * math.sin(t) * (1 if kind == "ball" else 1.5)) for t in a], 18 if kind == "ball" else 4, "z", 40 if kind == "ball" else 10)).moved(t=c))


def _rooms(v):
    q = plan(v)
    k, h, w, H = q["k"], q["h"], q["wide"] / 2, FLOOR * (2 if v.length > 110 else 1) + .5
    kg = gear_size(v, q)
    y = min(.5 * v.beam - 2.6 * k, w + 3.4 * k)
    beside = [] if y - w < 2.4 * k else [(q["back"] + .35 * q["long"] - 3.6 * k - 1.2, q["back"] + .35 * q["long"] + 3.4 * k + 1.6, *sorted((s * (y - 1.7 * k), s * (y + 2.0 * k))), 0, 1.6) for s in (-1, 1)]
    return ((-3.5 * k, 5.6 * k, -2.5 * k, 2.5 * k, h - 2.2 * k, h + max(3.6 * k, 1.4 * k + 1.9)), (-5.0 * k, -.9 * k, -2.5 * k, 2.5 * k, 0, h), (q["xw"] - 5.0 * kg, q["xw"] + 5.7 * kg, -8.2 * kg, 9.9 * kg, 0, max(3.8, 2.4 * kg + 1.5)), *beside, (q["end"] - .7 * k, 0, -1.65 * k, 1.1 * k, 0, h + 1.65 * k),
            (q["back"] - .8, q["front"] + .5, -w - .5, w + .5, 0, H + 1.4), (q["back"] - .8, q["front"], -max(1.8, .5 * w), max(1.8, .5 * w), H, H + v.high + .5 + (3.5 if tower(v) else 0)), *(((q["back"] - 5.2, q["back"] - .4, -w - 1.3, w + 1.6, 0, 1.6),) if q["back"] - q["end"] > 4.2 else ()))


MODULE = Thing("dredge_bow", "Bow with the pipe ashore, winches and a small house", _make, normal=4.5, fine=3.2, where="bow", ships=(60, 240), weight=0, asks=("length", "beam", "bed"), size=lambda v: (plan(v)["bed"], v.beam, v.high + 6), rooms=_rooms, mass=lambda v: 70 * plan(v)["k"] ** 3, high=lambda v: 2.5, far="house",
               fields=(Field("end", "The pipe ends in", (Option("coupling", "A coupling for a floating line"), Option("nozzle", "A nozzle that throws the sand")), True, G), Number("high", "Height of the foremast", 4, 18, .1, "m", True, G), Field("signs", "Signs by day: working", (Option("no", "None"), Option("yes", "Ball, diamond, ball")), True, G)),
               auto={"high": lambda f: float(np.clip(.045 * f["length"], 5, 10))})
