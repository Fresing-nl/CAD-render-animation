"""Ships moved over land (task 0900a, round 2): from the building hall over the quay onto a pontoon or a floating dock that sinks – on self-propelled
transporters, or on rail bogies with jacks. Sizes: ``tasks/0900/REF-yard.md`` part 4."""
from __future__ import annotations

import math

import numpy as np

from . import carry as C
from . import detail as D
from . import kit as S
from .slipways import size
from .spec import Field, Kind, Rest

SETTLE = .07                    # m, how high the feet hang while she is driven
GAP = .8                        # m between the quay and what lies before it


def receiver(b, boat, how, high, rails=()):
    """A pontoon with four towers, or a floating dock, with its end to the quay, its deck level with it. ``high`` = her keel over that deck.
    -> (the middle of its deck, how far it sinks, its facts)."""
    k, wet, N = size(boat.weight), b.water, "pontoon"
    L = round(boat.length * 1.06 + 8)
    inner = round(boat.wide + 5 + 3 * k, 1)
    ww = round(2.6 + 1.8 * k, 1) if how == "dock" else round(4.0 + 3.0 * k, 1)
    B = inner + 2 * ww
    sunk = boat.draught + high + .6                                                 # water over its deck when she floats off
    free = -wet                                                                     # its deck over the water, level with the quay
    own = L * B * .42 * .8 + L * ww * 1.2
    deep = round(max(2.2, free + (boat.weight * 1.08 + own) / (1.025 * L * B) + .25), 1)
    top = round(sunk + 1.6 + .8 * k, 1)
    x1, x0 = -GAP, -GAP - L
    xm = (x0 + x1) / 2
    b.add(S.plate("PONTOON", "dock_side", [(-B / 2, -deep + .5), (-B / 2 + .5, -deep), (B / 2 - .5, -deep), (B / 2, -deep + .5), (B / 2, -.02), (-B / 2, -.02)], S.FRONT, x0, x1, 0.0),
          S.on("PONTOON DECK", "dock_deck", x0, x1, -B / 2, B / 2, -.03, 0), node=N)
    tl = L if how == "dock" else round(min(L * .16, 9 + 9 * k), 1)
    wall = b.piece("tower", lambda: _tower(tl, ww, top, how == "dock"))
    for q in (1, -1):
        y = q * (B / 2 - ww / 2)
        for x in (xm,) if how == "dock" else (x0 + tl / 2 + .4, x1 - tl / 2 - .4):
            b.put(wall, (x, y, 0), 0 if q > 0 else 180, N)
            if not S.light():
                for i in range(int(top)):                                             # figures: how deep it lies
                    b.add(D.text(str(i + 1), .34, (x + tl * .5 - 1.1, q * (B / 2 + .012), i + 1), (0, q, 0)), node=N)
        for z in (-.45, -deep * .5):
            b.add(S.bar("WALE", "dock_side", (x0 + .4, q * (B / 2 + .08), z), (x1 - .4, q * (B / 2 + .08), z), .16, .30), node=N)
        tyre = b.piece("tyre", S.tyre)
        for x in np.arange(x0 + 6, x1 - 4, 9):
            b.put(tyre, (x, q * (B / 2 + .28), -.6), 90 if q > 0 else -90, N, stretch=(1.3, 1.3, 1.3))
        if how != "dock":
            b.add(S.handrail([(x0 + tl + 1, q * (B / 2 - .2), 0), (x1 - tl - 1, q * (B / 2 - .2), 0)], step=2.4), node=N)
        for x in np.arange(x0 + tl + 4, x1 - tl - 3, 14) if how != "dock" else ():
            b.put(b.piece("bollard", S.bollard), (x, q * (B / 2 - .9), 0), 0, N)
    n = max(3, round(L / 16))
    for i in range(1, n):                                                              # its frames show through the deck, manholes lie between them
        x = x0 + i * L / n
        b.add(S.on("DECK SEAM", "dark", x - .03, x + .03, -inner / 2, inner / 2, 0, .004), node=N)
        for q in (1, -1):
            b.small("manhole", lambda: [S.disc("MANHOLE", "dock_side", (0, 0, .02), .40, .04, "z", 26), *S.hexes("MANHOLE BOLT", [(.34 * math.cos(a), .34 * math.sin(a), .04) for a in np.arange(12) * math.pi / 6], r=.017, h=.018)], (x + 2.2, q * (inner / 2 - .9), 0), 0, N)
            b.small("vent pipe", lambda: [S.tube("VENT", "yellow", [(0, 0, 0), (0, 0, .75), (0, .12, .92), (0, .28, .86), (0, .30, .72)], .06, 12, spline=4)], (x + 4, q * (inner / 2 - .35), 0), 0, N)
    for q in (1, -1):
        b.put(b.piece("bollard", S.bollard), (3.2, q * (B / 2 + 5), 0), 0, "ground")
        b.put(b.piece("bollard", S.bollard), (x1 - 1.4, q * (inner / 2 - .5), 0), 0, N)
        for e in (0, .5):
            b.rope("mooring line", (3.2, q * (B / 2 + 5) + e, .5), (x1 - 1.4, q * (inner / 2 - .5), .45), "", N, .036, "rope_soft")
    if b.ground:
        S.quay_wall(b, 0, -B / 2 - 45, B / 2 + 45, wet, step=8, deep=deep + 3)
    b.grown[N] = wet + .1
    return xm, sunk + free, dict(deck=(float(L), round(B, 1)), between=inner, pontoon=deep, own_weight=round(own, 0), carries=math.ceil(boat.weight * 1.08 / 100) * 100, sinks=round(sunk + free, 1), depth=round(deep + sunk + 1.5, 1))


