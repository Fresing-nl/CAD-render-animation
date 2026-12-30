"""What children leave in a garden (task 1015c): trampoline, swing, slide, sandpit, paddling pool, goal, scooter, balance bike, tricycle,
pedal car, balls, bucket and spade, chalk, see-saw, tree house."""
from __future__ import annotations

import itertools
import math

import numpy as np

from .base import Draw, Thing, disc, oblong

BRIGHT = ("red", "blue", "yellow", "lime", "orange", "teal", "pink")


def _trampoline(d: Draw, a):
    R, h = a.w / 2, .76 if a.w > 2.6 else .62
    n = d.n(72, 40, 10)
    q = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ring = np.stack([R * .97 * np.cos(q), R * .97 * np.sin(q), np.full(n, h)], 1)
    d.tube("zinc", ring, .024, closed=True, n=d.n(12, 7, 3))
    d.turned("net#17181a", [(0, h - .015), (R * .80, h - .008)], n=n) if d.close else d.turned("cloth#141517", [(0, h - .015), (R * .80, h - .008), (R * .80, h - .012), (0, h - .02)], n=n)
    d.turned("canvas", [(R * .79, h + .010), (R * .88, h + .034), (R * .985, h + .030), (R * 1.0, h - .015), (R * .985, h - .012), (R * .8, h + .001)], n=n, angle=50)
    if d.close:                                                      # springs
        for t in np.linspace(0, 2 * math.pi, int(R * 40), endpoint=False):
            c, s = math.cos(t), math.sin(t)
            d.stick("zinc", (R * .80 * c, R * .80 * s, h - .02), (R * .95 * c, R * .95 * s, h - .01), .009, n=6)
    legs = 4 if a.w > 2.6 else 3
    for i in range(legs):                                            # each leg a U on the ground
        t = 2 * math.pi * (i + .5) / legs
        w = .55 * R
        c, s = np.array([math.cos(t), math.sin(t), 0]), np.array([-math.sin(t), math.cos(t), 0])
        for k in (-1, 1):
            p = c * R * .80 + s * k * w
            top = p / np.linalg.norm(p) * R * .97
            d.stick("zinc", (*p[:2], .02), (*top[:2], h), .021)
        d.stick("zinc", (c * R * .80 - s * w) + (0, 0, .02), (c * R * .80 + s * w) + (0, 0, .02), .021)
    if a["net"] == "yes":
        m = 2 * legs
        H = h + 1.75
        for i in range(m):
            t = 2 * math.pi * (i + .25) / m
            r = R * 1.03
            p = np.array([r * math.cos(t), r * math.sin(t), 0])
            d.stick("zinc", p + (0, 0, .30), p + (0, 0, h + .1), .019)
            d.tube("canvas#1d1f21", [p + (0, 0, h + .1), p + (0, 0, H - .1), p * .985 + (0, 0, H)], .026, n=d.n(12, 7, 3))
            d.ball("plastic" if not d.far else "plastic#1d1f21", .032, p * .985 + (0, 0, H))
        gap = .42 / R
        t = np.linspace(-math.pi / 2 + gap * .5, 1.5 * math.pi - gap * .5, d.n(97, 49, 9))
        z = np.linspace(h, H - .03, 5)
        # between two posts the net hangs in a little
        sag = np.abs(np.sin((t - .25 * 2 * math.pi / m) * m / 2)) * .030
        P = np.stack([np.stack([(R * .985 - sag * (1 - ((q - h) / (H - h)) ** 2) * R * .5) * np.cos(t), (R * .985 - sag * (1 - ((q - h) / (H - h)) ** 2) * R * .5) * np.sin(t), np.full(len(t), q)], 1) for q in z], 1)
        d.grid("net#20242a", P)
        d.tube("canvas#1d1f21", np.stack([R * .985 * np.cos(t), R * .985 * np.sin(t), np.full(len(t), H - .03)], 1), .011, n=4)
        for k in (-1, 1):
            x = R * .985 * math.sin(gap / 2) * k
            d.stick("canvas", (x, -R * .985, h), (x, -R * .985, H - .03), .010)
    if a["ladder"] == "yes":
        for x in (-.20, .20):
            d.stick("zinc", (x, -R - .32, 0), (x, -R * .98, h + .02), .014)
        for i in range(2):
            f = (i + 1) / 3
            d.box("zinc", (.40, .075, .02), (0, -R - .32 + .34 * f, h * f))


