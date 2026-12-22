"""Task 0800: the app's own ground tiles – three pictures per ground kind, worked out here from numbers
(no photo, nothing of anyone else): stones, clods and grass blades laid one by one on a tile that meets itself.

    ~/venv/bin/python tools/make_ground_tiles.py [--out <folder>] [kind …]        (all: about 40 s; needs bpy for WebP)

Writes to ``fresing_render/data/ground/``, each a tile of ``core/ground_looks`` ``tile`` metres that meets itself:
``<kind>.webp`` (1024 x 1024: the colour; alpha = the **order** in which its spots give way or hold out at a border, 1 = the
last to be covered), ``<kind>_relief.webp`` (its slopes to the right and up, its height;
alpha = the order smoothed, for how thick loose ground lies) and ``<kind>_far.webp`` (the first one coarse, for ground
far from the camera: ``G.FAR_TILES`` tiles long, laid anew from turned pieces so nothing in it comes back). ``fine.webp`` =
the grains and crumbs of a millimetre and more that every ground gets right at the camera (its slopes, and light and
dark). ``dirt`` is made only when named (no ground of the app yet).
"""

from __future__ import annotations

import os
import sys

import numpy as np

N = 1024
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from fresing_render.core import ground_looks as G  # noqa: E402

OUT = os.path.join(HERE, "fresing_render", "data", "ground")


def rough(rng, big: float, small: float = 2.0, slope: float = 1.6) -> np.ndarray:
    """A random surface without a seam: waves from ``big`` to ``small`` pixels, the fine ones weaker by ``slope``."""
    f = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.rfftfreq(N)[None])
    f[0, 0] = 1.0
    a = f ** -slope * (f >= 0.7 / big) * np.exp(-(f * small) ** 2)
    a[0, 0] = 0.0
    z = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((N, N))) * a, s=(N, N))
    return z / z.std()


def blur(z, px: float) -> np.ndarray:
    f = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.rfftfreq(N)[None])
    return np.fft.irfft2(np.fft.rfft2(z) * np.exp(-2 * (np.pi * f * px) ** 2), s=(N, N))


def unit(z, lo=1.5, hi=98.5) -> np.ndarray:
    a, b = np.percentile(z, (lo, hi))
    return np.clip((z - a) / (b - a), 0.0, 1.0)


def mixed(a, b, f) -> np.ndarray:
    f = np.asarray(f)[..., None]
    return np.asarray(a) * (1 - f) + np.asarray(b) * f


def stones(rng, h, col, count, small, big, dark, light, sunk=0.35, power=2.2, where=None):
    """``count`` angular stones of ``small`` … ``big`` pixels (many small, few big) put on ``h`` (pixels) and ``col``."""
    r = small * (1 - rng.random(count) * (1 - (small / big) ** power)) ** (-1 / power)
    for R in np.sort(r):
        cx, cy = rng.random(2) * N
        if where is not None and rng.random() > where[int(cy), int(cx)]:
            continue
        m = int(R * 1.5) + 2
        ys, xs = np.mgrid[-m:m + 1, -m:m + 1]
        t = rng.random() * np.pi
        u, v = xs * np.cos(t) + ys * np.sin(t), (ys * np.cos(t) - xs * np.sin(t)) * rng.uniform(1.0, 1.6)
        top = np.full(u.shape, rng.uniform(0.35, 0.6) * R)                      # a flat top cut by slanting sides
        sides = rng.integers(7, 11)
        for a in (np.arange(sides) + 0.85 * rng.random(sides)) / sides * 2 * np.pi:
            top = np.minimum(top, (R * rng.uniform(0.8, 1.1) - u * np.cos(a) - v * np.sin(a)) * rng.uniform(0.7, 1.8))
        on = top > 0
        iy, ix = (ys + int(cy)) % N, (xs + int(cx)) % N
        z = h[int(cy), int(cx)] - sunk * R * 0.5 + top + (u * rng.normal(0, 0.12) + v * rng.normal(0, 0.12))
        on &= z > h[iy, ix]
        shade = mixed(dark, light, np.full(u.shape, rng.random())) * rng.uniform(0.85, 1.1)
        h[iy[on], ix[on]] = z[on]
        col[iy[on], ix[on]] = shade[on]


