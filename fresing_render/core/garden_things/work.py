"""What a garden is kept with and dressed up with (task 1015c): washing lines, pots, raised beds, compost, water butt, hose, wheelbarrow, mower, tools,
ladder, lamps, bird house, gnomes, ornaments, dog house."""
from __future__ import annotations

import math

import numpy as np

from .base import Draw, Thing, disc, oblong
from .buildings import leafy, slope

WASH = ("#e9e7e1", "#2c3f63", "#a8342c", "#7f8c8f", "#d9b74a", "#3c6a5c", "#e3d3c4", "#1f2226", "#8fb0c9", "#c77d94")
WOODS = ("larch", "impregnated", "silver_wood", "pine", "brown")


def _hung(d: Draw, what, x, y, z, colour, rz=0.0):
    """A piece of washing on a line at (x, y, z), pegs and all; its width along x."""
    q = d.rnd
    lk = "cloth" + colour
    ph, sw = q.uniform(0, 6), q.uniform(-.05, .05)

    def sheet(rows, m, off=0.0):
        """rows = [(z down, left, right)]"""
        P = []
        for u in np.linspace(0, 1, d.n(m * 2, m, 2)):
            P.append([(a + (b - a) * u, off + sw * v ** 2 + .018 * v ** .5 * math.sin(9 * (a + (b - a) * u) + ph + 2 * v), -v) for v, a, b in rows])
        d.grid(lk, np.array(P), angle=75)

    def even(h, w):
        return [(h * v, -w / 2, w / 2) for v in np.linspace(0, 1, d.n(13, 7, 2))]
    with d.at((x, y, z), rz=rz):
        if what == "sheet":
            sheet(even(1.15, 1.35), 13)
            wide = 1.25
        elif what == "towel":
            sheet(even(.85, .52), 5)
            wide = .46
        elif what == "small":
            sheet(even(.42, .34), 4)
            wide = .28
        elif what == "trousers":
            sheet([(0, -.20, .20), (.10, -.21, .21), (.24, -.23, .23)], 5)
            for s in (-1, 1):
                sheet([(v, *sorted((s * .012, s * (.23 - .03 * v)))) for v in np.linspace(.24, .98, d.n(9, 5, 2))], 3)
            wide = .34
        elif what == "socks":
            for k in (-.09, .09):
                sheet([(v, k - .04, k + .04 + (.05 if v > .27 else 0)) for v in (0, .1, .2, .28, .33)], 2)
            wide = .18
        else:                                                        # a shirt, hung by its hem
            sheet([(v, -w, w) for v, w in ((0, .24), (.15, .235), (.30, .235), (.45, .245), (.52, .25), (.60, .20), (.64, .10))], 7)
            for s in (-1, 1):
                L = .26 if q.random() < .6 else .55
                sheet([(.47 + t * L, *sorted((s * (.17 + .05 * t), s * (.245 + .115 * t ** .7)))) for t in (0, .15, .5, 1)], 3)
            wide = .40
        if not d.far:
            for s in (-1, 1):
                d.box("wood#cda874" if q.random() < .6 else "plastic#4b84b5", (.012, .014, .07), (s * wide / 2, 0, -.005))


def _washing(d: Draw, a):
    q, dry = a.rnd, a["washing"] == "yes"
    kinds = ("shirt", "towel", "trousers", "small", "shirt", "socks", "towel")
    if a["kind"] == "rotary":
        r, h = a.w / 2, a.h
        d.stick("alu", (0, 0, 0), (0, 0, h), .024)
        d.turned("plastic#3a6b43", [(0, 0), (.06, 0), (.05, .03), (.03, .05), (0, .05)], n=d.n(24, 14, 5))
        rise = .22
        for i in range(4):
            c, s = math.cos(math.pi / 2 * i + .785), math.sin(math.pi / 2 * i + .785)
            d.stick("alu", (0, 0, h - .40), (c * r, s * r, h - .40 + rise + .12), .011)
            d.stick("alu", (0, 0, h - .75), (c * r * .42, s * r * .42, h - .40 + (rise + .12) * .42), .008)
        d.turned("plastic#26282b", [(0, -.03), (.045, -.03), (.045, .03), (0, .03)], (0, 0, h - .40), n=d.n(24, 14, 5))
        rings = 5 if not d.far else 2
        for k in range(rings):
            f = .38 + .60 * k / (rings - 1)
            p = [(r * f * math.cos(math.pi / 2 * i + .785), r * f * math.sin(math.pi / 2 * i + .785), h - .40 + (rise + .12) * f) for i in range(4)]
            for u, v in zip(p, p[1:] + p[:1]):
                d.stick("plastic#c9d3d6", u, v, .0017, n=4)
        if dry:
            side = r * .98 * math.sqrt(2)
            for i in range(4):
                if i == a.form % 4 and a.form:
                    continue
                with d.at((0, 0, h - .40 + (rise + .12) * .98), rz=90 * i):
                    x = -side / 2 + .12
                    n = 0
                    while x < side / 2 - .3 and n < (9 if not d.far else 2):
                        what = "sheet" if i == 1 and side > 1.6 and n == 0 else kinds[(i * 3 + n + a.form) % 7]
                        w = {"sheet": 1.35, "towel": .52, "small": .34, "trousers": .46, "socks": .28, "shirt": .82}[what]
                        if x + w > side / 2:
                            break
                        _hung(d, what, x + w / 2, -side / 2, -.004, q.choice(WASH))
                        x += w + q.uniform(.03, .12)
                        n += 1
        return
    L, h = a.w, a.h
    if a["kind"] == "posts":                                         # two T posts, four lines
        for s in (-1, 1):
            x = s * (L / 2 - .05)
            d.stand("wood" if a.form % 2 == 0 else "zinc", (.09, .09, h - .04) if a.form % 2 == 0 else (.05, .05, h - .04), (x, 0, 0), r=.005)
            d.box("wood" if a.form % 2 == 0 else "zinc", (.07, 1.10, .07), (x, 0, h - .035), r=.005)
        ys = (-.48, -.16, .16, .48)
    else:                                                            # a line from the wall to a post
        d.stand("wood", (.09, .09, h), (L / 2 - .05, 0, 0), r=.005)
        d.turned("steel", [(0, 0), (.025, 0), (.025, .01), (0, .01)], (-L / 2 + .012, 0, h - .06), ry=-90)
        ys = (0,)
    t = np.linspace(-1, 1, 9)
    sag = (.10 if dry else .05) * L / 4
    z = h - .06 if a["kind"] == "wall" else h + .005
    for y in ys:
        d.tube("plastic#dfe3e2", np.stack([t * (L / 2 - .05), 0 * t + y, z - sag * (1 - t ** 2)], 1), .0025, n=5)
    if dry:
        for y in (ys[0], ys[-1]) if len(ys) > 1 else ys:
            x, n = -L / 2 + .25, 0
            while x < L / 2 - .3 and n < (12 if not d.far else 4):
                what = "sheet" if n == 1 and L > 3 and y == ys[-1] else kinds[(n + a.form * 2 + (3 if y > 0 else 0)) % 7]
                w = {"sheet": 1.35, "towel": .52, "small": .34, "trousers": .46, "socks": .28, "shirt": .82}[what]
                if x + w > L / 2 - .15:
                    break
                u = (x + w / 2) / (L / 2 - .05)
                _hung(d, what, x + w / 2, y, z - sag * (1 - u * u) - .004, q.choice(WASH))
                x += w + q.uniform(.03, .14)
                n += 1


