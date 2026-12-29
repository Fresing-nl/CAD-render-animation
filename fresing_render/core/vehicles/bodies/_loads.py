"""What lies on open bodies (task 0883h, no Blender): pallets, cable drums, pipes, beams, timber, heaps. Places as in ``_open.Bed``."""
from __future__ import annotations

import math

import numpy as np

from ..kit import Part, bar, vertex_normals
from ..trailer_parts import revolve
from ._open import Bed


def _draw(*key) -> np.random.Generator:
    return np.random.default_rng([int(k) for k in key])


def heap(s: Bed, d0, d1, half, edge, top, mat, node="body", lumps=.05, peaks=1, foot=None):
    """Loose material: its surface, ``edge`` high along the walls and ``top`` in the middle. ``half`` = half its width. ``foot`` = (floor, steepness): no wall
    behind it, it slopes down to the floor at its rear end."""
    nd, ny = (max(8, round((d1 - d0) / .09)), 26) if s.close else (max(6, round((d1 - d0) / .24)), 11) if s.near else (4, 5)
    g = _draw(7, round(100 * (d1 - d0)), peaks)
    u, w = np.linspace(0, 1, nd), np.linspace(-1, 1, ny)
    U, W = np.meshgrid(u, w, indexing="ij")
    hill = np.abs(np.cos(np.pi * (U * peaks - .5))) ** .8 if peaks > 1 else np.clip(1 - (2 * U - 1) ** 4, 0, 1)
    Z = edge + (top - edge) * np.minimum(hill, 1) * (1 - np.abs(W) ** 1.7)
    for size, much in ((.9, .7), (.35, .5), (.14, .3)):                                    # lumps of three sizes
        a, b = max(3, int((d1 - d0) / size)), max(3, int(2 * half / size))
        R = g.random((a + 1, b + 1)) - .5
        ia, ib = U * a * .999, (W + 1) / 2 * b * .999
        i, j = ia.astype(int), ib.astype(int)
        fa, fb = ia - i, ib - j
        fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)
        Z += lumps * much * ((R[i, j] * (1 - fa) + R[i + 1, j] * fa) * (1 - fb) + (R[i, j + 1] * (1 - fa) + R[i + 1, j + 1] * fa) * fb) * (1 - np.abs(W) ** 8)
    if foot:
        Z = np.minimum(Z, foot[0] + .01 + (d1 - d0) * (1 - U) * foot[1] * (1 - .10 * np.abs(W)))
    P = np.stack([-(d0 + (d1 - d0) * U), half * W, Z], 2).reshape(-1, 3)
    a = (np.arange(nd - 1)[:, None] * ny + np.arange(ny - 1)[None]).ravel()
    T = np.concatenate([np.stack([a, a + ny, a + ny + 1], 1), np.stack([a, a + ny + 1, a + 1], 1)])
    if np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]])[2] < 0:
        T = T[:, ::-1]
    s.add(Part("LOAD " + mat.upper(), mat, P, T, vertex_normals(P, T), node))


def pallet(s: Bed, d, y, z, goods=1.1, film=True, seed=0):
    """A pallet of 0.80 x 1.20 m lying across, with cartons in film on it."""
    a, b, c, e = d + .01, d + .79, y - .60, y + .60
    if s.near:
        for q in np.linspace(a, b - .10, 5 if s.close else 3):
            s.box("PALLET BOARD", "pallet", (q, q + .10), (c, e), (z + .122, z + .144), .003 if s.close else 0)
        for w in (c + .07, y, e - .07):
            s.box("PALLET BLOCK", "pallet", (a, b), (w - .05, w + .05), (z + .022, z + .10) if s.close else (z, z + .122), 0)
            if s.close:
                s.box("PALLET BOARD", "pallet", (a, b), (w - .05, w + .05), (z, z + .022), .003)
                s.box("PALLET BOARD", "pallet", (a, b), (w - .06, w + .06), (z + .10, z + .122), .003)
    else:
        s.box("PALLET", "pallet", (a, b), (c, e), (z, z + .144), 0)
    top = z + .146 + goods
    if not s.near:
        s.box("GOODS", "carton", (a + .02, b - .02), (c + .02, e - .02), (z + .146, top), 0)
        return
    g = _draw(3, seed)
    rows = max(1, round(goods / .30))
    for k in range(rows):
        z0, z1 = z + .146 + goods * k / rows, z + .146 + goods * (k + 1) / rows
        for i in range(2 if s.close else 1):
            for j in range(3):
                m = .004 * g.random()
                L, W = (b - a - .04) / (2 if s.close else 1), (e - c - .04) / 3
                s.box("GOODS", "carton", (a + .02 + L * i + .002 + m, a + .02 + L * (i + 1) - .002), (c + .02 + W * j + .002, c + .02 + W * (j + 1) - .002 - m), (z0 + .002, z1 - .002), .006)
    if film:
        for q in (.25, .62):                                                               # two bands of film round it
            s.box("GOODS BAND", "film", (a + .012, b - .012), (c + .012, e - .012), (z + .146 + goods * q, z + .146 + goods * q + .05), .008)