def lumps_on(rng, h, col, count, small, big, dark, light, sunk=0.35, power=2.2, where=None):
    """``count`` crumbs and clods of soil on ``h``: rounded, knobbly, half sunk – no flat tops, no straight sides."""
    r = small * (1 - rng.random(count) * (1 - (small / big) ** power)) ** (-1 / power)
    knob = rough(rng, 16, 1.5, 1.1)
    for R in np.sort(r):
        cx, cy = rng.random(2) * N
        if where is not None and rng.random() > where[int(cy), int(cx)]:
            continue
        m = int(R * 1.6) + 2
        ys, xs = np.mgrid[-m:m + 1, -m:m + 1]
        a = np.arctan2(ys, xs)
        k = rng.integers(2, 5)
        rim = R * (1 + 0.16 * np.cos(k * a + rng.random() * 6.3) + 0.10 * np.cos((k + 3) * a + rng.random() * 6.3))
        d = np.hypot(xs, ys) / rim
        iy, ix = (ys + int(cy)) % N, (xs + int(cx)) % N
        top = rng.uniform(0.4, 0.7) * R * np.sqrt(np.clip(1 - d ** 2.2, 0, 1)) * (1 + 0.13 * knob[iy, ix])
        z = h[int(cy), int(cx)] - sunk * R * 0.5 + top
        on = (d < 1) & (z > h[iy, ix])
        shade = mixed(dark, light, np.clip(rng.random() + 0.16 * knob[iy, ix], 0, 1)) * rng.uniform(0.88, 1.08)
        h[iy[on], ix[on]] = z[on]
        col[iy[on], ix[on]] = shade[on]


def hollows(h, col, deep=0.55, px=5.0) -> np.ndarray:
    """The colour darker where the surface lies lower than round it (the light does not reach there)."""
    d = h - 0.5 * (blur(h, px) + blur(h, px * 3))
    return col * np.clip(1.0 + deep * np.clip(d / (2.0 * d.std()), -1.0, 0.45), 0.25, 1.3)[..., None]


def even(col, px=70.0, part=0.75) -> np.ndarray:
    """The colour without its big light and dark patches: those would show the tile's repeat from a crane (the shader
    adds slow ones of its own)."""
    g = col.mean(axis=2)
    return col * ((g.mean() / blur(g, px)) ** part)[..., None]


def sand(rng):
    """Dry loose sand: soft hollows and heaps, a few broken ripples, grains, a few small stones."""
    z = rough(rng, 500, 3, 2.0) * 3
    # what the wind leaves: small ridges across it that break off, fork and come and go (no even waves: they read as tyre
    # tracks), lumps where it is a little damp
    y, x = np.mgrid[:N, :N] / N
    wave = 2 * np.pi * (19 * x + 13 * y) + 7.0 * rough(rng, 260, 50, 2.0)
    z += (np.sin(wave) + 0.3 * np.sin(2 * wave + 0.8)) * 0.35 * np.maximum(rough(rng, 170, 40, 2.0) - 0.4, 0)
    z += np.maximum(rough(rng, 34, 4, 1.5) - 0.8, 0) * 0.7
    z += blur(rough(rng, 130, 40, 2.0), 10) * 1.6                              # low heaps, as it was shovelled or blown
    z -= blur(np.maximum(rough(rng, 110, 12, 2.0) - 0.9, 0), 7) * 2.6         # old prints, half filled again
    fine = rough(rng, 7, 1.0, 0.4)
    col = mixed((0.295, 0.204, 0.112), (0.450, 0.325, 0.191), unit(0.12 * z + 0.7 * rough(rng, 400, 6, 1.6) + 1.3 * fine))
    h = z + 0.35 * fine
    stones(rng, h, col, 700, 1.3, 6, (0.13, 0.10, 0.075), (0.45, 0.40, 0.33))
    return h, hollows(h, col, 0.2)


def crumbs(rng, wet=0.0):
    """Dirt and mud: a lumpy surface, clods, a few stones."""
    z = rough(rng, 500, 2.5, 1.75) * 6
    lumps = rough(rng, 90, 3, 1.5)
    z += np.maximum(lumps - 0.3, 0) * (4.0 - 1.5 * wet)
    z -= np.exp(-(rough(rng, 260, 6, 1.8) / 0.045) ** 2) * (1.6 - wet)          # cracks
    return z, lumps


