"""What people sit at, lie on and cook with outside (task 1015c): tables, chairs, benches, lounge set, parasol, awning, barbecue, fire bowl,
hammock, deck chair, hot tub, pools."""
from __future__ import annotations

import math

import numpy as np

from .base import Draw, Thing, disc, oblong

WOODS = ("teak", "larch", "oak", "silver_wood", "brown")
METAL = ("anthracite", "white", "black", "sage", "light_grey", "taupe")


def _slats(d: Draw, look, w, dep, z, board=.09, t=.022, along=0, gap=.007, r=None):
    """A top of slats, w x dep, its upper face at z."""
    if d.far:
        return d.box(look, (w, dep, t), (0, 0, z - t / 2))
    n = max(2, round((dep if along == 0 else w) / board))
    for i in range(n):
        if along == 0:
            d.box(look, (w, dep / n - gap, t), (0, -dep / 2 + (i + .5) * dep / n, z - t / 2), r=r)
        else:
            d.box(look, (w / n - gap, dep, t), (-w / 2 + (i + .5) * w / n, 0, z - t / 2), r=r)


def _table(d: Draw, a):
    w, dep, h, s = a.w, a.d, a.h, a["style"]
    if s == "round":                                                 # bistro: a round top on three bent legs
        r = min(w, dep) / 2
        d.turned("paint", [(0, h - .012), (r - .012, h - .012), (r, h - .006), (r, h), (0, h)], n=d.n(72, 36, 10))
        d.tube("paint", [(r * .99 * math.cos(t), r * .99 * math.sin(t), h - .014) for t in np.linspace(0, 2 * math.pi, d.n(60, 30, 10), endpoint=False)], .009, closed=True)
        for i in range(3):
            t = 2.094 * i + .5
            c, q = math.cos(t), math.sin(t)
            d.tube("paint", [(c * r * .72, q * r * .72, h - .015), (c * .10, q * .10, h * .55), (c * .09, q * .09, h * .42), (c * r * .80, q * r * .80, .005)], .009, spline=5)
        d.tube("paint", [(.095 * math.cos(t), .095 * math.sin(t), h * .48) for t in np.linspace(0, 2 * math.pi, 18, endpoint=False)], .006, closed=True)
    elif s == "picnic":                                              # table and benches in one
        _slats(d, "wood", w, .74, h, .145, .038)
        for y in (-.62, .62):
            with d.at((0, y, 0)):
                _slats(d, "wood", w, .27, .44, .135, .038)
        for x in (-w * .33, w * .33):
            for q in (-1, 1):
                d.stick_square("wood", (x, q * .24, h - .05), (x, q * .60, 0), (.038, .09))
            d.box("wood", (.038, 1.5, .09), (x + .04, 0, .36))
            d.box("wood", (.038, .70, .09), (x + .04, 0, h - .085))
            d.stick_square("wood", (x + (.04 if x < 0 else -.04), 0, .36), (x * .15, 0, h - .06), (.038, .07))
    elif s == "glass":                                               # alu with a glass top
        d.box("glass", (w - .03, dep - .03, .006), (0, 0, h - .006))
        for y in (-1, 1):
            d.box("paint", (w, .035, .03), (0, y * (dep / 2 - .017), h - .022), r=.006)
        for x in (-1, 1):
            d.box("paint", (.035, dep, .03), (x * (w / 2 - .017), 0, h - .022), r=.006)
            for y in (-1, 1):
                d.stand("paint", (.045, .045, h - .035), (x * (w / 2 - .024), y * (dep / 2 - .024), 0), r=.006)
        if not d.far:
            for x in (-.05, .05):
                d.box("milk", (.02, dep - .05, .002), (x * w * 4, 0, h - .012))
    else:                                                            # solid wood, or steel legs under wood ("steel")
        _slats(d, "wood", w, dep, h, .095, .028, along=0)
        leg = .075 if s == "wood" else .05
        look = "wood" if s == "wood" else "paint#2a2d30"
        x, y = w / 2 - leg / 2 - .04, dep / 2 - leg / 2 - .03
        if s == "wood":
            for q in (-1, 1):
                d.box(look, (2 * x - leg, .024, .085), (0, q * y, h - .072))
                d.box(look, (.024, 2 * y - leg, .085), (q * x, 0, h - .072))
                for p in (-1, 1):
                    d.stand(look, (leg, leg, h - .03), (q * x, p * y, 0), r=.006)
        else:
            for q in (-1, 1):
                for p in (-1, 1):
                    d.stand(look, (leg, leg, h - .03), (q * (x - .10), p * y, 0))
                d.box(look, (leg, 2 * y, leg), (q * (x - .10), 0, leg / 2))
                d.box(look, (leg, 2 * y, leg), (q * (x - .10), 0, h - .055))
    if a["laid"] == "yes" and not d.far:
        _laid(d, a, h, min(w, 2.0) if s != "round" else .4)


def _laid(d: Draw, a, h, w):
    """Glasses, a jug, a plate, a book left on a table."""
    q = a.rnd
    jug = [(0, 0), (.045, 0), (.058, .05), (.050, .16), (.055, .21), (.052, .21), (.046, .16), (.053, .05), (.042, .006), (0, .006)]
    d.turned("glass", jug, (-.05, .03, h), n=d.n(40, 18))
    d.turned("water", [(0, .13), (.050, .13)], (-.05, .03, h), n=d.n(40, 18))
    for i in range(3 if w > .6 else 2):
        x, y = q.uniform(-.38, .38) * w, q.choice((-1, 1)) * q.uniform(.14, .22)
        d.turned("glass", [(0, 0), (.028, 0), (.034, .11), (.032, .11), (.026, .006), (0, .006)], (x, y, h), n=d.n(32, 14))
    if w > .8:
        d.turned("clay#e8e6df", [(0, .004), (.075, .004), (.125, .018), (.128, .021), (.075, .010), (0, .010)], (w * .22, -.05, h), n=d.n(48, 24))
        d.box("board#d9d2c0", (.15, .21, .018), (-w * .30, -.10, h + .010), rz=24)
        d.box("board#8a2f2a", (.155, .215, .003), (-w * .30, -.10, h + .021), rz=24)


