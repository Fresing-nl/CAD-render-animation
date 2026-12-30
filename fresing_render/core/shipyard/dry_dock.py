"""The dry dock (task 0900a): a basin in the ground with a gate, her blocks, cranes and pumps. Sizes: ``tasks/0900/REF-yard.md`` part 2."""
from __future__ import annotations

import math

import numpy as np

from . import carry as C
from . import detail as D
from . import kit as S
from .cranes import dock_crane
from .slipways import size
from .spec import Field, Kind, Rest


def dry_dock(b, boat, s):
    wet, k = b.water, size(boat.weight)
    hb = 1.2 + .4 * k                                                              # keel blocks
    floor = round(wet - boat.draught - hb - .5, 1)
    half = round(boat.wide / 2 + 2.2 + 1.8 * k, 1)                                  # half the floor's width
    xh = round(boat.length / 2 + 3 + 4 * k, 1)                                      # the head wall
    t = round(2.6 + 2.2 * k, 1)                                                    # the gate's thickness
    xg = -round(boat.length / 2 + 4 + 5 * k, 1)                                     # the gate's inner face
    if s["gate"] == "leaves":
        t = round((half + .12) / math.cos(math.radians(18)) + 1.3, 1)                  # the walls reach out as far as a leaf is long
    xq = xg - t - 1.2                                                              # the quay's face at the water
    n = max(2, int(-floor / 3.4)) if s["walls"] == "steps" else 0                  # altars: broad steps in the walls
    ds = .8 + .3 * k
    side = [(half, floor)]
    for i in range(n):
        z = floor + (i + 1.15) * -floor / (n + 1.0)
        z = min(z, -1.0)
        side += [(side[-1][0] + .10, z), (side[-1][0] + .10 + ds, z)]
    side += [(side[-1][0] + .10, 0.0)]
    yt = side[-1][0]                                                               # half the width at the ground
    out = yt + 9.5 + 4 * k                                                          # the cranes' lane belongs to the walls' block
    W = "basin"

    def face(z):
        """Half the basin's width at that height: its walls step back."""
        a = next(i for i in range(len(side) - 1) if side[i + 1][1] >= z - 1e-9 and side[i + 1][1] > side[i][1])
        (y0, z0_), (y1, z1_) = side[a], side[a + 1]
        return y0 + (y1 - y0) * (z - z0_) / (z1_ - z0_)
    b.inside.append(W)
    for q in (1, -1):
        o = [(q * y, z) for y, z in side] + [(q * out, 0.0), (q * out, floor - 1.6), (q * half, floor - 1.6)]
        b.add(S.plate("DOCK WALL", "concrete", o if q > 0 else o[::-1], S.FRONT, xg, xh, 0.0), node=W)
        b.add(S.on("COPING", "precast", xg, xh, *sorted((q * yt, q * (yt + .7))), -.02, .10, .02), node="ground")
        b.add(S.handrail([(xg + .5, q * (yt + .35), .10), (xh - .3, q * (yt + .35), .10)], step=2.4), node="ground")
    b.add(S.on("DOCK FLOOR", "concrete", xg - .40 if s["gate"] == "flap" else xq, xg, -half - (1.45 if s["gate"] == "leaves" else .55), half + (1.45 if s["gate"] == "leaves" else .55), floor - 1.6, floor), S.on("DOCK FLOOR", "concrete", xg, xh, -half, half, floor - 1.6, floor), S.on("HEAD WALL", "concrete", xh, xh + 6, -out, out, floor - 1.6, 0.0), S.on("HEAD COPING", "precast", xh, xh + .7, -yt, yt, -.02, .10, .02), node=W)
    b.add(S.handrail([(xh + .35, -yt, .1), (xh + .35, yt, .1)], step=2.4), node="ground")
    D.gutter(b, (xg + 1.2, -half + .8, floor + .004), (xg + 1.2, half - .8, floor + .004), W, .32)      # gratings one can lift lie over the gutters; they run to a sump
    for q in (1, -1):
        D.gutter(b, (xg + 1.7, q * (half - .5), floor + .004), (xh - .6, q * (half - .5), floor + .004), W, .32)
    b.small("sump cover", lambda: [S.box("SUMP FRAME", "rust", (1.3, 1.3, .02), (0, 0, .008)), S.box("SUMP", "dark", (1.2, 1.2, .004), (0, 0, .019)), *(S.box("SUMP PLATE", "galvanised", (.58, 1.16, .012), (d * .30, 0, .027)) for d in (1, -1)), *(S.tube("SUMP GRIP", "rust", [(d * .30, e - .07, .03), (d * .30, e - .05, .055), (d * .30, e + .05, .055), (d * .30, e + .07, .03)], .006, 6) for d in (1, -1) for e in (.4, -.4))], (xg + 2.6, half - 1.5, floor), 0, W)
    for y in (-half + .5, half - .5):                                              # gutters along the floor
        b.add(S.on("GUTTER", "dark", xg + .5, xh - .5, y - .16, y + .16, floor, floor + .006), node=W)
    b.add([S.on("GUTTER", "dark", x - .16, x + .16, -half + .5, half - .5, floor, floor + .006) for x in (xg + 1.2,)], node=W)
    # stairs over the steps, ladders
    for q, x, d in ((1, xh - 2.2, -1), (-1, xh - 2.2, -1), (1, xg + 3.0, 1), (-1, xg + 3.0, 1)):
        ys = [y for y, _z in side]
        if n:
            zz, yy = floor, ys[0]
            for i in range(n + 1):
                z1 = side[2 * i + 1][1] if i < n else 0.0
                y = q * (yy - .45) if i == 0 else q * (yy - ds * .5)
                b.add(S.stairs((x, y, zz), (x + d * (z1 - zz) * .95, y, z1), .75, "galvanised"), node=W)
                zz, yy = z1, side[min(2 * i + 2, len(side) - 1)][0]
        else:
            b.add(S.ladder((x, q * (half - .16), floor), (x, q * (half - .06), 1.0), .45, "yellow", (0, q)), node=W)
    # the entrance: a shoulder all round, sides and bottom, that the gate bears on
    zc, ledge = .25, .55
    jamb = half
    pocket = 1.45 if s["gate"] == "leaves" else ledge                                # how far the walls stand back where the gate works
    for q in (1, -1):
        b.add(S.on("JAMB", "concrete", xg - .35, xg, *sorted((q * jamb, q * out)), floor - 1.6, 0), S.on("SEAT FACE", "steel", xg - .365, xg - .35, *sorted((q * jamb, q * (jamb + .45))), floor, -.2), node=W)
        if s["gate"] != "leaves":
            b.add(S.on("GATE SEAL", "rubber", xg - .42, xg - .365, *sorted((q * (jamb + .12), q * (jamb + .30))), floor + .12, -.3), node=W)
            nose = [(xq, q * (jamb + pocket))]
        else:                                                                      # the leaf folds away into the wall, behind the nose
            nose = [(xq, q * jamb), (xq + .8, q * jamb), (xq + .8, q * (jamb + pocket))]
        b.add(S.land([*nose, (xg - .35, q * (jamb + pocket)), (xg - .35, q * (out + 60)), (xq, q * (out + 60))][::q], bottom=floor - 1.6), node="ground")
        S.quay_wall(b, xq, *sorted((q * (jamb + (.05 if s["gate"] == "leaves" else pocket + .05)), q * (out + 60))), wet, step=9, deep=wet - floor)
        b.add(S.cylinder_fender(.45, 3.0)[0].moved(t=(xq - .5, q * (jamb + pocket + 1.2), wet + .8)), node="ground")
    b.add(S.on("SILL", "precast", xg - .35, xg, -jamb, jamb, floor - .02, floor + .45), node=W)
    if s["gate"] != "leaves":
        b.add(S.on("SEAT FACE", "steel", xg - .365, xg - .35, -jamb, jamb, floor, floor + .45), S.on("GATE SEAL", "rubber", xg - .42, xg - .365, -jamb - .30, jamb + .30, floor + .10, floor + .28), node=W)
    gw, z0, z1 = jamb + .45, floor + .02, zc
    mid = xg - .42 - t / 2
    if s["gate"] == "floating":
        o = [(mid - t / 2, z0 + .8), (mid - t * .32, z0), (mid + t / 2, z0), (mid + t / 2, z1), (mid - t / 2, z1)]
        G = [S.plate("GATE", "dock_side", o, S.SIDE, -gw, gw, 0.0), S.on("GATE DECK", "dock_deck", mid - t / 2, mid + t / 2, -gw, gw, z1, z1 + .02)]
        G += [S.on("GATE WALE", "dock_side", mid - (t / 2 + .07) - .09, mid - (t / 2 + .07) + .09, -gw + .4, gw - .4, z - .14, z + .14) for z in np.arange(z1 - .8, z0 + 1.2, -2.2)]
        G += [S.on("GATE WALE", "dock_side", mid + t / 2 - .02, mid + t / 2 + .16, -jamb + .4, jamb - .4, z - .14, z + .14) for z in np.arange(z1 - .8, z0 + 1.2, -2.2)]
        G += [S.handrail([(mid + e * (t / 2 - .12), -gw + .2, z1 + .02), (mid + e * (t / 2 - .12), gw - .2, z1 + .02)]) for e in (1, -1)]
        for y in (-gw * .5, 0, gw * .5):
            G += [S.disc("VALVE POST", "red", (mid, y, z1 + .5), .07, 1.0, "z", 12), S.disc("VALVE WHEEL", "red", (mid, y, z1 + 1.0), .28, .05, "z", 24), S.box("HATCH", "grey", (.8, .8, .2), (mid + .2, y + 1.2, z1 + .12), .03)]
        G += [S.revolve("INLET", "rust", [(.28, 0), (.36, 0), (.36, .25), (.28, .25)], 24, "x", closed=True).moved(t=(mid - t / 2 - .2, y, wet - .9)) for y in (-gw * .5, gw * .5)]
        b.add(G, node="gate")
        up, away = 1.0, t + 5
        b.move("gate", "gate", table=((0, 0), (.15, up), (1, up)))
        b.move("gate", "gate", axis=(1, 0, 0), table=((0, 0), (.02, -.02), (.15, -.25), (.5, -away), (1, -away)))
        b.move("gate", "gate", axis=(0, 1, 0), table=((0, 0), (.5, 0), (1, 2 * jamb + 6)))
    elif s["gate"] == "flap":
        xp, zp, bed = xg - .95, z0 - .20, floor - 1.30                                # its pin, and the trench its heel and ribs lie down in
        G = [S.on("GATE", "dock_side", xg - 1.42, xg - .42, -gw, gw, z0, z1), S.on("GATE DECK", "dock_deck", xg - 1.45, xg - .40, -gw, gw, z1, z1 + .04)]
        G += [S.on("GATE RIB", "dock_side", xg - 1.70, xg - 1.40, y - .05, y + .05, z0 + .1, z1 - .1) for y in np.linspace(-gw + .3, gw - .3, max(4, int(gw)))]
        G += [S.on("GATE WALE", "dock_side", xg - 1.75, xg - 1.42, -gw + .2, gw - .2, z - .1, z + .1) for z in np.arange(z1 - .5, z0 + .5, -2.0)]
        G += [S.handrail([(xg - 1.35, -gw + .2, z1 + .04), (xg - 1.35, gw - .2, z1 + .04)])]
        for y in (-gw * .7, 0, gw * .7):
            G += [S.K.plate("HINGE EYE", "dock_side", [(xp - .22, z0 + .03), (xp - .12, zp - .10), (xp + .12, zp - .10), (xp + .22, z0 + .03)], S.SIDE, y - .16, y + .16)]
            b.add(S.disc("HINGE PIN", "steel", (xp, y, zp), .10, .92, n=24), [S.K.plate("HINGE CHAIR", "rust", [(xp - .13, bed), (xp + .42, bed), (xp + .15, zp + .14), (xp - .13, zp + .14)], S.SIDE, y + e * .30 - .07, y + e * .30 + .07) for e in (1, -1)], S.on("CHAIR BASE", "rust", xp - .16, xp + .50, y - .48, y + .48, bed, bed + .05), node="ground")
        b.add(G, node="gate")
        b.add(S.on("GATE BED", "concrete", xp + zp - z1 - 1.2, xg - .40, -jamb - ledge, jamb + ledge, bed - .8, bed), node="ground")
        b.move("gate", "gate", "turn", (0, -1, 0), (xp, 0, zp), 90)
        for q in (1, -1):                                                          # a winch pays the wire out over a block at the quay's edge
            yb, wd = q * (jamb + .38), q * (jamb + 2.6)
            b.rope("gate wire", (xq - .20, yb, .84), (xg - 1.2, q * (gw - .5), z1 + .06), "", "gate", .022)
            b.rope("gate wire", (xg - .2, wd, S.winch_high(.3) + .33), (xq - .20, yb, .84), "", "", .022)
            b.add(S.box("FAIRLEAD BASE", "yellow", (.7, .7, .04), (xq + .55, q * (jamb + 1.25), .12), .01), S.bar("FAIRLEAD ARM", "yellow", (xq + .55, q * (jamb + 1.25), .12), (xq - .12, q * (jamb + .50), .72), .16, .16), S.disc("FAIRLEAD PIN", "steel", (xq - .20, yb, .70), .04, .30, "y", 14), [p.moved(t=(xq - .20, yb, .70)) for p in S.sheave(.14, .06, "yellow")], node="ground")
            b.add(S.box("WIRE LUG", "steel", (.12, .04, .14), (xg - 1.2, q * (gw - .5), z1 + .09), .01), node="gate")
            b.put(b.piece("gate winch", lambda: [*S.winch_frame(.3, .7, "green"), *(p.moved(t=(0, 0, S.winch_high(.3))) for p in S.drum(.3, .7, .022, "green"))]), (xg - .2, wd, 0), 0, "ground", flip=q < 0)
        b.facts["gate_room"] = round(z1 - z0 + 1.5, 1)
    else:                                                                          # two leaves meet in a blunt point towards the sea, so the sea presses them shut
        lean = math.radians(18)
        yp, xp = jamb + .12, xg - .47
        lg = yp / math.cos(lean) - .004
        zb = floor + .12
        b.add(S.plate("MITRE SILL", "precast", [(xg - .34, -jamb), (xg - .34, jamb), (xp + .035 - jamb * math.tan(lean), 0)], S.TOP, floor - .02, floor + .40, 0.0), node=W)
        for q, name in ((1, "gate leaf 1"), (-1, "gate leaf 2")):
            R = S.rotation((0, 0, 1), -18 * q)
            p = np.array([xp, q * yp, 0])
            tip = [(0, -q * (lg - .30)), (0, -q * lg), (-.75, -q * (lg + .75 * math.tan(lean))), (-.75, -q * (lg - .30))]
            leaf = [S.on("GATE LEAF", "dock_side", -.75, 0, *sorted((0, -q * (lg - .30))), zb, z1), S.on("LEAF WALK", "dock_deck", -.95, .0, *sorted((-q * .12, -q * (lg - .02))), z1, z1 + .05)]
            leaf += [S.on("LEAF RIB", "dock_side", -.95, -.74, *sorted((-q * .1, -q * (lg - .32))), z - .10, z + .10) for z in np.arange(z1 - .6, zb + .4, -1.7)]
            leaf += [S.plate("MEETING POST", "old_timber", tip[::-q], S.TOP, zb, z1 - .02, 0.0), S.handrail([(-.06, -q * .3, z1 + .05), (-.06, -q * (lg - .2), z1 + .05)])]
            leaf += [S.on("HEEL STRIP", "rubber", -.10, .06, *sorted((-q * .02, -q * .16)), zb, z1 - .05), S.disc("HEEL PIN", "steel", (-.20, -q * .20, floor + .06), .14, .14, "z", 20), S.disc("STRUT POST", "yellow", (-.70, -q * lg * .34, z1 + .22), .07, .36, "z", 14)]
            b.add([[y.moved(R, p) for y in (e if isinstance(e, list) else [e])] for e in leaf], node=name)
            b.move(name, "gate", "turn", (0, 0, 1), tuple(p), -72.0 * q)
            m_ = (xg - 1.2, q * (jamb + pocket + 1.6))
            b.put(b.piece("leaf motor", lambda: [S.rbox("RAM HOUSE", "green", (1.4, .8, .34), (0, 0, .17), .04, 2), S.rbox("RAM MOTOR", "green", (.6, .5, .5), (.35, 0, .58), .05, 2), S.disc("RAM POST", "yellow", (-.35, 0, .50), .10, .34, "z", 18)]), (*m_, 0), 0, "ground")
            tp = R @ np.array([-.70, -q * lg * .34, z1 + .36]) + p
            b.rope("gate strut", (m_[0] - .35, m_[1], .61), tuple(tp), "", name, .06, "chrome")
    b.control("gate", "Gate open", 0, 1, 0.0, "", .004)
    b.control("water", "Water in the dock", floor - .1, wet, floor - .1, "m", .0006)
    # her blocks
    at = np.array([-boat.mid, 0.0, floor + hb - boat.bottom])
    nk = C.keel_blocks(b, boat, at, floor, 1.25 + .15 * k, .6 + .3 * k, 1.1 + .5 * k, W)
    nb = C.bilge_blocks(b, boat, at, floor, 4.4, .9 + .3 * k, 1.0 + .5 * k, W)
    # cranes, pump house, bollards, lamps
    g = 5.0 + 1.5 * k
    yc = yt + 3.4 + g / 2
    for i, q in enumerate((1, -1)):
        if s["crane"] == "none" or s["crane"] == "one" and i:
            continue
        for d in (-g / 2, g / 2):
            b.add(S.on("CRANE RAIL SLOT", "dark", xg + 1, xh + 4, q * yc + d - .16, q * yc + d + .16, 0, .008), node="ground")
            S.rails(b, (xg + 1, q * yc + d, 0), (xh + 4, q * yc + d, 0), .12, pad=0)
        x = -boat.length * (.22 if i == 0 else -.16)
        dock_crane(b, "crane" if i == 0 else "crane 2", (x, q * yc, .12), yc + boat.wide * .30, 7 + 4 * k, g, -90 * q, span=(xg + 6 - x, xh - 3 - x), k=.3 + .6 * k, over=floor + hb + boat.top - boat.bottom, low=floor + hb + boat.top - boat.bottom)
    ph = (xg + 5, out + 6)
    if b.ground:
        x1 = xh + 45
        for q in (1, -1):
            b.add(S.land([(xg - .35, q * out), (xh + 6, q * out), (xh + 6, q * (out + 60)), (xg - .35, q * (out + 60))], bottom=floor - 1.6), node="ground")
        b.add(S.land([(xh + 6, -out - 60), (x1, -out - 60), (x1, out + 60), (xh + 6, out + 60)], bottom=floor - 1.6), node="ground")
        b.put(b.piece("pump house", lambda: S.house(6.5, 9.0, 4.6, "cladding", windows=3)), (*ph, 0), 0, "ground")
        b.add([S.tube("DISCHARGE PIPE", "green", [(ph[0] - 3.2, ph[1] + d, .75), (xq - .3, ph[1] + d, .75), (xq - .95, ph[1] + d, .45), (xq - .95, ph[1] + d, wet + .6)], .32, 20) for d in (-2.4, -1.2, 3.2)],
              [S.box("PIPE STOOL", "precast", (.4, .8, .45), (x, ph[1] + d, .22), .02) for d in (-2.4, -1.2, 3.2) for x in (xq + 1.2, (xq + ph[0] - 3.2) / 2)], node="ground")
        for x in np.arange(xg + 8, xh, 16):
            for q in (1, -1):
                b.put(b.piece("bollard", S.bollard), (x, q * (yt + 1.6), 0), 0, "ground")
        for x in (xg + 10, xh - 10):
            for q in (1, -1):
                b.put(b.piece("lamp post", S.lamp_post), (x, q * (out - .8), 0), 90 if q < 0 else -90, "ground")
        for q in (1, -1):
            b.put(b.piece("capstan", lambda: S.revolve("CAPSTAN", "green", [(0, 0), (.42, 0), (.42, .12), (.22, .22), (.18, .55), (.30, .78), (.30, .88), (0, .9)], 28, "z")), (xg + 3, q * (yt + 1.8), 0), 0, "ground")
    if not S.light():
        hw = boat.wide / 2
        big = getattr(b, "building", False)
        D.workplace(b, -boat.length * .42, boat.length * .42, -hw + .2 if half - hw < 3.2 else -hw - 1.2, 1, W, floor, high=min(8.0, hb + (boat.top - boat.bottom) * .45), every=20)
        D.workplace(b, -boat.length * .30, boat.length * .42, hw - .2 if half - hw < 3.2 else hw + 1.2, -1, W, floor, high=0, every=30, seed=3)
        for q in (1, -1):
            m = max(2, round((xh - xg) / 40))
            for i in range(m):
                x = xg + (i + .5) * (xh - xg) / m
                b.put(b.piece("lifebuoy", D.lifebuoy), (x, q * (yt + 1.1), 0), -90 * q, "ground")
                b.small("dock power", D.outlet, (x + 5, q * (yt + 1.5), 0), -90 * q, "ground")
            D.run_tray(b, (xg + 2, q * (yt + .95), 0), (xh - 1, q * (yt + .95), 0), w=.25)
            for i in range(1, int(-floor)):                                          # how deep the water stands
                f_ = [face(floor + i + v) for v in (-.30, .30)]
                if abs(f_[0] - f_[1]) < .1:                                         # not over the edge of a step
                    b.add(S.sheet("FIGURE BOARD", "white", [(xg + 1.35, q * (f_[0] - .004), floor + i - .30), (xg + 1.85, q * (f_[0] - .004), floor + i - .30), (xg + 1.85, q * (f_[1] - .004), floor + i + .30), (xg + 1.35, q * (f_[1] - .004), floor + i + .30)], .006), D.text(f"{i}", .42, (xg + 1.6, q * (min(f_) - .010), floor + i), (0, -q, 0), mat="black"), node=W)
            for x in np.arange(xg + 9, xh - 6, 18):                                   # hoses hang down the wall to where they work
                b.small(f"wall hoses {yt - half:.1f}", lambda: [S.box("HOSE MANIFOLD", "red", (.60, .16, .30), (.15, 1.26, .17), .02)] + [S.tube("WALL HOSE", m_, [(d, 1.2, .16), (d, -.1, .22), (d + .02, -(yt - half) * .4 - .12, -.8), (d - .1, -(yt - half) - .15, floor * .6), (d + .2, -(yt - half) - .35, floor + .024), (d + 1.6, -(yt - half) - .9 - d, floor + .024)], .024, 6, spline=3) for d, m_ in ((0, "black"), (.14, "red"), (.27, "blue"))], (x, q * yt, 0), 0 if q > 0 else 180, "ground")
            for x in np.arange(xg + 4, xh - 2, 9):
                b.small("wall ring", lambda: [S.tube("WALL RING", "rust", [(.15 * math.cos(a), -.06, .15 * math.sin(a)) for a in np.arange(12) * math.pi / 6], .02, 6, closed=True)], (x, q * (face(floor * .3) - .0), floor * .3), 0 if q > 0 else 180, W)
        for x in np.arange(xg + 7, xh - 4, 11):                                       # wet: pools stay on the floor
            b.small("puddle2", lambda: D.puddle(1.7, 5), (x, hw * (.5 if int(x) % 2 else -.55), floor), int(x) * 37 % 180, W)
        D.clutter(b, [("fire", xh + 2.4, yt - 1, 180), ("mast", xh + 9, -yt - 6, 90), ("mast", xh + 9, yt + 6, -90), ("skip", xh + 4, 0, 90), ("wire", xh + 3, -4, 0), ("weeds2", xg + 6, yt + 2.6, 0), ("puddle2", xh + 7, 5, 0), ("barrier", xh + 1.6, yt * .5, 0), ("barrier", xh + 1.6, yt * .5 + 2.4, 0)])
        b.person("POINTING", (xh + 1.7, 1.5, 0), 180, look=0)
        b.person("WALKING", (0, -yt - 1.5, 0), 0, look=2)
        b.person("OPERATOR", (mid + .4, 1.0, zc + .02), 0, "gate", "OFFSHORE", 1) if s["gate"] == "floating" else None
        if not big:
            b.small("dock sign", lambda: D.sign([f"DOCK 1   {xh - xg:.0f} X {2 * half:.0f} M", "HELMETS   GLASSES   BOOTS"], 5.0, 1.4, "blue", "white", 2.8, .5), (xh + 1.4, -yt * .6, 0), 180)
    b.dry.append([(xg - .36, -yt), (xh + .01, -yt), (xh + .01, yt), (xg - .36, yt)])
    b.rest = Rest(tuple(at), 0.0, "", "water")
    b.grown[W] = b.grown["gate"] = b.grown["gate leaf 1"] = b.grown["gate leaf 2"] = wet + .12
    b.notes.append("Open the gate only when the water stands as high in the dock as outside.")
    b.facts.update(floor=(round(xh - xg, 1), 2 * half), entrance=2 * jamb, floor_level=floor, water=round((xh - xg) * 2 * half * (wet - floor) - boat.weight / 1.025, -2), keel_blocks=nk, bilge_blocks=nb, over_sill=round(wet - floor - .35, 1), steps=n)


KINDS = (
    Kind("dry_dock", "Dry dock", "ship", dry_dock,
         (Field("gate", "Gate", (("floating", "Floating"), ("flap", "Hinged at its foot"), ("leaves", "Two leaves"))), Field("walls", "Walls", (("steps", "With steps"), ("plain", "Straight"))),
          Field("crane", "Cranes", (("both", "On both sides"), ("one", "One"), ("none", "None")))), 70000, 350, "She floats in, the gate shuts, the water is pumped out.", 2.0, shortest=18, fin=False),
)