def _tower(l, w, h, long):
    """A stability tower or a dock's side wall, its outside to +y, its middle at 0 on the deck."""
    o = [(-w / 2 + .25, h), (-w / 2, h * .4), (-w / 2, 0), (w / 2, 0), (w / 2, h)]
    out = [S.plate("TOWER", "dock_wall", o, S.FRONT, -l / 2, l / 2, 0.0), S.on("TOWER DECK", "dock_deck", -l / 2, l / 2, -w / 2 + .25, w / 2, h, h + .03),
           S.handrail([(-l / 2 + .1, -w / 2 + .35, h + .03), (l / 2 - .1, -w / 2 + .35, h + .03), (l / 2 - .1, w / 2 - .1, h + .03), (-l / 2 + .1, w / 2 - .1, h + .03)], closed=True, step=2.4)]
    for z in np.arange(1.6, h - .6, 2.4):
        out.append(S.bar("TOWER FENDER", "old_timber", (-l / 2 + .3, -w / 2 - .08, z), (l / 2 - .3, -w / 2 - .08, z), .16, .28))
        out.append(S.bar("TOWER RIB", "dock_wall", (-l / 2 + .2, w / 2 + .05, z), (l / 2 - .2, w / 2 + .05, z), .10, .22))
    for x in (-l / 2 + 1.6, l / 2 - 1.6):
        out.append(S.ladder((x, -w / 2 - .22, 0), (x, -w / 2 - .0, h + .95), .42, "yellow", (0, 1), cage=False))
    for x in ((np.arange(max(1, round(l / 30))) + .5) * l / max(1, round(l / 30)) - l / 2):
        out += [q.moved(t=(x, 0, h + .03)) for q in S.house(min(3.0, l * .5), min(2.4, w * .6), 2.5, "white", windows=1)]
        out += [S.disc("PUMP MOTOR", "green", (x + 2.6, 0, h + .75), .32, 1.4, "z", 22), S.disc("VENT HEAD", "yellow", (x - 2.4, .4, h + .6), .16, 1.2, "z", 14), S.disc("VENT HEAD", "yellow", (x - 2.4, .4, h + 1.2), .26, .16, "z", 14)]
        out.append(S.rod("LAMP MAST", "galvanised", (x, w * .3, h + 2.4), (x, w * .3, h + 5.6), .06, 10))
        out += [S.box("FLOODLIGHT", "grey", (.5, .18, .34), (x, w * .3 - .15, h + 5.5), .02), S.box("FLOOD GLASS", "lamp", (.44, .012, .28), (x, w * .3 - .25, h + 5.5))]
    return out


def _hall_lamp(x, y, H):
    return [S.box("HALL LAMP", "lamp", (.5, 1.8, .12), (x, y, H - 3.0)), *(S.rod("LAMP WIRE", "steel", (x, y + d, H - 2.95), (x, y + d, H), .012, 5) for d in (-.7, .7))]


