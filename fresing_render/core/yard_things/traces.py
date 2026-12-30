"""What makes a yard real (task 1015d): stains, tyre marks, weeds, puddles, sand in a corner, a cloth, straps, litter."""

from __future__ import annotations

import math

import numpy as np

from .base import Draw, Thing, smooth_line

PI = math.pi
LIFT = 0.003                    # m: a mark lies this far over the paving


def lift(a, step: int) -> float:
    """No two kinds and no two forms lie at one height: where marks cross, one is on top (oil, then tyres, then water)."""
    return LIFT + .0014 * step + .0003 * (a.form % 4)


def blot(d: Draw, look: str, w: float, h: float, rnd, z: float = LIFT, rough: float = .16, n: int = 40) -> None:
    """A flat patch with a ragged outline; ``uv`` = −1 … 1 over it, so its look can fade out to the edge."""
    n = 10 if d.far else n
    ph = [rnd.random() * 6.3 for _ in range(5)]
    V, uv = [(0, 0, z)], [(0.0, 0.0)]
    for i in range(n):
        t = 2 * PI * i / n
        q = 1 - rough + rough * (.5 * math.sin(2 * t + ph[0]) + .3 * math.sin(3 * t + ph[1]) + .2 * math.sin(7 * t + ph[2]))
        V.append((w / 2 * q * math.cos(t), h / 2 * q * math.sin(t), z))
        uv.append((math.cos(t), math.sin(t)))
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    d.add(look, V, F, soft=False, uv=[uv[k] for f in F for k in f])


def _oil(d: Draw, a) -> None:
    blot(d, "oil", a.w, a.d, a.rnd, z=lift(a, 0))
    for _ in range(4 + a.form % 4 if d.fine else 0):
        r, t = a.rnd.uniform(.35, .48), a.rnd.random() * 2 * PI
        s = a.rnd.uniform(.04, .12)
        with d.put((r * a.w * math.cos(t) * .9, r * a.d * math.sin(t) * .9, .0004)):
            blot(d, "oil", s * a.w, s * a.w * a.rnd.uniform(.6, 1), a.rnd, n=14)


def _tyre_marks(d: Draw, a) -> None:
    """Two tracks, straight or in a bend."""
    L, W = a.w, a.d
    n = 24 if d.fine else 5
    t = np.linspace(0, 1, n)
    bow = 0 if a["way"] == "straight" else W * .62
    gauge = min(2.0, W - .35) if a["way"] == "straight" else min(2.0, W * .33)
    for k in ((0, 1) if gauge > .4 else (0,)):
        y0 = (k - .5) * gauge - bow / 2 if bow else (k - .5) * gauge
        x = -L / 2 + L * t
        y = y0 + bow * t ** 2.2
        dy = np.gradient(y, x)
        ln = np.hypot(1, dy)
        for q in ((-.17, .17) if a.form % 2 else (0,)):
            wide = .13 if a.form % 2 else .115
            V = np.stack([np.stack([x + (q + s * wide) * dy / ln * -1, y + (q + s * wide) / ln, np.full(n, lift(a, 1) + .0001 * (q > 0))], -1) for s in (-1, 1)], 1).reshape(-1, 3)
            i = np.arange(n - 1)
            F = np.stack([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1], -1)
            uv = np.stack([np.stack([x[i], x[i + 1], x[i + 1], x[i]], -1), np.broadcast_to((-1.0, -1.0, 1.0, 1.0), (n - 1, 4))], -1).reshape(-1, 2)
            uv[:, 0] = uv[:, 0] / (L / 2)
            d.add("tyre_mark", V, F, soft=False, uv=uv)


def _puddle(d: Draw, a) -> None:
    blot(d, "puddle", a.w, a.d, a.rnd, z=lift(a, 2), rough=.24, n=56)


def _sand(d: Draw, a) -> None:
    """Sand the wind blew into a corner: two walls at +x and +y."""
    n = 64 if d.close else 34 if d.near else 6
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
    ph = a.rnd.random() * 6
    q = np.sqrt((u * 1.0) ** 2 + (v * 1.0) ** 2) * (1 + .12 * np.sin(4 * np.arctan2(v, u) + ph))
    z = a.h * np.clip(1 - q, 0, 1) ** 1.7 + .5 * a.h * np.exp(-6 * np.minimum(u, v)) * np.clip(1 - np.maximum(u, v) * 1.05, 0, 1) ** .8
    d.grid("heap_sand", a.w / 2 - u * a.w, a.d / 2 - v * a.d, np.where(z < .0015, -.004, z), floor=.0005)


