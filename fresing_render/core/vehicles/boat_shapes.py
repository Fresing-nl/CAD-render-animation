"""Four boats that travel on a trailer (task 0884h): a motor yacht, a sailing yacht with its fin, an inflatable with a hard bottom, a work boat.

Their hulls are laid over long lines (keel, chine, sheer) so that length and beam are numbers. x = 0 the bow, growing to the stern; z = 0 the lowest point of the
keel. The boats of ``core/boats`` (0837c, 0892) take their place as soon as they are there: ``trailer_loads/boats.given`` puts any hull on a trailer.
"""
from __future__ import annotations

import math

import numpy as np

from . import boat_fit

_up = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1)                 # noqa: E731


def lines(kind: str, long: float, beam: float, t):
    """At t (0 the bow … 1 the stern): (keel z, chine y, chine z, sheer y, sheer z, how round between them 0 … 1); z above the hull's own lowest point."""
    t = np.asarray(t, float)
    if kind == "sail":
        deep, free = .046 * long, .105 * long
        wide = np.sin(np.pi / 2 * _up(t, -.015, .56) ** .82) * (1 - .26 * _up(t, .60, 1.0) ** 1.8)
        keel = deep * (_up(-t, -.44, 0.0) ** 2.1 * 1.75 + .95 * _up(t, .55, 1.0) ** 1.7)
        sheer = deep + free + .022 * long * _up(-t, -.55, 0) ** 1.6 + .004 * long * _up(t, .7, 1)
        keel = np.minimum(keel, sheer - .02)
        return keel, None, None, beam / 2 * wide, sheer, 1.0
    high, rise = {"motor": (.118, .046), "rib": (.095, .050), "work": (.150, .060)}[kind]
    if kind == "motor":
        high = .118 * long + .30
    elif kind == "rib":
        high = .075 * long + .42
    else:
        high = .12 * long + .55
    full = {"motor": .54, "rib": .40, "work": .36}[kind]
    sheer = high + rise * long * _up(-t, -.62, 0) ** 1.7
    stem = {"motor": .26, "rib": .22, "work": .13}[kind]
    keel = sheer * _up(-t, -stem, 0) ** 1.9 * .985
    ys = beam / 2 * np.sin(np.pi / 2 * _up(t, -.004, full) ** .62) * (1 - .06 * _up(t, .6, 1))
    yc = beam / 2 * {"motor": .86, "rib": .74, "work": .90}[kind] * np.sin(np.pi / 2 * _up(t, .03, full + .12) ** .95)
    yc = np.maximum(yc, .03)                                          # (a stem has a width)
    ys = np.maximum(ys, .05)
    dead = np.radians({"motor": 19, "rib": 23, "work": 15}[kind] + 32 * _up(-t, -.55, 0) ** 1.4)
    zc = np.minimum(keel + yc * np.tan(dead), keel + .84 * (sheer - keel))
    return keel, yc, zc, ys, sheer, 0.0


