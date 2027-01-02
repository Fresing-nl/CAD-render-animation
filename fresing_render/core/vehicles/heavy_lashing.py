"""How a heavy load is tied down on its transporter, and the shapes of chains, wires and straps between any two points (task 0889d; no Blender).

``ties(shape, plan, how)`` = the lashing by itself: ``Tie(what, points)`` in the transporter's axes. Chains go from the eyes in the bed's side (or the ends of the cross
beams, when the load is wider than the bed) slanting up to the load, two from one eye in a V when it is heavy; a tall load gets wires high up as well; a tube gets straps over
it beside its saddles. A line never runs through the load: it is looked at along its whole way.
``draw(tie, level)`` = its shape, its own zero at its first point: links, a ratchet tensioner within reach, a shackle at both ends.

The links and the ratchet follow 0884k's lashing on trailers (``loads.py``): it can use ``chain`` and ``strap`` of this file for any two points."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import kit
from .heavy_parts._kit import slab
from .kit import FRONT, bar, circle, join, rbox, revolve, tube

HOWS = ("auto", "chains", "wires", "straps", "none")
CHAIN_UP, WIRE_UP = 3.4, 9.0             # how high on the load a chain and a wire go at most
STEEP = 45.0                            # degrees they would like to stand at


@dataclass(frozen=True)
class Tie:
    what: str                           # "chain", "wire", "strap"
    points: tuple                       # (x, y, z) … from the bed up to the load; more than two: over the load


# --------------------------------------------------------------------------------------------- where they go
def how_many(tonnes: float) -> int:
    return 4 if tonnes <= 100 else 8 if tonnes <= 500 else 12


def anchors(plan, side: int) -> list:
    """Where a line can start on one side: the bed's outer eyes and the ends of the beams that stick out."""
    out = [(x, y, z) for x, y, z, s, _t in plan.lay.eyes() if s == side and abs(abs(y) - plan.lay.wide / 2) < .02]
    beams = []
    for p in plan.pieces:
        if p.kind == "cross":
            beams.append((p.at[0], side * (p.size["long"] / 2 - .06), p.at[2] + p.size["wood"] + p.size["high"] + .01))
        elif p.kind in ("saddle", "cradle"):
            beams.append((p.at[0] + p.size["long"] / 2 - .15, side * (p.size["wide"] / 2 - .06), p.at[2] + p.size["wood"] + .39))
    return out, beams


def _blocked(shape, at, side, A, Q, plan) -> np.ndarray:
    """For lines from A (3,) to Q (n, 3): does one run through the load?"""
    f = np.linspace(.03, .95, 24)
    P = A + (Q[:, None] - A) * f[None, :, None] - np.asarray(at)
    i = np.floor((P[..., 0] - shape.lo[0]) / shape.step).astype(int)
    k = np.floor(P[..., 2] / shape.step).astype(int)
    ok = (i >= 0) & (i < shape.n[0]) & (k >= 0) & (k < shape.tall)
    far = np.full(i.shape, -np.inf)
    m = shape.side[side]
    for d in (0, 1):                                                  # (the cell above too: a line stays clear of an edge)
        kk = np.minimum(k + d, shape.tall - 1)
        far = np.maximum(far, np.where(ok, m[np.clip(i, 0, shape.n[0] - 1), np.clip(kk, 0, shape.tall - 1)], -np.inf))
    return (side * P[..., 1] < far + .012 - .06 * (f > .88)).any(1)