def pallets(s: Bed, d0, d1, w, z, seed=0):
    """Rows of two, of unlike heights, from the front wall to the rear."""
    g = _draw(5, seed, round(10 * (d1 - d0)))
    n = int((d1 - d0) / .82)
    rows = [d0 + .82 * k for k in range(n)]
    if not s.close and n > 5:
        rows = rows if not s.near else rows[:n]
    for k, d in enumerate(rows):
        for y in (.61, -.61):
            high = float(g.choice([.72, .95, 1.20]))
            if k == n - 1 and y < 0:
                continue
            pallet(s, d, y, z, high, True, k * 2 + (y > 0))


def drum(s: Bed, d, z, r, wide, y=0.0, full=.82, cable="black"):
    """A wooden cable drum standing on its flanges, its axle across the truck."""
    c, n = z + r, 40 if s.close else 16 if s.near else 8
    h, core = wide / 2, r * .45
    out = r * full
    if s.near:                                                                             # the cable's turns
        k = max(5, min(int((wide - .12) / .055), 22 if s.close else 6))
        prof = [(core, -h + .06)]
        for q in range(k):
            a, b = -h + .06 + (wide - .12) * q / k, -h + .06 + (wide - .12) * (q + 1) / k
            prof += [(out - .022, a + .002), (out - .004, a + (b - a) * .25), (out, (a + b) / 2), (out - .004, a + (b - a) * .75)]
        prof += [(out - .022, h - .06), (core, h - .06)]
    else:
        prof = [(core, -h + .06), (out, -h + .06), (out, h - .06), (core, h - .06)]
    at = (s.x(d), y, c)
    s.add(revolve("DRUM CABLE", cable, prof, n, angle=50).moved(t=at))
    for k in (1, -1):
        a, b = (h - .06, h) if k > 0 else (-h, -h + .06)
        s.add(revolve("DRUM FLANGE", "pallet", [(.05, a), (r - .006, a), (r, a + .006), (r, b - .006), (r - .006, b), (.05, b)], n, closed=True, angle=30).moved(t=at))
        f = b if k > 0 else a
        if s.near:
            s.add(revolve("DRUM HUB", "steel", [(.05, f), (.05, f + k * .012), (.14, f + k * .012), (.14, f)][::k], 16, angle=30).moved(t=at))
        if s.close:                                                                        # the planks' joints and the long bolts
            for q in np.arange(-r + .16, r, .16):
                m = math.sqrt(max(0, r * r - q * q)) - .02
                if m > .1 and abs(q) > .15:
                    s.box("DRUM JOINT", "dark", (d + q - .0015, d + q + .0015), (y + f, y + f + k * .0012), (c - m, c + m), 0)
            for q in range(6):
                t = q * math.pi / 3
                s.box("DRUM BOLT", "steel", (d + core * .9 * math.cos(t) - .02, d + core * .9 * math.cos(t) + .02), (y + f, y + f + k * .018), (c + core * .9 * math.sin(t) - .02, c + core * .9 * math.sin(t) + .02), .004)
    for q in (1, -1):                                                                      # wedges fore and aft
        s.side_plate("DRUM WEDGE", "wood", [(d + q * r * .34, z), (d + q * r * .75, z), (d + q * r * .75, z + r * .26)], (y + h - .10, y + h), both=False)
        s.side_plate("DRUM WEDGE", "wood", [(d + q * r * .34, z), (d + q * r * .75, z), (d + q * r * .75, z + r * .26)], (y - h, y - h + .10), both=False)