def dirt(rng):
    """Dry dug-over soil: crumbs of every size up to clods of 10 cm, a few stones, fine dust in between."""
    h = rough(rng, 500, 8, 2.3) * 4 + rough(rng, 70, 3, 1.5) * 1.1
    lumps = unit(rough(rng, 260, 20, 1.7))
    fine = rough(rng, 10, 1.2, 0.6)
    col = mixed((0.085, 0.054, 0.032), (0.165, 0.110, 0.067), unit(fine + 0.8 * rough(rng, 300, 4, 1.6)))
    h += 0.3 * fine
    dark, light = (0.058, 0.035, 0.020), (0.200, 0.134, 0.083)
    lumps_on(rng, h, col, 16000, 1.4, 6, dark, light, 0.5, 2.0, 0.25 + 0.75 * lumps)            # crumbs
    lumps_on(rng, h, col, 1300, 6, 26, (0.080, 0.050, 0.030), (0.180, 0.120, 0.074), 0.6, 2.4, 0.08 + lumps ** 2)  # clods
    lumps_on(rng, h, col, 6000, 1.3, 4, dark, light, 0.3, 2.0)                                     # … and what fell off them
    stones(rng, h, col, 260, 1.6, 9, (0.14, 0.12, 0.10), (0.33, 0.29, 0.23), 0.7)                 # stones
    h += 0.5 * rough(rng, 14, 1.5, 1.0) * unit(h)
    return h, hollows(h, col, 0.75, 4.0)


def mud(rng):
    """Damp heavy soil: smeared lumps with a skin, pressed flat in places, crumbs between them, darker where it is wet."""
    h = rough(rng, 500, 8, 2.3) * 4 + rough(rng, 120, 5, 1.8) * 1.6
    fine = rough(rng, 8, 1.2, 0.6)
    col = mixed((0.060, 0.040, 0.025), (0.098, 0.067, 0.043), unit(fine + 0.7 * rough(rng, 300, 4, 1.5)))
    where = unit(rough(rng, 200, 20, 1.8))
    lumps_on(rng, h, col, 1500, 7, 34, (0.056, 0.037, 0.023), (0.108, 0.074, 0.048), 0.8, 2.2, 0.1 + 0.9 * where)
    h = blur(h, 1.5)
    lumps_on(rng, h, col, 9000, 1.5, 6, (0.050, 0.033, 0.021), (0.112, 0.077, 0.050), 0.6, 2.2, 0.15 + 0.85 * where)
    low = np.percentile(h, 14)                                                 # water stood here: flat, smooth, dark
    wet = np.clip((low - blur(h, 3)) / 1.5 + 0.5, 0, 1)
    h = np.maximum(h, low + 0.15 * (h - low)) + 0.3 * fine * (1 - 0.8 * wet)
    col = mixed(col, (0.044, 0.030, 0.019), 0.6 * wet)
    stones(rng, h, col, 110, 2, 8, (0.09, 0.08, 0.065), (0.20, 0.175, 0.145), 0.8)
    return h, hollows(h, col, 0.6, 4.0)


def gravel(rng):
    h = rough(rng, 400, 4, 1.8) * 1.5
    fine = rough(rng, 10, 1.2, 0.5)
    col = mixed((0.110, 0.094, 0.075), (0.230, 0.203, 0.168), unit(h + 1.5 * fine))
    h += 0.4 * fine
    stones(rng, h, col, 21000, 2.0, 11, (0.130, 0.120, 0.106), (0.400, 0.375, 0.335), 0.7, 2.6)
    stones(rng, h, col, 60, 11, 24, (0.170, 0.160, 0.145), (0.370, 0.350, 0.320), 0.8)
    return h, hollows(h, col, 0.6, 3.0)