def hall(b, x, wide, high, deep=36.0, bays=1):
    """The building hall behind her: its end with the big door open, seen from the quay."""
    if not b.ground:
        return
    w, W = wide / 2, wide / 2 + 7
    H = high + 6
    b.add([S.on("HALL SIDE", "cladding", x, x + deep, *sorted((q * W, q * (W - .35))), 0, H) for q in (1, -1)], S.on("HALL BACK", "cladding", x + deep - .3, x + deep, -W, W, 0, H), S.on("HALL ROOF", "roof", x - .6, x + deep + .4, -W - .5, W + .5, H, H + .6),
          [S.on("HALL FRONT", "cladding", x, x + .4, *sorted((q * w, q * W)), 0, H) for q in (1, -1)], S.on("HALL FRONT", "cladding", x, x + .4, -w, w, high, H), node="ground")
    if S.light():
        return
    for q in (1, -1):                                                                 # the doors stand folded beside the opening, with their rails
        for i in range(4):
            b.add(S.on("DOOR LEAF", "blue", x - .5 - i * .42, x - .14 - i * .42, *sorted((q * (w - .4 + i * .2), q * (W - .4 + i * .2))), .12, high + .5), node="ground")
        b.add([S.on("DOOR RIB", "blue", x - 1.98, x - 1.76, *sorted((q * (w + .2), q * (W + .2))), z - .10, z + .10) for z in np.arange(1.5, high, 3.2)], S.on("DOOR WINDOW", "glass", x - 1.79, x - 1.77, *sorted((q * (w + 1.2), q * (W - .6))), 5.0, 6.2), node="ground")
    n = max(3, round(deep / 9))
    frame = b.piece("hall frame", lambda: [*(S.beam("HALL COLUMN", "yellow", (0, q * (W - .9), 0), (0, q * (W - .9), H - .2), .8, .4, up=(0, 1, 0)) for q in (1, -1)), S.lattice("HALL GIRDER", "grey", (0, -W + .9, H - 1.6), (0, W - .9, H - 1.6), .7, 2.4, .10, .06)])
    for i in range(n):
        b.put(frame, (x + 1.5 + i * (deep - 3) / (n - 1), 0, 0), 0, "ground")
        b.add([p for y in np.linspace(-w * .7, w * .7, 4) if i < n - 1 for p in _hall_lamp(x + 1.5 + (i + .5) * (deep - 3) / (n - 1), y, H)], node="ground")
    b.add([S.bar("CRANE BEAM", "yellow", (x + .6, q * (W - 1.9), H - 5.4), (x + deep - .6, q * (W - 1.9), H - 5.4), .4, .9) for q in (1, -1)], [S.bar("BEAM CORBEL", "yellow", (x + 1.5 + i * (deep - 3) / (n - 1), q * (W - .7), H - 5.95), (x + 1.5 + i * (deep - 3) / (n - 1), q * (W - 2.2), H - 5.95), .3, .3) for i in range(n) for q in (1, -1)], [S.box("CRANE END", "yellow", (3.0, .5, .6), (x + 8, q * (W - 1.9), H - 4.67), .03) for q in (1, -1)], S.bar("HALL CRANE", "yellow", (x + 8, -W + 1.9, H - 4.3), (x + 8, W - 1.9, H - 4.3), .9, 1.2), node="ground")
    b.add(D.text("HALL 2", min(4.0, 3.4), (x - .01, 0, high + 3.0), (-1, 0, 0), mat="gel_navy"), node="ground")
    rib = S.box("SHEET RIB", "cladding", (.08, .06, H - .1))
    b.add(S.join([rib.moved(t=(x - .02, q * y, H / 2)) for y in np.arange(w + .4, W, .8) for q in (1, -1)], "SHEET RIBS"), node="ground")


def yard_floor(b, x1, wide, bottom):
    if b.ground:
        b.add(S.land([(0, -wide), (x1, -wide), (x1, wide), (0, wide)], bottom=bottom), node="ground")


def _onto(b, boat, at, go, far):
    """What both ways share: her way onto the deck and down."""
    b.control("pontoon", "Pontoon sinks", -b.sunk, 0.0, 0.0, "m", .0008)
    b.control("drive", "Moved aboard", 0, go, 0.0, "m", .08)
    b.control("back", "Carriers back ashore", 0, far, 0.0, "m", .3)


