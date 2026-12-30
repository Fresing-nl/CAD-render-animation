"""Launching (task 0900a): down greased ways lengthwise and sideways, on airbags over a beach, on skids onto a barge. Sizes: ``tasks/0900/REF-yard.md`` part 3."""
from __future__ import annotations

import math

import numpy as np

from . import carry as C
from . import detail
from . import detail as D
from . import kit as S
from .slipways import size
from .spec import Field, Kind, Rest, rotation


TOE = .4                        # m of the launching's way in which the triggers let go: she does not move yet


def _ways(boat):
    """How far left and right of her keel the ways lie: a third of her beam, under her flat bottom when she has one."""
    if len(boat.keel) == 2:
        return abs(boat.keel[0].y - boat.keel[1].y) / 2
    f = boat.flat(boat.mid)
    return max(.18 * boat.beam, min(.31 * boat.beam, f * .78 if f > .3 * boat.beam / 2 else .26 * boat.beam))


def ways_end(b, boat, s):
    wet, k = b.water, size(boat.weight)
    deg = math.degrees(math.atan(1 / s["slope"]))
    F = C.slope(deg)
    K = boat.keel[0]
    hg, hs = .55 + .45 * k, .30 + .12 * k                                           # ground ways, sliding ways
    zk = hg + hs + .35 + .25 * k
    w = .5 + .45 * k
    yw = _ways(boat)
    x0 = -(boat.length / 2 + 5)
    at = np.array([x0 - boat.mid, 0.0, zk - boat.bottom])
    a = math.radians(deg)
    down = max(boat.length + 10, (boat.draught * .75 + zk - wet) / math.sin(a))      # where the ways end under water
    float_ = (boat.draught + zk - wet) / math.sin(a) + x0 + K.x1 - boat.mid + 2         # she swims when her upper end does too
    wide = boat.wide + 16
    x1, z1 = -down * math.cos(a), -down * math.sin(a)
    dry = -min(down - 1, max(6.0, (-wet - .1) / math.sin(a) * .9))
    xd, zd = dry * math.cos(a), dry * math.sin(a)
    if b.ground:
        side = wide / 2 + 34
        b.add(S.plate("WAYS FLOOR", "concrete", [(x1, z1), (0, 0), (0, -2), (x1, z1 - 1.2)], S.SIDE, -wide / 2, wide / 2, 0.0), node="ground")
        for q in (1, -1):
            y0, y1 = sorted((q * wide / 2, q * side))
            b.add(S.plate("SLOPE SIDE", "concrete", [(xd, zd), (0, 0), (0, wet - 5), (xd, wet - 5)], S.SIDE, y0, y1, 0.0), node="ground")
            F2 = np.eye(4)
            F2[2, 3] = zd
            with b.tilted(F2):
                S.quay_wall(b, xd, y0, y1, wet - zd, step=8, deep=5)
        b.add(S.land([(0, -side), (50, -side), (50, side), (0, side)], bottom=wet - 5), node="ground")
    A, E = K.x0 + at[0], K.x1 + at[0]
    N = "slides"
    with b.tilted(F):
        n = max(2, round(down / 6))
        gw = b.piece("ground way", lambda: [S.box("GROUND WAY", "old_timber", (down / n - .02, w * 1.15, hg * .55), (0, 0, hg * .72)), *(S.box("WAY SLEEPER", "precast", (.45, w * 1.9, hg * .45), (x, 0, hg * .22), .02) for x in (-down / n * .33, 0, down / n * .33)),
                                            S.box("GREASE", "grease", (down / n - .02, w * .94, .012), (0, 0, hg + .0)), S.box("RIBAND", "timber", (down / n - .02, .12, .22), (0, w * .62, hg + .06))])
        for q in (1, -1):
            for i in range(n):
                b.put(gw, (-(i + .5) * down / n, q * yw, 0), 0, "ground", flip=q < 0)
            m = max(3, round((E - A) / 7.5))
            sw = b.piece("sliding way", lambda: [S.box("SLIDING WAY", "timber", ((E - A) / m - .05, w * .92, hs), (0, 0, hs / 2 + .01), .02), *(S.box("WAY STRAP", "steel", (.22, w * .95, .03), (x * (E - A) / m * .45, 0, hs + .02)) for x in (1, -1))])
            for i in range(m):
                b.put(sw, (A + (i + .5) * (E - A) / m, q * yw, hg), 0, N)
            for x in C.spread(A + .6, E - .6, 1.25):                                # packing up to her bottom
                C.stack(b, boat, at, x, q * yw, hg + hs + .02, .5, w * .9, N, ("timber", "timber"), cap=.12, least=.14, name="PACKING")
            # the poppets: a frame at each end holds her where she is sharp
            for x in () if k > .35 and not s["poppet"] == "timber" else (E - .4, E + .05 * boat.length, A + .4):
                got = boat.pad(x - at[0], q)
                if got is None:
                    continue
                p, nr = got[0] + at, got[1]
                foot = np.array([x, q * yw, hg + hs])
                b.add([S.bar("POPPET", "softwood", foot + (d, 0, 0), p + (d * .8, 0, -.10), .34, .34) for d in (-.5, 0, .5)], C.pad_post(foot, p, nr, "softwood", .55, .12, False)[:2],
                      S.bar("POPPET TIE", "steel", foot + (-.7, 0, .5), foot + (.7, 0, .5), .4, .05), node=N)
        if k > .35 and s["poppet"] != "timber":
            _poppets(b, boat, at, A, E, yw, hg + hs + .02, w, k, N)
        nk = 0
        if s["blocks"] == "on":                                                      # still on her building blocks
            nk = C.keel_blocks(b, boat, at, 0.0, 2.4, .8, 1.1, "blocks")
        for q in (1, -1):                                                           # the triggers hold the sliding ways
            x = A + (E - A) * .62
            yt, g = q * (yw - w * .85), w * .39
            b.add(S.box("TRIGGER", "red", (1.0, .25, .5), (x, yt, hg - .11), .02), S.rod("TRIGGER RAM", "chrome", (x - .5, yt, hg - .05), (x - 1.5, yt, .3), .06, 12), node="ground")
            # its toe reaches across into a pocket on the sliding way, and swings clear before she moves
            t = f"toe {q}"
            b.add(S.bar("TRIGGER TOE", "steel", (x + .30, yt + q * .02, hg + .20), (x + .30, yt + q * (g - .02), hg + .20), .16, .12), S.rod("TOE PIN", "steel", (x + .30, yt + q * .06, hg + .13), (x + .30, yt + q * .06, hg + .38), .045, 14), node=t)
            b.add([S.box("SHOE POCKET", "red", (.05, .16, .22), (x + .30 + e * .125, q * (yw - w * .46 - .06), hg + .20), .005) for e in (1, -1)], S.box("POCKET BACK", "red", (.30, .02, .22), (x + .30, q * (yw - w * .46 - .005), hg + .20)), node=N)
            b.move(t, "launch", "turn", tuple(F[:3, 2]), tuple(b.at((x + .30, yt + q * .06, 0))), table=((0, 0), (TOE, q * 100.0), (float_ + boat.length * .35, q * 100.0)))
            b.small("trigger gear", lambda: [S.rod("RAM BODY", "yellow", (-1.5, 0, .3), (-.95, 0, hg * .9 - .02), .10, 16), S.box("RAM FOOT", "yellow", (.5, .5, .35), (-1.7, 0, .17), .02), S.disc("TRIGGER PIN", "steel", (0, 0, hg), .10, .5), *(S.box("TRIGGER CHEEK", "yellow", (.7, .04, hg + .1), (0, d * .20, hg / 2)) for d in (1, -1)), *S.hexes("CHEEK BOLT", [(d, -.225, .15) for d in (-.25, .25)], (0, -1, 0), .03, .03),
                                               S.tube("RAM HOSE", "black", [(-1.4, 0, .42), (-1.6, -.3, .5), (-1.9, -.6, .05), (-3.2, -.9, .03)], .022, 7, spline=4), S.box("LOCK PLATE", "white", (.3, .02, .2), (.2, -.24, hg * .8))], (x, q * (yw - w * .85), 0))
        # heaps of chain slow her down, each on a wire
        nc = 3 + round(3 * k)
        for q in (1, -1):
            for i in range(nc):
                x, y = x0 + boat.length * (.42 - .75 * i / max(1, nc - 1)), q * (wide / 2 - 1.3)
                b.put(b.piece("chain heap", chain_heap), (x, y, 0), 40 * i, f"drag {q * (i + 1)}", stretch=(1 + .3 * k,) * 3)
                b.rope("drag wire", (x, y, .5), (x0 + boat.length * (.30 - .25 * i / nc), q * boat.beam * .47, zk + boat.draught * 1.02), f"drag {q * (i + 1)}", N, .02)
                pull = float_ * (.45 + .06 * i)                                     # it starts to drag when its wire is out
                b.move(f"drag {q * (i + 1)}", "launch", "slide", tuple(-F[:3, 0]), table=((0, 0), (pull, 0), (float_ + boat.length * .35, max(0.0, min(-dry - 4 + x, float_ + boat.length * .35 - pull)) * .5)))
        if not S.light():
            for x in np.arange(-5, dry, -10):
                b.add(D.text(f"{-x:.0f}", .8, (x, yw + w * 1.4 + .8, .005), (0, 0, 1), (0, 1, 0)), node="ground")
            for q in (1, -1):                                                       # wedges driven all along between the way and the packing
                for x in np.arange(A + .7, E - .5, 1.25):
                    b.small("way wedge", lambda: S.K.plate("WAY WEDGE", "oak", [(-.42, 0), (.42, 0), (.42, .02), (-.42, .15)], S.FRONT, -.11, .11), (x + .45, q * (yw + w * .45), hg + hs + .02), 0 if q > 0 else 180, N)
            D.workplace(b, x0 - boat.length * .40, x0 + boat.length * .44, -boat.beam * .5 - 1.8, 1, high=min(9.0, max(2, zk + (boat.top - boat.bottom) * .4)), every=18)
            D.workplace(b, x0 - boat.length * .30, x0 + boat.length * .44, boat.beam * .5 + 1.8, -1, high=0, every=26, seed=2)
    if not S.light():
        # the bow's platform where she is named, with flags on lines
        xb, zb_ = 3.2, max(2.4, min(9.0, (boat.top - boat.bottom) * .5))
        b.small("naming stage", lambda: [*(S.rod("STAGE POST", "galvanised", (x, y, 0), (x, y, zb_ + 1.1), .045, 8) for x in (-1.5, 1.5) for y in (-2.4, 0, 2.4)), S.box("STAGE FLOOR", "softwood", (3.4, 5.2, .08), (0, 0, zb_)), S.box("STAGE CLOTH", "gel_navy", (.02, 5.2, 1.0), (-1.72, 0, zb_ + .52)), S.handrail([(-1.6, -2.5, zb_), (-1.6, 2.5, zb_), (1.6, 2.5, zb_), (1.6, -2.5, zb_)], foot=0), *S.stairs((1.9 + zb_, 3.2, 0), (1.7, 3.2, zb_), .9, "galvanised"),
                                         *(S.rod("STAGE BRACE", "galvanised", (-1.5, y, .2), (1.5, y, zb_ - .2), .03, 6) for y in (-2.4, 2.4))], (xb, 0, 0))
        b.person("POINTING", (xb - .9, .6, zb_ + .04), 180, outfit="OFFICE", look=2)
        b.person("STANDING", (xb - .8, -.8, zb_ + .04), 180, outfit="OFFICE", look=0)
        b.person("STANDING", (xb - .6, 1.7, zb_ + .04), 180, outfit="OFFICE", look=3)
        b.person("PANEL", (2.6, yw + 4.4, 0), 180, look=1)
        b.small("launch desk", D.desk, (2.05, yw + 4.4, 0))
        D.clutter(b, [("mast", 8, wide / 2 + 10, 180), ("mast", 8, -wide / 2 - 10, 0), ("skip", 9, -wide / 2 - 2, 0), ("timber", 6, wide / 2, 30), ("timber", 8, wide / 2 + .6, 5), ("fire", 1.6, -yw - 5, 180), ("wire", 7, -wide / 2 + 3, 0), ("puddle2", 9, 5, 0), ("weeds2", 3, -wide / 2, 20), ("barrier", 1.0, wide / 2 + 2, 0), ("barrier", 1.0, wide / 2 + 4.4, 0)])
    b.control("launch", "Launched", 0, float_ + boat.length * .35, 0.0, "m", 5.0)
    hi = float_ + boat.length * .35
    b.move(N, "launch", axis=tuple(-F[:3, 0]), table=((0, 0), (TOE, 0), (hi, hi - TOE)))
    b.rest = Rest(tuple((F @ [*at, 1])[:3]), deg, N)
    b.facts.update(slope=f"1:{s['slope']:g}", ways=2, way=(round(down, 1), round(w, 2)), pressure=round(boat.weight / (2 * w * .92 * (E - A)), 1), chains=2 * nc, blocks=nk, afloat_after=round(float_, 1))


