"""Things on a quay (task 1015d): bollards, ropes, fenders, posts, fishing gear, anchors, buoys, masts, signs."""

from __future__ import annotations

import math

import numpy as np

from .base import Draw, Thing, bend, ring, smooth_line

PI = math.pi


def feet(d: Draw, x: float, y: float, r: float = 0.016, long: float = 0.05, z: float = 0.0, look: str = "zinc") -> None:
    """Four bolts at ± x, ± y."""
    for i in (-1, 1):
        for j in (-1, 1):
            d.bolt(look, (i * x, j * y, z), d=r, long=long)


def lifebuoy(d: Draw, r: float = 0.29, thick: float = 0.055, at=(0, 0, 0)) -> None:
    """A ring seen from −y."""
    with d.put(at, tip=90):
        d.tube("plastic_orange", ring(r, 28 if d.fine else 8), thick, 10, closed=True)
        if d.fine:
            for k in range(4):
                a0 = PI / 4 + k * PI / 2
                arc = [(r * math.cos(a0 + t), r * math.sin(a0 + t), 0) for t in np.linspace(-0.16, 0.16, 5)]
                d.tube("reflex", arc, thick * 1.02, 10, caps=False)
            d.tube("rope_white", [(1.22 * r * math.cos(t) * (1 + .05 * math.cos(4 * t)), 1.22 * r * math.sin(t) * (1 + .05 * math.cos(4 * t)), 0)
                                  for t in np.linspace(0, 2 * PI, 40, endpoint=False)], 0.005, 5, closed=True)


# --------------------------------------------------------------------------------------------------------------- bollards


def _bollard(d: Draw, a) -> None:
    s, k = a.h / 0.45, a["kind"]
    n = 28
    if k in ("tee", "kidney", "pillar"):
        with d.put(scale=s):
            d.box("paint", (0.62, 0.5, 0.04), r=0.006)
            feet(d, 0.25, 0.19, 0.03, 0.07, 0.04, "steel")
            if k == "tee":
                d.turned("paint", [(0.19, 0.04), (0.15, 0.08), (0.12, 0.16), (0.108, 0.27), (0.078, 0.34), (0.05, 0.375)], n=n)
                d.tube("paint", [(x, 0, 0.375) for x in np.linspace(-0.30, 0.30, 9)], [0.045, 0.066, 0.075, 0.078, 0.08, 0.078, 0.075, 0.066, 0.045], 14, edge=0.35)
            elif k == "kidney":
                d.turned("paint", [(0.2, 0.04), (0.155, 0.1), (0.135, 0.2), (0.145, 0.27), (0.2, 0.33), (0.225, 0.37), (0.215, 0.42), (0.15, 0.447), (0, 0.452)],
                         n=n, edge=(0, 0, .1, .1, .3, .6, .4, 0, 0))
                with d.put((0, 0.1, 0.33), tip=-68):
                    d.tube("paint", [(0, 0, 0), (0, 0, 0.09), (0, 0, 0.16)], [0.11, 0.1, 0.07], 14)
            else:
                d.turned("paint", [(0.2, 0.04), (0.17, 0.07), (0.16, 0.11), (0.16, 0.36), (0.19, 0.38), (0.2, 0.4), (0.19, 0.43), (0.1, 0.45), (0, 0.452)], n=n,
                         edge=(0, 0, 0, .1, .5, .6, .4, 0, 0))
    elif k == "double":
        with d.put(scale=s):
            d.box("paint", (1.25, 0.46, 0.05), r=0.008)
            for x in (-0.36, 0.36):
                d.turned("paint", [(0.15, 0.05), (0.125, 0.075), (0.125, 0.4), (0.155, 0.41), (0.155, 0.44), (0.13, 0.45), (0, 0.45)], (x, 0, 0), n=n, edge=(0, 0, .1, .5, .7, .2, 0))
                if d.fine:
                    d.rod("paint", (x - 0.21, 0, 0.27), (x + 0.21, 0, 0.27), 0.024, 10)
            for x in (-0.55, 0, 0.55):
                for y in (-0.17, 0.17):
                    d.bolt("steel", (x, y, 0.05), d=0.03, long=0.07)
    else:                                                            # "horn": a cleat with two horns
        with d.put(scale=s):
            d.box("paint", (0.6, 0.28, 0.035), r=0.006)
            feet(d, 0.25, 0.09, 0.024, 0.05, 0.035, "steel")
            for x in (-0.12, 0.12):
                d.tube("paint", [(x, 0, 0.03), (x * 0.95, 0, 0.13), (x * 0.95, 0, 0.27)], [0.07, 0.05, 0.05], 12)
            p = smooth_line([(-0.46, 0, 0.45), (-0.3, 0, 0.36), (-0.12, 0, 0.3), (0, 0, 0.29), (0.12, 0, 0.3), (0.3, 0, 0.36), (0.46, 0, 0.45)], 3 if d.fine else 1)
            q = np.linspace(-1, 1, len(p))
            d.tube("paint", p, 0.056 - 0.03 * np.abs(q) ** 3, 12, edge=0.4)


# ------------------------------------------------------------------------------------------------------------------ ropes


def coil(d: Draw, look: str, r: float, big: float, turns: int, layers: int, rnd, z0: float = 0.0, tail: bool = True) -> None:
    """A rope laid down in rings, layer on layer, not quite round."""
    n = 26 if d.close else 18
    if d.far:
        d.turned(look, [(big - 2 * r * turns, z0), (big, z0), (big, z0 + 1.7 * r * layers), (big - 2 * r * turns, z0 + 1.7 * r * layers)], n=8)
        return
    pts, z = [], z0 + r
    for lay in range(layers):
        order = range(turns) if lay % 2 else range(turns - 1, -1, -1)
        cx, cy = rnd.uniform(-.4, .4) * r, rnd.uniform(-.4, .4) * r
        for t in order:
            ph = rnd.random() * 6
            for i in range(n):
                ang = 2 * PI * i / n
                w = i / n if order.step < 0 else -(i / n)
                q = big - r - 2.02 * r * (turns - 1 - t + (w if 0 < t < turns - 1 else 0)) + 0.35 * r * math.sin(2 * ang + ph)
                pts.append((cx + q * math.cos(ang), cy + q * math.sin(ang), z + 0.12 * r * math.sin(3 * ang + ph)))
        z += 1.72 * r
    if tail:
        e = np.array(pts[-1])
        dirn = np.array((-e[1], e[0], 0)) / max(np.hypot(e[0], e[1]), 1e-6)
        out = np.array((e[0], e[1], 0)) / max(np.hypot(e[0], e[1]), 1e-6)
        drop = e[2] - r
        pts += [e + dirn * big * .35 + (0, 0, .2 * r), e + dirn * big * .8 + out * big * .35 - (0, 0, .5 * drop),
                e + dirn * big * 1.05 + out * big * .9 - (0, 0, drop), e + dirn * big * 1.0 + out * big * 1.35 - (0, 0, drop)]
    d.rope(look, pts, r, 7)


