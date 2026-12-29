"""The house at the stern of a ship that carries sand (task 0890e2): floors that step back towards the top, open walks round every one of them, a dark casing with the engines' pipes behind it, a broad
bridge that looks over the hopper, a lifeboat on its slide over the stern."""
import math
from dataclasses import replace

import manifold3d as m3
import numpy as np

from .. import dredge_gear as D, fit as F, plain as PL, ship_bridge as SB, ship_kit as K, ship_lifeboat as LB, steel_house as S
from ...vehicles.kit import part
from ..cabin import ccw
from ..hull import arrays
from ..model import Model, Move
from ..ship_frame import Field, House, Number, Option
from . import heavy_gear as HG, heavy_house as HH

E = np.array
G = "House"
FLOOR, BRIDGE = HH.FLOOR, HH.BRIDGE


def plan(v) -> dict:
    """Where everything of it is: the aft deck, the casing, the block, the bridge."""
    l, w, n = v.long / 2, v.wide / 2, int(v.floors)
    big = v.long > 23
    aft = -l + (7.9 if big else 6.6)                                   # the block begins
    x_c = aft + (6.2 if big else 3.4)                                  # the casing ends, the upper floors begin
    t = (n - 1) * FLOOR + .06
    hb = min(w - .4, 8.2)
    x1 = l + .6
    return {"l": l, "w": w, "n": n, "aft": aft, "xc": x_c, "t": t, "hb": hb, "x0": max(x_c + .2, x1 - 9.3), "x1": x1, "cw": min(.46 * w, 4.4), "up": w - 1.7, "front": l - 1.4, "ct": t + 2.6, "reach": max(v.beam / 2 - .3, w), "big": big}


def total(v) -> float:
    return plan(v)["t"] + BRIDGE + .58


def _make(v):
    q = plan(v)
    parts, many, moves, lamps = [], [], {}, []
    lamps.append(S.rooms_lit(parts, (0, 0, 4)))
    _block(v, q, parts, many, lamps)
    _casing(v, q, parts, many)
    _wings(v, q, parts, many, lamps)
    HH._bridge(None, parts, many, lamps, moves, at=(q["x0"], q["x1"], q["hb"], .60 * q["hb"], q["t"]))
    _boat(v, q, parts, many, moves)
    if not K.light():
        _aft_deck(v, q, parts, many)
    logo = [((q["front"] + .06, 0, .55 * q["t"]), (1, 0, 0), .8 * q["w"], .28 * q["t"])]
    return PL.trimmed(Model(S._joined(parts), (), lamps, moves, logo, (), K.gather([a for a in many if len(a[2])])))


