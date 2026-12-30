"""A large yard (task 0900a, round 2): the building dock under its portal crane, and the slipway across with many rails. Sizes: ``tasks/0900/REF-yard.md`` part 4."""
from __future__ import annotations

import math

import numpy as np

from . import carry as C
from . import detail as D
from . import kit as S
from .cranes import flat
from .dry_dock import dry_dock
from .slipways import haul, lug_block, size
from .spec import Field, Kind, Rest, rotation

CRANES = ((300, 80), (600, 105), (800, 120), (1000, 140), (1500, 165), (2000, 210))   # t it lifts, m between its rails at most


def goliath(b, name, x, y0, y1, high, cap, run, words="", low=(-6.0, -6.0)):
    """The portal crane over a dock: rails along x at y0 (the stiff leg) and y1 (the hinged one); ``high`` = under its girder. Names: ``<name>``,
    ``<name> trolley 1 / 2``, ``<name> hook 1 / 2``."""
    span, k = y1 - y0, min(1.0, .45 + cap / 2700)
    h, w = span * .052 + 2.0 * k, 5.0 + 3.5 * k                                      # the girder
    foot = high * .30 + 4                                                            # half the legs' stance along the rails
    zb = 3.6 + 1.2 * k                                                               # the sill over the wheels
    zg = high + h / 2
    ov = 5.0 + 3 * k
    G = []
    for q in (1, -1):                                                                # two girders side by side, trolleys on top
        y = q * w / 2
        o = [(y - 1.1 * k, high), (y + 1.1 * k, high), (y + 1.3 * k, high + h), (y - 1.3 * k, high + h)]
        G += [S.K.plate("GIRDER", "gol", o, S.SIDE, y0 - ov, y1 + ov).moved(), S.on("GIRDER WALK", "grey", y - 1.35 * k, y + 1.35 * k, y0 - ov, y1 + ov, high + h, high + h + .04), S.on("GIRDER RAIL", "rail_steel", y - .08, y + .08, y0 - ov + 1, y1 + ov - 1, high + h + .04, high + h + .20),
              S.handrail([(y + q * 1.3 * k, y0 - ov + .2, high + h + .04), (y + q * 1.3 * k, y1 + ov - .2, high + h + .04)], step=6.0)]
        if not S.light():
            G.append(S.join([S.box("GIRDER RIB", "gol", (.14, .12, h - .4), (y + q * 1.24 * k, v, zg)) for v in np.arange(y0 - ov + 2, y1 + ov, 4.2)], "GIRDER RIBS"))
    G += [S.on("GIRDER END", "gol", -w / 2, w / 2, v - .6, v + .6, high + .3, high + h * .8) for v in (y0 - ov + .8, y1 + ov - .8)]
    # the stiff leg: broad under the girder; the hinged one: an A of two pipes with a pin on top
    for q in (1, -1):
        for d in (-1.6 * k, 1.6 * k):
            G.append(S.bar("STIFF LEG", "gol", (q * foot, y0, zb), (q * w * .42, y0 + d + 1.2 * k, high + .1), 1.5 * k + .5, 1.7 * k + .5))
        G += [S.rod("HINGED LEG", "gol", (q * foot, y1, zb), (q * w * .20, y1, high - 1.6 * k), .75 * k + .25, 20), S.rod("LEG TIE", "gol", (q * foot * .56, y1, zb + (high - zb) * .46), (-q * foot * .56, y1, zb + (high - zb) * .46), .40 * k, 14) if q > 0 else S.rod("LEG TIE", "gol", (q * foot * .80, y1, zb + (high - zb) * .22), (-q * foot * .80, y1, zb + (high - zb) * .22), .40 * k, 14)]
        G.append(S.bar("LEG CROSS", "gol", (q * foot * .60, y0, zb + (high - zb) * .42), (-q * foot * .60, y0, zb + (high - zb) * .42), 1.0 * k, 1.1 * k) if q > 0 else S.bar("LEG CROSS", "gol", (q * foot * .82, y0, zb + (high - zb) * .19), (-q * foot * .82, y0, zb + (high - zb) * .19), 1.0 * k, 1.1 * k))
    G += [S.disc("HINGE", "steel", (0, y1, high - .9 * k), .55 * k, w * .8, "x", 26), S.box("HINGE HEAD", "gol", (w * .8, 1.6 * k, 1.1 * k), (0, y1, high - .5 * k), .06), S.box("HINGE FOOT", "gol", (w * .55, 1.3 * k, 1.4 * k), (0, y1, high - 1.7 * k), .06)]
    G += [S.bar("SILL", "gol", (-foot - 2, y, zb), (foot + 2, y, zb), 1.5 * k + .4, 1.5 * k + .4) for y in (y0, y1)]
    # the lift and the stairs up the stiff leg, the electric house on its sill
    G += [q.moved(rotation((0, 0, 1), 90), (foot * .1, y0 - 2.6 * k, zb + 1)) for q in S.house(3.6, 6.5, 3.2, "white", windows=2)] + [S.on("HOUSE FLOOR", "grey", foot * .1 - 3.8, foot * .1 + 3.8, y0 - 2.6 * k - 2.2, y0, zb + .85, zb + 1)]
    G += [S.lattice("LIFT SHAFT", "galvanised", (foot * .72, y0 - 1.6 * k, zb + 1), (w * .42, y0 - 1.6 * k, high + .6), 1.5, 1.5, .06, .035, max(6, round(high / 4)))]
    G += [S.ladder((-foot * .97, y0 - 1.3 * k, zb + .6), (-w * .46, y0 - 1.3 * k, high), .5, "yellow", (0, 1))]
    b.put(b.piece("portal crane", lambda: flat(G)), (x, 0, 0), 0, name)
    # its running gear: rockers over rows of wheels
    R = .36 + .14 * k
    wh = b.piece("portal wheel", lambda: S.rail_wheel(R, .20))
    bog = b.piece("portal bogie", lambda: [S.K.plate("BOGIE", "gol", [(-1.5, R * .9), (1.5, R * .9), (1.5, R * 2.0), (.35, R * 3.0), (-.35, R * 3.0), (-1.5, R * 2.0)], S.SIDE, -.30, .30, .03), S.disc("BOGIE PIN", "steel", (0, 0, R * 2.6), .16, .86), S.box("BOGIE MOTOR", "blue", (.6, .5, .42), (.75, .55, R * 1.5), .05), *(S.disc("AXLE CAP", "steel", (d * R * 1.25, 0, R), R * .28, .72, "y", 16) for d in (1, -1))])
    rock = b.piece("portal rocker", lambda: [S.K.plate("ROCKER", "gol", [(-3.0, R * 2.5), (3.0, R * 2.5), (3.0, R * 3.2), (.6, zb - .3), (-.6, zb - .3), (-3.0, R * 3.2)], S.SIDE, -.42, .42, .04)])
    for y in (y0, y1):
        for q in (1, -1):
            b.put(rock, (x + q * (foot - .4), y, 0), 0, name)
            for d in (-2.3, 2.3) if cap < 900 else (-2.6, 0, 2.6):
                xx = x + q * (foot - .4) + d * 1.0
                b.put(bog, (xx, y, 0), 0 if y == y0 else 180, name)
                for e in (1, -1):
                    b.put(wh, (xx + e * R * 1.25, y, R), 0, name)
            b.put(b.piece("portal buffer", lambda: [S.disc("BUFFER", "rubber", (0, 0, 0), .24, .5, "x", 20), S.box("BUFFER BOX", "red", (.8, .7, .8), (-.6, 0, 0), .04)]), (x + q * (foot + 3.4), y, 1.25), 0 if q > 0 else 180, name)
    if not S.light():
        for q in (1, -1):
            f = (q * (w / 2 + 1.32 * k), (y0 + y1) / 2, zg)
            b.add([p.moved(t=(x, 0, 0)) for p in D.text(words or f"SWL {cap:,} T".replace(",", " "), h * .56, f, (q, 0, 0), mat="white")], node=name)
        for v in np.arange(6):                                                       # red lamps on top
            b.small("warning lamp", lambda: [S.rod("LAMP ROD", "galvanised", (0, 0, -1.17), (0, 0, .7), .03, 6), S.disc("WARNING LAMP", "red", (0, 0, .8), .12, .24, "z", 12)], (x + w * .5 + 1.22 * k, y0 + .4 + (span - .8) * v / 5, high + h + 1.2), 0, name)
        n = 14                                                                      # the cables of the trolleys hang in loops under the girder
        P = [(x - w / 2 - 1.5 * k, y0 + 4 + (i + f) * (span * .5) / n, high - .3 - 2.6 * 4 * f * (1 - f)) for i in range(n) for f in np.linspace(0, 1, 7)[:6]]
        b.add([S.tube("FESTOON", "black", [(px, py + d, pz) for px, py, pz in P], .045, 6) for d in (0, .12)], S.bar("FESTOON RAIL", "galvanised", (x - w / 2 - 1.5 * k, y0 + 3, high - .1), (x - w / 2 - 1.5 * k, y1 - 3, high - .1), .10, .14), [S.bar("RAIL BRACKET", "galvanised", (x - w / 2 - 1.0 * k, v, high + .04), (x - w / 2 - 1.5 * k, v, high - .06), .08, .10) for v in np.arange(y0 + 5, y1 - 3, 6.0)], node=name)
    # two trolleys with a hoist each
    ys = (y0 + span * .30, y0 + span * .52)
    zh = high * .62
    zt = high + h + .20
    T = b.piece("portal trolley", lambda: flat([S.bar("TROLLEY FRAME", "yellow", (-w / 2 - .6, d * 3.0, 1.1), (w / 2 + .6, d * 3.0, 1.1), .7, .9) for d in (1, -1)] + [S.bar("TROLLEY SIDE", "yellow", (d * w * .5, -3.2, 1.1), (d * w * .5, 3.2, 1.1), .6, .8) for d in (1, -1)] + [[q.moved(t=(d * w / 2, e * 2.6, .36)) for q in S.rail_wheel(.36, .16)[:1]] for d in (1, -1) for e in (1, -1)]
                                                + [S.rbox("HOIST HOUSE", "white", (w * .9, 5.6, 2.9), (0, 0, 2.95), .1, 2), S.box("HOIST ROOF", "grey", (w * .96, 6.0, .14), (0, 0, 4.46)), S.handrail([(-w / 2, -3.3, 1.5), (w / 2, -3.3, 1.5), (w / 2, 3.3, 1.5), (-w / 2, 3.3, 1.5)], closed=True), *(S.box("LOUVRE", "dark", (.02, 1.1, 1.2), (d * w * .455, e * 1.5, 3.0)) for d in (1, -1) for e in (1, -1))]))
    hk = b.piece("portal hook", lambda: flat([S.tackle(.55 + .3 * k, 3, "yellow"), S.revolve("HOOK SHANK", "steel", [(0, 0), (.20, 0), (.20, .9), (0, .9)], 18, "z").moved(t=(0, 0, -1.9 - .5 * k)), [S.tube("RAMS HOOK", "yellow", [(0, 0, -1.9 - .5 * k), (q * .22, 0, -2.4 - .5 * k), (q * .75, 0, -2.6 - .5 * k), (q * .95, 0, -2.1 - .5 * k), (q * .85, 0, -1.8 - .5 * k)], .17, 12, spline=4) for q in (1, -1)]]))
    for i, y in enumerate(ys):
        tn, hn = f"{name} trolley {i + 1}", f"{name} hook {i + 1}"
        b.put(T, (x, y, zt), 0, tn)
        e = 1 if i == 0 else -1                                                     # stops with rubber buffers on the corners that face each other keep the houses apart
        for d in (1, -1):
            b.add(S.box("TROLLEY STOP", "red", (.30, .56, .30), (x + d * w * .42, y + e * 3.92, zt + 1.1), .02), S.disc("STOP BUFFER", "rubber", (x + d * w * .42, y + e * 4.30, zt + 1.1), .125, .22, "y", 20), S.box("WARNING PANEL", "amber", (.5, .03, .3), (x + d * w * .42, y + e * 3.66, zt + 1.75), .005), S.box("PANEL ARM", "yellow", (.05, .05, .4), (x + d * w * .42, y + e * 3.70, zt + 1.42)), node=tn)
        b.put(hk, (x, y, zh), 0, hn)
        rs = .55 + .3 * k                                                           # two falls to each of the block's wheels
        dy_ = (.055 + rs * .12) * 1.35
        for dx in (-rs * .93, rs * .93):
            for dy in (-1, 0, 1):
                b.rope("hoist rope", (x + dx, y + dy * dy_, zt + 1), (x + dx, y + dy * dy_, zh), tn, hn, .024)
    b.control(name, name.capitalize() + " along", run[0], run[1], 0.0, "m", .5)
    b.move(name, name, axis=(1, 0, 0))
    for i, y in enumerate(ys):
        tn, hn = f"{name} trolley {i + 1}", f"{name} hook {i + 1}"
        b.control(tn, f"Trolley {i + 1}", y0 + 4 - y if i == 0 else sum(ys) / 2 + 4.45 - y, sum(ys) / 2 - 4.45 - y if i == 0 else y1 - 4 - y, 0.0, "m", .4)
        b.control(hn, f"Hook {i + 1}", low[i], high - zh - 3.5, 0.0, "m", .15)
        b.move(tn, tn, axis=(0, 1, 0), on=name)
        b.move(hn, hn, on=tn)
    return zh, ys


