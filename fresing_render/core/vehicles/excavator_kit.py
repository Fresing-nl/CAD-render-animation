"""What excavators are made with (task 0908b; no Blender): welded boxes, cast bosses, pins with their keepers, pipes with clamps, sheet-metal doors.

On top of ``machine_kit`` (0891b). A module that uses either wears ``@drawn``: it tells the kit which level is being made. The way to a good excavator
and what each piece costs: ``tasks/0908/EXCAVATOR-WAY.md``. Metres; x forward, y left, z up; a plate is drawn in x – z and pushed along y.
"""
from __future__ import annotations

import functools
import math

import numpy as np

from . import machine_kit as K
from .kit import FRONT, SIDE, TOP, Model, bar, circle, cross, m3, prism, rbox, revolve, rounded, solid, tube          # noqa: F401
from .machine_kit import arc, slab, through                              # noqa: F401

BOTH = (1, -1)


def drawn(make):
    """For a module's ``make(v)``: the kit draws at the level asked for."""
    @functools.wraps(make)
    def at(v, *more):
        was = K.DETAIL[0]
        K.DETAIL[0] = v.level
        try:
            out = make(v, *more)
        finally:
            K.DETAIL[0] = was
        return out if isinstance(out, Model) else Model([p for p in flat(out)])
    return at


def flat(q) -> list:
    """Pieces in lists of lists as one list."""
    out = []
    for p in q:
        out += flat(p) if isinstance(p, (list, tuple)) else [p] if p is not None else []
    return out


def near() -> bool:
    return K.DETAIL[0] != "light"


def pick(close, near_, light):
    return close if K.close() else near_ if near() else light


def few(*ps) -> list:
    """Only at Close-up."""
    return flat(ps) if K.close() else []


def lean(P) -> np.ndarray:
    """A drawn line as this level needs it: at Normal and in traffic without the points nobody sees."""
    P = np.asarray(P, float)
    if K.close():
        return P
    tol, keep = (.0025 if near() else .02), [0]

    def cut(a, b):
        if b - a < 2:
            return
        d = P[b] - P[a]
        n = max(np.linalg.norm(d), 1e-9)
        q = P[a + 1:b] - P[a]
        off = np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / n
        k = int(off.argmax())
        if off[k] > tol:
            cut(a, a + 1 + k)
            keep.append(a + 1 + k)
            cut(a + 1 + k, b)
    cut(0, len(P) - 1)
    return P[[*keep, len(P) - 1]]


def shifted(P, t) -> np.ndarray:
    """A line moved ``t`` to its left."""
    P = np.asarray(P, float)
    d = np.diff(P, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    m = np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]])
    m /= np.linalg.norm(m, axis=1)[:, None]
    k = np.concatenate([[1.0], 1 / np.clip((m[1:-1] * n[1:]).sum(1), .5, 1), [1.0]])
    return P + m * (k * t)[:, None]