def _block(v, q, parts, many, lamps):
    l, w, n, aft, xc, up, fr = (q[a] for a in ("l", "w", "n", "aft", "xc", "up", "front"))
    # the lowest floor: broad, from the aft deck to the front; the others stand back, with a walk round each
    W = S.Walls([(aft, -w), (l, -w), (l, w), (aft, w)], 0, FLOOR - .14)
    hung = [(l, -.55 * w), (l, .55 * w)]
    for i in range(4):
        _o, _u, nn, L = W.edge(i)
        if nn[0] < -.9:
            W.door(i, L * .24, .04, .6), W.door(i, L * .76, .04, .6), W.louvre(i, L * .5, .7, 2.4, 1.7)
        elif nn[0] > .9:
            W.door(i, L * .5, .04, .6)
        else:
            W.door(i, L * .30, .04, .6), W.door(i, L * .78, .04, .6)
        W.row(i, S.SILL + S.HIGH / 2, 5 + 7 * i, [*hung, *[tuple((_o + _u * L * s)[:2]) for s in ((.24, .5, .76) if nn[0] < -.9 else (.5,) if nn[0] > .9 else (.30, .78))]])
    parts += W.parts()
    many += W.many
    parts += S.deck_plate([(aft - .9, -w), (l, -w), (l, w), (aft - .9, w)], FLOOR)
    if not K.light():
        parts += S.dress(W, 1, FLOOR, 8, hung, thin=True) + S.cabinet((l, -.55 * w, .9), (.8, .25, .9), 0) + S.cabinet((l, .55 * w, .9), (.7, .25, 1.1), 0, "white")
        many += K.guard([(aft + 1.0, -w + .1, FLOOR), (l - .1, -w + .1, FLOOR), (l - .1, w - .1, FLOOR), (aft + 1.0, w - .1, FLOOR)])
    U = S.Walls([(xc - 1.2, -up), (fr, -up), (fr, up), (xc - 1.2, up)], FLOOR, q["t"] - .30)
    for i in range(4):
        o, u, nn, L = U.edge(i)
        for f in range(1, n - 1):
            z = f * FLOOR
            side = abs(nn[1]) > .9
            shut = []
            if side:
                s = L * (.28 if f % 2 else .72)
                s = s if nn[1] > 0 else L - s
                U.door(i, s, z + .04)
                shut = [tuple((o + u * s)[:2])]
            if nn[0] < -.9:
                for s in (.10, .90):
                    U.door(i, L * s, z + .04) if f % 2 else U.window(i, L * s, z + S.SILL + S.HIGH / 2)
                continue
            U.row(i, z + S.SILL + S.HIGH / 2, 11 + 5 * i + 3 * f, shut, (.95, .85) if v.panes == "large" else (), step=2.4 if v.panes == "large" else 2.9)
    parts += U.parts()
    many += U.many
    if not K.light():
        parts += S.dress(U, n - 2, FLOOR, 5, (), thin=True)
    x0, d = xc - 1.2, w - up
    for f in range(2, n - 1):                                          # a walk along each side and across the front, a stair from one to the next
        z = f * FLOOR
        front = fr + 1.25
        for s in (-1, 1):
            parts += S.deck_plate([(x0, s * up), (front, s * up), (front, s * w), (x0, s * w)], z, .11)
            many += K.guard([(x0 + .05, s * (up + .1), z), (x0 + .05, s * (w - .08), z), (front - .06, s * (w - .08), z)])
            if not K.light():
                for x in np.linspace(x0 + .4, fr - .3, 5):
                    V, T = arrays(m3.CrossSection([ccw([(s * up, z - .10), (s * (w - .1), z - .10), (s * (w - .1), z - .22), (s * up, z - .95)])]).extrude(.05).rotate([90, 0, 90]).translate([x - .025, 0, 0]))
                    parts.append(part("GALLERY BRACKET", "upper", V, T, 20))
                parts += S.cabinet((fr - 1.4, s * up, z + .9), (.55, .22, .75), 90 * s, "red" if f % 2 else "white")
        parts += S.deck_plate([(fr, -up), (front, -up), (front, up), (fr, up)], z, .11)
        many += K.guard([(front - .06, -w + .1, z), (front - .06, w - .1, z)])
    if K.light():
        return
    for f in range(1, n - 1):
        z = f * FLOOR
        s = 1 if f % 2 else -1
        for g in (s, -s):
            x = (x0 + 1.0) if f % 2 else (x0 + 4.6)
            parts += S.stairs(x, g * (up + .62), z, FLOOR, 1 if f % 2 else -1, 2.1, .62) if f < n - 1 and d > 1.2 else []
    parts += S.stairs(aft - 1.6, w - .7, 0, FLOOR, 1, 2.2) + S.stairs(aft - 1.6, -w + .7, 0, FLOOR, 1, 2.2)
    for s in (-1, 1):                                                  # pillars under nothing look odd: pipes, trunks and rafts fill the sides
        parts += S.pipes([(fr - .5, s * (up + .10), FLOOR), (fr - .5, s * (up + .10), q["t"] - .6)], .06, 3, .19, "upper", (-1, 0, 0))
        for i in range(2 if q["big"] else 1):
            parts += F.raft((l - 2.6 - 1.7 * i, s * (w - .62), FLOOR + .05), 90, 1.35, .36)
        parts += F.lifebuoy((fr - 2.4, s * up, FLOOR + 1.45), (0, s, 0)) + F.lifebuoy((aft + 2.0, s * w, 1.45), (0, s, 0))
        lamps.append(F.flood(parts, f"flood.deck.{s}", (l + .05, s * (w - .8), FLOOR - .45), (.9, 0, -.5), .4, .3))
        many.append(("hoop", {}, [(x0 - .02, s * (up - .6), FLOOR + 3 * i, math.pi) for i in range(max(1, int((q["t"] - FLOOR) / 3)))]))