def _pot(d: Draw, a):
    r, h, s = a.w / 2, a.h, a["style"]
    n = d.n(56, 28, 8)
    if s == "round":
        o = [(r * .68, 0), (r * .92, h * .80), (r, h * .80), (r, h), (r - .018, h), (r - .018, h * .82), (r * .86, h * .74)]
        d.turned("clay", [(0, 0)] + o + [(0, h * .74)], n=n)
        top, rr = h * .88, r * .88
    elif s == "bowl":
        o = [(r * .50, 0), (r * .82, h * .30), (r * .96, h * .70), (r, h), (r - .020, h), (r * .93, h * .72)]
        d.turned("clay", [(0, 0)] + o + [(0, h * .72)], n=n)
        top, rr = h * .85, r * .92
    elif s == "square":
        t = .025
        look = "concrete" if a.form % 2 == 0 else "plastic"
        for x, y, sx, sy in ((0, -r + t / 2, 2 * r, t), (0, r - t / 2, 2 * r, t), (-r + t / 2, 0, t, 2 * r - 2 * t), (r - t / 2, 0, t, 2 * r - 2 * t)):
            d.stand(look, (sx, sy, h), (x, y, 0), r=.006)
        top, rr = h - .05, r - t
        d.box("soil", (2 * rr, 2 * rr, .02), (0, 0, top - .01), r=0)
    elif s == "barrel":
        z = np.linspace(0, h, d.n(13, 7, 3))
        o = [(r * (.86 + .14 * math.sin(math.pi * (.12 + .60 * q / h))), q) for q in z]
        d.turned("wood", [(0, 0)] + o + [(o[-1][0] - .025, h), (o[-1][0] - .03, h * .7), (0, h * .7)], n=n)
        for q in (.14, .42, .84):
            R = r * (.86 + .14 * math.sin(math.pi * (.12 + .60 * q))) + .001
            d.turned("rusty", [(R, h * q - .016), (R + .003, h * q - .016), (R + .003, h * q + .016), (R, h * q + .016)], n=n, closed=True)
        top, rr = h * .88, r * .90
    else:                                                            # tall
        o = [(r * .66, 0), (r * .98, h * .97), (r, h * .97), (r, h), (r - .03, h), (r * .85, h * .7)]
        d.turned("concrete", [(0, 0)] + o + [(0, h * .7)], n=n)
        top, rr = h - .05, r * .92
    if s != "square":
        d.turned("soil", [(0, top + .012), (rr * .6, top + .008), (rr, top)], n=n)
    if a["planted"] == "yes":
        q = a.rnd
        k = max(1, round((rr / .11) ** 2 * .8))
        flower = ("#c2405f", "#e0b03a", "#7a55a8", "#e8e4e0", "#d8622a")[a.form % 5]
        for i in range(min(k, 7) if not d.far else 1):
            t = 2.4 * i
            R = rr * .72 * math.sqrt(i / max(k, 1))
            p = (R * math.cos(t), R * math.sin(t), top)
            leafy(d, p, .09 if not d.far else rr * 1.1, .17 + q.uniform(0, .06), 26, "leaf#46702c", .055 if not d.far else .16)
            if not d.far:
                d.leaves("leaf" + flower, [(p[0] + q.uniform(-.08, .08), p[1] + q.uniform(-.08, .08), top + q.uniform(.15, .24)) for _ in range(d.n(26, 9))], .035, .9)


def _raised_bed(d: Draw, a):
    w, dep, h, s = a.w, a.d, a.h, a["style"]
    if s == "wood":
        for y, rz in ((-dep / 2 + .02, 0), (dep / 2 - .02, 180)):
            d.boards("wood", w, h, (0, y, 0), board=.145, thick=.035, rz=rz)
        for x, rz in ((-w / 2 + .02, -90), (w / 2 - .02, 90)):
            d.boards("wood", dep - .07, h, (x, 0, 0), board=.145, thick=.035, rz=rz)
        for x in (-1, 1):
            for y in (-1, 1):
                d.stand("wood", (.07, .07, h + .03), (x * (w / 2 - .075), y * (dep / 2 - .075), 0), r=.005)
        t = .04
    elif s == "sleepers":
        n = max(1, round(h / .20))
        for i in range(n):
            z = h * i / n
            o = .20 * (i % 2)
            for k in (-1, 1):
                d.stand("wood", (w - .4 + 2 * o, .195, h / n - .004), (0, k * (dep / 2 - .10), z), r=.010)
                d.stand("wood", (.195, dep - 2 * o, h / n - .004), (k * (w / 2 - .10), 0, z), r=.010)
        t = .20
    else:                                                            # corten
        for y, rz in ((-dep / 2, 0), (dep / 2, 180)):
            d.wall("rusty", w, h, .006, (0, y, 0), rz=rz), d.box("rusty", (w, .035, .006), (0, y * .965, h - .003))
        for x, rz in ((-w / 2, -90), (w / 2, 90)):
            d.wall("rusty", dep, h, .006, (x, 0, 0), rz=rz), d.box("rusty", (.035, dep, .006), (x * (1 - .036 / w), 0, h - .003))
        t = .01
    iw, idp, top = w - 2 * t, dep - 2 * t, h - .05
    X, Y = np.meshgrid(np.linspace(iw / 2, -iw / 2, d.n(33, 13, 2)), np.linspace(-idp / 2, idp / 2, d.n(25, 9, 2)), indexing="ij")
    d.grid("soil", np.stack([X, Y, top + (.018 * np.sin(X * 17 + a.form) * np.sin(Y * 23) + .012 * np.sin(X * 41 + Y * 29)) * (not d.far)], 2), angle=70)
    if a["planted"] == "yes":
        q = a.rnd
        rows = max(2, round(idp / .28))
        for r in range(rows):
            y = -idp / 2 + (r + .5) * idp / rows
            kind = (r + a.form) % 4
            n = max(2, round(iw / (.26 if kind != 1 else .12)))
            for i in range(n if not d.far else 3):
                x = -iw / 2 + (i + .5) * iw / (n if not d.far else 3)
                p = (x + q.uniform(-.02, .02), y + q.uniform(-.015, .015), top)
                if q.random() < .06 and not d.far:
                    continue
                if kind == 0:                                        # lettuce
                    leafy(d, p, .13, .12, 12, "leaf#6f9a38", .11)
                elif kind == 1:                                      # leek, onion
                    for k in range(d.n(5, 3, 1)):
                        d.stick("leaf#4c7340", p, (p[0] + q.uniform(-.06, .06), p[1] + q.uniform(-.06, .06), top + q.uniform(.18, .30)), .006, .002, n=3)
                elif kind == 2:                                      # beans on canes
                    if i % 2 == 0:
                        d.stick("wood#c3a566", (p[0], y, top - .05), (p[0], y, top + 1.05), .006, n=5)
                        for z in (.12, .38, .64, .88) if not d.far else (.4,):
                            leafy(d, (p[0], y, top + z), .11, .16, 7, "leaf#47752c", .085)
                else:                                                # cabbage, red
                    leafy(d, p, .15, .13, 13, "leaf#5e7f63" if a.form % 2 else "leaf#5b3a55", .13)


