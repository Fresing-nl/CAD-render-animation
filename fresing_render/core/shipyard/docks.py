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
    at = np.array([mid - (keel.x0 + keel.x1) / 2, 0.0, zk - boat.bottom])
    deep = boat.draught + zk + .5                                                   # the platform's deck so far under water
    pier = 3.6 + 2.2 * k
    yh = B / 2 + 1.0 + .5 * k                                                       # the hoists' ropes
    # the platform
    main = b.piece("lift main beam", lambda: [S.beam("MAIN BEAM", "dock_side", (0, -yh - .5, -hp / 2 - .22), (0, yh + .5, -hp / 2 - .22), hp, .42 + .2 * k, ribs=1.6),
                                             *(S.box("SHEAVE BOX", "dock_side", (.5 + .2 * k, .9, .7 + .3 * k), (0, q * (yh + .1), -.22 - .1), .03) for q in (1, -1))])
    sh = b.piece("lift sheaves", lambda: S.tackle(.26 + .20 * k, 3 if cap < 300 else 4, "grey"))
    for x in X:
        b.put(main, (x, 0, 0), 0, "platform")
        for q in (1, -1):
            b.put(sh, (x, q * yh, .28), 0, "platform")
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
        S.rails(b, (mid - L / 2, g, 0), (mid + L / 2, g, 0), zr, "platform")
    b.add(S.handrail([(mid - L / 2 + .1, -B / 2 + .15, 0), (mid - L / 2 + .1, B / 2 - .15, 0)], mat="yellow", foot=0), node="platform")
    # the piers with their hoists
    y0 = yh + .75
    r = .30 + .30 * k
    zt = wet - deep - hp - 3
    pierk = b.piece("hoist", lambda: hoist(r, yh - y0 - pier * .42, cap))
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
            b.put(b.piece("hoist drum", lambda: [p.moved(S.rotation((0, 0, 1), 90)) for p in S.drum(r, 1.2 + .8 * k, .03 + .02 * k, "blue")]), (x, y, S.winch_high(r)), 0, f"hoist {i + 1}{'ps'[q < 0]}")
            for j, d in enumerate((-.3, -.1, .1, .3)):
                b.rope("lift rope", (x + d * (.8 + .5 * k), q * (yh + .02), .95 + .2 * k), (x + d * (.8 + .5 * k), q * (yh + .02), .28), "", "platform", .014 + .012 * k)
            b.move(f"hoist {i + 1}{'ps'[q < 0]}", "platform", "turn", (1, 0, 0), (x, y, S.winch_high(r)), q * math.degrees(1 / r) * 3)
        b.put(b.piece("lamp post", S.lamp_post), (mid - L / 2 - 1, q * (y0 + pier - .7), 0), 0, "ground")
    b.put(b.piece("control house", lambda: S.house(3.2, 5.0, 2.8, "white", windows=2)), (3.6, -(y0 + pier * .5), 0), 0, "ground")
    # her cradles, and the yard they roll into
    nc = max(3, round(keel.length / (3.4 + 2.8 * k)) + 1)
    half = max(boat.beam * .44, gauge[-1] + .5)
    blocks = 0
    Xc = C.spread(keel.x0 + 1.4 + at[0], keel.x1 - 1.4 + at[0], keel.length / nc, nc)[:nc]
    for x in Xc:
        blocks += bogies(b, boat, at, x, zr, gauge, half, "cradle", k)[2]
    haul = L + 6 + boat.length * .1
    nf = int(s["field"])                                                            # berths beside the way ashore: she goes on sideways
    pitch_y = round(boat.wide + 7 + 3 * k, 1)
    lanes = [q * pitch_y * (i // 2 + 1) for i in range(nf) for q in ((1, -1)[i % 2],)]
    if b.ground:
        x1, y1 = haul + 14, y0 + pier + 30
        if nf:
            x1, y1 = haul + boat.length * .5 + 20, max(y1, max(lanes) + pitch_y * .5 + 18)
        b.add(S.land([(-.0, -y1), (x1, -y1), (x1, y1), (0, y1)], bottom=wet - 6), node="ground")
        S.quay_wall(b, 0, -y1, -(y0 + pier), wet, step=8, deep=5)
        S.quay_wall(b, 0, y0 + pier, y1, wet, step=8, deep=5)
        b.add(S.on("LIFT SILL", "precast", -.35, .5, -y0, y0, -1.4, .01), node="ground")
        for g in gauge:
            for d in (-.35, .35):
                b.add(S.on("RAIL SLOT", "dark", .5, x1 - 4, *sorted((g + d * .3, g + d * .42)), 0, .006), node="ground")
            S.rails(b, (0, g, .0), (x1 - 4, g, .0), zr, pad=0)
    b.control("platform", "Platform", -(deep - wet), 0.0, 0.0, "m", .004)
    b.control("cradle", "Cradles ashore", 0, haul, 0.0, "m", .10)
    if nf:
        b.control("aside", "Aside to a berth", min(lanes) if nf > 1 else 0.0, max(lanes), 0.0, "m", .08)
        e = .5 + .35 * k
        for x in Xc:                                                                # a pair of rails across under every cradle; its bogies turn on the crossings
            for d in (-e, e):
                ya, ye = min([*lanes, 0]) - half - 1, max(lanes) + half + 1
                b.add([S.on("CROSS SLOT", "dark", x + haul + d + g_ - .03, x + haul + d + g_ + .03, ya, ye, 0, .007) for g_ in (-.09, .09)], S.on("CROSS RAIL", "rail_top", x + haul + d - .05, x + haul + d + .05, ya, ye, 0, .010), node="ground")
            for y in (*lanes, 0.0):
                for g in gauge:
                    b.small("turn plate", lambda: [S.disc("TURN PLATE", "rust", (0, 0, .006), .62, .012, "z", 28), S.disc("TURN PIN", "rail_top", (0, 0, .014), .12, .01, "z", 16)], (x + haul, y + g, 0))
        for i, y in enumerate(sorted(lanes)):
            for g in gauge:                                                         # and rails along the berths
                b.add(S.on("BERTH RAIL", "rail_top", haul + Xc[0] - 3, haul + Xc[-1] + 6, y + g - .05, y + g + .05, 0, .010), [S.on("RAIL SLOT", "dark", haul + Xc[0] - 3, haul + Xc[-1] + 6, y + g + d - .03, y + g + d + .03, 0, .007) for d in (-.09, .09)], node="ground")
            M = np.eye(4)
            M[:3, 3] = (at[0] + haul, y, at[2])
            if i % 2 == 0:                                                          # another ship stands there on her own cradles
                b.berths.append(M)
                for x in Xc:
                    F2 = np.eye(4)
                    F2[:3, 3] = (haul, y, 0)
                    with b.tilted(F2):
                        bogies(b, boat, at, x, zr, gauge, half, "ground", k)
            if not S.light():
                b.add(D.text(f"BERTH {i + 1}", 1.6, (haul + Xc[-1] + 9, y, .006), (0, 0, 1), (1, 0, 0), "yellow"), node="ground")
                D.workplace(b, haul + Xc[0], haul + Xc[-1], y - half - 2.0, 1, high=min(8.0, max(2, zk + (boat.top - boat.bottom) * .5)) if i % 2 == 0 else 0, every=17, seed=i)
    b.move("platform", "platform")
    b.move("cradle", "platform")
    b.move("cradle", "cradle", axis=(1, 0, 0))
    if nf:
        b.move("cradle", "aside", axis=(0, 1, 0))
        b.notes.append("Roll her all the way ashore before she goes aside.")
    b.motions.sort(key=lambda m: m.node.startswith("hoist"))
    if not S.light():
        for i, x in enumerate(X):
            for q in (1, -1):
                y = q * (y0 + pier * .42)
                b.add(D.text(f"{i + 1}{'PS'[q < 0]}", .34 + .2 * k, (x, q * (y0 + pier - .62), .008), (0, 0, 1), (0, q, 0)), node="ground")
                b.small("hoist box", lambda: [*S.cabinet(.55, .35, 1.25, "grey"), S.tube("HOIST CABLE", "black", [(0, -.18, .3), (.1, -.5, .05), (.3, -.9, .03), (.4, -1.2, .3)], .022, 7, spline=4)], (x + pitch * .36, q * (y0 + pier - .55), 0), 0 if q > 0 else 180)
                b.small("load cell", lambda: [S.disc("LOAD CELL", "yellow", (0, 0, 0), .10, .22, "z", 16), S.tube("CELL CABLE", "black", [(0, 0, .05), (.2, 0, .1), (.4, 0, -.1)], .008, 5)], (x + .3, q * (yh + .02), .80 + .2 * k))
            if i % 2:
                b.add(S.box("CAPACITY PLATE", "white", (.9, .02, .36), (x, -yh - .52, -hp / 2 - .2)), D.text(f"{cap} T", .24, (x, -yh - .535, -hp / 2 - .2), (0, -1, 0), mat="black"), node="platform")
        for q in (1, -1):
            D.run_tray(b, (mid - L / 2, q * (y0 + pier - .28), 0), (-.6, q * (y0 + pier - .28), 0))
            b.put(b.piece("lifebuoy", D.lifebuoy), (mid - L * .2, q * (y0 + pier - .5), 0), 90 * q, "ground")
            b.put(b.piece("lifebuoy", D.lifebuoy), (mid + L * .3, q * (y0 + pier - .5), 0), 90 * q, "ground")
        for x in np.arange(mid - L / 2 + 6, mid + L / 2, 12):
            D.gutter(b, (x - .7, B / 2 - .75, 0), (x + .7, B / 2 - .75, 0), "platform", .3)
        b.person("PANEL", (1.3, -(y0 + pier * .5), 0), 0, look=2)
        b.person("STANDING", (mid + L * .2, y0 + pier * .85, 0), -90, outfit="OFFSHORE", look=0)
        b.person("POINTING", (1.4, half + 2.0, 0), 180, look=1)
        b.person("KNEELING", (Xc[-2] + 1.6, half + .3, 0), -90, "platform", look=3)
        D.clutter(b, [("mast", 9, y0 + pier + 9, 180), ("mast", 9, -y0 - pier - 9, 0), ("fire", 1.6, y0 + pier + 1, 180), ("skip", 8, -y0 - pier - 3, 90), ("wire", 2.2, y0 + 1, 0), ("timber", 4.4, y0 + 1.4, 10), ("puddle2", 7, half + 3, 30), ("oil", 3, -2, 0), ("weeds2", 5, -half - 4, 0), ("barrier", .9, y0 + pier + 3.4, 0), ("barrier", .9, -y0 - pier - 3.0, 0)])
        b.small("lift sign", lambda: D.sign([f"SHIP LIFT  {round(2 * pairs * cap / 100) * 100:,} T".replace(",", " "), "KEEP OFF THE PLATFORM"], 4.4, 1.1, "blue", "white", 2.6, .42), (.9, -y0 - pier - 7.5, 0))
    b.rest = Rest(tuple(at), 0.0, "cradle")
    b.grown["platform"] = -.9
    b.notes.append("Lower the platform only with the cradles on it.")
    b.facts.update(transfer_berths=nf, platform=(float(L), B), hoists=2 * pairs, hoist=cap, lifts=round(2 * pairs * cap - L * B * .28), cradles=len(Xc), blocks=blocks, rails=len(gauge), depth=round(deep, 1), pitch=round(pitch, 1))


def hoist(r, yr, cap):
    """One hoist on the pier, its drum along x; the ropes go over a head at y = ``yr`` down to the platform."""
    w = 1.2 + r
    out = [q.moved(S.rotation((0, 0, 1), 90)) for q in S.winch_frame(r, w, "blue")]
    z = .95 + r * .6
    out += [S.bar("HEAD BEAM", "blue", (d * w * .55, r * 1.3, .45), (d * w * .55, yr - .25, z), .12, .34) for d in (1, -1)]
    out += [S.bar("HEAD FOOT", "blue", (d * w * .55, yr + .75, 0), (d * w * .55, yr + .15, z - .05), .14, .24) for d in (1, -1)]
    out += [S.sheave(.22 + r * .35, .09, "grey")[0].moved(S.rotation((0, 0, 1), 90), (d * w * .5, yr, z + .05)) for d in (-.75, -.25, .25, .75)] + [S.rod("HEAD PIN", "steel", (-w * .62, yr, z + .05), (w * .62, yr, z + .05), .05, 12)]
    out += [S.rod("ROPE", "rope_wire", (d * w * .4, 0, S.winch_high(r) + r), (d * w * .4, yr, z + .27 + r * .35), .02, 6) for d in (-.5, .5)]
    out += [S.box("ROPE GUARD", "yellow", (w * 1.25, .04, .55), (0, r * 2.0 + .45, .45), .01), S.box("CAP PLATE", "white", (.02, .5, .22), (-w * .62 - .1, 0, r * 1.2), .004)] + S.flange_plate("BED PLATE", "grey", (0, 0, 0), w * 1.5, r * 4.2, .05, r=.03)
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