def _chair(d: Draw, a):
    s = a["style"]
    w, dep = a.w, a.d
    if s == "stack":                                                 # moulded plastic, one piece
        x = np.linspace(-1, 1, d.n(25, 13, 4))
        prof = [(-.215, .395), (-.205, .432), (-.10, .425), (.05, .415), (.15, .430), (.195, .50), (.235, .68), (.265, .86), (.262, .885)]
        t = np.linspace(0, 1, d.n(33, 17, 5))
        q = np.linspace(0, 1, len(prof))
        y, z = np.interp(t, q, [p[0] for p in prof]), np.interp(t, q, [p[1] for p in prof])
        hw = np.interp(t, [0, .5, .75, 1], [.215, .225, .225, .195])
        P = np.stack([np.stack([hw * k, y - .030 * k ** 2 * (t > .55), z + .018 * k ** 2 * (t < .55)], 1) for k in x])
        d.grid("plastic", P, .006, angle=60)
        for k in (-1, 1):
            d.tube("plastic", [(k * .215, -.20, .40), (k * .245, -.235, .0)], [.022, .015])
            d.tube("plastic", [(k * .215, .16, .42), (k * .235, .265, .0)], [.022, .015])
            d.tube("plastic", [(k * .225, -.20, .42), (k * .262, -.215, .60), (k * .268, -.16, .655), (k * .262, .06, .66), (k * .225, .215, .70)], [.018, .019, .021, .021, .016], spline=3, flat=.7)
        return
    look = "wood" if s in ("folding", "arm") else "paint"
    if s == "wire":                                                  # steel wire, a round seat and a cushion
        for k in (-1, 1):
            d.tube("paint", [(k * .20, -.21, 0), (k * .19, -.19, .44), (k * .19, .16, .43), (k * .21, .23, 0)], .008, spline=2)
            d.tube("paint", [(k * .18, .16, .43), (k * .20, .22, .66), (k * .13, .265, .84), (0, .275, .88)], .008, spline=4)
        d.tube("paint", [(.205 * math.cos(t), -.02 + .205 * math.sin(t), .445) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)], .007, closed=True)
        for i in range(-3, 4):
            x = i * .052
            d.stick("paint", (x, -.02 - math.sqrt(max(.205 ** 2 - x * x, 0)), .445), (x, -.02 + math.sqrt(max(.205 ** 2 - x * x, 0)), .445), .0028)
            if abs(i) < 3:
                d.stick("paint", (x, .175, .445), (x * .8, .27, .875 - abs(i) * .012), .0028)
        d.soft("cloth#d8d2c2", (.37, .37, .045), (0, -.02, .474), r=.020, puff=.010)
        return
    if s == "folding":                                               # slats on crossed legs
        for i in range(6 if not d.far else 1):
            d.box("wood", (w - .06, .052 if not d.far else .38, .018), (0, -.17 + i * .064 if not d.far else 0, .44))
        for k in (-1, 1):
            x = k * (w / 2 - .035)
            d.stick_square("wood", (x, -.21, 0), (x, .235, .88), (.020, .036))
            d.stick_square("wood", (x - k * .026, .23, 0), (x - k * .026, -.19, .43), (.020, .036))
        for z in (.60, .72, .84):
            d.box("wood", (w - .09, .014, .075), (0, .235 - (.88 - z) * .505, z), rx=-27, along=0)
        d.stick("steel", (-w / 2, .02, .24), (w / 2, .02, .24), .006)
        return
    sh = .43                                                         # an armchair, of wood or of metal
    r = .045 if s == "arm" else .028
    x = w / 2 - r / 2
    for k in (-1, 1):
        d.stand(look, (r, r, .64), (k * x, -dep / 2 + r / 2 + .02, 0))
        d.stick_square(look, (k * x, dep / 2 - .10, 0), (k * x, dep / 2 - .03, .92), (r, r))
        d.box(look, (r * 1.45, dep - .06, .024), (k * x, -.005, .652), r=.006)
        d.box(look, (r * .6, dep - .13, .055), (k * x, 0, sh - .055))
    with d.at((0, -.01, 0)):
        _slats(d, look, w - 2 * r, dep - .10, sh, .062, .018)
    d.box(look, (w - 2 * r, .022, .07), (0, dep / 2 - .035, .885), rx=-4)
    n = 7
    for i in range(n) if not d.far else ():
        d.box(look, (.036, .014, .42), (-(w - 2 * r) / 2 + (i + .5) * (w - 2 * r) / n, dep / 2 - .058, .665), rx=-4.5)
    if a.form == 1:
        d.soft("cloth#c9c3b2", (w - 2 * r - .02, dep - .13, .06), (0, -.01, sh + .030), r=.026, puff=.012)


def _bench(d: Draw, a):
    w, dep, s = a.w, a.d, a["style"]
    if s == "stone":
        for x in (-w * .32, w * .32):
            d.stand("stone#a29c90", (.14, dep * .74, .37), (x, 0, 0), r=.012)
        d.stand("stone#a29c90", (w, dep * .9, .085), (0, 0, .37), r=.015)
        return
    if s == "sleeper":
        for x in (-w * .33, w * .33):
            d.stand("wood", (.20, dep * .8, .32), (x, 0, 0), along=1, r=.008)
        d.stand("wood", (w, dep * .85, .12), (0, 0, .32), r=.008)
        return
    iron = s == "park"
    if iron:                                                         # cast ends, slats
        for k in (-1, 1):
            x = k * (w / 2 - .07)
            m = "paint#1d2321"
            d.tube(m, [(x, -.24, .0), (x, -.21, .20), (x, -.23, .40), (x, -.16, .43), (x, .10, .41), (x, .17, .45), (x, .25, .82)], .017, spline=3)
            d.tube(m, [(x, .26, .0), (x, .17, .20), (x, .13, .41)], .017, spline=3)
            d.tube(m, [(x, -.23, .40), (x, -.27, .58), (x, -.20, .64), (x, .12, .63), (x, .20, .60)], .015, spline=3)
            d.tube(m, [(x, -.05 + .07 * math.cos(t), .30 + .07 * math.sin(t)) for t in np.linspace(0, 5.6, 14)], .009)
        for i in range(6 if not d.far else 1):
            d.box("wood", (w, .055 if not d.far else .38, .030), (0, -.17 + i * .066 if not d.far else -.01, .455 - .012 * math.sin(i * .6)))
        for i in range(5 if not d.far else 1):
            f = (i + .5) / 5 if not d.far else .5
            d.box("wood", (w, .024, .060 if not d.far else .36), (0, .155 + .085 * f, .48 + .36 * f), rx=-13)
        return
    r = .055
    x = w / 2 - r / 2
    for k in (-1, 1):
        d.stand("wood", (r, r, .62), (k * x, -dep / 2 + r / 2, 0))
        d.stick_square("wood", (k * x, dep / 2 - .10, 0), (k * x, dep / 2 - .03, .87), (r, r))
        d.box("wood", (r * 1.4, dep - .02, .028), (k * x, 0, .634), r=.007)
    for y in (-dep / 2 + .03, dep / 2 - .11):
        d.box("wood", (w - 2 * r, .026, .08), (0, y, .375))
    _slats(d, "wood", w - 2 * r * .2, dep - .09, .44, .075, .020) if d.far else [d.box("wood", (w - 2 * r, .064, .020), (0, -dep / 2 + .07 + i * .073, .43)) for i in range(max(3, round((dep - .16) / .073)))]
    d.box("wood", (w - 2 * r, .028, .08), (0, dep / 2 - .035, .83), rx=-5)
    n = max(6, round(w / .10))
    for i in range(n) if not d.far else ():
        d.box("wood", (.045, .015, .37), (-(w - 2 * r) / 2 + (i + .5) * (w - 2 * r) / n, dep / 2 - .055, .62), rx=-5)