def _casing(v, q, parts, many):
    """The engine casing: dark, its top cut back in a slope with an open frame over it, the exhausts standing in the frame."""
    aft, xc, cw, z0, h, t = q["aft"], q["xc"], q["cw"], FLOOR, q["ct"], q["t"]
    x0, x1 = aft + .3, xc - 1.0
    L = x1 - x0
    side = [(x0, z0), (x1, z0), (x1, h - .2), (x0 + .28 * L, h - .2), (x0, h - .28 * L - .4)]
    V, T = arrays(m3.CrossSection([ccw(side)]).extrude(2 * cw).rotate([90, 0, 0]).translate([0, cw, 0]))
    P = part("CASING", "casing", V, T, 30)
    P.mat = "funnel"
    parts.append(P)
    top = h + 3.6
    # the frame round the pipes: panels of dark plate that lean aft, open between
    lean = lambda x, z: x - .20 * (z - h + .3)                          # noqa: E731
    for s in (-1, 1):
        y = s * (cw - .05)
        parts.append(K.side("STACK FRAME", "funnel", [(lean(x1, h - .3), h - .3), (lean(x1, top), top), (lean(x0 + .9, top), top), (lean(x0 + .9, h - .3) + .9, h - .3), (lean(x0 + 1.5, h) + .9, h + .9), (lean(x0 + 1.6, top - 1.0), top - 1.0), (lean(x1 - .5, top - 1.0), top - 1.0), (lean(x1 - .7, h), h - .3)], *sorted((y, y - s * .16))))
    parts += [PL.slab("STACK FRAME", "funnel", lean(x, top) - .10, lean(x, top) + .10, -cw + .2, cw - .2, top - .30, top, .02) for x in (x0 + 1.0, x1 - .15)]
    if K.light():
        return
    band = [PL.slab("CASING BAND", "band", x0 + .28 * L, x1 + .03, s * cw - .03, s * cw + .03, h - 1.7, h - 1.1, .01) for s in (-1, 1)]
    parts += band
    r = min(.42, .11 * cw + .06)
    for i, (x, y, k) in enumerate(((.34, -.55, 1), (.34, .55, 1), (.62, -.42, .8), (.62, .42, .8), (.80, 0, .55), (.50, 0, .7))):
        a, b = E([x0 + x * L + .5, y * cw, h - .3]), E([lean(x0 + x * L + .5, top + 1.1) + .2, y * cw, top + (1.1 if k > .6 else .4)])
        c = b + E([-1.05 * k, 0, .55 * k])
        path = D.bend([a, b, c], .6 * k, 6)
        parts += [PL.tube("EXHAUST", "steel" if k > .6 else "black", path, r * k, 8 if K.light() else 22, caps=False), PL.tube("EXHAUST INSIDE", "dark", [E(path[-1]) + (E(path[-2]) - E(path[-1])) * .5, E(path[-1])], r * k * .92, 18), PL.tube("EXHAUST RIM", "steel", [c + (b - c) * .12, c], r * k * 1.07, 22, caps=False)]
    parts += [PL.slab("STACK DECK", "gear", x0 + .3 * L, x1 - .1, -cw + .1, cw - .1, h - .21, h - .15, 0)]
    for s in (-1, 1):                                                  # louvres, a ladder, ribs: a casing is all air intakes
        for i, x in enumerate(np.linspace(x0 + 1.2, x1 - 1.1, 3 if L > 4 else 2)[:1 if PL.plain() else 3]):
            for f in range(1, q["n"] - 1):
                parts += F.louvre((x, s * (cw + .02), f * FLOOR + .8), 1.15 if L > 4 else .8, 1.5, 90 * s, 4 if PL.plain() else 7, "funnel")
        parts += [PL.tube("CASING RIB", "funnel", [(x0 + .02, s * cw, z), (x1, s * cw, z)], .05, 4) for z in np.arange(z0 + FLOOR, h - .28 * L - .4, FLOOR)]
    parts += F.louvre((x0 - .02, 0, z0 + 3.4), 1.7, 1.8, 180, 9, "funnel")
    many += [("hoop", {}, [(x0 - .02, .62 * cw, z0 + 3 * i, math.pi) for i in range(int((h - .28 * L - .4 - z0) / 3))]), ("door", {}, [(x0 - .02, -.5 * cw, z0, math.pi)])]
    # beside it on the first deck: fans, boxes, a tank
    w = q["w"]
    if w - cw > 3.2:
        y = (w + cw) / 2
        many += [("fan", {"wide": 1.3, "high": 1.9}, [(x, s * y, FLOOR, .0) for s in (-1, 1) for x in (x0 + 1.4, x0 + 3.4)[:2 if L > 4.5 else 1]])]
        parts += [PL.rbox("DECK BOX", "upper", (1.5, 1.1, 1.1), (x0 + .2 + L * .86, s * y, FLOOR + .55), .04, 1) for s in (-1, 1)]