def blade(d: Draw, V, F, x, y, h, lean, t, w) -> None:
    k = len(V)
    c, s = math.cos(t), math.sin(t)
    for p, z, q in ((0, 0, 1), (.35 * lean, .55 * h, .8), (lean, h, 0)):
        for m in (-1, 1):
            V.append((x + p * c - m * q * w * s, y + p * s + m * q * w * c, z))
            if q == 0:
                break
    F += [(k, k + 1, k + 3, k + 2)]
    F += [(k + 2, k + 3, k + 4)]


def _weeds(d: Draw, a) -> None:
    """Weeds in the joints: rosettes, grass, a taller stalk; in a line or as one tuft."""
    rnd = a.rnd
    spots = [(0.0, 0.0)] if a["grown"] == "tuft" else [(x, rnd.uniform(-.02, .02) * (rnd.random() < .8) + rnd.uniform(-.5, .5) * a.d * (rnd.random() < .15)) for x in np.linspace(-a.w / 2 + .05, a.w / 2 - .05, max(3, int(a.w * 5)))]
    if d.far:
        spots = spots[::1 + len(spots) // 20]
    V, F = [], []
    for i, (x, y) in enumerate(spots):
        size = (a.w / 2 if a["grown"] == "tuft" else rnd.uniform(.04, .16))
        many = (2 if a["grown"] == "row" else 14) if d.far else (16 if a["grown"] == "tuft" else rnd.randint(4, 9)) * (2 if d.close else 1)
        for _ in range(many):
            t = rnd.random() * 2 * PI
            flat = rnd.random() < .5
            ln = size * rnd.uniform(.5, 1)
            blade(d, V, F, x, y, ln * (.35 if flat else 1.3) * (a.h / .25), ln * (.95 if flat else .4), t, ln * (.09 if flat else .025) + .001)
    four = [f for f in F if len(f) == 4]
    three = [f for f in F if len(f) == 3]
    d.add("weed", V, [*map(list, four), *map(list, three)], soft=True)
    if d.fine and a["grown"] == "tuft":
        for _ in range(3):
            t, ln = rnd.random() * 6, a.h * rnd.uniform(.9, 1.5)
            p = [(0, 0, 0), (.12 * ln * math.cos(t), .12 * ln * math.sin(t), .6 * ln), (.3 * ln * math.cos(t), .3 * ln * math.sin(t), ln)]
            d.tube("weed", smooth_line(p, 3), .0025, 4)
            d.ball("weed_seed", .012, p[-1], 6, 1.6)


def _cloth(d: Draw, a) -> None:
    """A rag or a piece of sheeting dropped on the ground, crumpled."""
    n = 40 if d.close else 24 if d.near else 5
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
    ph = [a.rnd.random() * 6.3 for _ in range(8)]
    X = u * .5 + .09 * np.sin(2.1 * v + ph[0]) + .05 * np.sin(5 * u + 3 * v + ph[1])
    Y = v * .5 + .09 * np.sin(2.4 * u + ph[2]) + .05 * np.sin(4 * v - 3 * u + ph[3])
    f = (1 - np.abs(np.sin(2.6 * u + 1.9 * v + ph[4]))) ** 2 * .6 + (1 - np.abs(np.sin(-2.2 * u + 3.4 * v + ph[5]))) ** 2 * .4 + np.abs(np.sin(6 * u + 5 * v + ph[6])) * .15
    rim = np.clip(1.15 - np.maximum(np.abs(u), np.abs(v)), .12, 1)
    d.grid("tarp", X / np.abs(X).max() * a.w / 2, Y / np.abs(Y).max() * a.d / 2, .005 + a.h * f * rim)


def _strap(d: Draw, a) -> None:
    """A ratchet strap left lying: a band on its flat side with its ratchet."""
    pts = [(-a.w / 2, -.1 * a.d, 0)]
    m = 6 + a.form % 3
    for i in range(1, m):
        pts.append((-a.w / 2 + a.w * .86 * i / m, a.rnd.uniform(-.45, .45) * a.d, 0))
    pts.append((a.w / 2 - .2, 0, 0))
    P = np.array(smooth_line(pts, 8 if d.fine else 2))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.stack([-T[:, 1], T[:, 0], 0 * T[:, 0]], -1)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    tilt = .35 * np.sin(5 * s + a.form)
    V = np.stack([P + N * .024 * k * np.cos(tilt)[:, None] + np.c_[np.zeros((len(P), 2)), .006 + .024 * (np.abs(np.sin(tilt)) + k * np.sin(tilt))] for k in (-1, 1)], 1).reshape(-1, 3)
    i = np.arange(len(P) - 1)
    F = np.stack([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1], -1)
    uv = np.stack([np.stack([s[i], s[i + 1], s[i + 1], s[i]], -1), np.broadcast_to((0, 0, .05, .05), (len(i), 4))], -1).reshape(-1, 2)
    d.add("strap", V, F, uv=uv)
    d.add("strap", V - (0, 0, .002), F[:, ::-1], uv=uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2))
    if d.fine:
        with d.put((a.w / 2 - .12, 0, .01), turn=a.rnd.uniform(-20, 20)):
            for q in (-.034, .034):
                d.box("zinc", (.2, .004, .035), (0, q, 0), r=.001)
            d.rod("zinc", (-.06, -.04, .02), (-.06, .04, .02), .011, 10)
            d.rod("zinc", (.08, -.04, .025), (.08, .04, .025), .007, 8)
            d.box("zinc", (.12, .062, .004), (.02, 0, .032), roll=-9, r=.001)