def _lounge(d: Draw, a):
    """A corner of cushions on a low frame, with a low table."""
    w, dep = a.w, a.d
    pallet = a["style"] == "pallet"
    frame = "wood" if pallet else "paint"
    cush = "cloth" + ("#6f7472", "#c9bfa9", "#4d5a63", "#8f9a86")[a.form]
    sd = .80
    base = .22 if pallet else .26

    def seat(x, y, lw, ld, back):
        if pallet:
            for k in (0, 1):
                for i in range(5 if not d.far else 1):
                    d.box(frame, (lw, ld / 5 - .025 if not d.far else ld, .020), (x, y - ld / 2 + (i + .5) * ld / 5 if not d.far else y, .115 + .115 * k), tone=d.rnd.random())
                for q in (-1, 0, 1):
                    d.box(frame, (.09, ld - .02, .085), (x + q * (lw / 2 - .05), y, .055 + .118 * k))
        else:
            d.box(frame, (lw, ld, .05), (x, y, base - .025), r=.01)
            for q in (-1, 1):
                for p in (-1, 1):
                    d.stand(frame, (.045, .045, base - .05), (x + q * (lw / 2 - .05), y + p * (ld / 2 - .05), 0))
        d.soft(cush, (lw - .02, ld - .02, .15), (x, y, base + .078), r=.045, puff=.018)
        bz, bh = base + .15, .36
        for side in back:
            if side == "back":
                d.soft(cush, (lw - .04, .15, bh), (x, y + ld / 2 - .09, bz + bh / 2 + .01), r=.05, puff=.022, rx=-9)
                if not pallet:
                    d.box(frame, (lw, .04, .40), (x, y + ld / 2 + .005, base + .17), r=.01)
            else:
                s = -1 if side == "left" else 1
                d.soft(cush, (.15, ld - .04, bh), (x + s * (lw / 2 - .09), y, bz + bh / 2 + .01), r=.05, puff=.022, ry=s * 9)
                if not pallet:
                    d.box(frame, (.04, ld, .40), (x + s * (lw / 2 + .005), y, base + .17), r=.01)
    n = max(1, round((w - sd) / .8))
    sw = (w - sd) / n
    y = dep / 2 - sd / 2
    seat(-w / 2 + sd / 2, y, sd, sd, ("back", "left"))
    for i in range(n):
        seat(-w / 2 + sd + (i + .5) * sw, y, sw, sd, ("back", "right") if i == n - 1 and w > 2.9 else ("back",))
    m = max(1, round((dep - sd) / .8))
    sl = (dep - sd) / m
    for i in range(m):
        seat(-w / 2 + sd / 2, dep / 2 - sd - (i + .5) * sl, sd, sl, ("left",))
    if not d.far:
        for x, y_, c, rz in ((-w / 2 + .36, dep / 2 - .33, "#c4632f", 40), (w / 2 - .55, dep / 2 - .27, "#e2ddcf", -14)):
            d.soft("cloth" + c, (.42, .13, .42), (x, y_, base + .36), r=.055, puff=.045, rz=rz, rx=-18)
    tx, ty = min(w / 2 - .5, .35), -dep / 2 + (dep - sd) * .5 - .05
    if pallet:
        d.other("table", (tx, ty, 0), size=(.8, .6, .4), style="wood", colour="silver_wood")
    else:
        for q in (-1, 1):
            for p in (-1, 1):
                d.stand(frame, (.04, .04, .32), (tx + q * .36, ty + p * .24, 0))
        d.box(frame, (.80, .56, .035), (tx, ty, .335), r=.006)


def _parasol(d: Draw, a):
    r, h = a.w / 2, a.h
    if a["kind"] == "arm":                                           # hangs from an arm beside it
        px, py = r + .30, 0.0
        n = 8
    else:
        px, py = 0.0, 0.0
        n = 6 if a.w < 2.6 else 8
    shut = a["state"] == "shut"
    top = h - .06
    look = "cloth"
    pole = "alu" if a.form else "wood#a9834f"
    if a["kind"] == "arm":
        for q in range(4):
            d.stand("slab#8f8d87", (.44, .44, .06), (px + .235 * (1 if q in (0, 3) else -1), py + .235 * (1 if q < 2 else -1), 0))
            d.box("paint#3b3e41", (.95, .06, .03), (px, py, .075), rz=90 * (q % 2)) if q < 2 else None
        d.stand("paint#3b3e41", (.075, .055, h - .15), (px, py, .06), r=.012)
        d.tube("paint#3b3e41", [(px, 0, h * .62), (px * .55, 0, h - .02), (.0, 0, h + .02)], .024, spline=4)
        d.stick("paint#3b3e41", (0, 0, h + .02), (0, 0, h - .30), .016)
    else:
        d.stick(pole, (0, 0, .05), (0, 0, h), .020)
        base = "concrete#8a8a86"
        d.turned(base, [(0, 0), (.24, 0), (.25, .02), (.24, .055), (.07, .075), (.035, .10), (.035, .30), (0, .30)], n=d.n(48, 24, 8))
        d.ball(pole, .026, (0, 0, h + .01), n=12)
    if shut:
        z = np.linspace(h - r * 1.02 - .1, top, d.n(25, 13, 4))
        t = np.linspace(0, 2 * math.pi, d.n(97, 49, 9))
        f = (z - z[0]) / (z[-1] - z[0])
        rad = np.interp(f, [0, .15, .45, .5, .62, 1], [.105, .10, .07, .052, .075, .022])
        P = np.stack([np.stack([rr * (1 + .24 * np.cos(n * t)) * np.cos(t), rr * (1 + .24 * np.cos(n * t)) * np.sin(t), np.full(len(t), q)], 1) for rr, q in zip(rad, z)], 1)
        d.grid(look, P, angle=70)
        d.tube(look, [(.056 * math.cos(q), .056 * math.sin(q), z[0] + .5 * (z[-1] - z[0])) for q in np.linspace(0, 2 * math.pi, 16, endpoint=False)], .007, closed=True)
        return
    rise = r * .30
    ks = d.n(17, 9, 2)
    s = np.linspace(.03, 1, ks)
    m = d.n(13, 7, 2)
    for i in range(n):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        A, B = np.array([math.cos(t0), math.sin(t0)]), np.array([math.cos(t1), math.sin(t1)])
        P = []
        for q in np.linspace(0, 1, m):
            e = A * (1 - q) + B * q
            hang = 4 * q * (1 - q)
            P.append(np.stack([s * r * e[0], s * r * e[1], top - rise * s ** 1.12 + .035 * hang * -np.sin(math.pi * s * .5)], 1))
        striped = a["cloth"] == "striped" and i % 2
        lk = "cloth#efece2" if striped else look
        d.grid(lk, np.array(P), angle=70)
        edge = np.array(P)[:, -1]                                    # the flounce
        d.grid(lk, np.stack([edge, edge * (1.005, 1.005, 1) - (0, 0, .13 if a["kind"] != "arm" else .02)], 1), angle=70)
        if not d.far:
            q = np.array([A[0] * r, A[1] * r, top - rise - .006])
            d.stick("alu" if a.form or a["kind"] == "arm" else "wood#a9834f", (0, 0, top - .012), q, .0075, n=5)
            hub = (0, 0, top - rise - .16)
            d.stick("alu" if a.form or a["kind"] == "arm" else "wood#a9834f", hub, np.array([0, 0, top - .012]) * .5 + q * .5, .006, n=5)