def _compost(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    if a["style"] == "bin":                                          # a plastic one, wider at the foot
        n = d.n(56, 28, 8)
        r = w / 2
        d.turned("plastic#2f3b2e", [(r, 0), (r * .97, h * .10), (r * .80, h * .86), (r * .72, h * .88), (r * .70, h * .97), (r * .4, h), (0, h)], n=n)
        for i in range(1, 6 if not d.far else 1):
            R = r * (.97 - .17 * i * .13 / .76)
            d.turned("plastic#2f3b2e", [(R, h * (.10 + .13 * i) - .012), (R + .008, h * (.10 + .13 * i)), (R, h * (.10 + .13 * i) + .012)], n=n)
        d.box("plastic#28332a", (w * .42, .03, h * .24), (0, -r * .93, h * .15), r=.008, rx=-9)
        d.box("plastic#28332a", (.16, .035, .035), (0, 0, h + .012), r=.01)
        return
    bays = 1 if w < 1.4 else 2 if w < 2.4 else 3
    n = max(4, round(h / .16))
    for i in range(bays + 1):
        x = -w / 2 + .03 + i * (w - .06) / bays
        for y in (-dep / 2 + .035, dep / 2 - .035):
            d.stand("wood", (.06, .06, h + .02), (x, y, 0), r=.005)
        for k in range(n) if not d.far else (0, n - 1):
            d.box("wood", (.020, dep - .02, .10), (x + (.040 if i < bays else -.040), 0, .06 + k * (h - .08) / (n - 1) - .01))
    for k in range(n) if not d.far else (0, n - 1):
        z = .06 + k * (h - .08) / (n - 1) - .01
        d.box("wood", (w, .020, .10), (0, dep / 2 + .005, z))
        for i in range(bays):
            if z < h * (.75 if i % 2 else .42):
                d.box("wood", (w / bays - .05, .020, .10), (-w / 2 + (i + .5) * w / bays, -dep / 2 - .005, z))
    q = a.rnd
    for i in range(bays):
        x, k = -w / 2 + (i + .5) * w / bays, h * (.80 if i % 2 else .58)
        bw = w / bays - .14
        d.box("soil", (bw + .035, dep - .07, k * .72), (x, 0, k * .36), r=0)
        d.heap("soil", bw * 1.05, (dep - .1) * 1.05, k * .40, (x, 0, k * .68), rough=.35, steep=.7)
        if not d.far:
            d.leaves("leaf#7a6a35", [(x + q.uniform(-.5, .5) * bw * .8, q.uniform(-.36, .36) * dep, k * .72 + q.uniform(.03, .2) * k) for _ in range(d.n(150, 60))], .075, .8)
            d.leaves("leaf#5f7f35", [(x + q.uniform(-.5, .5) * bw * .7, q.uniform(-.34, .34) * dep, k * .78 + q.uniform(.05, .2) * k) for _ in range(d.n(70, 28))], .07, .8)


def _water_butt(d: Draw, a):
    r, h, s = a.w / 2, a.h, a["style"]
    n = d.n(64, 32, 9)
    b = .28 if a["stand"] == "yes" else 0
    rd = a.d / a.w
    if b:
        for x in (-r * .6, r * .6):
            for y in (-r * .6, r * .6):
                d.stand("wood#8f8a58", (.07, .07, b - .03), (x, y * rd, 0))
        d.stand("wood#8f8a58", (2 * r * .95, 2 * r * .95 * rd, .03), (0, 0, b - .03))
    hh = h - b
    if s == "barrel":
        t = np.linspace(0, 1, d.n(17, 9, 4))
        o = [(r * (.82 + .18 * math.sin(math.pi * q) ** .8), b + hh * q) for q in t]
        d.turned("wood", [(0, b)] + o + [(r * .77, b + hh), (r * .77, b + hh - .10), (0, b + hh - .10)], n=n)
        for q in (.10, .28, .72, .90):
            R = r * (.82 + .18 * math.sin(math.pi * q) ** .8) + .001
            d.turned("rusty", [(R - .003, b + hh * q - .022), (R + .003, b + hh * q - .022), (R + .003, b + hh * q + .022), (R - .003, b + hh * q + .022)], n=n, closed=True)
        d.turned("water", [(0, b + hh - .07), (r * .775, b + hh - .07)], n=n)
    elif s == "round":
        o = [(0, b), (r * .84, b)]
        for i in range(4):
            z = b + hh * (.04 + .22 * i)
            o += [(r * (.85 + .02 * i), z), (r * (.90 + .025 * i), z + hh * .03), (r * (.90 + .025 * i), z + hh * .16), (r * (.87 + .02 * i), z + hh * .19)]
        o += [(r * .97, b + hh * .94), (r, b + hh * .95), (r, b + hh * .975), (r * .6, b + hh * .99), (0, b + hh)]
        d.turned("plastic", o, n=n)
    else:                                                            # a flat tank for a wall
        w, dep = a.w, a.d
        d.soft("plastic", (w, dep, hh - .03), (0, 0, b + (hh - .03) / 2), r=.045)
        d.soft("plastic", (w * .5, dep * .6, .04), (0, 0, b + hh - .02), r=.015)
        for i in range(5 if not d.far else 0):
            d.box("plastic", (w * .82, .02, .05), (0, -dep / 2 - .002, b + .22 + i * (hh - .4) / 4), r=.009)
    front = -a.d / 2 if s == "flat" else -r * .90
    d.stick("plastic#1d1e20", (0, front + .03, b + .12), (0, front - .06, b + .12), .013)
    d.stick("plastic#1d1e20", (0, front - .05, b + .135), (0, front - .05, b + .075), .011)
    d.box("plastic#b8331f", (.05, .012, .014), (0, front - .045, b + .150))
    if a["pipe"] == "yes":                                           # the gutter's downpipe behind it
        y = a.d / 2 - .035
        d.stick("zinc", (r * .55, y, b + hh + .06), (r * .55, y, 2.4), .040, n=d.n(24, 14, 5), caps=False)
        d.tube("zinc", [(r * .55, y, b + hh + .10), (r * .52, y - .03, b + hh + .03), (r * .42, y - .12, b + hh - .01)], .040, spline=3, n=d.n(20, 12, 4))
        for z in (b + hh + .5, 2.2):
            d.turned("zinc", [(.041, -.012), (.047, -.012), (.047, .012), (.041, .012)], (r * .55, y, z), closed=True, n=d.n(24, 14, 5))


def _hose_reel(d: Draw, a):
    s, look = a["style"], "plastic#cf7a1f" if a.form else "plastic#2f7a45"
    n = d.n(40, 20, 6)
    if s == "loose":                                                 # a hose left lying in loops
        t = np.linspace(0, 2 * math.pi * 4.6, d.n(230, 100, 16))
        r = .24 + .07 * np.sin(t * .37 + a.form) + .03 * np.sin(t * 1.9)
        P = np.stack([r * np.cos(t) * 1.15 + .03 * np.sin(t * .53), r * np.sin(t) + .03 * np.cos(t * .61), .010 + .020 * (t / t[-1]) * 2 + .006 * np.sin(t * 2.3)], 1)
        tail = np.array([(P[-1][0] + .25, P[-1][1] - .10, .012), (.62, -.16, .010), (.78, .05, .010)])
        d.tube(look, np.concatenate([P, tail]), .009, n=d.n(8, 5, 3))
        d.stick("plastic#cf9a1f", (.78, .05, .012), (.80, .16, .014), .013, .008)
        return
    if s == "wall":
        d.box("plastic#33373a", (.16, .02, .26), (0, a.d / 2 - .01, .95), r=.006)
        c, y0, y1, rr = np.array([0, -.02, .95]), -.10, .08, .20
    else:
        for x in (-.19, .19):
            d.tube("paint#33373a", [(x, .22, .02), (x, -.02, .30), (x, .16, .92)], .011, spline=3)
            d.tube("paint#33373a", [(x, -.02, .30), (x, -.22, .02)], .011)
            d.wheel(.075, (x * 1.12, .20, .075), "x", .035)
        d.stick("paint#33373a", (-.19, .16, .92), (.19, .16, .92), .013)
        c, y0, y1, rr = np.array([0, -.02, .32]), -.14, .14, .19
    ax = "y" if s == "wall" else "x"
    for q in (y0, y1):
        d.turned("plastic#33373a", [(.05, q - .006), (rr + .035, q - .006), (rr + .035, q + .006), (.05, q + .006)], c, axis=ax, closed=True, n=n)
    d.turned("plastic#33373a", [(0, y0), (.09, y0), (.09, y1), (0, y1)], c, axis=ax, n=n)
    turns = int((y1 - y0 - .02) / .019)
    if d.far:
        d.turned(look, [(.09, y0), (rr, y0), (rr, y1), (.09, y1)], c, axis=ax, n=n)
        return
    for k in range(d.n(3, 2)):
        R = rr - .018 * k
        for i in range(turns):
            u = y0 + .018 + i * .019
            w = np.linspace(0, 2 * math.pi, d.n(48, 22), endpoint=False)
            P = np.stack([R * np.cos(w), np.full(len(w), u), R * np.sin(w)], 1) if ax == "y" else np.stack([np.full(len(w), u), R * np.cos(w), R * np.sin(w)], 1)
            d.tube(look, P + c, .0092, closed=True, n=d.n(8, 5))
    if s == "wall":
        d.tube(look, [(rr, -.02, .95), (rr + .01, -.03, .60), (.10, -.05, .30), (.02, -.05, .42), (.05, -.04, .55)], .009, spline=6)
    else:
        d.tube(look, [(.05, -.20, .30), (.10, -.30, .10), (.30, -.34, .012), (.42, -.20, .010)], .009, spline=6)


def _wheelbarrow(d: Draw, a):
    """Its wheel to the front (-y), the handles to the back."""
    look = "plastic" if a["tray"] == "plastic" else "paint"
    r = .19
    d.wheel(r, (0, -.55, r), "x", .085, "rubber", "steel", .55)
    for s in (-1, 1):
        d.tube("paint#3b3f41" if a["tray"] == "plastic" else "zinc", [(s * .06, -.56, r), (s * .15, -.32, .27), (s * .22, .15, .36), (s * .27, .78, .60)], .016, spline=4)
        d.stick("rubber", (s * .262, .66, .555), (s * .272, .80, .608), .020)
        d.tube("paint#3b3f41" if a["tray"] == "plastic" else "zinc", [(s * .20, .02, .34), (s * .23, .16, .016), (s * .23, .36, .016), (s * .235, .40, .44)], .013, spline=0)
    d.stick("steel", (-.08, -.55, r), (.08, -.55, r), .009)
    k = d.n(21, 11, 4)
    t = np.linspace(0, 2 * math.pi, 4 * (k - 1) + 1)

    def ring(w, d0, d1, z0, z1, e=4.0):
        x = w / 2 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / e)
        u = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / e)
        y = (d0 + d1) / 2 + (d1 - d0) / 2 * u
        return np.stack([x * (1 - .12 * (u < 0) * np.abs(u)), y, z0 + (z1 - z0) * (u + 1) / 2], 1)
    P = np.stack([ring(.01, -.16, -.15, .34, .34), ring(.34, -.34, .10, .34, .35), ring(.44, -.42, .18, .38, .40), ring(.60, -.60, .34, .60, .62), ring(.635, -.625, .36, .61, .63)], 1)
    d.grid(look, P, -.004, angle=50)
    if a["load"] == "soil":
        d.heap("soil", .54, .80, .24, (0, -.13, .52), rough=.25, steep=.7)
    elif a["load"] == "leaves":
        d.heap("moss#5a4a28", .60, .88, .22, (0, -.13, .53), rough=.14, steep=.6)
        q = a.rnd
        if not d.far:
            d.leaves("leaf#8a7434", [(q.uniform(-.24, .24), -.13 + q.uniform(-.34, .34), .60 + q.uniform(.02, .15)) for _ in range(d.n(420, 230))], .05, .7)
            d.leaves("leaf#5c7a30", [(q.uniform(-.24, .24), -.13 + q.uniform(-.34, .34), .60 + q.uniform(.02, .15)) for _ in range(d.n(300, 150))], .05, .7)