def section(l, w, h, seed=1, deck=True):
    """A piece of a ship as the hall delivers it: a double bottom's cells or a side with its frames, painted in primer."""
    m = "primer"
    t = .05
    out = [S.box("SECTION PLATE", m, (l, w, t), (0, 0, t / 2)), S.box("SECTION PLATE", m, (l, w, t), (0, 0, h - t / 2)) if deck else S.box("SECTION SIDE", m, (l, t, h), (0, w / 2 - t / 2, h / 2))]
    n, q = max(3, round(l / 2.6)), max(2, round(w / 3.2))
    out.append(S.join([S.box("FRAME", m, (t, w - .1, h - 2 * t), (-l / 2 + .1 + i * (l - .2) / n, 0, h / 2)) for i in range(n + 1)] + [S.box("GIRDER", m, (l - .06, t, h - 2 * t), (0, -w / 2 + .1 + j * (w - .2) / q, h / 2)) for j in range(q + 1)], "SECTION WEBS"))
    if not S.light():
        out.append(S.join([S.box("STIFFENER", m, (l - .1, .03, .28), (0, -w / 2 + (j + .5) * w / (q * 4), h + .13)) for j in range(q * 4)], "STIFFENERS"))
        out.append(S.join([S.box("LIFT LUG", "yellow", (.7, .08, .8), (sx * l * .34, sy * w * .36, h + .38)) for sx in (1, -1) for sy in (1, -1)], "LIFT LUGS"))
        out += D.text(f"{100 + seed * 13}", min(1.6, h * .5), (-l / 2 - .03 + .1, 0, h * .5), (-1, 0, 0))
        out += [S.bar("SHORE", "yellow", (x, y, h + .2), (x, y, h + 1.3), .06, .06, up=(1, 0, 0)) for x in (-l / 2 + .2, l / 2 - .2) for y in np.linspace(-w / 2 + .2, w / 2 - .2, 5)]
        out += [S.rod("EDGE WIRE", "rope_wire", (x, -w / 2 + .2, h + 1.25), (x, w / 2 - .2, h + 1.25), .018, 5) for x in (-l / 2 + .2, l / 2 - .2)]
    return out


