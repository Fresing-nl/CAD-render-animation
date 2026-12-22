"""PROTOTYPE of study 0828 (never merged): the sea floor of two regions at two depths, on 0805's builder.

``FLOORS`` are 0805 floors with their own colours; ``LOOK`` is what 0805 has no setting for yet: the water's colour, how
daylight is filtered on its way down, the stones' colours, which plants and animals stand there. ``use(key)`` puts them
in place for this Blender session (a build task makes them values of the scene instead). Units: metres, linear RGB."""

from __future__ import annotations

import math

import numpy as np

from . import ocean_floor as F
from .plant_shapes import MeshBuf, fbm, icosphere, tube

LIME = ((0.42, 0.37, 0.27), (0.50, 0.45, 0.34), (0.33, 0.29, 0.21), (0.38, 0.32, 0.22), (0.46, 0.42, 0.33),
        (0.27, 0.25, 0.19), (0.54, 0.49, 0.38), (0.36, 0.33, 0.25))
GRANITE = ((0.105, 0.100, 0.095), (0.24, 0.20, 0.17), (0.165, 0.085, 0.060), (0.26, 0.115, 0.080), (0.15, 0.14, 0.12),
           (0.050, 0.052, 0.050), (0.30, 0.25, 0.20), (0.13, 0.12, 0.10))

FLOORS = {f.key: f for f in (
    F.Floor("GULF_10", "Gulf, 10 m", "Pale shell sand, seagrass meadows and coral heads", (0.50, 0.43, 0.30), (0.39, 0.33, 0.225),
            waves=0.26, mega=0.05, hollows=0.10, ledges=0.0, ripples=0.020, gravel=0.18, rock=0.0, pits=0.0,
            pebbles=0.10, shells=0.30, stones=0.05, boulders=0.05, boulder_size=(0.4, 1.3), bare=0.28, banks=0.12, muck=0.40),
    F.Floor("GULF_40", "Gulf, 40 m", "Muddy shell sand with burrows and mounds, hardly a plant", (0.30, 0.27, 0.20), (0.215, 0.195, 0.150),
            waves=0.18, mega=0.0, hollows=0.10, ledges=0.0, ripples=0.004, gravel=0.12, rock=0.0, pits=1.0,
            pebbles=0.03, shells=0.36, stones=0.008, boulders=0.0, boulder_size=(0.3, 0.6), bare=0.25, banks=0.16, muck=0.10),
    F.Floor("BALTIC_10", "Baltic, 10 m", "Boulders and cobbles left by the ice, with mussels and dark red weed", (0.120, 0.105, 0.072),
            (0.066, 0.060, 0.044), waves=0.34, mega=0.0, hollows=0.16, ledges=0.0, ripples=0.003, gravel=0.72, rock=0.0,
            pits=0.0, pebbles=0.75, shells=0.30, stones=0.95, boulders=0.95, boulder_size=(0.6, 2.4), bare=0.12, banks=0.08,
            muck=0.16, clay=0.05),
    F.Floor("BALTIC_40", "Baltic, 40 m", "Soft dark mud, a few burrows, now and then a stone", (0.050, 0.046, 0.034),
            (0.026, 0.025, 0.020), waves=0.20, mega=0.0, hollows=0.10, ledges=0.0, ripples=0.0, gravel=0.0, rock=0.0,
            pits=1.0, pebbles=0.012, shells=0.03, stones=0.012, boulders=0.015, boulder_size=(0.4, 0.9), bare=0.18,
            banks=0.0, muck=0.32, clay=0.10),
)}

_NONE = dict.fromkeys(F.PLANTS, 0.0)
LOOK = {
    "GULF_10": dict(water=(0.030, 0.235, 0.270), clarity=16.0, floor=(0.30, 0.52, 0.52), k=(0.20, 0.05, 0.045), stone=LIME,
                    plants=_NONE, grass=0.055, heads=0.45, head="coral", shelly=0.7, pan=((0.30, 0.25, 0.17), (0.42, 0.36, 0.26))),
    "GULF_40": dict(water=(0.012, 0.105, 0.150), clarity=14.0, floor=(0.24, 0.44, 0.50), k=(0.20, 0.05, 0.045), stone=LIME,
                    plants=_NONE, grass=0.0, heads=0.0, head="coral", shelly=0.7, pan=((0.21, 0.18, 0.13), (0.30, 0.26, 0.20))),
    "BALTIC_10": dict(water=(0.040, 0.075, 0.028), clarity=6.0, floor=(0.30, 0.33, 0.17), k=(0.20, 0.10, 0.22), stone=GRANITE,
                      plants={"kelp": 0.0, "bush": 0.35, "red": 1.0, "turf": 1.0}, grass=0.0, heads=0.14, head="mussel bed",
                      shelly=0.15, pan=None),
    "BALTIC_40": dict(water=(0.016, 0.034, 0.017), clarity=5.0, floor=(0.24, 0.30, 0.17), k=(0.20, 0.10, 0.22), stone=GRANITE,
                      plants=_NONE, grass=0.0, heads=0.0, head="mussel bed", shelly=0.0, pan=None),
}
SWAP = {"GULF_10": {}, "GULF_40": {}, "BALTIC_10": {"bush": "wrack", "red": "furcel", "turf": "mussel mat"}, "BALTIC_40": {}}