def spmt(b, boat, s):
    """She stands on beams; rows of transporters under them drive her out of the hall and aboard; there the beams come to rest on their own legs."""
    from ..vehicles import new
    from ..vehicles.spmt_frame import FRAME
    W, k = boat.weight, size(boat.weight)
    PITCH, WIDE, EACH = 1.4, 2.43, 34.0                                              # m between lines, m a row is wide, t of load on a line (48.8 at most, 4.2 its own)
    K = boat.keel[0]
    want = max(8, math.ceil(W / EACH))
    flat = max(boat.flat(boat.mid) * 2, boat.beam * .62)
    longest = int((K.length - 5) / PITCH)
    rows = max(2, math.ceil(want / min(longest, 100)))
    rows += rows % 2
    most = max(2, int((flat * 1.12 + 1.0) / 3.4))
    rows = min(rows, most + most % 2)
    lines = min(longest, 100, max(8, math.ceil(want / rows)))
    lines -= lines % 2
    ys = (np.arange(rows) - (rows - 1) / 2) * max(3.3, min(4.6, flat * .92 / rows))
    bed = 1.45
    hb = .45 + .35 * k                                                               # the beams across the beds
    zb = bed + .06 + hb
    zk = zb + .40 + .15 * k
    x0 = boat.length / 2 + 7
    at = np.array([x0 - boat.mid, 0.0, zk - boat.bottom])
    mid = (K.x0 + K.x1) / 2 + at[0]
    L = lines * PITCH
    xm, b.sunk, facts = receiver(b, boat, s["onto"], zk)
    N, C_ = "load", "transporters"
    half = max(abs(ys[0]) + 2.2, boat.beam * .36)
    X = C.spread(mid - L / 2 + 1.1, mid + L / 2 - 1.1, 4.2 + 1.2 * k)
    beam = b.piece("carrying beam", lambda: [S.beam("CARRYING BEAM", "yellow", (0, -half, zb - hb / 2), (0, half, zb - hb / 2), hb, .42 + .15 * k, ribs=1.1), *(S.box("BEAM END", "red", (.44 + .15 * k, .06, hb), (0, q * half, zb - hb / 2)) for q in (1, -1))])
    gaps = [(a + e) / 2 for a, e in zip(ys, ys[1:])]
    legs = list(gaps)
    legs += [half - .35, -half + .35]
    leg = b.piece("beam leg", lambda: [S.box("LEG", "yellow", (.40, .30, (zb - hb) * .52), (0, 0, (zb - hb) * .74), .02), *(S.K.plate("LEG GUSSET", "yellow", [(d * .20, zb - hb - .02), (d * .42, zb - hb - .02), (d * .20, zb - hb - .4)][::d], S.SIDE, -.02, .02) for d in (1, -1)), S.box("LEG COLLAR", "yellow", (.46, .36, .06), (0, 0, (zb - hb) * .49), .006),
                                       S.tube("LEG HOSE", "black", [(.20, .1, (zb - hb) * .56), (.30, .12, (zb - hb) * .60), (.28, .13, (zb - hb) * .8), (.20, .12, (zb - hb) * .95)], .014, 6, spline=3)])
    ram = b.piece("beam leg foot", lambda: [S.box("LEG RAM", "chrome", (.28, .20, (zb - hb) * .60), (0, 0, SETTLE + (zb - hb) * .32)), S.box("LEG FOOT", "yellow", (.75, .46, .05), (0, 0, SETTLE + .055)), S.box("LEG TIMBER", "old_timber", (.8, .48, .03), (0, 0, SETTLE + .015))])
    n = 0
    for i, x in enumerate(X):
        b.put(beam, (x, 0, 0), 0, N)
        for y in legs:
            if abs(y) > half - .4 or min(abs(y - q) for q in ys) > WIDE / 2 + .2:
                b.put(leg, (x, y, 0), 0, N)
                b.put(ram, (x, y, 0), 0, "legs")
        if not S.light():
            for q in (1, -1):
                b.add(D.text(f"B{i + 1}", hb * .5, (x, q * (half + .034), zb - hb / 2), (0, q, 0)), node=N)
        for y in [q.y for q in boat.keel] if len(boat.keel) > 1 else (0.0,):
            n += C.stack(b, boat, at, x, y, zb, .9, 1.0 + .5 * k, N, ("oak", "softwood"), cap=.14, least=.12, name="KEEL TIMBER")
        if len(boat.keel) == 1:
            for y in {round(q, 2) for q in np.abs(ys)}:
                for q in (1, -1):
                    n += C.stack(b, boat, at, x, q * y, zb, .9, .9, N, ("oak", "softwood"), cap=.14, least=.12, name="SIDE TIMBER")
    for y in ys:                                                                     # load spreaders on the beds, bolted to the beams
        for x in X:
            b.small("bed mat", lambda: S.box("BED MAT", "old_timber", (.9, WIDE - .2, .05), (0, 0, bed + .03)), (x, y, 0), node=N)
    lay = FRAME.layout(new("spmt", lines=lines, height=bed))
    for i, y in enumerate(ys):                                                        # half of them face the other way: the power packs hang at both ends
        turn = 180 if i % 2 else 0
        c = (lay.x0 + lay.x1) / 2
        b.ride(dict(kind="spmt", lines=lines, height=bed, seed=3 + i % 2), (mid - (c if turn == 0 else -c), y, 0), turn, C_)
    go = mid - xm
    _onto(b, boat, at, go, go)
    b.move("pontoon", "pontoon")
    b.move(N, "drive", axis=(-1, 0, 0))
    b.move(N, "pontoon")
    b.move(N, "back", table=((0, 0), (.4, 0), (.9, .04), (go, .04)))                  # the feet come down first and take her off the beds; then the transporters leave
    b.move("legs", "back", table=((0, 0), (.4, -SETTLE), (.9, -SETTLE - .04), (go, -SETTLE - .04)), on=N)
    b.move(C_, "drive", axis=(-1, 0, 0))
    b.move(C_, "back", axis=(1, 0, 0), table=((0, 0), (.9, 0), (go, go)))
    b.rest = Rest(tuple(at), 0.0, N)
    B2 = facts["deck"][1] / 2
    x1 = x0 + boat.length / 2 + 14
    yard_floor(b, x1 + 40, B2 + 45, b.water - 9)
    ramp = b.piece("link plate", lambda: [S.K.plate("LINK PLATE", "rust", [(-1.7, 0), (1.7, 0), (1.5, .05), (-1.5, .05)], S.SIDE, -WIDE * .72, WIDE * .72)])
    for y in ys:
        b.put(ramp, (-GAP / 2, y, .002), 0, "ground")
    if s["hall"] == "on":
        hall(b, x1 - 6, boat.wide + 8, max(boat.top - boat.bottom + zk + 4, 14))
    if not S.light():
        _busy(b, boat, x0, zk, B2, facts)
        for q, d in ((1, 0), (-1, 1)):                                              # who drives them walks beside with a box on the belly
            b.person("PANEL", (mid + L * .3 * (1 - 2 * d), q * (half + 2.4), 0), -90 * q, C_, "OFFSHORE", d + 1)
    b.notes += ["Pump water out of the pontoon as she drives on, so that its deck stays level with the quay.", "Drive the transporters back ashore before the pontoon sinks."]
    b.facts.update(facts, transporters=rows, lines=lines * rows, load_a_line=round(W / (lines * rows), 1), beams=len(X), timbers=n, way=round(go, 1))
    if W / (lines * rows) > 44.5:
        b.notes.append("That is more than these transporters may carry: more rows need a wider flat bottom, or a skidding system.")


