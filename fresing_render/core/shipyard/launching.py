"""Launching (task 0900a): down greased ways lengthwise and sideways, on airbags over a beach, on skids onto a barge. Sizes: ``tasks/0900/REF-yard.md`` part 3."""
from __future__ import annotations

import math

import numpy as np

from . import carry as C
from . import kit as S
from .slipways import size
from .spec import Field, Kind, Rest, rotation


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
    float_ = (boat.draught + zk - wet) / math.sin(a) + x0
    wide = boat.wide + 8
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
            for x in (E - .4, E + .05 * boat.length, A + .4):
                got = boat.pad(x - at[0], q)
                if got is None:
                    continue
                p, nr = got[0] + at, got[1]
                foot = np.array([x, q * yw, hg + hs])
                b.add([S.bar("POPPET", "softwood", foot + (d, 0, 0), p + (d * .8, 0, -.10), .34, .34) for d in (-.5, 0, .5)], C.pad_post(foot, p, nr, "softwood", .55, .12, False)[:2],
                      S.bar("POPPET TIE", "steel", foot + (-.7, 0, .5), foot + (.7, 0, .5), .4, .05), node=N)
        nk = 0
        if s["blocks"] == "on":                                                      # still on her building blocks
            nk = C.keel_blocks(b, boat, at, 0.0, 2.4, .8, 1.1, "blocks")
        for q in (1, -1):                                                           # the triggers hold the sliding ways
            x = A + (E - A) * .62
            b.add(S.box("TRIGGER", "red", (1.0, .25, .5), (x, q * (yw - w * .85), hg + .10), .02), S.rod("TRIGGER RAM", "chrome", (x - .5, q * (yw - w * .85), hg + .1), (x - 1.5, q * (yw - w * .85), .3), .06, 12), node="ground")
        # heaps of chain slow her down, each on a wire
        nc = 3 + round(3 * k)
        for q in (1, -1):
            for i in range(nc):
                x, y = x0 + boat.length * (.42 - .75 * i / max(1, nc - 1)), q * (wide / 2 - 1.3)
                b.put(b.piece("chain heap", chain_heap), (x, y, 0), 40 * i, f"drag {q * (i + 1)}", stretch=(1 + .3 * k,) * 3)
                b.rope("drag wire", (x, y, .5), (x0 + boat.length * (.30 - .25 * i / nc), q * boat.beam * .47, zk + boat.draught * 1.02), f"drag {q * (i + 1)}", N, .02)
                pull = float_ * (.45 + .06 * i)                                     # it starts to drag when its wire is out
                b.move(f"drag {q * (i + 1)}", "launch", "slide", tuple(-F[:3, 0]), table=((0, 0), (pull, 0), (float_ + boat.length * .35, max(0.0, min(-dry - 4 + x, float_ + boat.length * .35 - pull)) * .5)))
    b.control("launch", "Launched", 0, float_ + boat.length * .35, 0.0, "m", 5.0)
    b.move(N, "launch", axis=tuple(-F[:3, 0]))
    b.rest = Rest(tuple((F @ [*at, 1])[:3]), deg, N)
    b.facts.update(slope=f"1:{s['slope']:g}", ways=2, way=(round(down, 1), round(w, 2)), pressure=round(boat.weight / (2 * w * .92 * (E - A)), 1), chains=2 * nc, blocks=nk, afloat_after=round(float_, 1))