def _awning(d: Draw, a):
    """An awning on a wall: its box, two folding arms, striped cloth. The wall is at y = back; z = 0 is the ground."""
    w, out, z = a.w, a.d, 2.65
    y1 = out / 2
    y0 = -out / 2
    fall = out * math.tan(math.radians(14))
    d.box("paint#e4e2da", (w, .14, .12), (0, y1 - .07, z + .02), r=.03)
    n = max(4, round(w / .24))
    ks = d.n(17, 9, 2)
    f = np.linspace(0, 1, ks)
    yy, zz = y1 - .08 + (y0 + .04 - y1 + .08) * f, z + .05 - fall * f - .035 * np.sin(math.pi * f)
    for i in range(n if a["cloth"] == "striped" else 1):
        x0, x1 = (-w / 2 + .03 + (w - .06) * i / n, -w / 2 + .03 + (w - .06) * (i + 1) / n) if a["cloth"] == "striped" else (-w / 2 + .03, w / 2 - .03)
        lk = "cloth#efece2" if i % 2 else "cloth"
        d.grid(lk, np.stack([np.stack([np.full(ks, x), yy, zz], 1) for x in np.linspace(x1, x0, 3)]), angle=70)
        xs = np.linspace(x1, x0, d.n(9, 5, 2))
        low = zz[-1] - .20 - .025 * np.cos((xs + w / 2) * 2 * math.pi / .24)
        d.grid(lk, np.stack([np.stack([xs, np.full(len(xs), y0 + .03), np.full(len(xs), zz[-1])], 1), np.stack([xs, np.full(len(xs), y0 + .028), low], 1)], 1), angle=70)
    d.box("paint#e4e2da", (w - .02, .05, .045), (0, y0 + .05, zz[-1] - .005), r=.012)
    for s in (-1, 1):
        x = s * (w / 2 - .25)
        e = (s * (w / 2 - .25) - s * min(out * .55, w / 2 - .4), (y0 + y1) / 2, (z + zz[-1]) / 2 - .10)
        d.stick("paint#e4e2da", (x, y1 - .06, z - .06), e, .022)
        d.stick("paint#e4e2da", e, (x, y0 + .06, zz[-1] - .03), .020)
        d.ball("paint#e4e2da", .032, e, n=12)
    if not d.far:
        d.stick("steel", (w / 2 - .06, y1 - .10, z - .05), (w / 2 - .05, y1 - .13, 1.25), .006)


def _barbecue(d: Draw, a):
    s = a["kind"]
    if s == "kettle":
        r, z = .285, .62
        n = d.n(72, 32, 9)
        t = np.linspace(-math.pi / 2, -.06, 9)
        bowl = [(r * math.cos(q), z + r * .92 * math.sin(q) + .02) for q in t]
        open_ = a["lid"] == "open"
        d.turned("paint", [(max(x, 0), y) for x, y in bowl] + [(r, z + .02), (r - .008, z + .02)] + [(max(x - .008, 0), y + .008) for x, y in bowl[::-1]], n=n)
        lid = [(r + .004, 0), *((r * 1.01 * math.cos(q), .045 + r * .72 * math.sin(q)) for q in np.linspace(0, math.pi / 2, 9))]
        lid = [(max(x, 0), y) for x, y in lid]
        if open_:
            d.turned("steel", [(0, 0), (r - .02, 0), (r - .02, .004), (0, .004)], (0, 0, z)) if d.far else None
            for i in range(-9, 10):                                  # the grid, coals below it
                x = i * .028
                L = math.sqrt(max((r - .015) ** 2 - x * x, 0))
                d.stick("steel", (x, -L, z), (x, L, z), .0024, n=5)
            d.heap("ash#3a3633", .40, .40, .09, (0, 0, z - .17), rough=.4, steep=.6)
            with d.at((-.02, r + .035, z + .10), rx=-78):
                d.turned("paint", lid + [(0, .75 * r + .03), *((max(r * .985 * math.cos(q), 0), .04 + r * .70 * math.sin(q)) for q in np.linspace(math.pi / 2, 0, 9)), (r - .004, 0)], n=n)
                d.tube("wood#6b4a2e", [(-.06, 0, r * .74 + .02), (-.05, 0, r * .74 + .075), (.05, 0, r * .74 + .075), (.06, 0, r * .74 + .02)], .010)
        else:
            d.turned("paint", lid, (0, 0, z + .02), n=n)
            d.tube("wood#6b4a2e", [(-.06, 0, z + r * .74 + .05), (-.05, 0, z + r * .74 + .10), (.05, 0, z + r * .74 + .10), (.06, 0, z + r * .74 + .05)], .010)
            d.turned("steel", [(0, 0), (.035, 0), (.035, .004), (0, .004)], (.12, -.08, z + r * .74 + .012), rx=16, ry=22)
        for i in range(3):
            q = 2.094 * i + math.pi / 2
            c, k = math.cos(q), math.sin(q)
            d.stick("alu", (c * .15, k * .15, z - .20), (c * .30, k * .30, 0 if i == 0 else .075), .011)
            if i:
                d.wheel(.075, (c * .305, k * .305, .075), "x", .03)
        d.stick("steel", (.305 * math.cos(math.pi / 2 + 2.094), .305 * math.sin(math.pi / 2 + 2.094), .075), (.305 * math.cos(math.pi / 2 + 4.189), .305 * math.sin(math.pi / 2 + 4.189), .075), .007)
        d.turned("alu", [(0, .22), (.10, .22), (.17, .235), (.17, .24), (.10, .228), (0, .228)], n=n)
        d.tube("wood#6b4a2e", [(-r - .005, -.05, z - .01), (-r - .06, -.05, z - .01), (-r - .06, .05, z - .01), (-r - .005, .05, z - .01)], .009)
    elif s == "gas":
        w, dep = .62, .46
        for x in (-w / 2, w / 2):
            for y in (-dep / 2, dep / 2):
                d.stand("paint#26282b", (.04, .04, .78), (x, y, .07 if x > 0 else 0))
        d.box("paint#26282b", (w, dep, .02), (0, 0, .16))
        d.box("paint", (w + .02, .02, .52), (0, -dep / 2 - .012, .46), r=.004)
        for x in (-w * .24, w * .24):
            d.stick("steel", (x + (.13 if x < 0 else -.13), -dep / 2 - .045, .58), (x + (.13 if x < 0 else -.13), -dep / 2 - .045, .36), .007)
        d.box("steel", (.004, .004, .50), (0, -dep / 2 - .024, .46))
        d.box("paint#26282b", (w + .06, dep + .06, .14), (0, 0, .86), r=.02)
        d.box("steel", (w + .04, .03, .10), (0, -dep / 2 - .045, .86), r=.006)
        for i in range(3):
            d.turned("plastic#1b1c1e", [(0, 0), (.024, 0), (.020, .028), (0, .028)], (-.18 + .18 * i, -dep / 2 - .06, .86), rx=90)
        op = a["lid"] == "open"
        t = np.linspace(0, math.pi, d.n(25, 13, 5))
        with d.at((0, dep / 2, .935), rx=-88 if op else 0):
            P = np.stack([np.stack([np.full(len(t), x), -dep / 2 + (dep / 2 + .02) * np.cos(t), .21 * np.sin(t) ** .8], 1) for x in (-w / 2 - .02, w / 2 + .02)])
            d.grid("paint", P, .006, angle=50)
            for x in (-w / 2 - .02, w / 2 + .02):
                d.plate("paint", [(p[1], p[2]) for p in P[0]], .006, (x, 0, 0), "side")
            d.stick("steel", (-w * .32, -dep - .05, .07), (w * .32, -dep - .05, .07), .010)
        if op:
            for i in range(17 if not d.far else 0):
                d.stick("steel", (-w / 2 + .04 + i * (w - .08) / 16, -dep / 2 + .03, .935), (-w / 2 + .04 + i * (w - .08) / 16, dep / 2 - .03, .935), .004, n=5)
        for k in (-1, 1):
            d.box("steel" if a.form else "wood#8c6a42", (.34, dep, .025), (k * (w / 2 + .20), 0, .90), r=.004)
        for y in (-dep / 2, dep / 2):
            d.wheel(.075, (w / 2 + .015, y, .075), "x", .035)
    else:                                                            # built of brick
        w, dep, h = a.w, a.d, 1.0
        for x in (-w / 2 + .055, w / 2 - .055):
            d.stand("brick", (.11, dep, h), (x, 0, 0))
        d.stand("brick", (w - .22, .11, h + .25), (0, dep / 2 - .055, 0))
        d.stand("slab#9d9a92", (w - .20, dep - .10, .05), (0, -.05, .55))
        d.heap("ash#38332f", w * .55, dep * .5, .07, (0, 0, .60), rough=.5, steep=.7)
        for i in range(int((w - .26) / .03) if not d.far else 0):
            x = -w / 2 + .13 + i * .03
            d.stick("steel", (x, -dep / 2 + .02, .82), (x, dep / 2 - .13, .82), .0035, n=5)
        d.stick("steel", (-w / 2 + .1, -dep / 2 + .02, .82), (w / 2 - .1, -dep / 2 + .02, .82), .006)
        from .buildings import split_logs
        split_logs(d, w - .28, .40, .30, (0, .02, .025), a.rnd, .05)