def grass(rng):
    """Turf of single tufts; the third answer is the order they come in where grass meets another ground (1 = the
    first tuft to stand there alone, 0 = the bare soil between them, which only closed grass shows)."""
    h = rough(rng, 400, 4, 1.8) * 2.0
    col = mixed((0.045, 0.034, 0.018), (0.105, 0.080, 0.046), unit(h + 2 * rough(rng, 10, 1.2, 0.6)))
    order = np.zeros((N, N))
    m = 1500                                                       # tufts, spread evenly, some on runners
    cx, cy = _even_points(rng, m)
    turn = rng.random(m)
    lush = unit(rough(rng, 300, 20, 1.6))[cy.astype(int) % N, cx.astype(int) % N]
    size = rng.gamma(5.0, 0.2, m) * (0.65 + 0.7 * lush)
    tone, dry = rng.normal(0.5, 0.24, m), rng.random(m)
    blades = (26 + 60 * size).astype(int)
    t = np.repeat(np.arange(m), blades)
    n = len(t)
    a = rng.random(n) * 2 * np.pi
    r = np.abs(rng.normal(0, 7.5, n)) * size[t]
    x, y = cx[t] + r * np.cos(a), cy[t] + r * np.sin(a)
    lean = a + rng.normal(0, 0.7, n)                               # (they fall outwards)
    long = rng.uniform(8, 30, n) * (0.55 + 0.5 * size[t])
    tall = rng.uniform(5, 13, n) * (0.5 + 0.6 * size[t])
    bend = rng.normal(0, 0.55, n)
    u = np.clip(tone[t] + rng.normal(0, 0.2, n), 0, 1)
    tip = mixed((0.056, 0.112, 0.016), (0.165, 0.250, 0.046), u)
    dead = rng.random(n) < np.where(dry[t] < 0.16, 0.75, 0.12)
    tip[dead] = mixed((0.170, 0.135, 0.062), (0.330, 0.275, 0.145), rng.random(int(dead.sum())))
    px, py, pz, pc, po = [], [], [], [], []
    for s in np.linspace(0, 1, 40):
        d = lean + bend * s
        for w in ((0,), (1,)) if s < 0.75 else ((0,),):
            px.append(x + long * s * np.cos(d) + w[0] * np.abs(np.sin(d)))
            py.append(y + long * s * np.sin(d) + w[0] * np.abs(np.cos(d)))
            pz.append(h[y.astype(int) % N, x.astype(int) % N] + tall * (0.25 + 1.6 * s - 0.85 * s * s))
            pc.append(tip * (0.30 + 0.70 * min(1.0, 1.7 * s)))
            po.append(0.22 + 0.78 * turn[t])
    ix, iy = np.concatenate(px).astype(int) % N, np.concatenate(py).astype(int) % N
    pz, pc, po = np.concatenate(pz), np.concatenate(pc), np.concatenate(po)
    o = np.argsort(pz, kind="stable")                                         # (the highest is written last)
    h[iy[o], ix[o]], col[iy[o], ix[o]], order[iy[o], ix[o]] = pz[o], pc[o], po[o]
    order += (order == 0) * 0.18 * unit(h)
    return h, hollows(h, col, 0.45, 3.0), order


def _even_points(rng, m):
    """``m`` points no two of which lie close together (on a tile that meets itself), a third of them in strings."""
    side = int(np.ceil(np.sqrt(m)))
    g = (np.stack(np.meshgrid(np.arange(side), np.arange(side)), -1).reshape(-1, 2) + 0.5) * N / side
    g = g[rng.permutation(len(g))[:m]] + rng.normal(0, 0.36 * N / side, (m, 2))
    return g[:, 0], g[:, 1]


def slabs(rng, count, longer=1.6, wander=10.0) -> tuple:
    """The tile broken into ``count`` angular pieces, ``longer`` one way: per point which piece, how far (pixels) from its
    middle both ways, and how far from the joint to the next piece."""
    y, x = np.mgrid[:N, :N].astype(float)
    x, y = x + wander * rough(rng, 150, 10, 2.2), y + wander * rough(rng, 150, 10, 2.2)
    cx, cy = _even_points(rng, count)
    first, second = np.full((N, N), 1e9), np.full((N, N), 1e9)
    which, U, V = np.zeros((N, N), int), np.zeros((N, N)), np.zeros((N, N))
    c, s = np.cos(0.5), np.sin(0.5)
    for k in range(count):
        dx, dy = (x - cx[k] + N / 2) % N - N / 2, (y - cy[k] + N / 2) % N - N / 2
        u, v = (dx * c + dy * s) / longer, dy * c - dx * s
        d = np.hypot(u, v)
        on = d < first
        second = np.where(on, first, np.minimum(second, d))
        first = np.where(on, d, first)
        which[on], U[on], V[on] = k, dx[on], dy[on]
    return which, U, V, second - first


