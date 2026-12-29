"""Slipways (task 0900a): the boat ramp with a cradle and winch, and the ship slipway with its winch house and side berths. Sizes: ``REF-yard.md`` parts 1, 2.

The slope is a frame: x along it (0 = its upper edge at the yard, towards −x down into the water), z square to it."""
from __future__ import annotations

import math

import numpy as np

from . import carry as C
from . import detail as D
from . import kit as S
from .spec import Field, Kind, Rest


def ramp(b, wide, down, deg, water, side, back, mat="concrete", thick=.5, foot=.35):
    """The sloped slab into the water, the yard round it with low walls beside the slope."""
    a = math.radians(deg)
    x1, z1 = -down * math.cos(a), -down * math.sin(a)
    b.add(S.plate("RAMP", mat, [(x1, z1), (0, 0), (0, -thick - 1.0), (x1, z1 - thick)], S.SIDE, -wide / 2, wide / 2, 0.0), node="ground")
    if not b.ground:
        return
    shore = min(-1.5, x1 * .34)                                                      # the land's edge: the rest of the ramp lies out in the water
    h = wide / 2
    b.add(S.land([(0, -side), (back, -side), (back, side), (0, side)], bottom=water - 3.5, mat=mat), node="ground")
    for q in (1, -1):
        y0, y1 = sorted((q * h, q * side))
        b.add(S.land([(shore, y0), (0, y0), (0, y1), (shore, y1)], bottom=water - 3.5, mat=mat), node="ground")
        S.quay_wall(b, shore, y0, y1, water, step=5.0, fenders="tyre")
        b.add(S.on("SLIP WALL", "precast", shore, 0, q * h - .15, q * h + .15, water - 3.0, .16), S.handrail([(shore + .2, q * (h + .1), 0), (0, q * (h + .1), 0)], mat="galvanised"), node="ground")
        b.add(S.plate("RAMP EDGE", "precast", [(x1, z1 - .1), (shore, shore * math.tan(a) - .1), (shore, shore * math.tan(a) + .14), (x1, z1 + .14)], S.SIDE, q * h - .13, q * h + .13), node="ground")


def winch(b, at, r, w, mat="blue", node="ground", drum_node="winch"):
    """A winch with its drum's axis along y; -> where its rope leaves (x, y, z)."""
    zc = S.winch_high(r)
    b.put(b.piece(f"winch frame {r:.2f} {w:.2f}", lambda: S.winch_frame(r, w, mat)), at, 0, node)
    b.put(b.piece(f"drum {r:.2f} {w:.2f}", lambda: S.drum(r, w, max(.012, r * .05), mat)), (at[0], at[1], at[2] + zc), 0, drum_node)
    return at[0] - r * .95, at[1], at[2] + zc