def _wings(v, q, parts, many, lamps):
    """The bridge's deck, wings to the full beam under it, sidelights at their ends."""
    t, up, r, fr, x1, x0 = q["t"], q["up"], q["reach"], q["front"], q["x1"], q["xc"] - 1.2
    a, b = x1 - 4.6, x1 - .9
    P = [(x0, -up), (a, -up), (a, -r), (b, -r), (b, -up), (x1 + 1.1, -.62 * q["hb"]), (x1 + 1.1, .62 * q["hb"]), (b, up), (b, r), (a, r), (a, up), (x0, up)]
    parts += S.deck_plate(P, t, .30)
    for s in (-1, 1):
        parts += S.parapet([(a + .05, s * (up + .1)), (a + .05, s * (r - .05)), (b - .05, s * (r - .05)), (b - .05, s * (up + .05))], t)
        for x in (a + .12, b - .12):
            V, T = arrays(m3.CrossSection([ccw([(s * p, z) for p, z in ((up - .05, t - .26), (r - .1, t - .26), (r - .1, t - .5), (up - .05, t - 1.5))])]).extrude(.10).rotate([90, 0, 90]).translate([x - .05, 0, 0]))
            parts.append(part("WING GIRDER", "upper", V, T, 30))
        many += K.guard([(x0 + .1, s * (up - .1), t), (a - .1, s * (up - .1), t)]) + K.guard([(b + .2, s * (up - .2), t), (x1 + 1.0, s * .62 * q["hb"], t)])
        at = (b - .3, s * (r + .02), t + .62)
        lamps.append(F.nav(parts, "side.L" if s > 0 else "side.R", "side_red" if s > 0 else "side_green", (at[0], s * (r + .26), at[2]), d=.24, h=.30, board=True))
        parts.append(PL.slab("LAMP ARM", "upper", at[0] - .3, at[0] + .3, *sorted((s * (r - .05), s * (r + .42))), at[2] - .22, at[2] - .16, 0))
        if not K.light():
            parts += SB.wing_desk(b - 1.2, s * (r - .9), s, t)
            lamps.append(F.flood(parts, f"flood.wing.{s}", (b + .12, s * (r - .7), t + .9), (.6, s * .3, -.7), .45, .35))
    many += K.guard([(x0 + .1, -up + .1, t), (x0 + .1, up - .1, t)]) + K.guard([(x1 + 1.0, -.62 * q["hb"], t), (x1 + 1.0, .62 * q["hb"], t)])


BOAT = 7.2
SLOPE = math.radians(34)