def _fire_bowl(d: Draw, a):
    r = a.w / 2
    n = d.n(72, 36, 10)
    look = "rusty" if a["metal"] == "rust" else "paint#26272a"
    z = .14
    arc = np.linspace(-math.pi / 2, -.30, 9)
    R = r / math.cos(.30)
    o = [(max(R * math.cos(t), 0), z + .30 + R * .62 * math.sin(t) + .10 - .02) for t in arc]
    o = [(x, y - (o[0][1] - z)) for x, y in o]
    d.turned(look, o + [(o[-1][0] + .012, o[-1][1] + .004), (o[-1][0], o[-1][1] + .010)] + [(max(x - .004, 0), y + .010) for x, y in o[::-1]], n=n)
    for i in range(3):
        t = 2.094 * i
        c, s = math.cos(t), math.sin(t)
        d.tube(look, [(c * r * .5, s * r * .5, z + .06), (c * r * .72, s * r * .72, z - .02), (c * r * .70, s * r * .70, 0)], .014, spline=3)
    d.heap("ash#8a857d", r * 1.35, r * 1.35, .06, (0, 0, z + .03), rough=.6, steep=.5)
    q = a.rnd
    for i in range(5 if not d.far else 0):
        t = q.uniform(0, 6.3)
        L = r * q.uniform(.5, .72)
        d.stick("log#1d1815" if i % 2 else "log#5b4634", (-L * math.cos(t), -L * math.sin(t), z + .08 + i * .022), (L * math.cos(t), L * math.sin(t), z + .12 + i * .03), .036, .030, n=d.n(12, 8))