def seagrass(variant: int) -> MeshBuf:
    """A tuft of narrow strap leaves, 1 m high at scale 1 (0.12 – 0.3 m in the picture), bent over by the current."""
    rng = np.random.default_rng(1500 + variant)
    b = MeshBuf()
    for _ in range((13, 10, 16)[variant]):
        a = rng.uniform(0, 2 * math.pi)
        r = 0.45 * math.sqrt(rng.random())
        p = F._bent((r * math.cos(a), r * math.sin(a), -0.04), rng.uniform(0.6, 1.25), rng.uniform(1.0, 1.5), a, 6, rng, 0.10)
        t = rng.uniform(0, math.pi)
        F._ribbon(b, p, np.array((0.022, 0.028, 0.029, 0.028, 0.024, 0.008)), (-math.sin(t), math.cos(t), 0.0), "seagrass")
    return b


def coral(variant: int) -> MeshBuf:
    """A coral head about 1 m across: 0, 1 lumpy domes, 2 a low plate of lobes, 3 thick fingers, 4 a small group."""
    rng = np.random.default_rng(1600 + variant)
    b = MeshBuf()
    v, f = icosphere(4)

    def dome(at, r, high, lumps, seed):
        p = v * 3.1
        n = (fbm(p[:, 0], p[:, 1], 1.0, 3, seed) + fbm(p[:, 1], p[:, 2], 1.0, 3, seed + 5) + fbm(p[:, 2], p[:, 0], 1.0, 3, seed + 9)) / 3
        q = v * (1.0 + lumps * n)[:, None] * (r, r * rng.uniform(0.8, 1.0), r * high)
        q[:, 2] = np.maximum(q[:, 2], -0.10)
        b.add(q + (*at, 0.02), f, "coral")
    if variant in (0, 1):
        dome((0.0, 0.0), 0.46, (0.85, 0.62)[variant], (0.42, 0.65)[variant], 40 + variant)
    elif variant == 2:
        for k in range(9):
            a, r = 2.4 * k, 0.12 * math.sqrt(k)
            dome((r * math.cos(a), r * math.sin(a)), rng.uniform(0.13, 0.20), rng.uniform(0.7, 1.1), 0.35, 50 + k)
    elif variant == 3:
        for _ in range(46):
            a, r = rng.uniform(0, 2 * math.pi), 0.34 * math.sqrt(rng.random())
            root = np.array((0.6 * r * math.cos(a), 0.6 * r * math.sin(a), -0.05))
            tip = np.array((1.35 * r * math.cos(a), 1.35 * r * math.sin(a), rng.uniform(0.28, 0.5) * (1.25 - r)))
            mid = 0.5 * (root + tip) + rng.normal(0, 0.02, 3)
            tube(b, [root, mid, tip, tip + (tip - mid) * 0.12], [0.034, 0.032, 0.026, 0.008], "coral", 7)
    else:
        for k, (x, y, r) in enumerate(((-0.24, 0.05, 0.24), (0.20, -0.14, 0.19), (0.16, 0.22, 0.14), (-0.08, -0.28, 0.11))):
            dome((x, y), r, rng.uniform(0.6, 0.95), 0.5, 60 + k)
    return b


def _mussels(b, rng, count, wide, heap, long):
    for _ in range(count):
        r, a = wide * math.sqrt(rng.random()), rng.uniform(0, 2 * math.pi)
        c = np.array((r * math.cos(a), r * math.sin(a), heap * (1.0 - (r / wide) ** 2) * rng.uniform(0.4, 1.0)))
        v, f = _MUSSEL
        s = long * rng.uniform(0.6, 1.15)
        q = rng.normal(size=4)
        w, x, y, z = q / np.linalg.norm(q)
        R = np.array(((1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)),
                      (2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)),
                      (2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y))))
        b.add((v * s) @ R.T + c, f, "mussel")


def _one():
    v, f = icosphere(1)
    t = 0.5 * (v[:, 0] + 1.0)                 # pointed at one end
    k = 0.35 + 0.65 * np.sqrt(np.clip(t, 0, 1))
    return np.column_stack([v[:, 0] * 0.5, v[:, 1] * 0.27 * k, v[:, 2] * 0.19 * k]), f


_MUSSEL = _one()