def rock(rng):
    """Bedrock: slabs that lie a little askew with joints between them, chipped edges, flakes broken off, lichen."""
    n = 20
    which, u, v, edge = slabs(rng, n, 2.3, 5.0)
    lie = rng.normal(0, 0.022, (n, 2))
    z = rng.normal(0, 3.2, n)[which] + u * lie[which, 0] + v * lie[which, 1]
    small, us, vs, chip = slabs(rng, 210, 2.0, 7.0)                              # thinner layers, broken off in places
    gone = (rng.random(210) < 0.45)[small]
    z -= gone * (2.0 + 1.5 * rng.random(210)[small])
    z += rough(rng, 200, 1.4, 1.5) * 1.6
    z -= 1.6 * np.exp(-chip / 2.5) * np.clip(rough(rng, 200, 30, 2.0) + 0.3, 0, 1)
    open_ = np.clip(0.30 + 0.60 * rough(rng, 260, 30, 2.0), 0.06, 1.4)            # a joint gapes here and is shut there
    z -= 9.0 * open_ * np.exp(-(edge / (3.5 + 3.0 * open_)) ** 2) + 2.2 * np.exp(-edge / 16.0)
    fine = rough(rng, 12, 1.0, 0.7)
    tone = rng.normal(0.5, 0.17, n)[which] + 0.10 * rng.normal(0, 1, 210)[small]
    col = mixed((0.098, 0.089, 0.077), (0.215, 0.200, 0.176), np.clip(tone + 0.13 * fine + 0.10 * rough(rng, 120, 3, 1.4), 0, 1))
    lichen = np.clip((rough(rng, 90, 2, 1.3) - 1.0) * 2.5, 0, 0.75)
    col = mixed(col, (0.235, 0.232, 0.190), lichen)
    rust = np.clip((rough(rng, 220, 6, 1.8) - 0.9) * 1.2, 0, 0.6)
    col = mixed(col, (0.165, 0.118, 0.074), rust)
    col = mixed(col, (0.060, 0.048, 0.035), np.clip(1.3 * open_ * np.exp(-(edge / 5.0) ** 2), 0, 0.9))
    z = blur(z, 2.5) + 0.35 * fine                                                # (edges worn round: they are real relief)
    stones(rng, z, col, 900, 1.6, 9, (0.085, 0.077, 0.066), (0.205, 0.190, 0.168), 0.5)
    return z, hollows(z, col, 0.55, 4.0)


def asphalt(rng):
    h = rough(rng, 6, 1.4, 0.6) * 0.5
    col = mixed((0.030, 0.031, 0.033), (0.062, 0.062, 0.063), unit(h + 0.8 * rough(rng, 400, 3, 1.5)))
    stones(rng, h, col, 26000, 1.6, 4.5, (0.040, 0.040, 0.041), (0.125, 0.122, 0.118), 0.9, 3.0)
    return h, hollows(h, col, 0.35, 2.0), swept(rng, h)


def swept(rng, h) -> np.ndarray:
    """The order in which a flat made ground is covered: in lobes and streaks the way the wind blows, its stones last."""
    a = rough(rng, 220, 14, 1.9)
    lee = sum(np.roll(a, (int(k * np.sin(WIND)), int(k * np.cos(WIND))), (0, 1)) for k in range(0, 60, 5)) / 12
    d = h - blur(h, 6)
    return ranked(lee / lee.std() + 0.45 * rough(rng, 60, 5, 1.5) + 0.45 * d / d.std())


def concrete(rng):
    h = rough(rng, 400, 1.6, 1.3)
    col = mixed((0.270, 0.262, 0.243), (0.440, 0.430, 0.402), unit(rough(rng, 500, 2, 1.7) + 0.35 * rough(rng, 8, 1.2, 0.6)))
    pits = rough(rng, 9, 2.2, 0.4) > 3.1
    h[pits] -= 3
    col[pits] *= 0.6
    return h, col, swept(rng, h)