def dome(d: Draw, look: str, a) -> None:
    """A heap from far away: one round shape."""
    q, t = np.meshgrid((0, .5, .85, 1), np.linspace(0, 2 * PI, 9), indexing="ij")
    d.grid(look, q * np.cos(t) * a.w / 2, q * np.sin(t) * a.d / 2, a.h * .95 * (1 - q ** 2.2))


def _mooring_rope(d: Draw, a) -> None:
    r, big = 0.026 + 0.006 * (a.form % 3), a.w / 2
    if a["laid"] == "coil":
        coil(d, "rope", r, big, max(2, int(big * .55 / (2 * r))), 3 + a.form % 3, a.rnd, tail=False)
    elif a["laid"] == "loops":                                        # laid to and fro, ready to run out
        n, w = 7, a.w - 2 * r
        pts = []
        for i in range(n):
            y = -a.d / 2 + r + (a.d - 2 * r) * i / (n - 1)
            s = 1 if i % 2 else -1
            x = w / 2 - 0.12 * a.d * (1 + .6 * a.rnd.random())
            pts += [(-s * x, y, r + .4 * r * a.rnd.random()), (0, y + a.rnd.uniform(-.04, .04), r), (s * x, y, r + .5 * r)]
        d.rope("rope", smooth_line(pts, 5 if d.fine else 2), r, 7)
    elif d.far:
        dome(d, "rope", a)
    else:                                                             # "heap"
        pts, k = [], 34
        for i in range(k):
            t = i / k
            ang = 2.4 * i + a.rnd.uniform(-.5, .5)
            q = (0.35 + .6 * a.rnd.random()) * (1 - .45 * t)
            pts.append(((a.w / 2 - r) * q * math.cos(ang), (a.d / 2 - r) * q * math.sin(ang), r + (a.h - 2 * r) * t * (1 - .5 * q)))
        P = np.array(smooth_line(pts, 6))
        for i, s in ((0, a.w), (1, a.d)):                              # (it covers what was asked for)
            P[:, i] = (P[:, i] - P[:, i].min()) / np.ptp(P[:, i]) * (s - 2 * r) - s / 2 + r
        d.rope("rope", P, r, 7)


# ----------------------------------------------------------------------------------------------------------------- fenders


def tyre(d: Draw, R: float, w: float, at=(0, 0, 0), axis=None, look: str = "tyre", n: int = 28) -> None:
    """An old tyre lying on ``at``."""
    r = 0.6 * R
    prof = [(r, 0.1 * w), (r + .03 * R, 0.02 * w), (.8 * R, 0), (.95 * R, .07 * w), (R, .2 * w), (R, .8 * w), (.95 * R, .93 * w), (.8 * R, w),
            (r + .03 * R, .98 * w), (r, .9 * w), (r + .08 * R, .82 * w), (.88 * R, .75 * w), (.88 * R, .25 * w), (r + .08 * R, .18 * w), (r, .1 * w)]
    if d.far:
        prof = [(r, 0), (R, 0), (R, w), (r, w), (r, 0)]
    with d.put(at, axis=axis):
        d.turned(look, prof, n=n)
        if d.fine:
            k = 40 if d.close else 20
            for i in range(k):
                t = 2 * PI * i / k
                for z, s in ((.32, 1), (.68, -1)):
                    d.box(look, (.018 * R, .09 * R, .28 * w), (1.0 * R * math.cos(t), 1.0 * R * math.sin(t), z * w), turn=math.degrees(t), tip=18 * s, r=.002, mid=True)


def _fender(d: Draw, a) -> None:
    k = a["kind"]
    if k == "tyres":
        with d.put(scale=a.w / 1.8):
            z = 0.0
            for i in range(3):
                R, w = .5 - .03 * ((i + a.form) % 3), .26
                tyre(d, R, w, (a.rnd.uniform(-.04, .04), a.rnd.uniform(-.04, .04), z))
                z += w
            tyre(d, .47, .25, (.42, -.62, .553), (0.25, -.95, .55))
            if d.fine:
                d.chain("steel", smooth_line([(-.5, -.3, .02), (-.75, -.5, .02), (-.6, -.85, .02), (-.2, -.8, .02)], 4), .014)
    elif k == "cylinder":                                            # hollow rubber, lying on timbers
        r, L = .3, a.w
        for x in (-.32 * L, .32 * L):
            d.box("wood_dark", (.12, .8, .1), (x, 0, 0))
            for s in (-1, 1):
                with d.put((x, s * .27, .1), tip=0):
                    d.prism("wood_dark", [(-.06, -.08), (.06, -.08), (.06, .08)] if s < 0 else [(-.06, -.08), (.06, -.08), (-.06, .08)], .1)
        with d.put((-L / 2, 0, .1 + r), axis=(1, 0, 0)):
            d.turned("rubber", [(.5 * r, .01), (.53 * r, 0), (.97 * r, 0), (r, .02), (r, L - .02), (.97 * r, L), (.53 * r, L), (.5 * r, L - .01), (.5 * r, .01)], n=32)
        if d.fine:
            d.chain("steel", [(-L / 2 - .25, 0, .1 + .42 * r), (0, 0, .1 + .55 * r - .05), (L / 2 + .12, 0, .1 + .45 * r), (L / 2 + .16, .1, .03), (L / 2 + .1, .5, .02)], .022)
    elif k == "air":                                                 # blown up, in a net of chain and tyres
        r, L = a.d / 2, a.w
        c = .55 * r
        prof = [(.12 * r, 0), (.4 * r, .06 * r), (.75 * r, .25 * r), (.94 * r, .5 * r), (r, .85 * r), (r, L - .85 * r), (.94 * r, L - .5 * r), (.75 * r, L - .25 * r),
                (.4 * r, L - .06 * r), (.12 * r, L)]
        with d.put((-L / 2, 0, r), axis=(1, 0, 0)):
            d.turned("rubber", prof, n=32)
            if d.fine:
                for z in np.linspace(c, L - c, 5):
                    for i in range(8):
                        t = 2 * PI * (i + .5) / 8
                        if math.cos(t) > .93 or abs(t - PI) < .3:
                            continue
                        R = to_radius(z, L, r)
                        with d.put(((R + .06) * math.cos(t), (R + .06) * math.sin(t), z), axis=(math.cos(t), math.sin(t), 0)):
                            tyre(d if d.close else _plain(d), .2, .1, (0, 0, -.05), n=14)
                for i in range(8):
                    t = 2 * PI * i / 8
                    d.chain("steel", [((to_radius(z, L, r) + .02) * math.cos(t), (to_radius(z, L, r) + .02) * math.sin(t), z) for z in np.linspace(.12 * r, L - .12 * r, 9)], .016 if d.close else .024)
            for z, s in ((0, -1), (L, 1)):
                d.drum("steel", .16 * r, .07, (0, 0, z - .035), n=16)
                if d.fine:
                    d.tube("steel", [(0, x, z + s * (.03 + .13 * math.sqrt(max(0, 1 - (x / .09) ** 2)))) for x in np.linspace(-.09, .09, 9)], .018, 8)
    else:                                                            # "panel": a steel frame with plastic facing, leaning on blocks
        w, h = a.w, 1.5
        d.box("wood_dark", (w * .9, .12, .12), (0, -.32, 0))
        d.box("wood_dark", (w * .9, .12, .12), (0, .32, 0))
        d.box("paint", (w, h * .75, .18), (0, 0, .12), r=.01)
        for i in range(3):
            for j in range(2):
                d.box("plastic_black", (w / 3 - .02, h * .75 / 2 - .02, .05), (-w / 3 + i * w / 3, (-.25 + .5 * j) * h * .75, .30), r=.006)
                if d.fine:
                    for x in (-.12, .12):
                        d.drum("steel", .028, .003, (-w / 3 + i * w / 3 + x * w, (-.25 + .5 * j) * h * .75, .35), n=10, round_=0)
        for s in (-1, 1):
            d.box("paint", (.1, .02, .16), (s * w * .4, -h * .375 - .01, .13))
    d.settle(0)


