"""The ship lift and the floating dock (task 0900a). Sizes: ``tasks/0900/REF-yard.md`` part 2."""
from __future__ import annotations

import math

import numpy as np

from . import carry as C
from . import detail as D
from . import kit as S
from .cranes import dock_crane
from .slipways import bogies, cradle_high, size, tracks
from .spec import Field, Kind, Rest

HOISTS = (60, 100, 150, 200, 280, 360, 500, 750)                                    # t one hoist lifts


def ship_lift(b, boat, s):
    wet, W = b.water, boat.weight
    k = size(W)
    gauge = tracks(boat.beam, W)
    keel = boat.keel[0]
    L = round(max(keel.length + 3, .80 * boat.length), 0)
    B = round(boat.wide * 1.10 + 2.0, 1)
    xs_ = min(-L / 2 - 1.0 - (keel.x0 + keel.x1) / 2, -.8 - boat.x1)                # her stem stays clear of the shore when she goes down
    L = max(L, math.ceil(-xs_ - keel.x0 + .4))
    need = W * 1.35 + L * B * .28                                                   # her, the uneven load, the platform's own weight
    pairs = int(s["pairs"] or 0)
    if not pairs:
        cap = next((c for c in HOISTS if need / (2 * c) * (4.4 + 2.2 * k) <= L), HOISTS[-1])
        pairs = max(3, math.ceil(need / (2 * cap)))
        pairs = max(pairs, math.ceil(L / 9.0))
    cap = need / (2 * pairs)
    cap = next((c for c in HOISTS if c >= cap), math.ceil(cap / 50) * 50)
    pitch = L / pairs
    X = (np.arange(pairs) + .5) * pitch - L - 1.0                                   # the platform ends 1 m before the yard
    mid = -L / 2 - 1.0
    hp, zr = .9 + 1.1 * k, .14
    t, zk = cradle_high(k)
    zk += zr
    at = np.array([xs_, 0.0, zk - boat.bottom])
    deep = boat.draught + zk + .5                                                   # the platform's deck so far under water
    pier = 3.6 + 2.2 * k
    Rs = .20 + .12 * k                                                              # the hoists' rope wheels; four falls side by side, 2 Rs apart
    yf = B / 2 + .25                                                                # the first of them, where the rope ends
    yh = B / 2 + 1.0 + .8 * k
    # the platform
    zl = -.22 + Rs + .10                                                            # the lower wheels, on the girders' ends
    main = b.piece("lift main beam", lambda: [S.beam("MAIN BEAM", "dock_side", (0, -yf - 6 * Rs - .06, -hp / 2 - .22), (0, yf + 6 * Rs + .06, -hp / 2 - .22), hp, .42 + .2 * k, ribs=1.6), *lower_wheels(yf, Rs, zl, k)])
    for x in X:
        b.put(main, (x, 0, 0), 0, "platform")
    for y in (*gauge, -B / 2 + .3, B / 2 - .3):
        b.add(S.beam("LONG BEAM", "dock_side", (mid - L / 2, y, -.45), (mid + L / 2, y, -.45), .55, .3), node="platform")
    lay = sorted({-B / 2, *(g + d for g in gauge for d in (-.32, .32)), B / 2})
    lay = [(a, e) for a, e in zip(lay, lay[1:]) if e - a > .7]
    n = max(1, round(L / 2.4))
    for a, e in lay:                                                               # timber decks between the rails
        q = b.piece(f"lift deck {e - a:.2f}", lambda a=a, e=e: [S.box("DECK PLANK", "old_timber", (.29, e - a, .09), ((i + .5) * .30 * L / n / 2.4 - L / n / 2, 0, -.05)) for i in range(1 if S.light() else 8)] if not S.light()
                    else S.box("DECK", "old_timber", (L / n, e - a, .09), (0, 0, -.05)))
        for i in range(n):
            b.put(q, (mid - L / 2 + (i + .5) * L / n, (a + e) / 2, 0), 0, "platform")
    for g in gauge:
        b.add(S.on("RAIL BEAM", "dock_side", mid - L / 2, mid + L / 2, g - .30, g + .30, -.20, .0), node="platform")
        S.rails(b, (mid - L / 2, g, 0), (mid + L / 2 - .17, g, 0), zr, "platform")
    b.add(S.handrail([(mid - L / 2 + .1, -B / 2 + .15, 0), (mid - L / 2 + .1, B / 2 - .15, 0)], mat="yellow", foot=0), node="platform")
    # the piers with their hoists
    y0 = yh + .75
    r = .30 + .30 * k
    zt = wet - deep - hp - 3
    zu = S.winch_high(r) + r * 1.10 - Rs                                            # the upper wheels: the rope runs level from the last to the drum
    pierk = b.piece("hoist", lambda: hoist(r, y0 + pier * .42, yf, Rs, zu, y0, k))
    upper = b.piece("hoist wheel", lambda: [p.moved(S.rotation((0, 0, 1), 90)) for p in S.sheave(Rs, .09, "grey")])
    for q in (1, -1):
        ya, ye = sorted((q * y0, q * (y0 + pier)))
        if b.ground:
            b.add(S.on("PIER DECK", "concrete", mid - L / 2 - 2, 0, ya, ye, -1.1, 0), S.on("PIER BEAM", "precast", mid - L / 2 - 2, 0, *sorted((q * y0, q * (y0 + .8))), -1.9, -1.1), node="ground")
            pile = b.piece("pier pile", lambda: S.pile(.42 + .2 * k, zt, -1.05, "precast", ""))
            for x in X:
                for y in (q * (y0 + .55), q * (y0 + pier - .6)):
                    b.put(pile, (x, y, 0), 0, "ground")
            tyre = b.piece("tyre", S.tyre)
            for x in X[::2]:
                b.put(tyre, (x + pitch / 2, q * (y0 - .16), -1.3), 90 if q < 0 else -90, "ground")
        b.add(S.handrail([(mid - L / 2 - 1.8, q * (y0 + pier - .15), 0), (-.4, q * (y0 + pier - .15), 0)]), node="ground")
        for i, x in enumerate(X):
            y = q * (y0 + pier * .42)
            b.put(pierk, (x, y, 0), 0, "ground", flip=q < 0)
            b.put(b.piece("hoist drum", lambda: [p.moved(S.rotation((0, 0, 1), 90)) for p in S.drum(r, 1.2 + r, .024 + .020 * k, "blue")]), (x, y, S.winch_high(r)), 0, f"hoist {i + 1}{'ps'[q < 0]}")
            for j in range(4):                                                      # dead end, down and up, down and up, over the last wheel to the drum
                yy = q * (yf + 2 * Rs * j)
                b.rope("lift rope", (x, yy, zu), (x, yy, zl), "", "platform", .012 + .010 * k)
            nm = f"{i + 1}{'ps'[q < 0]}"
            for f, yw in ((2, yf + 3 * Rs), (4, yf + 7 * Rs)):                      # they turn as fast as the rope runs over them
                b.put(upper, (x, q * yw, zu), 0, f"wheel {f} {nm}")
                b.move(f"wheel {f} {nm}", "platform", "turn", (1, 0, 0), (x, q * yw, zu), q * math.degrees(f / Rs))
            b.move(f"hoist {nm}", "platform", "turn", (1, 0, 0), (x, y, S.winch_high(r)), q * math.degrees(4 / (r * 1.05)))
        b.put(b.piece("lamp post", S.lamp_post), (mid - L / 2 - 1, q * (y0 + pier - .7), 0), 0, "ground")
    b.put(b.piece("control house", lambda: S.house(3.2, 5.0, 2.8, "white", windows=2)), (3.6, -(y0 + pier * .5), 0), 0, "ground")
    # her cradles, and the yard they roll into
    nc = max(3, round(keel.length / (3.4 + 2.8 * k)) + 1)
    half = max(boat.beam * .44, gauge[-1] + .5)
    blocks = 0
    Xc = C.spread(keel.x0 + 1.4 + at[0], keel.x1 - 1.4 + at[0], keel.length / nc, nc)[:nc]
    for x in Xc:
        blocks += bogies(b, boat, at, x, zr, gauge, half, "cradle", k, roll=[("cradle", 1)])[2]
    haul = L + 6 + boat.length * .1
    nf = int(s["field"])                                                            # berths beside the way ashore: she goes on sideways
    pitch_y = round(boat.wide + 7 + 3 * k, 1)
    lanes = [q * pitch_y * (i // 2 + 1) for i in range(nf) for q in ((1, -1)[i % 2],)]
    free = [y for y in lanes if y > 0]                                              # ships stand in the others: nothing passes them
    w_ = (1.0 + .7 * k) * 1.5 + .16                                                 # the carriers' bed; its pit is a hand wider
    dp, half_ = .50 + .16 * k, half + .25
    ya, ye = min([*lanes, 0]) - half_ - .4, max([*lanes, 0]) + half_ + .4
    yc = -half_ - .4 if len(free) < len(lanes) else ya                                # up to here the pits lie open; further on under covers
    pits = [(x + haul - w_ / 2 - .05, x + haul + w_ / 2 + .05) for x in sorted(Xc)] if nf else []
    if b.ground:
        x1, y1 = haul + 14, y0 + pier + 30
        if nf:
            x1, y1 = haul + boat.length * .5 + 20, max(y1, max(lanes) + pitch_y * .5 + 18)
        b.add(S.land([(-.0, -y1), (x1, -y1), (x1, y1), (0, y1)], [[(u, ya), (v, ya), (v, ye), (u, ye)] for u, v in pits], bottom=wet - 6), node="ground")
        S.quay_wall(b, 0, -y1, -(y0 + pier), wet, step=8, deep=5)
        S.quay_wall(b, 0, y0 + pier, y1, wet, step=8, deep=5)
        b.add(S.on("LIFT SILL", "precast", -.35, .5, -y0, y0, -1.4, .01), node="ground")
        ends = [.35, *(v for pit in pits for v in pit), x1 - 4]
        for g in gauge:
            for d in (-.35, .35):
                b.add([S.on("RAIL SLOT", "dark", u, v, *sorted((g + d * .3, g + d * .42)), 0, .006) for u, v in zip(ends[::2], ends[1::2])], node="ground")
            for u, v in zip(ends[::2], ends[1::2]):
                S.rails(b, (u, g, .0), (v, g, .0), zr, pad=0)
        # a nose under every rail bridges the gap to the platform; it swings aside on its pin before the platform goes down
        for i, g in enumerate(gauge):
            nn, way = f"nose {i + 1}", 1 if g >= 0 else -1
            b.add(S.box("NOSE BEAM", "yellow", (1.46, .24, .070), (-.41, g, .047), .006), S.box("NOSE RAIL", "rail_top", (1.48, .072, .058), (-.41, g, .111), .004), S.disc("NOSE PIN", "steel", (.12, g, .046), .07, .096, n=20), S.box("NOSE GRIP", "red", (.16, .02, .05), (-.80, g + way * .13, .05), .004), node=nn)
            b.add(S.disc("NOSE SEAT", "steel", (.12, g, .011), .17, .003, n=28), S.box("NOSE STOP", "red", (.06, .10, .12), (.40, g + way * .55, .06), .008), node="ground")
            b.move(nn, "platform", "turn", (0, 0, 1), (.12, g, 0), table=((-(deep - wet), -90 * way), (-.5, -90 * way), (0, 0)))
    b.control("platform", "Platform", -(deep - wet), 0.0, 0.0, "m", .004)
    b.control("cradle", "Cradles ashore", 0, haul, 0.0, "m", .10)
    if nf:
        b.control("aside", "Aside to a berth", 0.0, max(free), 0.0, "m", .08)
        Rc = .15 + .04 * k
        zc = -dp + .10 + Rc
        carr = b.piece("carrier", lambda: carrier(w_, half_, gauge, zr, zc, Rc, k))
        cwheel = b.piece("carrier wheel", lambda: [p.moved(S.rotation((0, 0, 1), 90)) for p in S.rail_wheel(Rc, .09)])
        cy = C.spread(-half_ + .6, half_ - .6, 2.4)
        for u, v in pits:                                                           # a carrier in a pit takes each cradle sideways, wheels and all
            x = (u + v) / 2
            b.add(S.on("PIT FLOOR", "concrete", u, v, ya, ye, -dp - .3, -dp), [S.on("PIT EDGE", "steel", e_ - .06, e_ + .06, ya, ye, -.03, .003) for e_ in (u - .06, v + .06)], [S.on("PIT RAIL", "rail_top", x + e_ * w_ * .36 - .035, x + e_ * w_ * .36 + .035, ya, ye, -dp, -dp + .10) for e_ in (1, -1)], node="ground")
            if yc > ya:
                n_ = max(1, round((yc - ya) / 2.0))
                cov = b.piece("pit cover", lambda: [S.box("PIT COVER", "rust", (v - u - .01, (yc - ya) / n_ - .015, .03), (0, 0, -.015)), *(S.box("COVER RIB", "rust", (v - u - .10, .02, .10), (0, e_ * (yc - ya) / n_ * .3, -.08)) for e_ in (1, -1)), S.box("LIFT SLOT", "dark", (.14, .04, .003), (0, 0, .001))])
                for m_ in range(n_):
                    b.put(cov, (x, ya + (m_ + .5) * (yc - ya) / n_, 0), 0, "ground")
            b.put(carr, (x, 0, 0), 0, "carrier")
            for y in cy:
                for e_ in (1, -1):
                    b.put(cwheel, (x + e_ * w_ * .36, y, zc), 0, f"carrier axle {y:.2f}")
        b.move("carrier", "aside", axis=(0, 1, 0))
        for y in cy:
            b.move(f"carrier axle {y:.2f}", "aside", "turn", (-1, 0, 0), (0, y, zc), math.degrees(1 / Rc), "carrier")
        off = (Xc[1] - Xc[0]) / 2                                                    # a parked ship stands clear of the pits
        for i, y in enumerate(sorted(lanes)):
            ends = [haul + min(Xc) - 3, *(v for pit in pits for v in pit), haul + max(Xc) + off + 4]
            for g in gauge:                                                         # rails along the berths, up to every pit
                for u, v in zip(ends[::2], ends[1::2]):
                    S.rails(b, (u, y + g, .0), (v, y + g, .0), zr, pad=0)
            M = np.eye(4)
            M[:3, 3] = (at[0] + haul + off, y, at[2])
            if y < 0:                                                               # another ship stands there on her own cradles
                b.berths.append(M)
                for x in Xc:
                    F2 = np.eye(4)
                    F2[:3, 3] = (haul + off, y, 0)
                    with b.tilted(F2):
                        bogies(b, boat, at, x, zr, gauge, half, "ground", k)
            if not S.light():
                b.add(D.text(f"BERTH {i + 1}", 1.6, (haul + Xc[-1] + off + 6, y, .006), (0, 0, 1), (1, 0, 0), "yellow"), node="ground")
                if y < 0:
                    D.workplace(b, haul + Xc[0], haul + Xc[-1], y - half - 2.0, 1, high=min(8.0, max(2, zk + (boat.top - boat.bottom) * .5)), every=17, seed=i)
    b.move("platform", "platform")
    b.move("cradle", "platform")
    b.move("cradle", "cradle", axis=(1, 0, 0))
    if nf:
        b.move("cradle", "aside", axis=(0, 1, 0))
        b.notes.append("Roll her all the way ashore before she goes aside.")
    b.motions.sort(key=lambda m: m.node not in ("cradle", "platform", "carrier"))       # what others ride on moves first
    if not S.light():
        for i, x in enumerate(X):
            for q in (1, -1):
                y = q * (y0 + pier * .42)
                b.add(D.text(f"{i + 1}{'PS'[q < 0]}", .34 + .2 * k, (x, q * (y0 + pier - .62), .008), (0, 0, 1), (0, q, 0)), node="ground")
                b.small("hoist box", lambda: [*S.cabinet(.55, .35, 1.25, "grey"), S.tube("HOIST CABLE", "black", [(0, -.18, .3), (.1, -.5, .05), (.2, -.75, .025), (-pitch * .1, -.8, .025)], .022, 7, spline=4)], (x + pitch * .36, q * (y0 + pier - .55), 0), 0 if q > 0 else 180)
            if i % 2:
                b.add(S.box("CAPACITY PLATE", "white", (.9, .02, .36), (x, -yf - 6 * Rs - .07, -hp / 2 - .2)), D.text(f"{cap} T", .24, (x, -yf - 6 * Rs - .085, -hp / 2 - .2), (0, -1, 0), mat="black"), node="platform")
        for q in (1, -1):
            D.run_tray(b, (mid - L / 2, q * (y0 + pier - .28), 0), (-.6, q * (y0 + pier - .28), 0))
            b.put(b.piece("lifebuoy", D.lifebuoy), (mid - L * .2, q * (y0 + pier - .5), 0), 90 * q, "ground")
            b.put(b.piece("lifebuoy", D.lifebuoy), (mid + L * .3, q * (y0 + pier - .5), 0), 90 * q, "ground")
        for x in np.arange(mid - L / 2 + 6, mid + L / 2, 12):
            D.gutter(b, (x - .7, B / 2 - .75, 0), (x + .7, B / 2 - .75, 0), "platform", .3)
        b.person("PANEL", (1.3, -(y0 + pier * .5), 0), 0, look=2)
        b.person("STANDING", (mid + L * .2, y0 + pier * .85, 0), -90, outfit="OFFSHORE", look=0)
        b.person("POINTING", (1.4, half + 2.0, 0), 180, look=1)
        b.person("KNEELING", (1.9, -half - 1.2, 0), 140, look=3)
        D.clutter(b, [("mast", 9, y0 + pier + 9, 180), ("mast", 9, -y0 - pier - 9, 0), ("fire", 1.6, y0 + pier + 1, 180), ("skip", 8, -y0 - pier - 3, 90), ("wire", 2.2, y0 + 1, 0), ("timber", 4.4, y0 + 1.4, 10), ("puddle2", 7, half + 3, 30), ("oil", 3, -2, 0), ("weeds2", 5, -half - 4, 0), ("barrier", .9, y0 + pier + 3.4, 0), ("barrier", .9, -y0 - pier - 3.0, 0)])
        b.small("lift sign", lambda: D.sign([f"SHIP LIFT  {round(2 * pairs * cap / 100) * 100:,} T".replace(",", " "), "KEEP OFF THE PLATFORM"], 4.4, 1.1, "blue", "white", 2.6, .42), (.9, -y0 - pier - 7.5, 0))
    b.rest = Rest(tuple(at), 0.0, "cradle")
    b.grown["platform"] = -.9
    b.notes.append("Lower the platform only with the cradles on it.")
    b.facts.update(transfer_berths=nf, platform=(float(L), B), hoists=2 * pairs, hoist=cap, lifts=round(2 * pairs * cap - L * B * .28), cradles=len(Xc), blocks=blocks, rails=len(gauge), depth=round(deep, 1), pitch=round(pitch, 1))


def lower_wheels(yf, Rs, z, k):
    """Two rope wheels on each end of a platform girder, between cheeks welded to its top."""
    out = []
    for q in (1, -1):
        for j in (1, 5):
            y = q * (yf + j * Rs)
            out += [p.moved(S.rotation((0, 0, 1), 90), (0, y, z)) for p in S.sheave(Rs, .09, "grey")]
            out += [S.disc("LOWER PIN", "steel", (0, y, z), Rs * .20, .34, "x", 18)] + [S.tube("ROPE BEND", "rope_wire", [(0, y - Rs * math.cos(a), z - Rs * math.sin(a)) for a in np.linspace(0, math.pi, 13)], .012 + .010 * k, 6)]
        a, e = sorted((q * (yf - Rs * .15), q * (yf + 6 * Rs + .02)))
        for d in (1, -1):
            out += [S.sheet("LOWER CHEEK", "dock_side", [(d * .13, a, -.23), (d * .13, e, -.23), (d * .13, e - Rs * .45, z + Rs * .5), (d * .13, a + Rs * .45, z + Rs * .5)], .03)]
            out += [S.box("KEEPER", "steel", (.012, Rs * .7, .05), (d * .152, q * (yf + j * Rs), z + Rs * .26)) for j in (1, 5)]
        out += [S.box("CHEEK TIE", "dock_side", (.24, .04, Rs * .7), (0, q * (yf + 3 * Rs), z - Rs * .55), .004)]
    return out


def hoist(r, yd, yf, Rs, zu, y0, k):
    """One hoist on the pier, its drum along x at the piece's middle. A head of two cheeks reaches out over the platform's side: the rope's dead end with its load
    cell, a wheel that turns it round and one that leads it level to the drum."""
    w, e, rr = 1.2 + r, .15, .012 + .010 * k
    Y_ = lambda y: y - yd                                                           # noqa: E731
    out = [q.moved(S.rotation((0, 0, 1), 90)) for q in S.winch_frame(r, w, "blue")]
    yi, yo = Y_(yf) - .22, Y_(yf + 7 * Rs) + Rs * .9                                 # the head's two ends
    foot = max(yo, Y_(y0) + .75)
    for d in (1, -1):
        out += [S.sheet("HEAD CHEEK", "blue", [(d * e, yi, zu - .12), (d * e, yi, zu + .14), (d * e, yo, zu + Rs * .55), (d * e, yo, zu - Rs * .8), (d * e, Y_(y0) + .1, zu - Rs * .9)], .03),
                S.bar("HEAD POST", "blue", (d * (e + .055), Y_(y0) + .32, .04), (d * (e + .055), Y_(y0) + .32, zu + Rs * .3), .16, .08), S.bar("HEAD STAY", "blue", (d * (e + .055), foot + .10, .05), (d * (e + .055), yo - .06, zu - Rs * .1), .14, .08),
                S.box("HEAD BASE", "blue", (.30, foot - Y_(y0) + .14, .04), (d * (e + .10), (foot + Y_(y0) + .32) / 2 - .02, .02), .004), S.join(S.hexes("BASE BOLT", [(d * (e + .19), y, .04) for y in (Y_(y0) + .20, foot + .12)], (0, 0, 1), .028, .03), "BASE BOLTS")]
        out += [S.box("KEEPER", "steel", (.012, Rs * .7, .05), (d * (e + .021), Y_(yf + j * Rs), zu + Rs * .26)) for j in (3, 7)]
    out += [S.disc("HEAD PIN", "steel", (0, Y_(yf + j * Rs), zu), Rs * .14, 2 * e + .10, "x", 18) for j in (3, 7)]
    out += [S.disc("LOAD CELL", "yellow", (0, Y_(yf), zu), .055, 2 * e + .12, "x", 20), S.revolve("ROPE SOCKET", "steel", [(0, -.26), (rr * 1.5, -.26), (rr * 2.6, -.05), (rr * 2.6, .0), (0, .0)], 18, "z").moved(t=(0, Y_(yf), zu)),
            S.tube("CELL CABLE", "black", [(e + .055, Y_(yf), zu), (e + .06, Y_(yf) + .06, zu + .09), (e + .028, Y_(yf) + .3, zu + .10), (e + .028, yo - .2, zu + Rs * .42)], .008, 5, spline=3)]
    out += [S.tube("ROPE BEND", "rope_wire", [(0, Y_(yf + 3 * Rs) - Rs * math.cos(a), zu + Rs * math.sin(a)) for a in np.linspace(0, math.pi, 13)], rr, 6),
            S.tube("ROPE BEND", "rope_wire", [*((0, Y_(yf + 7 * Rs) - Rs * math.cos(a), zu + Rs * math.sin(a)) for a in np.linspace(0, math.pi / 2, 8)), (0, 0, zu + Rs)], rr, 6)]
    out += [S.box("HEAD COVER", "blue", (2 * e + .05, Rs * 1.5, .02), (0, Y_(yf + 7 * Rs), zu + Rs + .10), .004)] + [S.bar("COVER LEG", "blue", (d * (e + .02), Y_(yf + 7 * Rs) + f * Rs * .5, zu + Rs * .3), (d * (e + .02), Y_(yf + 7 * Rs) + f * Rs * .5, zu + Rs + .10), .05, .012) for d in (1, -1) for f in (1, -1)]
    out += S.flange_plate("BED PLATE", "grey", (0, 0, 0), w * 1.5, r * 4.2, .05, r=.03)
    return out


def carrier(w, half, gauge, zr, zc, R, k):
    """A low bed that takes one cradle across: rails on its deck level with the yard's, two long side boxes on wheels in the pit."""
    top = zc + R + .03
    out = [S.box("CARRIER DECK", "orange", (w, 2 * half, .04), (0, 0, -.02), .006)]
    out += [S.box("CARRIER SIDE", "orange", (.05, 2 * half, -.04 - zc + R * .5), (q * (w * .36 + f * .085), 0, (-.04 + zc - R * .5) / 2), .008) for q in (1, -1) for f in (1, -1)]
    out += [S.box("CARRIER CROSS", "orange", (w * .72 - .22, .10, max(.05, -.04 - top)), (0, y, (-.04 + top) / 2), .006) for y in np.linspace(-half + .3, half - .3, max(3, round(half)))]
    for g in gauge:
        out += [S.box("CARRIER RAIL", "rail_top", (w, .072, zr), (0, g, zr / 2), .004), *(S.box("RAIL CLIP", "steel", (.10, .07, .03), (x, g + q * .07, .015)) for x in (-w * .35, 0, w * .35) for q in (1, -1))]
    out += [S.box("CARRIER END", "yellow", (w, .04, .16), (0, q * (half + .02), -.10), .006) for q in (1, -1)] + [S.box("END BUFFER", "black", (.18, .06, .12), (x, q * (half + .07), -.10), .02) for x in (-w * .3, w * .3) for q in (1, -1)]
    return out


# ------------------------------------------------------------------------------------------------ the floating dock
def floating_dock(b, boat, s):
    wet, W = b.water, boat.weight
    k = size(W)
    keel = boat.keel[0]
    L = round(max(keel.length + 6, boat.length * .92), 0)
    inside = round(boat.wide + 3.0 + 1.4 * k, 1)
    ww = round(2.2 + 1.4 * k, 1)                                                   # a side wall's thickness
    B = inside + 2 * ww
    hb = 1.1 + .35 * k                                                             # keel blocks
    load, steel = W * 1.05, .42 * L * B * .75 + L * 9
    hf = round(max(1.8, (load + steel) / (1.025 * L * B) + .35 + .02 * B), 1)       # the floor carries dock and ship and stays dry
    free = .35                                                                     # its deck over the water when up
    sunk = boat.draught + hb + .45                                                 # water over the floor when she comes in
    high = round(hf + sunk + 1.2 + .4 * k, 1)                                       # keel to the walls' deck
    z0 = wet + free                                                                 # the floor's deck
    W_ = "dock"
    zb = z0 - hf
    n = max(3, round(L / 24))
    b.add(S.plate("PONTOON", "dock_side", [(-B / 2, zb + .4), (-B / 2 + .4, zb), (B / 2 - .4, zb), (B / 2, zb + .4), (B / 2, z0 - .02), (-B / 2, z0 - .02)], S.FRONT, -L / 2, L / 2, 0.0),
          S.on("DOCK FLOOR", "dock_deck", -L / 2, L / 2, -inside / 2, inside / 2, z0 - .03, z0), node=W_)
    top = zb + high
    for q in (1, -1):
        ya, ye = sorted((q * inside / 2, q * B / 2))
        slope = .5
        o = [(q * inside / 2, z0 - .05), (q * B / 2, z0 - .05), (q * B / 2, top), (q * (inside / 2 + slope * .4), top)]
        b.add(S.plate("SIDE WALL", "dock_wall", o if q > 0 else o[::-1], S.FRONT, -L / 2 + 1.5, L / 2 - 1.5, 0.0), S.on("WALL DECK", "dock_deck", -L / 2 + 1.5, L / 2 - 1.5, ya + .1, ye, top, top + .02), node=W_)
        yi = lambda z, q=q: q * (inside / 2 + slope * .4 * (z - z0) / (top - z0))    # noqa: E731
        for z in np.arange(z0 + 1.6, top - .5, 2.2 + k):                               # rubbing timbers inside, wales outside
            b.add(S.bar("WALL FENDER", "old_timber", (-L / 2 + 1.6, yi(z) - q * .08, z), (L / 2 - 1.6, yi(z) - q * .08, z), .16, .28), node=W_)
        for z in (top - .5, (top + z0) / 2):
            b.add(S.bar("WALE", "dock_side", (-L / 2 + 1.5, q * (B / 2 + .06), z), (L / 2 - 1.5, q * (B / 2 + .06), z), .14, .30), node=W_)
        ry = q * (inside / 2 + slope * .4 + .22), q * (B / 2 - .16)
        b.add([S.handrail([(-L / 2 + 1.7, y, top + .02), (L / 2 - 1.7, y, top + .02)], step=2.2) for y in ry], node=W_)
        # draught figures' boards, doors, valves, pumps
        for x in (-L / 2 + 3, L / 2 - 3):
            for i in range(int(high * .8)):
                b.add(S.box("DRAUGHT MARK", "white", (.34, .02, .10), (x, yi(z0 + .5 + i) - q * .03, z0 + .5 + i)), node=W_)
        m = max(2, round(L / 30))
        for x in (np.arange(m) + .5) * L / m - L / 2:
            pump = b.piece("dock pump", lambda: [S.disc("PUMP MOTOR", "green", (0, 0, .95), .30, .9, "z", 24), S.disc("MOTOR CAP", "green", (0, 0, 1.44), .33, .10, "z", 24), S.disc("PUMP STOOL", "grey", (0, 0, .25), .38, .5, "z", 24),
                                                 S.box("VALVE WHEEL POST", "red", (.12, .12, 1.0), (.9, 0, .5), .02), S.disc("VALVE WHEEL", "red", (.9, 0, 1.04), .26, .05, "z", 24), S.box("HATCH", "grey", (.9, .8, .22), (-1.0, 0, .11), .04)])
            b.put(pump, (x, q * (inside / 2 + ww * .52), top + .02), 0, W_)
            out = b.piece("pump outlet", lambda: [S.revolve("OUTLET", "grey", [(.22, 0), (.30, 0), (.30, .5), (.22, .5)], 24, "y", closed=True), S.box("RUST RUN", "rust", (.34, .008, 1.1), (0, .004, -.85))])
            b.put(out, (x, q * (B / 2 - .02), zb + hf + .5), 0, W_, flip=q < 0)
        for x in (-L / 2 + 2.6, L / 2 - 2.6):
            b.add(S.ladder((x, yi(z0) - q * .14, z0), (x, yi(top) - q * .14, top + .9), .42, "yellow", (0, q)), node=W_)
        b.add(S.stairs((-q * (L / 2 - 9), q * (inside / 2 - .75), z0), (-q * (L / 2 - 9) + q * (top - z0) * 1.05, q * (inside / 2 - .75), top), .8, "grey"),
              S.on("STAIR LANDING", "grey", *sorted((-q * (L / 2 - 9) + q * (top - z0) * 1.05, -q * (L / 2 - 9) + q * ((top - z0) * 1.05 + 1.2))), *sorted((q * (inside / 2 - 1.2), q * (inside / 2 + .3))), top - .08, top + .02), node=W_)
        capstan = b.piece("capstan", lambda: S.revolve("CAPSTAN", "green", [(0, 0), (.42, 0), (.42, .12), (.22, .22), (.18, .55), (.30, .78), (.30, .88), (0, .9)], 28, "z"))
        for x in (-L / 2 + 4.6, 0, L / 2 - 4.6):
            b.put(capstan, (x, q * (B / 2 - .7), top + .02), 0, W_)
        tyre = b.piece("tyre", S.tyre)
        for x in (np.arange(n) + .5) * L / n - L / 2:
            b.put(tyre, (x, q * (B / 2 + .24), z0 + .3), 90 if q > 0 else -90, W_, stretch=(1.2, 1.2, 1.2))
    for x in np.arange(1, n) * L / n - L / 2:                                          # the floor's joints between the sections
        b.add(S.on("SECTION JOINT", "dark", x - .05, x + .05, -inside / 2, inside / 2, z0, z0 + .004), node=W_)
    b.put(b.piece("dock control", lambda: S.house(3.0, 3.4, 2.7, "white", windows=2)), (-L * .18, -(inside / 2 + ww * .5 + .1), top + .02), -90, W_)
    at = np.array([-boat.mid, 0.0, z0 + hb - boat.bottom])
    nk = C.keel_blocks(b, boat, at, z0, 1.15 + .15 * k, .55 + .15 * k, 1.1 + .4 * k, W_)
    nb = C.bilge_blocks(b, boat, at, z0, 4.2, .8 + .2 * k, 1.0 + .3 * k, W_)
    # its crane runs on one wall
    if s["crane"] != "none":
        g = ww - .7
        for i, q in enumerate((1, -1) if s["crane"] == "both" else (1,)):
            yc = q * (inside / 2 + .2 + ww / 2)
            for d in (-g / 2, g / 2):
                S.rails(b, (-L / 2 + 3, yc + d, top + .02), (L / 2 - 3, yc + d, top + .02), .10, W_, pad=0)
            dock_crane(b, "crane" if i == 0 else "crane 2", (-L * .25 + i * L * .5, yc, top + .12), boat.wide * .75 + 6, 4.6 + 2 * k, g, -90 * q, W_, (-L * .25 + 6, L * .75 - 9) if i == 0 else (-L * .75 + 9, L * .25 - 6), k * .6)
    # what holds it
    if b.ground:
        for x in (-L * .32, L * .32):
            y = B / 2 + 1.9
            b.add([q.moved(t=(x + d, y + e, 0)) for d, e in ((-1.2, 0), (1.2, 0), (0, 1.6)) for q in S.pile(.40, wet - 14, wet + high * .5 + 5, "sheet_pile", "")], S.box("DOLPHIN CAP", "concrete", (4.4, 4.0, 1.0), (x, y + .5, wet + high * .5 + 5), .08), node="ground")
            b.add(S.box("GUIDE ARM", "dock_side", (.4, 1.4, .5), (x - .5, B / 2 + .7, top - 1.4), .03), S.box("GUIDE ARM", "dock_side", (.4, 1.4, .5), (x + .5, B / 2 + .7, top - 1.4), .03), node=W_)
        yq = -(B / 2 + 6)
        F = np.eye(4)
        F[:3, :3] = S.rotation((0, 0, 1), -90)
        F[:3, 3] = (0, yq, 0)
        b.add(S.land([(-L / 2 - 30, yq - 60), (L / 2 + 30, yq - 60), (L / 2 + 30, yq), (-L / 2 - 30, yq)], bottom=wet - 9), node="ground")
        with b.tilted(F):
            S.quay_wall(b, 0, -L / 2 - 30, L / 2 + 30, wet, step=9, deep=9)
        b.put(b.piece("lamp post", S.lamp_post), (L * .3, yq - 3, 0), -90, "ground")
    if not S.light():
        hw = boat.wide / 2
        D.workplace(b, -L * .40, L * .40, -hw - .9, 1, W_, z0, high=min(8.0, max(2, hb + (boat.top - boat.bottom) * .5)), every=16)
        D.workplace(b, -L * .34, L * .40, hw + .9, -1, W_, z0, high=0, every=22, seed=1)
        for q in (1, -1):
            for x in (-L / 2 + 6, 0, L / 2 - 6):
                b.put(b.piece("lifebuoy", D.lifebuoy), (x, q * (inside / 2 + .55), top + .02), 90 * q, W_)
            D.run_tray(b, (-L / 2 + 3, q * (B / 2 - .38), top + .02), (L / 2 - 3, q * (B / 2 - .38), top + .02), W_, .24)
            h_ = min(2.6, high * .22)                                               # her name along her side
            b.add(D.text("DOCK 4", h_, (0, q * (B / 2 + .015), (top + z0) / 2 + .1), (0, q, 0)), node=W_)
            for x in (-L / 2 + 1.48, L / 2 - 1.48):                                 # a hazard band on the walls' ends, a lamp over them
                s_ = 1 if x > 0 else -1
                b.add([S.box("HAZARD BAND", ("red", "white")[i % 2], (.02, ww * .8, .5), (x + s_ * .012, q * (inside / 2 + ww / 2 + .05), z0 + 1.2 + i * .5)) for i in range(5)], node=W_)
                b.small("dock lamp", lambda: S.lamp_post(5.0), (x - s_ * .6, q * (B / 2 - .5), top + .02), 180 if x > 0 else 0, W_)
            for x in np.arange(-L / 2 + 8, L / 2 - 6, 13):
                b.small("dock vent", lambda: [S.tube("VENT", "yellow", [(0, 0, 0), (0, 0, .7), (0, .11, .86), (0, .25, .80), (0, .27, .66)], .055, 12, spline=4)], (x, q * (B / 2 - .75), top + .02), 0, W_)
        D.gangway(b, (0, -B / 2 - .1, top + .05), (2.0, -B / 2 - 6.6, .15), W_, 1.1)
        b.person("POINTING", (L * .22, -(inside / 2 + ww * .5), top + .02), 90, W_, look=1)
        b.person("STANDING", (-L * .40, inside / 2 + ww * .5, top + .02), -90, W_, "OFFSHORE", 2)
    b.control("sink", "Sinks", -(sunk + free), 0.0, 0.0, "m", .0008)
    b.motions.insert(0, S.Motion(W_, "sink"))
    b.rest = Rest(tuple(at), 0.0, W_)
    b.grown[W_] = z0 - free + .15
    b.facts.update(size=(float(L), round(B, 1), float(high)), inside=inside, floor=hf, lifts=math.ceil(W * 1.05 / 50) * 50, own_weight=round(steel, -1), keel_blocks=nk, bilge_blocks=nb, sinks=round(sunk + free, 1), freeboard_sunk=round(top - (sunk + free) - wet, 1),
                   depth=round(hf + sunk + 1.0, 1), pumps=2 * max(2, round(L / 30)), tanks=2 * n)


KINDS = (
    Kind("ship_lift", "Ship lift", "ship", ship_lift, (Field("field", "Berths beside the way ashore", (("0", "None"), ("2", "Two"), ("4", "Four"))), Field("pairs", "Pairs of hoists", lo=3, hi=40, step=1)), 30000, 230, "A platform between two rows of hoists; she rolls ashore on her cradles.", 2.5, shortest=18, fin=False),
    Kind("floating_dock", "Floating dock", "ship", floating_dock, (Field("crane", "Cranes", (("one", "One"), ("both", "One on each wall"), ("none", "None"))),), 40000, 260, "Its tanks take in water and it sinks; she floats in, the pumps lift both.", 2.5, shortest=18, fin=False),
)