def sections(kind, long, beam, stations: int, round_: int):
    """Rings of the hull, stern to bow open at the top: (stations, points, 3), left sheer over the keel to the right sheer."""
    t = np.concatenate([np.linspace(0, .12, max(3, stations // 5), endpoint=False), np.linspace(.12, 1, stations - max(3, stations // 5))])
    keel, yc, zc, ys, zs, _r = lines(kind, long, beam, t)
    out = []
    for k, q in enumerate(t):
        if yc is None:
            a = np.linspace(0, np.pi / 2, round_)
            tight = 1.18 + .5 * (1 - min(1, q / .4))                  # finer towards the bow
            y = ys[k] * np.sin(a) ** tight
            z = keel[k] + (zs[k] - keel[k]) * (1 - np.cos(a) ** .92)
        else:
            m = max(2, round_ // 2)
            f = np.linspace(0, 1, m)
            y = np.concatenate([yc[k] * f, [yc[k] + min(.05, .2 * yc[k])], yc[k] + min(.05, .2 * yc[k]) + (ys[k] - yc[k] - min(.05, .2 * yc[k])) * np.linspace(0, 1, m)[1:] ** .72])
            z = np.concatenate([keel[k] + (zc[k] - keel[k]) * f ** 1.12, [zc[k] + .004], zc[k] + .004 + (zs[k] - zc[k] - .004) * np.linspace(0, 1, m)[1:]])
        x = np.full(len(y), q * long)
        half = np.column_stack([x, y, z])
        out.append(np.vstack([half[::-1], (half * [1, -1, 1])[1:]]))
    return np.array(out)


def skin(R, deck=True):
    """(points, triangles) of rings: the skin, the stern, and a flat deck between the two edges."""
    k, n = R.shape[:2]
    V = R.reshape(-1, 3)
    i = np.arange(n - 1)
    T = [np.concatenate([np.stack([q * n + i, (q + 1) * n + i, (q + 1) * n + i + 1], 1), np.stack([q * n + i, (q + 1) * n + i + 1, q * n + i + 1], 1)]) for q in range(k - 1)]
    m = (n - 1) // 2
    q = np.arange(m)
    for e, way in ((0, -1), ((k - 1) * n, 1)):                        # the narrow stem and the stern: across from one side to the other
        T += [np.stack([e + q, e + n - 1 - q, e + n - 2 - q], 1)[:, ::way], np.stack([e + q[:-1], e + n - 2 - q[:-1], e + q[:-1] + 1], 1)[:, ::way]]
    if deck:
        q = np.arange(k - 1)
        a, b = q * n, q * n + n - 1
        T.append(np.concatenate([np.stack([a, b, b + n], 1), np.stack([a, b + n, a + n], 1)]))
    T = np.concatenate(T)
    A, B, C = (V[T[:, j]] for j in range(3))
    if np.einsum("ij,ij->i", A - V.mean(0), np.cross(B - A, C - A)).sum() < 0:
        T = T[:, ::-1]
    return V, T


def draught(long: float) -> float:
    """What the fin of a sailing yacht reaches below its hull."""
    return round(.115 * long + .02, 3)


def fin(long: float) -> tuple:
    """The fin's section lines [(z above its foot, front, rear, half thickness)] and the bulb: (from, to, radius)."""
    h, m = draught(long), .455 * long
    c0, c1 = .105 * long, .15 * long
    rows = [(.0, m - .01 * long, m - .01 * long + c0, .062), (.12, m - .008 * long, m - .008 * long + c0, .060), (h, m - .02 * long, m - .02 * long + c1, .085), (h + .10, m - .025 * long, m - .025 * long + c1 * 1.05, .11)]
    return rows, (m - .045 * long, m + .125 * long, .022 * long)


def fin_rings(long: float, n: int = 16):
    out = []
    for z, a, b, r in fin(long)[0]:
        s = np.linspace(0, 1, n // 2 + 1)
        y = r * 2.6 * np.sqrt(s) * (1 - s) * (1 + .3 * s)
        x = a + (b - a) * s
        out.append(np.vstack([np.column_stack([x, y, np.full(len(s), z)]), np.column_stack([x[-2:0:-1], -y[-2:0:-1], np.full(len(s) - 2, z)])]))
    return np.array(out)


def closed(R):
    """(points, triangles) of closed rings with flat ends."""
    k, n = R.shape[:2]
    V, i = R.reshape(-1, 3), np.arange(n)
    j = (i + 1) % n
    T = [np.concatenate([np.stack([q * n + i, q * n + j, (q + 1) * n + j], 1), np.stack([q * n + i, (q + 1) * n + j, (q + 1) * n + i], 1)]) for q in range(k - 1)]
    c = len(V)
    V = np.vstack([V, R[0].mean(0), R[-1].mean(0)])
    T += [np.stack([np.full(n, c), j, i], 1), np.stack([np.full(n, c + 1), (k - 1) * n + i, (k - 1) * n + j], 1)]
    return V, np.concatenate(T)


def bulb_rings(long: float, n: int = 12, m: int = 9):
    a, b, r = fin(long)[1]
    out = []
    for s in np.linspace(.0, 1, m):
        q = r * (2.3 * math.sqrt(s) * (1 - s) ** .75 + .012)
        w = np.linspace(0, 2 * np.pi, n, endpoint=False)
        z = r * .62 + .62 * q * np.sin(w)
        out.append(np.column_stack([np.full(n, a + (b - a) * s), 1.15 * q * np.cos(w), np.maximum(z, 0)]))
    return np.array(out)


def body(kind):
    """The hull with what hangs below it, for the pads and the blocks."""
    def make(long, beam):
        V, T = skin(sections(kind, long, beam, 34, 11))
        if kind == "sail":
            V = V + [0, 0, draught(long)]
            for R in (fin_rings(long), bulb_rings(long)):
                W, U = closed(R)
                T, V = np.vstack([T, U + len(V)]), np.vstack([V, W])
        return V, T
    return make


for _k in ("motor", "sail", "rib", "work"):
    boat_fit.SHAPES[_k] = body(_k)