def boat_ramp(b, boat, s):
    wet, w = b.water, boat.weight
    deg = s["slope"]
    a = math.radians(deg)
    railed = s["run"] == "rails"
    k = min(1.0, .4 + w / 30)
    R = .16 + .10 * k if railed else .30 + .14 * k
    rail = .10 if railed else 0.0
    zb = rail + 2 * R * .72 + .02 if railed else R + .16                             # the cradle's beams
    hb = .12 + .10 * k
    zk = zb + hb / 2 + .28                                                          # her keel over the slope
    half = max(.9, boat.beam * .42)
    gauge = half * .86 if railed else half + .22
    wide = max(3.4, round(2 * gauge + 1.6, 1))
    # her place at rest: the whole cradle above the water, near the top
    xs_ = C.spread(boat.x0 + .20 * boat.length - boat.mid, boat.x1 - .26 * boat.length - boat.mid, 3.0)
    x0 = -(boat.length / 2 + .8)                                                    # her middle, at rest at the top of the slope
    deep = boat.draught + zk + .45                                                  # water over the slope under her middle when she floats
    run = (deep + b.water * -1) / math.sin(a) + x0 + boat.length * .12
    down = -x0 + run + boat.length * .62
    F = C.slope(deg)
    at = np.array([x0 - boat.mid, 0.0, zk - boat.bottom])
    ramp(b, wide, down, deg, wet, wide / 2 + 9, 14)
    with b.tilted(F):
        if railed:
            for q in (1, -1):
                S.rails(b, (-down + .3, q * gauge, 0), (0, q * gauge, 0), rail, piece=3.0, pad=.24)
        else:                                                                       # grooves so that nobody slips
            if not S.light():
                g = b.piece(f"groove {wide:.1f}", lambda: S.box("GROOVE", "dark", (.03, wide - .5, .004)))
                for x in np.arange(-down + .4, -.3, .55):
                    b.put(g, (x, 0, .002), 0, "ground")
        N = "cradle"
        X = xs_ + x0
        for q in (1, -1):
            b.add(S.bar("CRADLE SIDE", "blue", (X[0] - .5, q * gauge * (1 if railed else .84), zb), (X[-1] + .5, q * gauge * (1 if railed else .84), zb), .10 + .05 * k, hb), node=N)
        for x in X:
            b.add(S.bar("CRADLE CROSS", "blue", (x, -half - .1, zb), (x, half + .1, zb), .10 + .05 * k, hb * .95), node=N)
        key = b.piece("cradle wheel", (lambda: S.rail_wheel(R * .72, .09)) if railed else (lambda: [S.tyre(R, R * .62)[0].moved(S.rotation((0, 0, 1), 90)), S.disc("HUB", "white", (0, 0, 0), R * .58, R * .3)]))
        for i, x in enumerate((X[0] - .28, X[-1] + .28)):
            for q in (1, -1):
                n = f"cradle wheels {i + 1}"
                z = rail + R * .72 if railed else R
                y = q * gauge
                b.put(key, (x, y, z), 0, n, flip=q < 0)
                b.add(S.disc("AXLE", "steel", (x, y - q * .12, z), R * .16, .30 if railed else .36, "y", 16), node=N)
                b.add(S.box("WHEEL BRACKET", "blue", (.16, .04, max(.08, zb - z + .12)), (x, y - q * (.075 if railed else .20), (zb + z) / 2)), node=N)
        if boat.fin or not C.bunks(b, boat, at, zb + hb / 2, X[0] - .3, X[-1] + .3, N, "blue"):
            C.keel_blocks(b, boat, at, zb + hb / 2, .8, .3, .3, N, ("timber", "timber"))
            C.cradle_posts(b, boat, at, X, zb + hb / 2, half + .05, N, "blue", .28, .04)
        for q in (1, -1):                                                          # guide poles show where the cradle is under water
            b.add(S.rod("GUIDE POLE", "red", (X[0] - .5, q * (half + .12), zb), (X[0] - .5, q * (half + .12), zk + boat.draught + 1.3), .035, 10), node=N)
        b.add(S.bar("TOW BAR", "blue", (X[-1] + .45, -gauge * .8, zb), (X[-1] + .45, gauge * .8, zb), .10, .12), S.box("TOW EYE", "steel", (.16, .03, .16), (X[-1] + .55, 0, zb), .02), node=N)
        eye = b.at((X[-1] + .62, 0, zb))
        travel = run
        c = F[:3, 0]
        rad = R * .72 if railed else R
    r = .10 + .10 * k
    b.control("cradle", "Cradle down the slope", 0, travel, 0.0, "m", .12)
    b.move("cradle", "cradle", "slide", tuple(-c))
    for i, x in enumerate((X[0] - .28, X[-1] + .28)):
        p = (F @ [x, 0, rail + rad if railed else R, 1])[:3]
        b.move(f"cradle wheels {i + 1}", "cradle", "turn", (0, -1, 0), tuple(p), math.degrees(1 / rad), "cradle")
    xw = 3.2
    p = winch(b, (xw, 0, 0), r, .5 + .3 * k)
    b.move("winch", "cradle", "turn", (0, -1, 0), (xw, 0, S.winch_high(r)), math.degrees(1 / r))
    b.rope("winch rope", p, tuple(eye), "", "cradle", .007 + .004 * k)
    b.put(b.piece("cabinet", lambda: S.cabinet(.6, .35, 1.3)), (xw + .3, 1.7 + r * 3, 0), 0, "ground")
    if not S.light():
        with b.tilted(F):
            for x in np.arange(-.6, x0 - boat.length * .2, -3.2):                    # rollers keep the rope off the concrete
                b.small("rope roller", D.rope_roller, (x, 0, .0), 0) if x > x0 + boat.length * .5 + 1.2 else None
            for x in X:
                b.small("cradle bolts", lambda: S.join(S.hexes("CRADLE BOLT", [(d, q * gauge * (1 if railed else .84) + e, hb * .5) for q in (1, -1) for d in (-.03, .03) for e in (-.03, .03)], r=.012, h=.012, mat="galvanised"), "CRADLE BOLTS"), (x, 0, zb), node="cradle")
            for z in np.arange(-.5, wet - boat.draught * .6, -.5):                   # figures on the wall: how deep it is there
                x = z / math.tan(a)
                b.add(D.text(f"{-(z - wet) if z < wet else 0:.1f}", .16, (x / math.cos(a) if abs(x) < down else x, wide / 2 - .16, .35), (0, -1, 0), mat="black"), node="ground") if x > -down + 2 and z < wet + .1 else None
        b.small("ramp sign", lambda: D.sign(["SLIPWAY", f"MAX {math.ceil(w * 1.25)} t"], 1.0, .55, "blue", "white", 1.9), (.6, -wide / 2 - 1.1, 0), 0)
        b.person("OPERATOR", (xw + .3, 1.05 + r * 3, 0), 90, look=1)
        b.person("POINTING", (-1.6, wide / 2 + 1.0, 0), 200, look=3)
        D.clutter(b, [("fire", 5.6, -3.2, 180), ("power", 6.4, 3.6, 0), ("hose", 1.6, 3.4, 0), ("oil", xw + .2, -.5, 0), ("weeds", 1.3, -wide / 2 - .4, 90), ("weeds2", 6, 5.4, 0), ("puddle", .8, 1.3, 70), ("timber", 7.4, -4.6, 95), ("rope", -2.8, -wide / 2 - 1.6, 0)])
    b.rest = Rest(tuple((F @ [*at, 1])[:3]), deg, "cradle")
    b.grown["ground"] = wet + .1
    b.facts.update(slope=f"1:{1 / math.tan(a):.0f}", travel=round(travel, 1), capacity=math.ceil(w * 1.25), depth=round(deep, 2), pull=round(w * 9.81 * (math.sin(a) + .03) * 1.2))