def to_radius(z: float, L: float, r: float) -> float:
    e = min(z, L - z)
    return r if e >= .85 * r else r * math.sqrt(max(.02, 1 - ((.85 * r - e) / (.85 * r)) ** 2 * .98))


class _plain:
    """A drawing hand that leaves the small pieces away (many of a thing side by side)."""

    def __init__(self, d):
        self._d, self.fine = d, False
        self.far = self.close = False

    def __getattr__(self, key):
        return getattr(self._d, key)


# ------------------------------------------------------------------------------------------------- ladders, posts, boxes


def _ladder(d: Draw, a) -> None:                                       # stands over the edge of the quay: rails, and three rungs down
    w, h = a.w, a.h
    for x in (-w / 2, w / 2):
        d.tube("paint", bend([(x, -.12, -a.d * 2.0), (x, -.12, h - .02), (x, .38, h - .02), (x, .38, 0)], .16, 5 if d.fine else 1), .024, 10)
        d.box("paint", (.12, .12, .012), (x, .38, 0))
    if d.fine:
        z = -a.d * 2 + .1
        while z < .05:
            d.rod("paint", (-w / 2, -.12, z), (w / 2, -.12, z), .014, 8)
            z += .28
        for x in (-w / 2, w / 2):
            for y in (.34, .42):
                d.bolt("zinc", (x, y, .012), d=.014)


def _lifebuoy_post(d: Draw, a) -> None:
    d.box("zinc", (.2, .2, .012))
    feet(d, .07, .07, .014, .03, .012)
    d.box("zinc", (.07, .07, 1.75), (0, .04, .012), r=.006)
    d.box("sign_white", (.72, .012, .98), (0, -.002, .74), r=.002)
    lifebuoy(d, .29, .05, (0, -.065, 1.2))
    if d.fine:
        for t in (-.25, .25):
            d.box("zinc", (.03, .08, .02), (t, -.04, 1.42))
        d.text("ink", "SOS 112", .05, (0, -.0085, .79))
        with d.put((.05, .1, 1.25), axis=(0, 1, 0)):
            coil(d, "rope_orange", .005, .13, 4, 3, a.rnd, tail=False)
    d.box("zinc", (.8, .2, .012), (0, -.03, 1.73), tip=-8)


def cabinet(d: Draw, look: str, w: float, dp: float, h: float, z: float = 0.0, doors: int = 1, vent: bool = True, roof: float = .03, sign: bool = True) -> None:
    """A steel cabinet with doors at the front (−y)."""
    d.box(look, (w, dp, h), (0, 0, z), r=.006)
    if roof:
        d.box(look, (w + 2 * roof, dp + 2 * roof, .03), (0, 0, z + h), r=.008)
    if not d.fine:
        return
    q = w / doors
    for i in range(doors):
        x = -w / 2 + q * (i + .5)
        d.box(look, (q - .04, .018, h - .08), (x, -dp / 2 - .009, z + .04), r=.004)
        d.box("plastic_black", (.025, .03, .13), (x + q * .36, -dp / 2 - .03, z + h * .5), r=.006)
        for zz in (.18, .82):
            d.rod(look, (x - q / 2 + .018, -dp / 2 - .02, z + h * zz - .05), (x - q / 2 + .018, -dp / 2 - .02, z + h * zz + .05), .009, 8)
        if vent:
            for k in range(5):
                d.box("dark", (q * .4, .003, .008), (x, -dp / 2 - .0195, z + h * .14 + k * .025), r=0)
                d.box(look, (q * .42, .012, .005), (x, -dp / 2 - .022, z + h * .14 + k * .025 + .01), tip=35, r=0)
    if sign:
        warn(d, .11, (-w / 2 + q * .5, -dp / 2 - .0195, z + h * .76))


def warn(d: Draw, s: float, at) -> None:
    """A yellow triangle with a flash, on a face that looks to −y."""
    x, y, z = at
    d.add("ink", [(x - s * .62, y, z - s * .52), (x + s * .62, y, z - s * .52), (x, y, z + s * .56)], [[0, 1, 2]], soft=False)
    d.add("sign_yellow", [(x - s * .5, y - .0008, z - s * .45), (x + s * .5, y - .0008, z - s * .45), (x, y - .0008, z + s * .42)], [[0, 1, 2]], soft=False)
    b = [(.02, .26), (-.12, -.06), (-.01, -.06), (-.06, -.34), (.12, .03), (.01, .03), (.06, .26)]
    d.add("ink", [(x + s * p, y - .0016, z - s * .02 + s * q * .9) for p, q in b], [list(range(len(b)))], soft=False)


def socket(d: Draw, at, r: float = .045, look: str = "plastic_blue") -> None:
    """A round socket with its lid, on a face to −y."""
    with d.put(at, tip=65):
        d.turned("plastic_black", [(1.25 * r, 0), (1.25 * r, .02), (r, .03), (r, .09)], n=16)
        d.turned(look, [(1.2 * r, .09), (1.2 * r, .11), (1.05 * r, .125), (0, .125)], n=16)


def _shore_power(d: Draw, a) -> None:
    d.box("concrete", (a.w + .2, a.d + .2, .1), r=.012)
    cabinet(d, "paint", a.w, a.d, a.h - .13, .1, doors=1 if a.w < .9 else 2)
    if d.fine:
        n = max(2, int(a.w / .18))
        for i in range(n):
            socket(d, (-a.w / 2 + a.w * (i + .5) / n, -a.d / 2 - .02, .42), .042, ("plastic_blue", "plastic_red")[i % 2])
        cable = smooth_line([(-a.w / 2 + a.w * .5 / n, -a.d / 2 - .13, .40), (-a.w / 2 + .1, -a.d / 2 - .22, .16), (-a.w / 2 - .1, -a.d / 2 - .4, .018), (-a.w / 2 - .5, -a.d / 2 - .55, .018),
                             (-a.w / 2 - .75, -a.d / 2 - .3, .018)], 6)
        d.tube("rubber", cable, .017, 8)
        d.text("ink_white", f"{a.form + 1:02d}", .12, (a.w * .25, -a.d / 2 - .0195, a.h - .22))