def drums(s: Bed, d0, d1, z):
    """As many as fit, large ones first."""
    room, d, k = d1 - d0, d0, 0
    sizes = (1.0, .85, 1.0, .70)
    while k < 5:
        r = sizes[k % 4]
        if d + 2 * r > d0 + room + 1e-6:
            r = .70
            if d + 2 * r > d0 + room + 1e-6:
                break
        drum(s, d + r, z, r, 1.25 if r > .8 else 1.05, 0.0, (.84, .78, .88, .80)[k % 4], ("black", "orange_plate", "black", "black")[k % 4])
        strap(s, d + r, 0, z, z + 2 * r, r)
        d += 2 * r + .14
        k += 1


def strap(s: Bed, d, _y, z, top, r):
    """A chain-like strap over a drum down to both edges."""
    if s.near:
        for q in (-.35, .35):
            s.tube("LOAD STRAP", "strap", [(d + q * r * 1.5, 1.20, z - .05), (d + q * r, .64, top - r * .07), (d + q * r, -.64, top - r * .07), (d + q * r * 1.5, -1.20, z - .05)], .012, 6, flat=.35)


def packed(half, high, r, seed=0, vary=0.0):
    """Middles and radii of round things lying in a box ``2 half`` wide, filled to ``high``: rows that rest in the gaps of the row below."""
    g, out = _draw(11, seed, round(1000 * r)), []
    step, z, k = 2 * r, r, 0
    n = int((2 * half) / step)
    wide = 2 * half / n
    while z + r <= high + 1e-6:
        m = n - k % 2
        for i in range(m):
            q = r * (1 - vary * g.random())
            out.append(((i - (m - 1) / 2) * wide, z - (r - q), q))
        z += math.sqrt(max((2 * r) ** 2 - (wide / 2) ** 2, .5 * r * r))
        k += 1
    return out


def tree(s: Bed, name, d0, d1, y, z, r, seed):
    """A log: bark, a little crooked and tapered, its cut ends light."""
    g = _draw(13, seed)
    n, k = (14, 7) if s.close else (7, 2) if s.near else (5, 2)
    a, b = d0 + .18 * g.random(), d1 - .22 * g.random()
    t = np.linspace(0, 1, k)
    taper = (1 - .12 * t) if g.random() < .5 else (.88 + .12 * t)
    P = [(a + (b - a) * f, y + .25 * (r - r * q) + (.010 * math.sin(7 * f + seed) if s.near else 0), z - (r - r * q)) for f, q in zip(t, taper)]
    s.add(_tube(name, "bark", [(s.x(d), y_, z_) for d, y_, z_ in P], r * taper, n))
    for f, d, q in ((0, a, taper[0]), (1, b, taper[-1])):
        k_ = 1 if f == 0 else -1
        s.add(revolve("LOG END", "log_end", [(0, k_ * .004), (r * q * .93, k_ * .004), (r * q * .97, -k_ * .002)], n, "x", 50).moved(t=(s.x(d), P[0 if f == 0 else -1][1], P[0 if f == 0 else -1][2])))


def _tube(name, mat, pts, r, n):
    from ..kit import tube
    return tube(name, mat, pts, r, n)


def logs(s: Bed, d0, d1, half, z, high, r=.17):
    pile = packed(half, high, r, 2, .30)
    for k, (y, h, q) in enumerate(pile):
        if not s.near and (abs(y) < half - 2.2 * r and h < high - 3.2 * r):
            continue                                                                       # hidden in the middle
        tree(s, "LOG", d0, d1, y, z + h, q * .985, k)
    return max(h + q for _y, h, q in pile)