# ------------------------------------------------------------------------------------------------ ships
def bogies(b, boat, at, x, zr, gauge, half, node, k, mat="yellow", blocks=("old_timber", "softwood")):
    """One cradle across the rails at ``x`` with a keel block and two bilge blocks; ``zr`` = the rails' top. -> the wheels' radius."""
    R = .20 + .14 * k
    zb = zr + R * 1.9 + .10
    hb = .34 + .26 * k
    w = 1.0 + .7 * k

    def base():
        out = [S.beam("CRADLE BEAM", mat, (q * w * .36, -half, zb - zr), (q * w * .36, half, zb - zr), hb, .22 + .08 * k, ribs=1.0) for q in (1, -1)]
        out += [S.bar("CRADLE TIE", mat, (-w * .36, y, zb - zr), (w * .36, y, zb - zr), .14, hb * .7) for y in np.linspace(-half + .1, half - .1, 5)]
        for g in gauge:
            out += [S.box("BOGIE FRAME", mat, (w * 1.35, .05, R * 1.5), (0, g + q * .14, R * 1.05), .03) for q in (1, -1)]
            if not S.light():
                out += [S.join(S.hexes("PIN KEEPER", [(q * w * .40 + d * R * .3, g + e * .168, R) for q in (1, -1) for d in (1, -1)], (0, e, 0), .016, .014), "PIN KEEPERS") for e in (1, -1)] + [S.box("RAIL SWEEP", "black", (.03, .16, R * .7), (q * w * .72, g, R * .42)) for q in (1, -1)] + [S.box("SWEEP ARM", mat, (.10, .05, .05), (q * w * .69, g, R * .8)) for q in (1, -1)]
                out += [S.box("SEAT WELD", mat, (w * .74, .40, .025), (0, g, R * 1.7 + .01), .004)]
            out += [S.disc("AXLE PIN", "steel", (q * w * .40, g, R), R * .22, .40, "y", 14) for q in (1, -1)] + [S.box("BOGIE SEAT", mat, (w * .7, .34, max(.05, zb - zr - hb / 2 - R * 1.7)), (0, g, (zb - zr - hb / 2 + R * 1.7) / 2), .02)]
        return out
    b.put(b.piece(f"cradle {half:.1f} {k:.2f} {mat}", base), (x, 0, zr), 0, node)
    if not S.light():                                                               # each has its number and what it carries painted on
        nr = b.count = getattr(b, "count", 0) + 1
        for q in (1, -1):
            b.add(S.box("RED END", "red", (w * .72 + .34, .05, hb * 1.02), (x, q * (half + .02), zb), .01), D.text(str(nr), hb * .62, (x, q * (half + .046), zb), (0, q, 0)), node=node)
            b.small(f"cradle stripe {k:.2f}", lambda: [S.box("HAZARD BAND", "black", (.004, .13, hb * .96), (0, i * .26, 0)) for i in range(3)], (x + w * .36 + .115 + .04 * k, q * (half - .55) - .26, zb), 0, node)
    wh = b.piece(f"bogie wheel {R:.2f}", lambda: S.rail_wheel(R, .13))
    for g in gauge:
        for q in (1, -1):
            b.put(wh, (x + q * w * .40, g, zr + R), 0, node, flip=g < 0)
    top = zb + hb / 2
    n = sum(C.stack(b, boat, at, x, q.y + at[1], top, w * .8, .7 + .5 * k, node, blocks) for q in boat.keel)
    if len(boat.keel) == 1:
        y = min(half - .4, max(boat.flat(x - at[0]) * .74, .26 * boat.beam))
        for q in (1, -1):
            n += C.stack(b, boat, at, x, q * y, top, w * .7, .7 + .3 * k, node, blocks, name="BILGE BLOCK")
    return R, top, n