def _supply_post(d: Draw, a) -> None:
    fuel = a["kind"] == "fuel"
    d.box("concrete", (.6, .5, .08), r=.012)
    if fuel:
        d.box("paint", (.5, .4, 1.35), (0, 0, .08), r=.02)
        d.box("dark", (.36, .01, .2), (0, -.2, 1.1))
        if d.fine:
            d.text("ink_white", "1284", .08, (0, -.206, 1.2))
            d.text("ink", "DIESEL", .06, (0, -.2005, .95))
        hose = smooth_line([(.25, -.05, 1.1), (.42, -.08, .8), (.4, -.1, .28), (.3, -.18, .2), (.34, -.2, .7), (.27, -.12, .95)], 6 if d.fine else 1)
        d.tube("rubber", hose, .017, 8)
        d.box("plastic_black", (.05, .17, .06), (.285, -.1, .93), r=.012)
    else:
        blue = "paint"
        d.tube(blue, [(0, 0, .08), (0, 0, .95)], .07, 16)
        d.drum(blue, .1, .03, (0, 0, .08), n=18)
        d.turned(blue, [(.085, .95), (.095, .98), (.08, 1.03), (.03, 1.07), (0, 1.075)], n=18)
        for s in (-1, 1):
            with d.put((s * .06, 0, .78), axis=(s, 0, -.35)):
                d.drum(blue, .04, .09, n=14)
                d.drum("brass", .048, .04, (0, 0, .09), n=14)
            if d.fine:
                with d.put((s * .1, -.075, .84), tip=90):
                    d.tube("paint_red", ring(.05, 16), .007, 6, closed=True)
                    d.rod("steel", (0, 0, -.06), (0, 0, .01), .007)
                    for k in range(3):
                        d.rod("paint_red", (0, 0, 0), (.05 * math.cos(2.1 * k), .05 * math.sin(2.1 * k), 0), .005)
        if d.fine:
            d.box("sign_white", (.2, .006, .12), (0, -.074, .5))
            d.text("ink", "WATER", .04, (0, -.078, .56))


def _hose_reel(d: Draw, a) -> None:
    r = .42
    for x in (-.3, .3):
        d.tube("paint", bend([(x, -.32, 0), (x, 0, .62), (x, .32, 0)], .06, 3), .02, 10)
        d.rod("paint", (x, -.24, .15), (x, .24, .15), .014)
        with d.put((x * .8, 0, .62), axis=(1, 0, 0)):
            d.tube("paint", ring(r, 28 if d.fine else 8), .013, 8, closed=True)
            for k in range(6 if d.fine else 0):
                d.rod("paint", (0, 0, 0), (r * math.cos(k * PI / 3), r * math.sin(k * PI / 3), 0), .009)
    with d.put((-.23, 0, .62), axis=(1, 0, 0)):
        d.drum("paint", .13, .46, n=18)
        if d.fine:
            for lay, R in ((0, .16), (1, .21), (2, .26)):
                pts = [(R * math.cos(t), R * math.sin(t), .03 + .4 * ((t / (2 * PI * 8)) if lay % 2 == 0 else 1 - t / (2 * PI * 8))) for t in np.linspace(0, 2 * PI * 8, 8 * 16)]
                d.tube("hose", pts, .024, 8)
        else:
            d.drum("hose", .28, .44, n=10)
    d.tube("hose", smooth_line([(.05, -.28, .62), (.06, -.36, .35), (.1, -.5, .03), (.35, -.75, .026), (.75, -.7, .026)], 6 if d.fine else 1), .024, 8)
    d.rod("brass", (.74, -.703, .026), (.86, -.68, .03), .03, 10)
    d.rod("paint", (.3, 0, .62), (.4, 0, .62), .013)
    d.rod("paint", (.4, 0, .62), (.4, .16, .7), .01)


def _gangway(d: Draw, a) -> None:
    """A gangway on wheels, one end up."""
    L, w, up = a.w, a.d, a.h - 1.05
    ang = math.degrees(math.asin(min(.6, up / L)))
    run = L * math.cos(math.radians(ang))
    with d.put((-run / 2, 0, .12), roll=-ang):
        for y in (-w / 2, w / 2):
            d.box("alu", (L, .05, .14), (L / 2, y, 0), r=.004)
            n = max(2, round(L / 1.1))
            for i in range(n + 1):
                x = .05 + (L - .1) * i / n
                d.rod("alu", (x, y, .14), (x, y, 1.05), .019)
            for z in (.55, 1.05):
                d.rod("alu", (.03, y, z), (L - .03, y, z), .02)
        d.box("alu", (L, w, .02), (L / 2, 0, .1), r=0)
        if d.fine:
            for i in range(int(L / .35)):
                d.box("alu", (.03, w - .06, .022), (.2 + .35 * i, 0, .12), r=.003)
    x = run / 2 - .7
    z = .12 + up * (run - .7) / run
    for y in (-w / 2 - .06, w / 2 + .06):
        d.box("paint", (.07, .05, z), (x, y, .1))
        with d.put((x, y - .04, .14), axis=(0, 1, 0)):
            wheel(d, .14, .08)
        d.rod("paint", (x, y, .3), (x - .8, y, .3 + .1), .02)
    d.box("paint", (.07, w + .17, .07), (x, 0, z - .07))
    for y in (-w / 2, w / 2):
        with d.put((-run / 2 + .1, y - .03, .1), axis=(0, 1, 0)):
            wheel(d, .1, .06)


def wheel(d: Draw, r: float, w: float) -> None:
    """A small wheel lying on its side at the origin."""
    if d.far:
        return d.drum("tyre", r, w, n=8)
    d.turned("tyre", [(.62 * r, 0), (.93 * r, 0), (r, .15 * w), (r, .85 * w), (.93 * r, w), (.62 * r, w)], n=20)
    d.turned("zinc", [(0, .1 * w), (.25 * r, .1 * w), (.3 * r, .3 * w), (.62 * r, .3 * w), (.62 * r, .7 * w), (.3 * r, .7 * w), (.25 * r, .9 * w), (0, .9 * w)], n=20)


def _rail_stop(d: Draw, a) -> None:                                    # a buffer at the end of a crane's rail
    g = a.w
    d.box("concrete", (g + .5, .9, .06))
    d.bar("steel", "I", (.15, .13, .03, .04), (0, -a.d / 2, .135), (0, a.d / 2 - .5, .135))
    for x in (-.12, .12):
        d.add("paint", [(x + s * .02, y, z) for s in (-1, 1) for y, z in ((.4, .06), (-.2, .06), (-.2, .95), (-.05, .95))],
              [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], soft=False)
    d.box("paint", (.4, .05, .5), (0, -.2, .5), r=.004)
    d.box("paint", (.5, .8, .03), (0, .08, .06), r=.004)
    with d.put((0, -.22, .75), axis=(0, -1, 0)):
        d.drum("rubber", .11, .2, n=18, round_=.03)
    if d.fine:
        for s in (-1, 1):
            for y in (-.2, .1, .38):
                d.bolt("zinc", (s * .2, y, .09), d=.024, long=.05)