def _hammock(d: Draw, a):
    L, w, h = a.w, a.d, a.h
    look = "wood#a1784f" if a["frame"] == "wood" else "paint#2a2d30"
    r = .040 if a["frame"] == "wood" else .028
    x1 = L / 2 - .05
    t = np.linspace(-1, 1, d.n(41, 21, 5))
    if a["frame"] == "wood":
        d.tube(look, np.stack([t * x1, 0 * t, .09 + (h - .16) * np.abs(t) ** 2.4], 1), r, flat=1.3)
        d.stand(look, (.10, w, .075), (-L * .22, 0, 0)), d.stand(look, (.10, w, .075), (L * .22, 0, 0))
    else:
        d.tube(look, [(-x1, 0, h - .05), (-x1 * .72, 0, .07), (x1 * .72, 0, .07), (x1, 0, h - .05)], r, spline=0)
        for x in (-x1 * .72, x1 * .72):
            d.stick(look, (x, -w / 2, .03), (x, w / 2, .03), r)
    hang, end = h - .12, x1 - .06
    s = np.linspace(-1, 1, d.n(41, 21, 5))
    v = np.linspace(-1, 1, d.n(25, 13, 4))
    X = s * end * .74
    Z = hang - .13 - (hang - .42) * (1 - s ** 2) ** .9
    half = w * .42 * (1 - .62 * np.abs(s) ** 3)
    n = 5 if a["cloth"] == "striped" else 1
    for i in range(n):
        vv = np.linspace(v[0] + 2 * i / n, v[0] + 2 * (i + 1) / n, max(3, len(v) // n))
        P = np.stack([np.stack([X, half * q, Z + .17 * abs(q) ** 2.2 * (1 - .5 * s ** 2) + .012 * np.sin(6 * q + 3 * s)], 1) for q in vv], 1)
        d.grid("cloth" if i % 2 == 0 else "cloth#ece6d6", P, angle=70)
    for k in (-1, 1):
        for q in np.linspace(-1, 1, d.n(15, 9, 2)):
            i = -1 if k > 0 else 0
            d.stick("cloth#d9cfb6", (k * end, 0, hang + .03), (X[i], half[i] * q, Z[i] + .17 * abs(q) ** 2.2 * .5), .0025, n=4)
    if not d.far:
        d.soft("cloth#e6e0d0", (.24, .42, .10), (X[2] + .14, 0, Z[4] + .10), r=.045, puff=.03, ry=28)


def _deck_chair(d: Draw, a):
    w, dep = a.w, a.d
    if a["style"] == "canvas":                                       # two frames and a hanging cloth
        for s in (-1, 1):
            x = s * (w / 2 - .02)
            d.stick_square("wood#b8905a", (x, -dep / 2 + .06, .02), (x, dep / 2 - .14, .92), (.024, .045))
            d.stick_square("wood#b8905a", (x - s * .035, dep / 2 - .02, .02), (x - s * .035, -dep / 2 + .02, .40), (.024, .045))
            d.stick_square("wood#b8905a", (x + s * .02, dep / 2 - .34, .73), (x + s * .02, dep / 2 - .05, .10), (.018, .030))
        for y, z in ((-dep / 2 + .02, .40), (dep / 2 - .14, .92), (dep / 2 - .02, .05), (-dep / 2 + .08, .05)):
            d.stick("wood#b8905a", (-w / 2 + .02, y, z), (w / 2 - .02, y, z), .013)
        t = np.linspace(0, 1, d.n(33, 17, 4))
        y = -dep / 2 + .02 + (dep - .16) * t
        z = .41 + .51 * t - .27 * np.sin(math.pi * t ** .8)
        n = 7 if a["cloth"] == "striped" else 1
        cw = w - .12
        for i in range(n):
            xs = (cw / 2 - cw * i / n, cw / 2 - cw * (i + 1) / n)
            d.grid("cloth" if i % 2 == 0 else "cloth#efece2", np.stack([np.stack([np.full(len(t), x), y, z], 1) for x in xs]), angle=70)
        return
    look = "wood" if a["style"] == "wood" else "paint#e4e2dc"          # a sun lounger
    z = .30
    back = dep * .36
    for s in (-1, 1):
        d.box(look, (.035, dep, .06), (s * (w / 2 - .02), 0, z - .03), r=.006)
        for y in (-dep / 2 + .18, dep / 2 - .30):
            d.stand(look, (.05, .05, z - .05), (s * (w / 2 - .03), y, 0))
    n = round((dep - back) / .075)
    for i in range(n) if not d.far else ():
        d.box(look, (w - .07, .058, .018), (0, -dep / 2 + (i + .5) * (dep - back) / n, z - .010))
    if d.far:
        d.box(look, (w - .07, dep - back, .02), (0, -back / 2, z - .01))
    with d.at((0, dep / 2 - back, z), rx=38):
        for i in range(8) if not d.far else ():
            d.box(look, (w - .11, .062, .018), (0, .05 + i * (back) / 8.5, 0))
        for s in (-1, 1):
            d.box(look, (.03, back + .06, .03), (s * (w / 2 - .075), back / 2 + .03, -.022))
        d.soft("cloth", (w - .13, back + .02, .06), (0, back / 2 + .02, .040), r=.026, puff=.012)
        d.soft("cloth#efece2", (w - .26, .22, .07), (0, back - .08, .095), r=.032, puff=.02)
    d.soft("cloth", (w - .13, dep - back - .04, .06), (0, -back / 2, z + .030), r=.026, puff=.012)


def _hot_tub(d: Draw, a):
    w, h = a.w, a.h
    r = w / 2
    n = d.n(96, 48, 12)
    if a["kind"] == "wood":                                          # staves and hoops, a stove's chimney
        k = 34 if not d.far else 10
        for i in range(k):
            t = 2 * math.pi * i / k
            with d.at((r * .975 * math.cos(t), r * .975 * math.sin(t), 0), rz=math.degrees(t)):
                d.stand("wood", (.045, 2 * math.pi * r / k * .985, h), (0, 0, 0), along=2, r=.006)
        for z in (.14, h * .5, h - .16):
            d.tube("steel", [((r + .012) * math.cos(t), (r + .012) * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)], .011, closed=True, n=6)
        d.turned("water", [(0, h - .16), (r - .06, h - .16)], n=n)
        d.turned("wood#b58d5a", [(0, .10), (r - .05, .10), (r - .05, .08), (0, .08)], n=n)
        for i in range(8 if not d.far else 0):
            t = 2 * math.pi * i / 8
            with d.at((r * .94 * math.cos(t), r * .94 * math.sin(t), h + .012), rz=math.degrees(t)):
                d.box("wood", (.17, 2 * math.pi * r * .94 / 8 * .97, .028), taper=lambda P: P * np.stack([np.ones(len(P)), 1 + .10 * np.sign(P[:, 0]), np.ones(len(P))], 1), along=1)
        d.stand("steel", (.34, .30, h * .72), (0, r + .20, 0), r=.01)
        d.stick("steel", (0, r + .22, h * .72), (0, r + .22, h + 1.15), .055)
        d.turned("steel", [(0, .10), (.10, .03), (.10, .02), (0, .08)], (0, r + .22, h + 1.13))
        for i in range(2):
            d.box("wood", (.55, .24, .03), (0, -r - .16 - .24 * (1 - i), .24 + .24 * i))
        for x in (-.26, .26):
            d.box("wood", (.03, .50, .16), (x, -r - .28, .16 + .06), rx=0)
            d.stand("wood", (.05, .05, .46), (x, -r - .08, 0)), d.stand("wood", (.05, .05, .24), (x, -r - .46, 0))
        return
    # a moulded tub in a square case, or blown up
    if a["kind"] == "inflated":
        t = np.linspace(-math.pi / 2, 1.5 * math.pi, 17)
        R = .17
        prof = [(r - R + R * np.sign(math.cos(q)) * abs(math.cos(q)) ** .5, h / 2 + h / 2 * np.sign(math.sin(q)) * abs(math.sin(q)) ** .5) for q in t[:-1]]
        d.turned("canvas", prof, n=n, angle=70, closed=True)
        for i in range(24 if not d.far else 0):
            q = 2 * math.pi * i / 24
            d.stick("canvas#e9e6de", ((r + .001) * math.cos(q), (r + .001) * math.sin(q), .10), ((r + .001) * math.cos(q), (r + .001) * math.sin(q), h - .12), .009, n=6)
        d.turned("water", [(0, h - .12), (r - 2 * R + .02, h - .12)], n=n)
        d.turned("plastic#4f8fae", [(0, .02), (r - R, .02), (r - R, 0), (0, 0)], n=n)
        d.soft("plastic#d9d7d0", (.34, .34, .48), (r + .24, .25, .24), r=.05)
        for z in (.12, .22):
            d.stick("plastic#8f9294", (r - .02, .25, z), (r + .10, .25, z), .030)
        return
    d.box("wood", (w - .04, w - .04, h - .12), (0, 0, (h - .12) / 2 + .02)) if d.far else [d.boards("wood", w - .05, h - .14, at, board=.12, thick=.02, up=False, rz=rz) for at, rz in
                                                                                       (((0, -w / 2 + .03, .02), 0), ((0, w / 2 - .03, .02), 180), ((-w / 2 + .03, 0, .02), -90), ((w / 2 - .03, 0, .02), 90))]
    for x in (-1, 1):
        for y in (-1, 1):
            d.stand("plastic#2e3134", (.07, .07, h - .13), (x * (w / 2 - .035), y * (w / 2 - .035), .01), r=.014)
    k = d.n(80, 40, 8)
    q = np.linspace(0, 2 * math.pi, k + 1)

    def sq(t, s, e=5.0):
        return s * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / e), s * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / e)
    rings = [(w / 2, h - .13, 14), (w / 2, h - .05, 14), (w / 2 - .02, h - .01, 14), (w / 2 - .06, h, 10), (w / 2 - .16, h, 6), (w / 2 - .20, h - .03, 5), (w / 2 - .25, h - .30, 4), (w / 2 - .50, h - .40, 4), (w / 2 - .58, .12, 4), (0.0, .10, 4)]
    P = np.stack([np.stack([*sq(q, s, e), np.full(k + 1, z)], 1) for s, z, e in rings], 1)
    d.grid("plastic#e3e1da", P, angle=50)
    x, y = sq(q, w / 2 - .20, 5)
    d.put("water", np.concatenate([[[0, 0, h - .11]], np.stack([x, y, np.full(k + 1, h - .11)], 1)]), np.tile([0, 0, 1.0], (k + 2, 1)), [(0, i, i + 1) for i in range(1, k + 1)])
    if not d.far:
        for i in range(10):
            t = 2 * math.pi * (i + .5) / 10
            x, y = sq(t, w / 2 - .235, 4.5)
            d.turned("chrome", [(0, .006), (.022, .004), (.026, 0), (0, 0)], (x, y, h - .22), rz=math.degrees(t), ry=-78, n=14)


