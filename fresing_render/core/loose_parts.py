"""Parts that touch nothing (task 0852j), for the finder of joints (``core/auto_joints.py``) – no Blender.

* ``Near`` – which part stands nearest to a part that touches nothing, measured from the surfaces, not from the boxes: a
  release button 1 mm in front of the spindle housing belongs to the housing, not to the cabinet whose box holds both.
* ``door_pairs`` – two parts (or two groups of parts) that touch only each other, one the mirror image of the other, with
  a long rail beside them or an opening behind them: like a pair of sliding doors. Always a **guess** – nothing in the
  shapes holds them –, so the window shows it as one and does not tick it.

Metres, world coordinates.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import auto_contacts as AC
from .clash import closest_on_triangles

CLOSE = 0.05            # m: a part no farther from another one than this goes along when that one moves; a junction box
                        # on a wall 180 mm from a door does not belong to the door
FEW, FACES = 64, 300    # corners of the one part and triangles of the other looked at closely
LOOKED = 16             # pairs of parts looked at closely
ALL = 40                # up to so many loose groups each is measured; of more, only those close to something that moves
SAME = 0.03             # two halves are one the mirror of the other: sizes and volumes within 3 %
BESIDE = 0.12           # m: a rail, or the wall with the opening, is no farther from the doors than this
LONG = 1.3              # a rail is at least this many times as long as the closed pair is wide …
THIN = 0.12             # … and no thicker than this share of its length


@dataclass
class Loose:
    """Parts that touch nothing (they touch at most each other). ``parts``: them; ``near``: the part nearest to them;
    ``gap``: how far it is (m; nan: not measured, see ``put``); ``along``: whether they go along with that part when it
    moves (else they stand still)."""
    parts: tuple
    near: int
    gap: float
    along: bool = False


@dataclass
class Pair:
    """Two halves that look like sliding doors. ``halves``: their parts; ``direction``: the way from the first to the
    second; ``beside``: the rail, or the part with the opening; ``opening``: which of the two it is."""
    halves: tuple
    direction: np.ndarray
    beside: int
    opening: bool


def _to_box(P: np.ndarray, lo, hi) -> np.ndarray:
    """How far each of the triangles / points (n, …, 3) is from a box, by its own box (n,)."""
    a, b = (P, P) if P.ndim == 2 else (P.min(axis=1), P.max(axis=1))
    g = np.maximum(0.0, np.maximum(lo - b, a - hi))
    return np.sqrt(np.einsum("ij,ij->i", g, g))


class Near:
    """Distances between placed parts (``AC.Part``; ``lo`` / ``hi`` = their world boxes)."""

    def __init__(self, parts, lo, hi):
        self.parts, self.lo, self.hi = parts, lo, hi
        self.kept: dict = {}
        self.gaps: dict = {}

    def points(self, i: int) -> np.ndarray:
        if i not in self.kept:
            if len(self.kept) > 64:
                self.kept.clear()
            p = self.parts[i]
            M = np.asarray(p.matrix, np.float64)
            self.kept[i] = np.asarray(p.shape.points, np.float64) @ M[:3, :3].T + M[:3, 3]
        return self.kept[i]

    def boxes_apart(self, i: int) -> np.ndarray:
        """How far every part's box is from part ``i``'s."""
        g = np.maximum(0.0, np.maximum(self.lo - self.hi[i], self.lo[i] - self.hi))
        return np.sqrt(np.einsum("ij,ij->i", g, g))

    def gap(self, i: int, j: int) -> float:
        """How far the surfaces of two parts are from each other (the corners of each to the faces of the other)."""
        key = (min(i, j), max(i, j))
        if key in self.gaps:
            return self.gaps[key]
        best = np.inf                                        # (squared)
        for a, b in ((i, j), (j, i)):
            P, V = self.points(a), self.points(b)
            T = V[self.parts[b].shape.tris]
            far = _to_box(T, self.lo[a], self.hi[a])
            T = T[np.argpartition(far, FACES)[:FACES]] if len(T) > FACES else T
            far = _to_box(P, self.lo[b], self.hi[b])
            P = P[np.argpartition(far, FEW)[:FEW]] if len(P) > FEW else P
            d = P[:, None, None] - T[None]                   # to the corners: never nearer than the faces themselves …
            best = min(best, float(np.einsum("nkcj,nkcj->nkc", d, d).min()))
            lo, hi = T.min(axis=1), T.max(axis=1)            # … and only faces whose box is nearer than that are worth it
            d = np.maximum(0.0, np.maximum(lo[None] - P[:, None], P[:, None] - hi[None]))
            x, y = np.nonzero(np.einsum("nkj,nkj->nk", d, d) < best)
            if len(x):
                q = P[x]
                d = closest_on_triangles(q, T[y]) - q
                best = min(best, float(np.einsum("ij,ij->i", d, d).min()))
        self.gaps[key] = float(np.sqrt(best))
        return self.gaps[key]

    def nearest(self, group: list, among: np.ndarray, body: np.ndarray, looked: int = LOOKED) -> tuple:
        """The part of ``among`` nearest to a group of parts: (part, gap); (-1, inf) when there is none. Measured from the
        surfaces up to ``CLOSE``, farther off from the boxes. ``body``: the body of every part – when all that is close is
        one body, a few looks do."""
        if not len(among):
            return -1, np.inf
        far = np.stack([self.boxes_apart(i)[among] for i in group])
        best, gap = -1, np.inf
        near_ones = np.flatnonzero(far.ravel() <= CLOSE)         # (only these are put in order: the rest is the model)
        order = near_ones[np.argsort(far.ravel()[near_ones], kind="stable")] if len(near_ones) else \
            np.array([int(np.argmin(far))])
        close = np.unique(body[among[near_ones % len(among)]])
        for k in order[:looked if len(close) > 1 else 3].tolist():
            i, j = divmod(k, len(among))
            if far[i, j] >= min(gap, CLOSE + 1e-9):
                break
            g = self.gap(group[i], int(among[j]))
            if g < gap - 1e-6:
                best, gap = int(among[j]), g
        if best < 0:
            i, j = divmod(int(order[0]), len(among))
            best, gap = int(among[j]), self.gap(group[i], int(among[j]))
        return best, gap


def _far2(near: Near, lo, hi, among):
    """How far (squared) boxes are from those of the parts ``among``, 256 boxes at a time: there are thousands of loose bolts
    in a big model."""
    a, b = near.lo[among].astype(np.float32), near.hi[among].astype(np.float32)
    lo, hi = np.asarray(lo, np.float32), np.asarray(hi, np.float32)
    for k in range(0, len(lo), 256):
        far = np.zeros((len(lo[k:k + 256]), len(among)), np.float32)
        for x in range(3):
            g = np.maximum(a[None, :, x] - hi[k:k + 256, x, None], lo[k:k + 256, x, None] - b[None, :, x])
            np.maximum(g, 0.0, out=g)
            far += np.multiply(g, g, out=g)
        yield far


# ------------------------------------------------------------------------------------------------ where loose parts go

def put(near: Near, U, left: list, movers: set, keep_apart: set) -> list:
    """Join the loose bodies ``left`` (roots) of ``U`` (``auto_joints._Bodies``) with what they belong to -> [Loose].

    ``movers``: the roots of the bodies that move against a bigger one. A loose body close to one of those (``CLOSE``, by
    the boxes) goes with the part whose surface is nearest – the mover's, the frame's or another loose body's, and then
    on together. All others stand still, with the nearest body that stands. ``keep_apart``: parts nothing is joined to
    here but by their own nearness (the halves of a pair of doors count as movers)."""
    n = len(near.parts)
    idx = np.arange(n)
    out: list = []
    most = max(U.vol.values())
    every = len(left) <= ALL
    left = set(left)
    movers = {U.find(m) for m in movers} | {U.find(i) for i in keep_apart}

    def roots():
        return np.array([U.find(i) for i in range(n)])

    look = sorted(left)
    seen, hot = np.zeros(n, bool), np.zeros(n, bool)             # the movers looked at, the loose parts close to one
    while look:
        root = roots()
        if not every:                                            # those whose box is close to a part that moves
            M = np.flatnonzero(np.isin(root, list(movers)))
            L = np.flatnonzero(np.isin(root, look))
            if not len(M) or not len(L):
                break
            new = M[~seen[M]]                                    # (against what moves since the last round only)
            seen[new] = True
            cold = L[~hot[L]]
            if len(new) and len(cold):
                hot[cold] = np.concatenate([(d <= CLOSE * CLOSE).any(axis=1)
                                            for d in _far2(near, near.lo[cold], near.hi[cold], new)])
            look = sorted({int(x) for x in root[L[hot[L]]]})
        now = {}
        for r in look:
            q, gap = near.nearest([int(i) for i in idx[root == r]], idx[root != r], root, LOOKED if every else LOOKED // 2)
            if q >= 0:
                now[r] = (gap, q)
        if not now:
            break
        done = []
        for r, (gap, q) in sorted(now.items()):
            if int(root[q]) in left:
                U.join(r, q, force=True)                         # two loose ones: together, and looked at once more
            else:
                done.append((gap, r, q))
        gone = set()
        if len(done) < len(now):                                 # (some of the loose ones went together)
            root = roots()
        for gap, r, q in sorted(done):
            r = U.find(r)
            if r in gone:
                continue
            it = Loose(tuple(int(i) for i in idx[root == r]), q, gap)
            # (what is as big as the frame itself is not carried; far off, it does not belong to that part)
            it.along = gap <= CLOSE and U.vol[r] <= 0.5 * most
            out.append(it)
            gone.add(r)
        for it in out[len(out) - len(gone):]:
            q = it.near if it.along or U.find(it.near) not in movers else _stands(near, U, it.parts, left, movers)
            moving = U.find(q) in movers
            U.join(it.parts[0], q, force=True)
            if moving:
                movers.add(U.find(q))
        left = {U.find(r) for r in left} - {U.find(it.parts[0]) for it in out}
        look = sorted({U.find(r) for r in look} & left) if every else sorted(left)
        if not gone and not any(int(root[q]) in left or U.find(q) in left for _g, q in now.values()):
            break
    # the others: they stand
    root = roots()
    left = sorted({U.find(r) for r in left})
    order = np.argsort(root, kind="stable")
    cut = np.flatnonzero(np.diff(root[order])) + 1
    groups = {int(root[g[0]]): g for g in np.split(order, cut)}
    if left and len(set(root.tolist())) > len(left):
        rest = np.flatnonzero(~np.isin(root, left))
        lo = np.array([near.lo[groups[r]].min(0) for r in left])
        hi = np.array([near.hi[groups[r]].max(0) for r in left])
        k = 0
        for far in _far2(near, lo, hi, rest):
            for q in np.argmin(far, axis=1).tolist():
                out.append(Loose(tuple(int(i) for i in groups[left[k]]), int(rest[q]), float("nan")))
                k += 1
        for it in out[len(out) - len(left):]:
            q = it.near if U.find(it.near) not in movers else _stands(near, U, it.parts, set(), movers)
            U.join(it.parts[0], q, force=True)
    return out


def _stands(near: Near, U, group, loose: set, movers: set) -> int:
    """The body that loose parts stand still with: the nearest one by its box that does not move (of several, the biggest)."""
    root = np.array([U.find(i) for i in range(len(near.parts))])
    every = set(root.tolist()) - {U.find(group[0])}
    lo, hi = near.lo[list(group)].min(0), near.hi[list(group)].max(0)

    def far(r):
        m = root == r
        g = np.maximum(0.0, np.maximum(near.lo[m].min(0) - hi, lo - near.hi[m].max(0)))
        return round(float(g @ g), 6), -U.vol[r], r
    for some in (every - loose - movers, every - loose, every):
        if some:
            return min(some, key=far)
    return group[0]


# ------------------------------------------------------------------------------------------------ sliding doors

def _alike(a, b) -> bool:
    return bool(np.all(np.abs(np.asarray(a) - np.asarray(b)) <= SAME * np.maximum(np.abs(a), np.abs(b)) + 1e-4))


def _hit(near: Near, i: int, p, d, reach: float) -> bool:
    """Whether a line from ``p`` both ways along ``d``, ``reach`` long, meets part ``i``."""
    T = near.points(i)[near.parts[i].shape.tris]
    e, f = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    h = np.cross(d, f)
    a = np.einsum("ij,ij->i", e, h)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = p - T[:, 0]
        u = np.einsum("ij,ij->i", s, h) / a
        q = np.cross(s, e)
        v = q @ d / a
        t = np.einsum("ij,ij->i", f, q) / a
        return bool(np.any((u >= 0) & (v >= 0) & (u + v <= 1) & (np.abs(t) <= reach)))


def door_pairs(near: Near, C: dict, vol: np.ndarray, skip) -> list:
    """The pairs of sliding doors. ``C``: the contacts by pair of parts; ``skip(part)``: a fastener (never a door)."""
    n = len(near.parts)
    adj: dict = {}
    first: dict = {}
    for a, b in C:
        first.setdefault(a, []).append((a, b))
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    def group(start: int, without=frozenset()) -> set:
        seen, todo = {start}, [start]
        while todo:
            x = todo.pop()
            for y in adj.get(x, ()):
                if y not in seen and frozenset((x, y)) not in without:
                    seen.add(y)
                    todo.append(y)
        return seen

    out, done = [], set()
    main = group(int(np.argmax(vol))) if n else set()
    for i in range(n):
        if i in done or i in main or i not in adj:
            continue
        whole = group(i)
        done |= whole
        if len(whole) > 200:
            continue
        mine = sorted(k for x in whole for k in first.get(x, ()))
        for (a, b) in mine:
            if skip(a) or skip(b) or not _alike(vol[a], vol[b]):
                continue
            cs = C[(a, b)]
            if any(c.kind != "flat" for c in cs):
                continue
            d = np.asarray(cs[0].direction, np.float64)                  # a's outward normal: from a to b
            ax = int(np.argmax(np.abs(d)))
            if abs(d[ax]) < AC.PAR:
                continue                                                 # (a pair askew to the model's axes: not read)
            at = float(cs[0].point[ax])
            cut = {frozenset(k) for k in mine
                   if all(c.kind == "flat" and abs(c.direction[ax]) > AC.PAR and abs(c.point[ax] - at) < 0.002
                           for c in C[k])}                               # everything that meets in that plane
            A, B = group(a, cut), group(b, cut)
            if b in A:
                continue
            pair = _doors(near, sorted(A), sorted(B), ax, 1.0 if d[ax] > 0 else -1.0, at, vol)
            if pair is not None:
                out.append(pair)
                break
    return out


def _doors(near: Near, A: list, B: list, ax: int, sign: float, at: float, vol) -> Pair | None:
    alo, ahi = near.lo[A].min(axis=0), near.hi[A].max(axis=0)
    blo, bhi = near.lo[B].min(axis=0), near.hi[B].max(axis=0)
    if not _alike(ahi - alo, bhi - blo) or not _alike(vol[A].sum(), vol[B].sum()):
        return None
    others = [k for k in range(3) if k != ax]
    if any(abs(alo[k] - blo[k]) > 0.01 or abs(ahi[k] - bhi[k]) > 0.01 for k in others):
        return None                                                      # not beside each other
    size = ahi - alo
    thin = min(others, key=lambda k: size[k])
    tall = 3 - ax - thin
    if size[thin] > 0.35 * min(size[ax], size[tall]) or min(size[ax], size[tall]) < 0.1:
        return None                                                      # doors are flat
    lo, hi = np.minimum(alo, blo), np.maximum(ahi, bhi)
    wide = hi[ax] - lo[ax]
    mine = set(A) | set(B)
    d = np.zeros(3)
    d[ax] = sign
    rail = opening = None
    for k in range(len(near.parts)):
        if k in mine:
            continue
        s = near.hi[k] - near.lo[k]
        g = np.maximum(0.0, np.maximum(near.lo[k] - hi, lo - near.hi[k]))
        if float(np.linalg.norm(g)) > BESIDE:
            continue
        if s[ax] >= LONG * wide and max(s[thin], s[tall]) <= THIN * s[ax]:
            far = float(np.linalg.norm(g))
            if near.lo[k][ax] <= lo[ax] + 0.01 and near.hi[k][ax] >= hi[ax] - 0.01 and (rail is None or far < rail[0]):
                rail = (far, k)
        elif opening is None and s[ax] > wide and s[tall] > size[tall]:
            mid = 0.5 * (lo + hi)
            t = np.zeros(3)
            t[thin] = 1.0
            reach = 0.5 * size[thin] + BESIDE
            # nothing behind the middle of either door, a wall behind the places just outside them
            clear = not any(_hit(near, k, np.where(np.arange(3) == ax, x, mid), t, reach)
                            for x in (0.5 * (alo[ax] + ahi[ax]) + 0.013 * wide, 0.5 * (blo[ax] + bhi[ax]) + 0.013 * wide))
            if clear:
                beside = [mid.copy() for _ in range(2)]
                beside[0][ax], beside[1][ax] = lo[ax] - 0.06 * wide, hi[ax] + 0.06 * wide
                if all(_hit(near, k, p, t, reach) for p in beside):
                    opening = k
    if rail is None and opening is None:
        return None
    return Pair((tuple(A), tuple(B)), d, rail[1] if rail is not None else opening, rail is None)