def bogies(b, boat, s):
    """Strings of rail bogies with a jack each: they run in under her beams, lift her together, and roll her aboard over rails."""
    W, k = boat.weight, size(boat.weight)
    K = boat.keel[0]
    each = next((c for c in (100, 150, 250, 400, 600) if W * 1.3 / c <= 2 * (K.length - 4) / (3.4 + .004 * c)), 600)
    nb = max(4, math.ceil(W * 1.3 / (each * 2)))
    yw = min(boat.beam * .30, max(boat.flat(boat.mid) * .74, boat.beam * .2))
    lines = [-yw, yw]
    if W * 1.3 / each > 2 * (K.length - 4) / 5.8:
        lines, nb = [-yw * 1.15, 0.0, yw * 1.15], max(4, math.ceil(W * 1.3 / (each * 3)))
    q0 = each / 600
    lb, wb, R = 2.7 + 2.2 * q0, .8 + .5 * q0, .22 + .16 * q0
    zr = .0                                                                         # rails flush with the ground
    zh = zr + 2 * R + .62 + .35 * q0                                                # the jacks' heads
    zk = zh + .55 + .25 * k
    x0 = boat.length / 2 + 7
    at = np.array([x0 - boat.mid, 0.0, zk - boat.bottom])
    xm, b.sunk, facts = receiver(b, boat, s["onto"], zk)
    N, C_ = "load", "bogies"
    X = np.linspace(K.x0 + lb / 2 + .6, K.x1 - lb / 2 - .6, nb) + at[0]
    e = .26 + .12 * q0
    n = 0
    base = b.piece("jacking bogie", lambda: _bogie(lb, wb, R, zh, each))
    r_ = .16 + .16 * q0
    ram = b.piece("bogie jack", lambda: [S.disc("JACK RAM", "chrome", (0, 0, zh - .16), r_, .24, "z", 28), S.box("JACK HEAD", "steel", (r_ * 3, r_ * 2.8, .05), (0, 0, zh - .025), .008)])
    wh = b.piece("bogie wheel", lambda: S.rail_wheel(R, .13))
    P = [(sx * (lb / 2 - R * 1.25 - j * R * 2.3)) for sx in (1, -1) for j in range(2)]
    half = yw * (1.15 if len(lines) == 3 else 1) + 1.6
    for i, x in enumerate(X):
        for j, y in enumerate(lines):
            b.put(base, (x, y, 0), 0, C_)
            b.put(ram, (x, y, 0), 0, "jacks")
            for px in P:
                for d in (e, -e):
                    b.put(wh, (x + px, y + d, R + zr), 0, C_, flip=d < 0)
            if not S.light():
                for q in (1, -1):
                    b.add(D.text(f"{len(lines) * i + j + 1:02d}", .22 + .1 * q0, (x - lb * .32, y + q * (wb / 2 + .012), zr + 2 * R + .22), (0, q, 0)), node=C_) if q * y >= 0 else None
                if i:                                                               # hoses and a cable hang from one to the next
                    u = X[i - 1] + lb / 2 - .1, x - lb / 2 + .1
                    v = (u[1] - u[0]) / 2
                    b.small("bogie hoses", lambda v=v: [*(S.tube("BOGIE HOSE", "black", [(-v, d, .3), (-v * .5, d, -.02 - .04 * m), (v * .5, d, -.02 - .04 * m), (v, d, .3)], .020, 7, spline=4) for m, d in enumerate((-.22, -.15, .18))), S.rod("BOGIE LINK", "yellow", (-v - .1, 0, .12), (v + .1, 0, .12), .045, 10)], ((u[0] + u[1]) / 2, y, zr + 2 * R), 0, C_)
        b.add(S.beam("LIFT BEAM", "orange", (x, -half, zh + .16 + .10 * k), (x, half, zh + .16 + .10 * k), .32 + .20 * k, .5 + .2 * k, ribs=1.0), node=N)
        for y in (*lines, *([0.0] if len(lines) == 2 and len(boat.keel) == 1 else [])):
            n += C.stack(b, boat, at, x, y, zh + .32 + .20 * k, .9, 1.0 + .3 * k, N, ("oak", "softwood"), cap=.12, least=.10, name="SHIP TIMBER")
        for q in (1, -1):                                                            # she stands on these until the jacks lift her, and again aboard
            y = q * (half - .3)
            b.put(b.piece("ship stool", lambda: [S.box("STOOL", "blue", (.7, .5, zh - .12 - SETTLE), (0, 0, (zh - .12 + SETTLE) / 2), .03), S.box("STOOL FOOT", "blue", (1.1, .9, .06), (0, 0, SETTLE + .03)), S.box("STOOL TIMBER", "oak", (.75, .55, .10), (0, 0, zh - .07)), *(S.K.plate("STOOL WEB", "blue", [(d * .35, SETTLE + .05), (d * .53, SETTLE + .05), (d * .35, .7)][::d], S.SIDE, -.02, .02) for d in (1, -1))]), (x, y, 0), 0, N)
    go = float((X[0] + X[-1]) / 2 - xm)
    _onto(b, boat, at, go, go)
    b.move("pontoon", "pontoon")
    b.move(N, "drive", axis=(-1, 0, 0))
    b.move(N, "pontoon")
    b.move(N, "back", table=((0, 0), (.5, -SETTLE), (go, -SETTLE)))                   # the jacks let her down on the stools, then draw clear and roll away
    b.move(C_, "drive", axis=(-1, 0, 0))
    b.move(C_, "back", axis=(1, 0, 0), table=((0, 0), (.9, 0), (go, go)))
    b.move("jacks", "back", table=((0, 0), (.5, -SETTLE), (.9, -SETTLE - .06), (go, -SETTLE - .06)), on=C_)
    b.rest = Rest(tuple(at), 0.0, N)
    B2 = facts["deck"][1] / 2
    x1 = x0 + boat.length / 2 + 14
    yard_floor(b, x1 + 40, B2 + 45, b.water - 9)
    dk = facts["deck"][0]
    seg = 6.0
    rail = b.piece("flush rail", lambda: [S.box("RAIL SLOT", "dark", (seg - .01, .20, .006), (0, 0, .003)), S.box("RAIL IN GROUND", "rail_top", (seg - .012, .10, .008), (0, 0, .005)), S.box("SLOT EDGE", "rust", (seg - .01, .03, .009), (0, .115, .004)), S.box("SLOT EDGE", "rust", (seg - .01, .03, .009), (0, -.115, .004))])
    for y in lines:
        for d in (e, -e):
            for x in np.arange(seg / 2, x1 + 24, seg):
                b.put(rail, (x, y + d, 0), 0, "ground")
            for x in np.arange(-GAP - seg / 2, -GAP - dk + 2, -seg):
                b.put(rail, (x, y + d, 0), 0, "pontoon")
        b.add(S.box("LINK SPAN", "orange", (GAP + 1.6, 2 * e + .5, .05), (-GAP / 2, y, -.026), .01), S.box("LINK BEAM", "orange", (GAP - .1, 2 * e + .4, .5), (-GAP / 2, y, -.30), .02), node="ground")
    b.add(S.on("STOP BLOCK", "red", -GAP - dk + 1.0, -GAP - dk + 1.7, lines[0] - 1, lines[-1] + 1, 0, .55, .03), node="pontoon")
    # the power units run along behind them, on wheels
    for i, y in enumerate((lines[0], lines[-1])):
        b.put(b.piece("power unit", lambda: [*S.house(3.4, 2.0, 2.6, "orange", windows=0), S.box("UNIT GRILLE", "black", (1.5, .02, 1.0), (.4, -1.015, 1.1)), S.rod("EXHAUST", "chrome", (.7, .8, 2.6), (.7, .8, 3.4), .05, 10), *D.text("POWER 1", .3, (-.8, -1.03, 1.2), (0, -1, 0))]), (X[-1] + lb / 2 + 3.2, y, .02), 180 if y > 0 else 0, C_)
    if s["hall"] == "on":
        hall(b, x1 - 6, boat.wide + 8, max(boat.top - boat.bottom + zk + 4, 14))
    if not S.light():
        _busy(b, boat, x0, zk, B2, facts)
        b.person("PANEL", (X[-1] + lb / 2 + .6, lines[0] - 1.8, 0), 180, C_, "OFFSHORE", 2)
        b.person("KNEELING", (X[1], lines[0] - wb / 2 - .75, 0), 90, "ground", "OFFSHORE", 1)
    b.notes += ["Pump water out of the pontoon as she rolls on, so that its deck stays level with the quay.", "Set her down on the stools and roll the bogies ashore before the pontoon sinks."]
    b.facts.update(facts, bogies=nb * len(lines), bogie=each, rails=2 * len(lines), timbers=n, load_each=round(W / (nb * len(lines))), way=round(go, 1))


