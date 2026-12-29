"""A small picture of a vehicle for the page where one chooses (task 0836g; no Blender): its light shape with its paint, drawn with NumPy.

``shape(sp)`` makes the arrays (0.1 – 3 s, a new cab or van body 10 – 15 s once; the same for every colour), ``draw(arrays, sp, size)`` the picture (0.2 – 0.5 s) as float RGBA, rows
bottom to top. ``key(sp)`` = what the picture depends on: a design's better shape, other choices or another colour are another picture.
"""
from __future__ import annotations

import hashlib
import json
from types import SimpleNamespace

import numpy as np

from .. import lifting_pictures as LP
from . import bake, looks, paint, spec

VERSION = 3                        # raise it when the drawing itself changes: the kept pictures are made again
SIZE = 224
VIEW = (38.0, -14.0)               # a three-quarter view of the front, from a little above
GLASS, DARK = (.16, .20, .22), (.10, .10, .11)


def key(sp: dict) -> str:
    n = {k: [round(float(c), 3) for c in v] for k, v in paint.numbers({**sp, "dirt": 0.0}).items()}
    t = f"{VERSION}.{bake.CODE} {spec.shape_key(sp)} {json.dumps(n, sort_keys=True)}"
    return hashlib.sha256(t.encode()).hexdigest()[:24]


def shape(sp: dict, folder: str = "") -> dict:
    """``folder``: where the vehicles' shapes are kept – the picture uses the ones the vehicle itself will stand there with."""
    d = spec.design_of(sp)
    if d.frame is not None:
        return _put_together(d, sp, folder)
    m = bake.model(sp, "light")
    a, _names = bake._arrays(m.parts, m, {})
    return {k: a[k] for k in ("V", "T", "mat", "zone")}


def _put_together(d, sp: dict, folder: str) -> dict:
    near, far = d.frame.limits
    out, n = {k: [] for k in ("V", "T", "mat", "zone")}, 0
    for p in d.frame.drawn(sp, False).pieces():
        levels = ("light",) if p.kind == "cab" else ("near", "light")
        a = bake.cached_piece(p, near, 0 if p.kind == "cab" else far.get(p.kind, 0), folder, False, levels).get("light")
        if a is None:
            continue
        M = np.asarray(p.matrix, float)
        out["V"].append(a["V"] @ M[:3, :3].T + M[:3, 3])
        out["T"].append((a["T"][:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else a["T"]) + n)
        out["mat"].append(a["mat"])
        out["zone"].append(a["zone"])
        n += len(a["V"])
    return {k: np.concatenate(v) for k, v in out.items()}


def _srgb(c) -> tuple:
    return tuple(12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055 for v in (min(1.0, max(0.0, float(x))) for x in c))


def colours(a: dict, sp: dict) -> np.ndarray:
    """One colour (as seen, 0 … 1) per triangle: what ``blender/vehicles._paint_group`` shows, without dirt."""
    out = np.zeros((len(a["T"]), 3))
    for i in np.unique(a["mat"]):
        name = looks.KEYS[i]
        c = looks.PLAIN[name][0] if name in looks.PLAIN else (.55, .55, .53) if name == "tarp" else (.8, .7, .05) if name == "plate" else None
        out[a["mat"] == i] = GLASS if name in looks.GLASS else _srgb(c) if c is not None else DARK
    n = paint.numbers({**sp, "dirt": 0.0})
    body = np.isin(a["mat"], [looks.KEYS.index(k) for k in ("body", "tarp")])
    P = a["V"][a["T"]].mean(1)
    z = P[:, 2]
    col = np.where((a["zone"] > .4)[:, None], _srgb(n["b"]), _srgb(n["a"]))
    line, half, hatch = n["p"]
    col = np.where((z < line)[:, None], _srgb(n["c"]), col)
    col = np.where(((np.abs(z - line) < half) & (half > 0))[:, None], _srgb(n["d"]), col)
    s0, slope, wide = n["q"]
    if wide:
        up = z - s0 - P[:, 0] * slope
        col = np.where((np.abs(up) < wide * .5)[:, None], _srgb(n["c"]), col)
    if hatch:
        band = np.modf((np.abs(P[:, 1]) + z) / .40)[0] < .5
        rear = (a["zone"] > 1.5) & (z < 1.95)
        col = np.where((rear & band)[:, None], _srgb((.8, .8, .78)), np.where((rear & ~band)[:, None], _srgb((.52, .012, .012)), col))
    for zone, k, plain in ((3, "cr", "a"), (4, "cv", "b"), (5, "cs", "a"), (6, "ck", "b")):
        col = np.where((a["zone"] == zone)[:, None], _srgb([c - 1 for c in n[k]] if n[k][0] > .5 else n[plain]), col)
    out[body] = col[body]
    return out


def draw(a: dict, sp: dict, size: int = SIZE) -> np.ndarray:
    col = colours(a, sp)
    kinds, which = np.unique(np.round(col, 3), axis=0, return_inverse=True)
    which = np.ravel(which)
    parts = [(SimpleNamespace(verts=a["V"], tris=a["T"][which == k]), tuple(c)) for k, c in enumerate(kinds)]
    pos, rgba = LP.shade(parts, VIEW)
    return LP.sizes_from(LP.raster(pos, rgba, size * 2), sizes=(size,), ss=2)[size]