def _poppets(b, boat, at, A, E, yw, z0, w, k, node):
    """Steel cradles at both ends of the ways: she turns on the forward one when her stern lifts, so it stands on a rocker."""
    f = C.over(boat, at)
    for x, ll, fore in ((E - 1.2 - 1.6 * k, 2.6 + 2.6 * k, True), (A + 1.0 + k, 1.6 + 1.6 * k, False)):
        near = lambda y, x, ll=ll: (lambda H: min(H) if len(H) == 3 else None)([h for v in (-ll / 2 - .1, 0, ll / 2 + .1) if (h := f(x + v, y)) is not None])      # noqa: E731
        reach = min(yw + w * .8, boat.beam * .46)
        for _ in range(14):                                                         # out towards the end until there is room under her for a frame
            H = [h for y in np.linspace(-reach, reach, 9) if (h := near(y, x)) is not None]
            if not H or min(H) > z0 + .95:
                break
            x += .5 if fore else -.5
        got = [near(y, x) for y in (-yw, 0.0, yw)]
        if got[1] is None or got[1] < z0 + .95:
            continue
        half = min(yw + w * .8, boat.beam * .46)
        # a saddle cut to her, in steps along her: strips of timber on a steel plate that follows her frame there
        parts, lg = [], ll / 4
        for m_ in range(4):
            xm = x - ll / 2 + (m_ + .5) * lg
            at_ = lambda y, xm=xm: near(y, xm, lg - .2)                              # noqa: E731
            ys = [y for y in np.linspace(-half, half, 17) if at_(y) is not None]
            lie, up = [at_(y) for y in ys], []
            for (y0, a0), (y1, a1) in zip(zip(ys, lie), list(zip(ys, lie))[1:]):     # the strips lie against her where she bulges between two of them
                sag = max([0.0] + [a0 + (a1 - a0) * v - h for v in (.25, .5, .75) if (h := at_(y0 + (y1 - y0) * v)) is not None])
                fall = .205 * math.hypot(1, (a1 - a0) / (y1 - y0)) + sag + .012
                up.append((y0, a0 - fall, y1, a1 - fall))
            up = [(ys[0], up[0][1]), *((p[2], min(p[3], q[1])) for p, q in zip(up, up[1:])), (up[-1][2], up[-1][3])] if up else []
            foot = min((z for _y, z in up), default=0)
            up = [q for q in up if q[1] < foot + 3.0 + k]                             # it holds her bottom; her sides need nothing
            if len(up) >= 5:
                parts.append((xm, up))
        base = min((z for _x, up in parts for _y, z in up), default=0)
        parts = [q for q in parts if min(z for _y, z in q[1]) < base + 1.5]          # not out where she rises away from it
        if len(parts) < 2:
            continue
        x, ll = (parts[0][0] + parts[-1][0]) / 2, parts[-1][0] - parts[0][0] + lg    # as long as what is left
        low = max(min(z for _x, up in parts for _y, z in up) - .9 - .6 * k, z0 + .30)
        for xm, up in parts:
            up = [(y, max(z, low + .3)) for y, z in up]
            b.holds += [(round(float(xm + v - at[0]), 4), round(float(y - at[1]), 4)) for y, _z in up for v in (-lg / 2, lg / 2)]
            o = [(up[0][0], low), (up[-1][0], low), *up[::-1]]
            for d in (-lg / 2 + .04, lg / 2 - .04):
                b.add(S.plate("SADDLE WEB", "yellow", o, S.FRONT, xm + d - .02, xm + d + .02), node=node)
            for (y0, a0), (y1, a1) in zip(up, up[1:]):
                m = (y0 + y1) / 2, (a0 + a1) / 2
                L = math.hypot(y1 - y0, a1 - a0)
                R = rotation((1, 0, 0), math.degrees(math.atan2(a1 - a0, y1 - y0)))
                b.add(S.box("SADDLE PLATE", "yellow", (lg - .01, L + .02, .04), (0, 0, .02)).moved(R, (xm, *m)), S.box("CRUSH TIMBER", "softwood", (lg - .06, L - .02, .15), (0, 0, .115)).moved(R, (xm, *m)), node=node)
        b.add(S.box("SADDLE BEAM", "yellow", (ll + .3, 2 * half, .30), (x, 0, low + .10), .02), node=node)
        for q in (1, -1):
            gap = low - .05 - z0
            y = q * min(yw, half - .3)
            if gap < .12:
                continue
            if fore:
                b.add(S.disc("ROCKER", "steel", (x, y, z0 + gap * .62), min(gap * .36, .5), w * .9, n=32), S.K.plate("ROCKER SEAT", "red", [(x - ll * .42, z0), (x + ll * .42, z0), (x + .34, z0 + gap * .62), (x - .34, z0 + gap * .62)], S.SIDE, y - w * .40, y + w * .40), S.box("ROCKER HEAD", "red", (1.1, w * .8, gap * .38), (x, y, low - .05 - gap * .19), .02), node=node)
            else:
                t = max(.34, .10 * gap, min(w * .8, .30 + .55 * k))                       # as thick as their height and her weight ask, braced both ways
                b.add([S.bar("POPPET LEG", "yellow", (x + d, y, z0), (x + d * .8, y, low), t, t) for d in (-ll * .36, 0, ll * .36)],
                      [S.box("LEG SHOE", "yellow", (t * 1.5, min(w * .95, t * 1.4), .10), (x + d, y, z0 + .05), .01) for d in (-ll * .36, 0, ll * .36)],
                      S.bar("POPPET SILL", "yellow", (x - ll * .5, y, z0 + .28), (x + ll * .5, y, z0 + .28), t * .8, .36), node=node)
                if gap > 2.0:
                    b.add([S.bar("LEG BRACE", "yellow", (x + e * ll * .34, y, z0 + .4), (x, y, low - .3), t * .5, t * .5) for e in (1, -1)], node=node)
                    if q > 0:
                        b.add([S.bar("CROSS BRACE", "yellow", (x + e * ll * .33, -y, z0 + .4), (x + e * ll * .30, y, low - .3), t * .5, t * .5) for e in (1, -1)],
                              [S.bar("CROSS BRACE", "yellow", (x + e * ll * .33, y, z0 + .4), (x + e * ll * .30, -y, low - .3), t * .5, t * .5) for e in (1, -1)], node=node)
        b.add([S.rod("POPPET TIE", "steel", (x + d, -yw, z0 + .25), (x + d, yw, z0 + .25), .05, 10) for d in (-ll * .3, ll * .3)], node=node)