def mussel_bed(variant: int) -> MeshBuf:
    """A clump of mussels on the ground, 1 m across at scale 1 (0.15 – 0.5 m in the picture)."""
    b = MeshBuf()
    _mussels(b, np.random.default_rng(1700 + variant), (620, 480, 760)[variant], 0.5, 0.15, 0.072)
    return b


def mussel_mat(variant: int) -> MeshBuf:
    """Mussels on a stone, in the place of 0805's green turf (a mat 1.6 m across at scale 1, its height scaled apart)."""
    b = MeshBuf()
    _mussels(b, np.random.default_rng(1720 + variant), (260, 200, 320)[variant], 0.85, 0.5, 0.24)
    return b


def wrack(variant: int) -> MeshBuf:
    """Bladder wrack: flat brown straps that fork again and again from one foot."""
    rng = np.random.default_rng(1800 + variant)
    b = MeshBuf()

    def grow(p, up, turn, long, wide, left):
        q = F._bent(p, long, up, turn, 6, rng, 0.07)
        F._ribbon(b, q, wide * np.array((0.8, 1.0, 1.0, 1.0, 1.05, 0.9 if left else 0.35)), (-math.sin(turn), math.cos(turn), 0.0), "bush", 0.004, turn)
        if left:
            for s in (-1, 1):
                grow(q[-1], up * 0.9, turn + s * rng.uniform(0.25, 0.55), long * rng.uniform(0.65, 0.85), wide * 0.86, left - 1)
    for _ in range((8, 10, 7)[variant]):
        a = rng.uniform(0, 2 * math.pi)
        grow((0.03 * math.cos(a), 0.03 * math.sin(a), -0.02), rng.uniform(0.7, 1.45), a, 0.36, 0.028, 3)
    return b


def furcellaria(variant: int) -> MeshBuf:
    """Furcellaria: a round bush of thin stiff threads that fork evenly, dark red-brown."""
    rng = np.random.default_rng(1850 + variant)
    b = MeshBuf()

    def grow(p, d, long, thick, left):
        q = p + d * long
        tube(b, [p, 0.5 * (p + q) + rng.normal(0, 0.01, 3), q], [thick, thick * 0.95, thick * 0.85], "red", 4)
        if left:
            side = np.cross(d, rng.normal(size=3))
            side /= np.linalg.norm(side)
            for s in (-1, 1):
                e = d + s * 0.42 * side + (0.05, 0, 0.05)
                grow(q, e / np.linalg.norm(e), long * 0.86, thick * 0.85, left - 1)
    for _ in range((11, 9, 13)[variant]):
        a, u = rng.uniform(0, 2 * math.pi), rng.uniform(0.5, 1.5)
        grow(np.array((0.0, 0.0, -0.02)), np.array((math.cos(u) * math.cos(a), math.cos(u) * math.sin(a), math.sin(u))), 0.27, 0.013, 3)
    return b


SHAPES = {"seagrass": (seagrass, 3), "coral": (coral, 5), "mussel bed": (mussel_bed, 3), "mussel mat": (mussel_mat, 3),
          "wrack": (wrack, 3), "furcel": (furcellaria, 3)}


def shapes() -> dict:
    return {k: [f(i) for i in range(n)] for k, (f, n) in SHAPES.items()}


def install() -> None:
    """The four floors and the two new kinds of things into 0805's tables (once, before Blender's classes are made)."""
    F.FLOORS.update(FLOORS)
    F.CELLS.update(grass=0.135, heads=1.7)
    F.SIZES.update(grass=(0.13, 0.32), heads=(0.22, 0.95))
    F.SEEDS.update(grass=109, heads=113)
    F.HABIT.update(grass=dict(bare=0.0, banks=0.0, muck=17.0, clay=0.0, coarse=0.0, drift=0.0, field=0.0, trough=0.0, lee=0.0),
                   heads=dict(bare=0.05, banks=0.8, muck=0.15, clay=0.2, coarse=0.0, drift=0.0, field=0.55, trough=0.0, lee=0.5))
    F.SUNK.update(grass=0.28, heads=0.30)
    F.LITTER.update(GULF_10=(0.05, 0.0), GULF_40=(0.02, 0.10), BALTIC_10=(0.16, 0.0), BALTIC_40=(0.07, 0.03))


def use(key: str) -> None:
    """This region's water and daylight, for this session."""
    from . import sea
    k = LOOK[key]
    sea.UNDERWATER = k["water"]
    F.LIGHT_FLOOR, F.LIGHT_K = k["floor"], k["k"]
    if key == "BALTIC_10":                    # left by the ice: stones everywhere, not only in the fields 0805 gathers them in
        F.HABIT["stones"].update(coarse=0.0, field=0.15, drift=0.2, clay=0.6, bare=0.3)
        F.HABIT["boulders"].update(coarse=0.0, field=0.25, clay=0.9)


install()