def _litter(d: Draw, a) -> None:
    """Small things nobody picked up: bits of wood, bolts, a cup, a glove, tape, tie wraps."""
    rnd = a.rnd
    if d.far:
        return blot(d, "oil", .2, .2, rnd)
    for i in range(16):
        r, t = math.sqrt(rnd.random()) * .46, rnd.random() * 2 * PI
        x, y, u = r * a.w * math.cos(t), r * a.d * math.sin(t), rnd.uniform(0, 360)
        k = i % 8
        with d.put((x, y, 0), turn=u):
            if k in (0, 1):
                d.box("wood", (rnd.uniform(.08, .3), rnd.uniform(.02, .05), .018), r=.002)
            elif k == 2:
                d.bolt("steel", (0, 0, .013), (0, 1, 0), d=.022, long=.07)
            elif k == 3:
                with d.put((0, 0, .035), tip=90):
                    d.turned("plastic_white", [(0, 0), (.026, 0), (.036, .1), (.033, .1), (.024, .005)], n=14)
            elif k == 4:
                d.tube("plastic_black", smooth_line([(-.1, 0, .003), (0, .03, .012), (.09, -.02, .003), (.12, .05, .003)], 4), .0025, 4)
            elif k == 5:
                for j in range(4):
                    d.box("tarp", (.08, .017, .016), (.06, -.03 + .02 * j, 0), turn=-6 + 4 * j, r=.006)
                d.box("tarp", (.1, .085, .02), (-.03, 0, 0), r=.008)
            elif k == 6:
                d.box("cardboard", (.22, .15, .004), roll=3, r=0)
            else:
                d.tube("steel", [(-.12, 0, .004), (.0, .015, .006), (.1, -.03, .004)], .003, 5)


THINGS = (
    Thing("oil_stain", "Oil stain", _oil, (.9, .7), (.2, .15), (3.0, 2.5), colours=("black",), forms=6, group="small", flat=True, words="leak spot"),
    Thing("tyre_marks", "Tyre marks", _tyre_marks, (7.0, 2.2), (2.0, .4), (24.0, 12.0), {"way": ("straight", "bend")}, colours=("black",), forms=4, group="small", flat=True, words="skid rubber track"),
    Thing("puddle", "Puddle", _puddle, (1.8, 1.1), (.3, .2), (8.0, 5.0), colours=("grey",), forms=6, group="small", flat=True, words="water pool rain"),
    Thing("sand_corner", "Sand in a corner", _sand, (1.2, 1.0, .1), (.4, .3, .03), (4.0, 4.0, .5), at_wall="back", colours=("natural",), forms=3, group="small", words="drift dirt wind"),
    Thing("weeds", "Weeds in the joints", _weeds, (1.6, .25, .2), (.15, .12, .06), (5.0, .8, .6), {"grown": ("row", "tuft")}, on="any", colours=("green",), forms=6, group="small", words="grass plants"),
    Thing("cloth", "Cloth on the ground", _cloth, (.6, .5, .1), (.25, .2, .03), (3.5, 3.0, .35), on="any", colours=("blue", "grey", "green", "white", "orange"), forms=5, group="small", words="rag tarpaulin sheet"),
    Thing("strap", "Loose strap", _strap, (1.6, .7), (.8, .3), (4.0, 1.5), on="any", colours=("orange", "blue", "yellow", "green"), forms=5, group="small", words="ratchet webbing lashing"),
    Thing("litter", "Bits left lying", _litter, (1.6, 1.2), (.6, .5), (4.0, 3.0), on="any", colours=("grey", "blue", "yellow"), forms=6, group="small", flat=True, words="rubbish scrap offcuts"),
)