# ----------------------------------------------------------------------------------------------------------- fishing


def _net(d: Draw, a) -> None:                                          # a heap of net, bunched and folded, with its floats
    ph = [a.rnd.random() * 6 for _ in range(12)]

    def edge(t):
        return .86 + .08 * np.sin(2 * t + ph[0]) + .06 * np.sin(5 * t + ph[4])

    def high(x, y):
        """Two or three humps, and folds in it that run every way, sharp at their tops."""
        q = np.clip(np.hypot(x, y) / edge(np.arctan2(y, x)), 0, 1)
        z = (.62 + .38 * np.cos(2.6 * x + ph[1]) * np.cos(2.2 * y + ph[2])) * np.clip(1 - q ** 2, 0, 1) ** .55
        u, v = x + .16 * np.sin(4 * y + ph[3]) + .05 * np.sin(11 * y + ph[7]), y + .16 * np.sin(4.4 * x + ph[5]) + .05 * np.sin(12 * x + ph[8])
        fold = sum(w * (1 - np.abs(np.sin(f * (u * math.cos(c) + v * math.sin(c)) + e))) ** 1.6
                   for w, f, c, e in ((.34, 5.2, ph[6], ph[9]), (.26, 7.5, ph[6] + 1.2, ph[10]), (.14, 14.0, ph[6] + 2.3, ph[11])))
        return z * (.62 + fold) * a.h * .95

    m, k = (60, 130) if d.close else (24, 64) if d.near else (3, 9)    # from the middle out to its foot
    q, t = np.meshgrid(np.linspace(0, 1, m) ** .8, np.linspace(0, 2 * PI, k), indexing="ij")
    x, y = q * edge(t) * np.cos(t), q * edge(t) * np.sin(t)
    d.grid("net_heap", x * a.w / 2, y * a.d / 2, high(x, y) - .004)
    if not d.fine:
        return
    rnd = a.rnd

    def over(line, up):
        return [(px * a.w / 2, py * a.d / 2, max(up, float(high(px, py)) + up)) for px, py in line]

    for i in range(22 if d.close else 13):                             # strands of it pulled together, lying over the heap and out over the ground
        t0, turn = 2 * PI * (i * .382 + rnd.uniform(-.05, .05)), rnd.uniform(-1.3, 1.3)
        r0, long = rnd.uniform(.1, .75), rnd.uniform(.35, .7)
        px, py, way, line = r0 * math.cos(t0), r0 * math.sin(t0), t0 + turn, []
        for _ in range(7):
            line.append((px, py))
            way += rnd.uniform(-.5, .5)
            px, py = px + long / 6 * math.cos(way), py + long / 6 * math.sin(way)
            if math.hypot(px, py) > .98:
                break
        if len(line) < 4:
            continue
        P = smooth_line(over(line, .012), 4 if d.close else 2)
        thick = rnd.uniform(.03, .055)
        d.tube("net_heap", P, [.3 * thick + thick * math.sin(PI * (n + .5) / len(P)) ** .7 * (1 + .25 * math.sin(2.1 * n + i)) for n in range(len(P))], 8 if d.close else 5)
    line = [(r * math.cos(t), r * math.sin(t)) for t, r in ((.4 + n * .42, .62 + .3 * math.sin(1.9 * n + ph[4])) for n in range(17))]
    sl = smooth_line(over(line, .05), 6)                               # the line with its floats, from the top down onto the ground
    d.tube("rope_green", sl, .008, 6)
    for n in range(2, len(sl) - 2, 4):
        if n % 28 < 20:
            with d.put(sl[n], axis=np.asarray(sl[n + 1]) - sl[n - 1]):
                d.turned("plastic_orange", [(.012, -.055), (.035, -.045), (.045, -.02), (.045, .02), (.035, .045), (.012, .055)], n=10)


def fish_box(d: Draw, look: str, z: float, turn: float = 0.0, at=(0, 0)) -> None:
    w, dp, h, t = .8, .45, .21, .02
    with d.put((at[0], at[1], z), turn):
        if not d.fine:
            return d.box(look, (w, dp, h))
        d.box(look, (w - .06, dp - .06, .016), (0, 0, .012), r=.004)
        for s in (-1, 1):
            d.box(look, (w - .03, t, h - .02), (0, s * (dp / 2 - .025), .01), r=.004)
            d.box(look, (t, dp - .07, h - .02), (s * (w / 2 - .025), 0, .01), r=.004)
            d.box(look, (w, .035, .022), (0, s * (dp / 2 - .0175), h - .022), r=.006)
            d.box(look, (.035, dp, .022), (s * (w / 2 - .0175), 0, h - .022), r=.006)
            for x in (-.25, 0, .25):
                d.box(look, (.018, .012, h - .03), (x, s * (dp / 2 - .011), .008), r=.002)
            d.box("dark", (.004, .13, .035), (s * (w / 2 - .0145), 0, h * .55), r=0)
        d.text("ink", "K 27", .06, (.12, -dp / 2 + .0145, h * .5))


def _fish_boxes(d: Draw, a) -> None:
    left, k = int(a["count"]), 0
    cols = 1 if left <= 6 else 2 if left <= 14 else 3
    per = math.ceil(left / cols)
    for c in range(cols):
        m = min(left, max(1, per - a.rnd.choice((0, 0, 1)) if c else per))
        m = left if c == cols - 1 else m
        left -= m
        for i in range(m):
            fish_box(d, ("plastic", "plastic", "plastic_blue", "plastic")[(k * 5 + a.form) % 4], .19 * i, a.rnd.uniform(-2.5, 2.5), ((c - (cols - 1) / 2) * .86, a.rnd.uniform(-.02, .02)))
            k += 1