def building_dock(b, boat, s):
    """The dock itself is the dry dock's; the portal crane spans it and the ground beside, where the sections wait."""
    k = size(boat.weight)
    s2 = dict(s, gate="floating", walls="plain", crane="none")
    b.building = True
    dry_dock(b, boat, s2)
    yt = b.facts["entrance"] / 2 + .2
    side = max(30.0, boat.wide * .95)                                                # the lay-down ground beside
    y0, y1 = -yt - 8.5, yt + side + 6
    span = y1 - y0
    cap = float(s["lifts"]) if s["lifts"] != "auto" else next((c for c, g in CRANES if span <= g and c >= boat.weight / 45), 2000)
    floor = b.facts["floor_level"]
    keel = b.rest.at[2] + boat.bottom
    high = round(max(38.0, keel + (boat.top - boat.bottom) + 16 + 6 * k), 0)
    x0 = -b.facts["floor"][0] / 2
    xe = -x0
    xc = -boat.length * .12
    foot, zh = high * .30 + 4, high * .62
    kc = min(1.0, .45 + int(cap) / 2700)
    zs = zh - 6.5 - 2 * kc - 4.6                                                     # under the section on the hooks
    zh, ys = goliath(b, "portal crane", xc, y0, y1, high, int(cap), (x0 + 2.2 + foot + 4.7 - xc, xe + 42.8 - foot - 4.7 - xc), low=(boat.top + b.rest.at[2] + 4.5 - high * .62, .85 - zs))
    for y in (y0, y1):
        S.rails(b, (x0 + 1, y, -.15), (xe + 44, y, -.15), .15, pad=0)
        b.add([S.on("RAIL TRENCH", "dark", x0 + 1, xe + 44, y + q * .28 - .10, y + q * .28 + .10, 0, .006) for q in (1, -1)], node="ground")
        b.add([S.box("END STOP", "red", (1.0, .9, 2.0), (x, y, 1.0), .05) for x in (x0 + 1.4, xe + 43.6)], node="ground")
    # sections on the ground beside, one on the hooks
    dice = np.random.default_rng(4)
    l, w = min(16.0, 8 + 8 * k), min(side * .42, 7 + 8 * k)
    A = [(b.piece(f"section {i}", lambda i=i: section(l * f, w * g, h, i + 1, i != 1)), l * f) for i, (f, g, h) in enumerate(((1, 1, 2.2), (.8, .9, 4.6), (1.1, .8, 1.8)))]
    lay = yt + 4.5 + w * .55, yt + 4.5 + w * 1.75
    stool = b.piece("section stool", lambda: [S.bar("STOOL TOP", "rust", (0, -.7, 1.1), (0, .7, 1.1), .3, .3), *(S.bar("STOOL LEG", "rust", (0, q * .5, 1.0), (q * .0, q * .75, 0), .2, .2, up=(1, 0, 0)) for q in (1, -1)), S.bar("STOOL FOOT", "rust", (0, -.9, .06), (0, .9, .06), .3, .12)])
    x, i = x0 + 30, 0
    while x < xe - 6 and b.ground:
        for y in lay:
            key, ll = A[int(dice.integers(3))]
            if (abs(x - xc) > l * 1.3 or y < lay[1] - 1 and ys[1] - y > w * 1.3) and dice.random() < .82:
                b.put(key, (x, y, 1.25), 180 * int(dice.integers(2)), "ground")
                for sx in (-ll * .34, ll * .34):
                    for sy in (-w * .28, w * .28):
                        b.put(stool, (x + sx, y + sy, 0), 0, "ground")
        x += l * 1.1 + 5
        i += 1
    hn = "portal crane hook 2"
    b.put(A[1][0], (xc, ys[1], zs), 0, hn)
    for sx in (1, -1):
        for sy in (1, -1):
            b.rope("lifting wire", (xc, ys[1], zh - 2.4 - .5 * kc), (xc + sx * l * .8 * .34, ys[1] + sy * w * .9 * .36, zs + 4.6 + .7), hn, hn, .035)
    if not S.light() and b.ground:
        for m, xx in enumerate(np.arange(x0 + 14, xe, 40)):
            D.workplace(b, xx, xx + 14, lay[0] - w * .5 - 2.2, 1, every=14, seed=m)
        D.clutter(b, [("mast", xe + 16, y0 - 7, 0), ("mast", x0 + 14, y0 - 7, 0), ("mast", xe + 16, y1 + 7, 180), ("mast", x0 + 14, y1 + 7, 180)])
        b.person("POINTING", (xc + 9, ys[1] - w * .8, 0), 160, outfit="OFFSHORE", look=1)
        b.small("dock sign", lambda: D.sign([f"DOCK 1   {b.facts['floor'][0]:.0f} x {b.facts['floor'][1]:.0f} m", "HELMETS   GLASSES   BOOTS"], 6.5, 1.8, "blue", "white", 3.2, .6), (x0 + 4, yt + 9, 0))
    b.notes.append("She is floated out: water in, gate away, and she swims off her blocks.")
    b.facts.update(portal=int(cap), span=round(span, 1), under_girder=high, sections=True)