def _bogie(l, w, R, zh, each):
    z0 = 2 * R + .02
    r = .16 + .16 * each / 600
    out = [S.rbox("BOGIE BODY", "orange", (l, w, zh - z0 - .30), (0, 0, z0 + (zh - z0 - .30) / 2 - .05), .03, 1)]
    for sx in (1, -1):
        for j in range(2):
            x = sx * (l / 2 - R * 1.25 - j * R * 2.3)
            out += [S.box("WHEEL BOX", "orange", (R * .6, .06, R * 1.5), (x, q * (w / 2 - .06), R * 1.35), .01) for q in (1, -1)] + [S.disc("AXLE CAP", "yellow", (x, q * (w / 2 + .0), R), R * .42, .10, "y", 18) for q in (1, -1)]
            out += S.hexes("CAP BOLT", [(x + R * .26 * math.cos(a), w / 2 + .05, R + R * .26 * math.sin(a)) for a in np.arange(6) * math.pi / 3], (0, 1, 0), .012, .012)
    zt = zh - .30
    out += [S.disc("JACK BODY", "orange", (0, 0, zt - .02), r * 1.5, .24, "z", 28), S.disc("JACK RING", "steel", (0, 0, zt + .11), r * 1.42, .03, "z", 28)]
    if S.light():
        return out
    out += [S.box("VALVE BOX", "grey", (.36, .10, .22), (l * .10, q * (w / 2 + .03), z0 + .20), .01) for q in (1, -1)] + [S.disc("GAUGE", "white", (l * .10 + d, w / 2 + .09, z0 + .25), .045, .03, "y", 16) for d in (-.08, .08)]
    out += [S.tube("BOGIE PIPE", "steel", [(-l / 2 + .1, q * (w / 2 - .12), zt - .12), (l * .05, q * (w / 2 - .12), zt - .12), (r * 1.4, q * r * .6, zt)], .014, 7) for q in (1, -1)]
    out += [S.box("BUFFER", "rubber", (.10, w * .5, .18), (sx * (l / 2 + .05), 0, z0 + .16), .02) for sx in (1, -1)] + [S.box("LIFT LUG", "yellow", (.16, .03, .16), (sx * l * .40, q * w * .34, zt + .02), .01) for sx in (1, -1) for q in (1, -1)]
    out += [p for q in (1, -1) for p in D.text(f"{each} t", .12 + .06 * each / 600, (l * .34, q * (w / 2 + .012), 2 * R + .22), (0, q, 0), mat="black")]
    out += [S.box("HAZARD BAND", "black", (.10, w + .006, .13), (sx * (l / 2 - .12 - i * .22), 0, zt - .14)) for sx in (1, -1) for i in range(2)]
    return out


