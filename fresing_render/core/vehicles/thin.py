"""A shape for further away from the one for close by, its outline kept (task 0885a; no Blender).

``fewer(parts, limit, most, pixel)``: what nobody sees goes, then what is thinner than a pixel at that distance, then the surfaces lose points
as long as they stay within ``most`` metres of where they were – as little as the limit of triangles asks for. A flat face stays flat, a straight
edge straight, a round thing keeps the corners it needs. Only when that is not enough go the smallest pieces, the ones that show least first.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np
from mathutils.bvhtree import BVHTree

from . import looks
from .kit import Part, auto_smooth, collapsed, m3, weld

INSIDE = ("SEAT", "STEERING", "INSTRUMENTS", "CONSOLE", "BUNK", "CURTAIN", "PEDAL", "HEADREST")      # behind glass: too dark to be seen from 25 m
KEPT = ("lens", "source", "face")                                 # what of a lamp shines


def _ways(*rings) -> list:
    return [(math.cos(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e)))
            for e, n, o in rings for a in (o + 360 * i / n for i in range(n))]


_AROUND = _ways((0, 4, 0), (5, 4, 38), (5, 4, 52), (3, 12, 15), (22, 8, 0), (55, 4, 45))                         # where one may look from
_FEW = _ways((2, 4, 0), (8, 8, 22.5), (45, 4, 20))


@dataclass
class Bit:
    """One connected piece of a part: its points and triangles, how large it is and how much of it one sees."""
    of: int
    V: np.ndarray
    T: np.ndarray
    size: tuple                                                  # its three lengths, the longest first
    solid: object = None
    shows: float = 1.0
    lamp: bool = False
    outer: np.ndarray = field(default_factory=lambda: np.zeros(3))      # the way it looks out: the sum of the sides one sees


def bits(parts) -> list:
    """The parts taken apart where nothing joins."""
    out = []
    for i, p in enumerate(parts):
        if not len(p.T):
            continue
        V, T = weld(p.V, p.T, 1e-6)
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        own = _islands(len(V), T)
        for k in np.unique(own):
            t = T[own == k]
            u, inv = np.unique(t, return_inverse=True)
            b = Bit(i, V[u], inv.reshape(-1, 3), (), lamp=p.lamp.rpartition(":")[2] in KEPT)
            b.size = _lengths(b.V)
            b.solid = _solid(b.V, b.T)
            out.append(b)
    return out


def _islands(n, T):
    """A number per triangle: the same for those that hang together."""
    own = np.arange(n)
    while True:
        low = own[T].min(1)
        new = own.copy()
        for c in range(3):
            np.minimum.at(new, T[:, c], low)
        new = new[new]
        if (new == own).all():
            return own[T[:, 0]]
        own = new


def _lengths(V):
    """How long, wide and thick, along its own directions."""
    c = V - V.mean(0)
    _w, R = np.linalg.eigh(c.T @ c)
    return tuple(sorted((np.ptp(c @ R, axis=0)).tolist(), reverse=True)) if len(V) > 3 else tuple(sorted(np.ptp(V, axis=0).tolist(), reverse=True))


def _solid(V, T):
    """The piece as a body, or None when it is a sheet. (Looked at first: the library stopped the program on some open ones.)"""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    there, back = E[:, 0] * len(V) + E[:, 1], E[:, 1] * len(V) + E[:, 0]
    if len(T) < 4 or len(np.unique(there)) < len(E) or not np.array_equal(np.sort(there), np.sort(back)):
        return None
    M = m3.Manifold(m3.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
    return M if M.status() == m3.Error.NoError and M.volume() > 0 else None


class _Look:
    """What stands in the way: rays from outside, through glass. A part that moves is only hidden by what moves with it."""

    def __init__(self, parts, pieces):
        self.tree, sets = {}, {}
        for of, V, T in pieces:
            if parts[of].mat not in looks.GLASS and len(T):
                sets.setdefault(parts[of].node, []).append((V, T))
        for node, vt in sets.items():
            n = np.cumsum([0] + [len(V) for V, _T in vt])
            self.tree[node] = BVHTree.FromPolygons(np.concatenate([V for V, _T in vt]).tolist(), np.concatenate([T + k for (_V, T), k in zip(vt, n)]).tolist()).ray_cast

    def free(self, node, at, u, enough=3, ways=None) -> float:
        """0 … 1: how freely one sees a surface here, from the side ``u`` points to."""
        cast = self.tree.get(node)
        if cast is None:
            return 1.0
        k = 0
        for d in ways or _AROUND:
            if d[0] * u[0] + d[1] * u[1] + d[2] * u[2] > .05 and cast(at, d)[0] is None:
                k += 1
                if k >= enough:
                    return 1.0
        return k / enough


def _discs(parts, have, most):
    """A wheel's disc with holes in it cannot lose its points: each hole costs as many as the whole disc. It becomes a closed one of the same
    shape, turned round its axle, and its holes dark spots on it."""
    parts, more = list(parts), []
    for b in have:
        p = parts[b.of]
        if not p.node.startswith("wheel") or b.solid is None or b.solid.genus() < 5 or b.size[1] < .9 * b.size[0]:
            continue
        lo, hi = b.V.min(0), b.V.max(0)
        c, R = (lo + hi) / 2, b.size[0] / 2
        out = -1.0 if c[1] < -.3 else 1.0
        cast = BVHTree.FromPolygons(b.V.tolist(), b.T.tolist()).ray_cast
        rr, aa = np.linspace(.06, .985, 38) * R, np.arange(120) * math.pi / 60
        from_ = c[1] + out * (b.size[2] + .1)
        y = np.full((len(rr), len(aa)), np.nan)
        for i, q in enumerate(rr):
            for j, a in enumerate(aa):
                h = cast((c[0] + q * math.cos(a), from_, c[2] + q * math.sin(a)), (0, -out, 0))[0]
                if h is not None:
                    y[i, j] = h[1]
        there = np.isfinite(y).mean(1) > .2
        if there.sum() < 4:
            continue
        prof = np.array([(q, np.nanmedian(v)) for q, v in zip(rr[there], y[there])])
        prof = _line(np.r_[[(prof[0, 0], prof[0, 1])], prof, [(R, prof[-1, 1]), (R, lo[1] if out > 0 else hi[1])]], most)
        n = 20 if most < .012 else 14
        t = 2 * math.pi * (np.arange(n) + .5) / n
        V = np.concatenate([np.stack([c[0] + q * np.cos(t), 0 * t + v, c[2] + q * np.sin(t)], 1) for q, v in prof])
        i, j = np.arange(n), (np.arange(n) + 1) % n
        T = np.concatenate([np.concatenate([np.stack([k + i, k + j, k + n + j], 1), np.stack([k + i, k + n + j, k + n + i], 1)]) for k in range(0, n * (len(prof) - 1), n)])
        up = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])[:, 1].sum() * out
        spots = _spots(rr, aa, y, there)
        b.V, b.T, b.solid = V, T if up > 0 else T[:, ::-1], None
        if spots:
            V = np.array([[(c[0] + q * math.cos(a), np.interp(q, prof[:, 0], prof[:, 1]) + out * .005, c[2] + q * math.sin(a)) for q, a in o] for o in spots]).reshape(-1, 3)
            T = np.concatenate([[(k, k + 1, k + 2), (k, k + 2, k + 3)] for k in range(0, len(V), 4)])
            if np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])[:, 1].sum() * out < 0:
                T = T[:, ::-1]
            parts.append(Part("RIM HOLES", "black", V, T, np.tile([0, out, 0], (len(V), 1)), p.node))
            more.append(Bit(len(parts) - 1, V, T, _lengths(V)))
    return parts, have + more


def _line(P, tol) -> np.ndarray:
    """A line with as few points as stay within ``tol``."""
    if len(P) < 3:
        return P
    d = P[-1] - P[0]
    off = np.abs(d[0] * (P[:, 1] - P[0, 1]) - d[1] * (P[:, 0] - P[0, 0])) / (np.hypot(*d) + 1e-12)
    k = int(off.argmax())
    return P[[0, -1]] if off[k] <= tol else np.r_[_line(P[:k + 1], tol)[:-1], _line(P[k:], tol)]


def _spots(rr, aa, y, there) -> list:
    """The holes in a disc: four corners each, (radius, angle)."""
    miss = ~np.isfinite(y) & there[:, None]
    best = []
    for i in np.flatnonzero(there):
        edge = np.flatnonzero(miss[i] & ~np.roll(miss[i], 1))
        if len(edge) >= 3 and miss[i].mean() > (best[1] if best else .08):
            best = [i, miss[i].mean(), edge]
    if not best:
        return []
    i, _m, edge = best
    out, step = [], aa[1]
    for e in edge:
        wide = int(np.argmin(np.roll(miss[i], -e)))
        mid = int(e + wide // 2) % len(aa)
        lo = hi = i
        while lo > 0 and miss[lo - 1, mid]:
            lo -= 1
        while hi < len(rr) - 1 and miss[hi + 1, mid]:
            hi += 1
        a, w = (e + (wide - 1) / 2) * step, .42 * wide * step
        r0, r1 = rr[lo], max(rr[hi], rr[lo] + .01)
        out.append([(r0, a - w), (r1, a - w), (r1, a + w), (r0, a + w)])
    return out


def _mixed(n) -> np.ndarray:
    """0 … n - 1 shuffled, always the same: in a grid's own order every sample fell in one row, behind the beam at a curtain's foot."""
    return np.random.default_rng(n).permutation(n)


def _outside(parts) -> list:
    """Without the seats and the like that one sees through glass at most. The name alone is not enough: a trailer has a CURTAIN too, a timber
    truck BUNKS, a crane a SEAT."""
    maybe = [p for p in parts if len(p.T) and any(w in p.name for w in INSIDE)]
    if not maybe:
        return list(parts)
    one = [Part(p.name, "", p.V, p.T, p.N) for p in parts]             # (glass stands in the way here, and so do the doors)
    look = _Look(one, [(i, p.V, p.T) for i, p in enumerate(parts)])
    gone = set()
    for p in maybe:
        t = p.V[p.T]
        c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        a = np.linalg.norm(c, axis=1)
        mix = _mixed(len(a))
        run = np.cumsum(a[mix])
        k = mix[np.searchsorted(run, (np.arange(24) + .5) / 24 * run[-1]).clip(0, len(a) - 1)]
        way = c[k] / np.maximum(a[k], 1e-15)[:, None]
        open_ = sum(max(look.free("body", (t[i].mean(0) + s * u * 5e-4).tolist(), s * u, 1) for s in (1, -1)) > 0 for i, u in zip(k, way))
        if open_ <= 3:
            gone.add(id(p))
    return [p for p in parts if id(p) not in gone]


def mark_seen(parts, all_bits, pixel, most=10) -> None:
    """``shows`` = about how many square metres of a piece one sees from outside, all round and from above; one sees through glass."""
    look = _Look(parts, [(b.of, b.V, b.T) for b in all_bits])
    for b in all_bits:
        if b.size[1] < pixel and not b.lamp:
            continue
        t = b.V[b.T]
        c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        a = np.linalg.norm(c, axis=1)
        way = c / np.maximum(a, 1e-15)[:, None]
        order = np.lexsort((_mixed(len(a)), way[:, 0].round(1), way[:, 1].round(1), way[:, 2].round(1)))     # spread over all the ways it faces
        run = np.cumsum(a[order])
        k = order[np.searchsorted(run, (np.arange(most) + .5) / most * run[-1]).clip(0, len(a) - 1)]
        got = [0.0] * most
        for j, i in enumerate(k):
            w = _IN[j % 4]
            p = w @ t[i]
            for u in ([way[i]] if b.solid is not None else [way[i], -way[i]]):
                f = look.free(parts[b.of].node, (p + u * 5e-4).tolist(), u)
                b.outer = b.outer + f * u
                got[j] = max(got[j], f)
        b.shows = sum(got) / most * float(a.sum() / 2)
    for view in OUTLINES:                                              # and what stands alone against the sky, however little of it one sees
        cell = max(pixel, .02)
        m = _masks([b.V[b.T] for b in all_bits], view, cell)
        k = np.bincount(np.concatenate(m), minlength=1)
        for b, q in zip(all_bits, m):
            alone = int((k[q] == 1).sum())
            if alone > 1:
                b.shows = max(b.shows, alone * cell * cell)


_IN = np.array([(1 / 3, 1 / 3, 1 / 3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8)])
_MORE = np.array([(.02 + .94 * a / 4, .02 + .94 * b / 4, .02 + .94 * (4 - a - b) / 4) for a in range(5) for b in range(5 - a)])


def _seen_only(parts, have, got, deep=5e-4) -> None:
    """Triangles nobody sees from anywhere outside go: a box's back against a wall, the underside, what other pieces cover by
    more than ``deep`` (what is thinner will itself be thinned, and then there would be a hole)."""
    look = _Look(parts, [(b.of, *g) for b, g in zip(have, got) if g is not None])
    for i, (b, g) in enumerate(zip(have, got)):
        if g is None or b.lamp or parts[b.of].mat in looks.GLASS:
            continue
        V, T = g
        t = V[T]
        c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        c /= np.linalg.norm(c, axis=1, keepdims=True) + 1e-15
        P = np.einsum("wk,tkc->twc", _IN, t)
        long = np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1)
        sides = (1,) if b.solid is not None else (1, -1)
        node = parts[b.of].node
        ok = [any(look.free(node, (q + s * u * o).tolist(), s * u, 1, _FEW) for s in sides for o in (5e-4, deep) for q in (p if m < .3 else _MORE @ x)) for p, u, m, x in zip(P, c, long, t)]
        got[i] = (V, T[np.array(ok, bool)]) if any(ok) else None


def _less(b: Bit, tol, thin, box=math.inf):
    """The piece within ``tol`` of where it was, with fewer triangles; one as thin as ``thin`` becomes a sheet."""
    got = [(b.V, b.T)]
    me = b.solid.simplify(min(tol, .4 * b.size[2])).to_mesh64()
    if len(me.tri_verts):
        got.append((np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int)))
    if len(b.T) > 12:
        got.append(_box(b, min(tol, box)))
    if b.size[2] <= thin:
        got.append(_sheet(b, tol))
    return min((g for g in got if g is not None), key=lambda g: len(g[1]))


def _own(b: Bit):
    """Its middle and its own three directions, the longest first."""
    c = b.V.mean(0)
    _w, R = np.linalg.eigh((b.V - c).T @ (b.V - c))
    R = R[:, ::-1]
    return c, R * (1, 1, np.sign(np.linalg.det(R)))


def _box(b: Bit, tol):
    """The piece as a plain box, when its rounded corners are no further away than one and a half times ``tol``."""
    c, R = _own(b)
    P = (b.V - c) @ R
    lo, hi = P.min(0), P.max(0)
    if b.solid.volume() < .75 * np.prod(hi - lo):
        return None
    V = np.array([[(lo, hi)[i >> k & 1][k] for k in range(3)] for i in range(8)])
    if np.linalg.norm(V[:, None] - P, axis=2).min(1).max() > 1.5 * tol:
        return None
    T = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    return V @ R.T + c, np.array(T)


def _sheet(b: Bit, tol):
    """A piece thinner than the tolerance as one flat sheet with its outline, on its outer side. (A sheet has two sides: it is seen from both.)"""
    c, R = _own(b)
    P = (b.V - c) @ R
    t = P[b.T]
    d, e = t[:, 1, :2] - t[:, 0, :2], t[:, 2, :2] - t[:, 0, :2]
    up = d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0] > 1e-10
    if not up.any():
        return None
    S = m3.CrossSection(list(t[up][:, :, :2]), m3.FillRule.NonZero).simplify(tol / 2)
    if S.is_empty():
        return None
    q = [np.asarray(p) for p in S.to_polygons()]
    T = np.asarray(m3.triangulate(q), int)
    V, out = np.concatenate(q), b.outer @ R[:, 2] >= 0
    return np.column_stack([V, np.full(len(V), P[:, 2].max() if out else P[:, 2].min())]) @ R.T + c, T if out else T[:, ::-1]


def fewer(parts, limit: int, most: float, pixel: float, seen: bool = True) -> list:
    """The parts with at most ``limit`` triangles, their outline within ``most`` metres where that can be done."""
    parts = _outside(parts)
    have = bits(parts)
    if not have:
        return []
    parts, have = _discs(parts, have, most)
    if seen:
        mark_seen(parts, have, pixel)
    lamps = {}
    for b in have:                                                     # every lamp keeps a face that can shine, if only its reflector behind a shared glass
        name = parts[b.of].lamp.rpartition(":")[0]
        if name:
            lamps.setdefault(name, []).append(b)
    for own in lamps.values():
        if not any(b.lamp and b.shows > 0 for b in own):
            b = max(own, key=lambda b: (b.shows, b.lamp, b.size[0] * b.size[1]))
            b.lamp, b.shows = True, max(b.shows, 1e-4)
    have = [b for b in have if b.shows > 0 and (b.size[1] >= pixel or b.lamp)]
    less = _versions(parts, have, most, limit)
    for _k in (.5, 1.0):                                               # as little as the limit asks for
        got = next(less)
        if _count(got) <= limit:
            return _together(parts, have, got)
    got = _best(have, [got, *less], limit, most, max(pixel, .02))
    if not any(g is not None for g in got):                            # one piece alone and far too many points: rough, but there
        i = max(range(len(have)), key=lambda k: have[k].shows)
        got[i] = (have[i].V, next(collapsed(have[i].V, have[i].T, [math.inf], limit)))
    return _together(parts, have, got)


STEPS = (1.0, 1.8, 3.0, 5.0)                                          # how many times ``most`` a piece may be off when the limit asks for more


def _count(got) -> int:
    return sum(len(g[1]) for g in got if g is not None)


def _versions(parts, have, most, limit):
    """All pieces, coarser each time; the open ones together, which is many times faster than one by one."""
    sheets = [i for i, b in enumerate(have) if b.solid is None]
    if sheets:
        n = np.cumsum([0] + [len(have[i].V) for i in sheets])
        left = collapsed(np.concatenate([have[i].V for i in sheets]), np.concatenate([have[i].T + k for i, k in zip(sheets, n)]), [k * most for k in (.5, *STEPS)],
                         hem=np.concatenate([np.full(len(have[i].V), most if have[i].size[0] > .4 else math.inf) for i in sheets]))
    last = None
    for k in (.5, *STEPS):
        got = [None if b.solid is None else _less(b, k * most, most * (1 if b.size[0] > .3 else 1.3), 1.3 * most) for b in have]
        if sheets:
            T = next(left)
            whose = np.searchsorted(n, T[:, 0], "right") - 1
            for j, i in enumerate(sheets):
                u, inv = np.unique(T[whose == j] - n[j], return_inverse=True)
                got[i] = (have[i].V[u], inv.reshape(-1, 3)) if len(u) else None
        for i, b in enumerate(have):                                   # (a lamp smaller than what may go stays as the smallest it was)
            if b.lamp and got[i] is None:
                got[i] = last[i] if last else (b.V, b.T)
        last = list(got)
        if _count(got) > limit:
            _seen_only(parts, have, got, most)
        yield got


def _best(have, steps, limit, most, cell) -> list:
    """For each piece one of its versions, or none, so that the whole is within ``limit``: again and again the step that loses least for the
    triangles it saves. Lost = how much of the outline goes (it counts ``EDGE`` times), and how much of what one sees (``GONE`` times when the piece goes whole)."""
    n = np.array([[0 if g is None else len(g[1]) for g in got] for got in steps] + [[0] * len(have)])             # [version][piece]; the last is "gone"
    masks = [_masks([np.zeros((0, 3, 3)) if g is None else g[0][g[1]] for g in steps[0]], view, cell) for view in OUTLINES]
    count = [np.bincount(np.concatenate(m), minlength=1) for m in masks]
    all_of = np.array([max(max(len(m[i]) for m in masks), 1) for i in range(len(have))])
    shows, around = np.array([b.shows for b in have]), np.array([b.size[0] + b.size[1] for b in have])
    lamp, now, each = np.array([b.lamp for b in have]) * 1e3, np.zeros(len(have), int), np.arange(len(have))
    done = []
    while n[now, each].sum() > limit:
        alone = np.array([max(int((k[m[i]] == 1).sum()) for m, k in zip(masks, count)) for i in each])
        off = np.array(STEPS)[:, None] * most * around * (2 + EDGE / 4 * alone / all_of)
        lost = np.concatenate([np.minimum(off, shows + EDGE * alone * cell * cell), (GONE * shows + EDGE * alone * cell * cell + lamp)[None]])
        lost[n == 0] = np.broadcast_to(lost[-1], lost.shape)[n == 0]       # (coarser than the piece itself: gone as well)
        less = n[now, each] - n
        rate = np.where((less > 0) & (np.arange(len(n))[:, None] > now), (lost - lost[now, each]).clip(0) / np.maximum(less, 1), np.inf)
        to = rate.argmin(0)
        rate = rate.min(0)
        order = [i for i in np.argsort(rate, kind="stable")[:max(1, int((n[now, each] > 0).sum()) // 15)] if np.isfinite(rate[i])]
        if not order:
            break
        for i in order:
            done.append((i, now[i]))
            now[i] = to[i]
            if n[to[i], i] == 0:
                for m, k in zip(masks, count):
                    k[m[i]] -= 1
            if n[now, each].sum() <= limit:
                break
    for i, k in reversed(done):                                       # a large piece took away more than was asked: some come back
        if n[now, each].sum() - n[now[i], i] + n[k, i] <= limit:
            now[i] = k
    return [None if k == len(steps) else steps[k][i] for i, k in enumerate(now)]


EDGE, GONE = 30.0, 8.0                                                # (a piece that goes leaves another colour in its place)
OUTLINES = tuple((np.array([math.sin(a), math.cos(a), 0.0]), np.array([-math.sin(e) * math.cos(a), math.sin(e) * math.sin(a), math.cos(e)]))
                 for a, e in ((math.pi / 2, 0.0), (math.radians(38), .09), (math.radians(142), .09)))


def _masks(tris: list, view, cell) -> list:
    """The squares of a grid that each piece's triangles cover, seen from there, as their numbers."""
    who = np.repeat(np.arange(len(tris)), [len(t) for t in tris])
    t = np.concatenate(tris)
    P = np.stack([t @ view[0], t @ view[1]], 2) / cell
    P -= np.floor(P.min((0, 1)))
    lo, hi = np.floor(P.min(1)).astype(int), np.ceil(P.max(1)).astype(int)
    wide, n = int(hi[:, 1].max()) + 1, hi - lo + 1
    out = [np.zeros(0, int)]
    size = n[:, 0] * n[:, 1]
    k = np.repeat(np.arange(len(t)), size)
    j = np.arange(len(k)) - np.repeat(np.cumsum(size) - size, size)
    x, y = lo[k, 0] + j // n[k, 1], lo[k, 1] + j % n[k, 1]
    d = np.stack([(P[k, (c + 1) % 3, 0] - P[k, c, 0]) * (y - P[k, c, 1]) - (P[k, (c + 1) % 3, 1] - P[k, c, 1]) * (x - P[k, c, 0]) for c in range(3)], 1)
    ok = (d >= 0).all(1) | (d <= 0).all(1)
    code = np.unique(who[k[ok]] * (wide * (int(hi[:, 0].max()) + 1)) + x[ok] * wide + y[ok])
    piece, at = np.divmod(code, wide * (int(hi[:, 0].max()) + 1))
    cut = np.searchsorted(piece, np.arange(len(tris) + 1))
    return [at[cut[i]:cut[i + 1]] for i in range(len(tris))]