def chain_heap():
    dice, out = np.random.default_rng(5), []
    n = 6 if S.light() else 34
    link = S.tube("CHAIN LINK", "rust", [(.30 * math.cos(t) * 1.35, .19 * math.sin(t), 0) for t in np.arange(10) * math.pi / 5], .055, 6, closed=True)
    for i in range(n):
        r, a = 1.15 * math.sqrt(dice.random()), dice.random() * 6.28
        h = .24 + .65 * max(0, 1 - r / 1.25) * dice.random()
        R = rotation((0, 0, 1), dice.random() * 360) @ rotation((1, 0, 0), dice.uniform(-50, 50)) @ rotation((0, 1, 0), dice.uniform(-30, 30))
        out.append(link.moved(R, (r * math.cos(a), r * math.sin(a), h)))
    core = S.revolve("CHAIN HEAP", "rust", [(0, 0), (1.05, 0), (.75, .22), (.35, .5), (0, .62)], 14, "z")
    return [core, S.join(out, "CHAIN")]


def ways_side(b, boat, s):
    """She lies along the quay (x) and slides towards +y, where the water is."""
    wet, k = b.water, size(boat.weight)
    deg = math.degrees(math.atan(1 / s["slope"]))
    F = np.eye(4)
    F[:3, :3] = rotation((1, 0, 0), -deg)                                           # y runs down the slope
    K = boat.keel[0]
    hg, hs = .55 + .35 * k, .35 + .12 * k
    zk = hg + hs + .30
    w = .5 + .3 * k
    y0 = -(boat.wide / 2 + 3.5 + 2 * k)                                             # her middle before the ways' end
    F[2, 3] = .15
    at = np.array([-boat.mid, y0, zk - boat.bottom])
    n = max(4, round(K.length / (3.6 + 1.6 * k)) + 1)
    X = np.linspace(K.x0 + .8 - boat.mid, K.x1 - .8 - boat.mid, n)
    top = 1.2 + boat.wide * 1.0
    rise = (top - y0) * math.sin(math.radians(deg))
    if b.ground:
        x1 = boat.length / 2 + 26
        b.add(S.land([(-x1, y0 - top - 55), (x1, y0 - top - 55), (x1, -.05), (-x1, -.05)], bottom=wet - 6), node="ground")
        Q = np.eye(4)
        Q[:3, :3] = rotation((0, 0, 1), -90)
        b.lanes.append((X[0] - 1.5, X[-1] + 1.5))
        with b.tilted(Q):
            S.quay_wall(b, 0, -x1, x1, wet, step=9, deep=6, fenders="")
    N, PY = "slides", .10                                                           # the pin the last metres tip on, over the quay's edge
    tip = min(6.5, boat.beam * .42) if s["ways"] == "tilting" else 0.0                # the last metres tip over with her
    dz = lambda y: -y * math.sin(math.radians(deg)) + F[2, 3]                         # the slope's height there                       # noqa: E731
    with b.tilted(F):
        Lw = top + .7
        for x in X:
            for u, v, nd in ((y0 - top, -tip + .02, "ground"), (-tip, .7 + tip * .55, "tilting ways")) if tip else ((y0 - top, .7, "ground"),):
                b.add(S.on("GROUND WAY", "old_timber", x - w / 2 * 1.15, x + w / 2 * 1.15, u, v, hg * .5, hg), S.on("GREASE", "grease", x - w * .47, x + w * .47, u + .02, v, hg, hg + .012),
                      [S.on("RIBAND", "timber", x + q * w * .62 - .06, x + q * w * .62 + .06, u, v, hg * .9, hg + .18) for q in (1, -1)], node=nd)
            if tip:                                                                 # a steel beam under it, on a pin over the quay's edge
                b.add([S.bar("TILT BEAM", "yellow", (x + q * w * .34, -tip, hg * .30), (x + q * w * .34, .7 + tip * .55, hg * .30), .16, hg * .4) for q in (1, -1)], S.disc("TILT PIN", "steel", (x, PY, hg * .16), hg * .22, w * 1.7, "x", 22), node="tilting ways")
                b.add([S.K.plate("PIN SEAT", "red", [(PY - .5, -.12), (PY + .05, -.12), (PY + .14, hg * .30), (PY - .16, hg * .30)], S.FRONT, x + q * w * .75 - .05, x + q * w * .75 + .05) for q in (1, -1)], node="ground")
            b.add(S.on("SLIDING BLOCK", "timber", x - w * .45, x + w * .45, y0 - boat.beam * .40, y0 + boat.beam * .40, hg + .01, hg + hs, .02), node=N)
            for f in (-.27 * boat.beam, 0, .27 * boat.beam) if len(boat.keel) == 1 else [q.y for q in boat.keel]:
                C.stack(b, boat, at, x, y0 + f, hg + hs, w * .85, .8 + .3 * k, N, ("timber", "timber"), cap=.12, least=.12, name="PACKING")
            b.add(S.box("TRIGGER", "red", (.18, .5, .45), (x + w * .62 + .148, min(y0 + boat.beam * .44, -tip - .4), hg), .02), node="ground")
    # stools carry the ways: the slope stands on level ground
    for x in X:
        for y in np.linspace(y0 - top + .5, -.6 - tip, max(3, int(Lw / 3.2))):
            z = dz(y) + hg * .5
            if z > .15:
                b.add(S.box("WAY STOOL", "precast", (w * 1.7, .6, z), (x, y, z / 2), .02), node="ground")
    go = (abs(y0) + boat.wide * .75 + 4)
    fl = wet - boat.z
    z0 = float((F @ [*at, 1])[2])
    end = go * 1.7
    py, pz = (PY, hg * .16) if tip else (.68, hg + .012)                          # the ways' pin; without one she tips over the ways' ends
    g0, t0, off = abs(y0) + py, 24.0 if tip else 14.0, abs(y0) + boat.beam * .40 + .7 + tip * .55
    end = max(end, off * 1.5)
    b.control("launch", "Launched", 0, end, 0.0, "m", 5.0)
    pin = tuple((F @ [0, py, pz, 1])[:3])
    fall = [(0, 0), (g0, 0), (g0 + (off - g0) * .35, t0 * .5), (g0 + (off - g0) * .65, t0), (off, t0)]
    low = min(0.0, fl - 1.4 - z0 + end * math.sin(math.radians(deg)))
    b.move(N, "launch", axis=(0, 0, 1), table=[(0, 0), (off, 0), (end, low)])
    b.move(N, "launch", "turn", (-1, 0, 0), pin, table=[*fall, (end, 0)])
    b.move(N, "launch", axis=tuple(F[:3, 1]))
    if tip:
        b.move("tilting ways", "launch", "turn", (-1, 0, 0), pin, table=[*fall, (off + (end - off) * .3, t0), (end, 0)])
    if not S.light():
        yb = y0 - boat.wide / 2
        D.workplace(b, -boat.length * .42, boat.length * .42, y0 - top - 2.0, 1, high=0, every=16)
        for x in X[::3]:
            b.person("POINTING" if int(x) % 2 else "STANDING", (x + 1.6, y0 - top - 1.2, 0), 90, look=int(abs(x)) % 4)
        D.clutter(b, [("mast", -boat.length / 2 - 12, yb - 8, 0), ("mast", boat.length / 2 + 12, yb - 8, 180), ("skip", -boat.length * .3, y0 - top - 8, 0), ("timber", 6, y0 - top - 5, 5), ("wire", 9, y0 - top - 5, 0), ("fire", -7, y0 - top - 4, -90), ("puddle2", 14, y0 - top - 6, 0), ("puddle2", boat.length / 2 + 6, -5, 40), ("weeds2", -3, y0 - top - 5, 0), ("barrier", boat.length / 2 + 7, -1.2, 90), ("barrier", boat.length / 2 + 9.4, -1.2, 90)])
        b.small("launch desk", D.desk, (boat.length / 2 + 8, y0 - 3, 0), 180)
        b.person("PANEL", (boat.length / 2 + 7.45, y0 - 3, 0), 0, look=2)
        for i, x in enumerate(X):
            b.add(D.text(str(i + 1), .55, (x, y0 - top - .9, .006), (0, 0, 1), (0, 1, 0), "yellow"), node="ground")
            b.small("cut plate", lambda: [S.box("HOLD PLATE", "rust", (.05, 1.7, .22), (0, 0, 0)), *S.hexes("HOLD BOLT", [(.03, d, 0) for d in (-.7, -.5, .5, .7)], (1, 0, 0), .025, .02)], (x + w * .75, float((F @ [0, y0 - boat.beam * .42, hg + .1, 1])[1]), float((F @ [0, y0 - boat.beam * .42, hg + .1, 1])[2])), 0, R=rotation((1, 0, 0), -deg))
    b.rest = Rest(tuple((F @ [*at, 1])[:3]), 0.0, N, roll=deg)
    if K.length < .65 * boat.length:
        b.notes.append(f"Only {K.length:.0f} m of her {boat.length:.0f} m has a level bottom: the rest hangs over without ways under it.")
    b.notes.append("She drops off the edge, heels over and throws a wave: keep the other side of the water clear.")
    b.facts.update(slope=f"1:{s['slope']:g}", ways=len(X), way=(round(Lw, 1), round(w, 2)), pressure=round(boat.weight / (len(X) * w * .9 * boat.beam * .8), 1), drop=round(z0 - fl, 1), water_wide=round(boat.wide * 4), high_side=round(rise, 1))