def _crab_pots(d: Draw, a) -> None:
    def pot(x, y, z, turn, tipped=0):
        w, dp, h = .75, .5, .38
        with d.put((x, y, z), turn, tip=tipped):
            if a["kind"] == "round":
                R = .36
                for zz, q in ((.012, R), (.2, R * .92), (.32, R * .62)):
                    d.tube("wrapped", ring(q, 24 if d.fine else 8, zz), .012, 7, closed=True)
                for k in range(6 if d.fine else 4):
                    t = k * PI / (3 if d.fine else 2)
                    d.tube("wrapped", [(R * math.cos(t), R * math.sin(t), .012), (.92 * R * math.cos(t), .92 * R * math.sin(t), .2), (.62 * R * math.cos(t), .62 * R * math.sin(t), .32)], .01, 6)
                d.turned("net", [(R, .012), (.92 * R, .2), (.62 * R, .32)], n=20)
                d.turned("net", [(.62 * R, .32), (.2 * R, .2)], n=16)
                return
            for zz in (.012, h):
                if zz < .1:
                    d.tube("wrapped", bend([(0, -dp / 2, zz), (w / 2, -dp / 2, zz), (w / 2, dp / 2, zz), (-w / 2, dp / 2, zz), (-w / 2, -dp / 2, zz), (0, -dp / 2, zz)], .04, 3), .012, 7)
                else:
                    d.rod("wrapped", (-w / 2, 0, zz), (w / 2, 0, zz), .011, 7)
            for q in (-w / 2, 0, w / 2):
                d.tube("wrapped", [(q, -dp / 2 * math.cos(t), .012 + (h - .012) * math.sin(t)) for t in np.linspace(0, PI, 11 if d.fine else 5)], .011, 7)
            arc = np.linspace(0, PI, 9)
            d.grid("net", np.array([[-w / 2, w / 2]] * 9), np.stack([-dp / 2 * np.cos(arc)] * 2, 1), np.stack([.012 + (h - .012) * np.sin(arc)] * 2, 1))
            for s in (-1, 1):
                d.add("net", [(s * w / 2, -dp / 2 * math.cos(t), .012 + (h - .012) * math.sin(t)) for t in arc], [list(range(9))[::s]], soft=False)
            if d.fine:
                d.tube("rope_green", smooth_line([(0, 0, h), (.1, .1, h + .02), (.25, .15, h - .06), (.3, .3, .05), (.1, .36, .02)], 4), .007, 5)

    n = int(a["count"])
    per, k = (2 if n <= 6 else 3 if n <= 12 else 4), 0
    while n > 0:
        lay, col = divmod(k, per)
        if a["kind"] == "round":
            pot((col - (per - 1) / 2) * .76, a.rnd.uniform(-.03, .03), lay * .33, a.rnd.uniform(0, 90))
        else:
            pot((col - (per - 1) / 2) * .8 + a.rnd.uniform(-.02, .02), a.rnd.uniform(-.03, .03), lay * .385, a.rnd.uniform(-3, 3))
        n -= 1
        k += 1


# ------------------------------------------------------------------------------------------------ anchors, chain, buoys


def _anchor(d: Draw, a) -> None:
    s = a.w / 1.9
    if a["kind"] == "stockless":                                      # lying on its flukes' back
        with d.put((0, 0, -.05 * s), scale=s):
            d.tube("paint", [(-.1, 0, .16), (.6, 0, .2), (1.02, 0, .24)], [.085, .075, .06], 10, edge=.3)
            with d.put((1.08, 0, .25), axis=(0, 1, 0)):
                d.tube("paint", ring(.1, 16), .032, 8, closed=True)
            d.box("paint", (.34, .95, .24), (-.22, 0, .05), r=.05)
            for y in (-1, 1):
                V = [(-.35, y * .3, .05), (-.1, y * .22, .05), (.72, y * .4, .16), (-.3, y * .62, .05), (-.33, y * .32, .22), (-.1, y * .26, .24), (.72, y * .4, .19), (-.28, y * .58, .2)]
                F = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
                d.add("paint", V, F if y > 0 else [f[::-1] for f in F], soft=False, edge=.15)
    elif a["kind"] == "stock":                                        # the old kind, on its side
        with d.put(scale=s):
            d.tube("paint", [(-.85, 0, .1), (0, 0, .13), (.85, 0, .17)], [.08, .065, .05], 10)
            p = [(-.88 + .5 * (1 - math.cos(t)), .68 * math.sin(t), .1) for t in np.linspace(-1.35, 1.35, 13)]
            d.tube("paint", p, [.035 + .045 * math.cos(1.25 * (i / 6 - 1)) for i in range(13)], 10)
            for y in (-1, 1):
                e = np.array(p[-1 if y > 0 else 0])
                with d.put(e + (0, 0, -.04), turn=90 * y - 12 * y):
                    d.prism("paint", [(-.2, -.13), (.16, 0), (-.2, .13)] if y > 0 else [(-.2, -.13), (.16, 0), (-.2, .13)], .05, edge=.3)
            d.tube("paint", [(.66, -.62, .16), (.66, .62, .16)], .036, 10)
            for y in (-.62, .62):
                d.ball("paint", .07, (.66, y, .16), 12)
            with d.put((.97, 0, .17), axis=(.2, 0, 1)):
                d.tube("paint", ring(.13, 18), .022, 8, closed=True)
    else:                                                             # "delta": a high-holding one with a plate fluke
        with d.put(scale=s):
            d.add("paint", [(-.95, 0, .06), (.25, -.8, .3), (.45, -.28, .02), (.45, .28, .02), (.25, .8, .3), (-.95, 0, .1), (.25, -.8, .34), (.45, -.28, .07), (.45, .28, .07), (.25, .8, .34)],
                  [[5, 6, 7], [5, 7, 8], [5, 8, 9], [0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 6, 5], [1, 2, 7, 6], [2, 3, 8, 7], [3, 4, 9, 8], [4, 0, 5, 9]], soft=False, edge=.2)
            for y in (-1, 1):
                d.add("paint", [(q[0], y * q[1] + t, q[2]) for t in (-.02, .02) for q in ((.4, .24, .06), (.05, .2, .1), (-.55, .04, .95), (-.42, .04, 1.0))],
                      [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], soft=False, edge=.2)
            with d.put((-.5, 0, 1.02), axis=(0, 1, 0)):
                d.tube("steel", ring(.09, 14), .026, 8, closed=True)
    d.settle(0)


def _chain_heap(d: Draw, a) -> None:
    bar, turns = a.h / 6.5, 4                                          # laid down in loops, each a little higher and smaller
    if d.far:
        return dome(d, "steel", a)
    for _ in range(9):                                                 # (thicker links where the heap is wide for its height)
        X, Y = a.w / 2 - 1.3 * bar, a.d / 2 - 1.3 * bar
        pts = []
        rnd = [a.rnd.random() for _ in range(200)]
        for i in range(turns * 14):
            t = i / (turns * 14 - 1)
            q = (1 - .75 * t) * (1 - .55 * (i % 14 in (3, 4, 10)) * rnd[i])
            ang = 2 * PI * i / 14 * 1.07 + .35 * (rnd[i + 100] - .5)
            pts.append((X * q * math.cos(ang), Y * q * math.sin(ang), .95 * bar + (a.h - 2 * bar) * t ** .8))
        line = np.array(smooth_line(pts, 3))
        for i, w in ((0, 2 * X), (1, 2 * Y)):
            line[:, i] = (line[:, i] - line[:, i].min()) / np.ptp(line[:, i]) * w - w / 2
        length = float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum())
        if length / (3 * bar) < 170:
            break
        bar *= 1.15
    d.chain("steel", line, bar)