# ------------------------------------------------------------------------------------------------ across
def side_slip(b, boat, s):
    """She stands along the shore on many short cradles, each on its own pair of rails; a row of winches lets all of them down together."""
    wet, W, k = b.water, boat.weight, size(boat.weight)
    deg = math.degrees(math.atan(1 / s["slope"]))
    a = math.radians(deg)
    K = boat.keel[0]
    n = max(4, round(K.length / (5.5 + 4.0 * k)) + 1)
    if s["rails"]:
        n = int(s["rails"])
    X = np.linspace(K.x0 + 1.6, K.x1 - 1.6, n) - boat.mid
    step = X[1] - X[0]
    R = .22 + .16 * k
    zr, hb = .14, .55 + .45 * k
    half = boat.beam * .56 + 1.0
    level = s["cradle"] == "level"
    F = np.eye(4)
    F[:3, :3] = rotation((1, 0, 0), -deg)                                            # y runs down the slope
    y0 = -(boat.wide / 2 + 5)
    # a wedge-shaped cradle keeps her upright on the slope
    lift = 2 * half * math.tan(a) if level else 0.0
    zc = .10 + zr + R * 2 + .15 + hb                                                 # the cradle's top at its upper end, square to the slope
    zk = zc + .75 + .15 * k
    pack = .75 + .15 * k                                                             # the blocks on the cradles
    zf = -y0 * math.sin(a) + (zc + lift * .5) * math.cos(a) + pack if level else -y0 * math.sin(a) + zk * math.cos(a)      # her keel's height at rest
    go = (zf + boat.draught - wet + .5) / math.sin(a)                                # so far down until she swims
    down = y0 + go + half + 3
    deep = down * math.sin(a) + wet
    top = half + 5
    x1 = boat.length / 2 + 24
    lo = down + 2
    # ground: the slope over her whole length, the level yard above, quays at both ends
    c, z_ = math.cos(a), math.sin(a)
    yt = y0 - top
    P = lambda y, d=0.0: (y * c + d * z_, -y * z_ + d * c)                             # along the slope, square to it -> y, z              # noqa: E731
    dry = min(lo - 1, max(4.0, -wet / z_ - .5))                                      # wide to here, then only under the rails
    o = [P(yt), P(dry), (P(dry)[0], wet - 5), (P(yt)[0], wet - 5)]
    Zt = P(yt)[1]
    b.add(S.K.plate("SLIP SLOPE", "concrete", o, S.FRONT, -x1, x1), S.K.plate("SLIP FOOT", "concrete", [P(dry - .5), P(lo), P(lo, -1.0), P(dry - .5, -1.0)], S.FRONT, X[0] - 3, X[-1] + 3), node="ground")
    if b.ground:
        b.add(S.on("YARD GROUND", "concrete", -x1, x1, P(yt)[0] - 60, P(yt)[0], wet - 5, Zt), node="ground")
        Q = np.eye(4)
        Q[:3, :3] = rotation((0, 0, 1), -90)
        Q[:3, 3] = (0, P(dry)[0], P(dry)[1])
        with b.tilted(Q):
            for u, v in ((-x1, -X[-1] - 3.2), (-X[0] + 3.2, x1)):
                S.quay_wall(b, 0, u, v, wet - P(dry)[1], step=7, deep=5, fenders="tyre")
    N = "cradle"
    blocks = 0
    g = .9 + .35 * k                                                                 # half a cradle's gauge
    with b.tilted(F):
        for x in X:
            for q in (1, -1):
                b.add(S.on("RAIL BED", "precast", x + q * g - .40, x + q * g + .40, yt + 1, lo - .5, -.02, .10), node="ground")
                S.rails(b, (x + q * g, yt + 1, .10), (x + q * g, lo - .5, .10), zr)
        car = b.piece("cross cradle", lambda: _car(g, half, R, hb, lift, zc - .10 - zr, k))
        wh = b.piece("cross wheel", lambda: [q.moved(rotation((0, 0, 1), 90)) for q in S.rail_wheel(R, .13)])
        for i, x in enumerate(X):
            b.put(car, (x, y0, .10 + zr), 0, N)
            for y in np.linspace(-half + R * 1.6, half - R * 1.6, 4):
                for q in (1, -1):
                    b.put(wh, (x + q * g, y0 + y, .10 + zr + R), 0, f"{N} axle {y:.2f}", flip=q < 0)
            if not S.light():
                b.add(D.text(str(i + 1), hb * .6, (x, y0 + half + .06, zc + lift - hb * .5), (0, 1, 0)), D.text(str(i + 1), hb * .6, (x, y0 - half - .06, zc - hb * .5), (0, -1, 0)), node=N)
    # her blocks stand level (or with the slope) on the cradles
    if level:
        zk_ = float(b_at(F, (0, y0 + 0, zc + lift * .5))[2]) + .75 + .15 * k
        at = np.array([-boat.mid, float(F[:3, :3][1] @ [0, y0, zc + lift * .5]), zk_ - boat.bottom])
        fr = np.eye(4)
    else:
        at = np.array([-boat.mid, y0, zk - boat.bottom])
        fr = F
    with b.tilted(fr):
        for x in X:
            for f in (0, .27, -.27) if len(boat.keel) == 1 else [q.y / boat.beam for q in boat.keel]:
                y = f * boat.beam
                if level:
                    z0 = zk_ - .75 - .15 * k
                else:
                    z0 = zc
                blocks += C.stack(b, boat, at, x, at[1] + y, z0, 1.3 + .4 * k, .9 + .4 * k, N, ("precast", "old_timber"), name="CRADLE BLOCK")
        for x in (X[0], X[-1]):
            for q in (1, -1):
                y = at[1] + q * (half - .3)
                z = zk_ - .75 - .15 * k if level else zc
                b.add(S.rod("GUIDE POLE", "red", (x, y, z), (x, y, z + boat.draught + 3), .08, 12), [S.disc("POLE BAND", "white", (x, y, z + .8 + j), .087, .4, "z", 14) for j in range(int(boat.draught + 2))], node=N)
    with b.tilted(F):
        for y in (-half * .8, half * .8):
            b.add(S.bar("CRADLE TIE", "yellow", (X[0], y0 + y, .10 + zr + R * 1.7), (X[-1], y0 + y, .10 + zr + R * 1.7), .16, .20), node=N)
    way = F[:3, 1]
    b.control("cradle", "Cradles down the slope", 0, go, 0.0, "m", .06)
    b.move(N, "cradle", axis=tuple(way))
    for y in np.linspace(-half + R * 1.6, half - R * 1.6, 4):
        b.move(f"{N} axle {y:.2f}", "cradle", "turn", (-1, 0, 0), tuple(b_at(F, (0, y0 + y, .10 + zr + R))), math.degrees(1 / R), N)
    # the winches: one to each pair of cradles, all on one shaft of cable and one desk
    r = .34 + .30 * k
    yw = P(yt)[0] - 6.5
    fw, dr = b.piece("row winch", lambda: [q.moved(rotation((0, 0, 1), -90)) for q in S.winch_frame(r, .9 + .6 * k, "green")]), b.piece("row drum", lambda: [q.moved(rotation((0, 0, 1), -90)) for q in S.drum(r, .9 + .6 * k, .03, "green")])
    zc_, Rs = Zt + S.winch_high(r), .24 + .2 * k
    rows = X[:-1:2] + step / 2 if n > 5 else X
    for i, x in enumerate(rows):
        b.add(S.on("WINCH SLAB", "precast", x - 2.4 - 1.4 * k, x + 2.0 + 1.2 * k, yw - 2.2, yw + 2.2, Zt - .2, Zt + .14, .03), node="ground")
        b.put(fw, (x + Rs, yw, Zt + .14), 0, "ground")
        b.put(dr, (x + Rs, yw, zc_ + .14), 0, f"winch {i + 1}")
        b.move(f"winch {i + 1}", "cradle", "turn", (-1, 0, 0), (x, yw, zc_ + .14), math.degrees(1 / r) * 2)
        tip = (x, y0 - half - 2.6, .10 + zr + R * 1.7)
        feet = [(q, y0 - half + .1, tip[2]) for q in ((X[2 * i] + g, X[2 * i + 1] - g) if n > 5 else (x - g, x + g))]
        haul(b, F, tip, feet, N, (x + Rs, yw, zc_ + .14 + r * 1.02), (x - Rs, yw + 3.4, Zt + .62), Rs, .022 + .02 * k)
        lug_block(b, (x - Rs, yw + 3.4, Zt), .62, (0, 1))
    b.put(b.piece("winch cabin", lambda: S.house(3.0, 4.2, 2.9, "white", windows=2)), (0 if n > 5 else rows[-1] + 6, yw - 7, Zt), -90, "ground")
    b.rest = Rest(tuple((fr @ [*at, 1])[:3]), 0.0, N, roll=0.0 if level else deg)
    b.grown["ground"] = wet + .12
    if not S.light():
        with b.tilted(F):
            D.workplace(b, X[0], X[-1], y0 - half - 1.6, 1, high=min(8.0, max(2, zk + (boat.top - boat.bottom) * .5)), every=15)
        D.workplace(b, X[0], X[-1], yw + 4.2, 1, z=Zt, every=21, seed=1)
        for x in rows[::2]:
            b.person("STANDING", (x + 2.6 + 1.2 * k, yw + .9, Zt), 90, look=int(abs(x)) % 4)
        D.run_tray(b, (rows[0], yw - 3.0, Zt), (rows[-1], yw - 3.0, Zt))
        D.clutter(b, [("mast", X[0] - 9, yw - 4, 90, Zt), ("mast", X[-1] + 9, yw - 4, 90, Zt), ("wire", rows[0] - 4, yw - 1, 0, Zt), ("skip", rows[-1] + 7, yw, 90, Zt), ("fire", 5, yw - 5, 0, Zt), ("puddle2", 9, yw + 4, 0, Zt), ("weeds2", rows[0] - 6, yw + 3, 0, Zt)])
        b.small("slip sign", lambda: D.sign([f"SLIP 3   {n} RAILS", "KEEP OFF THE ROPES"], 4.0, 1.2, "blue", "white", 2.8, .4), (X[-1] + 6, yw + 5, Zt), 90)
    b.facts.update(slope=f"1:{s['slope']:g}", cradles=n, rails=2 * n, winches=len(rows), blocks=blocks, travel=round(go, 1), apart=round(step, 1), depth=round(deep, 1), load_each=round(W / n), pull=round(W * 9.81 * (math.sin(a) + .02) * 1.2))