BAGS = (.8, 1.0, 1.2, 1.5, 1.8, 2.0)                                                 # m, round, as they are sold


def airbags(b, boat, s):
    wet, k = b.water, size(boat.weight)
    deg = s["slope"]
    a = math.radians(deg)
    F = C.slope(deg)
    K = boat.keel[0]
    D = float(s["bag"]) if s["bag"] != "auto" else next((d for d in BAGS if d >= .85 + .75 * k), 1.8)
    h = round(D * .55, 2)                                                           # pressed down by her
    long = min(boat.beam * 1.15 + 1.0, 18.0)
    x0 = -(boat.length / 2 + 4)
    A, E = K.x0, K.x1
    carry_ = 9.5 * D * D * math.sqrt(k + .3) * min(long, boat.beam * .9) / 1.6         # t a bag of this size carries at that height, roughly
    n = max(4, math.ceil(boat.weight * 1.15 / carry_), round((E - A) / 7.0) + 1)
    n = min(n, int((E - A) / (D * 1.45)) + 1)
    X = np.linspace(A + D, E - D, n) + x0 - boat.mid
    at = np.array([x0 - boat.mid, 0.0, h - boat.bottom])
    float_ = (boat.draught + h - wet) / math.sin(a) + x0 + K.x1 - boat.mid + 2                      # she swims when her upper end does too
    down = -x0 + float_ + boat.length * .6
    if b.ground:
        side = boat.wide + 60
        Pz = lambda x: x * math.tan(a)                                             # noqa: E731
        xs, ys = np.linspace(-down, 0, 40), np.linspace(-side, side, 40)
        dice = np.random.default_rng(3)
        Z = np.array([[Pz(x) + .05 * math.sin(x * .7 + y * .4) * min(1, max(0, (abs(y) - boat.beam * .7) / 6)) + (dice.uniform(-.03, .03) if abs(y) > boat.beam * .8 else 0) for y in ys] for x in xs])
        V = [(x, y, Z[i, j]) for i, x in enumerate(xs) for j, y in enumerate(ys)]
        T = [t for i in range(39) for j in range(39) for t in ((i * 40 + j, (i + 1) * 40 + j, (i + 1) * 40 + j + 1), (i * 40 + j, (i + 1) * 40 + j + 1, i * 40 + j + 1))]
        b.add(S.part("BEACH", "sand", np.array(V, float), np.array(T), 60), S.on("YARD GROUND", "sand", -.02, 60, -side, side, -1.5, 0.0), node="ground")
        # the slab her winch stands on
        b.add(S.on("WINCH SLAB", "concrete", 9, 17, -5, 5, -.6, .18, .03), node="ground")

    def bag(d, hh, L, caps=True):
        """A bag pressed down to ``hh``: its outline keeps its girth."""
        flat = (math.pi * d - math.pi * hh) / 2
        sec = [(flat / 2 * sx + hh / 2 * math.cos(t), hh / 2 + hh / 2 * math.sin(t)) for sx, t in [(1, q) for q in np.linspace(-math.pi / 2, math.pi / 2, 13)] + [(-1, q) for q in np.linspace(math.pi / 2, 3 * math.pi / 2, 13)]]
        rings = []
        cone = d * .85
        for y, f in [(-L / 2 - cone, .10), (-L / 2 - cone * .5, .60), (-L / 2, 1), (-L / 2 + .4, 1), (L / 2 - .4, 1), (L / 2, 1), (L / 2 + cone * .5, .60), (L / 2 + cone, .10)]:
            rings.append([(x * f, y, hh / 2 + (z - hh / 2) * f) for x, z in sec])
        P = np.array(rings)
        m = P.shape[1]
        T = [t for i in range(len(P) - 1) for j in range(m) for t in ((i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m), (i * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m))]
        V, T = P.reshape(-1, 3), np.array(T)
        if np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), np.cross(V[T[:, 1]] - V.mean(0), V[T[:, 2]] - V.mean(0))).sum() < 0:
            T = T[:, ::-1]
        out = [S.part("AIRBAG", "airbag", V, T, 40)]
        if not S.light():
            for y in np.arange(-L / 2 + .5, L / 2, .9):                             # the wound cord shows through the rubber
                out.append(S.tube("BAG CORD", "black", [(x * 1.004, y, hh / 2 + (z - hh / 2) * 1.006) for x, z in sec], .008, 5, closed=True))
        out += [S.disc("BAG END", "steel", (0, q * (L / 2 + cone), hh / 2), .11, .08, "y", 20) for q in (1, -1)] + [S.disc("GAUGE", "yellow", (0, L / 2 + cone + .07, hh / 2 + .12), .06, .04, "y", 16), S.rod("VALVE", "chrome", (0, L / 2 + cone, hh / 2), (0, L / 2 + cone + .18, hh / 2), .025, 10)]
        return out
    pressed, loose = b.piece("airbag pressed", lambda: bag(D, h, long)), b.piece("airbag round", lambda: bag(D, D * .94, long))
    c = tuple(-F[:3, 0])
    with b.tilted(F):
        for i, x in enumerate(X):
            b.put(pressed, (x, 0, 0), 0, f"bag {i + 1}")
            b.move(f"bag {i + 1}", "launch", axis=c, per=.5)                         # a roller goes half as far as what lies on it
        for i in range(3):                                                          # the next ones wait on a strip beside her, on chocks
            xl, yl = X[0] + 1.0 + i * D * 2.4, long + D + 5.0
            b.put(loose, (xl, yl, 0), 0, "ground")
            b.add([S.K.plate("BAG CHOCK", "old_timber", [(xl + e * D * .20, 0), (xl + e * D * .62, 0), (xl + e * D * .62, .20)][::e], S.SIDE, yl + v - .1, yl + v + .1) for e in (1, -1) for v in (-long * .35, long * .35)], node="ground")
        ze = boat.bottom + boat.draught * .9                                        # an eye on her stem for the holding wire
        xe = boat.ahead(ze)
        b.add(S.sheet("TOW PAD", "steel", [(xe + at[0] - .25, 0, ze + at[2] - .16), (xe + at[0] + .20, 0, ze + at[2] - .10), (xe + at[0] + .20, 0, ze + at[2] + .10), (xe + at[0] - .25, 0, ze + at[2] + .16)], .06), node="boat")
        eye = b.at((xe + at[0] + .16, 0, ze + at[2]))
    b.holds += [(round(float(x), 4), round(float(K.y + v), 4)) for x in np.linspace(A, E, 40) for v in (-.2 * boat.beam, 0, .2 * boat.beam)]
    b.control("launch", "Launched", 0, float_ + boat.length * .15, 0.0, "m", 2.0)
    b.move("boat", "launch", axis=c)
    r = .35 + .2 * k
    b.put(b.piece("winch frame", lambda: S.winch_frame(r, 1.1 + .5 * k, "green")), (12, 0, .18), 0, "ground")
    b.put(b.piece("winch drum", lambda: S.drum(r, 1.1 + .5 * k, .032, "green")), (12, 0, .18 + S.winch_high(r)), 0, "winch")
    b.move("winch", "launch", "turn", (0, -1, 0), (12, 0, .18 + S.winch_high(r)), math.degrees(1 / r))
    b.rope("holding wire", (12 - r * 1.13 * math.sin(a * 2), 0, .18 + S.winch_high(r) + r * 1.13 * math.cos(a * 2)), eye, "", "boat", .02 + .012 * k)
    b.put(b.piece("compressor", lambda: [S.rbox("COMPRESSOR", "yellow", (2.6, 1.3, 1.2), (0, 0, 1.0), .12, 3), S.box("COMPRESSOR FRAME", "dark", (3.2, 1.1, .12), (.2, 0, .42)), S.rod("DRAWBAR", "dark", (1.6, 0, .42), (2.7, 0, .42), .05, 8),
                                         *(S.tyre(.34, .2)[0].moved(rotation((0, 0, 1), 90), (0, q * .72, .34)) for q in (1, -1)), *(S.box("LOUVRE", "dark", (.7, .02, .5), (-.6, q * .655, 1.1)) for q in (1, -1))]), (6, boat.beam * .5 + 4, 0), 20, "ground")
    if not S.light():
        with b.tilted(F):
            for i, x in enumerate(X[::2]):
                b.person("STANDING" if i % 2 else "POINTING", (x, -long / 2 - 3.2, 0), 90, look=i % 4)
            y = long / 2 + D * .85 + 1.6                                            # the air hose lies along the bags, its branches taken off and capped
            b.add(S.tube("BAG HOSE", "red", [(X[0], y + .4, .024), *((x, y + .25 * math.sin(x), .024) for x in np.arange(X[0] + 2, X[-1], 2.5)), (X[-1] + 1, y + .3, .024)], .022, 6, spline=2), [o for x in X[1::2] for o in (S.tube("BRANCH HOSE", "red", [(x, y + .25 * math.sin(x), .02), (x + .15, y - .4, .0), (x + .5, y - .75, .0)], .016, 6, spline=3), S.rod("HOSE COUPLING", "steel", (x + .46, y - .70, .01), (x + .56, y - .82, .01), .028, 10))], node="ground")
            b.small("rope coil", lambda: detail.coil(.55, .035, 5), (x0 - boat.length * .3, -long / 2 - 5, 0))
        detail.clutter(b, [("bottles", 8, -boat.beam * .5 - 4, 0, .0), ("skip", 14, boat.beam * .5 + 6, 20), ("timber", 4, -boat.beam * .5 - 3, 12), ("wire", 14.5, 3.5, 0, .18), ("mast", 20, boat.beam * .5 + 14, 180), ("fire", 10, 4.4, 0, .18), ("weeds2", 5, boat.beam * .5 + 8, 0), ("weeds2", 9, -boat.beam * .5 - 8, 40), ("hose", 7, boat.beam * .5 + 2, 0)])
        b.person("OPERATOR", (12 + r * 1.9, -1.3 - .4 * k, .18), 90, look=2)
        b.small("winch desk", detail.desk, (12 + r * 2.4, -2.9, .18), 90)
    b.rest = Rest(tuple((F @ [*at, 1])[:3]), deg, "boat")
    b.facts.update(slope=f"1:{1 / math.tan(a):.0f}", bags=len(X), bag=(D, round(long, 1)), pressed_to=h, load_each=round(boat.weight / len(X)), afloat_after=round(float_, 1))
    if boat.weight > 1000 and boat.length > 90:
        b.notes.append("A ship this size needs a concrete slope, not sand.")