def chain_heap():
    dice, out = np.random.default_rng(5), []
    n = 6 if S.light() else 34
    link = S.tube("CHAIN LINK", "rust", [(.30 * math.cos(t) * 1.35, .19 * math.sin(t), 0) for t in np.arange(10) * math.pi / 5], .055, 6, closed=True)
    for i in range(n):
        r, a = 1.15 * math.sqrt(dice.random()), dice.random() * 6.28
        h = .10 + .75 * max(0, 1 - r / 1.25) * dice.random()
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
    X = C.spread(K.x0 + .8 - boat.mid, K.x1 - .8 - boat.mid, 1, n)[:n]
    top = 1.2 + boat.wide * 1.0
    rise = (top - y0) * math.sin(math.radians(deg))
    if b.ground:
        x1 = boat.length / 2 + 26
        b.add(S.land([(-x1, y0 - top - 55), (x1, y0 - top - 55), (x1, -.05), (-x1, -.05)], bottom=wet - 6), node="ground")
        Q = np.eye(4)
        Q[:3, :3] = rotation((0, 0, 1), -90)
        with b.tilted(Q):
            S.quay_wall(b, 0, -x1, x1, wet, step=9, deep=6, fenders="")
    N = "slides"
    dz = lambda y: -y * math.sin(math.radians(deg)) + F[2, 3]                         # the slope's height there                       # noqa: E731
    with b.tilted(F):
        Lw = top - y0 + 1.0
        for x in X:
            b.add(S.on("GROUND WAY", "old_timber", x - w / 2 * 1.15, x + w / 2 * 1.15, y0 - top, .7, hg * .5, hg), S.on("GREASE", "grease", x - w * .47, x + w * .47, y0 - top + .2, .7, hg, hg + .012),
                  [S.on("RIBAND", "timber", x + q * w * .62 - .06, x + q * w * .62 + .06, y0 - top, .7, hg * .9, hg + .18) for q in (1, -1)], node="ground")
            b.add(S.on("SLIDING BLOCK", "timber", x - w * .45, x + w * .45, y0 - boat.beam * .40, y0 + boat.beam * .40, hg + .01, hg + hs, .02), node=N)
            for f in (-.27 * boat.beam, 0, .27 * boat.beam) if len(boat.keel) == 1 else [q.y for q in boat.keel]:
                C.stack(b, boat, at, x, y0 + f, hg + hs, w * .85, .8 + .3 * k, N, ("timber", "timber"), cap=.12, least=.12, name="PACKING")
            b.add(S.box("TRIGGER", "red", (.18, .5, .45), (x + w * .75, y0 + boat.beam * .44, hg), .02), node="ground")
    # stools carry the ways: the slope stands on level ground
    for x in X:
        for y in np.linspace(y0 - top + .5, -.6, max(3, int(Lw / 3.2))):
            z = dz(y) + hg * .5
            if z > .15:
                b.add(S.box("WAY STOOL", "precast", (w * 1.7, .6, z), (x, y, z / 2), .02), node="ground")
    go = (abs(y0) + boat.wide * .75 + 4)
    fl = wet - boat.z
    z0 = float((F @ [*at, 1])[2])
    t = math.tan(math.radians(deg))
    edge = abs(y0) * .92
    ys = [(0, 0), (edge, edge), (go, go), (go * 1.7, go * 1.7)]
    zs = [(0, 0), (edge, -edge * t), (edge + (go - edge) * .45, -edge * t - (z0 - edge * t - fl) * .55), (go, min(fl - z0 - .3, -edge * t)), (go * 1.7, min(fl - z0 - .3, -edge * t))]
    b.control("launch", "Launched", 0, go * 1.7, 0.0, "m", 5.0)
    b.move(N, "launch", axis=(0, 1, 0), table=ys)
    b.move(N, "launch", axis=(0, 0, 1), table=zs)
    b.rest = Rest(tuple((F @ [*at, 1])[:3]), 0.0, N, roll=deg)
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
    float_ = (boat.draught + h - wet) / math.sin(a) + x0 + boat.length * .1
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
        for i in range(3):                                                          # the next ones lie ready before her
            b.put(loose, (min(X[0], x0 + boat.x0) - D * 1.6 - i * D * 2.6, 0, 0), 0, "ground")
        eye = b.at((x0 - boat.mid + E - .5, 0, h + boat.draught * .25))
    b.control("launch", "Launched", 0, float_ + boat.length * .15, 0.0, "m", 2.0)
    b.move("boat", "launch", axis=c)
    r = .35 + .2 * k
    b.put(b.piece("winch frame", lambda: S.winch_frame(r, 1.1 + .5 * k, "green")), (12, 0, .18), 0, "ground")
    b.put(b.piece("winch drum", lambda: S.drum(r, 1.1 + .5 * k, .032, "green")), (12, 0, .18 + S.winch_high(r)), 0, "winch")
    b.move("winch", "launch", "turn", (0, -1, 0), (12, 0, .18 + S.winch_high(r)), math.degrees(1 / r))
    b.rope("holding wire", (12 - r, 0, .18 + S.winch_high(r)), eye, "", "boat", .02 + .012 * k)
    b.put(b.piece("compressor", lambda: [S.rbox("COMPRESSOR", "yellow", (2.6, 1.3, 1.2), (0, 0, 1.0), .12, 3), S.box("COMPRESSOR FRAME", "dark", (3.2, 1.1, .12), (.2, 0, .42)), S.rod("DRAWBAR", "dark", (1.6, 0, .42), (2.7, 0, .42), .05, 8),
                                         *(S.tyre(.34, .2)[0].moved(rotation((0, 0, 1), 90), (0, q * .72, .34)) for q in (1, -1)), *(S.box("LOUVRE", "dark", (.7, .02, .5), (-.6, q * .655, 1.1)) for q in (1, -1))]), (6, boat.beam * .5 + 4, 0), 20, "ground")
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
    Lb, Bb = round(boat.length * 1.15 + 14, 0), round(boat.wide * 1.35 + 4, 0)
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
        for x in np.arange(-gap - seg / 2 - .05, xb - Lb * .46, -seg):
            b.put(tr, (x, y, zb), 0, B)
        b.add(S.box("LINK BEAM", "red", (gap + 1.0, tw * .55, ht * .92), (-gap / 2, y, ht * .46), .02), node="ground")
    # shoes with a jack and timber under her
    n = max(3, round(K.length / (3.0 + 1.8 * k)) + 1)
    xs_ = C.spread(A + 1.2, E - 1.2, 1, n)[:n]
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
            for x in (xs_[0] - 1.9, xs_[-1] + 1.9):
                b.add(S.rod("PUSH CYLINDER", "yellow", (x - .7, y, ht + .3), (x + .3, y, ht + .3), .16, 18), S.rod("PUSH ROD", "chrome", (x + .3, y, ht + .3), (x + 1.0, y, ht + .3), .09, 14), S.box("PUSH CLAW", "red", (.5, tw * 1.12, .34), (x - .8, y, ht + .14), .03), node=N)
    if s["pull"] == "strands":
        xa = xb - Lb * .46 - .5
        for y in lines:
            b.add([S.plate("ANCHOR CHEEK", "red", [(xa - 1.6, 0), (xa + .7, 0), (xa + .5, ht + 1.5), (xa - .3, ht + 1.5)], S.SIDE, y + q * tw * .42 - .03, y + q * tw * .42 + .03) for q in (1, -1)],
                  S.disc("STRAND JACK", "blue", (xa - .5, y, ht + .85), .34, 1.3, "x", 28), S.disc("JACK HEAD", "steel", (xa - 1.25, y, ht + .85), .25, .25, "x", 28), S.box("JACK PLATE", "red", (.10, tw * .84, .9), (xa + .2, y, ht + .85), .01), node=B)
            b.add(S.box("PULL ANCHOR", "red", (.6, tw * .8, 1.0), (xs_[0] - 1.5, y, ht + .75), .04), S.bar("PULL ARM", "red", (xs_[0] - 1.5, y, ht + .4), (xs_[0], y, ht + hs * .3), tw * .5, .2), node=N)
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
    b.control("barge", "Barge up and down", -1.5, 1.5, 0.0, "m", .001)
    b.control("skid", "Skidded", 0, go, 0.0, "m", .003)
    b.move(B, "barge")
    b.move(N, "skid", axis=(-1, 0, 0))
    b.rest = Rest(tuple(at), 0.0, N)
    b.grown[B] = wet + .1
    b.notes.append("Keep the barge's deck level with the quay while she crosses: water out of its tanks as her weight comes on.")
    b.facts.update(barge=(Lb, Bb, round(deep, 1)), tracks=len(lines), shoes=cnt, load_each=round(boat.weight / max(1, cnt)), pull=round(boat.weight * .05 * 9.81), way=round(go, 1))