def _swing(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    steel = a["frame"] == "steel"
    look = "paint" if steel else "wood"
    r = .030 if steel else .050
    d.stick(look, (-w / 2, 0, h - r), (w / 2, 0, h - r), r * 1.15)
    for x in (-w / 2 + .10, w / 2 - .10):
        s = math.copysign(1, x)
        for y in (-1, 1):
            d.stick(look, (x + s * .06, y * dep / 2, 0), (x - s * .02, y * .05, h - r), r)
        d.stick(look, (x + s * .035, -dep / 2 * .62, h * .40), (x + s * .035, dep / 2 * .62, h * .40), r * .75)
    n = {"one": 1, "two": 2, "three": 3}[a["seats"]]
    for i in range(n):
        x = (i - (n - 1) / 2) * (w - .5) / max(n, 1) if n > 1 else 0.0
        push = d.rnd.uniform(-7, 7) if d.close or not d.far else 0
        with d.at((x, 0, h - 2 * r), rx=push):
            L = h - 2 * r - .42
            kind = ("seat", "seat", "bar")[i] if n > 1 else "seat"
            for q in (-.21, .21):
                d.stick("zinc", (q, 0, .02), (q, 0, -.05), .008)
                if d.close:
                    for j in range(int(L / .5 / .026)):
                        with d.at((q, 0, -.06 - j * .026), rz=90 * (j % 2)):
                            d.tube("zinc", [(.007 * math.cos(t), 0, .017 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]], .0026, closed=True, n=5)
                    d.stick("cloth#c9b27c", (q, 0, -.05 - L * .5), (q, 0, -L), .006)
                else:
                    d.stick("cloth#c9b27c", (q, 0, -.04), (q, 0, -L), .006)
            if kind == "bar":
                d.stick("wood#c59a62", (-.26, 0, -L * .72), (.26, 0, -L * .72), .016)
            else:
                c = ("#c2281c", "#2458a0", "#d9a516")[(i + a.form) % 3]
                d.bent("plastic" + c, .43, [(-.085, -L + .012), (-.07, -L - .004), (0, -L - .010), (.07, -L - .004), (.085, -L + .012)], thick=.022)


def _slide(d: Draw, a):
    L, h, w = a.d, a.h, .46
    top, end = L / 2 - .62, -L / 2
    t = np.linspace(0, 1, d.n(41, 21, 4))
    y = top + (end - top) * t
    pz = h - .30
    z = pz * (1 - t) ** 1.15 * (1 + .12 * np.sin(t * math.pi * 2)) + .16
    sec = [(-.25, .13), (-.245, .15), (-.225, .15), (-.215, .13), (-.19, .02), (-.15, 0), (.15, 0), (.19, .02), (.215, .13), (.225, .15), (.245, .15), (.25, .13)]
    P = np.stack([np.stack([np.full(len(t), x), y, z + q], 1) for x, q in sec])
    d.grid("plastic", P, .006, angle=50)
    frame = "plastic#2d59a5" if a.form else "zinc"
    pz += .16
    d.stand("plastic#e2e0d8" if a.form else "wood#b08a58", (w, .42, .035), (0, top + .22, pz - .03))
    for x in (-w / 2 - .01, w / 2 + .01):
        d.stick(frame, (x, top + .04, 0), (x, top + .04, pz), .019)
        d.stick(frame, (x, L / 2, 0), (x, top + .42, pz), .019)
        d.tube(frame, [(x, top + .42, pz), (x, top + .40, h - .06), (x, top + .30, h), (x, top + .10, h - .05), (x, top - .10, pz + .15)], .017, spline=4)
    n = max(3, round(pz / .24))
    for i in range(1, n):
        f = i / n
        d.box("plastic#e2e0d8" if a.form else "wood#b08a58", (w, .075, .028), (0, L / 2 + (top + .42 - L / 2) * f, pz * f))
    d.stick(frame, (-w / 2, top - L * .25, .02), (w / 2, top - L * .25, .02), .015)
    for x in (-w / 2, w / 2):
        i = int(np.argmin(np.abs(y - (top - L * .25))))
        d.stick(frame, (x, y[i], .02), (x * .92, y[i], z[i] + .06), .015)


def _sandpit(d: Draw, a):
    w, dep = a.w, a.d
    if a["style"] == "shell":
        r = w / 2
        n = d.n(96, 48, 10)
        d.turned("plastic", [(0, .012), (r * .72, .012), (r * .86, .12), (r * .90, .20), (r * .99, .20), (r, .185), (r * .96, .17), (r * .88, .02), (r * .74, 0), (0, 0)], n=n, angle=40)
        d.heap("sand#cdb27c", r * 1.62, r * 1.62, .13, (0, 0, .05), steep=.35, rough=.5)
        if a["lid"] == "beside" and not d.far:
            with d.at((r + .32, r * .25, .06), ry=-72):
                d.turned("plastic", [(0, .11), (r * .6, .09), (r * .95, .02), (r, 0), (r * .96, 0), (r * .6, .07), (0, .09)], n=n, angle=50)
    else:
        b = .16
        for s in (-1, 1):
            d.stand("wood", (w, .045, .24), (0, s * (dep / 2 - .023), 0))
            d.stand("wood", (.045, dep - .09, .24), (s * (w / 2 - .023), 0, 0))
        for sx in (-1, 1):
            for sy in (-1, 1):
                d.plate("wood", [(0, 0), (.38, 0), (0, .38)], .026,
                        (sx * -w / 2, sy * -dep / 2, .25), rz={(1, 1): 0, (-1, 1): 90, (-1, -1): 180, (1, -1): 270}[sx, sy])
        for s in (-1, 1):
            d.stand("wood", (w - .76, b, .026), (0, s * (dep / 2 - b / 2 + .01), .24))
        d.heap("sand#cdb27c", (w - .1) * 1.05, (dep - .1) * 1.05, .10, (0, 0, .09), steep=.28, rough=.7)
        d.stand("sand#c4a872", (w - .09, dep - .09, .10), (0, 0, 0))
        if a["lid"] == "beside" and not d.far:
            with d.at((0, dep / 2 + .10, .035), rx=-88):
                for i in range(6):
                    d.stand("wood", (w - .02, .02, dep / 6 - .01), (0, 0, i * dep / 6), along=0)
                for x in (-w * .3, w * .3):
                    d.stand("wood", (.07, .025, dep - .05), (x, .022, .02))
    if a["toys"] == "yes" and not d.far:
        _bucket(d, a, (w * .18, -dep * .12, .16), "#c2281c", True)
        with d.at((-w * .16, dep * .06, .17), rz=40):
            _spade(d, "#2458a0")
        for i in range(3):                                           # turned out of the bucket
            d.turned("sand#bfa069", [(0, 0), (.095, 0), (.072, .13), (0, .135)], (-w * .10 + .21 * i, -dep * .24 + .04 * i, .12))


def _bucket(d: Draw, a, at=(0, 0, 0), colour="", tipped=False):
    with d.at(at, rx=84 if tipped else 0, rz=35 if tipped else 0):
        with d.at((0, 0, 0 if not tipped else -.02)):
            d.turned("plastic" + colour, [(0, 0), (.070, 0), (.092, .17), (.099, .17), (.099, .18), (.088, .18), (.066, .01), (0, .01)])
            d.tube("plastic#eeeae0", [(-.095, 0, .165), (-.085, .05, .10 if not tipped else .20), (0, .085, .06 if not tipped else .245), (.085, .05, .10 if not tipped else .20), (.095, 0, .165)], .0035, spline=4)


def _spade(d: Draw, colour=""):
    d.stick("plastic" + colour, (0, .04, .018), (0, .30, .03), .009)
    d.box("plastic" + colour, (.075, .018, .018), (0, .30, .03), r=.008)
    d.plate("plastic" + colour, [(-.045, .05), (-.05, -.05), (-.02, -.09), (.02, -.09), (.05, -.05), (.045, .05)], .005, (0, 0, .012))


def _bucket_spade(d: Draw, a):
    _bucket(d, a, (-.10, .02, 0 if a["lies"] == "no" else .095), "", a["lies"] == "yes")
    with d.at((.12, -.06, 0), rz=25):
        _spade(d, ("#d9a516", "#2458a0", "#3f8a3a")[a.form])
    if a.form != 1:
        d.turned("plastic" + ("#3f8a3a", "", "#d9a516")[a.form], [(0, 0), (.05, 0), (.052, .008), (.046, .035), (.02, .042), (0, .042)], (.20, .10, 0), n=d.n(12, 12, 5))       # a mould


def _paddling_pool(d: Draw, a):
    r = a.w / 2
    n = d.n(96, 44, 12)
    q = np.linspace(0, 2 * math.pi, n, endpoint=False)
    tones = ("#3f8fc4", "#f0efe9", "#e8b52c") if a.form == 0 else ("#e06a8d", "#f0efe9", "#7cc0d8")
    k, R = 3, .070
    for i in range(k):                                               # three blown-up rings, a little uneven
        rr = r - R - .006 * i + .006 * np.sin(5 * q + i)
        z = R * .92 + i * R * 1.62 + .004 * np.sin(3 * q + i * 2)
        d.tube("plastic" + tones[i], np.stack([rr * np.cos(q), rr * np.sin(q), z], 1), R, closed=True, n=d.n(20, 10, 3))
    d.turned("plastic#5aa7d0", [(0, .008), (r - R * 1.7, .008), (r - R * 1.7, 0), (0, 0)], n=n)
    if a["water"] == "yes":
        d.turned("water", [(0, .17), (r - R * 1.15, .17)], n=n)
        if not d.far:
            d.ball("plastic#d8261c", .07, (r * .3, r * .2, .20))
            _duck(d, (-r * .35, -r * .15, .165))
    elif not d.far:
        d.leaves("leaf#7a5a2c", [(d.rnd.uniform(-.5, .5) * r, d.rnd.uniform(-.5, .5) * r, .015) for _ in range(9)], .06)


def _duck(d: Draw, at):
    with d.at(at, rz=60):
        d.tube("plastic#e8b21a", [(-.05, 0, .045), (-.03, 0, .025), (.01, 0, .025), (.035, 0, .035)], [.006, .028, .032, .012], spline=3)
        d.ball("plastic#e8b21a", .022, (.028, 0, .068), n=12)
        d.stick("plastic#d3631a", (.045, 0, .066), (.062, 0, .064), .008, .003)


def _goal(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    r = .030 if w > 2 else .020
    y0, y1 = -dep / 2 + r, dep / 2 - r
    look = "plastic#e9e8e3" if a.form else "paint#e9e8e3"
    for x in (-w / 2 + r, w / 2 - r):
        d.tube(look, [(x, y1, r), (x, y0, r), (x, y0, h - r)], r, n=d.n(16, 9, 4))
        d.tube(look, [(x, y0, h - r), (x, y0 + dep * .30, h - r), (x, y1, r)], r * .7, n=d.n(14, 7, 3))
    d.stick(look, (-w / 2 + r, y0, h - r), (w / 2 - r, y0, h - r), r)
    d.stick(look, (-w / 2 + r, y1, r), (w / 2 - r, y1, r), r * .8)
    n = d.n(17, 9, 2)
    s = np.linspace(0, 1, n)
    x = np.linspace(-w / 2 + r, w / 2 - r, d.n(25, 13, 2))
    prof = [(y0, h - r), (y0 + dep * .30, h - r), (y1, r)]
    c = np.interp(s, [0, .25, 1], [0, 1, 2])
    py, pz = np.interp(c, [0, 1, 2], [p[0] for p in prof]), np.interp(c, [0, 1, 2], [p[1] for p in prof])
    sag = np.sin(np.pi * (x - x[0]) / (x[-1] - x[0]))
    P = np.stack([np.stack([np.full(n, q), py - .05 * k * np.sin(np.pi * s), pz - .06 * k * np.sin(np.pi * s)], 1) for q, k in zip(x, sag)])
    d.grid("net#e4e2da", P)
    for q in (-w / 2 + r, w / 2 - r):
        V = [(q, y0, r), (q, y1, r), (q, y0 + dep * .30, h - r), (q, y0, h - r)]
        d.put("net#e4e2da", V, [(1, 0, 0)] * 4, [(0, 1, 2), (0, 2, 3)], [(v[1], v[2], 0) for v in V])


BALLS = {"football": .11, "beach": .19, "small": .035, "basket": .12, "rubber": .09}


def _ball(d: Draw, a):
    r = BALLS[a["kind"]]
    with d.at((0, 0, r), rx=a.rnd.uniform(0, 360), rz=a.rnd.uniform(0, 360)):
        if a["kind"] == "football" and not d.far:                    # twelve dark patches on white
            d.ball("leather#eceae3", r, n=d.n(48, 24))
            g = (1 + 5 ** .5) / 2
            for v in [(0, s, t * g) for s in (-1, 1) for t in (-1, 1)]:
                for k in range(3):
                    p = np.roll(np.array(v, float), k)
                    p /= np.linalg.norm(p)
                    x = np.cross(p, (.3, .5, .81))
                    x /= np.linalg.norm(x)
                    with d.at(R=np.stack([x, np.cross(p, x), p], 1)):
                        d.turned("leather#17181a", [(r * .34, r * .944), (r * .18, r * .992), (0, r * 1.007)], n=5, angle=60)
        elif a["kind"] == "beach" and not d.far:
            m = d.n(14, 8)
            lat = np.linspace(-math.pi / 2, math.pi / 2, m + 1)
            for i in range(6):
                lon = np.linspace(i * math.pi / 3, (i + 1) * math.pi / 3, d.n(9, 5))
                P = np.stack([np.stack([r * np.cos(lat) * math.cos(t), r * np.cos(lat) * math.sin(t), r * np.sin(lat)], 1) for t in lon])
                d.grid("plastic" + ("#d8261c", "#efeee8", "#e8b21a", "#efeee8", "#2a62ad", "#efeee8")[i], P, angle=80)
        else:
            d.ball("plastic#c2621f" if a["kind"] == "basket" else "plastic", r, n=d.n(40, 18, 6))
            if a["kind"] == "basket" and not d.far:
                for rx, ry in ((0, 0), (90, 0), (0, 90)):
                    with d.at(rx=rx, ry=ry):
                        q = np.linspace(0, 2 * math.pi, 33)[:-1]
                        d.tube("plastic#17181a", np.stack([r * np.cos(q), r * np.sin(q), 0 * q], 1), .0018, closed=True, n=4)


def _small_wheel(d: Draw, r, at, w=.035, hub="plastic#e4e2da"):
    d.wheel(r, at, "y", w, "rubber", hub, .60)




def _scooter(d: Draw, a):
    lie = a["pose"] == "lie"
    with d.laid(80) if lie else d.at():
        with d.at():
            r = .06
            _small_wheel(d, r, (-.28, 0, r), .028, "plastic")
            three = a["wheels"] == "three"
            for y in ((-.075, .075) if three else (0,)):
                _small_wheel(d, r, (.30, y, r), .028, "plastic")
            if three:
                d.stick("alu", (.30, -.075, r), (.30, .075, r), .007)
            d.box("plastic#26282b" if three else "alu", (.42, .115, .022), (-.04, 0, .085), r=.008)
            d.box("felt#1f2022", (.34, .09, .002), (-.05, 0, .0975))
            d.tube("alu" if not three else "plastic#26282b", [(.16, 0, .085), (.25, 0, .10), (.285, 0, .16)], .016)
            top = (.215, 0, .72 if three else .84)
            d.stick("alu", (.30, 0, .13), top, .015)
            d.stick("plastic", (.289, 0, .20), (.262, 0, .42), .020)
            d.stick("alu", (top[0], -.17, top[2]), (top[0], .17, top[2]), .010)
            for s in (-1, 1):
                d.stick("rubber" if three else "plastic", (top[0], s * .09, top[2]), (top[0], s * .185, top[2]), .015)
            d.bent("steel", .045, [(0, 0), (.05, .02), (.10, .015)], thick=.003, at=(-.33, 0, .115)) if d.close else None


def _balance_bike(d: Draw, a):
    lie = a["pose"] == "lie"
    r = .150
    with d.laid(80) if lie else d.at():
        for x in (-.27, .27):
            d.wheel(r, (x, 0, r), "y", .042, "rubber", "plastic#e4e2da" if a.form else "wood#c59a62", .74)
        if a.form == 0:                                              # of plywood
            d.plate("wood#cfa66c", [(-.29, .13), (-.10, .36), (-.06, .40), (.17, .44), (.24, .40), (.21, .32), (-.02, .28), (-.23, .12)], .018, (0, -.030, 0), "front", bevel=.003)
            d.plate("wood#cfa66c", [(-.29, .13), (-.10, .36), (-.06, .40), (.17, .44), (.24, .40), (.21, .32), (-.02, .28), (-.23, .12)], .018, (0, .030, 0), "front", bevel=.003)
        else:
            d.tube("paint", [(-.27, 0, r), (-.10, 0, .27), (.10, 0, .36), (.205, 0, .44)], .017, spline=3)
        for s in (-1, 1):
            d.stick("paint", (.27, s * .034, r), (.215, s * .030, .40), .009)
        d.stick("paint", (.225, 0, .36), (.185, 0, .54), .014)
        d.tube("paint", [(.185, -.19, .56), (.19, -.08, .54), (.19, .08, .54), (.185, .19, .56)], .010, spline=2)
        for s in (-1, 1):
            d.stick("rubber", (.1865, s * .12, .551), (.185, s * .20, .562), .015)
        d.stick("steel", (-.12, 0, .28), (-.13, 0, .39), .011)
        d.soft("leather#1c1d1f", (.21, .11, .055), (-.12, 0, .405), r=.026)


def _tricycle(d: Draw, a):
    r, rb = .135, .095
    d.wheel(r, (.27, 0, r), "y", .040, "rubber", "plastic#eceae3", .66)
    for s in (-1, 1):
        d.wheel(rb, (-.25, s * .19, rb), "y", .036, "rubber", "plastic#eceae3", .62)
    d.stick("steel", (-.25, -.19, rb), (-.25, .19, rb), .008)
    d.tube("paint", [(.205, 0, .37), (.10, 0, .24), (-.10, 0, .19), (-.25, 0, .12)], .018, spline=3)
    for s in (-1, 1):
        d.stick("paint", (.27, s * .032, r), (.215, s * .026, .32), .009)
        d.stick("rubber", (.17, s * .13, .515), (.155, s * .20, .52), .014)
        d.stick("steel", (.27, s * .03, r), (.27 + s * .055, s * .05, r + s * .03), .006)
        d.box("plastic#26282b", (.075, .05, .018), (.27 + s * .055, s * .085, r + s * .03))
    d.tube("chrome", [(.155, -.20, .52), (.185, -.08, .50), (.185, .08, .50), (.155, .20, .52)], .009, spline=2)
    d.stick("chrome", (.225, 0, .30), (.185, 0, .50), .013)
    d.soft("plastic#26282b", (.20, .17, .04), (-.10, 0, .285), r=.018)
    d.stick("steel", (-.08, 0, .19), (-.09, 0, .28), .012)
    if a.form:                                                       # a tray at the back and a parent's bar
        d.box("plastic", (.17, .28, .012), (-.29, 0, .20))
        for s in (-1, 1):
            d.box("plastic", (.17, .010, .07), (-.29, s * .14, .235))
        d.box("plastic", (.010, .28, .07), (-.375, 0, .235))
        d.stick("chrome", (-.21, 0, .19), (-.46, 0, .86), .011)
        d.stick("rubber", (-.46, -.12, .86), (-.46, .12, .86), .014)


def _pedal_car(d: Draw, a):
    r = .135
    for x in (-.31, .31):
        for s in (-1, 1):
            d.wheel(r, (x, s * .23, r), "y", .065, "rubber", "plastic#eceae3" if a.form == 0 else "plastic", .58)
        d.stick("steel", (x, -.22, r), (x, .22, r), .009)
    if a.form == 0:                                                  # an old racing car of sheet metal
        q = [(-.50, .05, .22), (-.46, .11, .23), (-.30, .16, .25), (-.10, .175, .26), (.10, .17, .255), (.32, .14, .245), (.47, .095, .235), (.52, .06, .23)]
        n = d.n(28, 16, 6)
        t = np.linspace(0, 2 * math.pi, n)
        P = np.stack([np.stack([np.full(n, x), w * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .7, z + .115 * (w / .17) ** .5 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .7], 1) for x, w, z in q])
        d.grid("paint", P, angle=60)
        for x, s in ((-.50, -1), (.52, 1)):
            d.ball("paint" if s < 0 else "chrome", .062, (x - s * .01, 0, .225), n=16)
        d.turned("leather#1b1c1e", [(0, 0), (.13, 0), (.14, .02), (.12, .03), (0, .008)], (-.12, 0, .36))
        d.soft("leather#6a2c20", (.05, .22, .19), (-.25, 0, .42), r=.024, ry=-12)
        d.tube("chrome", [(.11, .09 * math.cos(u) - 0, .46 + .09 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 17)[:-1]], .008, closed=True)
        d.stick("chrome", (.20, 0, .34), (.11, 0, .46), .009)
    else:                                                            # a go-cart of tubes
        for s in (-1, 1):
            d.tube("paint", [(-.36, s * .13, .17), (-.05, s * .15, .15), (.30, s * .12, .17), (.44, s * .05, .20)], .016, spline=2)
        d.soft("plastic#232528", (.24, .28, .05), (-.16, 0, .22), r=.022)
        d.soft("plastic#232528", (.05, .28, .24), (-.29, 0, .35), r=.022, ry=-14)
        d.box("plastic", (.20, .28, .02), (.38, 0, .29), ry=16, r=.006)
        d.stick("paint", (.24, 0, .18), (.10, 0, .44), .012)
        d.tube("rubber", [(.10 - .02 * math.sin(u), .10 * math.cos(u), .44 + .09 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 17)[:-1]], .012, closed=True)


def _chalk(d: Draw, a):
    """Drawings on the paving: a hopscotch, or a sun, a house and a flower."""
    r, w, dep = a.rnd, a.w, a.d
    c = ("#f1efe8", "#eaa7bd", "#f2dc7c", "#9fd0ea", "#b6dc9c")
    lines = itertools.count()

    def line(pts, colour, t=.022):
        P = np.array([(x + r.uniform(-.006, .006), y + r.uniform(-.006, .006)) for x, y in pts], float)
        if d.far:
            P = P[[0, len(P) // 2, -1]]
        q = np.gradient(P, axis=0)
        q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
        n = np.stack([-q[:, 1], q[:, 0]], 1) * t / 2
        z = (.0015 + next(lines) * .00006 + np.linspace(0, .00003, len(P)))[:, None]    # one over the other where they cross
        V = np.stack([np.concatenate([P + n, z], 1), np.concatenate([P - n, z], 1)])
        d.grid("chalk" + colour, V)

    def seg(a0, b0, colour):
        k = max(3, int(math.dist(a0, b0) / .07))
        line([(a0[0] + (b0[0] - a0[0]) * i / k, a0[1] + (b0[1] - a0[1]) * i / k) for i in range(k + 1)], colour)
    if a["drawing"] == "hopscotch":
        s = min(w / 2, dep / 8.4) * .98
        y = -dep / 2 + .02
        for i, two in enumerate((0, 0, 0, 1, 0, 1, 0)):
            q = c[i % 5]
            for x in ((-s, 0) if two else (-s / 2,)):
                for p0, p1 in (((x, y), (x + s, y)), ((x + s, y), (x + s, y + s)), ((x + s, y + s), (x, y + s)), ((x, y + s), (x, y))):
                    seg(p0, p1, q)
                m = x + s / 2
                n = (i * 7 + int(x * 10)) % 3
                line([(m - .05 + .09 * u, y + s * (.3 + .4 * abs(math.sin((u + n) * 4)))) for u in np.linspace(0, 1, 9)], c[0])
            y += s
        line([(s * math.cos(t), y + s * .9 * math.sin(t)) for t in np.linspace(0, math.pi, 21)], c[2])
        return
    k = min(w, dep)
    line([(-w * .28 + k * .11 * math.cos(t), dep * .28 + k * .11 * math.sin(t)) for t in np.linspace(0, 6.4, 25)], c[2])
    for i in range(9):
        t = i * .7
        seg((-w * .28 + k * .14 * math.cos(t), dep * .28 + k * .14 * math.sin(t)), (-w * .28 + k * .21 * math.cos(t), dep * .28 + k * .21 * math.sin(t)), c[2])
    x0, x1, y0, y1 = w * .02, w * .36, -dep * .32, dep * .02
    for p0, p1 in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)), ((x0, y1), ((x0 + x1) / 2, y1 + k * .2)), (((x0 + x1) / 2, y1 + k * .2), (x1, y1))):
        seg(p0, p1, c[1])
    seg((x0 + (x1 - x0) * .4, y0), (x0 + (x1 - x0) * .4, y0 + k * .17), c[0]), seg((x0 + (x1 - x0) * .65, y0), (x0 + (x1 - x0) * .65, y0 + k * .17), c[0])
    fx = -w * .22
    seg((fx, -dep * .4), (fx + .02, -dep * .12), c[4])
    for i in range(5):
        t = i * 1.257
        line([(fx + .02 + k * .06 * math.cos(t) + k * .045 * math.cos(u), -dep * .08 + k * .06 * math.sin(t) + k * .045 * math.sin(u)) for u in np.linspace(0, 6.3, 11)], c[3])
    if not d.far:
        for i in range(4):
            with d.at((w * .42 - .03 * i, dep * .32 + .05 * (i % 2), .010), rz=40 * i):
                d.stick("clay" + c[i + 1], (0, 0, 0), (.06, 0, 0), .010)


def _see_saw(d: Draw, a):
    L = a.w
    d.stand("wood#8f8a58", (.30, .34, .06), (0, 0, 0))
    for s in (-1, 1):
        d.plate("wood#8f8a58", [(-.17, 0), (.17, 0), (.05, .46), (-.05, .46)], .045, (0, s * .12, .04), "front", bevel=.004)
    d.stick("steel", (0, -.16, .43), (0, .16, .43), .014)
    with d.at((0, 0, .47), ry=11):
        d.box("wood", (L, .17, .045), r=.008)
        for s in (-1, 1):
            d.soft("plastic", (.30, .20, .03), (s * (L / 2 - .19), 0, .035), r=.012)
            x = s * (L / 2 - .44)
            for y in (-.07, .07):
                d.stick("zinc", (x, y, .02), (x, y, .24), .010)
            d.stick("zinc", (x, -.14, .24), (x, .14, .24), .012)
            d.soft("rubber", (.10, .14, .06), (s * (L / 2 - .10), 0, -.05), r=.02)


def _tree_house(d: Draw, a):
    """A platform and a little house on posts, for beside or round a tree."""
    w, dep, h = a.w, a.d, a.h
    z = h - 1.95
    p = .10
    for x in (-w / 2 + p / 2, w / 2 - p / 2):
        for y in (-dep / 2 + p / 2, dep / 2 - p / 2):
            d.stand("wood", (p, p, z + .86), (x, y, 0))
            for q, rz in ((-math.copysign(1, x), 0), (-math.copysign(1, y), 90)):
                d.box("wood", (.05, .07, .7), (x + (q * .22 if not rz else 0), y + (q * .22 if rz else 0), z - .32), ry=0 if rz else -q * 45, rx=q * 45 if rz else 0)
    for y in (-dep / 2 + .12, 0, dep / 2 - .12):
        d.box("wood", (w, .06, .14), (0, y, z - .10))
    n = round(dep / .14)
    for i in range(n) if not d.far else ():
        d.box("wood", (w, dep / n - .008, .028), (0, -dep / 2 + (i + .5) * dep / n, z - .014))
    if d.far:
        d.box("wood", (w, dep, .03), (0, 0, z - .015))
    for y, x0, x1 in ((-dep / 2 + .04, -w / 2 + .75, w / 2), (dep / 2 - .04, -w / 2, w / 2)):          # the railing, with the way up at the left
        for q in (.42, .84):
            d.box("wood", (x1 - x0, .035, .08), ((x0 + x1) / 2, y, z + q))
        for x in np.arange(x0 + .1, x1 - .05, .12):
            d.box("wood", (.07, .018, .72), (x, y - .025, z + .46))
    for x in (-w / 2 + .04, w / 2 - .04):
        for q in (.42, .84):
            d.box("wood", (.035, dep, .08), (x, 0, z + q))
        for y in np.arange(-dep / 2 + .1, dep / 2 - .05, .12):
            d.box("wood", (.018, .07, .72), (x, y, z + .46))
    hw, hd = w * .62, dep * .56
    with d.at((w / 2 - hw / 2 - .08, dep / 2 - hd / 2 - .08, z)):
        from .buildings import roof
        rise = hw / 2 * .62

        def top(x):
            return 1.22 + rise * (1 - abs(x) / (hw / 2))
        roof(d, "gable", "sheet" if a.form else "shingles", hw, hd, 1.22, rise, .12, "#5a6a4c" if a.form else "#4a4441")
        for at, rz, wide, t, holes in (((0, -hd / 2, 0), 0, hw, top, [(-.28, 0, .24, 1.05)]), ((0, hd / 2, 0), 180, hw, top, []),
                                       ((-hw / 2, 0, 0), -90, hd, None, [(-.2, .5, .2, .9)]), ((hw / 2, 0, 0), 90, hd, None, [(-.2, .5, .2, .9)])):
            d.boards("wood", wide, 1.22, at, board=.15, thick=.02, up=True, holes=holes, rz=rz, top=t, gap=.010)
    x = -w / 2 + .40
    lean = z * .28
    for q in (-.19, .19):
        d.box("wood", (.045, .08, math.hypot(z + .15, lean)), (x + q, -dep / 2 - lean / 2, (z + .1) / 2), rx=-math.degrees(math.atan2(lean, z + .15)))
    m = max(3, round(z / .28))
    for i in range(1, m + 1):
        f = i / (m + .6)
        d.box("wood", (.40, .07, .03), (x, -dep / 2 - lean * (1 - f), z * f))
    if not d.far:                                                    # a rope to climb
        d.tube("cloth#bfa36c", [(w / 2 - .25, -dep / 2 - .06, z + .8), (w / 2 - .25, -dep / 2 - .16, z), (w / 2 - .27, -dep / 2 - .16, .35)], .014, spline=3)
        d.ball("cloth#bfa36c", .035, (w / 2 - .27, -dep / 2 - .16, .32), n=12)


THINGS = (
    Thing("trampoline", "Trampoline", _trampoline, (3.05, 3.05, 2.6), least=(1.4, 1.4), most=(4.3, 4.3), choices={"net": ("yes", "no"), "ladder": ("no", "yes")},
          colours=("blue", "green", "lime", "teal", "black"), on="grass", outline=lambda a: disc(a.w / 2 * 1.04), group="middle",
          fits=lambda a: {**a, "size": (a["size"][0], a["size"][0], a["size"][2])}, tall=lambda a: round((.76 if a.w > 2.6 else .62) + (1.79 if a["net"] == "yes" else .04), 2),
          free=lambda a: [disc(a.w / 2 + 1.0)]),
    Thing("swing", "Swing", _swing, (2.4, 1.7, 2.1), least=(1.6, 1.3, 1.8), most=(4.0, 2.2, 2.5), choices={"frame": ("steel", "wood"), "seats": ("one", "two", "three")}, forms=3,
          colours=lambda a: ("green", "blue", "red", "anthracite") if a["frame"] == "steel" else ("larch", "impregnated", "pine"), on="grass",
          outline=lambda a: oblong(a.w + .12, a.d + .08), free=lambda a: [oblong(a.w, 4.2 + a.d)]),
    Thing("slide", "Slide", _slide, (.56, 2.4, 1.55), least=(.56, 1.6, 1.1), most=(.56, 3.6, 2.2), forms=2, colours=("yellow", "red", "lime", "blue"), on="grass", free=lambda a: [oblong(1.0, 1.4, 0, -a.d / 2 - .7)]),
    Thing("sandpit", "Sandpit", _sandpit, (1.5, 1.5, .28), least=(.9, .9), most=(2.4, 2.4), choices={"style": ("frame", "shell"), "lid": ("away", "beside"), "toys": ("yes", "no")},
          colours=lambda a: ("green", "blue", "red") if a["style"] == "shell" else ("larch", "pine", "impregnated", "silver_wood"), on="grass",
          fits=lambda a: {**a, "size": (min(a["size"][0], 1.2),) * 2 + (a["size"][2],)} if a["style"] == "shell" else a,
          outline=lambda a: oblong(a.w + .1, a.d + .1) if a["lid"] == "away" else oblong(a.w + .1, 2 * a.d + .25, 0, a.d / 2 + .05) if a["style"] == "frame" else oblong(a.w + .6, a.d + .1, .27, 0),
          tall=lambda a: .30 if a["lid"] == "away" else round(.27 + a.d * .035, 2) if a["style"] == "frame" else round(a.w * .95 + .04, 2)),
    Thing("paddling_pool", "Paddling pool", _paddling_pool, (1.5, 1.5, .37), least=(.9, .9), most=(2.4, 2.4), forms=2, choices={"water": ("yes", "no")}, colours=("blue",), on="grass",
          outline=lambda a: disc(a.w / 2), fits=lambda a: {**a, "size": (a["size"][0], a["size"][0], a["size"][2])}),
    Thing("football_goal", "Football goal", _goal, (1.8, .9, 1.2), least=(1.0, .6, .8), most=(3.0, 1.2, 2.0), forms=2, colours=("white",), on="grass", free=lambda a: [oblong(a.w, 3.0, 0, -a.d / 2 - 1.5)]),
    Thing("scooter", "Scooter", _scooter, (.74, .37, .86), choices={"pose": ("lie", "stand"), "wheels": ("two", "three")}, colours=BRIGHT, on="hard",
          outline=lambda a: oblong(.74, .39) if a["pose"] == "stand" else oblong(.74, .92, 0, -.38), tall=lambda a: .26 if a["pose"] == "lie" else .74 if a["wheels"] == "three" else .86),
    Thing("balance_bike", "Balance bike", _balance_bike, (.86, .42, .57), choices={"pose": ("lie", "stand")}, forms=2, colours=BRIGHT,
          outline=lambda a: oblong(.86, .42) if a["pose"] == "stand" else oblong(.86, .72, 0, -.27), tall=lambda a: .34 if a["pose"] == "lie" else .57),
    Thing("tricycle", "Tricycle", _tricycle, (.90, .46, .53), forms=2, colours=BRIGHT, on="hard", outline=lambda a: oblong(.80, .46, .03) if not a.form else oblong(.90, .46, -.03),
          tall=lambda a: .87 if a.form else .53),
    Thing("pedal_car", "Pedal car", _pedal_car, (1.06, .54, .55), forms=2, colours=("red", "green", "blue", "navy"), on="hard"),
    Thing("ball", "Ball", _ball, (.22, .22, .22), choices={"kind": tuple(BALLS)}, forms=4, colours=BRIGHT, group="small", outline=lambda a: disc(BALLS[a["kind"]], n=8), tall=lambda a: 2 * BALLS[a["kind"]]),
    Thing("bucket_spade", "Bucket and spade", _bucket_spade, (.46, .34, .2), choices={"lies": ("no", "yes")}, forms=3, colours=BRIGHT, group="small", outline=lambda a: oblong(.50, .40, .02)),
    Thing("chalk_drawing", "Chalk on the paving", _chalk, (1.2, 1.2, .02), least=(.8, .8), most=(2.4, 4.0), choices={"drawing": ("house", "hopscotch")}, forms=3, colours=("white",), on="hard", group="small",
          fits=lambda a: {**a, "size": (min(a["size"][0], 1.2), max(a["size"][1], 2.8), .02)} if a["drawing"] == "hopscotch" else a),
    Thing("see_saw", "See-saw", _see_saw, (2.2, .36, .95), least=(1.6, .36), most=(3.0, .36), colours=("larch", "impregnated", "pine"), on="grass", free=lambda a: [oblong(.8, 1.0, s * a.w / 2) for s in (-1, 1)],
          tall=lambda a: round(.75 + a.w / 2 * .19, 2)),
    Thing("tree_house", "Tree house", _tree_house, (2.4, 2.4, 3.6), least=(1.8, 1.8, 3.0), most=(3.4, 3.4, 4.6), step=.2, forms=2, colours=("larch", "silver_wood", "impregnated", "pine"), on="grass", group="large",
          outline=lambda a: oblong(a.w + .1, a.d + (a.h - 1.95) * .28 + .1, 0, -(a.h - 1.95) * .14),
          tall=lambda a: round(a.h - 1.95 + 1.24 + a.w * .62 / 2 * .62 + .06, 2), free=lambda a: [oblong(1.0, .8, -a.w / 2 + .4, -a.d / 2 - (a.h - 1.95) * .28 - .5)]),
)