def _together(parts, have, got) -> list:
    """The pieces as parts again, their shine taken from the shape they come from."""
    out = {}
    for b, g in zip(have, got):
        if g is not None and len(g[1]):
            out.setdefault(b.of, []).append(g)
    done = []
    for i, gs in sorted(out.items()):
        p, n = parts[i], np.cumsum([0] + [len(V) for V, _T in gs])
        V, T, N = auto_smooth(np.concatenate([V for V, _T in gs]), np.concatenate([T + k for (_V, T), k in zip(gs, n)]), 40)
        done.append(shine(p, Part(p.name, p.mat, V, T, N, p.node, p.lamp, p.zone)))
    return done


def shine(p: Part, q: Part) -> Part:
    """``q``'s normals as ``p`` has them at the same place, where the two look the same way."""
    near = BVHTree.FromPolygons(p.V.tolist(), p.T.tolist()).find_nearest
    t = p.T[[near(v)[2] for v in q.V.tolist()]]
    w = 1 / (np.linalg.norm(p.V[t] - q.V[:, None], axis=2) + 1e-6)
    n = (p.N[t] * w[:, :, None]).sum(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    same = np.einsum("ij,ij->i", n, q.N) > .8
    N = q.N.copy()
    N[same] = n[same]
    if p.uv is not None:
        uv = (p.uv[t] * w[:, :, None]).sum(1) / w.sum(1)[:, None]
        return replace(q, N=N, uv=uv)
    return replace(q, N=N)