def _buoy_colours(a: dict) -> tuple:
    """As the marks of Europe's waters: the can red with even numbers, the cone green with odd ones; its light has the buoy's own colour."""
    return {"can": ("red",), "cone": ("green",)}.get(a.get("kind", "can"), ("orange", "yellow", "white"))


def _buoy(d: Draw, a) -> None:
    h, k = a.h, a["kind"]
    if k == "ball":
        r = a.w / 2
        d.ball("plastic", r, (0, 0, r), 24)
        d.tube("plastic", [(0, 0, 2 * r - .02), (0, 0, 2 * r + .05)], [.09 * r + .03, .03], 12)
        if d.fine:
            d.tube("zinc", [(.04 * math.cos(t), 0, 2 * r + .07 + .04 * math.sin(t)) for t in np.linspace(0, 2 * PI, 12, endpoint=False)], .009, 7, closed=True)
            d.tube("rope_white", smooth_line([(0, 0, 2 * r + .09), (.3 * r, -.3 * r, 2.02 * r), (.95 * r, -.6 * r, 1.0 * r), (1.0 * r, -.75 * r, .02), (.4 * r, -1.25 * r, .012), (-.5 * r, -1.1 * r, .012)], 6), .01, 6)
        return
    r = a.w / 2
    body = .34 * h
    for s in (-1, 1):                                                  # it stands ashore on two sleepers
        d.box("wood_dark", (2 * r, .22, .2), (0, s * .5 * r, 0))
    with d.put((0, 0, .2)):
        d.turned("paint", [(.35 * r, 0), (.8 * r, .02 * h), (r, .06 * h), (r, body - .05 * h), (.85 * r, body), (0, body + .01)], n=32)
        if d.fine:
            for z in (.1 * h, .22 * h):
                d.tube("rubber", ring(1.0 * r, 32, z), .03, 8, closed=True)
            for t in (0, PI):
                d.tube("steel", [(.6 * r * math.cos(t) + .09 * math.cos(u), .6 * r * math.sin(t), body + .09 * math.sin(u)) for u in np.linspace(0, PI, 8)], .02, 8)
        top = h - .25
        if k == "can":
            for i in range(4):
                t = PI / 4 + i * PI / 2
                d.rod("paint", (.6 * r * math.cos(t), .6 * r * math.sin(t), body), (.22 * r * math.cos(t), .22 * r * math.sin(t), top - .28), .03)
            for z, q in ((.62 * h, .42),):
                d.tube("paint", ring(q * r, 16, z), .02, 6, closed=True)
            for s in (-1, 1):
                d.panel("paint", .55 * r, .16 * h, (0, s * .37 * r, .7 * h), (0, s, 0), both=True)
        else:
            d.turned("paint", [(.42 * r, body), (.3 * r, .55 * h), (.16 * r, top - .28)], n=24)
        d.drum("plastic_black", .1, .1, (0, 0, top - .28), n=16)
        d.turned("lens_own", [(.075, top - .18), (.08, top - .08), (.05, top - .02), (0, top)], n=16)
        if d.fine:
            d.text("ink_white", str(a.form * 2 + 1), .11 * h, (0, -r - .003, .16 * h), bow=-r) if k != "can" else d.text("ink_white", str(a.form * 2 + 2), .11 * h, (0, -.37 * r - .004, .7 * h))


def _capstan(d: Draw, a) -> None:
    s = a.h / .9
    with d.put(scale=s):
        d.drum("paint", .42, .1, n=32, round_=.012)
        d.turned("paint", [(.34, .1), (.34, .3), (.36, .33), (.34, .36)], n=32)
        d.turned("steel", [(.33, .36), (.3, .4), (.21, .5), (.185, .62), (.2, .74), (.27, .8), (.29, .83), (.27, .87)], n=32, edge=(.3, .2, .8, .9, .7, .4, .6, .3))
        d.turned("paint", [(.27, .87), (.2, .895), (0, .9)], n=32)
        if d.fine:
            for k in range(8):
                t = k * PI / 4
                d.bolt("zinc", (.385 * math.cos(t), .385 * math.sin(t), .1), d=.026)
                with d.put((0, 0, 0), turn=math.degrees(t)):
                    d.tube("steel", [(.302, 0, .42), (.22, 0, .51), (.197, 0, .62), (.212, 0, .73), (.272, 0, .795)], .014, 6)
        d.box("paint", (.26, .2, .9), (.62, .1, 0), r=.01)
        if d.fine:
            d.drum("sign_yellow", .05, .003, (.62, 0, .72), (0, -1, 0), n=20, round_=0)
            d.drum("plastic_red", .026, .03, (.62, 0, .72), (0, -1, 0), n=16)
            d.drum("plastic_green", .016, .012, (.62, 0, .6), (0, -1, 0), n=14)


# --------------------------------------------------------------------------------------------- masts, the office, signs


def _lamp_mast(d: Draw, a) -> None:
    h, heads = a.h, int(a["heads"])
    foot = .10 + .012 * h
    d.box("concrete", (4.2 * foot, 4.2 * foot, .35), r=.02)
    with d.put((0, 0, .35)):
        d.box("zinc", (3.0 * foot, 3.0 * foot, .025))
        feet(d, 1.2 * foot, 1.2 * foot, .03, .09, .025)
        H = h - .35
        d.tube("zinc", [(0, 0, .02), (0, 0, H - .1)], [foot, .055 + .001 * h], 12)
        if d.fine:
            d.box("zinc", (.11, .02, .32), (0, -foot * .97, .55), r=.006)
            d.box("dark", (.02, .004, .02), (0, -foot * .97 - .012, .72), r=0)
        d.box("zinc", (.7 if heads < 3 else 1.5, .09, .09), (0, 0, H - .14))
        for i in range(heads):
            if heads <= 2:
                x, y, ang = 0, (-.12 if i == 0 else .12), 0 if i == 0 else 180
                x = 0 if heads == 1 else (.0)
            else:
                x, y, ang = (-.55 if i % 2 else .55), (-.12 if i < 2 else .12), 0 if i < 2 else 180
            with d.put((x, y, H - .1), turn=ang, tip=18):
                d.box("zinc", (.46, .5, .07), (0, -.3, 0), r=.012)
                d.panel("lens", .4, .4, (0, -.32, -.002), (0, 0, -1), up=(0, 1, 0))
                if d.fine:
                    for k in range(7):
                        d.box("zinc", (.44, .008, .035), (0, -.12 - .06 * k, .07), r=0)


def _office_box(d: Draw, a) -> None:
    from .yard import hut
    hut(d, a, a.w, a.d, a.h, .12, sign="OFFICE")


SIGNS = {   # kind: (plate, ink, words above and below, picture)
    "danger": ("sign_yellow", "ink", ("DANGER", "DEEP WATER")), "stop": ("sign_red", "ink_white", ("STOP", "REPORT HERE")),
    "speed": ("sign_white", "ink", ("15", "KM/H")), "helmet": ("sign_blue", "ink_white", ("HELMET", "AND BOOTS")),
    "no_entry": ("sign_red", "ink_white", ("NO ENTRY",)), "quay": ("sign_blue", "ink_white", ("QUAY", "4")), "load": ("sign_yellow", "ink", ("MAX", "5 T/M2"))}