def _best(shape, at, side, A, way, top, plan):
    """The best place on the load for a line from A: up to ``top`` metres over A, leaning ``way`` (−1, 0, 1) along the bed. None = there is none."""
    m, s = shape.side[side], shape.step
    x = at[0] + shape.lo[0] + (np.arange(shape.n[0]) + .5) * s
    z = at[2] + (np.arange(shape.tall) + .5) * s
    i = np.nonzero(np.abs(x - A[0]) < 1.1 * top)[0]
    k = np.nonzero((z > A[2] + .3) & (z < A[2] + top))[0]
    if not len(i) or not len(k):
        return None
    i, k = (g.ravel() for g in np.meshgrid(i[:: max(1, len(i) // 90)], k[:: max(1, len(k) // 60)], indexing="ij"))
    y = m[i, k]
    ok = np.isfinite(y) & (i > 0) & (i < shape.n[0] - 1)
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):                   # a face, not an edge or a thin pipe
        near = m[np.clip(i + a, 0, shape.n[0] - 1), np.clip(k + b, 0, shape.tall - 1)]
        ok &= np.isfinite(near) & (np.abs(np.where(np.isfinite(near), near, 0) - np.where(np.isfinite(y), y, 0)) < .04 + s)
    i, k, y = i[ok], k[ok], y[ok]
    if not len(i):
        return None
    Q = np.stack([x[i], at[1] + side * y, z[k]], 1)
    d = Q - A
    long, flat = np.linalg.norm(d, axis=1), np.hypot(d[:, 0], d[:, 1])
    up = np.degrees(np.arctan2(d[:, 2], flat))
    score = np.abs(up - STEEP) / 30 + np.abs(d[:, 0] - way * .75 * d[:, 2]) / (.6 + .5 * d[:, 2]) + 1.2 * np.abs(d[:, 2] / top - .62)
    fine = (up > 18) & (up < 80) & (long > .7)
    if not fine.any():
        return None
    Q, score = Q[fine], score[fine]
    order = np.argsort(score)[:600]
    free = order[~_blocked(shape, at, side, A, Q[order], plan)]
    for n in free[:: max(1, len(free) // 60)] if len(free) else ():   # the best one that also passes the supports
        if score[n] > 3.2:
            break
        if _clear_of_pieces(plan, A, Q[n]):
            return tuple(float(v) for v in Q[n])
    return None


_BOXES: dict = {}                                                     # {kind and sizes: boxes}


def _boxes(p) -> list:
    """A saddle, cradle or trestle as boxes [half the length, half the width, from, to] round it: its foot and what stands on it."""
    s = p.size
    key = (p.kind, *(f"{k}{v}" for k, v in sorted(s.items())))
    if key not in _BOXES:
        if len(_BOXES) > 200:
            _BOXES.clear()
        _BOXES[key] = _boxes_of(p, s)
    return _BOXES[key]


def _boxes_of(p, s) -> list:
    if p.kind == "trestle":
        return [(s["long"] / 2, s["wide"] / 2, 0.0, s["high"])]
    foot = s.get("wood", .03) + s.get("base", .38)
    if p.kind == "cradle":                                            # (its arms: support_shapes._cradle)
        a, q = math.radians(48), s.get("pad") or min(.55, .55 * s["r"] + .08)
        y, z = (s["r"] + .082) * math.sin(a) + q * math.cos(a), s["up"] - (s["r"] + .082) * math.cos(a) + q * math.sin(a)
    else:
        from . import support_shapes
        V = np.concatenate([part.V for part in support_shapes.draw(p, "far")])
        V = V[V[:, 2] > foot + .05]
        y, z = (float(np.abs(V[:, 1]).max()), float(V[:, 2].max())) if len(V) else (0.0, foot)
    return [(s["long"] / 2, s["wide"] / 2 - .08, 0.0, foot), (s["long"] / 2, y, foot, z)]


def _clear_of_pieces(plan, a, b) -> bool:
    """Does the line pass the stools and saddles? (Boxes round them.)"""
    f = np.linspace(.04, .97, 40)[:, None]
    P = np.asarray(a) + (np.asarray(b) - a) * f
    for p in plan.pieces:
        s = p.size
        if p.kind == "stool":
            r, y = s["d"] / 2 + .05, p.at[1] + s.get("lean", 0) * np.clip((P[:, 2] - p.at[2]) / s["high"], 0, 1)
            hit = (np.abs(P[:, 0] - p.at[0]) < r) & (np.abs(P[:, 1] - y) < r) & (P[:, 2] > p.at[2]) & (P[:, 2] < p.at[2] + s["high"])
        elif p.kind == "tower":
            hit = (np.abs(P[:, 0] - p.at[0]) < .7) & (np.abs(P[:, 1] - p.at[1]) < .7) & (P[:, 2] > p.at[2]) & (P[:, 2] < p.at[2] + s["high"])
        elif p.kind == "cross":
            hit = (np.abs(P[:, 0] - p.at[0]) < s["wide"] / 2) & (np.abs(P[:, 1]) < s["long"] / 2 - .08) & (P[:, 2] > p.at[2]) & (P[:, 2] < p.at[2] + s["high"] + s["wood"] - .01)
        elif p.kind in ("saddle", "cradle", "trestle"):
            c, n = math.cos(p.turn), math.sin(p.turn)
            X, Y, Z = P[:, 0] - p.at[0], P[:, 1] - p.at[1], P[:, 2] - p.at[2]
            X, Y = np.abs(c * X + n * Y), np.abs(c * Y - n * X)
            hit = np.zeros(len(P), bool)
            for l_, w, lo, hi in _boxes(p):
                hit |= (X < l_ + .03) & (Y < w + .03) & (Z > lo) & (Z < hi)
        else:
            continue
        if hit.any():
            return False
    return True


def _line(shape, plan, side, x, way, top, used, eyes_, beams):
    """One line that starts near ``x`` along the bed: from an eye, else from a beam's end."""
    for places in (eyes_, beams):
        for A in sorted(places, key=lambda a: abs(a[0] - x))[:7]:
            if abs(A[0] - x) > 5.0:
                continue
            Q = _best(shape, plan.at, side, np.array(A), way, top, plan)
            if Q is not None and _clear_of_pieces(plan, np.array(A), np.array(Q)) and all(math.dist(Q, u) > .45 for u in used):
                used.append(Q)
                return (tuple(float(v) for v in A), Q)
    return None


def ties(shape, plan, how: str = "auto") -> list:
    """The lashing of a load on its transporter."""
    if how == "none":
        return []
    if plan.style in ("saddles", "cradles") and how in ("auto", "straps", "chains"):
        return _over(shape, plan, "chain" if how == "chains" else "strap")
    if how == "straps":
        got = _over_box(shape, plan)
        if got:
            return got
    out, n = [], how_many(shape.tonnes)
    tall = shape.high > 1.7 * max(2.4, plan.lay.wide)
    first = plan.at[0] - shape.long / 2, plan.at[0] + shape.long / 2
    ends = [(first[1] - .12 * shape.long, -1), (first[0] + .12 * shape.long, 1)]          # at the front the line leans back up to the load, at the rear forward
    jobs = []
    for x, way in ends:
        jobs.append((x, way))
        if n >= 8:
            jobs.append((x, -way))
    if n >= 12:
        jobs += [((first[0] + first[1]) / 2, 1), ((first[0] + first[1]) / 2, -1)]
    for side in (1, -1):
        eyes_, beams = anchors(plan, side)
        used = []
        for x, way in jobs:
            got = _line(shape, plan, side, x, way, WIRE_UP if how == "wires" else CHAIN_UP, used, eyes_, beams)
            if got:
                out.append(Tie("wire" if how == "wires" else "chain", got))
        if tall and how == "auto":
            for x, way in ends:
                got = _line(shape, plan, side, x, way, WIRE_UP, used, eyes_, beams)
                if got and got[1][2] - got[0][2] > CHAIN_UP:
                    out.append(Tie("wire", got))
    return out


def in_the_way(plan, tie) -> bool:
    """Does a support stand in a line's way (after it was moved or changed)?"""
    return tie.what != "strap" and not _clear_of_pieces(plan, np.array(tie.points[0], float), np.array(tie.points[-1], float))


def again(shape, plan, tie):
    """A line drawn anew from the same eye after the load or a support was moved; None = nothing to hold there any more."""
    if tie.what == "strap":
        got = _over(shape, plan, "strap") if plan.style in ("saddles", "cradles") else _over_box(shape, plan)
        got = [t for t in got if abs(t.points[0][0] - tie.points[0][0]) < .8]
        return min(got, key=lambda t: abs(t.points[0][0] - tie.points[0][0])) if got else None
    A, Z = tie.points[0], tie.points[-1]
    side = 1 if A[1] > 0 else -1
    Q = _best(shape, plan.at, side, np.array(A, float), float(np.sign(Z[0] - A[0])), WIRE_UP if tie.what == "wire" else CHAIN_UP, plan)
    if Q is None:                                                     # from another eye near it
        got = _line(shape, plan, side, A[0], float(np.sign(Z[0] - A[0])), WIRE_UP if tie.what == "wire" else CHAIN_UP, [], *anchors(plan, side))
        return Tie(tie.what, got) if got else None
    return Tie(tie.what, (A, Q))


def one_more(shape, plan, x, y, what="chain", used=()):
    """A line more, from the eye or beam's end nearest to (x, y). None = no free way up to the load from there."""
    side = 1 if y > 0 else -1
    eyes_, beams = anchors(plan, side)
    way = 1 if x < plan.at[0] else -1
    for w in (way, -way):
        got = _line(shape, plan, side, x, w, WIRE_UP if what == "wire" else CHAIN_UP, [u for u in used], eyes_, beams)
        if got:
            return Tie(what, got)
    return None


def _taut(P) -> list:
    """The string round points (y, z) from the first to the last, over the top."""
    a, b = P[0], P[-1]
    pts = sorted({(round(float(y), 5), round(float(z), 5)) for y, z in P})
    up = []
    for q in pts:                                                     # (the outline seen from above would cut off what bulges out: the whole outline is needed)
        up.append(q)
    H = _outline(np.array(up))
    ia = min(range(len(H)), key=lambda i: math.dist(H[i], a))
    H = H[ia:] + H[:ia]
    ib = min(range(len(H)), key=lambda i: math.dist(H[i], b))
    one, two = H[:ib + 1], [H[0]] + H[ib:][::-1]
    return max((one, two), key=lambda q: max(z for _y, z in q))


def _outline(P) -> list:
    """The convex outline, anticlockwise."""
    P = sorted(map(tuple, P))

    def half(points):
        out = []
        for p in points:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out
    a, b = half(P), half(P[::-1])
    return a[:-1] + b[:-1]


def _over(shape, plan, what) -> list:
    """Over a tube, just beside each of its saddles, down to the bed's edges."""
    round_, lay, out = shape.tube(), plan.lay, []
    x0, x1, half, z = lay.free()
    for p in plan.pieces:
        if p.kind not in ("saddle", "cradle"):
            continue
        for e in (1, -1):
            x = p.at[0] + e * (p.size["long"] / 2 + .16)
            if not x0 + .05 < x < x1 - .05 or abs(x - plan.at[0]) > shape.long / 2 - .05:
                continue
            r, m = round_(x - plan.at[0])
            c = (plan.at[1], plan.at[2] + m)
            a = np.linspace(0, 2 * math.pi, 73)[:-1]
            ring = [(c[0] + (r + .006) * math.cos(t), c[1] + (r + .006) * math.sin(t)) for t in a]
            foot = half + .012
            P = _taut([(foot, z - .06), *ring, (-foot, z - .06)])
            out.append(Tie(what, tuple((round(float(x), 4), float(y), float(h)) for y, h in P)))
    return out


def _over_box(shape, plan) -> list:
    """Straps over a load narrower than the bed, round its outline at that place."""
    x0, x1, half, z = plan.lay.free()
    out = []
    n = max(2, math.ceil(shape.long / 2.0))
    if shape.high > 4.5 or shape.wide / 2 > half - .05:
        return []
    for f in (np.arange(n) + .5) / n:
        x = plan.at[0] + (f - .5) * shape.long * .9
        if any(p.kind in ("cross", "stool", "tower") and abs(p.at[0] - x) < .3 for p in plan.pieces):
            x += .42
        i = int((x - plan.at[0] - shape.lo[0]) / shape.step)
        if not (x0 + .1 < x < x1 - .1 and 0 <= i < shape.n[0]):
            continue
        pts = []
        w = slice(max(0, i - 1), i + 2)
        for s in (1, -1):
            y = shape.side[s][w].max(0)
            ok = np.nonzero(np.isfinite(y))[0]
            pts += [(plan.at[1] + s * (float(y[k]) + .008), plan.at[2] + (k + e) * shape.step + .008 * (e > 0)) for k in ok for e in (0, 1)]
        if len(pts) < 4:
            continue
        foot = half + .012
        P = _taut([(foot, z - .06), *pts, (-foot, z - .06)])
        out.append(Tie("strap", tuple((round(float(x), 4), float(y), float(h)) for y, h in P)))
    return out


# --------------------------------------------------------------------------------------------- their shapes
def _axes(z, out) -> np.ndarray:
    """z along the line, y towards ``out`` as far as it goes."""
    z = np.asarray(z, float) / np.linalg.norm(z)
    y = np.asarray(out, float) - z * (z @ out)
    if np.linalg.norm(y) < 1e-6:
        y = np.array([1.0, 0, 0]) - z * z[0]
    y /= np.linalg.norm(y)
    return np.stack([np.cross(y, z), y, z], 1)


def _along(P, at) -> tuple:
    """(point, direction) ``at`` metres along a line of points."""
    d = np.diff(P, axis=0)
    n = np.linalg.norm(d, axis=1)
    k = min(len(n) - 1, int(np.searchsorted(np.cumsum(n), at)))
    return P[k] + d[k] * (at - (np.cumsum(n)[k] - n[k])) / n[k], d[k] / n[k]


def _long(P) -> float:
    return float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())


def links(P, a, b, r=.0075, pitch=.046) -> list:
    """Chain along the points from ``a`` to ``b`` metres, each link turned a quarter from the one before; far away a cross of two bands."""
    if b - a < pitch:
        return []
    if kit.LEVEL[0] == "light":
        return [tube("CHAIN", "steel", [_along(P, t)[0] for t in np.linspace(a, b, max(2, len(P)))], .014, 4)]
    n = max(1, round((b - a) / pitch))
    half, wide = (b - a) / n / 2 + r * .9, .0165
    ring = [(wide, half - 1.2 * wide), (wide * .55, half - .25 * wide), (-wide * .55, half - .25 * wide), (-wide, half - 1.2 * wide), (-wide, 1.2 * wide - half), (-wide * .55, .25 * wide - half),
            (wide * .55, .25 * wide - half), (wide, 1.2 * wide - half)]
    out = []
    for k in range(n):
        c, d = _along(P, a + (k + .5) * (b - a) / n)
        R = _axes(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))
        u = R[:, k % 2]
        out.append(tube("CHAIN", "steel", [c + u * p + R[:, 2] * q for p, q in ring], r, 5, closed=True))
    return [join(out, "CHAIN")]


def _tensioner(P, at, out) -> list:
    """A ratchet tensioner: two threaded rods with hooks in a red sleeve, its handle."""
    c, d = _along(P, at)
    R = _axes(d, out)
    parts = [revolve("TENSIONER", "tensioner_red", [(0, -.15), (.026, -.15), (.026, -.05), (.040, -.045), (.040, .045), (.026, .05), (.026, .15), (0, .15)], 18, "z", 30),
             revolve("TENSIONER THREAD", "steel", [(0, -.30), (.014, -.30), (.014, .30), (0, .30)], 10, "z", 30),
             rbox("TENSIONER HANDLE", "tensioner_red", (.018, .028, .34), (.0, .058, .10), .005, 1)]
    if kit.LEVEL[0] != "light":
        for e in (1, -1):
            parts.append(rbox("TENSIONER EYE", "steel", (.044, .018, .06), (0, 0, e * .315), .006, 1))
        parts.append(rbox("TENSIONER RATCHET", "steel", (.05, .06, .05), (0, .038, 0), .008, 1))
    return [p.moved(R, c) for p in parts]


def _shackle(at, d, out, lug=0) -> list:
    """A bow shackle at the end of a line; ``lug`` = ±1: with the plate it holds, welded to the load."""
    if kit.LEVEL[0] == "light":
        return []
    R = _axes(d, out)
    t = np.linspace(-.25 * math.pi, 1.25 * math.pi, 9)
    bow = [(.024 * math.cos(a) * (1.25 if 0 < a < math.pi else 1), 0, .046 + .030 * math.sin(a)) for a in t]
    parts = [tube("SHACKLE", "tensioner_red", [(.022, 0, 0), *bow, (-.022, 0, 0)], .0075, 6), tube("SHACKLE PIN", "steel", [(-.036, 0, 0), (.036, 0, 0)], .009, 8)]
    if lug:
        o = [(-.075, -.075), (.075, -.075), (.055, .02), (.0, .045), (-.055, .02)]
        parts.append(slab("LUG", "load_steel", [(y * lug, z) for y, z in o], FRONT, -.010, .010, .002, [circle(0, 0, .013, 10)]))
    return [p.moved(R, at) for p in parts]


def chain(points, out=(0, 0, 1)) -> list:
    """A chain with its tensioner from the first point to the last."""
    P = np.asarray(points, float)
    n = _long(P)
    a, b = P[1] - P[0], P[-2] - P[-1]
    two = len(P) == 2
    parts = [*_shackle(P[0], a, out), *_shackle(P[-1], b, out, 1 if two else 0)]
    e = .055
    if n < 1.0:
        return [*parts, *links(P, e, n - e)]
    k = min(.9, .5 * n)
    return [*parts, *links(P, e, k - .33), *_tensioner(P, k, out), *links(P, k + .33, n - e)]


def wire(points, out=(0, 0, 1)) -> list:
    """A wire rope: a turnbuckle near its foot, clamped eyes at both ends."""
    P = np.asarray(points, float)
    n, r = _long(P), .011
    d = (P[1] - P[0]) / np.linalg.norm(P[1] - P[0])
    parts = [*_shackle(P[0], d, out), *_shackle(P[-1], -d, out, 1)]
    if n < 1.8:
        return [*parts, tube("WIRE", "steel", [P[0] + d * .05, P[-1] - d * .05], r, 8)]
    R = _axes(d, out)
    c = P[0] + d * .62
    parts.append(tube("WIRE", "steel", [P[0] + d * 1.12, P[-1] - d * .06], r, 8))
    parts += [q.moved(R, c) for q in (tube("TURNBUCKLE", "support_tread", [(.026, 0, -.24), (.026, 0, .24)], .011, 6), tube("TURNBUCKLE", "support_tread", [(-.026, 0, -.24), (-.026, 0, .24)], .011, 6),
                                      rbox("TURNBUCKLE", "support_tread", (.075, .036, .045), (0, 0, .24), .008, 1), rbox("TURNBUCKLE", "support_tread", (.075, .036, .045), (0, 0, -.24), .008, 1),
                                      tube("TENSIONER THREAD", "steel", [(0, 0, -.55), (0, 0, -.08)], .012, 8), tube("TENSIONER THREAD", "steel", [(0, 0, .08), (0, 0, .50)], .012, 8))]
    if kit.LEVEL[0] != "light":
        for q in (1.30, 1.40, 1.50):                                  # the clamps on its turned-back end
            parts.append(rbox("WIRE CLAMP", "support_tread", (.032, .055, .026), (0, .008, 0), .004, 1).moved(R, P[0] + d * q))
        parts.append(tube("WIRE", "steel", [P[0] + d * 1.14 + R[:, 1] * .02, P[0] + d * 1.62 + R[:, 1] * .02], r, 8))
    return parts


def strap(points, wide=.075) -> list:
    """A webbing strap over a load, lying flat on it, its ratchet where a hand reaches it."""
    P = np.asarray(points, float)
    d = np.gradient(P, axis=0)
    N = np.cross([1.0, 0, 0], d)
    mid = P.mean(0)
    if np.einsum("ij,ij->i", N, P - mid).sum() < 0:
        N = -N
    sec = [(0, -wide / 2), (.005, -wide / 2), (.005, wide / 2), (0, wide / 2)]
    parts = [bar("STRAP", "strap", P, sec, N, angle=20)]
    if kit.LEVEL[0] == "light":
        return parts
    for q, s in ((P[0], np.sign(P[0][1] - mid[1]) or 1), (P[-1], np.sign(P[-1][1] - mid[1]) or -1)):
        parts.append(rbox("STRAP HOOK", "steel", (.07, .012, .09), q + (0, s * .004, -.02), .003, 1))
    n = np.linalg.norm(P[1] - P[0])
    if n > .45:
        at = min(1.0, .5 * n)
        c, z = _along(P, at)
        R = _axes(z, N[0])
        parts += [q.moved(R, c) for q in (rbox("RATCHET", "support_tread", (.092, .036, .19), (0, .024, 0), .005, 1), rbox("RATCHET HANDLE", "black", (.075, .018, .15), (0, .054, .06), .005, 1),
                                          rbox("RATCHET PLATE", "steel", (.005, .055, .22), (.049, .03, 0), .001, 0), rbox("RATCHET PLATE", "steel", (.005, .055, .22), (-.049, .03, 0), .001, 0),
                                          rbox("STRAP END", "strap", (wide, .004, .45), (0, .009, -.33), 0, 0))]
    return parts


def draw(tie: Tie, level: str = "near") -> list:
    """The parts of one line, its own zero at its first point."""
    P = np.asarray(tie.points, float)
    P = P - P[0]
    side = math.copysign(1.0, tie.points[0][1] or 1)
    with kit.at_level(level):
        got = {"chain": chain, "wire": wire}[tie.what](P, (0, side, .4)) if tie.what in ("chain", "wire") else strap(P)
    return [q for q in got if len(q.T)]