def _boat(v, q, parts, many, moves):
    """The boat that slides off over the stern, on its slide from the first deck; a frame that takes it back on board."""
    x0, y = -q["l"], 0.0
    u, w = E([-math.cos(SLOPE), 0, -math.sin(SLOPE)]), E([-math.sin(SLOPE), 0, math.cos(SLOPE)])
    O = E([q["aft"] - 2.75, y, FLOOR + 2.1])
    if K.light():
        parts.append(D.beam("LIFEBOAT", "orange", O - u * 3.4 + w * 1.2, O + u * 3.4 + w * 1.2, 2.3, 2.2, (0, 1, 0), "lifeboat"))
    else:
        got = LB.boat(BOAT, node="lifeboat", number=1, people=26)
        base = min(float(p.V[:, 2].min()) for p in got)
        parts += [p.moved(np.stack([u, [0, -1.0, 0], w], 1), O - w * base, node="lifeboat") for p in got]
        for s in (-1, 1):
            o = E([0, s * .85, 0])
            p, z = O + u * 4.0 - w * .26 + o, O - u * 4.3 - w * .26 + o
            parts.append(D.beam("SLIDE BEAM", "white", p, z, .22, .34, (0, 1, 0)))
            for d in (-3.4, -.6, 1.9):
                c = O + u * d - w * .4 + o
                foot = 0.0 if c[0] < q["aft"] - 1.0 else FLOOR
                parts.append(PL.tube("SLIDE LEG", "white", [c, (c[0], c[1], foot)], .10, 10))
            parts.append(PL.tube("SLIDE STAY", "white", [O + u * 1.9 - w * .4 + o, (float((O - u * .6)[0]), s * .85, .1)], .07, 6))
            # the frame that lifts it back
            f = O + u * 3.0
            parts += [D.beam("BOAT FRAME", "white", (f[0], s * 1.95, 0), (f[0] - .9, s * 1.75, 7.9), .26, .30, (1, 0, 0)), PL.cyl("BOAT FRAME PIN", "steel", (f[0], s * 1.75, .30), (f[0], s * 2.15, .30), .12, 12)]
            parts += [PL.tube("BOAT FRAME RAM", "chrome", [(f[0] + 1.9, s * 1.95, .3), (f[0] - .35, s * 1.86, 3.3)], .06, 8), PL.cyl("BOAT FRAME RAM", "gear", (f[0] + 1.9, s * 1.95, .3), (f[0] + .9, s * 1.91, 1.63), .10, 12)]
        f = O + u * 3.0
        parts += [D.beam("BOAT FRAME", "white", (f[0] - .9, -1.9, 7.9), (f[0] - .9, 1.9, 7.9), .28, .34, (1, 0, 0)), PL.tube("BOAT FALL", "steel", [(f[0] - .9, 0, 7.8), (f[0] - .9, 0, 6.6)], .02, 5), PL.rbox("HOIST BLOCK", "yellow", (.3, .24, .4), (f[0] - .9, 0, 6.5), .04, 1)]
        parts += [PL.tube("SLIDE TIE", "white", [O + u * d - w * .3 + E([0, -.85, 0]), O + u * d - w * .3 + E([0, .85, 0])], .07, 6) for d in (-4.1, -1.6, 1.0, 3.8)]
        # a landing beside its door
        z = FLOOR + 2.9
        p = O - u * 3.3
        parts += [PL.slab("BOAT LANDING", "gear", p[0] - 1.2, p[0] + .5, 1.35, 2.3, z - .06, z, 0), *[PL.tube("BOAT LANDING LEG", "white", [(x, yy, FLOOR), (x, yy, z)], .05, 6) for x in (p[0] - 1.1, p[0] + .4) for yy in (1.45, 2.2)]]
        many += K.guard([(p[0] - 1.15, 2.26, z), (p[0] + .45, 2.26, z)])
        parts += S.stairs(p[0] + .5 + 2.2, 1.85, FLOOR, 2.9, -1, 2.2, .7) if q["cw"] < 1.4 else [PL.tube("LADDER CHEEK", "white", [(p[0] - .3 + g, 2.32, FLOOR), (p[0] - .3 + g, 2.32, z)], .025, 5) for g in (0, .4)] + [PL.tube("LADDER RUNG", "white", [(p[0] - .3, 2.32, FLOOR + h), (p[0] + .1, 2.32, FLOOR + h)], .014, 4) for h in np.arange(.3, 2.9, .3)]
    moves["lifeboat"] = Move(tuple(O), tuple(u), "slide", 0, 34, title="Lifeboat")
    del x0


