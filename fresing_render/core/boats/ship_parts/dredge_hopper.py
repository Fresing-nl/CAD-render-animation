"""The hold of a ship that carries sand (task 0890e2): one long open hopper with sloping walls, valves in its bottom, girders with walks across it, pipes that bring sand and water in, overflows for the
water that has to go out again; the sand in it; the crane that stands on one of its girders. x forward, z up from the main deck."""
import math

import manifold3d as m3
import numpy as np

from .. import dredge_gear as D, fit as F, plain as PL, ship_crane as SC, ship_kit as K, steel_house as S
from ...vehicles.kit import part
from ..model import Model
from ..ship_frame import Deck, Field, Load, Number, Option, Thing, Unit
from ..ship_goods import Cargo
from .cranes import X, _stand

E = np.array
G = "Deck"
BAY = 12.5                                                              # from girder to girder, by her size: open enough to see what lies in it
FREE = .55                                                             # full, the sand and water stand this much under the deck


def growth(v) -> float:
    return float(np.clip((v.length / 192) ** .5, .62, 1.12))


def hold(v) -> dict:
    """The hopper: its ends, half its breadth, its depth, how high its edge stands, where its girders, valves and overflows are."""
    k = growth(v)
    L = min(v.long, v.bed - 4.4 * k)
    x1 = v.bed / 2 - 2.2 * k
    n = max(3, round(L / (BAY * k)))
    x0 = x1 - L
    g = [x0 + (i + .5) * L / n for i in range(n)]
    H = v.tall + v.draught - max(1.1, .10 * (v.tall + v.draught))
    return {"k": k, "x0": x0, "x1": x1, "a": v.across / 2, "H": H, "h": v.high, "girders": g, "step": L / n, "post": g[n // 2 if n < 7 else 1], "over": [x0 + L / n * .98, x1 - L / n * .98] if n > 3 else [x0 + L / n * .98]}


def walk_at(v, q, p, n) -> float:
    """Where the walk between two girders lies: along the middle, past the crane's post on its port side (a crane as large as such a ship usually has: ``CRANE``)."""
    if v.crane != "yes" or q["post"] not in (p, n):
        return 0.0
    return 1.69 + .028 * (float(np.clip(.135 * v.length, 9, 28)) - 9)


def inner(a, H) -> list:
    """The hopper's cross section: from its edge down its port wall, over the ridge along its middle, up the other wall [(y, z)]; ``a`` = half its breadth."""
    c, r = .50 * a, .16 * a
    P = [(a, 1.0), (a, -.46 * H), (c + r, -H), (c - r, -H), (0, -.68 * H)]
    return [*P, *[(-y, z) for y, z in P[-2::-1]]]


def broad(a, H, z) -> float:
    """Half its breadth at height z (above the ridge)."""
    c, r = .50 * a, .16 * a
    return a if z >= -.46 * H else a + (c + r - a) * min(1.0, (-.46 * H - z) / (.54 * H))


def _holes(v):
    q = hold(v)
    a, H = q["a"], q["H"]
    return ((q["x0"] - .1, q["x1"] + .1, -a - .1, a + .1, -.50 * H, 2.0), (q["x0"] - .1, q["x1"] + .1, -.86 * a, .86 * a, -.80 * H, -.4 * H), (q["x0"] - .1, q["x1"] + .1, -.70 * a, .70 * a, -H - .1, -.7 * H))


def _make(v):
    q = hold(v)
    k, x0, x1, a, H, h = (q[n] for n in ("k", "x0", "x1", "a", "H", "h"))
    parts, many = [], []
    light = K.light()
    # ---- its walls, its floor, its ends
    P = inner(a, H)
    skin = m3.CrossSection([[(-a - .14, -H - .14), (a + .14, -H - .14), (a + .14, 0), (-a - .14, 0)]]) - m3.CrossSection([D.ccw(P)])
    outer = m3.CrossSection([D.ccw([(y * (a + .16) / a, z - (.14 if z < -.7 * H else 0)) for y, z in P])])
    parts.append(D.swept("HOPPER WALL", "rusty", skin ^ outer, x0, x1))
    face = m3.CrossSection([D.ccw([(y, min(z, 0)) for y, z in P])])
    parts += [D.swept("HOPPER END", "rusty", face, *sorted((x, x + s * .16))) for x, s in ((x0, -1), (x1, 1))]
    # ---- its edge: a box all round with stays, a broad flat bar on it
    t = .55 * k
    R = lambda b, c: m3.CrossSection([[(x0 - b, -a - c), (x1 + b, -a - c), (x1 + b, a + c), (x0 - b, a + c)]])            # noqa: E731
    V, T = D.arrays((R(t, t) - R(0, 0)).extrude(h).translate([0, 0, 0]))
    parts.append(part("COAMING", "laydeck", V, T, 30))
    V, T = D.arrays((R(t + .28 * k, t + .28 * k) - R(.10, .10).offset(-.2, m3.JoinType.Miter)).extrude(.12).translate([0, 0, h]))
    parts.append(part("COAMING TOP", "laydeck", V, T, 30))
    if not light:
        st = 2.4
        xs = np.linspace(x0, x1, max(3, round((x1 - x0) / st)) + 1)
        many.append(("rib", {"high": round(h - .05, 1), "tone": "deck"}, [(float(x), s * (a + t), 0, s * math.pi / 2) for x in xs for s in (1, -1)]))
        ys = np.linspace(-a, a, max(3, round(2 * a / st)) + 1)
        many.append(("rib", {"high": round(h - .05, 1), "tone": "deck"}, [(x, float(y), 0, w) for x, w in ((x0 - t, math.pi), (x1 + t, 0.0)) for y in ys]))
    # ---- ridges across its bottom, between the valves
    c = .50 * a
    for i, x in enumerate(np.linspace(x0, x1, len(q["girders"]) + 1)):
        if 0 < i < len(q["girders"]):
            w = .30 * q["step"]
            r = m3.CrossSection([D.ccw([(x - w, -H), (x + w, -H), (x + .1, -.72 * H), (x - .1, -.72 * H)])]).extrude(2 * a).rotate([90, 0, 0]).translate([0, a, 0])
            V, T = D.arrays(r ^ face.extrude(2 * w).rotate([90, 0, 90]).translate([x - w, 0, 0]))
            parts.append(part("HOPPER RIDGE", "rusty", V, T, 30))
    # ---- girders across with a walk on them, valves under them, their rods and rams
    gw, gd = .95 * k, 1.35 * k
    top = h + .12
    for i, x in enumerate(q["girders"]):
        big = abs(x - q["post"]) < .01 and v.crane == "yes"
        w = gw * (1.9 if big else 1.0)
        parts.append(PL.slab("HOPPER GIRDER", "laydeck", x - w, x + w, -a - .05, a + .05, top - (max(gd * 1.35, h + .16) if big else gd), top + .012, .04))        # (the crane's foot stands in it)
        if light:
            continue
        parts += [K.plate("GIRDER KNEE", "laydeck", [(x - w - 1.1 * k, s * a), (x + w + 1.1 * k, s * a), (x + w * .9, s * (a - 1.3 * k)), (x - w * .9, s * (a - 1.3 * k))], top - .14, top - .04) for s in (-1, 1)]
        for s in () if big else (-1, 1):                               # (under the crane they are worked from inside the girder)
            parts += [] if PL.plain() else [D.cyl("VALVE ROD", "steel", (x, s * c, -H + .7 * k), (x, s * c, top + .1), .11 * k, 8)]
            parts += [D.cyl("VALVE RAM", "crane", (x, s * c, top), (x, s * c, top + 1.55 * k), .24 * k, 16), D.cyl("VALVE RAM", "crane", (x, s * c, top), (x, s * c, top + .14), .42 * k, 16), *(() if PL.plain() else (D.tube("VALVE HOSE", "rubber", [(x + .22 * k, s * c, top + 1.3 * k), (x + .6 * k, s * c, top + 1.0 * k), (x + .55 * k, s * (c + .5 * k), top + .05)], .035, 5, spline=2),))]
        many.append(("hopper_valve", {"size": round(1.05 * k, 1)}, [(x, s * c, -H, 0.0) for s in (-1, 1)]))
        # Leave space for an elbow wider than the pipe radius at both deck entries.
        px = x - w * .82
        run = [(px, -a, top + .012), (px, -a, top + .18), (px, a, top + .18), (px, a, top + .012)]
        parts.append(D.tube("GIRDER PIPE", "gear", D.bend(run, .08), .055, 6))
        gap = a - (2.35 * k)
        for g in (-1, 1):
            near = [i + j for j in (-1, 0) if (g < 0) == (j < 0) and 0 <= i + j < len(q["girders"]) - 1]        # open where the walk along the middle comes on to it
            ym = [walk_at(v, q, *q["girders"][j:j + 2]) for j in near]
            for p0, p1 in ((-gap, ym[0] - .55), (ym[0] + .55, gap)) if ym else ((-gap, gap),):
                many += K.guard([(x + g * (w - .06), p0, top), (x + g * (w - .06), p1, top)]) if p1 - p0 > 2.0 else []
    if not light:
        parts += _stores(v, q, many)
    # ---- the pipes that bring it: along both edges, a mouth over every bay
    parts += _feed(v, q, many)
    for x in q["over"]:
        parts += _overflow(x, q, many)
    if not light:
        for s in (-1, 1):                                              # rails along the edge, a stair up at each end
            y = s * (a + t + .18 * k)
            run, gaps = max(1.7, .75 * top), []
            for x, w in ((x0 + .4, -1), (x1 - .4, 1)):                  # they end on a landing, the rail is open there
                if v.wide / 2 - abs(y) <= 1.0:
                    continue
                e = x - w * run
                g = sorted((e, e - w * .85))
                gaps.append(g)
                parts += K.stair((x, y + s * .50, 0), (e, y + s * .50, top), .75) + [PL.slab("STAIR LANDING", "gear", *g, *sorted((y - s * .12 * k, y + s * .90)), top - .07, top, .01)] + [PL.slab("LANDING LEG", "laydeck", q - .05, q + .05, *sorted((y + s * .78, y + s * .88)), 0, top - .05, 0) for q in (g[0] + .08, g[1] - .08)]
                parts += [D.tube("LANDING RAIL", "rail", [(e, y + s * .87, top + z_), (e - w * .83, y + s * .87, top + z_), (e - w * .83, y + s * .08, top + z_)], .022, 5) for z_ in (.55, 1.1)] + [D.tube("LANDING RAIL", "rail", [(e - w * d_, y + s * .87, top), (e - w * d_, y + s * .87, top + 1.1)], .022, 5) for d_ in (.02, .83)]
            ends = [x0 - t, *[q for g in sorted(gaps) for q in g], x1 + t]
            many += [q for p, n in zip(ends[::2], ends[1::2]) for q in K.guard([(p, y, top), (n, y, top)])]
        many += K.guard([(x0 - t - .15 * k, -a, top), (x0 - t - .15 * k, a, top)]) + K.guard([(x1 + .16 * k, 1.3 * k - a, top), (x1 + .16 * k, a - 1.3 * k, top)])
        # a walk along the middle from girder to girder
        gs = q["girders"]
        for p, n in zip(gs, gs[1:]):
            y = walk_at(v, q, p, n)
            parts += [PL.slab("HOPPER WALK", "gear", p + gw * .9, n - gw * .9, y - .42, y + .42, top - .16, top - .10, 0), *[PL.slab("HOPPER WALK EDGE", "laydeck", p + gw * .9, n - gw * .9, y + s * .44 - .03, y + s * .44 + .03, top - .30, top - .02, 0) for s in (-1, 1)]]
            for s in (-1, 1):
                many += K.guard([(p + gw, y + s * .42, top - .1), (n - gw, y + s * .42, top - .1)])
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _stores(v, q, many) -> list:
    """What stands on the deck behind the hopper: the way down to the pumps, a spare visor for the draghead, teeth in crates, a workshop, pipes on a rack, vents."""
    k, a = q["k"], min(v.wide / 2, 11.0) - .3
    x0, x1 = -v.bed / 2 + 1.4, q["x0"] - 2.0 * k
    if x1 - x0 < 5.0:
        return []
    out, m = [], x1 - 1.6
    out += [PL.rbox("PUMP HATCH", "laydeck", (3.4 * k, 3.4 * k, .9), (m - .6 * k, 0, .45), .05, 1), PL.rbox("PUMP HATCH LID", "crane", (3.6 * k, 3.6 * k, .14), (m - .6 * k, 0, .97), .03, 1)] + [D.cyl("HATCH CLEAT", "steel", (m - .6 * k + s * 1.86 * k, y, .72), (m - .6 * k + s * 1.86 * k, y, .98), .06, 8) for s in (-1, 1) for y in np.linspace(-1.4 * k, 1.4 * k, 4)]
    for s in (-1, 1):
        out += F.vent((m, s * 2.7 * k, 0), 1.5, .22, 180) + F.vent((m - 1.1, s * 2.7 * k, 0), 1.5, .22, 180)
    # a rack with pipes on the port side, a spare visor and crates of teeth to starboard
    y0 = 3.6 * k
    if a - y0 > 1.6:
        l = min(8.0, m - x0)
        for x in (m - l + .8, m - .4):
            out += [PL.slab("PIPE RACK", "crane", x - .08, x + .08, y0, a, 0, .22, .01)] + [PL.slab("PIPE RACK", "crane", x - .07, x + .07, y - .07, y + .07, 0, 1.25, .01) for y in (y0 + .07, a - .07)]
        r = .24
        for i in range(int((a - y0 - .3) / (2.1 * r))):
            out.append(D.tube("SPARE PIPE", ("workpipe", "gear")[i % 2], [(m - l, y0 + .40 + 2.1 * r * i, .22 + r), (m, y0 + .40 + 2.1 * r * i, .22 + r)], r, 14))
        out += [PL.rbox("TOOTH CRATE", ("timber", "crane")[i % 2], (1.15, 1.0, .75), (m - 1.4 * i - .2, -y0 - .7, .38), .02, 1) for i in range(min(4, int((x1 - x0) / 1.5)))]
        if a - y0 > 3.2 and x1 - x0 > 7:
            out += [p.moved(None, (m + .2, -(y0 + a) / 2 - .75, 1.62 * k)) for p in D.draghead(.86 * k, "body", 2.6) if "VISOR" in p.name or "TOOTH" in p.name]
            out += [PL.rbox("CHOCK", "timber", (.3, 2.6 * k, .3), (m - x * k + .4, -(y0 + a) / 2 - .75, .15), .02, 1) for x in (3.1, 3.9)]
    if x1 - x0 > 13:
        for y, tone in ((-4.2, "upper"), (.2, "upper")):
            out += [PL.rbox("WORKSHOP", tone, (6.0, 2.44, 2.6), (x0 + 3.2, y + 1.3, 1.42), .05, 1), PL.slab("WORKSHOP FOOT", "gear", x0 + .3, x0 + 6.1, y + .2, y + 2.4, 0, .13, .01)] + [PL.slab("WORKSHOP RIB", tone, x0 + .5 + i * .42, x0 + .62 + i * .42, y + 1.3 + s * 1.22 - .03, y + 1.3 + s * 1.22 + .03, .35, 2.5, 0) for i in range(0 if PL.plain() else 14) for s in (-1, 1)]
            out += S.cabinet((x0 + 6.2, y + .55, .7), (.6, .22, .9), 0, "gear")
            many += K.door((x0 + 6.21, y + 1.6, .10), 0.0)
    return out


def _feed(v, q, many) -> list:
    k, x0, x1, a, h = (q[n] for n in ("k", "x0", "x1", "a", "h"))
    r = .46 * k
    z, y = h + 1.45 * k, a - .55 * k
    out, n = [], 10 if K.light() else 26
    xe = x1 + 1.1 * k
    for s in (-1, 1):
        far = x0 + .5 * q["step"] - .75 * k
        out.append(D.tube("FEED PIPE", "workpipe", D.bend([(xe, s * y, 0), (xe, s * y, z), (far, s * y, z)], 1.0 * k, 6), r, n))
        if K.light():
            continue
        out.append(D.cyl("FEED PIPE END", "crane", (far - .06, s * y, z), (far + .10, s * y, z), r * 1.35, n))
        for x in np.arange(far + 3 * k, x1 - 1, 9.6 * k):
            out += [D.cyl("PIPE FLANGE", "workpipe", (x + g - .04, s * y, z), (x + g + .04, s * y, z), r * 1.28, n) for g in ((0,) if PL.plain() else (-.05, .05))]
        for x in q["girders"]:                                          # a saddle on each girder
            out += [D.beam("PIPE SADDLE", "crane", (x + g * .55 * k, s * y, h + .1), (x + g * .34 * k, s * y, z - .5 * r), .16 * k, .9 * k) for g in (-1, 1)] + ([] if PL.plain() else [D.cyl("PIPE STRAP", "crane", (x - .12 * k, s * y, z), (x + .12 * k, s * y, z), r * 1.10, n)])
        for i, x in enumerate(np.linspace(x0, x1, len(q["girders"]) + 1)[1:-1]):
            # a branch with its valve, bent down into the hopper
            yb = s * (y - 1.55 * k)
            if v.crane == "yes" and s > 0 and abs(x - q["post"]) < .7 * q["step"] or a < 5.0 * k and any(abs(x - o) < 2.4 * k for o in q["over"]):
                continue                                               # the walk round the crane's post, an overflow stands there
            out += [D.tube("FEED BRANCH", "workpipe", D.bend([(x, s * y, z), (x, yb - s * .10 * k, z), (x, yb - s * .10 * k, h - .6 * k)], .62 * k, 3 if PL.plain() else 5), .36 * k, 18)]
            out += [D.cyl("FEED VALVE", "crane", (x, s * (y - .56 * k), z), (x, s * (y - .80 * k), z), .56 * k, 22), PL.slab("FEED VALVE", "crane", x - .16 * k, x + .16 * k, *sorted((s * (y - .58 * k), s * (y - .78 * k))), z, z + 1.15 * k, .03)]
            out += [] if PL.plain() else [D.cyl("FEED VALVE RAM", "gear", (x, s * (y - .68 * k), z + 1.1 * k), (x, s * (y - .68 * k), z + 1.9 * k), .13 * k, 12)]
            out.append(D.cyl("FEED MOUTH", "crane", (x, yb - s * .10 * k, h - .60 * k), (x, yb - s * .10 * k, h - .42 * k), .46 * k, 20))
    if not K.light():                                                  # both joined over the forward end, with the pipe that goes on to the bow
        out += [D.tube("FEED PIPE", "workpipe", [(xe, -y, z - 1.0 * k), (xe, y, z - 1.0 * k)], r, n), D.cyl("FEED VALVE", "crane", (xe, -.16 * k, z - 1.0 * k), (xe, .16 * k, z - 1.0 * k), r * 1.6, n), PL.slab("FEED VALVE", "crane", xe - .2 * k, xe + .2 * k, -.12 * k, .12 * k, z - 1.0 * k, z + .35 * k, .03)]
    return out


def _overflow(x, q, many) -> list:
    """A funnel the water runs into, hung on two rams in a frame that stands over the hopper."""
    k, h, H = q["k"], q["h"], q["H"]
    r, z = 1.35 * k, -FREE + .25
    n = 12 if K.light() else 36
    out = [F.revolve("OVERFLOW", "rusty", [(.62 * r, -H + .3), (.70 * r, -H + .3), (.70 * r, z - 1.2 * k), (r + .08, z), (r, z), (.62 * r, z - 1.2 * k)], n, "z", 40, closed=True)]
    out = [F.outward(p) for p in out]
    if K.light():
        return out
    y = r + .75 * k
    t = h + 3.0 * k
    for s in (-1, 1):
        out += [D.beam("OVERFLOW FRAME", "crane", (x0, s * y, h - .1), (x0, s * y, t), .30 * k, .30 * k) for x0 in (0,)] + [D.cyl("OVERFLOW RAM", "crane", (0, s * r * .82, h + .7 * k), (0, s * r * .82, t), .15 * k, 14), D.cyl("OVERFLOW ROD", "chrome", (0, s * r * .82, z - .1), (0, s * r * .82, h + .8 * k), .08 * k, 10)]
    out += [PL.slab("OVERFLOW FRAME", "crane", -.18 * k, .18 * k, -y - .15 * k, y + .15 * k, t - .1 * k, t + .28 * k, .02)] + [PL.slab("OVERFLOW FRAME", "crane", g - .13 * k, g + .13 * k, -q["a"], q["a"], h - .22 * k, h + .085, .02) for g in (-1.75 * k, 1.75 * k)]
    out += [PL.slab("OVERFLOW FRAME", "crane", -1.8 * k, 1.8 * k, s * y - .14 * k, s * y + .14 * k, h - .20 * k, h + .10, .02) for s in (-1, 1)]
    return [p.moved(t=(x, 0, 0)) for p in out]


def _rooms(v):
    q = hold(v)
    k, a, h, x0, x1 = q["k"], q["a"], q["h"], q["x0"], q["x1"]
    w = a + .86 * k + (1.3 if v.wide / 2 - a - .73 * k > 1.0 else 0)
    up = h + 1.25
    out = [(x0 - 1.0 * k, x1 + 1.0 * k, *sorted((s * (a - .02), s * w)), 0, up) for s in (-1, 1)] + [(x0 - 1.0 * k, x0, -a, a, 0, up), (x1, x1 + 1.9 * k, -a, a, 0, h + 3.0 * k)]
    out += [(x0, x1 + .4 * k, *sorted((s * (a - 2.62 * k), s * a)), h - 1.0 * k, h + 3.4 * k) for s in (-1, 1)]
    out += [(x - 1.9 * k, x + 1.9 * k, -2.4 * k, 2.4 * k, h - .3 * k, h + 3.4 * k) for x in q["over"]]
    out += [(x - .5 * k, x + .7 * k, *sorted((t * (.5 * a - .45 * k), t * (.5 * a + .6 * k))), h, h + .12 + 1.6 * k) for x in q["girders"] if v.crane != "yes" or abs(x - q["post"]) > .01 for t in (-1, 1)]        # the rams of the valves
    out += [(p + .85 * k, n - .85 * k, walk_at(v, q, p, n) - .5, walk_at(v, q, p, n) + .5, h - .3, h + .15) for p, n in zip(q["girders"], q["girders"][1:])]        # the walk
    xs = -v.bed / 2 + 1.4, x0 - 2.0 * k
    if xs[1] - xs[0] >= 5.0:
        e = min(v.wide / 2, 11.0) - .2
        out.append((max(xs[0] - .3, xs[1] - 10.0), xs[1] + .6, -e - .2, e, 0, 2.2))
        if xs[1] - xs[0] > 13:
            out.append((xs[0] - .3, xs[0] + 6.6, -4.4, 3.0, 0, 2.9))
    return tuple(out)


def _valve(v):
    """A valve in the hopper's bottom: a cone that is pushed down out of its seat."""
    r = v.size
    n = 10 if K.light() else 24
    p = [F.outward(F.revolve("BOTTOM VALVE", "crane", [(0, .02), (r, .02), (r * .96, .20 * r), (.34 * r, .75 * r), (.16 * r, .80 * r), (0, .80 * r)], n, "z", 30))]
    if not K.light():
        p += [F.outward(F.revolve("VALVE SEAT", "steel", [(r * 1.02, 0), (r * 1.22, 0), (r * 1.22, .12), (r * 1.02, .12)], n, "z", 30, closed=True))] + [K.side("VALVE RIB", "crane", [(.1 * r, .72 * r), (.92 * r, .14 * r), (.1 * r, .14 * r)], -.03, .03).moved(E([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1.0]])) for t in np.arange(6) * math.pi / 3]
    return Model(p)


# ------------------------------------------------------------------------------------------------- the sand
def level(v) -> float:
    """How deep under the deck the sand lies."""
    H = depth_of(v)
    return FREE + (1 - v.full / 100) * (.68 * H - FREE)


def depth_of(v) -> float:
    d = v.tall + FLOOR_DOWN + v.draught
    return d - max(1.1, .10 * d)


FLOOR_DOWN = 1.2
UNDER = 1.55                            # under the deck a hopper is broader than the opening one looks into


def _sand(v):
    """Sand that ran out of the pipes: heaps under every mouth, hollows between them; a sheet of brown water over it."""
    H, z0 = depth_of(v), -level(v) + FLOOR_DOWN
    a = v.wide / 2
    b = broad(a, H, z0 - FLOOR_DOWN)
    l = v.bed / 2
    nx, ny = v.pick(220, 60, 14), v.pick(48, 13, 6)
    X_, Y = np.meshgrid(np.linspace(-l, l, nx), np.linspace(-1, 1, ny), indexing="ij")
    k = float(np.clip(a / 6.5, .6, 1.2))
    n = max(3, round(2 * l / (BAY * growth(v))))
    step = 2 * l / n
    u = (X_ + l) / step
    ridge = np.exp(-((u - np.round(u)) * step / (2.0 * k)) ** 2) * ((np.round(u) > 0) & (np.round(u) < n))
    y = Y * b
    side = np.exp(-((np.abs(y) - .74 * a) / (1.7 * k)) ** 2)
    rough = .10 * np.sin(1.7 * X_ + .8 * np.sin(1.1 * y)) * np.sin(1.3 * y + .5 * X_) + .05 * np.sin(4.1 * X_ + 1.3 * y) * np.sin(3.3 * y - 1.1 * X_)
    dry = 1.0 if v.kind == "sand" else 0.0
    Z = z0 + (dry * (.95 * k * ridge * side + rough * k - .28 * k * np.exp(-(y / (1.6 * k)) ** 2)) - (1 - dry) * .9)
    Z = np.minimum(Z, FLOOR_DOWN - .35)
    room = E([broad(a, H, z - FLOOR_DOWN) for z in Z.ravel()]).reshape(Z.shape)
    P = np.stack([X_, Y * (room + .02), Z], 2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij")
    q = (i * ny + j).ravel()
    T = np.concatenate([np.stack([q, q + ny, q + ny + 1], 1), np.stack([q, q + ny + 1, q + 1], 1)])
    parts = [part("SAND", "sand", P, T, 60)]
    w = z0 - .10 if dry else z0
    bw = broad(a, H, w - FLOOR_DOWN)
    parts.append(part("HOPPER WATER", "muddy", E([(-l, -bw, w), (l, -bw, w), (l, bw, w), (-l, bw, w)]), E([(0, 1, 2), (0, 2, 3)]), 30))
    return Model(parts)


def sand_cargo(v) -> tuple:
    """All that is in her, and where its middle lies: between the sloping walls, over the ridge along the bottom. No ``floor``: she does not take less of it, she lies deeper."""
    H = depth_of(v)
    a, z1 = v.wide / 2, -level(v)
    zs = np.linspace(-H, z1, 60)
    w = E([2 * broad(a, H, z) - 2 * max(0.0, .34 * a * min(1.0, (-.68 * H - z) / (.32 * H))) for z in zs])
    much = float(np.trapezoid(w, zs))
    return (Cargo(UNDER * much * v.bed * (1.72 if v.kind == "sand" else 1.30), (0.0, 0.0, FLOOR_DOWN + float(np.trapezoid(w * zs, zs)) / much)),)


SAND = Load("sand", "Sand in the hopper", _sand, ships=(60, 240), once=True, asks=("bed", "wide", "tall", "draught", "length"), size=lambda v: (v.bed, v.wide, .3), rooms=lambda v: ((-v.bed / 2, v.bed / 2, -v.wide / 2, v.wide / 2, -.45 * depth_of(v), FLOOR_DOWN - .30),),
            needs=(("hopper", "Sand needs a hopper: choose “Sand hopper” for the main deck"),), cargo=sand_cargo, far="sand",
            fields=(Field("kind", "What is in it", (Option("sand", "Sand, the water run off"), Option("mix", "Still being filled: sand and water")), True, "Load"), Number("full", "How full", 15, 100, 1, "%", True, "Load")), auto={"full": lambda f: 100})

HOPPER = Deck("sand_hopper", "Sand hopper", _make, normal=1.7, fine=1.6, weight=.0, least=20, ships=(60, 240), asks=("bed", "wide", "tall", "draught", "length"), gives=("hopper",), size=lambda v: (v.bed, min(v.wide, v.across + 3.6), v.high + 3.4 * growth(v)), rooms=_rooms, holes=_holes, far="deck",
              posts=lambda v: (hold(v)["post"],) if v.crane == "yes" else (), floor=lambda v: (hold(v)["x0"], hold(v)["x1"], v.across / 2, -FLOOR_DOWN), mass=lambda v: .42 * v.long * v.across, high=lambda v: -.3 * v.tall,
              fields=(Number("long", "Length of the hopper", 12, 160, .5, "m", True, G), Number("across", "Breadth of the hopper", 4, 40, .1, "m", True, G), Number("high", "Height of its edge", .8, 4, .1, "m", True, G),
                      Field("crane", "Crane on a girder", (Option("yes", "There is a place for one"), Option("no", "None")), True, G)),
              auto={"long": lambda f: min(.52 * f["length"], f["bed"] - 3), "across": lambda f: min(.46 * f["beam"] if f["length"] > 110 else .58 * f["beam"], f["wide"] - float(np.interp(f["length"], (92, 108), (3.2, 4.6)))), "high": lambda f: float(np.clip(.012 * f["length"], 1.0, 2.3))})

VALVE = Unit("hopper_valve", "Bottom valve", _valve, fields=(Number("size", "Size", .3, 2, .05),), size=lambda v: (2.4 * v.size, 2.4 * v.size, .9 * v.size))


# ------------------------------------------------------------------------------------------------- the crane on a girder
def thick(v) -> float:
    return .85 + .028 * max(0.0, v.reach - 9)


def _crane(v):
    parts, moves = SC.folding((0, 0, 0), v.post, v.reach, jib=2.2 + .06 * v.reach, r=thick(v))
    return PL.trimmed(Model(parts, moves=moves))


def _crane_rooms(v):
    h, l = v.post, v.reach
    q = thick(v) - .85
    return ((-1.15 - q, 1.15 + q, -1.4 - q, 1.15 + q, 0, h), (-2.2 - 1.5 * q, 1.7 + 1.5 * q, -1.8 - q, 2.0 + q, h, h + 4.4), (.4, l + 1.6, -.8 - .5 * q, .8 + .5 * q, h - .8 - .07 * l, h + 4.8))


CRANE = Thing("hopper_crane", "Crane over the hopper", _crane, normal=1.8, where="crane", most=2, ships=(60, 260), over=True, weight=.0, size=lambda v: (2 * thick(v) + .6, 2 * thick(v) + .6, v.post + 4.5), rooms=_crane_rooms, far="crane", mass=lambda v: 9 + 1.1 * v.reach + 1.4 * v.post, high=lambda v: v.post,
              fields=(_stand("middle"), X, Number("reach", "Reach", 7, 32, .5, "m", True, "Cranes"), Number("post", "Height of its post", 3, 16, .1, "m", True, "Cranes")), auto={"reach": lambda f: float(np.clip(.135 * f["length"], 9, 28)), "post": lambda f: float(np.clip(.032 * f["length"] + 2.4, 4.5, 10))})
MODULES = (HOPPER, SAND, VALVE, CRANE)