def pipes(s: Bed, d0, d1, half, z, high, r=.16, mat="pipe"):
    """Steel pipes, open at both ends."""
    n = 28 if s.close else 14 if s.near else 6
    if r < .10:                                                                            # thin ones are many
        n = 14 if s.close else 6 if s.near else 4
    L = d1 - d0
    for k, (y, h, q) in enumerate(packed(half, high, r, 4)):
        w = q * .93
        if not s.near and r < .10 and k % 3:
            continue
        if s.near and (r >= .10 or s.close):
            prof = [(w, -L / 2), (q * .99, -L / 2), (q * .99, L / 2), (w, L / 2)]
            p = revolve("PIPE", mat, prof, n, "x", 40, closed=True)
        else:
            p = revolve("PIPE", mat, [(0, -L / 2), (q, -L / 2), (q, L / 2), (0, L / 2)], n, "x", 40)
        s.add(p.moved(t=(s.x((d0 + d1) / 2), y, z + h)))


def beams(s: Bed, d0, d1, half, z, layers=2, high=.30, wide=.30, mat="rust"):
    """Rolled steel beams (300 x 300 mm) side by side, wood between the layers."""
    n = int(2 * half / (wide + .02))
    t, f = .011, .019
    r = 0 if not s.close else .027
    H = [(-wide / 2, 0), (wide / 2, 0), (wide / 2, f), (t / 2 + r, f), (t / 2, f + r), (t / 2, high - f - r), (t / 2 + r, high - f), (wide / 2, high - f), (wide / 2, high), (-wide / 2, high), (-wide / 2, high - f),
         (-t / 2 - r, high - f), (-t / 2, high - f - r), (-t / 2, f + r), (-t / 2 - r, f), (-wide / 2, f)]
    H = H if s.close else [H[i] for i in (0, 1, 2, 4, 5, 7, 8, 9, 10, 12, 13, 15)]
    g = _draw(17, n, layers)
    for q in range(layers):
        zz = z + q * (high + .08)
        for d in np.linspace(d0 + .5, d1 - .5, 4):
            s.box("DUNNAGE", "wood", (d - .04, d + .04), (-half, half), (zz, zz + .078), .004)
        for i in range(n - q):
            y = (i - (n - q - 1) / 2) * (wide + .02)
            a, b = d0 + .10 * g.random(), d1 - .30 * g.random()
            s.add(bar("STEEL BEAM", mat, [(s.x(a), y, zz + .078), (s.x(b), y, zz + .078)], [(v, -u) for u, v in H], (0, 0, 1.0)))


def bundles(s: Bed, d0, d1, half, z, mat="rust"):
    """Reinforcing bars in bundles, held by wire."""
    k = 0
    for y in np.linspace(-half + .22, half - .22, 4):
        for (a, h, r) in packed(.18, .26, .045 if s.close else .07 if s.near else .13, 6):
            k += 1
            s.tube("STEEL BAR", mat, [(d0 + .02 * (k % 5), y + a, z + .08 + h), (d1 - .03 * (k % 7), y + a, z + .08 + h)], r * .96, 7 if s.close else 5)
        if s.near:
            for d in np.linspace(d0 + .6, d1 - .6, 4):
                s.box("BAR WIRE", "steel", (d - .006, d + .006), (y - .195, y + .195), (z + .075, z + .36), .002)
    for d in np.linspace(d0 + .4, d1 - .4, 4):
        s.box("DUNNAGE", "wood", (d - .04, d + .04), (-half, half), (z, z + .078), .004)


def over(s: Bed, places, half, z, top, inside=None):
    """Straps across a load from edge to edge, drawn tight, with a ratchet on the left."""
    if not s.near:
        return
    w = inside or half - .08
    for d in places:
        P = [(d, half + .006, z - .06), (d, w + .012, top - .02), (d, w - .05, top + .010), (d, -w + .05, top + .010), (d, -w - .012, top - .02), (d, -half - .006, z - .06)]
        s.add(bar("LOAD STRAP", "strap", [(s.x(a), y, c) for a, y, c in P], [(-.002, -.025), (.002, -.025), (.002, .025), (-.002, .025)], _outwards(P)))
        s.box("LOAD RATCHET", "galv", (d - .035, d + .035), (half - .040, half - .008), (z + .16, z + .30), .008)


def _outwards(P):
    """The side of a strap that looks away from the load, for each point."""
    return np.array([[0, 1.0, .05], [0, .8, .6], [0, .25, 1.0], [0, -.25, 1.0], [0, -.8, .6], [0, -1.0, .05]])[:len(P)]