def cradle_high(k):
    """From the rails' top to a cradle's top, and to her keel."""
    R = .20 + .14 * k
    t = R * 1.9 + .10 + (.34 + .26 * k) / 2
    return t, t + .62


def tracks(beam, weight):
    """Where the rails lie: two, three or four lines."""
    n = 2 if weight < 400 else 3 if weight < 1500 else 4
    return tuple(np.linspace(-1, 1, n) * beam * (.30 if n == 2 else .36))


def size(weight):
    """0 … 1 from 50 t to 20,000 t."""
    return float(np.clip((math.log10(max(weight, 1)) - 1.7) / 2.6, 0, 1))


def ship_slipway(b, boat, s):
    wet, W = b.water, boat.weight
    deg = math.degrees(math.atan(1 / s["slope"]))
    a, k = math.radians(deg), size(W)
    gauge = tracks(boat.beam, W)
    half = max(boat.beam * .44, gauge[-1] + .5)
    rail = .14
    zr = .10 + rail
    t, zk = cradle_high(k)
    zk += zr
    F = C.slope(deg)
    x0 = -(boat.length / 2 + 4)
    at = np.array([x0 - boat.mid, 0.0, zk - boat.bottom])
    K = boat.keel[0]
    keel = (K.x0, K.x1)
    n = max(4, math.ceil(W * 1.2 / s["load"]) if s["load"] else round((keel[1] - keel[0]) / (3.2 + 2.4 * k)) + 1)
    n = min(n, int((keel[1] - keel[0]) / 1.9))
    deep = boat.draught + zk + .5
    run = max(10.0, (deep - wet) / math.sin(a) + x0 + boat.length * .10)
    down = -x0 + run + (0 - keel[0] + boat.mid) + 4
    side = int(s["berths"])
    pitch = boat.wide + 5
    wide = 2 * half + 3
    span = wide / 2 + (side + 1) // 2 * pitch
    x1, z1 = -down * math.cos(a), -down * math.sin(a)
    dry = -(boat.length + 9)                                                       # the slope's dry part, as wide as the berths
    b.add(S.plate("SLIPWAY", "concrete", [(x1, z1), (0, 0), (0, -2), (x1, z1 - 1.0)], S.SIDE, -wide / 2, wide / 2, 0.0), node="ground")
    lay = [(q, y) for i in range(side) for q in ((1, -1)[i % 2],) for y in (q * pitch * (i // 2 + 1),)]
    if b.ground:
        xd, zd = dry * math.cos(a), dry * math.sin(a)
        lo_, hi_ = -span - 40, span + 40
        b.add(S.land([(0, lo_), (80, lo_), (80, hi_), (0, hi_)], bottom=wet - 5), node="ground")
        for q in (1, -1):
            y0, y1 = sorted((q * wide / 2, q * (span + 40)))
            if y1 - y0 > .5:
                b.add(S.plate("BERTH SLOPE", "concrete", [(xd, zd), (0, 0), (0, wet - 5), (xd, wet - 5)], S.SIDE, y0, y1, 0.0), node="ground")
                F2 = np.eye(4)
                F2[2, 3] = zd
                with b.tilted(F2):
                    S.quay_wall(b, xd, y0, y1, wet - zd, fenders="tyre", step=7, deep=5.0)
        b.add([S.plate("SLIP KERB", "precast", [(x1, z1 - .1), (xd, zd - .1), (xd, zd + .30), (x1, z1 + .30)], S.SIDE, q * wide / 2 - .2, q * wide / 2 + .2) for q in (1, -1)], node="ground")
    with b.tilted(F):
        for g in gauge:
            b.add(S.on("RAIL BED", "precast", -down + .5, 0, g - .45, g + .45, -.02, .10), node="ground")
            S.rails(b, (-down + .5, g, .10), (0, g, .10), rail)
            b.add(S.box("BUFFER", "red", (.5, .5, .9), (-.5, g, .55), .04), node="ground")
        X = C.spread(keel[0] + 1.2 + at[0], keel[1] - 1.2 + at[0], (keel[1] - keel[0] - 2.4) / max(1, n - 1), n)[:n]
        blocks = 0
        for x in X:
            R, _t, m = bogies(b, boat, at, x, zr, gauge, half, "cradle", k)
            blocks += m
        for g in (gauge[0], gauge[-1]):                                               # bars tie the cradles to one another
            b.add(S.bar("COUPLING BAR", "yellow", (X[0], g * .8, zr + R * 1.9), (X[-1], g * .8, zr + R * 1.9), .12, .16), node="cradle")
        for q in (1, -1):
            for x in (X[0], X[-1]):
                b.add(S.rod("GUIDE POLE", "red", (x, q * half, zr + t), (x, q * half, zk + boat.draught + 1.6), .07, 12), [S.disc("POLE BAND", "white", (x, q * half, zr + t + .8 + j * 1.0), .076, .4, "z", 14) for j in range(int((zk + boat.draught) // 1.0))], node="cradle")
        # side berths: rails across, blocks under the ships that stand there
        for q, y in lay:
            for x in X:
                for d in (-.55, .55):
                    b.add(S.on("CROSS RAIL", "rail_steel", x + d - .05, x + d + .05, *sorted((q * wide / 2, y + q * half)), 0, .10), node="ground")
                b.add(S.on("CROSS RAIL TOP", "rail_top", x - .58, x - .52, *sorted((q * wide / 2, y + q * half)), .10, .105), node="ground")
            for x in X:
                b.put(b.piece("berth block", lambda: S.block_stack(1.1, 1.0, .9, ("precast", "old_timber"))), (x, y, .0), 0, "ground")
                for e in (1, -1):
                    b.put("berth block", (x, y + e * boat.beam * .27, 0), 0, "ground")
            M = np.eye(4)
            M[:3, 3] = (at[0], y, .9 - boat.bottom)
            b.berths.append(F @ M)
        eyes = [b.at((X[-1] + 1.0, y, zr + R * 1.9)) for y in ((0,) if k < .45 else (-gauge[-1] * .6, gauge[-1] * .6))]
        c = -F[:3, 0]
    b.control("cradle", "Cradles down the slope", 0, run, 0.0, "m", .10)
    b.move("cradle", "cradle", "slide", tuple(c))
    # the winch house stands open to the slope
    hd, hh, hw = 7.0 + 3 * k, 4.2 + 1.6 * k, 7.5 + 6 * k
    xw = 9.0
    r = .32 + .42 * k
    b.add([S.box("HOUSE POST", "grey", (.25, .25, hh), (xw - hd / 2 + .15, y, hh / 2), .02) for y in np.linspace(-hw / 2 + .2, hw / 2 - .2, 4)], node="ground")
    b.add(S.on("HOUSE BACK", "cladding", xw + hd / 2 - .12, xw + hd / 2, -hw / 2, hw / 2, 0, hh), [S.on("HOUSE SIDE", "cladding", xw - hd / 2, xw + hd / 2, *sorted((q * hw / 2, q * (hw / 2 - .12))), 0, hh) for q in (1, -1)],
          S.on("HOUSE ROOF", "roof", xw - hd / 2 - .9, xw + hd / 2 + .4, -hw / 2 - .4, hw / 2 + .4, hh, hh + .22, .03), S.on("HOUSE BEAM", "grey", xw - hd / 2, xw - hd / 2 + .3, -hw / 2, hw / 2, hh - .5, hh), node="ground")
    if not S.light():
        rib = S.box("SHEET RIB", "cladding", (.05, .03, hh - .05))
        b.add(S.join([rib.moved(t=(x, q * (hw / 2 + .012), hh / 2)) for x in np.arange(xw - hd / 2 + .15, xw + hd / 2, .3) for q in (1, -1)], "SHEET RIBS"), [S.box("LAMP", "lamp", (.9, .16, .07), (xw, y, hh - .06)) for y in (-hw / 4, hw / 4)], node="ground")
    b.put(b.piece("control room", lambda: S.house(2.6, 3.4, 2.7, "white", windows=1)), (xw - hd / 2 - .2, hw / 2 + 2.2, 0), 0, "ground")
    for eye in eyes:
        y = float(eye[1])
        p = winch(b, (xw + .4, y - (r * 1.2 if y > 0 else 0), 0), r, .9 + .8 * k, "green")
        b.rope("haul rope", p, tuple(eye), "", "cradle", .016 + .02 * k)
        sh = b.piece("haul block", lambda: [q.moved(S.rotation((1, 0, 0), 90)) for q in S.tackle(.24 + .2 * k, 2)])
        b.put(sh, (float(eye[0]), y, float(eye[2])), 0, "cradle", S.rotation((0, 1, 0), -deg))
    b.move("winch", "cradle", "turn", (0, -1, 0), (xw + .4, 0, S.winch_high(r)), math.degrees(1 / r) * 2)
    if not S.light():
        with b.tilted(F):
            for eye in eyes:
                for x in np.arange(-3, X[-1] + 2, -6.5):
                    b.small("rope roller", D.rope_roller, (x, float(eye[1]), 0), 0)
            for x in np.arange(-6, dry, -10):                                        # metres painted beside the rail
                b.add(D.text(f"{-x:.0f}", .55, (x, gauge[-1] + .95, .004), (0, 0, 1), (0, 1, 0)), node="ground")
            for g in gauge:
                D.gutter(b, (-1.2, g + .75, 0), (max(dry, -40), g + .75, 0), w=.3) if g == gauge[0] and side == 0 else None
            D.workplace(b, x0 - boat.length * .36, x0 + boat.length * .42, -(half + 1.7), 1, z=0, high=min(8.0, max(2.0, zk + (boat.top - boat.bottom) * .5)), every=13)
            D.workplace(b, x0 - boat.length * .2, x0 + boat.length * .40, half + 1.7, -1, z=0, high=2.0, every=19, seed=3) if side == 0 else None
        b.small("winch desk", D.desk, (xw - hd / 2 + 1.0, hw / 2 - 1.3, 0))
        b.person("PANEL", (xw - hd / 2 + 1.55, hw / 2 - 1.3, 0), 180, look=2)
        b.person("POINTING", (-1.5, wide / 2 + 2.2, 0), 170, look=0)
        b.small("house sign", lambda: D.sign([f"SLIP 1   {math.ceil(W * 1.2 / 50) * 50} t", "KEEP OFF THE ROPES"], 3.4, .7, "blue", "white", size=.3), (xw - hd / 2 - .03, -hw * .18, hh - .28))
        D.run_tray(b, (xw - hd / 2 + .8, -hw / 2 + .35, 0), (xw + hd / 2 - .3, -hw / 2 + .35, 0))
        D.clutter(b, [("fire", xw - hd / 2 + .5, -hw / 2 - 1.0, 180), ("skip", 3.6, -hw / 2 - 4.5, 80), ("wire", xw - hd / 2 - 1.8, -hw / 2 + .4, 10), ("oil", xw + .3, .7, 0), ("oil", xw - .6, -1.2, 50), ("puddle2", 3.2, 4.4, 20), ("weeds2", 2.0, -wide / 2 - 2, 0), ("weeds", 3.5, hw / 2 + 5, 0), ("mast", 14, -span - 9, 0), ("mast", 14, span + 9, 180), ("barrier", 1.4, wide / 2 - .6, 0), ("barrier", 1.4, wide / 2 + 1.7, 0)])
    for y in (-span - 2, span + 2):
        b.put(b.piece("lamp post", S.lamp_post), (4, y, 0), 0, "ground")
    b.rest = Rest(tuple((F @ [*at, 1])[:3]), deg, "cradle")
    if (F @ [x0 + keel[0] - boat.mid, 0, 0, 1])[2] < wet:
        b.notes.append("Her stern's cradles stand in the water: more ground above the water, or a steeper slope, keeps them dry.")
    b.facts.update(slope=f"1:{s['slope']:g}", cradles=len(X), rails=len(gauge), blocks=blocks, travel=round(run, 1), depth=round(deep, 1), ropes=len(eyes), pull=round(W * 9.81 * (math.sin(a) + .02) * 1.2), side_berths=side)


KINDS = (
    Kind("boat_ramp", "Boat slipway", "small", boat_ramp, (Field("run", "Cradle on", (("rails", "Rails"), ("tyres", "Tyres, no rails"))), Field("slope", "Slope", lo=4, hi=14, step=.5, unit="°", start=8.0)), 60, 22,
         "A concrete slope into the water, a cradle, and a winch that hauls her up."),
    Kind("slipway", "Ship slipway", "ship", ship_slipway,
         (Field("slope", "Slope, 1 in", lo=10, hi=25, step=1, start=16), Field("berths", "Side berths", (("0", "None"), ("1", "One"), ("2", "Two"))), Field("load", "Tonnes on a cradle", lo=30, hi=800, step=10, unit="t")),
         12000, 150, "Cradles on rails under her keel, hauled up by a winch; side berths leave the slope free for the next one.", lambda boat, s: (boat.length * .97 + 5) / s["slope"], shortest=18, fin=False),
)
