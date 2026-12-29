"""Loose cargo in an open hold (task 0890d): sand, stone or coal as a grab leaves it: heap beside heap at the slope it runs to, up to the coaming at the sides, the grab's bites on top."""
import numpy as np

from .. import ship_kit as K, plain as PL
from ...vehicles.kit import part
from ..model import Model
from ..ship_frame import Field, Load, Number, Option

E = np.array
G = "Load"
KINDS = {"sand": ("heap_sand", .62, 1.55), "stone": ("heap_stone", .75, 1.6), "coal": ("heap_coal", .70, .85)}        # its paint, its slope, tonnes a cubic metre


def _noise(x, y, s):
    """Smooth, the same everywhere: a few waves at odd angles."""
    out = 0.0
    for k, (a, b, f, w) in enumerate(((.8, .6, 1.0, 1.0), (-.5, .87, 1.7, .6), (.95, -.3, 2.9, .4), (.2, -.98, 4.7, .25), (-.76, -.65, 7.3, .16))):
        out = out + w * np.sin((a * x + b * y) * f * s + 1.7 * k + 2.1 * np.sin((b * x - a * y) * f * s * .6 + k))
    return out / 2.4


def _tops(v):
    n = max(2, round(v.bed / (.62 * v.wide + 1.5)))
    return [((k + .5 + .12 * np.sin(5.1 * k)) * v.bed / n - v.bed / 2, .05 * v.wide * np.sin(3.3 * k + 1), 1 - .10 * abs(np.sin(2.3 * k))) for k in range(n)]


def _height(v, x, y):
    _tone, slope, _t = KINDS[v.what]
    z = np.full(np.broadcast(x, y).shape, -99.0)
    for a, b, q in _tops(v):
        r = np.sqrt((x - a) ** 2 + ((y - b) * 1.08) ** 2 + .5)
        z = np.maximum(z, v.deep * q - slope * r)
    low = min(.75 * v.deep, v.draught - .55 * min(1.3, v.wide / 10.0) + .40)              # (always over the water outside: ``inland_hold._seen``)
    return np.maximum(max(.25 * v.deep, low), z) + .10 * _noise(x, y, .9) + .035 * _noise(x + 9, y, 3.1)


def _heap(v):
    s = v.pick(.22, .55, 1.7)
    nx, ny = max(4, int(v.bed / s)), max(4, int(v.wide / s))
    X, Y = np.meshgrid(np.linspace(-v.bed / 2, v.bed / 2, nx + 1), np.linspace(-v.wide / 2, v.wide / 2, ny + 1), indexing="ij")
    Z = _height(v, X, Y)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i, j = (q.ravel() for q in np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij"))
    a = i * (ny + 1) + j
    T = np.concatenate([np.stack([a, a + ny + 1, a + ny + 2], 1), np.stack([a, a + ny + 2, a + 1], 1)])
    tone = KINDS[v.what][0]
    parts = [part("HEAP", tone, V, T, 60)]
    if v.what == "stone" and not K.light():                                # single lumps that lie on it
        rng = np.random.default_rng(4)
        for _ in range(60 if PL.plain() else 260):
            x, y, r = rng.uniform(-.48, .48) * v.bed, rng.uniform(-.46, .46) * v.wide, rng.uniform(.06, .19)
            z = float(_height(v, E([x]), E([y]))[0])
            P = rng.normal(size=(8, 3))
            P = P / np.linalg.norm(P, axis=1)[:, None] * r * rng.uniform(.7, 1.1, (8, 1)) + [x, y, z + .3 * r]
            import manifold3d as m3

            from ..hull import arrays
            H = m3.Manifold.hull_points([tuple(p) for p in P])
            if H.is_empty():
                continue
            parts.append(part("HEAP LUMP", tone, *arrays(H), 20))
        from ..steel_house import _joined
        parts = _joined(parts)
    return Model(parts)


def _full(v) -> float:
    x, y = np.meshgrid(np.linspace(-v.bed / 2, v.bed / 2, 40), np.linspace(-v.wide / 2, v.wide / 2, 12))
    return float(_height(v, x, y).mean())


def _tonnes(v) -> float:
    """What it weighs. The heap is drawn on the floor one sees, which lies higher than the real one or not at all: never more than she carries at this draught."""
    return min(KINDS[v.what][2] * v.bed * v.wide * _full(v), .60 * v.length * v.beam * v.draught)


HEAP = Load("river_heap", "Sand, stone or coal in the hold", _heap, asks=("bed", "wide", "beam", "length", "depth", "draught"), normal=1.4, fine=1.5, weight=0, ships=(30, 140), size=lambda v: (v.bed, v.wide, v.deep + .3), mass=_tonnes, high=lambda v: .5 * _full(v), far="box_sand",
            fields=(Field("what", "What", (Option("sand", "Sand"), Option("stone", "Broken stone", .7), Option("coal", "Coal", .5)), True, G), Number("deep", "Height of the heaps", 1, 9, .1, "m", True, G)), auto={"deep": lambda f: 1.38 * f["depth"]})
MODULES = (HEAP,)