def _mower(d: Draw, a):
    s = a["kind"]
    if s == "robot":                                                 # and its dock
        d.soft("plastic#2b2e31", (.40, .56, .17), (0, -.05, .13), r=.07)
        d.soft("plastic", (.34, .42, .10), (0, -.02, .215), r=.045, puff=.012)
        for x in (-1, 1):
            d.wheel(.115, (x * .205, .10, .115), "x", .045, "rubber", "plastic#3a3d40", .7)
        d.box("plastic#b8331f", (.06, .06, .012), (0, -.02, .278), r=.004)
        d.box("plastic#2b2e31", (.44, .62, .025), (0, .02, .012), r=.008)
        d.box("plastic#2b2e31", (.30, .06, .26), (0, .34, .13), r=.018)
        return
    if s == "push":                                                  # a cylinder mower
        for x in (-1, 1):
            d.wheel(.125, (x * .20, 0, .125), "x", .035, "rubber", "paint")
            d.box("paint", (.012, .16, .11), (x * .175, 0, .135), r=.004)
        for i in range(5):
            t = np.linspace(0, 1.4, d.n(17, 9, 3)) + 2 * math.pi * i / 5
            x = np.linspace(-.17, .17, len(t))
            d.grid("steel", np.stack([np.stack([x, R * np.cos(t), .115 + R * np.sin(t)], 1) for R in (.045, .078)]), angle=80)
        d.stick("steel", (-.18, 0, .115), (.18, 0, .115), .010)
        d.stick("steel", (-.18, .07, .035), (.18, .07, .035), .018)
        d.tube("paint#2b2e31", [(-.16, .03, .15), (-.10, .20, .32), (0, .32, .45), (.10, .20, .32), (.16, .03, .15)], .010, spline=3)
        d.stick("paint#2b2e31", (0, .32, .45), (0, .82, .98), .012)
        d.stick("rubber", (-.20, .82, .98), (.20, .82, .98), .015)
        return
    k = .47 if s == "petrol" else .40                                # petrol or electric, with a grass box
    for x in (-1, 1):
        for y, r in ((-.42, .09), (.12, .10)):
            d.wheel(r, (x * (k / 2 + .025), y, r), "x", .045, "rubber", "plastic#d8d6d0", .7)
    x = d.n(25, 13, 4)
    t = np.linspace(0, 2 * math.pi, 2 * x + 1)
    e = 4.5
    X, Y = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / e), np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / e)
    P = np.stack([np.stack([X * k / 2 * f, -.15 + Y * .33 * f, np.full(len(t), z)], 1) for f, z in ((.96, .055), (1.0, .07), (.99, .16), (.90, .20), (.55, .215), (0, .215))], 1)
    d.grid("paint" if s == "petrol" else "plastic", P, angle=45)
    if s == "petrol":
        d.soft("plastic#26282b", (.24, .26, .13), (0, -.15, .275), r=.03)
        d.turned("plastic#26282b", [(0, 0), (.095, 0), (.10, .03), (.085, .055), (0, .06)], (0, -.15, .335), n=d.n(40, 20, 7))
        d.box("steel", (.09, .06, .07), (.155, -.22, .27), r=.008)
        d.turned("plastic#b8331f", [(0, 0), (.022, 0), (.022, .02), (0, .02)], (-.08, -.05, .335), n=16)
        d.box("rubber", (.03, .05, .08), (-.14, -.23, .26), r=.006)
    else:
        d.soft("plastic#26282b", (.22, .30, .11), (0, -.17, .262), r=.035, puff=.01)
    with d.at((0, .37, .22), rx=6):                                  # the box
        d.soft("plastic#2b2e31", (k * .84, .40, .28), (0, 0, 0), r=.05)
        d.box("plastic#2b2e31", (.14, .10, .03), (0, 0, .15), r=.008)
    for s_ in (-1, 1):
        d.tube("paint#2b2e31", [(s_ * k * .47, .10, .15), (s_ * k * .47, .42, .52), (s_ * k * .47, .80, .97), (s_ * k * .40, .85, 1.02), (0, .85, 1.02)], .012, spline=0)
    d.stick("rubber", (-k * .36, .85, 1.02), (k * .36, .85, 1.02), .016)
    d.stick("steel", (-k * .45, .78, .97), (k * .45, .78, .97), .004)
    if not d.far:
        d.tube("rubber", [(k * .47, .74, .93), (k * .52, .45, .50), (k * .30, .10, .26), (.06, -.05, .27)], .005, spline=4)


