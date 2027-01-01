"""What lies on flat wagons (task 0905c2): logs, pipes, steel plates, a coil in its cradle, a heavy machine under its sheet. x = 0 the middle, z = 0 what it lies on."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rect, revolve, tube
from ..train_frame import Field, Load, Number, Option
from . import _wagon as G
from ._look import LIMITS, Look, drawn


def bench(v, *drop):
    return Look(v, LIMITS["load"], 0, drop=drop)


def timber(s, x, half, z0, z1, wide=.09):
    s.put(M.slab("TIMBER", "pallet", rect(x - wide / 2, z0, x + wide / 2, z1, 0), SIDE, -half, half, s.v.pick(.004, 0, 0), seg=1))


def strap(s, x, pts, mat="strap"):
    """A webbing strap over a load: a flat band along the (y, z) points."""
    P = np.array(pts, float)
    for a, b in zip(P[:-1], P[1:]):
        d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
        n = np.array([-d[1], d[0]]) * .004
        s.put(M.slab("LASHING", mat, [tuple(a - n), tuple(b - n), tuple(b + n), tuple(a + n)], FRONT, x - .025, x + .025, 0))


def lash(s, L, rounds):
    """Straps over round things that lie along the wagon: the tightest line round all of them (y, z, radius), down to the floor."""
    a = np.linspace(0, np.pi, 13)
    P = np.unique(np.round(np.concatenate([np.stack([y + (r + .002) * np.cos(a), z + (r + .002) * np.sin(a)], 1) for y, z, r in rounds]), 4), axis=0)
    line = []
    for p in P:                                                         # the upper half of the hull, from left to right
        while len(line) > 1 and np.cross([*(line[-1] - line[-2]), 0], [*(p - line[-2]), 0])[2] >= 0:
            line.pop()
        line.append(p)
    line = [(line[0][0], .02), *map(tuple, line), (line[-1][0], .02)]
    for x in np.linspace(-L / 2 + .8, L / 2 - .8, max(2, round(L / 3.0))) + .15:
        strap(s, x, line)


# --------------------------------------------------------------------------------------------- logs
def pile(across, high, thick, seed):
    """Where logs of about this thickness lie between stakes: [(y, z, radius)], dropped one after the other into the lowest place."""
    g = np.random.default_rng([3, seed])
    got, half = [], across / 2
    grid = np.linspace(-half, half, 81)
    for _k in range(400):
        r = thick / 2 * g.uniform(.68, 1.32)
        ys = grid[(grid >= -half + r) & (grid <= half - r)]
        z = np.full(len(ys), r)
        for y1, z1, r1 in got:
            d = (r + r1) ** 2 - (ys - y1) ** 2
            z = np.where(d > 0, np.maximum(z, z1 + np.sqrt(np.maximum(d, 0))), z)
        z = z + .10 * (ys / half) ** 2 * (len(got) > 12)                        # heaped in the middle
        i = int(z.argmin())
        if z[i] + r > high:
            break
        got.append((float(ys[i]), float(z[i]), r))
    return got


@drawn
def logs(v):
    s = bench(v, "LOG KNOT")
    L, seed = v.long, round(v.long * 10)
    thick = v.across if v.near else max(.45, v.across)
    rows = pile(2.40, v.tall, thick, seed)
    while len(rows) > v.pick(110, 80, 20):                               # a high pile of thin ones: thicker ones, as many as one can afford
        thick *= 1.12
        rows = pile(2.40, v.tall, thick, seed)
    g = np.random.default_rng([4, seed])
    n = v.pick(14, 8, 4)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    for i, (y, z, r) in enumerate(rows):
        a, b = -L / 2 + g.uniform(0, .10), L / 2 - g.uniform(0, .10)
        wob = 1 + .045 * np.sin(2 * t + g.uniform(0, 6)) + .03 * np.sin(3 * t + g.uniform(0, 6)) if v.near else 1.0
        m = v.pick(5, 2, 2)
        taper = g.choice([1, -1]) * .05
        bend = g.uniform(-.016, .016, 2) if v.near else (0, 0)
        rings = []
        for q in np.linspace(0, 1, m):
            e, c = r * .955 * wob * (1 + taper * (q - .5)), np.sin(np.pi * q)
            rings.append(np.stack([np.full(n, a + (b - a) * q), y + bend[0] * c + e * np.cos(t), z + bend[1] * c + e * np.sin(t)], 1))
        s.put(M.loft("LOG", "bark", rings, angle=50))
        for R, k in ((rings[0], -1), (rings[-1], 1)) if v.near else ():        # the sawn face, a hand's breadth lighter than the bark
            P = np.concatenate([(R.mean(0) + (R - R.mean(0)) * .93) + [k * .004, 0, 0], [R.mean(0) + [k * .004, 0, 0]]])
            j = np.arange(n)
            T = np.stack([j, (j + 1) % n, np.full(n, n)], 1)
            s.put(M.part("LOG END", "log_end", P, T if k > 0 else T[:, ::-1], 30))
    if v.near:
        lash(s, L, rows)
    s.boxes.append(((L, 2.4, v.tall * .92), (0, 0, v.tall * .46)))
    return s.ready()


# --------------------------------------------------------------------------------------------- pipes
def rows_of(v):
    """How many pipes lie beside each other below, how many rows: as many as the width and the height take."""
    d = v.across
    n = max(1, int(2.6 / d + 1e-6))
    k = 1
    while k < n and .1 + d + k * d * .866 <= 1.36 and d < 1.31:
        k += 1
    return n, k


def pipe_high(v):
    _n, k = rows_of(v)
    return .1 + v.across * (1 + .866 * (k - 1))


@drawn
def pipes(v):
    s = bench(v)
    L, r = v.long, v.across / 2 - .004
    n, k = rows_of(v)
    wall = max(.008, .022 * v.across)
    c = v.pick(36, 18, 8) if n * k < 14 else v.pick(22, 11, 6)
    t = np.linspace(0, 2 * np.pi, c, endpoint=False)
    mat = {"plain": "pipe", "coated": "black", "rust": "rust"}[v.skin]
    top = 0.0
    for row in range(k):
        for i in range(n - row):
            y, z = (i - (n - 1 - row) / 2) * v.across, .1 + v.across / 2 + row * v.across * .866
            ring = lambda q, x: np.stack([np.full(c, x), y + q * np.cos(t), z + q * np.sin(t)], 1)                       # noqa: E731
            bare = .16 if v.skin == "coated" and v.near else 0.0          # the coating stops before the ends, where they are welded
            R = [ring(r, -L / 2 + bare), ring(r, L / 2 - bare)]
            s.put(tubular("PIPE", mat, R))
            if bare:
                for e in (1, -1):
                    s.put(tubular("PIPE", "steel", [ring(r - .003, a) for a in sorted((e * (L / 2 - bare), e * L / 2))]))
            if v.near:
                s.put(tubular("PIPE", mat if not bare else "rust", [ring(r - wall, L / 2), ring(r - wall, -L / 2)]), *[tubular("PIPE RIM", "steel", [ring(r - .003, L / 2), ring(r - wall, L / 2)]), tubular("PIPE RIM", "steel", [ring(r - wall, -L / 2), ring(r - .003, -L / 2)])])
            else:
                for e in (1, -1):
                    P = np.concatenate([ring(r, e * L / 2), [[e * L / 2, y, z]]])
                    j = np.arange(c)
                    T = np.stack([j, (j + 1) % c, np.full(c, c)], 1)
                    s.put(M.part("PIPE END", "black", P, T if e > 0 else T[:, ::-1], 30))
            top = max(top, z + v.across / 2)
    half = n * v.across / 2
    for x in np.linspace(-L / 2 + min(1.2, L / 6), L / 2 - min(1.2, L / 6), max(2, round(L / 4.5))):
        timber(s, x, min(1.3, half + .02), 0, .1)
        if v.near:
            for e in (1, -1):                                             # wedges at the outer ones
                y = e * (half - v.across / 2)
                w = min(.16, .4 * v.across)
                y1, dz = y + e * .55 * v.across / 2, v.across / 2 * (1 - np.sqrt(1 - .55 ** 2))
                s.put(M.slab("WEDGE", "pallet", [(y1, .1), (y1 + e * w, .1), (y1 + e * w, .1 + dz + .05), (y1, .1 + dz)], FRONT, x - .05, x + .05, 0))
    if v.near:
        lash(s, L, [((i - (n - 1 - row) / 2) * v.across, .1 + v.across / 2 + row * v.across * .866, v.across / 2) for row in range(k) for i in range(n - row)])
    s.boxes.append(((L, 2 * half, top), (0, 0, top / 2)))
    return s.ready()


def tubular(name, mat, R):
    n = len(R[0])
    i = np.arange(n)
    j = (i + 1) % n
    return M.part(name, mat, np.concatenate(R), np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1)])[:, ::-1], 34)


# --------------------------------------------------------------------------------------------- plates
def plate_high(v):
    return round(.1 + v.sheets * .034, 3)


@drawn
def plates(v):
    s = bench(v)
    L, m = v.long, int(v.sheets)
    g = np.random.default_rng([9, m])
    for k in range(m if v.near else 1):
        d, e = g.uniform(-.045, .045, 2) if v.near else (0, 0)
        cut, w = g.uniform(0, .25) if v.near else 0, 1.22 - (g.uniform(0, .10) if v.near else 0)
        z0, z1 = (.1 + .034 * k, .1 + .034 * k + .030) if v.near else (.1, plate_high(v))
        s.put(M.slab("STEEL PLATE", ("rust", "discrust", "steel", "rust")[int(g.integers(0, 4))] if v.near else "rust", rect(-L / 2 + .06 + d, -w + e, L / 2 - .06 - cut + min(d, 0), w + min(e, 0), 0), TOP, z0, z1, v.pick(.002, 0, 0), seg=1))
    top = plate_high(v)
    for x in np.linspace(-L / 2 + min(.8, L / 6), L / 2 - min(.8, L / 6), max(2, round(L / 2.2))):
        timber(s, x, 1.24, 0, .1)
    if v.near:
        for x in np.linspace(-L / 2 + 1.0, L / 2 - 1.0, max(2, round(L / 3.5))) + .2:
            for q in (1, -1):                                          # chains over it with their tensioner
                s.put(tube("LASH CHAIN", "chain", [(x, q * 1.25, .01), (x, q * 1.262, top - .01), (x, q * 1.22, top + .010), (x, 0, top + .010)], .010, v.pick(7, 5, 3)))
            s.put(tube("CHAIN TENSIONER", "tap_yellow", [(x, .25, top + .022), (x, .58, top + .022)], .020, v.pick(9, 5, 4)))
        s.close(M.slab("PLATE LABEL", "plate_white", rect(L / 2 - 1.1, -.5, L / 2 - .8, -.29, 0), TOP, top - .003, top - .0008, 0))
    s.boxes.append(((L, 2.4, top), (0, 0, top / 2)))
    return s.ready()


# --------------------------------------------------------------------------------------------- a coil in its cradle
@drawn
def coil(v):
    s = bench(v)
    r, w = v.across / 2, .625
    t = np.radians(35)
    foot = .10                                                              # the lowest point of the coil
    for k in (1, -1):
        # a wedge of oak beams, held by a steel shoe
        x0, x1 = k * r * np.sin(t) * .72, k * min(r * 1.0, r * np.sin(t) + .24)
        z = lambda x: foot + r - np.sqrt(max(r * r - min(abs(x), r * np.sin(t)) ** 2, 0)) - .002                    # noqa: E731
        s.put(M.slab("CRADLE BEAM", "pallet", [(x0, .02), (x1, .02), (x1, z(x1) + .02), (k * r * np.sin(t), z(x1)), (x0, z(x0))], SIDE, -w - .05, w + .05, v.pick(.005, 0, 0), seg=1))
        if v.near:
            for y in (-w * .6, w * .6):
                s.put(M.slab("CRADLE SHOE", "castiron", [(x0 - k * .02, 0), (x1 + k * .012, 0), (x1 + k * .012, z(x1) * .8), (x1, z(x1) * .8), (x1, .02), (x0 - k * .02, .02)], SIDE, y - .05, y + .05, 0))
    for y in (-w * .6, w * .6):
        s.put(M.slab("CRADLE TIE", "castiron", rect(-r * .95, y - .05, r * .95, y + .05, 0), TOP, 0, .02, 0))
    s.put([p.moved(t=(0, 0, foot + r)) for p in G.coil(v, r - .004, 2 * w, round(100 * r))])
    if v.near:
        for y in (-w * .72, w * .72):                                      # chains through nothing: over it, down to the wagon
            a = np.linspace(np.radians(-10), np.radians(190), v.pick(19, 9, 5))
            s.put(tube("LASH CHAIN", "chain", [(r * .99, y, .02), *[((r + .012) * np.cos(q), y, foot + r + (r + .012) * np.sin(q)) for q in a], (-r * .99, y, .02)], .010, v.pick(6, 4, 3)))
    s.boxes.append(((1.7 * r, 2 * w, 1.7 * r), (0, 0, foot + r)))
    return s.ready()


# --------------------------------------------------------------------------------------------- a heavy piece
@drawn
def machine(v):
    """A machine under a grey sheet on skids: the sheet hangs in folds over edges one guesses, held by straps; skids and lifting eyes show below."""
    s = bench(v)
    L, w, h = v.long / 2, v.across / 2, v.tall
    skid = min(.32, .22 * h)
    for y in (-w * .62, w * .62):
        s.put(M.slab("SKID", "chassis", [(-L, .02), (-L + .12, 0), (L - .12, 0), (L, .02), (L, skid), (-L, skid)], SIDE, y - .10, y + .10, v.pick(.006, 0, 0), seg=1))
        if v.near:
            for x in (-L * .8, L * .8):
                s.put(revolve("LIFTING EYE", "tap_yellow", [(0, -.13), (.055, -.13), (.055, -.10), (.040, -.10), (.040, .10), (.055, .10), (.055, .13), (0, .13)], v.pick(18, 9, 6), "y").moved(t=(x, y + np.sign(y) * .06, skid * .55)))
    for x in np.linspace(-L * .8, L * .8, max(2, round(2 * L / 1.6))):
        s.put(M.slab("SKID BEAM", "chassis", rect(-w * .72, skid * .35, w * .72, skid - .01, 0), FRONT, x - .06, x + .06, 0))
    # the sheet: a height field over boxes under it, its skirt in folds
    n, m = v.pick((96, 60), (34, 22), (8, 6))
    g = np.random.default_rng([13, round(10 * L), round(10 * h)])
    lumps = [(-.02, .0, .97, .92, .60), (-.38, .05, .42, .72, 1.0), (.42, -.12, .36, .58, .80), (.10, .30, .16, .24, .92)]                 # (x, y, half long, half wide, height) as shares
    X, Y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing="ij")
    soft = lambda q: 1 / (1 + np.exp(-q))                                                                             # noqa: E731
    Z = np.zeros(X.shape)
    for cx, cy, a, b, top in lumps:
        d = np.minimum((a - np.abs(X - cx)) * L, (b - np.abs(Y - cy)) * w)
        Z = np.maximum(Z, top * soft(np.clip(d / .045 + 1.5, -30, 30)))
    wave = lambda q, seed: sum(a * np.sin(f * q + p) for a, f, p in zip((1, .8, .6, .5), np.random.default_rng([14, seed]).uniform((2.1, 4.3, 7.0, 11.0), (3.1, 5.9, 9.5, 15.0)), g.uniform(0, 6.3, 4))) / 2.2        # noqa: E731
    fx, fy = wave(X * L, 1), wave(Y * w, 2)
    folds = .020 * wave(X * L + .8 * Y * w, 3) + .012 * wave(Y * w - .5 * X * L, 4)
    lo = skid + .06
    Z = lo + (h - (.03 if v.near else 0) - lo) * Z + (folds if v.near else 0) * (Z > .05)
    edge = np.minimum((1 - np.abs(X)) * L, (1 - np.abs(Y)) * w)
    Z = np.where(edge < 1e-6, lo + .014 * wave(X * L + Y * w, 5), Z)
    P = np.stack([X * (L - .028 + .026 * fy * np.abs(X) ** 6), Y * (w - .028 + .026 * fx * np.abs(Y) ** 6), np.clip(Z, lo - .02, h)], 2)
    i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    T = np.concatenate([np.stack([i, i + m, i + m + 1], 1), np.stack([i, i + m + 1, i + 1], 1)])
    s.put(M.part("SHEET", "tarp_grey", P.reshape(-1, 3), T, 50), M.slab("SHEET DARK", "black", rect(-L * .93, -w * .9, L * .93, w * .9, 0), TOP, skid, skid + .02, 0))
    if v.near:
        for q in (-.72, -.12, .30, .78):                                  # ropes over it
            j = int(round((q + 1) / 2 * (n - 1)))
            line = [tuple(p) for p in P[j] + [0, 0, .012]]
            s.put(tube("LASHING", "strap", [(q * L, -w * 1.0, .05), *line, (q * L, w * 1.0, .05)], .012, v.pick(6, 4, 3), spline=0))
    s.boxes.append(((2 * L * .9, 2 * w * .9, h), (0, 0, h / 2)))
    return s.ready()


def long(lo, hi):
    return Number("long", "Length", lo, hi, .1)


MODULES = (
    Load("logs", "Logs", logs, version=2, weight=2, usual={"long": 4.0, "across": .30, "tall": 2.2}, fields=(long(2.0, 12.0), Number("across", "Logs across", .15, .7, .01), Number("tall", "Height of the pile", .5, 2.9, .05)), size=lambda v: (v.long, 2.4, v.tall), on="flat", full=16.0, most=60.0, gap=.3),
    Load("pipes", "Pipes", pipes, version=2, weight=2, usual={"long": 12.0, "across": .6}, fields=(long(3.0, 24.0), Number("across", "Pipe across", .2, 2.6, .05), Field("skin", "Their skin", (Option("plain", "Bare steel"), Option("coated", "Black coating"), Option("rust", "Rusty")))),
         size=lambda v: (v.long, 2.6, pipe_high(v)), on="flat", full=20.0, most=90.0, gap=.4),
    Load("plates", "Steel plates", plates, version=2, weight=2, usual={"long": 8.0, "sheets": 6}, fields=(long(3.0, 18.0), Number("sheets", "How many", 1, 20, 1, "")), size=lambda v: (v.long, 2.55, plate_high(v) + .05), on="flat", full=30.0, most=90.0, gap=.3),
    Load("coil", "Steel coil", coil, version=2, weight=2, usual={"across": 1.6}, fields=(Number("across", "Coil across", .9, 2.1, .05),), size=lambda v: (v.across + .06, 1.35, .13 + v.across), on="coil", full=20.0, most=45.0, gap=.5),
    Load("machine", "Heavy piece", machine, version=2, weight=1, usual={"long": 6.0, "across": 2.6, "tall": 2.6}, fields=(long(1.0, 16.0), Number("across", "Width", .5, 4.5, .05), Number("tall", "Height", .5, 4.2, .05)), size=lambda v: (v.long, v.across, v.tall), on="flat",
         full=40.0, most=400.0, gap=.4),
)