def b_at(F, p):
    return (F @ np.array([*p, 1.0]))[:3]


def _car(g, half, R, hb, lift, top, k):
    """One cradle across: two long sides, wheels under them, cross plates; ``lift`` = how much higher its lower end stands, so that its top is level."""
    out = []
    for q in (1, -1):
        o = [(-half, top - hb), (half, top - hb), (half, top + lift), (-half, top)]
        out.append(S.K.plate("CRADLE SIDE", "yellow", o, S.FRONT, q * g - .12, q * g + .12, .01))
        if not S.light():
            for y in np.arange(-half + .6, half, 1.3):
                h = lift * (y + half) / (2 * half)
                out.append(S.box("CRADLE RIB", "yellow", (.12, .02, hb + h - .06), (q * (g + .17), y, top - hb / 2 + h / 2)))
        out += [S.box("WHEEL BOX", "yellow", (.05, R * 1.5, R * 1.3), (q * g + e * .13, y, R * 1.55), .008) for e in (1, -1) for y in np.linspace(-half + R * 1.6, half - R * 1.6, 4)]
    for y in np.linspace(-half + .3, half - .3, max(4, round(half / 1.4))):
        h = lift * (y + half) / (2 * half)
        out.append(S.box("CRADLE CROSS", "yellow", (2 * g, .14, (hb + h) * .7), (0, y, top + h - (hb + h) * .4)))
    out += [S.box("RED END", "red", (2 * g + .5, .06, hb), (0, -half - .02, top - hb / 2)), S.box("RED END", "red", (2 * g + .5, .06, hb), (0, half + .02, top + lift - hb / 2))]
    return out


KINDS = (
    Kind("building_dock", "Building dock with portal crane", "ship", building_dock, (Field("lifts", "The crane lifts", (("auto", "By the ship"), *((str(c), f"{c:,} t".replace(",", " ")) for c, _g in CRANES))),), 90000, 360,
         "Ships are put together in it from sections under a portal crane, then floated out.", 2.0, shortest=40, fin=False),
    Kind("side_slip", "Slipway across, many rails", "ship", side_slip,
         (Field("cradle", "On the slope she stands", (("level", "Upright, on wedge cradles"), ("slope", "Leaning with the slope"))), Field("slope", "Slope, 1 in", lo=8, hi=20, step=1, start=12), Field("rails", "Cradles", lo=4, hi=30, step=1)), 6000, 140,
         "She lies along the shore; a row of winches lets all cradles down together.", 1.8, shortest=18, fin=False),
)