def _tool(d: Draw, a):
    """A long tool: leaning (its head on the ground, its handle to the wall at the back) or lying."""
    k = a["kind"]
    L = {"spade": 1.15, "fork": 1.12, "rake": 1.65, "broom": 1.45, "hoe": 1.55, "leaf_rake": 1.55}[k]
    if a["pose"] == "lie":
        fr = d.laid(-90, (0, -L / 2, 0))
    else:
        fr = d.at((0, a.d / 2 - .02 - L * math.sin(math.radians(14)), 0), rx=-14)
    grip = "wood"
    with fr:
        if k in ("spade", "fork"):
            top = L - .06
            d.stick(grip, (0, 0, .30), (0, 0, top), .017)
            d.tube("wood" if a.form else "plastic#1d1e20", [(0, 0, top - .06), (-.05, 0, top), (-.055, 0, top + .05), (.055, 0, top + .05), (.05, 0, top), (0, 0, top - .06)], .012, spline=0)
            d.stick("steel", (0, 0, .26), (0, 0, .46), .021)
            if k == "spade":
                xs, zs = np.linspace(-1, 1, d.n(13, 7, 3)), np.linspace(0, 1, d.n(9, 5, 2))
                P = np.array([[(x * (.082 + .012 * z), .010 * x * x + .012 * (1 - z), .285 * z + (.035 * abs(x) ** 2.5 if z == 0 else 0)) for z in zs] for x in xs])
                d.grid("steel", P, .003, angle=50)
            else:
                d.stick("steel", (-.085, 0, .27), (.085, 0, .27), .008)
                for x in (-.085, -.028, .028, .085):
                    d.tube("steel", [(x, 0, .27), (x, .010, .12), (x, 0, 0)], [.006, .006, .002], spline=2)
        elif k in ("rake", "hoe"):
            d.stick(grip, (0, 0, .06), (0, 0, L), .014)
            if k == "rake":
                d.box("paint", (.36, .012, .022), (0, 0, .045), r=.003)
                for i in range(13 if not d.far else 0):
                    d.tube("paint", [(-.17 + i * .34 / 12, 0, .045), (-.17 + i * .34 / 12, -.055, .035), (-.17 + i * .34 / 12, -.075, .015)], [.004, .004, .002], n=5)
            else:
                d.tube("steel", [(0, 0, .12), (0, -.02, .04), (0, -.07, .025)], .008, spline=2)
                d.box("steel", (.16, .004, .07), (0, -.085, .02), rx=30)
        elif k == "broom":
            d.stick(grip, (0, 0, .10), (0, 0, L), .013)
            d.box("wood", (.42, .055, .03), (0, 0, .095), r=.006)
            q = a.rnd
            if d.far:
                d.box("straw#6b2f22", (.40, .06, .08), (0, 0, .04))
            for i in range(d.n(260, 90) if not d.far else 0):
                x, y = q.uniform(-.2, .2), q.uniform(-.022, .022)
                d.stick("straw#6b2f22" if a.form else "straw#9a7a3e", (x, y, .085), (x * 1.04, y * 1.7 + q.uniform(-.006, .006), q.uniform(0, .008)), .0018, n=3, caps=False)
        else:
            d.stick(grip, (0, 0, .36), (0, 0, L), .013)
            for i in range(19 if not d.far else 5):
                f = -1 + 2 * i / (18 if not d.far else 4)
                d.tube("plastic" if a.form else "steel", [(f * .02, 0, .42), (f * .21, 0, .06), (f * .22, -.035, .0)], .0028, n=4)
            d.box("plastic" if a.form else "steel", (.23, .008, .012), (0, 0, .24))


def _ladder(d: Draw, a):
    L, wood = a.h, a["style"] == "wood"
    look = "wood" if wood else "alu"
    if a["style"] == "steps":                                        # household steps, open
        n = max(3, round(L / .24))
        t = math.radians(17)
        for s in (-1, 1):
            d.stick_square("alu", (s * .23, -L * math.tan(t) * .55, 0), (s * .18, .02, L), (.022, .055))
            d.stick_square("alu", (s * .22, L * math.tan(t) * .62, 0), (s * .17, .07, L - .04), (.020, .035))
        for i in range(1, n):
            f = i / n
            d.box("alu", (.44 - .10 * f, .085, .022), (0, -L * math.tan(t) * .55 * (1 - f) + .02 * f, L * f), r=.003)
        d.box("plastic#c23b22", (.40, .26, .035), (0, .04, L), r=.008)
        d.stick("alu", (-.20, L * math.tan(t) * .42, L * .30), (.20, L * math.tan(t) * .42, L * .30), .010)
        return
    if a["pose"] == "lie":                                           # along a wall, on its side
        fr = d.at((-L / 2, a.d / 2 - .06, .21), ry=90, rx=0, rz=0)
    else:
        fr = d.at((0, a.d / 2 - .03 - L * math.sin(math.radians(15)), 0), rx=-15)
    n = round(L / .28)
    with fr:
        for s in (-1, 1):
            d.stand(look, (.028, .065, L), (s * .185, 0, 0), r=.004)
        for i in range(n):
            z = (i + .5) * L / n
            if wood:
                d.stick(look, (-.185, 0, z), (.185, 0, z), .015)
            else:
                d.box(look, (.36, .030, .026), (0, 0, z), r=.004)


def _lamp(d: Draw, a):
    s, h = a["style"], a.h
    n = d.n(40, 20, 7)
    on = "glow" if a["light"] == "on" else "milk"
    if s == "post":
        d.stand("paint", (.09, .09, h - .16), r=.004)
        d.stand(on, (.075, .075, .13), (0, 0, h - .16))
        for x in (-1, 1):
            for y in (-1, 1):
                d.stand("paint", (.010, .010, .13), (x * .040, y * .040, h - .16))
        d.stand("paint", (.10, .10, .03), (0, 0, h - .03), r=.004)
    elif s == "solar":
        d.stick("steel", (0, 0, 0), (0, 0, h - .16), .008)
        d.turned(on, [(0, h - .16), (.030, h - .16), (.050, h - .06), (0, h - .06)], n=n)
        d.turned("plastic#202224", [(0, h - .06), (.065, h - .06), (.062, h - .035), (.03, h - .015), (0, h - .012)], n=n)
        d.box("glass#141a30", (.05, .05, .003), (0, 0, h - .012))
    elif s == "ball":
        d.ball(on, h / 2, (0, 0, h / 2))
        d.turned("plastic#202224", [(0, 0), (h * .30, 0), (h * .30, .025), (0, .025)], n=n)
    else:                                                            # a lantern with a candle
        w = a.w
        d.stand("paint", (w, w, .025), (0, 0, .015), r=.004)
        for x in (-1, 1):
            for y in (-1, 1):
                d.stand("paint", (.012, .012, h - .16), (x * (w / 2 - .010), y * (w / 2 - .010), .04))
                d.stand("paint", (.02, .02, .015), (x * (w / 2 - .02), y * (w / 2 - .02), 0))
            d.box("glass", (.002, w - .03, h - .17), (x * (w / 2 - .010), 0, (h - .16) / 2 + .04))
            d.box("glass", (w - .03, .002, h - .17), (0, x * (w / 2 - .010), (h - .16) / 2 + .04))
        d.turned("paint", [(w * .72, h - .12), (w * .30, h - .04), (w * .30, h - .02), (0, h - .01)], n=4, angle=20, rz=45)
        d.box("paint", (w, w, .012), (0, 0, h - .122))
        d.tube("paint", [(-.05, 0, h - .03), (-.06, 0, h + .03), (0, 0, h + .07), (.06, 0, h + .03), (.05, 0, h - .03)], .004, spline=4)
        d.turned("milk#efe6cf", [(0, .04), (.035, .04), (.035, h * .42), (.028, h * .42 - .006), (0, h * .42 - .008)], n=n)
        if a["light"] == "on":
            d.turned("glow", [(0, 0), (.007, .010), (.006, .022), (0, .042)], (0, 0, h * .42 + .002), n=12)


