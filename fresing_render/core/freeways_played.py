"""The realistic take-apart **as it is played** (task 1000a). No Blender here.

``core/freeways.py`` finds each piece's way out among the pieces still in their place. In a film more happens: pieces of
one round move at the same time, and the pieces of earlier rounds stand parked in the air, perhaps right in the way of a
later one (0996d and its brothers: a slide through a parked rail, a brake disc through the parked drive). Here:

* ``arrange`` puts the rounds, ways and distances right so that nothing meets on the way: a piece in the way is parked
  further out along its own way, the next one stops before it, takes another free way, or leaves in a round of its own.
* ``touches`` plays any set of moves – the user's own rows, windows and joints at other values too – and names every pair
  that meets, with the moment. Straight sweeps between the moments anything starts or stops: nothing slips through
  between two frames.

A **move** of a piece = [(vector, (start, end)), …]: straight moves added up, each in its own part of the time line. The
rays are ``freeways.Model.first``: one piece moved against another that stands ``r`` away from its CAD place.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import freeways as F

STILL = 1e-7                 # m: no move
STEPS = 48                   # two moves with different parts of the time line: this many straight bits per unit of it
PUSHES = 6                   # so many pieces are parked further out for one that passes them
DEEP = 0.01                  # two pieces drawn into each other: a point this share of the smaller one's size deep
TRIES = 4                    # so often a shortened way is tested again
KEEP = 0.25                  # the last resort: a piece that stops early still goes this share of its distance


@dataclass
class Touch:
    """Pieces ``i`` and ``j`` (indices) meet at ``t`` on the time line of the moves."""
    i: int
    j: int
    t: float


def _box_meets(model, i, j, r, v) -> bool:
    lo = model.lo[i] + r + np.minimum(v, 0.0)
    hi = model.hi[i] + r + np.maximum(v, 0.0)
    return bool(np.all(lo <= model.hi[j]) and np.all(hi >= model.lo[j]))


def sweep(model, i: int, j: int, r, v) -> float | None:
    """Piece ``i``, standing ``r`` from its CAD place as piece ``j`` sees it, moves by ``v`` (as ``j`` sees it): how far
    it gets before they meet, or None."""
    n = float(np.linalg.norm(v))
    if n < STILL or not _box_meets(model, i, j, r, v):
        return None
    return model.first(i, v / n, j, r=r, limit=n, played=True)


# ---------------------------------------------------------------------------
# any moves, played
# ---------------------------------------------------------------------------

def _share(win, t: float, ease) -> float:
    s = F.window_at(win, t)
    return float(ease(s)) if ease is not None and 0.0 < s < 1.0 else s


def place(move, t: float, ease=None) -> np.ndarray:
    out = np.zeros(3)
    for v, w in move:
        out = out + np.asarray(v, float) * _share(w, t, ease)
    return out


def _ends(move) -> set:
    out = set()
    for v, w in move:
        if float(np.linalg.norm(v)) > STILL:
            out |= {0.0, 1.0} if w is None else {float(w[0]), float(w[1])}
    return out


def _one_way(moves, p, q) -> bool:
    """Do all the moves that run between ``p`` and ``q`` have the same part of the time line (then they are straight
    as seen from one another, whatever the easing)?"""
    wins = {(0.0, 1.0) if w is None else (float(w[0]), float(w[1])) for m in moves for v, w in m
            if float(np.linalg.norm(v)) > STILL}
    return len({w for w in wins if w[0] < q - 1e-9 and w[1] > p + 1e-9}) <= 1


def stuck(model, i: int, j: int, r) -> bool:
    """Do pieces ``i`` and ``j`` stand in each other when ``i`` stands ``r`` from its CAD place as ``j`` sees it, though
    they are not drawn so (a thread in its hole)?"""
    if float(np.linalg.norm(r)) < STILL or not _box_meets(model, i, j, r, np.zeros(3)):
        return False
    a, b = model.meshes[i], model.meshes[j]
    return (inside(a, b, r) or inside(b, a, -np.asarray(r))) and not (inside(a, b) or inside(b, a))


def meet(model, i: int, j: int, mi, mj, ease=None, span=(0.0, 1.0), steps: float = STEPS) -> float | None:
    """When pieces ``i`` and ``j`` first meet while they play their moves (None: never). ``steps``: straight bits per
    unit of the time line where two moves do not run alike."""
    pts = sorted({span[0], span[1]} | {t for t in _ends(mi) | _ends(mj) if span[0] < t < span[1]})
    for p, q in zip(pts, pts[1:]):
        n = 1 if _one_way((mi, mj), p, q) else max(2, int(np.ceil((q - p) * steps)))
        for k in range(n):
            a, b = p + (q - p) * k / n, p + (q - p) * (k + 1) / n
            r0 = place(mi, a, ease) - place(mj, a, ease)
            r1 = place(mi, b, ease) - place(mj, b, ease)
            d = sweep(model, i, j, r0, r1 - r0)
            if d is None:
                continue
            lo, hi = a, b                              # the moment they are that far along
            for _ in range(30):
                m = (lo + hi) / 2.0
                if float(np.linalg.norm(place(mi, m, ease) - place(mj, m, ease) - r0)) < d:
                    lo = m
                else:
                    hi = m
            return hi
    return None


def inside(mesh_i, mesh_j, r=None) -> bool:
    """Is piece ``i``, standing ``r`` from its CAD place as piece ``j`` sees it, well inside piece ``j``: points of it deep in the other (not a round face in a
    bore of other facets)? Tested from both sides by the caller."""
    pts = mesh_i.samples()
    if not len(pts) or not len(mesh_j.A):
        return False
    if r is not None:
        pts = pts + r
    pts = pts[np.all(pts > mesh_j.lo, axis=1) & np.all(pts < mesh_j.hi, axis=1)]
    deep = max(DEEP * min(mesh_i.diag, mesh_j.diag), 5e-4)
    for u in np.array(((0.31, 0.57, 0.76), (0.80, -0.55, 0.24), (-0.51, -0.61, 0.61))):
        if not len(pts):
            return False
        pr = mesh_j.proj(u)
        at = pts @ pr.u
        n = np.zeros(len(pts), int)
        room = np.full(len(pts), np.inf)
        for side in (1.0, -1.0):
            P, d = pr.faces(pts @ pr.E, side)
            d = d - at[P]
            np.add.at(n, P[d > 0.0], int(side))        # (faces ahead that look along the way: it comes out there)
            np.minimum.at(room, P, np.abs(d))
        pts = pts[(n > 0) & (room > deep)]
    return bool(len(pts))


def touches(model, moves: list, ease=None, span=(0.0, 1.0), steps: float = STEPS, bodies=(), limit: int = 200) -> list:
    """Every pair of pieces that meets while ``moves`` (one per piece, [] = it stands) are played over ``span`` of the
    time line, earliest first. ``bodies``: lists of a number per piece; two with the same number in one of them are
    never tested (they move as one, or it is known)."""
    n = len(moves)
    lo, hi = model.lo.copy(), model.hi.copy()
    going = np.zeros(n, bool)
    bodies = [np.arange(n)] + [np.asarray(b) for b in bodies]
    for i, m in enumerate(moves):
        if not _ends(m):
            continue
        going[i] = True
        at = np.array([place(m, t, ease) for t in sorted(set(span) | {t for t in _ends(m) if span[0] < t < span[1]})])
        lo[i], hi[i] = model.lo[i] + at.min(axis=0), model.hi[i] + at.max(axis=0)
    out = []
    for i in np.flatnonzero(going).tolist():
        near = np.all(lo[i] <= hi, axis=1) & np.all(hi[i] >= lo, axis=1)
        for b in bodies:
            near &= b != b[i]
        near[:i] &= ~going[:i]                         # (two that both go: once)
        for j in np.flatnonzero(near).tolist():
            if stuck(model, i, j, place(moves[i], span[0], ease) - place(moves[j], span[0], ease)):
                t = span[0]                            # (a step that starts at 30 %: it stands in the other already)
            else:
                t = meet(model, i, j, moves[i], moves[j], ease, span, steps)
            if t is not None:
                out.append(Touch(i, j, t))
                if len(out) >= limit:
                    return sorted(out, key=lambda x: (x.t, x.i, x.j))
    return sorted(out, key=lambda x: (x.t, x.i, x.j))


class Placed(F.Model):
    """Pieces known by their boxes (``lo``, ``hi``: (n, 3)); ``piece(i)`` reads one as an ``F.Piece`` when a ray needs it
    – a whole machine stands round the few pieces that move."""

    def __init__(self, lo, hi, piece):
        self.lo, self.hi = np.asarray(lo, float).reshape(-1, 3), np.asarray(hi, float).reshape(-1, 3)
        self.pieces = _Read(lambda i: piece(i))
        self.meshes = _Read(lambda i: F.Mesh(self.pieces[i].points, self.pieces[i].tris))
        self.tests = 0


class _Read(dict):
    def __init__(self, make):
        super().__init__()
        self.make = make

    def __missing__(self, i):
        got = self[i] = self.make(i)
        return got


# ---------------------------------------------------------------------------
# the take-apart put right
# ---------------------------------------------------------------------------

class _Plan:
    """The pieces already given a round, a way and a distance."""

    def __init__(self, model):
        n = len(model.pieces)
        self.model = model
        self.D = np.zeros((n, 3))
        self.R = np.full(n, -1)
        self.reach: dict = {}                          # a piece with only a short way: how far it may go
        self.memo: dict = {}

    def parked(self, i, Di, j, Dj) -> float | None:
        """Piece ``i`` goes ``Di`` while ``j`` stands parked at ``Dj``: how far it gets, or None."""
        k = (i, j, tuple(np.round(Di, 7)), tuple(np.round(Dj, 7)))
        if k not in self.memo:
            self.memo[k] = sweep(self.model, i, j, -Dj, Di)
        return self.memo[k]

    def together(self, i, Di, j, Dj) -> bool:
        k = ("t", i, j, tuple(np.round(Di, 7)), tuple(np.round(Dj, 7)))
        if k not in self.memo:
            self.memo[k] = sweep(self.model, i, j, np.zeros(3), Di - Dj) is None
        return self.memo[k]

    def near(self, i, Di, before: int) -> list:
        """The pieces parked before round ``before`` whose box the way of ``i`` meets."""
        m = self.model
        lo = m.lo[i] + np.minimum(Di, 0.0)
        hi = m.hi[i] + np.maximum(Di, 0.0)
        sel = (self.R >= 0) & (self.R < before)
        sel &= np.all(lo <= m.hi + self.D, axis=1) & np.all(hi >= m.lo + self.D, axis=1)
        sel[i] = False
        return np.flatnonzero(sel).tolist()

    def first_hit(self, i, Di, before: int):
        """(how far ``i`` gets, the piece that stops it) among the pieces parked before round ``before``, or None."""
        got = None
        for j in self.near(i, Di, before):
            d = self.parked(i, Di, j, self.D[j])
            if d is not None and (got is None or d < got[0]):
                got = (d, j)
        return got

    def fits(self, i, Di) -> bool:
        """Can piece ``i`` (it has a round) go ``Di`` instead, everything else as planned?"""
        r = int(self.R[i])
        if self.first_hit(i, Di, r) is not None:
            return False
        m = self.model
        for j in np.flatnonzero(self.R >= r).tolist():
            if j == i:
                continue
            if self.R[j] == r:
                if not self.together(i, Di, j, self.D[j]):
                    return False
            elif _box_meets(m, j, i, -Di, self.D[j]) and self.parked(j, self.D[j], i, Di) is not None:
                return False
        return True

    def push(self, j, i, Di, gap: float) -> bool:
        """Park piece ``j`` further out along its own way, clear of what piece ``i`` sweeps going ``Di``."""
        m = self.model
        n = float(np.linalg.norm(self.D[j]))
        if n < STILL:
            return False
        u = self.D[j] / n
        lo = m.lo[i] + np.minimum(Di, 0.0) - gap
        hi = m.hi[i] + np.maximum(Di, 0.0) + gap
        more = []
        for k in range(3):                             # clear of the swept box along one axis
            if u[k] > 0.05:
                more.append((hi[k] - (m.lo[j][k] + self.D[j][k])) / u[k])
            elif u[k] < -0.05:
                more.append((lo[k] - (m.hi[j][k] + self.D[j][k])) / u[k])
        whole = float(np.linalg.norm(m.whole_hi - m.whole_lo))
        for t in sorted(x for x in more if x > 0.0):
            if t > whole or n + t > self.reach.get(j, F.FAR):
                break
            D = self.D[j] + u * t
            if self.fits(j, D):
                self.D[j] = D
                return True
        return False


def arrange(model, rounds: list, chosen: dict, dist, left_after, blocked: dict, shorts, need_of) -> tuple:
    """(rounds, chosen ways, distances, {piece no way was found for: the one it meets}) of a take-apart that also holds while it is
    played. ``rounds``, ``chosen`` = {piece: way number}, ``dist``: as ``freeways`` worked them out against the pieces
    in their place; ``left_after`` = the pieces that never leave; ``need_of(i, u, among)`` = (the least distance that
    clears what is round piece ``i`` among the pieces ``among``, the gap)."""
    P = _Plan(model)
    chosen = dict(chosen)
    out: list = []
    failed: dict = {}
    left = set(left_after) | {i for r in rounds for i in r}
    for i in shorts:
        P.reach[i] = model.reach(i, model.ways(i)[chosen[i]].u)
    for r in rounds:
        base = len(out)
        order = sorted(r, key=lambda i: (-float(dist[i]), i))
        done: list = []
        for i in order:
            u = model.ways(i)[chosen[i]].u
            D = u * float(dist[i])
            gap = need_of(i, u, left)[1]

            def clear(D, base, i=i, gap=gap, d0=float(dist[i])):
                """(what it may go, clear of the pieces parked before round ``base``; the piece in its way or None)"""
                hit = P.first_hit(i, D, base)
                tries = 0
                while hit is not None and tries < PUSHES and P.push(hit[1], i, D, max(0.2 * gap, 1e-3)):
                    hit = P.first_hit(i, D, base)
                    tries += 1
                if hit is None:
                    return D, None
                D, k, ok = _other(P, i, chosen[i], d0, hit, left, base, blocked, need_of, i in P.reach)
                chosen[i] = k
                return D, None if ok else hit[1]
            D, bad = clear(D, base)
            # with the pieces of its round when that is clear, else in a round before or after them
            s = _settle(P, i, D, done, base)
            if s is None:                              # they stand parked in its way whatever the order
                s = max(int(P.R[j]) for j in done) - base + 1
                D, bad = clear(u * float(dist[i]) if bad is None else D, base + s)
            if bad is not None:
                failed[i] = bad
            P.D[i], P.R[i] = D, base + s
            while len(out) <= base + s:
                out.append([])
            out[base + s].append(i)
            done.append(i)
        left -= set(r)
    dist = np.linalg.norm(P.D, axis=1)
    return [sorted(x) for x in out if x], chosen, dist, failed


def settled(model, rounds, chosen, dist, left, blocked, shorts, need_of) -> tuple:
    """``arrange``, and a piece no way was found for stays in its place, with what cannot leave past it then: rather one
    piece less out than one through another. (rounds, ways, distances, pieces that go through one all the same,
    {piece that stays: the one in its way})."""
    held: dict = {}
    for _ in range(len(model.pieces) + 1):
        R, ways, D, failed = arrange(model, rounds, chosen, dist, set(left) | set(held), blocked, shorts, need_of)
        if not failed:
            return R, ways, D, [], held
        held.update(failed)
        chosen = {i: k for i, k in chosen.items() if i not in failed}
        rounds, dist = [[i for i in r if i not in failed] for r in rounds], np.array(dist, float)
        for r in rounds:                               # what left past it before
            for i in list(r):
                ways_i = model.ways(i)
                limit = model.reach(i, ways_i[chosen[i]].u) if i in shorts else F.FAR
                j = next((j for j in model.candidates(i, ways_i[chosen[i]].u, sorted(held))
                          if j != i and model.bars(i, ways_i[chosen[i]], j, limit)), None)
                if j is None:
                    continue
                held[i] = j
                r.remove(i)
                del chosen[i]
        for i in held:
            dist[i] = 0.0
        shorts = {i for i in shorts if i not in held}
        rounds = [r for r in rounds if r]
    return R, ways, D, list(failed), held


def _box_pair(P, i, D, j) -> bool:
    """May pieces ``i`` (going ``D``) and ``j`` meet at all, in whatever order they go?"""
    m = P.model
    lo, hi = m.lo[i] + np.minimum(D, 0.0), m.hi[i] + np.maximum(D, 0.0)
    lj, hj = m.lo[j] + np.minimum(P.D[j], 0.0), m.hi[j] + np.maximum(P.D[j], 0.0)
    return bool(np.all(lo <= hj) and np.all(hi >= lj))


def _settle(P, i, D, done, base) -> int | None:
    """The first part of the round in which piece ``i`` meets none of ``done``, or one more after them; None: it meets
    one in every part."""
    near = [j for j in done if _box_pair(P, i, D, j)]
    for s in range(max((int(P.R[j]) - base for j in done), default=-1) + 2):
        for j in near:
            sj = int(P.R[j]) - base
            if (sj == s and not P.together(i, D, j, P.D[j])) or \
                    (sj < s and P.parked(i, D, j, P.D[j]) is not None) or \
                    (sj > s and P.parked(j, P.D[j], i, D) is not None):
                break
        else:
            return s
    return None


def _other(P, i, k0, d0, hit, left, base, blocked, need_of, short) -> tuple:
    """A parked piece stops piece ``i`` and cannot make room: (vector, way number, True), or its own way as far as it
    gets, or that way as it was with False."""
    m = P.model
    ways = m.ways(i)
    u0 = ways[k0].u
    need, gap = need_of(i, u0, left)
    room = max(0.1 * gap, 1e-3)

    def before(u, h) -> float:
        """How far along ``u`` it gets when ``h`` stops it – tested again: the rays of a shorter way may find another."""
        for _ in range(TRIES):
            stop = h[0] - room
            if stop <= STILL:
                return 0.0
            h = P.first_hit(i, u * stop, base)
            if h is None:
                return stop
        return 0.0
    stop = before(u0, hit)
    if stop >= need and stop > STILL:                  # clear of its place, before the parked one
        return u0 * stop, k0, True
    if not short:
        for k, w in enumerate(ways):
            if k == k0 or blocked.get((i, k), set()) & left:
                continue
            need, gap = need_of(i, w.u, left)
            far = need + gap
            h = P.first_hit(i, w.u * far, base)
            if h is not None:
                far = before(w.u, h)
                if far < max(need, STILL):
                    continue
            if any(m.bars(i, w, j) for j in m.candidates(i, w.u, sorted(left))):
                continue
            return w.u * far, k, True
    if stop >= KEEP * d0:
        return u0 * stop, k0, True
    return u0 * d0, k0, False