def snow(rng):
    h = rough(rng, 500, 4, 2.0) * 3 + 0.12 * rough(rng, 8, 1.2, 0.6)
    return h, mixed((0.760, 0.790, 0.840), (0.900, 0.910, 0.930), unit(h))


def heaps(rng) -> np.ndarray:
    """How far loose ground still reaches as grains and small heaps: 0 nothing, 1 the middle of a heap."""
    h = np.maximum(rough(rng, 60, 4, 1.4) - 0.9, 0) * 1.1
    dust = rough(rng, 9, 1.5, 0.5)
    h += np.maximum(dust - 0.9, 0) * 0.8 * unit(rough(rng, 200, 20, 1.6))
    col = np.zeros((N, N, 3))
    stones(rng, h, col, 5200, 1.2, 5, (0, 0, 0), (0, 0, 0), 0.0, 2.4)
    grain = unit(rough(rng, 5, 0.8, 0.2), 0.5, 99.5)       # (and everywhere its edge is one of single grains …)
    drifts = unit(rough(rng, 240, 14, 1.7))                # … in drifts of a hand's width and more
    return np.clip(0.42 * grain + 0.42 * drifts + 0.45 * h / 2.6, 0, 1)


WIND = 0.6                                                 # rad: loose ground comes to rest behind what stands in it


def rest(h) -> np.ndarray:
    """In what order a ground is buried under loose ground, 0 … 1 = the share that is covered by then: hollows and the lee of
    clods first, the tops of clods and stones last."""
    near = blur(h, 5)
    lee = -np.inf                                          # the height of what stands upwind, less with the distance
    for k in range(6, 46, 5):
        up = np.roll(near, (int(round(k * np.sin(WIND))), int(round(k * np.cos(WIND)))), (0, 1))
        lee = np.maximum(lee, up - 0.25 * k)
    z = h - blur(h, 9)
    z = z / z.std() - 0.8 * np.clip((blur(lee, 2) - h) / z.std(), 0, 1.5)
    mid = blur(h, 9) - blur(h, 40)
    z += 0.5 * mid / mid.std()
    return ranked(z)


def ranked(z) -> np.ndarray:
    """0 … 1 by how many of the tile's points lie lower."""
    out = np.empty(N * N)
    out[np.argsort(z.ravel(), kind="stable")] = np.linspace(0, 1, N * N)
    return out.reshape(N, N)


def with_slopes(h) -> np.ndarray:
    """The height with its slopes to the right and up beside it (red, green, blue): the shader reads the relief instead
    of working it out (a Bump node does everything before it three times more)."""
    z = blur(h, 0.6)
    out = [h]
    for axis in (1, 0):
        d = (np.roll(z, -1, axis) - np.roll(z, 1, axis)) / 2
        out.append(np.clip(0.5 + 0.5 * d / G.SLOPE, 0, 1))
    return np.stack(out, axis=2)


KINDS = {f.__name__: f for f in (grass, gravel, sand, asphalt, concrete, rock, mud, snow, dirt)}


def srgb(a) -> np.ndarray:
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def fine() -> np.ndarray:
    """What lies between the pictures' own points: grains and crumbs, as slopes (red, green) and light and dark (blue)."""
    rng = np.random.default_rng(820)
    h = rough(rng, 40, 1.2, 0.9) * 1.2
    col = np.full((N, N, 3), 0.5) + 0.06 * rough(rng, 5, 1.0, 0.4)[..., None]
    lumps_on(rng, h, col, 15000, 2.2, 15, (0.30, 0.30, 0.30), (0.72, 0.72, 0.72), 0.5, 2.3)
    lumps_on(rng, h, col, 9000, 1.8, 5, (0.25, 0.25, 0.25), (0.85, 0.85, 0.85), 0.3, 2.0)
    g = hollows(h, col, 0.5, 4.0)[..., 0]
    g = g - blur(g, 40) + 0.5
    return np.dstack([with_slopes(h / 6.0)[..., 1:], np.clip(0.5 + 0.17 * (g - g.mean()) / g.std(), 0, 1)])