def loadout(b, boat, s):
    """Over skid tracks from the quay onto a barge that lies with its end to it."""
    wet, k = b.water, size(boat.weight)
    K = boat.keel[0]
    ht, hs = .30 + .15 * k, .55 + .35 * k                                            # tracks, shoes
    zk = ht + hs + .25 + .2 * k + .16
    yw = _ways(boat)
    lines = [-yw, yw] if boat.weight < 2500 else [-yw, 0.0, yw]
    gap = .9
    Lb, Bb = round(boat.length * 1.15 + 22, 0), round(boat.wide * 1.35 + 4, 0)
    deep = max(4.0, .22 * Bb)
    x0 = boat.length / 2 + 3
    at = np.array([x0 - boat.mid, 0.0, zk - boat.bottom])
    A, E = K.x0 + at[0], K.x1 + at[0]
    xb = -gap - Lb / 2                                                             # the barge's middle
    go = x0 - xb + 2
    B = "barge"
    zb = 0.0
    o = [(xb - Lb / 2, zb - 1.6), (xb - Lb / 2 + 4, zb - deep), (xb + Lb / 2 - 4, zb - deep), (xb + Lb / 2, zb - 1.6), (xb + Lb / 2, zb - .02), (xb - Lb / 2, zb - .02)]
    b.add(S.plate("BARGE", "dock_side", o, S.SIDE, -Bb / 2, Bb / 2, 0.0), S.on("BARGE DECK", "dock_deck", xb - Lb / 2, xb + Lb / 2, -Bb / 2, Bb / 2, zb - .03, zb), node=B)
    b.add([S.on("BARGE WALE", "dock_side", xb - Lb / 2 + .5, xb + Lb / 2 - .5, q * Bb / 2 - .09, q * Bb / 2 + .09, z - .13, z + .13) for q in (1, -1) for z in (zb - .5, zb - 1.7)],
          [S.on("DECK EDGE", "dock_side", xb - Lb / 2 + 1, xb + Lb / 2 - 1, *sorted((q * (Bb / 2 - .1), q * Bb / 2)), zb, zb + .12) for q in (1, -1)], node=B)
    b.piece("tyre", S.tyre), b.piece("bollard", S.bollard)
    for q in (1, -1):
        for x in np.arange(xb - Lb / 2 + 5, xb + Lb / 2 - 3, 7):
            b.put("tyre", (x, q * (Bb / 2 + .24), zb - .9), 90 if q > 0 else -90, B)
        for x in (xb - Lb / 2 + 2.5, xb, xb + Lb / 2 - 2.5):
            b.put("bollard", (x, q * (Bb / 2 - .8), zb), 0, B)
    b.add([S.box("BALLAST HATCH", "grey", (1.0, 1.0, .18), (x, q * Bb * .40, zb + .09), .03) for x in np.linspace(xb - Lb * .4, xb + Lb * .4, 5) for q in (1, -1)], S.handrail([(xb - Lb / 2 + .3, -Bb / 2 + .3, zb), (xb - Lb / 2 + .3, Bb / 2 - .3, zb)], step=2), node=B)
    # the tracks: on the quay, over the gap, on the barge
    tw = .7 + .4 * k
    xe = E + 5
    seg = 6.0
    tr = b.piece("skid track", lambda: [S.box("SKID TRACK", "blue", (seg - .03, tw, ht), (0, 0, ht / 2), .02), S.box("PTFE", "white", (seg - .2, tw * .5, .02), (0, 0, ht + .008)), *(S.box("TRACK EDGE", "blue", (seg - .03, .06, ht + .10), (0, q * tw * .5, ht / 2 + .05), .01) for q in (1, -1)),
                                         *(S.box("PUSH HOLE", "dark", (.22, .008, .14), (x, q * (tw * .5 + .033), ht * .55)) for q in (1, -1) for x in np.arange(-seg / 2 + .5, seg / 2, 1.0))])
    for y in lines:
        for x in np.arange(seg / 2 + .02, xe, seg):
            b.put(tr, (x, y, 0), 0, "ground")
        for x in np.arange(-gap - seg / 2 - .05, xb - Lb / 2 + 6.5, -seg):
            b.put(tr, (x, y, zb), 0, B)
        b.add(S.box("LINK BEAM", "red", (gap - .17, tw * .55, ht * .92), (-gap / 2 - .055, y, ht * .46), .02), S.box("LINK SLIDE", "white", (gap - .17, tw * .5, .02), (-gap / 2 - .055, y, ht + .008)), S.rod("LINK PIN", "steel", (-.22, y - tw * .42, ht * .4), (-.22, y + tw * .42, ht * .4), .06, 14), node="link")
        b.add(S.rod("LINK SEAT", "steel", (-gap + .05, y - tw * .4, -.03), (-gap + .05, y + tw * .4, -.03), .035, 14), S.box("SEAT BRACKET", "dock_side", (.10, tw * .8, .20), (-gap + .045, y, -.16), .01), node=B)
    # shoes with a jack and timber under her
    n = max(3, round(K.length / (3.0 + 1.8 * k)) + 1)
    xs_ = np.linspace(A + 1.2, E - 1.2, n)
    N, cnt = "skids", 0
    top = ht + hs
    shoe = b.piece("skid shoe", lambda: [S.rbox("SKID SHOE", "yellow", (1.7 + .5 * k, tw * .86, hs * .5), (0, 0, ht + .02 + hs * .25), .04, 2), S.disc("SHOE JACK", "chrome", (0, 0, ht + hs * .72), tw * .26, hs * .46, "z", 28), S.box("SHOE HEAD", "yellow", (1.1, tw * .8, .10), (0, 0, top - .05), .02),
                                         S.box("SHOE PIPE", "black", (1.4, .05, .05), (0, tw * .46, ht + hs * .4), .01)])
    for x in xs_:
        for y in lines:
            if boat.low(x - at[0], y) is None:
                continue
            b.put(shoe, (x, y, 0), 0, N)
            cnt += 1
            C.stack(b, boat, at, x, y, top, 1.0 + .3 * k, min(tw * 1.2, 1.1), N, ("timber", "timber"), cap=.12, least=.12, name="PACKING")
    for y in lines:
        b.add(S.bar("PUSH BEAM", "yellow", (xs_[0], y, ht + hs * .22), (xs_[-1], y, ht + hs * .22), tw * .3, hs * .30), node=N)
        if s["pull"] == "skids":                                                   # push-pull units behind the last shoes
            x = xs_[-1] + .85 + .25 * k                                             # behind the last shoe: cylinder on the shoe, rod on a claw that grips the track
            for e in (1, -1):
                yy, zz = y + e * tw * .22, ht + hs * .30
                b.add(S.rod("PUSH CYLINDER", "yellow", (x, yy, zz), (x + 1.05, yy, zz), .13, 18), S.box("CYLINDER EYE", "yellow", (.26, .10, .22), (x - .05, yy, zz), .02), S.rod("PUSH SEAL", "black", (x + 1.03, yy, zz), (x + 1.08, yy, zz), .115, 18),
                      S.tube("PUSH HOSE", "black", [(x + .15, yy, zz + .12), (x + .1, yy + e * .02, zz + .30), (x - .3, yy, zz + .34), (x - .6, yy, zz + .12)], .018, 6, spline=3), node=N)
                b.add(S.rod("PUSH ROD", "chrome", (x + .30, yy, zz), (x + 1.36, yy, zz), .09, 16), S.box("ROD EYE", "red", (.20, .16, .22), (x + 1.42, yy, zz), .02), node="claws")
            b.add(S.box("PUSH CLAW", "red", (.55, tw * .84, .16), (x + 1.72, y, ht + .11), .02), S.box("CLAW POST", "red", (.24, tw * .72, hs * .36), (x + 1.60, y, ht + hs * .20), .02), [S.box("CLAW CHEEK", "red", (.45, .05, .26), (x + 1.72, y + e * (tw * .5 + .068), ht + .06), .008) for e in (1, -1)], S.box("CLAW YOKE", "red", (.30, tw + .24, .05), (x + 1.72, y, ht + .20), .008), node="claws")
    if s["pull"] == "strands":
        xa = xb - Lb / 2 + 6.5 - .5
        for y in lines:
            b.add([S.plate("ANCHOR CHEEK", "red", [(xa - 1.6, 0), (xa + .7, 0), (xa + .5, ht + 1.5), (xa - .3, ht + 1.5)], S.SIDE, y + q * tw * .42 - .03, y + q * tw * .42 + .03) for q in (1, -1)],
                  S.disc("STRAND JACK", "blue", (xa - .5, y, ht + .85), .34, 1.3, "x", 28), S.disc("JACK HEAD", "steel", (xa - 1.25, y, ht + .85), .25, .25, "x", 28), S.box("JACK PLATE", "red", (.10, tw * .84, .9), (xa + .2, y, ht + .85), .01), node=B)
            b.add(S.box("PULL ANCHOR", "red", (.6, tw * .8, 1.0), (xs_[0] - 1.5, y, ht + .75), .04), S.bar("PULL ARM", "red", (xs_[0] - 1.5, y, ht + .4), (xs_[0], y, ht + hs * .3), tw * .5, .2), node=N)
            # the strands' tails go over a curved guide into a reel in its cage
            xr, zr_, Rr = xa - 3.55, 1.42, 1.0
            b.add([S.tube("STRAND TAIL", "rope_wire", [(xa - 1.36, y + v, ht + .85 + h), (xa - 1.9, y + v * .8, ht + 1.0 + h), (xa - 2.6, y + v * .7, zr_ + Rr * .86 + h * .5), (xr, y + v * .7, zr_ + Rr * .80 + h * .3)], .012, 5, spline=3) for v, h in ((-.10, -.05), (0, -.11), (.10, -.05), (-.10, .06), (0, .11), (.10, .06))],
                  S.K.bar("TAIL GUIDE", "yellow", [(xa - 1.5, y, ht + .64), (xa - 1.9, y, ht + .82), (xa - 2.45, y, zr_ + Rr * .78)], [(-.02, -.18), (.02, -.18), (.02, .18), (-.02, .18)], up=(0, 0, 1)), S.bar("GUIDE LEG", "yellow", (xa - 1.95, y, 0), (xa - 1.95, y, ht + .82), .10, .10),
                  S.revolve("STRAND REEL", "rope_wire", [(Rr * .45, -.24), (Rr * .82, -.24), (Rr * .82, .24), (Rr * .45, .24)], 36, "y", closed=True).moved(t=(xr, y, zr_)), [S.revolve("REEL FLANGE", "steel", [(Rr * .30, e * .27 - .015), (Rr, e * .27 - .015), (Rr, e * .27 + .015), (Rr * .30, e * .27 + .015)], 36, "y", closed=True).moved(t=(xr, y, zr_)) for e in (1, -1)],
                  S.rod("REEL SHAFT", "steel", (xr, y - .48, zr_), (xr, y + .48, zr_), .07, 14), S.disc("REEL HUB", "steel", (xr, y, zr_), Rr * .46, .50, "y", 24), [S.sheet("REEL STAND", "yellow", [(xr - .9, y + e * .42, 0), (xr + .9, y + e * .42, 0), (xr + .16, y + e * .42, zr_ + .14), (xr - .16, y + e * .42, zr_ + .14)], .05) for e in (1, -1)],
                  [S.tube("REEL GUARD", "yellow", [(xr + 1.2 * math.cos(v), y + e * .42, zr_ + 1.2 * math.sin(v)) for v in np.linspace(-.35, math.pi + .35, 15)], .024, 7) for e in (1, -1)], [S.rod("GUARD BAR", "yellow", (xr + 1.2 * math.cos(v), y - .42, zr_ + 1.2 * math.sin(v)), (xr + 1.2 * math.cos(v), y + .42, zr_ + 1.2 * math.sin(v)), .02, 6) for v in (-.35, 1.1, 1.9, 2.7, math.pi + .35)], [S.rod("GUARD POST", "yellow", (xr + e * 1.13, y + f * .42, 0), (xr + e * 1.13, y + f * .42, zr_ - .4), .024, 7) for e in (1, -1) for f in (1, -1)], node=B)
            for e in range(6):
                d = .11
                yy, zz = y + d * math.cos(e * math.pi / 3), ht + .85 + d * math.sin(e * math.pi / 3)
                b.rope("strand", (xa + .2, yy, zz), (xs_[0] - 1.8, yy, zz), B, N, .012)
    if b.ground:
        S.quay_wall(b, 0, -Bb / 2 - 40, Bb / 2 + 40, wet, step=8, deep=8)
        b.add(S.land([(-.0, -Bb / 2 - 40), (E + 40, -Bb / 2 - 40), (E + 40, Bb / 2 + 40), (0, Bb / 2 + 40)], bottom=wet - 9), node="ground")
        for q in (1, -1):
            b.rope("mooring line", (.55, q * (Bb / 2 + 5), .4), (xb + Lb / 2 - 2.5, q * (Bb / 2 - .8), zb + .4), "", B, .035, "rope_soft")
            b.put("bollard", (.55, q * (Bb / 2 + 5), 0), 0, "ground")
    if not S.light():
        D.workplace(b, x0 - boat.length * .40, x0 + boat.length * .42, -boat.wide / 2 - 4, 1, high=0, every=20)
        D.workplace(b, xb - Lb * .3, xb + Lb * .35, Bb * .40, -1, B, zb, high=0, every=34, seed=1)
        for i, x in enumerate(xs_):
            b.add(D.text(str(i + 1), hs * .30, (x, lines[0] - tw * .43 - .012, ht + .02 + hs * .25), (0, -1, 0), mat="black"), node=N)
            for y in (lines[0], lines[-1]):
                b.small("shoe hose", lambda: [S.tube("SHOE HOSE", "black", [(.66, tw * .46, ht + hs * .4), (.9, tw * .50, ht + hs * .34), ((xs_[1] - xs_[0]) / 2, tw * .52, ht + hs * .22), (xs_[1] - xs_[0] - .9, tw * .50, ht + hs * .34), (xs_[1] - xs_[0] - .66, tw * .46, ht + hs * .4)], .018, 6, spline=4)], (x, y, 0), node=N) if i < len(xs_) - 1 else None
        for y in lines:
            for x in np.arange(3, xe, 6):
                b.small("track bolts", lambda: [S.box("TRACK LUG", "blue", (.35, .24, .03), (0, q * (tw * .5 + .12), .015)) for q in (1, -1)] + S.hexes("LUG BOLT", [(d, q * (tw * .5 + .15), .03) for d in (-.1, .1) for q in (1, -1)], r=.022, h=.025), (x, y, 0))
        for x in (xb + Lb / 2 - 7, xb - Lb / 2 + 6):
            b.put(b.piece("deck winch", lambda: [*S.winch_frame(.26, .7, "green"), *(p.moved(t=(0, 0, S.winch_high(.26))) for p in S.drum(.26, .7, .02, "green"))]), (x, -Bb * .40, zb), 0, B)
        for x in np.arange(xb - Lb / 2 + 12, xb + Lb / 2, 12):
            b.add(S.on("DECK SEAM", "dark", x - .03, x + .03, -Bb / 2 + .3, Bb / 2 - .3, zb, zb + .004), node=B)
        for q in (1, -1):                                                            # pumps on deck keep her level: hoses over the side
            b.small("ballast pump", lambda: [S.disc("PUMP", "blue", (0, 0, .5), .34, .8, "z", 22), S.disc("PUMP MOTOR", "blue", (0, 0, 1.15), .22, .5, "z", 20), S.box("PUMP SKID", "dark", (1.1, .9, .12), (0, 0, .06)), S.tube("PUMP HOSE", "blue", [(.34, 0, .5), (1.0, 0, .6), (1.4, .4, .12), (2.0, 1.4, .12), (2.0, 2.4, .10), (2.0, 2.9, -.8)], .10, 12, spline=4)], (xb + Lb * .2, q * (Bb / 2 - 2.6), zb), 0 if q > 0 else 180, B)
        D.gangway(b, (1.6, Bb * .36, .30), (-gap - 2.0, Bb * .36, zb + .30), "gangway", 1.0)
        for e in (1, -1):                                                           # it hinges ashore and rolls on the barge's deck
            yg = Bb * .36 + e * .5
            b.add(S.rod("SHORE PIN", "steel", (1.5, yg - e * .10, .16), (1.5, yg + e * .10, .16), .03, 12), S.box("SHORE FOOT", "galvanised", (.24, .05, .22), (1.5, yg + e * .07, .11), .01))
            b.add(S.disc("DECK WHEEL", "black", (-gap - 1.9, yg - e * .09, zb + .11), .11, .08, "y", 24), S.rod("WHEEL PIN", "steel", (-gap - 1.9, yg - e * .13, zb + .11), (-gap - 1.9, yg + e * .06, zb + .11), .022, 10), S.box("WHEEL CHEEK", "alu", (.12, .02, .20), (-gap - 1.9, yg + e * .045, zb + .16), .004), node="gangway")
        b.person("PANEL", (E + 2.0, lines[0] - 2.2, 0), 180, N, "OFFSHORE", 1)
        b.person("POINTING", (1.5, boat.wide * .5 + 3, 0), 180, look=2)
        b.person("KNEELING", (-gap - .9, lines[0] - 1.4, zb), 45, B, "OFFSHORE", 3)
        D.clutter(b, [("mast", 10, Bb / 2 + 8, 180), ("mast", 10, -Bb / 2 - 8, 0), ("fire", 2.4, Bb / 2 + 1, 0), ("skip", 9, -Bb / 2 - 3, 90), ("wire", 4, -Bb / 2 + 1.4, 0), ("timber", 6.5, -Bb / 2 + 1.6, 6), ("puddle2", 12, boat.wide / 2 + 4, 0), ("weeds2", 6, Bb / 2 + 3, 0), ("barrier", 1.2, Bb / 2 - 1, 0), ("barrier", 1.2, -Bb / 2 + 5, 0)])
    b.control("barge", "Barge up and down", -.15, .15, 0.0, "m", .001)                # what the pumps let her go up and down while she crosses
    b.move("link", "barge", "turn", (0, 1, 0), (-.22, 0, ht * .4), math.degrees(1 / (gap - .22)))
    b.move("gangway", "barge", "turn", (0, 1, 0), (1.5, 0, .16), math.degrees(1 / (3.4 + gap)))
    b.control("skid", "Skidded", 0, go, 0.0, "m", .003)
    b.move(B, "barge")
    b.move(N, "barge", share=("skid", ((0, 0), (x0 - boat.length / 2 + gap, 0), (x0 + boat.length / 2 + gap, 1))))       # as much of her as is on it
    b.move(N, "skid", axis=(-1, 0, 0))
    if s["pull"] == "skids":                                                       # the claws hold the track while she moves one stroke, then follow
        steps = [q for i in range(int(go / .7) + 1) for q in ((i * .7, 0.0), (i * .7 + .64, .64))]
        b.move("claws", "skid", axis=(1, 0, 0), table=steps, on=N)
    b.rest = Rest(tuple(at), 0.0, N)
    b.grown[B] = wet + .1
    b.notes.append("Keep the barge's deck level with the quay while she crosses: water out of its tanks as her weight comes on.")
    b.facts.update(own_weight=round(Lb * Bb * .30, 0), barge=(Lb, Bb, round(deep, 1)), tracks=len(lines), shoes=cnt, load_each=round(boat.weight / max(1, cnt)), pull=round(boat.weight * .05 * 9.81), way=round(go, 1))