KINDS = (
    Kind("ways_end", "Launching ways, lengthwise", "ship", ways_end, (Field("slope", "Slope, 1 in", lo=10, hi=25, step=1, start=16), Field("blocks", "Building blocks", (("off", "Taken away"), ("on", "Still under her")))), 60000, 260,
         "She slides stern first down two greased ways; heaps of chain stop her.", lambda boat, s: (boat.length * .80 + 4) / s["slope"], shortest=18, fin=False),
    Kind("ways_side", "Launching ways, sideways", "ship", ways_side, (Field("slope", "Slope, 1 in", lo=5, hi=14, step=.5, start=8),), 15000, 170, "She slides over the quay's edge on many short ways and drops in.", 1.6, shortest=18, fin=False),
    Kind("airbags", "Airbags on a beach", "ship", airbags, (Field("slope", "Slope", lo=1, hi=8, step=.25, unit="°", start=3.0), Field("bag", "Bags", (("auto", "By her weight"), *((f"{d:g}", f"{d:g} m") for d in BAGS)))), 25000, 190,
         "Rubber bags roll under her flat bottom; a winch lets her go.", lambda boat, s: boat.length * .8 * math.sin(math.radians(s["slope"])), flat=.12, shortest=18, fin=False),
    Kind("loadout", "Skids onto a barge", "ship", loadout, (Field("pull", "Moved by", (("strands", "Strand jacks on the barge"), ("skids", "Push units on the tracks"))),), 30000, 230, "From the quay over steel tracks onto a barge, which sinks later or sails with her.", 2.2, shortest=18, fin=False),
)