def laid(a, times: int, side: int) -> np.ndarray:
    """``a`` (a tile that meets itself) laid out ``times`` as long, ``side`` points: from round pieces of it about a metre
    across, each from another place, turned and mirrored – so what one tile would repeat does not come back."""
    rng = np.random.default_rng(830)
    n, one = side, len(a)
    cells = times * 5
    step = n / cells
    J, I = np.mgrid[:n, :n]
    ragged = np.kron(rng.random((n // 4, n // 4)), np.ones((4, 4)))
    ragged = np.fft.irfft2(np.fft.rfft2(ragged - 0.5) * np.exp(-(np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]) * 9) ** 2), s=(n, n))
    ragged /= ragged.std()
    out, sum_ = np.zeros((n, n, a.shape[2])), np.zeros((n, n))
    r = int(step * 1.35)
    for j in range(cells):
        for i in range(cells):
            cy, cx = ((np.array([j, i]) + 0.5 + rng.uniform(-0.28, 0.28, 2)) * step).astype(int)
            y, x = np.mgrid[-r:r + 1, -r:r + 1]
            t = rng.integers(0, 4)
            u, v = [(x, y), (-y, x), (-x, -y), (y, -x)][t]
            u = u * rng.choice((-1, 1))
            sy, sx = rng.integers(0, one, 2)
            piece = a[(v + sy) % one, (u + sx) % one]
            jj, ii = (y + cy) % n, (x + cx) % n
            w = np.exp(9.0 * (1.0 - np.hypot(x, y) / step + 0.10 * ragged[jj, ii])) * (np.hypot(x, y) <= r)
            out[jj, ii] += w[..., None] * piece * np.array([rng.uniform(0.95, 1.05)] * 3 + [1.0])
            sum_[jj, ii] += w
    return out / sum_[..., None]


def smaller(a, side: int) -> np.ndarray:
    k = N // side
    return a.reshape(side, k, side, k, -1).mean(axis=(1, 3))


def steps(a, n: int) -> np.ndarray:
    """``a`` in ``n`` steps: a WebP keeps its alpha exactly, and that was the larger part of the files."""
    return np.round(a * n) / n


def save(path: str, a: np.ndarray, quality: int) -> None:
    """A WebP of the numbers as they are (three channels, or four)."""
    import bpy
    side = len(a)
    im = bpy.data.images.new("tile", side, side, alpha=a.shape[2] == 4)
    im.colorspace_settings.name, im.alpha_mode = "Non-Color", "CHANNEL_PACKED"
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones((side, side, 1))], axis=2)
    im.pixels.foreach_set(a.astype(np.float32).ravel())
    im.filepath_raw, im.file_format = path, "WEBP"
    im.save(filepath=path, quality=quality)
    bpy.data.images.remove(im)


def make(kind: str, out: str) -> None:
    rng = np.random.default_rng(800 + list(KINDS).index(kind))
    h, col, *order = KINDS[kind](rng)
    order = order[0] if order else rest(h)
    if kind == "sand":                                     # (nothing stands out of sand: how its last grains lie)
        order = heaps(np.random.default_rng(809))
    os.makedirs(out, exist_ok=True)
    col = even(np.clip(col, 0.002, 1))
    save(os.path.join(out, f"{kind}.webp"), np.dstack([srgb(col), steps(order, 50)]), 88)
    save(os.path.join(out, f"{kind}_relief.webp"), np.dstack([with_slopes(unit(h, 0.5, 99.5))[..., (1, 2, 0)],
                                                                     steps(ranked(blur(order, 9)), 50)]), 92)
    far = laid(smaller(np.dstack([col, order]), G.FAR_PIXELS // G.FAR_TILES), G.FAR_TILES, G.FAR_PIXELS)
    save(os.path.join(out, f"{kind}_far.webp"), np.dstack([srgb(far[..., :3]), steps(far[..., 3], 20)]), 60)


if __name__ == "__main__":
    args = sys.argv[1:]
    folder = OUT
    if "--out" in args:
        i = args.index("--out")
        folder = args[i + 1]
        del args[i:i + 2]
    for k in args or (*(k for k in KINDS if k != "dirt"), "fine"):
        if k == "fine":
            save(os.path.join(folder, "fine.webp"), smaller(fine(), 512), 90)
        else:
            make(k, folder)