def _busy(b, boat, x0, zk, B2, facts):
    """People, signs and things on the quay round her."""
    hw, L = boat.wide / 2, boat.length
    D.workplace(b, x0 - L * .38, x0 + L * .40, -hw - 6.5, 1, high=0, every=24, seed=1)
    D.workplace(b, x0 - L * .30, x0 + L * .44, hw + 6.5, -1, high=0, every=29, seed=3)
    b.person("POINTING", (2.6, hw * .55 + 2.5, 0), 180, look=3)
    b.person("STANDING", (-GAP - 2.4, -hw * .5 - 2, 0), 0, "pontoon", "OFFSHORE", 0)
    b.small("quay sign", lambda: D.sign(["MAX 60 T/M2", "HEAVY TRANSPORT"], 2.4, 1.1, "yellow", "black", 2.6, .3), (1.6, B2 + 9, 0))
    D.clutter(b, [("mast", 9, B2 + 12, 180), ("mast", 9, -B2 - 12, 0), ("mast", x0 + L * .3, B2 + 12, 180), ("fire", 3, B2 + 2, 0), ("puddle2", 9, hw + 4, 20), ("puddle2", 22, -hw - 11, 80), ("weeds2", 5, B2 + 6, 0), ("wire", 5.0, -B2 + 1.5, 12), ("skip", 12, -B2 - 6, 90), ("oil", x0, hw + 3, 0), *(("barrier", 1.3, q * (B2 - 1 - 2.4 * i), 0) for q in (1, -1) for i in range(2))])


_ONTO = Field("onto", "Onto", (("pontoon", "A pontoon with four towers"), ("dock", "A floating dock")))
_HALL = Field("hall", "Hall behind her", (("on", "Yes"), ("off", "No")))
KINDS = (
    Kind("spmt", "Self-propelled transporters", "ship", spmt, (_ONTO, _HALL), 24000, 260, "Rows of transporters drive her from the hall over the quay aboard; the pontoon sinks and she floats.", 2.4, shortest=40, fin=False),
    Kind("rail_bogies", "Rail bogies with jacks", "ship", bogies, (Field("onto", "Onto", (("dock", "A floating dock"), ("pontoon", "A pontoon with four towers"))), _HALL), 35000, 300, "Low bogies run under her on rails, lift her all together and roll her from the hall into the dock.", 2.4, shortest=30, fin=False),
)