def _bird_house(d: Draw, a):
    """A nest box, or a table on a post for feeding."""
    if a["kind"] == "box":                                           # hangs: its back at +y
        w, dep, h = .16, .17, .27
        z = 1.9 if a["pole"] == "yes" else 2.2
        with d.at((0, .0, z)):
            d.boards("wood", w, h - .03, (0, -dep / 2 + .009, 0), board=w, thick=.018, up=True)
            d.turned("felt#0c0c0c", [(0, 0), (.017, 0), (.017, .0015), (0, .0015)], (0, -dep / 2 - .0005, .165), rx=90, n=24)
            d.turned("steel", [(.017, 0), (.028, 0), (.028, .0015), (.017, .0015)], (0, -dep / 2 - .0005, .165), rx=90, n=24, closed=True)
            for s in (-1, 1):
                d.plate("wood", [(-dep / 2 + .018, 0), (dep / 2 - .018, 0), (dep / 2 - .018, h + .02), (-dep / 2 + .018, h - .03)], .018, (s * (w / 2 - .009), 0, 0), "side")
            d.stand("wood", (w - .036, dep - .036, .016))
            d.stand("wood", (w, .018, h + .11), (0, dep / 2 - .009, -.05))
            d.box("felt#4a4d4f", (w + .05, dep + .06, .018), (0, -.02, h + .008), rx=16)
        if a["pole"] == "yes":
            d.stand("wood#8f8a58", (.07, .07, z + h), (0, dep / 2 + .035, 0))
        return
    d.stand("wood", (.07, .07, 1.20))
    for i in range(4):
        with d.at(rz=90 * i):
            d.stick_square("wood", (0, .30, .012), (0, .03, .34), (.035, .035))
            d.stand("wood", (.04, .32, .025), (0, .17, 0))
            d.box("wood", (.44, .014, .04), (0, -.213, 1.235))
    d.stand("wood", (.42, .42, .018), (0, 0, 1.20))
    for x in (-1, 1):
        for y in (-1, 1):
            d.stand("wood", (.025, .025, .24), (x * .18, y * .18, 1.215))
    for s in (0, 180):
        with d.at((0, 0, 1.45), rz=s):
            slope(d, "felt", .50, .32, (0, -.27, 0), 32)
    if not d.far:
        q = a.rnd
        d.bits("sand#b98d45", [(q.gauss(0, .07), q.gauss(0, .07), 1.222) for _ in range(d.n(120, 40))], .010, corners=5)
        d.ball("moss#7b6a40", .035, (.10, -.18, 1.38), n=12)
        d.stick("steel", (.10, -.18, 1.41), (.10, -.18, 1.47), .001, n=4)


def _gnome(d: Draw, a):
    """A garden gnome: beard, cap, a tunic, one of four things in his hands."""
    k = a.h / .40
    n = d.n(40, 12, 7)
    skin = "clay#d79a78"
    with d.at():
        def at(*p):
            return tuple(k * q for q in p)
        d.turned("clay#6f7a45", [(0, 0), (.085 * k, 0), (.080 * k, .016 * k), (0, .022 * k)], n=n)
        for s in (-1, 1) if not d.far else ():
            d.ball("clay#2b211b", .032 * k, at(s * .034, -.018, .036), .72, n=d.n(20, 10))
            d.stick("clay#5a4630", at(s * .032, 0, .04), at(s * .028, 0, .12), .024 * k, .028 * k)
        d.turned("clay", [(0, .085 * k), (.062 * k, .09 * k), (.068 * k, .12 * k), (.058 * k, .17 * k), (.040 * k, .212 * k), (0, .222 * k)], n=n, angle=70)
        d.turned("clay#2b211b", [(.064 * k, .118 * k), (.070 * k, .118 * k), (.069 * k, .134 * k), (.062 * k, .134 * k)], n=n, closed=True)
        d.box("chrome#c9a238", (.022 * k, .006 * k, .018 * k), at(0, -.070, .126))
        d.ball(skin, .040 * k, at(0, -.004, .238), n=n) if not d.far else None
        d.ball(skin, .0125 * k, at(0, -.046, .238), n=d.n(12, 8)) if not d.far else None
        for s in (-1, 1) if not d.far else ():
            d.ball("clay#1b1b1d", .0042 * k, at(s * .015, -.037, .251), n=8)
            d.ball(skin, .010 * k, at(s * .040, 0, .24), n=d.n(10, 7))
        beard = "clay#e8e4da"
        if not d.far:
            for i in range(d.n(9, 6)):
                t = (-1 + 2 * i / (d.n(9, 6) - 1)) * .9
                p = at(.036 * math.sin(t), -.004 - .036 * math.cos(t), .226)
                d.tube(beard, [p, (p[0] * .85, p[1] - .014 * k, p[2] - .045 * k), (p[0] * .35, p[1] - .016 * k, p[2] - (.060 + .035 * math.cos(t)) * k)], [.012 * k, .014 * k, .003 * k], spline=2)
        else:
            d.box(beard, (.05 * k, .03 * k, .07 * k), at(0, -.040, .195))
        cap = ("clay#b3271e", "clay#2c5a8c", "clay#3a7040", "clay#c2702a")[a.form % 4]
        d.turned(cap, [(.044 * k, .250 * k), (.047 * k, .258 * k), (.034 * k, .300 * k), (.018 * k, .350 * k), (.006 * k, .392 * k), (0, .400 * k)], rx=-3, n=n, angle=70)
        d.turned(cap, [(.040 * k, .247 * k), (.049 * k, .249 * k), (.049 * k, .262 * k), (.040 * k, .264 * k)], n=n, closed=True)
        hold = a.form % 4
        hands = {0: ((-.075, -.045, .16), (.040, -.075, .15)), 1: ((-.075, -.045, .16), (.075, -.045, .16)), 2: ((-.03, -.075, .15), (.03, -.075, .15)), 3: ((-.075, -.045, .16), (.055, -.06, .19))}[hold]
        if d.far:
            return
        for s, h in zip((-1, 1), hands):
            d.tube("clay", [at(s * .044, 0, .195), at(s * .072, -.012, .165), at(*h)], [.018 * k, .017 * k, .014 * k], spline=2)
            d.ball(skin, .014 * k, at(*h), n=d.n(12, 8))
        if hold in (0, 3):                                           # a spade; a pipe with the other hand
            d.stick("wood#8c6a42", at(-.080, -.052, .05), at(-.074, -.048, .27), .005 * k)
            d.box("steel", (.036 * k, .004 * k, .045 * k), at(-.081, -.053, .040))
        if hold == 1:                                                # a lantern
            d.box("glow" if a.form > 3 else "milk", (.022 * k, .022 * k, .03 * k), at(.078, -.050, .118))
            d.box("clay#1b1b1d", (.028 * k, .028 * k, .006 * k), at(.078, -.050, .137))
            d.box("clay#1b1b1d", (.028 * k, .028 * k, .006 * k), at(.078, -.050, .100))
        if hold == 2:                                                # a mushroom
            d.stick("clay#e8e0cc", at(0, -.085, .10), at(0, -.085, .15), .009 * k)
            d.turned("clay#b3271e", [(0, .148 * k), (.030 * k, .148 * k), (.026 * k, .163 * k), (0, .172 * k)], at(0, -.085, 0), n=d.n(20, 10))