def _pool(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    n = d.n(120, 60, 14)
    if a["kind"] == "frame":                                         # above the ground, a liner in a frame
        round_ = abs(w - dep) < .3
        if round_:
            r = w / 2 - .04
            d.turned("canvas", [(r * .97, 0), (r * 1.01, h * .45), (r, h - .03), (r - .015, h - .03), (r * .99, h * .45), (r * .95, .012), (0, .012), (0, 0)], n=n, angle=60)
            d.turned("water", [(0, h - .20), (r - .012, h - .20)], n=n)
            m = max(8, round(w * 3.6))
            pts = [(r * math.cos(2 * math.pi * i / m), r * math.sin(2 * math.pi * i / m)) for i in range(m)]
            for p, q in zip(pts, pts[1:] + pts[:1]):
                d.stick("plastic#e8e7e2", (*p, h - .02), (*q, h - .02), .027)
                o = np.array(p) * (r + .035) / r
                d.stick("plastic#e8e7e2", (*(o * 1.005), 0), (*o, h - .01), .020)
                d.box("plastic#c9c8c2", (.09, .09, .07), (*p, h - .02), rz=math.degrees(math.atan2(p[1], p[0])), r=.015)
        else:
            for x, y, L, rz in ((0, -dep / 2 + .05, w - .1, 0), (0, dep / 2 - .05, w - .1, 180), (-w / 2 + .05, 0, dep - .1, -90), (w / 2 - .05, 0, dep - .1, 90)):
                d.wall("canvas", L, h - .02, .02, (x, y, 0), rz=rz)
                with d.at((x, y, 0), rz=rz):
                    d.stick("plastic#e8e7e2", (-L / 2, 0, h - .02), (L / 2, 0, h - .02), .028)
                    for q in np.linspace(-L / 2, L / 2, max(2, round(L / 1.0) + 1)):
                        d.stick("plastic#e8e7e2", (q, -.02, h - .03), (q, -.05 - .10 * (abs(q) < L / 2 - .1), 0), .020)
            d.box("canvas", (w - .1, dep - .1, .01), (0, 0, .008))
            d.net("water", (-w / 2 + .06, -dep / 2 + .06, h - .20), (w - .12, 0, 0), (0, dep - .12, 0))
        if a["ladder"] == "yes":
            with d.at((w * .18, -dep / 2 + (.10 if round_ else .02), 0)):
                for x in (-.22, .22):
                    d.tube("plastic#e8e7e2", [(x, -.42, 0), (x, -.10, h + .06), (x, -.05, h + .40), (x, .10, h + .40), (x, .16, h + .06), (x, .34, .05)], .018)
                for i in range(1, 4):
                    f = i / 4
                    d.box("plastic#e8e7e2", (.44, .08, .025), (0, -.42 + .32 * f, (h + .06) * f))
        d.soft("plastic#6b7074", (.30, .30, .36), (w / 2 - .5 + .75, dep / 2 - .2, .18), r=.04) if a["ladder"] == "yes" else None
        return
    # in the ground: a rim of stone, tiles, steps; the ground must be left open there (``info.deep``)
    dp, e = 1.45, .30
    iw, idp = w - 2 * e, dep - 2 * e
    for y in (-dep / 2 + e / 2, dep / 2 - e / 2):
        d.stand("slab#c9c3b4", (w, e, .045), (0, y, 0), r=.010)
    for x in (-w / 2 + e / 2, w / 2 - e / 2):
        d.stand("slab#c9c3b4", (e, idp, .045), (x, 0, 0), r=.010)
    c = "tiles#6fb3c4" if a.form == 0 else "tiles#d5dcd6"
    ix, iy = iw / 2, idp / 2
    for at, u, v in (((-ix, -iy, -dp), (0, 0, dp + .01), (iw, 0, 0)), ((-ix, iy, -dp), (iw, 0, 0), (0, 0, dp + .01)),
                     ((-ix, -iy, -dp), (0, idp, 0), (0, 0, dp + .01)), ((ix, -iy, -dp), (0, 0, dp + .01), (0, idp, 0)), ((-ix, -iy, -dp), (iw, 0, 0), (0, idp, 0))):
        d.net(c, at, u, v)
    for i in range(4):
        d.box(c, (.90, .26, .27), (-ix + .47, iy - .26 * (i + .5), -.24 - .27 * (3 - i) - .135))
    d.net("water", (-ix, -iy, -.12), (iw, 0, 0), (0, idp, 0))
    if not d.far:
        for y in (-.24, .24):                                        # the ladder
            d.tube("chrome", [(ix + .18, y, .04), (ix + .16, y, .62), (ix + .06, y, .78), (ix - .06, y, .66), (ix - .07, y, -.95)], .021, spline=4)
        for z in (-.30, -.58, -.86):
            d.box("chrome", (.07, .46, .022), (ix - .07, 0, z), r=.006)
        d.box("plastic#efeee9", (.30, .012, .17), (0, iy - .008, -.13), r=.01)


THINGS = (
    Thing("table", "Garden table", _table, (1.6, .9, .74), least=(.6, .5, .35), most=(3.0, 1.2, .78), choices={"style": ("wood", "steel", "round", "glass", "picnic"), "laid": ("no", "yes")}, forms=3,
          fits=lambda a: {**a, "size": (min(a["size"][0], .9), min(a["size"][0], .9), .72)} if a["style"] == "round" else {**a, "size": (max(a["size"][0], 1.4), 1.55, .74)} if a["style"] == "picnic" else a,
          colours=lambda a: METAL if a["style"] in ("round", "glass") else WOODS, outline=lambda a: disc(a.w / 2) if a["style"] == "round" else oblong(a.w, a.d),
          tall=lambda a: a.h + (.21 if a["laid"] == "yes" else 0)),
    Thing("chair", "Garden chair", _chair, (.56, .58, .9), choices={"style": ("stack", "folding", "arm", "wire", "metal")}, forms=2,
          colours=lambda a: {"stack": ("white", "dark_green", "taupe", "light_grey", "anthracite")}.get(a["style"], WOODS if a["style"] in ("folding", "arm") else METAL),
          fits=lambda a: {**a, "size": (.48 if a["style"] in ("folding", "wire") else .56, .58, .9)}, tall=lambda a: {"stack": .89, "folding": .9, "arm": .93, "wire": .89, "metal": .93}[a["style"]]),
    Thing("bench", "Garden bench", _bench, (1.5, .62, .87), least=(1.1, .5), most=(2.2, .7), choices={"style": ("slats", "park", "stone", "sleeper")}, colours=WOODS, at_wall="may",
          tall=lambda a: {"slats": .88, "park": .87, "stone": .455, "sleeper": .44}[a["style"]], free=lambda a: [oblong(a.w, .6, 0, -a.d / 2 - .3)]),
    Thing("lounge_set", "Lounge set", _lounge, (2.6, 2.0, .86), least=(1.8, 1.6), most=(4.0, 3.2), choices={"style": ("metal", "pallet")}, forms=4, group="large", on="hard", at_wall="may",
          colours=lambda a: METAL if a["style"] == "metal" else ("silver_wood", "pine", "brown")),
    Thing("parasol", "Parasol", _parasol, (2.7, 2.7, 2.5), least=(1.8, 1.8), most=(3.6, 3.6), choices={"state": ("open", "shut"), "kind": ("pole", "arm"), "cloth": ("plain", "striped")}, forms=2,
          fits=lambda a: {**a, "size": (a["size"][0], a["size"][0], a["size"][2])}, colours=("beige", "green", "red", "anthracite", "navy", "terracotta"),
          outline=lambda a: disc(.25) if a["kind"] == "pole" else oblong(.95, .95, a.w / 2 + .30), tall=lambda a: a.h + .05),
    Thing("awning", "Awning", _awning, (3.5, 2.2, 2.75), least=(2.0, 1.5), most=(6.0, 3.2), step=.2, choices={"cloth": ("striped", "plain")}, colours=("dark_green", "navy", "red", "orange", "taupe"),
          at_wall="hang", outline=lambda a: oblong(a.w, a.d)),
    Thing("barbecue", "Barbecue", _barbecue, (1.3, .75, 1.1), choices={"kind": ("kettle", "gas", "brick"), "lid": ("shut", "open")}, forms=2, on="hard",
          fits=lambda a: {**a, "size": {"kettle": (.76, .72, .95), "gas": (1.36, .60, 1.17), "brick": (1.3, .75, 1.26)}[a["kind"]]},
          colours=lambda a: ("brick", "#a5704c") if a["kind"] == "brick" else ("black", "dark_red", "anthracite", "dark_green"), at_wall=lambda a: "back" if a["kind"] == "brick" else "may",
          outline=lambda a: disc(.38) if a["kind"] == "kettle" and a["lid"] == "shut" else oblong(.76, .92, 0, .10) if a["kind"] == "kettle" else oblong(a.w, 1.02, 0, .20) if a["kind"] == "gas" and a["lid"] == "open" else oblong(a.w, a.d), tall=lambda a: {"kettle": .94 if a["lid"] == "shut" else 1.02, "gas": 1.15 if a["lid"] == "shut" else 1.46, "brick": 1.25}[a["kind"]],
          free=lambda a: [oblong(1.0, .9, 0, -a.d / 2 - .45)]),
    Thing("fire_bowl", "Fire bowl", _fire_bowl, (.8, .8, .4), least=(.5, .5), most=(1.2, 1.2), choices={"metal": ("rust", "black")}, forms=3, colours=("black",), outline=lambda a: disc(a.w / 2 + .01),
          fits=lambda a: {**a, "size": (a["size"][0], a["size"][0], a["size"][2])}, free=lambda a: [disc(a.w / 2 + .9)], tall=lambda a: round(.24 + a.w * .25, 2)),
    Thing("hammock", "Hammock", _hammock, (3.2, 1.2, 1.25), least=(2.6, 1.0), most=(4.0, 1.4), choices={"frame": ("wood", "steel"), "cloth": ("striped", "plain")},
          colours=("red", "blue", "teal", "orange", "sage"), on="grass"),
    Thing("deck_chair", "Deck chair", _deck_chair, (.60, 1.2, .95), choices={"style": ("canvas", "wood", "plastic"), "cloth": ("striped", "plain")},
          colours=("blue", "red", "green", "yellow", "teal", "orange"), fits=lambda a: {**a, "size": (.60, 1.2, .95) if a["style"] == "canvas" else (.66, 1.95, .80)},
          tall=lambda a: .94 if a["style"] == "canvas" else .82),
    Thing("hot_tub", "Hot tub", _hot_tub, (2.0, 2.0, .9), least=(1.6, 1.6), most=(2.4, 2.4), choices={"kind": ("wood", "case", "inflated")}, on="hard", at_wall="may", group="large",
          fits=lambda a: {**a, "size": (a["size"][0], a["size"][0], {"wood": .95, "case": .88, "inflated": .66}[a["kind"]])},
          colours=lambda a: ("taupe", "navy", "anthracite") if a["kind"] == "inflated" else ("larch", "teak", "silver_wood", "brown"),
          outline=lambda a: oblong(a.w + .05, a.w + 1.0, 0, -.06) if a["kind"] == "wood" else oblong(a.w, a.w) if a["kind"] == "case" else oblong(a.w + .42, a.w, .21, 0),
          tall=lambda a: a.h + (1.28 if a["kind"] == "wood" else .01)),
    Thing("pool", "Swimming pool", _pool, (3.6, 3.6, .9), least=(2.4, 1.8), most=(10.0, 5.0), step=.2, choices={"kind": ("frame", "ground"), "ladder": ("yes", "no")}, forms=2, on="grass", group="large",
          colours=("light_blue", "blue", "taupe"), deep=lambda a: 1.45 if a["kind"] == "ground" else 0.0,
          fits=lambda a: {**a, "size": (max(a["size"][0], 4.0), max(min(a["size"][1], a["size"][0]), 2.8), .9)} if a["kind"] == "ground" else a,
          outline=lambda a: oblong(a.w, a.d) if a["kind"] == "ground" or a["ladder"] == "no" else oblong(a.w + .85, a.d + .55, .35, -.20), tall=lambda a: .80 if a["kind"] == "ground" else a.h + (.42 if a["ladder"] == "yes" else .02)),
)