KINDS = (
    Kind("ways_end", "Launching ways, lengthwise", "ship", ways_end, (Field("slope", "Slope, 1 in", lo=10, hi=25, step=1, start=16), Field("poppet", "Her ends rest on", (("steel", "Steel cradles, one on a rocker"), ("timber", "Timber frames"))), Field("blocks", "Building blocks", (("off", "Taken away"), ("on", "Still under her")))), 90000, 360,
         "She slides stern first down two greased ways; heaps of chain stop her.", lambda boat, s: (boat.length * .80 + 4) / s["slope"], shortest=18, fin=False),
    Kind("ways_side", "Launching ways, sideways", "ship", ways_side, (Field("slope", "Slope, 1 in", lo=5, hi=14, step=.5, start=8), Field("ways", "At the quay's edge the ways", (("tilting", "Tip over with her"), ("fixed", "End")))), 15000, 170, "She slides over the quay's edge on many short ways and drops in.", 1.6, shortest=18, fin=False),
    Kind("airbags", "Airbags on a beach", "ship", airbags, (Field("slope", "Slope", lo=1, hi=8, step=.25, unit="°", start=3.0), Field("bag", "Bags", (("auto", "By her weight"), *((f"{d:g}", f"{d:g} m") for d in BAGS)))), 25000, 190,
         "Rubber bags roll under her flat bottom; a winch lets her go.", lambda boat, s: boat.length * .8 * math.sin(math.radians(s["slope"])), flat=.12, shortest=18, fin=False),
    Kind("loadout", "Skids onto a barge", "ship", loadout, (Field("pull", "Moved by", (("strands", "Strand jacks on the barge"), ("skids", "Push units on the tracks"))),), 30000, 230, "From the quay over steel tracks onto a barge, which sinks later or sails with her.", 2.2, shortest=18, fin=False),
)