def _ornament(d: Draw, a):
    s, h = a["kind"], a.h
    n = d.n(56, 28, 9)
    st = "stone#a8a294"
    if s == "birdbath":
        d.turned(st, [(0, 0), (.15, 0), (.15, .05), (.11, .07), (.065, .13), (.055, .40), (.08, .56), (.12, .60), (.23, .64), (.25, .68), (.235, .685), (.20, .655), (0, .635)], n=n)
        d.turned("water", [(0, .667), (.215, .667)], n=n)
    elif s == "sundial":
        d.turned(st, [(0, 0), (.16, 0), (.16, .05), (.10, .09), (.07, .16), (.085, .45), (.075, .70), (.12, .78), (.155, .80), (.155, .84), (0, .84)], n=n)
        d.turned("steel#8a7a45", [(0, .84), (.12, .84), (.12, .846), (0, .846)], n=n)
        d.plate("steel#8a7a45", [(-.06, 0), (.07, 0), (.07, .085)], .004, (0, 0, .846), "side")
    elif s == "ball":
        d.ball(st if a.form == 0 else "steel" if a.form == 1 else "rusty", h / 2, (0, 0, h / 2), n=n)
    elif s == "windmill":                                            # a child's one on a stick
        d.stick("wood#c59a62", (0, 0, 0), (0, 0, h - .14), .006)
        for i in range(6):
            with d.at((0, -.02, h - .14), ry=60 * i + 12):
                c = ("plastic#d8332a", "plastic#e8b62a", "plastic#2f74b8")[i % 3]
                P = np.array([[(0, 0, 0), (.03, -.004, .07), (.012, 0, .14)], [(0, 0, 0), (.055, -.028, .055), (.06, -.022, .115)]])
                d.grid(c, P, angle=60)
        d.ball("plastic#e8e6df", .010, (0, -.034, h - .14), n=12)
    elif s == "fountain":                                            # a stone with water running over it
        d.turned("gravel#8d8a82", [(0, .035), (.45, .02), (.50, 0)], n=n)
        q = a.rnd
        d.bits("stone#8d8a82", [((r := .15 + .32 * q.random() ** .6) * math.cos(t := q.uniform(0, 6.3)), r * math.sin(t), .035) for _ in range(d.n(320, 130))], .075, .75, 9)
        d.turned("stone#6d6a66", [(0, 0), (.17, 0), (.19, .12), (.17, .33), (.13, .40), (.05, .425), (0, .42)], n=n, angle=80)
        d.turned("water", [(.02, .432), (.055, .430), (.128, .406), (.150, .372)], n=n, angle=80)
        d.turned("water", [(0, .425), (.02, .45), (.012, .475), (0, .48)], n=n, angle=80)
    else:                                                            # a small stone figure: a hare sitting up
        g = "stone#8f8b80"
        k = h / .42
        d.turned(g, [(0, 0), (.085 * k, 0), (.085 * k, .022 * k), (0, .022 * k)], n=n)
        d.turned(g, [(0, .02 * k), (.066 * k, .03 * k), (.074 * k, .08 * k), (.055 * k, .16 * k), (.036 * k, .205 * k), (0, .215 * k)], (0, .01 * k, 0), n=n, angle=80)
        with d.at((0, -.015 * k, .232 * k), rx=-14):
            d.turned(g, [(0, -.055 * k), (.018 * k, -.048 * k), (.033 * k, -.01 * k), (.034 * k, .02 * k), (.02 * k, .045 * k), (0, .05 * k)], rx=90, n=n, angle=80)
        for s_ in (-1, 1):
            d.tube(g, [(s_ * .014 * k, .010 * k, .255 * k), (s_ * .020 * k, .020 * k, .33 * k), (s_ * .024 * k, .012 * k, .42 * k)], [.010 * k, .017 * k, .004 * k], spline=4, flat=.6)
            d.tube(g, [(s_ * .040 * k, -.030 * k, .15 * k), (s_ * .034 * k, -.062 * k, .11 * k), (s_ * .022 * k, -.068 * k, .125 * k)], [.016 * k, .012 * k, .010 * k], spline=2)
            d.ball(g, .030 * k, (s_ * .045 * k, -.035 * k, .045 * k), .8)
        d.ball(g, .022 * k, (0, .078 * k, .05 * k), n=14)


def _dog_house(d: Draw, a):
    w, dep, h = a.w, a.d, a.h * .66
    rise = a.h - h
    look = "painted" if a["finish"] == "painted" else "wood"

    def top(x):
        return h + rise * .86 * (1 - abs(x) / (w / 2))
    d.stand("wood#8f8a58", (w - .02, dep - .02, .04), (0, 0, .03))
    for x in (-w * .35, w * .35):
        d.stand("wood#8f8a58", (.05, dep - .04, .035), (x, 0, 0))
    dw, dh = w * .42, h * .78
    d.boards(look, w, h, (0, -dep / 2 + .012, .07), board=.10, thick=.018, holes=[(-dw / 2, .02, dw / 2, dh)], top=top)
    d.boards(look, w, h, (0, dep / 2 - .012, .07), board=.10, thick=.018, rz=180, top=top)
    for s in (-1, 1):
        d.boards(look, dep - .04, h, (s * (w / 2 - .012), 0, .07), board=.10, thick=.018, rz=90 * s)
    p = math.degrees(math.atan2(rise * .86, w / 2))
    for s in (0, 180):
        with d.at((0, 0, h + .07), rz=90 + s):
            slope(d, "felt", dep + .16, math.hypot(w / 2 + .06, rise * .86) + .02, (0, -w / 2 - .06, -.05), p)
    d.soft("cloth#7a6a58", (w * .7, dep * .6, .07), (0, .02, .11), r=.03, puff=.01)
    if a.form:
        d.turned("steel", [(0, .006), (.075, .006), (.095, .055), (.10, .055), (.085, 0), (0, 0)], (w / 2 + .14, -dep / 2 - .12, 0), n=d.n(40, 20, 7))
        d.turned("water", [(0, .035), (.086, .035)], (w / 2 + .14, -dep / 2 - .12, 0), n=d.n(40, 20, 7))