# --------------------------------------------------------------------------------------------- plates and welds
def bead(line, y, up, out, r, mat="body", name="WELD") -> list:
    """The weld in the corner of two plates: ``line`` in x – z at the height ``y``; ``up`` = +1 / -1 on which side of the line the plate stands, ``out`` = +1 / -1
    the side (y) it is seen from. Close-up only."""
    if not K.close():
        return []
    P = np.stack([line[:, 0], np.full(len(line), y), line[:, 1]], 1)
    d = np.gradient(line, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.stack([-d[:, 1], np.zeros(len(d)), d[:, 0]], 1) * up
    w = np.cross(n[0], np.array([d[0, 0], 0, d[0, 1]]))              # ``bar``'s second axis
    q = out * (1 if w[1] > 0 else -1)
    return [bar(name, mat, P, [(-.001, -q * .001), (r, -q * .001), (r * .62, q * r * .62), (-.001, q * r)], n, angle=60)]


def seam(a, b, y, out, r=.007, mat="body") -> list:
    """A butt weld across a side plate from ``a`` to ``b`` (x, z): a low flat bead."""
    if not K.close():
        return []
    n = 7
    P = np.stack([np.linspace(a[0], b[0], n), np.full(n, y), np.linspace(a[1], b[1], n)], 1)
    return [bar("WELD", mat, P, [(-.0005, -r), (r * .30, -r * .45), (r * .30, r * .45), (-.0005, r)], (0, out, 0), angle=60)]


def box(name, top, low, wide, t=.012, lip=.014, plate=.016, mat="body", ends=True, r=.004) -> list:
    """A welded box: two side plates standing between a top and a bottom plate that reach ``lip`` over them, with the weld in all four corners.
    ``top`` / ``low`` = its outer lines in x – z, both from the rear to the front."""
    top, low = lean(top), lean(low)
    out, h = [], wide / 2
    if not near():
        return [slab(name, mat, np.concatenate([low, top[::-1]]), SIDE, -h, h, 0)]
    ti, li = shifted(top, -plate), shifted(low, plate)
    side = np.concatenate([li, ti[::-1]])
    for q in BOTH:
        out.append(slab(name, mat, side, SIDE, *sorted((q * (h - lip - t), q * (h - lip))), 0))
        out += bead(ti, q * (h - lip), -1, q, .009, mat) + bead(li, q * (h - lip), 1, q, .009, mat)
    for outer, inner in ((top, ti), (low, li)):
        out.append(slab(name + " PLATE", mat, np.concatenate([inner, outer[::-1]]), SIDE, -h, h, r))
    if ends:                                                          # closed at both ends
        for i in (0, -1):
            a, b = side[0 if i == 0 else len(li) - 1], side[-1 if i == 0 else len(li)]
            d = (b - a) / np.linalg.norm(b - a)
            n = np.array([d[1], -d[0]]) * (.006 if i == 0 else -.006)
            out.append(slab(name, mat, np.array([a + n, b + n, b - n, a - n]), SIDE, -h + lip + t / 2, h - lip - t / 2, 0))
    return out


def ear(name, outline, y, thick, holes=(), r=.005, mat="body") -> list:
    """A pair of plates standing at ``y`` to both sides, ``thick`` thick (outwards from ``y``)."""
    return [slab(name, mat, outline, SIDE, *sorted((q * y, q * (y + thick))), r if near() else 0, holes=holes if near() else ()) for q in BOTH]


# --------------------------------------------------------------------------------------------- pins and bosses
def boss(name, at, half, r, bore=0.0, mat="body", edge=.008, collar=0.0) -> list:
    """A cast eye along y: a turned body with round rims; ``collar`` = a thicker middle by so much."""
    n = pick(44, 22, 8)
    e = edge if near() else 0
    p = [(bore, -half), (r - e, -half), (r - .29 * e, -half + .29 * e), (r, -half + e)] if e else [(bore, -half), (r, -half)]
    prof = p + ([(r, -half * .5), (r + collar, -half * .5 + collar), (r + collar, half * .5 - collar), (r, half * .5)] if collar and near() else []) + [(a, -b) for a, b in p[::-1]]
    return [K.turned(name, mat, prof, n).moved(t=(at[0], at[1], at[2]))]


def pin(name, at, half, r, keeper=1, turn=90.0, side=(1, -1), mat="castiron", head=True) -> list:
    """A pin along y that comes out ``half`` to both sides: on the sides ``side`` a flat head with its grease nipple, and the plate with two screws that keeps the
    pin from turning, lying ``turn`` degrees round; ``keeper`` = on which side (0 = none)."""
    x, y, z = at
    if not near():
        return [tube(name, mat, [(x, y - half, z), (x, y + half, z)], r, 5)]
    n = pick(32, 18, 6)
    e = r * .10
    out = [K.turned(name, mat, [(0, -half), (r - e, -half), (r, -half + e), (r, half - e), (r - e, half), (0, half)], n).moved(t=at)]
    if not K.close():
        return out
    for q in side:
        end = np.array([x, y + q * half, z])
        out.append(K.turned("GREASE HOLE", "dark", [(0, 0), (r * .24, 0), (r * .24, .0012), (0, .0012)], 14).moved(t=end if q > 0 else end - [0, .0012, 0]))
        out.append(revolve("GREASE NIPPLE", "brass", [(0, .015), (.003, .014), (.0045, .009), (.0033, .006), (.0055, .004), (.0055, 0)], 8, "z").moved(K._turn((0, q, 0)), end))
    if keeper:
        a = math.radians(turn)
        u, w = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        P = np.array([x, y + keeper * (half - .004), z]) + u * r * 1.02
        R = np.stack([w, u, np.cross(w, u)], 1)
        o = rounded([(-r * .85, -r * .28), (r * .85, -r * .28), (r * .85, r * .30), (-r * .85, r * .30)], r * .12, 3)
        out.append(slab("PIN KEEPER", mat, o, K.FLAT, -.004, .004, .0015).moved(R, P))
        for s in BOTH:
            out += K.bolt(P + w * s * r * .55 + np.array([0, keeper * .004, 0]), (0, keeper, 0), .012, "zinc")
    return out


def shim(at, r, r1, y0, y1, mat="worn") -> list:
    """A bright ring between two plates that turn on each other."""
    return [K.turned("WEAR RING", mat, [(r, y0), (r1, y0), (r1, y1), (r, y1)], pick(36, 18, 6)).moved(t=(at[0], 0, at[2]))] if near() else []


# --------------------------------------------------------------------------------------------- pipes
def pipe(pts, r=.013, bend=.05, mat="blackpaint", name="PIPE", nuts=True, n=5) -> list:
    """A steel pipe along corners, each bent with the radius ``bend``, with a nut at both ends."""
    from .machines import bent
    if not near():
        return []
    P = np.asarray(bent([tuple(p) for p in pts], bend, pick(n, 2, 1)), float)
    out = [tube(name, mat, P, r, pick(10, 6, 4))]
    if nuts and K.close():
        for a, b in ((P[0], P[1]), (P[-1], P[-2])):
            d = (b - a) / np.linalg.norm(b - a)
            out.append(tube("PIPE NUT", "zinc", [a - d * .004, a + d * r * 1.8], r * 1.55, 6))
    return out


def clamp(at, to, along, n, gap, r=.013) -> list:
    """The block that holds ``n`` pipes standing ``gap`` apart, on a surface at ``at`` that looks ``to``; its lid and screws."""
    if not near():
        return []
    t, a = np.asarray(to, float), np.asarray(along, float)
    t, a = t / np.linalg.norm(t), a / np.linalg.norm(a)
    w = np.cross(t, a)
    R = np.stack([a, w, t], 1)
    W = (n - 1) * gap + r * 3.2
    out = [rbox("PIPE CLAMP", "plastic", (.034, W, r * 2.5), (0, 0, r * 1.25), .003, 1).moved(R, at)]
    if K.close():
        out.append(rbox("PIPE CLAMP", "zinc", (.030, W * .98, .005), (0, 0, r * 2.5 + .0025), .0015, 1).moved(R, at))
        for k in range(max(1, n - 1)):
            y = (k - (n - 2) / 2) * gap if n > 1 else 0
            out += K.bolt(np.asarray(at, float) + w * y + t * (r * 2.5 + .004), t, .010, "zinc", washer=False)
    return out