def _sign(d: Draw, a) -> None:
    look, ink, words = SIGNS[a["kind"]]
    w, h = .62, .62 if a["kind"] != "danger" else .5
    top = a.h
    d.drum("concrete", .13, .05, n=16)
    d.tube("zinc", [(0, .035, 0), (0, .035, top)], .03, 12)
    if d.fine:
        d.turned("plastic_black", [(.031, top), (.031, top + .012), (0, top + .016)], (0, .035, 0), n=12)
        for z in (top - .12, top - h + .1):
            d.box("zinc", (.09, .04, .03), (0, .026, z), r=.004)
    z0 = top - h - .02
    if a["kind"] == "speed":
        with d.put((0, -.004, z0 + h / 2), axis=(0, -1, 0)):
            d.drum("sign_red", h / 2, .006, n=36, round_=.001)
            d.drum("sign_white", .39 * h, .002, (0, 0, .006), n=36, round_=0)
        d.text(ink, "15", .22, (0, -.0125, z0 + h / 2))
        return
    d.box(look, (w, .005, h), (0, 0, z0), r=.0012)
    m = len(words)
    for i, t in enumerate(words):
        fit = min(.17, .82 * w / max(1, .92 * len(t)) / .95)
        d.text(ink, t, fit if m > 1 or len(t) > 3 else .3, (0, -.0027, z0 + h * ((m - i) - .5) / m))


S, M, L = "small", "middle", "large"
SEA = ("black", "yellow", "white", "rust", "grey")
THINGS = (
    Thing("bollard", "Bollard", _bollard, (.62, .5, .45), (.4, .3, .25), (1.6, 1.3, 1.1), {"kind": ("tee", "kidney", "pillar", "double", "horn")}, colours=SEA, group=S, words="mooring quay bitt cleat"),
    Thing("mooring_rope", "Mooring rope on the ground", _mooring_rope, (1.2, 1.1, .45), (.7, .6, .2), (2.4, 2.0, .7), {"laid": ("coil", "loops", "heap")},
          on="any", colours=("natural", "blue", "white", "orange", "green"), forms=6, group=M, words="coil line hawser"),
    Thing("quay_fender", "Fender waiting on the quay", _fender, (1.8, 1.2), (1.4, 1.0), (6.0, 3.0), {"kind": ("tyres", "cylinder", "air", "panel")}, on="any",
          colours=("yellow", "grey", "black"), forms=3, words="tyre rubber yokohama"),
    Thing("quay_ladder", "Ladder over the quay's edge", _ladder, (.5, .5, 1.1), (.4, .3, 1.0), (.7, 1.5, 1.2), at_wall="free", colours=("yellow", "white", "grey"), group=S, words="steps rungs"),
    Thing("lifebuoy_post", "Lifebuoy on a post", _lifebuoy_post, (.8, .3, 1.76), group=M, words="life ring rescue"),
    Thing("shore_power", "Shore power box", _shore_power, (.7, .45, 1.35), (.5, .35, 1.0), (2.4, .8, 2.2), colours=("grey", "green", "blue", "cream"), forms=4, group=M, at_wall="may", words="electric cabinet socket"),
    Thing("supply_post", "Water or fuel post", _supply_post, (.6, .5, 1.08), choices={"kind": ("water", "fuel")}, colours=("blue", "red", "green", "white"), group=M, words="hydrant tap pump diesel"),
    Thing("quay_gangway", "Gangway on wheels", _gangway, (6.0, 1.0, 2.6), (3.0, .8, 1.3), (12.0, 1.4, 4.5), colours=("yellow", "blue", "grey"), words="access bridge ramp"),
    Thing("rail_stop", "Buffer at a crane rail's end", _rail_stop, (.9, 2.2), (.8, 1.6), (1.6, 4.0), colours=("yellow", "red"), group=S, words="end stop"),
    Thing("hose_reel", "Hose reel", _hose_reel, (.9, 1.1, 1.05), colours=("red", "blue", "grey"), words="water fire"),
    Thing("fishing_net", "Heap of fishing net", _net, (2.6, 2.0, .8), (1.2, 1.0, .4), (6.0, 4.0, 1.6), on="any", colours=("green", "teal", "blue", "orange", "black"), forms=5, words="trawl floats"),
    Thing("fish_boxes", "Stack of fish boxes", _fish_boxes, (.8, .45), choices={"count": (6, 3, 10, 14, 20)}, on="any", colours=("yellow", "blue", "grey", "red", "light_green"), forms=5, group=M, words="crate"),
    Thing("crab_pots", "Crab and lobster pots", _crab_pots, (1.6, .6), choices={"kind": ("arched", "round"), "count": (6, 1, 3, 10, 16)}, on="any", colours=("black", "green", "blue", "orange"), forms=4, group=L, words="trap creel fishing"),
    Thing("anchor", "Anchor ashore", _anchor, (1.9, 1.2), (.7, .5), (5.0, 4.0), {"kind": ("stockless", "stock", "delta")}, on="any", colours=("black", "rust", "white", "primer"), group=S),
    Thing("chain_heap", "Heap of chain", _chain_heap, (1.4, 1.2, .4), (.6, .5, .15), (4.0, 3.5, 1.2), on="any", forms=4, group=M, words="anchor chain"),
    Thing("buoy", "Buoy ashore", _buoy, (1.6, 1.6, 3.6), (.4, .4, .5), (3.2, 3.2, 6.5), {"kind": ("can", "cone", "ball")}, on="any", colours=_buoy_colours, forms=4, words="navigation mark float"),
    Thing("capstan", "Warping capstan", _capstan, (1.2, .85, .9), (.9, .7, .7), (1.8, 1.2, 1.3), colours=("grey", "green", "yellow", "blue"), group=M, words="winch"),
    Thing("lamp_mast", "Lamp mast", _lamp_mast, (1.0, 1.0, 12.0), (1.0, 1.0, 5.0), (3.0, 3.0, 30.0), {"heads": (2, 1, 4)}, group=S, words="light floodlight pole"),
    Thing("office_box", "Small office box", _office_box, (3.0, 2.4, 2.6), (2.0, 2.0, 2.4), (6.0, 2.5, 2.9), colours=("white", "blue", "grey", "cream"), forms=3, group=L, words="cabin gatehouse hut kiosk",
          free=lambda a: ([(-.9 + .0, -a.d / 2 - 1.0), (.9, -a.d / 2 - 1.0), (.9, -a.d / 2), (-.9, -a.d / 2)],)),
    Thing("sign", "Warning sign on a post", _sign, (.62, .1, 2.2), (.62, .1, 1.6), (.62, .1, 3.0), {"kind": tuple(SIGNS)}, on="any", group=S, words="board notice speed"),
)