THINGS = (
    Thing("washing_line", "Washing line", _washing, (2.6, 2.6, 1.95), least=(2.0, 1.1), most=(6.0, 3.0), step=.2, choices={"kind": ("rotary", "posts", "wall"), "washing": ("yes", "no")}, forms=6, on="grass", group="large",
          fits=lambda a: {**a, "size": (min(a["size"][0], 3.0),) * 2 + (1.95,) if a["kind"] == "rotary" else (max(a["size"][0], 3.0), 1.1 if a["kind"] == "posts" else .5, 1.95)},
          colours=lambda a: ("grey",) if a["kind"] == "rotary" else ("impregnated", "silver_wood"),
          outline=lambda a: disc(a.w / 2 + .1) if a["kind"] == "rotary" else oblong(a.w, a.d)),
    Thing("pot", "Flower pot", _pot, (.40, .40, .36), least=(.15, .15, .14), most=(.80, .80, .90), step=.05, choices={"style": ("round", "bowl", "square", "barrel", "tall"), "planted": ("yes", "no")}, forms=5, group="middle", on="any",
          fits=lambda a: {**a, "size": (a["size"][0], a["size"][0], a["size"][2])}, colours=lambda a: {"barrel": ("oak", "brown"), "tall": ("light_grey", "anthracite", "grey"), "square": ("anthracite", "light_grey", "white", "taupe")}.get(a["style"], ("terracotta", "terracotta", "navy", "sage", "cream")),
          at_wall="may", outline=lambda a: oblong(a.w, a.d) if a["style"] == "square" else disc(a.w / 2), tall=lambda a: round(a.h + (.20 if a["planted"] == "yes" else .0), 2)),
    Thing("raised_bed", "Raised bed", _raised_bed, (2.0, 1.0, .40), least=(1.0, .6, .20), most=(4.0, 1.6, .80), step=.2, choices={"style": ("wood", "sleepers", "corten"), "planted": ("yes", "no")}, forms=4, group="large",
          colours=lambda a: ("brown", "silver_wood", "walnut") if a["style"] == "sleepers" else WOODS, on="grass",
          tall=lambda a: round(a.h + (.02 if a["planted"] == "no" else 1.05 if any((r + a.form) % 4 == 2 for r in range(max(2, round((a.d - {"wood": .08, "sleepers": .4, "corten": .02}[a["style"]]) / .28)))) else .22), 2)),
    Thing("compost_bin", "Compost bin", _compost, (1.0, 1.0, .9), least=(.7, .7, .8), most=(3.0, 1.2, 1.2), choices={"style": ("slats", "bin")}, colours=WOODS, on="soil", group="large",
          fits=lambda a: {**a, "size": (min(a["size"][0], .8),) * 2 + (a["size"][2],)} if a["style"] == "bin" else a, outline=lambda a: disc(a.w / 2 + .01) if a["style"] == "bin" else oblong(a.w + .02, a.d + .04)),
    Thing("water_butt", "Water butt", _water_butt, (.60, .60, 1.15), least=(.5, .5, .9), most=(.8, .8, 1.4), choices={"style": ("round", "barrel", "flat"), "stand": ("yes", "no"), "pipe": ("yes", "no")},
          fits=lambda a: {**a, "size": (max(.75, a["size"][0]), .35, a["size"][2])} if a["style"] == "flat" else {**a, "size": (min(a["size"][0], .75),) * 2 + (a["size"][2],)},
          colours=lambda a: ("oak", "brown") if a["style"] == "barrel" else ("dark_green", "anthracite", "terracotta"), at_wall="back",
          outline=lambda a: oblong(a.w, a.d + .08, 0, -.04), tall=lambda a: 2.4 if a["pipe"] == "yes" else a.h),
    Thing("hose_reel", "Garden hose", _hose_reel, (.50, .60, .95), choices={"style": ("cart", "wall", "loose")}, forms=2, colours=("grey",), at_wall=lambda a: "hang" if a["style"] == "wall" else "free",
          fits=lambda a: {**a, "size": {"cart": (.60, .62, .95), "wall": (.48, .24, 1.2), "loose": (1.5, .8, .1)}[a["style"]]},
          outline=lambda a: oblong(.95, .62, .10, 0) if a["style"] == "cart" else oblong(a.w, a.d) if a["style"] != "loose" else oblong(1.3, .85, .18, 0), tall=lambda a: {"cart": .94, "wall": 1.19, "loose": .06}[a["style"]]),
    Thing("wheelbarrow", "Wheelbarrow", _wheelbarrow, (.66, 1.55, .64), choices={"tray": ("metal", "plastic"), "load": ("no", "soil", "leaves")}, colours=("green", "red", "grey", "black", "blue"),
          tall=lambda a: .65 if a["load"] == "no" else .80),
    Thing("mower", "Lawn mower", _mower, (.55, 1.4, 1.05), choices={"kind": ("petrol", "electric", "push", "robot")}, colours=("red", "green", "orange", "yellow"), on="grass",
          fits=lambda a: {**a, "size": {"petrol": (.56, 1.4, 1.04), "electric": (.50, 1.4, 1.04), "push": (.45, 1.05, 1.0), "robot": (.46, .75, .28)}[a["kind"]]},
          outline=lambda a: oblong(a.w, a.d, 0, {"push": .34, "robot": .02}.get(a["kind"], .17))),
    Thing("tool", "Garden tool", _tool, (.44, .45, 1.6), choices={"kind": ("spade", "rake", "broom", "fork", "hoe", "leaf_rake"), "pose": ("lean", "lie")}, forms=2, group="small", colours=("pine", "oak", "silver_wood"),
          at_wall=lambda a: "lean" if a["pose"] == "lean" else "free",
          fits=lambda a: {**a, "size": ({"spade": .20, "fork": .20, "rake": .38, "broom": .44, "hoe": .18, "leaf_rake": .46}[a["kind"]], .55 if a["pose"] == "lean" else 1.7, {"spade": 1.15, "fork": 1.12, "rake": 1.65, "broom": 1.45, "hoe": 1.55, "leaf_rake": 1.55}[a["kind"]])},
          tall=lambda a: round(a.h * .97, 2) if a["pose"] == "lean" else .15),
    Thing("ladder", "Ladder", _ladder, (.42, 1.0, 3.0), least=(.42, 1.0, 1.0), most=(.42, 1.0, 6.0), step=.2, choices={"style": ("alu", "wood", "steps"), "pose": ("lean", "lie")}, colours=("silver_wood", "pine"),
          fits=lambda a: {**a, "pose": "lean" if a["style"] == "steps" else a["pose"],
                          "size": (.50, round(min(a["size"][2], 2.0) * .40 + .1, 2), min(a["size"][2], 2.0)) if a["style"] == "steps" else (a["size"][2], .16, a["size"][2]) if a["pose"] == "lie" else (.42, round(a["size"][2] * .27 + .08, 2), a["size"][2])},
          at_wall=lambda a: "free" if a["style"] == "steps" else "back" if a["pose"] == "lie" else "lean", tall=lambda a: a.h + .02 if a["style"] == "steps" else .42 if a["pose"] == "lie" else round(a.h * .97, 2)),
    Thing("garden_lamp", "Garden lamp", _lamp, (.20, .20, .60), least=(.1, .1, .2), most=(.5, .5, 1.2), choices={"style": ("post", "solar", "ball", "lantern"), "light": ("off", "on")}, group="small", colours=("anthracite", "black", "white"),
          fits=lambda a: {**a, "size": {"post": (.10, .10, a["size"][2]), "solar": (.14, .14, min(a["size"][2], .5)), "ball": (min(a["size"][2], .5),) * 3, "lantern": (.18, .18, min(max(a["size"][2], .3), .5))}[a["style"]]},
          tall=lambda a: a.h + (.07 if a["style"] == "lantern" else 0)),
    Thing("bird_house", "Bird house", _bird_house, (.70, .70, 1.65), choices={"kind": ("table", "box"), "pole": ("no", "yes")}, group="small", forms=2, colours=("larch", "silver_wood", "pine"),
          fits=lambda a: {**a, "size": (.70, .70, 1.65) if a["kind"] == "table" else (.22, .26, 2.2 if a["pole"] == "yes" else 2.55)}, at_wall=lambda a: "hang" if a["kind"] == "box" and a["pole"] == "no" else "free"),
    Thing("gnome", "Garden gnome", _gnome, (.20, .20, .40), least=(.12, .12, .25), most=(.35, .35, .70), step=.05, forms=8, group="small", colours=("blue", "green", "red", "brown", "yellow"),
          fits=lambda a: {**a, "size": (round(a["size"][2] * .5, 2),) * 2 + (a["size"][2],)}),
    Thing("ornament", "Garden ornament", _ornament, (.5, .5, .5), least=(.2, .2, .2), most=(1.0, 1.0, 1.2), choices={"kind": ("birdbath", "hare", "ball", "sundial", "windmill", "fountain")}, forms=3, group="small", colours=("light_grey",),
          fits=lambda a: {**a, "size": {"birdbath": (.5, .5, .69), "sundial": (.32, .32, .94), "ball": (min(a["size"][2], .8),) * 3, "windmill": (.28, .10, min(max(a["size"][2], .5), 1.0)), "fountain": (1.0, 1.0, .48), "hare": (.2, .2, min(a["size"][2], .6))}[a["kind"]]}),
    Thing("dog_house", "Dog house", _dog_house, (.8, 1.0, .95), least=(.6, .7, .75), most=(1.0, 1.3, 1.1), choices={"finish": ("stained", "painted")}, forms=2,
          colours=lambda a: ("dark_green", "red", "light_blue", "cream") if a["finish"] == "painted" else WOODS, outline=lambda a: oblong(a.w + .14, a.d + .18) if not a.form else oblong(a.w + .36, a.d + .30, .10, -.06),
          free=lambda a: [oblong(.8, .8, 0, -a.d / 2 - .4)], tall=lambda a: round(a.h * .66 + a.h * .34 * .86 + .10, 2)),
)