def _aft_deck(v, q, parts, many):
    """Two winches with their drums, bollards, fairleads at the stern."""
    k = min(.62 if q["big"] else .5, (q["w"] - 3.0) / 8.4)
    x = q["aft"] - 1.9 * k - .5
    for s in (1, -1):
        reels = []
        g = HG.drum_winch((x, 3.0 + 2.2 * k, 0), k, 2, 0, reels=reels)
        many.append(("rope_drum", {"size": round(k * 20) / 20}, [(a, s * b, c, .0) for a, b, c in reels]))
        parts += g if s > 0 else [p.mirrored() for p in g]
    many.append(("bitts", {"high": .8}, [(-q["l"] + 1.3, s * y, 0, math.pi / 2) for s in (-1, 1) for y in (3.4, .72 * q["w"])]))
    parts += [PL.cyl("ROLLER", "steel", (-q["l"] + .55, s * y, .1), (-q["l"] + .55, s * y, .75), .16, 14) for s in (-1, 1) for y in (4.6, 5.2)]


def _rooms(v):
    q = plan(v)
    l, w, t, up, r, x1, xc, aft, cw = (q[a] for a in ("l", "w", "t", "up", "reach", "x1", "xc", "aft", "cw"))
    hb = q["hb"] + 1.95
    return ((aft - 1.0, l + .45, -w - .35, w + .35, 0, FLOOR + 1.2), (-l, aft - 1.0, -w + .1, w - .1, 0, 1.9), (-l, aft + 4.6, -2.6, 2.6, 0, 9.4), (aft - 1.9, aft, -w, w, 1.05, FLOOR + 1.2), (xc - 1.3, l, -w - .1, w + .1, FLOOR, t), (aft + .2, xc - 1.0, -cw - .3, cw + .3, FLOOR, q["ct"]),
            (aft - 1.8, xc + .3, -cw, cw, q["ct"] - 1.2, q["ct"] + 5.6), (xc - 1.3, x1 + 1.25, -r - .55, r + .55, t - 1.5, t + 1.9), (q["x0"] - 1.25, x1 + 2.2, -hb, hb, t, total(v) - .03), *((q["x0"] - 1.25, x1 + 2.2, *sorted((s * hb, s * (hb - 1.6))), t, total(v) + 2.0) for s in (-1, 1)),
            (x1 - 2.2, x1 + 2.2, -hb, hb, t, total(v) + 2.0), (q["x0"] - .8, q["x0"] + .3, -hb, hb, t, total(v) + 1.4))


MODULE = House("dredge_house", "House at the stern, bridge over the hopper", _make, normal=1.5, places=("aft",), ships=(60, 240), share=.8, weight=0, asks=("beam",), rooms=_rooms, size=lambda v: (v.long, v.wide, total(v)),
               roof=lambda v: (plan(v)["x0"] + .35, plan(v)["x1"] - 2.35, plan(v)["hb"] - .5, total(v) - .02), eye=lambda v: (plan(v)["x1"], plan(v)["t"] + 1.8), high=lambda v: .42 * total(v), mass=lambda v: .085 * v.long * v.wide * total(v) + 40,
               fields=(Number("floors", "Floors with the bridge", 3, 7, 1, "", True, G), Number("wide", "Breadth", 9, 40, .1, "m", True, G), Number("long", "Length", 13, 34, .1, "m", True, G), HH.PANES),
               auto={"floors": lambda f: 4 if f["beam"] < 21 else 5 if f["beam"] < 25 else 6, "wide": lambda f: min(f["wide"], .82 * f["beam"]), "long": lambda f: float(np.clip(f["beam"] * .98, 18.4, 27))})
MAST = replace(HG.MAST, id="radar_mast", label="Lattice mast with radars", ships=(60, 240), auto={"high": lambda f: float(np.clip(.050 * f["length"], 5.5, 11))})
MODULES = (MODULE, MAST)
