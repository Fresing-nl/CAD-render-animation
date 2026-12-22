"""Task 0800: the app's own ground tiles – a colour and a height picture per ground kind, worked out here from numbers
(no photo, nothing of anyone else): stones, clods and grass blades laid one by one on a tile that meets itself.

    ~/venv/bin/python tools/make_ground_tiles.py [--out <folder>] [kind …]        (all: about 20 s; needs bpy for JPEG)

Writes ``<kind>_colour.jpg`` / ``<kind>_height.jpg`` (height and slopes; 1024 x 1024, a tile of ``core/ground_looks`` ``tile`` metres) and
``grains_height.jpg`` (the single grains and small heaps loose ground ends in) to ``fresing_render/data/ground/``.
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
        for a in np.sort(rng.random(rng.integers(8, 12))) * 2 * np.pi:
            top = np.minimum(top, (R * rng.uniform(0.8, 1.1) - u * np.cos(a) - v * np.sin(a)) * rng.uniform(0.7, 1.8))
        on = top > 0
        iy, ix = (ys + int(cy)) % N, (xs + int(cx)) % N
        z = h[int(cy), int(cx)] - sunk * R * 0.5 + top + (u * rng.normal(0, 0.12) + v * rng.normal(0, 0.12))
        on &= z > h[iy, ix]
        shade = mixed(dark, light, np.full(u.shape, rng.random())) * rng.uniform(0.85, 1.1)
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
    z = rough(rng, 500, 3, 2.0) * 3
    y, x = np.mgrid[:N, :N] / N
    bend = rough(rng, 500, 40, 2.4)
    z += np.sin(2 * np.pi * (15 * x + 5 * y) + 1.7 * bend) * 0.5 * unit(rough(rng, 300, 60, 2.0)) ** 2
    z -= np.maximum(rough(rng, 110, 12, 2.0) - 0.9, 0) * 2.4                  # old prints, half filled again
    fine = rough(rng, 10, 1.2, 0.6)
    col = mixed((0.300, 0.205, 0.112), (0.450, 0.325, 0.190), unit(0.6 * z + 1.2 * rough(rng, 400, 6, 1.6) + 0.8 * fine))
    h = z + 0.28 * fine
    stones(rng, h, col, 420, 1.3, 5, (0.16, 0.13, 0.10), (0.45, 0.40, 0.33))
    return h, hollows(h, col, 0.35)


def crumbs(rng, wet=0.0):
    """Dirt and mud: a lumpy surface, clods, a few stones."""
    z = rough(rng, 500, 2.5, 1.75) * 6
    lumps = rough(rng, 90, 3, 1.5)
    z += np.maximum(lumps - 0.3, 0) * (4.0 - 1.5 * wet)
    z -= np.exp(-(rough(rng, 260, 6, 1.8) / 0.045) ** 2) * (1.6 - wet)          # cracks
    return z, lumps


def dirt(rng):
    h, lumps = crumbs(rng)
    fine = rough(rng, 12, 1.2, 0.7)
    col = mixed((0.066, 0.039, 0.022), (0.158, 0.100, 0.060), unit(h + 3.0 * rough(rng, 300, 4, 1.5) + 2.5 * fine))
    h += 0.5 * fine
    stones(rng, h, col, 2600, 1.6, 15, (0.070, 0.043, 0.026), (0.150, 0.098, 0.060), 0.6)         # clods
    stones(rng, h, col, 330, 1.6, 9, (0.12, 0.10, 0.08), (0.30, 0.26, 0.21), 0.6)                 # stones
    return h, hollows(h, col)


def mud(rng):
    h, lumps = crumbs(rng, 1.0)
    h = np.maximum(blur(h, 2.0), np.percentile(h, 12))
    fine = rough(rng, 20, 2.0, 1.0)
    col = mixed((0.045, 0.030, 0.019), (0.118, 0.080, 0.051), unit(h + 3.0 * rough(rng, 300, 5, 1.6) + fine))
    stones(rng, h, col, 900, 2, 14, (0.055, 0.037, 0.024), (0.115, 0.078, 0.050), 0.8)
    stones(rng, h, col, 90, 2, 8, (0.11, 0.10, 0.08), (0.24, 0.21, 0.18), 0.8)
    return h, hollows(h, col, 0.45)


def gravel(rng):
    h = rough(rng, 400, 4, 1.8) * 1.5
    fine = rough(rng, 10, 1.2, 0.5)
    col = mixed((0.110, 0.094, 0.075), (0.230, 0.203, 0.168), unit(h + 1.5 * fine))
    h += 0.4 * fine
    stones(rng, h, col, 21000, 2.0, 11, (0.130, 0.120, 0.106), (0.400, 0.375, 0.335), 0.7, 2.6)
    stones(rng, h, col, 60, 11, 24, (0.170, 0.160, 0.145), (0.370, 0.350, 0.320), 0.8)
    return h, hollows(h, col, 0.6, 3.0)


def grass(rng):
    h = rough(rng, 400, 4, 1.8) * 2.5
    col = mixed((0.030, 0.026, 0.013), (0.085, 0.070, 0.040), unit(h + 2 * rough(rng, 10, 1.2, 0.6)))
    n = 60000
    thick = unit(rough(rng, 260, 12, 1.7) + 1.0 * rough(rng, 60, 10, 1.4))
    x, y = rng.random(n) * N, rng.random(n) * N
    d = thick[y.astype(int), x.astype(int)]
    keep = rng.random(n) < 0.12 + 1.1 * d
    x, y, d = x[keep], y[keep], d[keep]
    n = len(x)
    lean = rough(rng, 300, 30, 2.0)[y.astype(int), x.astype(int)] * 1.1 + rng.normal(0, 0.8, n)
    long, turn = rng.uniform(16, 42, n) * (0.6 + 0.6 * d), rng.normal(0, 0.35, n)
    tall = rng.uniform(8, 22, n) * (0.45 + 0.8 * d)
    kind = rng.random(n)
    tone = 0.75 * rng.random(n) + 0.25 * d
    tip = mixed((0.066, 0.098, 0.018), (0.215, 0.255, 0.070), tone)
    dead = kind < 0.13
    tip[dead] = mixed((0.170, 0.135, 0.062), (0.310, 0.255, 0.130), rng.random(int(dead.sum())))
    px, py, pz, pc = [], [], [], []
    for s in np.linspace(0, 1, 48):
        a = lean + turn * s
        for w in ((0, 0), (1, 0)) if s < 0.7 else ((0, 0),):
            px.append(x + long * s * np.cos(a) + w[0] * np.abs(np.sin(a)))
            py.append(y + long * s * np.sin(a) + w[0] * np.abs(np.cos(a)))
            pz.append(h[y.astype(int), x.astype(int)] + tall * (1.6 * s - 0.75 * s * s))
            pc.append(tip * (0.35 + 0.65 * min(1.0, 1.6 * s)))
    ix, iy = np.concatenate(px).astype(int) % N, np.concatenate(py).astype(int) % N
    pz, pc = np.concatenate(pz), np.concatenate(pc)
    o = np.argsort(pz, kind="stable")                                         # (the highest is written last)
    h[iy[o], ix[o]], col[iy[o], ix[o]] = pz[o], pc[o]
    return h, hollows(h, col, 0.45, 3.0)


def rock(rng):
    z = rough(rng, 500, 1.6, 1.7) * 10
    step = rough(rng, 420, 10, 2.0)
    z += np.floor(step * 2.2 + 0.25 * rough(rng, 60, 3, 1.4)) * 4.5             # layers broken off
    z -= np.exp(-(rough(rng, 420, 5, 1.8) / 0.03) ** 2) * 9
    col = mixed((0.105, 0.095, 0.084), (0.310, 0.285, 0.258), unit(0.5 * z + 6 * rough(rng, 300, 1.5, 1.2)))
    stones(rng, z, col, 1500, 2, 16, (0.13, 0.12, 0.105), (0.30, 0.275, 0.25), 0.7)
    return z, hollows(z, col, 0.55)


def asphalt(rng):
    h = rough(rng, 6, 1.4, 0.6) * 0.5
    col = mixed((0.030, 0.031, 0.033), (0.062, 0.062, 0.063), unit(h + 0.8 * rough(rng, 400, 3, 1.5)))
    stones(rng, h, col, 26000, 1.6, 4.5, (0.040, 0.040, 0.041), (0.125, 0.122, 0.118), 0.9, 3.0)
    return h, hollows(h, col, 0.35, 2.0)


def concrete(rng):
    h = rough(rng, 400, 1.6, 1.3)
    col = mixed((0.270, 0.262, 0.243), (0.440, 0.430, 0.402), unit(rough(rng, 500, 2, 1.7) + 0.35 * rough(rng, 8, 1.2, 0.6)))
    pits = rough(rng, 9, 2.2, 0.4) > 3.1
    h[pits] -= 3
    col[pits] *= 0.6
    return h, col


def snow(rng):
    h = rough(rng, 500, 4, 2.0) * 3 + 0.12 * rough(rng, 8, 1.2, 0.6)
    return h, mixed((0.760, 0.790, 0.840), (0.900, 0.910, 0.930), unit(h))


def grains(rng):
    """How far loose ground still reaches as grains and small heaps: 0 nothing, 1 the middle of a heap."""
    h = np.maximum(rough(rng, 60, 4, 1.4) - 0.9, 0) * 1.1
    dust = rough(rng, 9, 1.5, 0.5)
    h += np.maximum(dust - 0.9, 0) * 0.8 * unit(rough(rng, 200, 20, 1.6))
    col = np.zeros((N, N, 3))
    stones(rng, h, col, 5200, 1.2, 5, (0, 0, 0), (0, 0, 0), 0.0, 2.4)
    return np.clip(h / 2.6, 0, 1), None


def with_slopes(h) -> np.ndarray:
    """The height with its slopes to the right and up beside it (red, green, blue): the shader reads the relief instead
    of working it out (a Bump node does everything before it three times more)."""
    z = blur(h, 0.6)
    out = [h]
    for axis in (1, 0):
        d = (np.roll(z, -1, axis) - np.roll(z, 1, axis)) / 2
        out.append(np.clip(0.5 + 0.5 * d / G.SLOPE, 0, 1))
    return np.stack(out, axis=2)


KINDS = {f.__name__: f for f in (grass, gravel, sand, asphalt, concrete, rock, mud, snow, dirt, grains)}


def save(path: str, a: np.ndarray, colour: bool) -> None:
    """A JPEG of the numbers: colours as the screen shows them (sRGB), heights as they are."""
    import bpy
    if colour:
        a = np.clip(a, 0, 1)
        a = np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)
    elif a.ndim == 2:
        a = np.repeat(a[..., None], 3, axis=2)
    im = bpy.data.images.new("tile", N, N)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.concatenate([a, np.ones((N, N, 1))], axis=2).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = path, "JPEG"
    im.save(filepath=path, quality=88 if colour else 92)
    bpy.data.images.remove(im)


def make(kind: str, out: str) -> None:
    h, col = KINDS[kind](np.random.default_rng(800 + list(KINDS).index(kind)))
    os.makedirs(out, exist_ok=True)
    if col is None:
        save(os.path.join(out, f"{kind}_height.jpg"), h, False)
        return
    save(os.path.join(out, f"{kind}_height.jpg"), with_slopes(unit(h, 0.5, 99.5)), False)
    save(os.path.join(out, f"{kind}_colour.jpg"), even(np.clip(col, 0.002, 1)), True)


if __name__ == "__main__":
    args = sys.argv[1:]
    folder = OUT
    if "--out" in args:
        i = args.index("--out")
        folder = args[i + 1]
        del args[i:i + 2]
    for k in args or [k for k in KINDS if k != "dirt"]:
        make(k, folder)
