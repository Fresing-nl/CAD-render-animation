"""Realistic take-apart (task 0480i, the owner's pick I of study 0480; 0305's point E): each piece's own free way out,
the order the pieces can leave in, and each piece's window on the slider. No Blender here.

``blender/freeways.py`` hands over the pieces of one sub-assembly (or the whole model) as plain triangle meshes in the
target's own frame, at their CAD places; the answer goes back as a direction and a distance per piece, plus its window.

**A way is free** when the piece can slide along it, any distance, without running into a piece that is still in its
place. Tested with straight rays both ways (``blocks``): from points on the piece's surface (drawn ``shrink`` inside
it along its own face, so a piece only touching another – a cover on its housing, a bearing in its bore drawn with
other facets – is not stopped) along the way, against the other piece's triangles; and from the other piece's points
back against the piece (a small peg in the middle of a big plate's way). A ray counts when it hits more than ``MIN_HIT``
ahead, on a face that looks against it (two pieces drawn a little into each other – the stress model's gratings –
are left through faces that look along the way: they never block). The rays run on a grid of the triangles seen along
the way (``_Proj``): a few triangles per ray, any direction.
Only pieces whose box meets the box the piece sweeps are looked at (``Model.candidates``).

**The ways a piece tries** (``Model.ways``), the first free one wins: a fastener's own axis head first (the end whose
points lie furthest out: the head; a nut: either end, the outer one first); a round part's own axis, the end pointing
away from the middle of the whole first; away from its two biggest flat faces (a cover on a slanted face leaves square
to it); the target's ±X, ±Y, ±Z, the outward ones first (up before sideways when equal).

**Fasteners** leave head first, and only their head is tested against what lies ahead (``head`` band): a bolt's thread
is often drawn into its tapped hole at the tap-drill size, which the rays would read as stuck. A fastener running along
its axis never stops for another fastener on the same axis (a nut on its bolt, a washer under it).

**The order** (``solve``): the piece the assembly starts with stays (the base, ``stand``: what the machine stands on, or
the user's pick; the biggest without one – as the prototype found: without a base the housing slid off its own
bearings) and so does every piece the user kept in place. Then the pieces leave in rounds: in each round every
piece with a free way among the pieces still in place leaves – fasteners first, in a round of their own while any
fastener can go (they come off before what they hold), pieces that stand on the ground only when nothing else can go
(task 1000a). When a round frees nothing, the pieces left try their ways once
more over a **short way** only (``NEAR`` x their own length along it plus their size: a nut on a long straight pipe
line, whose way along the line meets the next flange metres further on) and go that far at most. A piece that never
gets a free way while others are left **stays** ("no way out – stays"), with the pieces that block its first way named.

**How far** (``_distances``): far enough to clear every piece still in place that it sits in or beside across its way
(its back end past their front end; a piece wholly ahead is passed, the way being free), plus a gap (``spread`` x a
third of the median piece, as Explode's), then stacked: a piece that leaves earlier goes further than one leaving
later along nearly the same way across it (``core/sequence._travels``), so no piece flies through the place where an
earlier one waits.

**As it is played** (task 1000a): the ways above are free among the pieces still in their place. ``freeways_played.arrange``
then looks at the pieces that move at the same time and at those already parked, and puts rounds, ways and distances
right so that nothing meets on the way.

**The windows** (owner's pick I, "like a lead-motion row"): round k of R moves in ``(k / R, (k + 1) / R)`` of the
slider; ``window_at`` turns the slider into each piece's own share.

The heavy part – the ray tests – is shared out over helper processes for a big sub-assembly (``core/freeways_pool.py``
on ``clash_pool``'s helpers): ``run_job`` works one shard of pieces; the master keeps the facts and decides the
rounds.
The answers are the same with any number of helpers.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

MIN_HIT = 1e-4              # m: a ray that hits closer than this only touches
SHRINK_MIN = 1e-4           # m: sample points drawn at least this far inside the piece, along their face
SHRINK_MAX = 6e-4           # m: … and at most this far (faceted round faces of another facet count: ~0.3 % of size)
SHRINK_SHARE = 0.003        # … of the piece's box diagonal
SAMPLES = 256               # sample points per piece (spread over its surface, one per cell of a grid)
SAME = math.cos(math.radians(5.0))      # two ways closer than this are one
SPLIT = 12                  # a long triangle gives a point every 1/SPLIT of the piece's size (up to SPLIT a side)
HEAD_BAND = 0.3             # a fastener's head: this share of its length at the head end
FACE_SHARE = 0.08           # a flat face counts for "away from its face" with this share of the piece's area
FAR = 1e6                   # m: "any distance"
NEAR = 2.0                  # a short way: this times the piece's length along it, plus its box diagonal
EPS_BARY = 1e-9
FLAT = 0.02                 # so much of a piece's foot lies flat on the ground: it stands (a wheel's rim does not)
STUCK = 0.25                # more than this share of the pieces cannot leave: a cabinet round the start is tried as start
WIDE = 0.10                 # a piece this share of the whole's foot can carry it (its feet are smaller)
GRID = 12                   # where two pieces only meet in a small window as seen along the way: a net of this many lines
FINE = 24                   # … and of this many while the take-apart is played
FEW = 24                    # … when fewer of their own points than this lie in it
KEEP_TRIS = 1_000_000       # up to here the triangles stay for another spread (~50 bytes each), else they are read again
WORLD = {"+X": (1.0, 0.0, 0.0), "-X": (-1.0, 0.0, 0.0), "+Y": (0.0, 1.0, 0.0), "-Y": (0.0, -1.0, 0.0),
         "+Z": (0.0, 0.0, 1.0), "-Z": (0.0, 0.0, -1.0)}


@dataclass
class Piece:
    """One piece that may leave: a part, a sub-assembly that leaves as one, or a group ("Leaves together with").

    ``points`` (n, 3) and ``tris`` (m, 3) in the target's frame (m), at its CAD place; ``axis`` = its main round axis
    (point, unit direction) in that frame or None; ``fastener`` = a standard part by its name; ``keep`` = kept in place
    by the user (it never leaves, it still blocks); ``start`` = the take-apart ends with it, the assembly starts with it;
    ``ground`` = it stands on the ground; ``round`` = it goes all round the start the app picked, a cabinet with the machine
    in it: tried as the start when much of the machine cannot leave otherwise (all three: ``stand``)."""
    uid: str
    points: np.ndarray
    tris: np.ndarray
    axis: tuple | None = None
    fastener: bool = False
    keep: bool = False
    name: str = ""
    start: bool = False
    ground: bool = False
    round: bool = False


@dataclass
class Way:
    """A way a piece tries: ``u`` (unit, target frame), its words, and how it is tested (``head``: only the fastener's
    head band moves against what lies ahead; ``coaxial``: fasteners on the same axis do not stop it)."""
    u: np.ndarray
    text: str
    head: bool = False
    coaxial: bool = False


@dataclass
class Answer:
    """One piece's answer: its way (None = it stays), how far, which round of how many, its window (start, end as 0 …
    1), why it stays (``blocked_by`` = the uids of the pieces in its first way) or that it is the base / kept."""
    uid: str
    u: np.ndarray | None = None
    text: str = ""
    distance: float = 0.0
    round: int = -1
    window: tuple = (0.0, 1.0)
    status: str = "out"                 # out | stays | base | keep
    blocked_by: list = field(default_factory=list)
    short: bool = False                 # only a short way is free (it goes that far at most)

    @property
    def offset(self) -> np.ndarray:
        return np.zeros(3) if self.u is None else self.u * self.distance


@dataclass
class Result:
    answers: list
    rounds: int
    stats: dict = field(default_factory=dict)

    def by_uid(self) -> dict:
        return {a.uid: a for a in self.answers}

    def counts(self) -> dict:
        c = {"out": 0, "stays": 0, "base": 0, "keep": 0}
        for a in self.answers:
            c[a.status] = c.get(a.status, 0) + 1
        return c


def _unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-15 else np.array([0.0, 0.0, 1.0])


def _frame(u) -> tuple:
    """Two unit directions square to ``u`` and to each other."""
    u = _unit(u)
    e1 = _unit(np.cross(u, (1.0, 0.0, 0.0)) if abs(u[0]) < 0.9 else np.cross(u, (0.0, 1.0, 0.0)))
    return e1, np.cross(u, e1)


def _key(u) -> tuple:
    """The plane square to ``u`` (both signs of ``u`` share it)."""
    u = _unit(u)
    k = int(np.argmax(np.abs(u)))
    if u[k] < 0:
        u = -u
    return tuple(np.round(u, 6))


def window_at(window, shown: float) -> float:
    """The piece's own share (0 … 1) at the slider's ``shown`` (0 … 1); no window = the slider itself."""
    from .xviews import share_at
    return share_at(window, shown)


def round_windows(rounds: int) -> list:
    """Round k of ``rounds`` moves in (k / R, (k + 1) / R) of the slider."""
    r = max(1, int(rounds))
    return [(k / r, (k + 1) / r) for k in range(r)]


# ---------------------------------------------------------------------------
# a piece's triangles, seen along a way
# ---------------------------------------------------------------------------

class _Proj:
    """The triangles of a mesh seen along one way (the plane square to it, both directions): 2D corners, depths and a
    grid of cells -> triangles, so a ray looks at a few triangles only. Triangles seen edge on are left out (a ray
    along them never hits them)."""

    CELL_MAX = 64             # a triangle over more cells than this is checked for every ray ("big")

    def __init__(self, A, B, C, n, u):
        u = _unit(u)
        e1, e2 = _frame(u)
        E = np.stack([e1, e2], axis=1)
        ok = np.abs(n.astype(float) @ u) > 1e-4
        A, B, C = A[ok].astype(float), B[ok].astype(float), C[ok].astype(float)
        self.u = u
        self.E = E
        a2, b2, c2 = A @ E, B @ E, C @ E
        v0, v1 = b2 - a2, c2 - a2
        den = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
        good = np.abs(den) > 1e-18
        a2, b2, c2, v0, v1, den = a2[good], b2[good], c2[good], v0[good], v1[good], den[good]
        self.nu = (n[ok][good].astype(float) @ u) if len(n) else np.zeros(0)    # which way each face looks along u
        k = len(den)
        self.k = k
        self.box = (np.zeros(2), np.zeros(2))
        if k == 0:
            return
        lo2 = np.minimum(np.minimum(a2, b2), c2)
        hi2 = np.maximum(np.maximum(a2, b2), c2)
        self.lo = lo2.min(axis=0)
        self.box = (self.lo, hi2.max(axis=0))
        # each triangle's three straight functions of (x, y) from ``lo``: its two shares and its depth (one table, so a
        # ray reads one row: a third faster than six arrays, task 1000a)
        a2 = a2 - self.lo
        ad = A[good] @ u
        bd, cd = B[good] @ u - ad, C[good] @ u - ad
        S = np.stack((v1[:, 1], -v1[:, 0], a2[:, 1] * v1[:, 0] - a2[:, 0] * v1[:, 1]), axis=1) / den[:, None]
        T = np.stack((-v0[:, 1], v0[:, 0], a2[:, 0] * v0[:, 1] - a2[:, 1] * v0[:, 0]), axis=1) / den[:, None]
        D = S * bd[:, None] + T * cd[:, None]
        D[:, 2] += ad
        self.shares, self.depth = np.concatenate((S, T), axis=1), D
        ext = hi2.max(axis=0) - self.lo
        size = (hi2 - lo2).max(axis=1)
        self.h = max(float(np.median(size)) * 1.5, float(ext.max()) / 256.0, 1e-9)
        self.lo2, self.hi2 = lo2, hi2
        self.ny = int(np.floor(ext[1] / self.h)) + 1
        self.nx = int(np.floor(ext[0] / self.h)) + 1
        self._cells: dict = {}

    def cells(self, side: float) -> tuple:
        """(the big triangles, their boxes, the cells' keys sorted, the triangle of each) of the faces that look along the
        way (``side`` 1) or against it (-1) – made when asked: a ray only ever asks for one side."""
        got = self._cells.get(side)
        if got is not None:
            return got
        mine = np.flatnonzero(self.nu * side > 0.0)
        i0 = np.floor((self.lo2[mine] - self.lo) / self.h).astype(np.int64)
        i1 = np.floor((self.hi2[mine] - self.lo) / self.h).astype(np.int64)
        span = i1 - i0 + 1
        cells = span[:, 0] * span[:, 1]
        big = cells > self.CELL_MAX
        small = np.flatnonzero(~big)
        reps = cells[small]
        tri = np.repeat(small, reps)
        off = np.repeat(np.cumsum(reps) - reps, reps)
        loc = np.arange(len(tri)) - off
        sy = span[tri, 1]
        keys = (i0[tri, 0] + loc // sy) * self.ny + i0[tri, 1] + loc % sy
        order = np.argsort(keys, kind="stable")
        big = mine[big]
        got = self._cells[side] = (big, self.lo2[big], self.hi2[big], keys[order], mine[tri[order]])
        return got

    def _look(self, p2, side: float):
        """Every triangle that looks along the way (``side`` 1) or against it (-1) which a line along the way through a
        point of ``p2`` (m, 2) meets: (point, triangle, depth)."""
        none = np.zeros(0, np.int64), np.zeros(0, np.int64), np.zeros(0)
        if self.k == 0 or not len(p2):
            return none
        cand_p, cand_t = [], []
        within = np.flatnonzero((p2[:, 0] >= self.box[0][0]) & (p2[:, 0] <= self.box[1][0])
                                & (p2[:, 1] >= self.box[0][1]) & (p2[:, 1] <= self.box[1][1]))
        if not len(within):
            return none                                # (beside it: most of the points of two neighbours)
        big, big_lo, big_hi, keys, tris = self.cells(side)
        q = p2[within]
        if len(big):
            x, y = q[:, 0, None], q[:, 1, None]
            near = (x >= big_lo[:, 0]) & (x <= big_hi[:, 0]) & (y >= big_lo[:, 1]) & (y <= big_hi[:, 1])
            a, b = np.nonzero(near)
            cand_p.append(within[a])
            cand_t.append(big[b])
        if len(keys):
            c = np.floor((q - self.lo) / self.h).astype(np.int64)
            key = np.minimum(c[:, 0], self.nx - 1) * self.ny + np.minimum(c[:, 1], self.ny - 1)
            s = np.searchsorted(keys, key, side="left")
            cnt = np.searchsorted(keys, key, side="right") - s
            n = int(cnt.sum())
            if n:
                off = np.repeat(np.cumsum(cnt) - cnt - s, cnt)
                cand_p.append(np.repeat(within, cnt))
                cand_t.append(tris[np.arange(n) - off])
        if not cand_p:
            return none
        P = np.concatenate(cand_p)
        T = np.concatenate(cand_t)
        x, y = (p2[P] - self.lo).T
        g = self.shares[T].T
        s_ = g[0] * x + g[1] * y + g[2]
        t_ = g[3] * x + g[4] * y + g[5]
        ins = np.flatnonzero((s_ >= -EPS_BARY) & (t_ >= -EPS_BARY) & (s_ + t_ <= 1.0 + EPS_BARY))
        P, T = P[ins], T[ins]
        d = self.depth[T].T
        return P, T, d[0] * x[ins] + d[1] * y[ins] + d[2]

    def first(self, pts, limit: float = FAR, back: bool = False) -> float | None:
        """How far a ray from any of ``pts`` (m, 3) along the way (``back``: against it) gets before it hits a triangle
        – further ahead than ``MIN_HIT`` and not beyond ``limit`` –, or None."""
        if self.k == 0 or not len(pts):
            return None
        # only a face the ray goes INTO (it looks against the ray): a point that starts inside another piece – two
        # parts drawn a little into each other, the stress model's gratings – leaves it through faces that look along
        # the ray, and those do not stop it
        P, _T, depth = self._look(pts @ self.E, 1.0 if back else -1.0)
        if not len(P):
            return None
        depth = depth - (pts @ self.u)[P]
        if back:
            depth = -depth
        hit = depth[(depth > MIN_HIT) & (depth <= limit)]
        return float(hit.min()) if len(hit) else None

    def faces(self, p2, side: float):
        """(point, depth) of the faces that look along the way (``side`` 1) or against it (-1) on the line through each
        point of ``p2``."""
        P, _T, depth = self._look(p2, side)
        return P, depth


def _shrink(size: float) -> float:
    """How far inside a piece of ``size`` (its box's diagonal) its points are drawn."""
    return min(SHRINK_MAX, max(SHRINK_MIN, SHRINK_SHARE * size))


def _first_per_cell(pts, lo, cell) -> np.ndarray:
    """The index of the first point in each cell of a grid of ``cell`` (one 64-bit key per cell: ``np.unique`` of rows
    is ~10 x slower)."""
    key = np.floor((pts - lo) / cell).astype(np.int64)
    key -= key.min(axis=0)
    span = key.max(axis=0) + 1
    flat = (key[:, 0] * span[1] + key[:, 1]) * span[2] + key[:, 2]
    _u, first = np.unique(flat, return_index=True)
    return first


class Mesh:
    """A piece's triangles (target frame), its box, its sample points and its looks along ways (made when asked)."""

    def __init__(self, points, tris):
        # kept as 32-bit numbers (task 0480i: the 3,000-part Heavy machine's 3.8 M triangles cost 0.8 GB in 64 bits);
        # every sum below is done in 64 bits
        P = np.asarray(points, np.float32).reshape(-1, 3)
        T = np.asarray(tris, np.int64).reshape(-1, 3)
        self.points = P
        if len(T):
            A, B, C = (P[T[:, k]].astype(float) for k in range(3))
            n = np.cross(B - A, C - A)
            a2 = np.linalg.norm(n, axis=1)
            ok = a2 > 1e-14
            A, B, C, n, a2 = A[ok], B[ok], C[ok], n[ok], a2[ok]
            n = n / a2[:, None]
            # faces turned outwards (a closed solid's volume is positive; a mesh read inside out is turned round)
            if float(np.sum(np.einsum("ij,ij->i", A, np.cross(B, C)))) < 0.0:
                B, C, n = C, B, -n
        else:
            A = B = C = n = np.zeros((0, 3))
            a2 = np.zeros(0)
        f32 = np.float32
        self.A, self.B, self.C, self.n = A.astype(f32), B.astype(f32), C.astype(f32), n.astype(f32)
        self.area = (a2 / 2.0).astype(f32)
        if len(P):
            self.lo, self.hi = P.min(axis=0).astype(float), P.max(axis=0).astype(float)
        else:
            self.lo = self.hi = np.zeros(3)
        self.diag = float(np.linalg.norm(self.hi - self.lo))
        self.centre = (self.lo + self.hi) / 2.0
        self._proj: dict = {}
        self._samples = None
        self._parts: dict = {}

    def proj(self, u) -> _Proj:
        k = _key(u)
        p = self._proj.get(k)
        if p is None:
            p = self._proj[k] = _Proj(self.A, self.B, self.C, self.n, np.array(k))
        return p

    def samples(self) -> np.ndarray:
        """Up to ``SAMPLES`` points on the surface (triangle middles, more on long triangles), one per cell of a grid
        over the piece, each drawn ``shrink`` inside along its face."""
        if self._samples is not None:
            return self._samples
        if not len(self.A):
            self._samples = np.zeros((0, 3))
            return self._samples
        L = max(self.diag, 1e-9)
        A, B, C, n = (x.astype(float) for x in (self.A, self.B, self.C, self.n))
        edge = np.maximum(np.maximum(np.linalg.norm(B - A, axis=1), np.linalg.norm(C - B, axis=1)),
                          np.linalg.norm(A - C, axis=1))
        k = np.clip(np.ceil(edge / (L / SPLIT)).astype(int), 1, SPLIT)
        pts, nrm = [(A + B + C) / 3.0], [n]
        for m in range(2, SPLIT + 1):
            sel = np.flatnonzero(k == m)
            if not len(sel):
                continue
            st = [((i + 1.0 / 3.0) / m, (j + 1.0 / 3.0) / m) for i in range(m) for j in range(m - i)]
            st = np.array([x for x in st if x[0] + x[1] <= 1.0])
            a = A[sel]
            pts.append((a[None] + st[:, :1, None] * (B[sel] - a)[None] + st[:, 1:, None] * (C[sel] - a)[None]).reshape(-1, 3))
            nrm.append(np.tile(n[sel], (len(st), 1)))
        pts, nrm = np.concatenate(pts), np.concatenate(nrm)
        shrink = _shrink(L)
        pts = pts - nrm * shrink
        cell = L / 20.0
        for _ in range(10):                              # one point per cell; coarser until few enough
            first = _first_per_cell(pts, self.lo, cell)
            if len(first) <= SAMPLES:
                break
            cell *= 1.4
        while 2 * len(first) < min(SAMPLES, len(pts)):   # a long thin piece (a rail: 20 points, all on its top) gets as
            cell /= 1.4                                  # many as a block, on every side (task 1000a)
            more = _first_per_cell(pts, self.lo, cell)
            if len(more) > SAMPLES:
                break
            first = more
            if cell < 1e-6:
                break
        self._samples = pts[np.sort(first)]
        return self._samples

    def band(self, axis, head_u) -> "Mesh":
        """A fastener's head: the triangles from where it grows wider than its far end (1.15 x that end's radius) to
        its head end along ``head_u`` (else the last ``HEAD_BAND`` of its length)."""
        u = _unit(head_u)
        k = ("band",) + tuple(np.round(u, 6))
        m = self._parts.get(k)
        if m is not None:
            return m
        p0 = np.asarray(axis[0], float)
        mid = (self.A.astype(float) + self.B + self.C) / 3.0
        t = (mid - p0) @ u
        lo, hi = (float(t.min()), float(t.max())) if len(t) else (0.0, 0.0)
        start = hi - HEAD_BAND * (hi - lo)
        P = self.points.astype(float)
        if len(P):
            tp = (P - p0) @ u
            rad = np.linalg.norm((P - p0) - np.outer(tp, u), axis=1)
            a, b = float(tp.min()), float(tp.max())
            tip = tp < a + 0.15 * (b - a)
            if tip.any():
                wide = rad > 1.15 * float(rad[tip].max())
                if wide.any():
                    start = float(tp[wide].min()) - 1e-6
        sel = t >= start
        m = Mesh.__new__(Mesh)
        m.points = self.points
        m.A, m.B, m.C, m.n, m.area = self.A[sel], self.B[sel], self.C[sel], self.n[sel], self.area[sel]
        pts = np.concatenate([m.A, m.B, m.C]).astype(float) if sel.any() else np.zeros((0, 3))
        m.lo, m.hi = (pts.min(axis=0), pts.max(axis=0)) if len(pts) else (self.lo, self.hi)
        m.diag = self.diag
        m.centre = (m.lo + m.hi) / 2.0
        m._proj, m._samples, m._parts = {}, None, {}
        self._parts[k] = m
        return m

    def head_end(self, axis):
        """A fastener's head end along its axis: the unit direction towards the end whose points lie furthest from the
        axis, or None when both ends are alike (a nut, a pin)."""
        p0, d = np.asarray(axis[0], float), _unit(axis[1])
        P = self.points.astype(float)
        if len(P) < 4:
            return None
        t = (P - p0) @ d
        rad = np.linalg.norm((P - p0) - np.outer(t, d), axis=1)
        lo, hi = float(t.min()), float(t.max())
        b = 0.15 * (hi - lo)
        r_lo = float(rad[t < lo + b].max()) if np.any(t < lo + b) else 0.0
        r_hi = float(rad[t > hi - b].max()) if np.any(t > hi - b) else 0.0
        if abs(r_lo - r_hi) < 0.15 * max(r_lo, r_hi, 1e-12):
            return None
        return d if r_hi > r_lo else -d

    def radii(self, axis) -> tuple:
        """(the smallest, the largest distance of its points from its axis)."""
        k = ("radii",)
        if k not in self._parts:
            P, d = self.points.astype(float) - np.asarray(axis[0], float), _unit(axis[1])
            rad = np.linalg.norm(P - np.outer(P @ d, d), axis=1) if len(P) else np.zeros(1)
            self._parts[k] = (float(rad.min()), float(rad.max()))
        return self._parts[k]

    def big_faces(self) -> list:
        """The outward directions of its biggest flat faces (at least ``FACE_SHARE`` of its area), biggest first."""
        if not len(self.n):
            return []
        n, ar = self.n.astype(float), self.area.astype(float)
        total = float(ar.sum()) or 1.0
        q = np.round(n * 50.0).astype(np.int64) + 64             # directions within ~1° in one bin
        keys, inv = np.unique((q[:, 0] * 129 + q[:, 1]) * 129 + q[:, 2], return_inverse=True)
        inv = inv.reshape(-1)
        area = np.bincount(inv, weights=ar, minlength=len(keys))
        out = []
        for b in np.argsort(-area, kind="stable"):
            if area[b] < FACE_SHARE * total or len(out) >= 2:
                break
            sel = inv == b
            out.append(_unit((n[sel] * ar[sel, None]).sum(axis=0)))
        return out


def _ray_first(pts, mesh: Mesh, u, back: bool = False, limit: float = FAR) -> float | None:
    """How far a ray from any of ``pts`` along ``u`` (``back``: against it) gets before it hits ``mesh`` (one look
    shared by ±u), or None."""
    if not len(pts):
        return None
    pr = mesh.proj(u)
    flip = float(np.dot(_unit(u), pr.u)) < 0.0
    return pr.first(pts, limit=limit, back=back != flip)


# ---------------------------------------------------------------------------
# the pieces together
# ---------------------------------------------------------------------------

class Model:
    """The pieces of one take-apart: meshes, boxes, each piece's ways, and the pair test."""

    def __init__(self, pieces: list):
        self.pieces = pieces
        self.meshes = [Mesh(p.points, p.tris) for p in pieces]
        n = len(pieces)
        self.lo = np.array([m.lo for m in self.meshes]).reshape(n, 3)
        self.hi = np.array([m.hi for m in self.meshes]).reshape(n, 3)
        if n:
            self.whole_lo, self.whole_hi = self.lo.min(axis=0), self.hi.max(axis=0)
        else:
            self.whole_lo = self.whole_hi = np.zeros(3)
        self.far = float(np.linalg.norm(self.whole_hi - self.whole_lo)) * 2.0 + 1.0
        self.middle = (self.whole_lo + self.whole_hi) / 2.0
        self.corners = np.array([[[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
                                 for lo, hi in zip(self.lo, self.hi)]).reshape(n, 8, 3)
        self.armed = True                    # it has its triangles (``slim``)
        self._ways: dict = {}
        self.tests = 0

    def slim(self) -> None:
        """Drop every triangle once the answer is known: a row's words need only the boxes and the ways chosen (another
        spread: ``arm``)."""
        for m in self.meshes:
            m.A = m.B = m.C = m.n = m.area = m.points = np.zeros((0, 3), np.float32)
            m._proj, m._samples, m._parts = {}, None, {}
        self.armed = False

    def arm(self, pieces: list) -> bool:
        """The triangles again (``pieces`` as they were read then): another spread is put right with them. False when
        they are not the same pieces."""
        if [p.uid for p in pieces] != [p.uid for p in self.pieces]:
            return False
        self.meshes = [Mesh(p.points, p.tris) for p in pieces]
        self.armed = True
        return True

    def triangles(self) -> int:
        return int(sum(len(m.A) for m in self.meshes))

    def ways(self, i: int) -> list:
        """The ways piece ``i`` tries, in order (see the module's text)."""
        w = self._ways.get(i)
        if w is not None:
            return w
        p, m = self.pieces[i], self.meshes[i]
        out: list = []
        out_dir = m.centre - self.middle

        def add(u, text, head=False, coaxial=False):
            u = _unit(u)
            if any(float(u @ o.u) > SAME for o in out):
                return
            out.append(Way(u, text, head, coaxial))

        def outward(dirs):
            return sorted(dirs, key=lambda d: (-round(float(d[0] @ out_dir), 9), -d[0][2]))

        if p.axis is not None:
            d = _unit(p.axis[1])
            if p.fastener:
                h = m.head_end(p.axis)
                if h is not None:
                    add(h, "head first along its axis", head=True, coaxial=True)
                else:
                    for u, _t in outward([(d, 0), (-d, 0)]):
                        add(u, "along its axis", coaxial=True)
            else:
                for u, _t in outward([(d, 0), (-d, 0)]):
                    add(u, "along its round axis")
        for u, _t in outward([(-f, 0) for f in m.big_faces()]):
            add(u, "away from its face")
        for u, _t in outward([(np.array(v), 0) for v in WORLD.values()]):
            name = next(k for k, v in WORLD.items() if float(np.dot(v, u)) > 0.999)
            add(u, name)
        self._ways[i] = out
        return out

    def candidates(self, i: int, u, among, reach: float | None = None) -> list:
        """The pieces of ``among`` (indices, or a mask over every piece) whose box meets the box piece ``i`` sweeps
        along ``u`` (``reach``: that far only), nearest first."""
        among = np.asarray(among)
        if among.dtype == bool:
            among = np.flatnonzero(among)
        among = among[among != i]
        if not len(among):
            return []
        lo, hi = self.lo[i], self.hi[i]
        far = self.far if reach is None else float(reach)
        lo2 = np.minimum(lo, lo + u * far)
        hi2 = np.maximum(hi, hi + u * far)
        tol = 1e-6
        meet = np.all(lo2 <= self.hi[among] + tol, axis=1) & np.all(self.lo[among] <= hi2 + tol, axis=1)
        j = among[meet]
        if not len(j):
            return []
        near = (self.lo[j] + self.hi[j]) / 2.0 @ u
        return [int(x) for x in j[np.argsort(near, kind="stable")]]

    def reach(self, i: int, u) -> float:
        """How far a short way goes (``NEAR``)."""
        ext = float(np.abs(self.hi[i] - self.lo[i]) @ np.abs(np.asarray(u, float)))
        return NEAR * ext + float(np.linalg.norm(self.hi[i] - self.lo[i]))

    def blocks(self, i: int, way: Way, j: int, limit: float = FAR, fine: bool = False) -> bool:
        """Does piece ``j``, in its place, stop piece ``i`` sliding along ``way`` (``limit``: that far only)?"""
        return self.first(i, way.u, j, limit=limit, head=way.head, coaxial=way.coaxial, fine=fine) is not None

    def bars(self, i: int, way: Way, j: int, limit: float = FAR) -> bool:
        """``blocks``, looked at closely too."""
        return self.blocks(i, way, j, limit) or self.blocks(i, way, j, limit, fine=True)

    def head_of(self, i: int, u, r=None):
        """The head of fastener ``i`` when it goes along ``u`` head first out of its own hole (``r`` = how far out of its
        place it is, along that axis), else None."""
        p = self.pieces[i]
        if not p.fastener or p.axis is None:
            return None
        d = _unit(p.axis[1])
        if abs(float(d @ u)) < SAME or (r is not None and float(np.linalg.norm(r - (r @ d) * d)) > MIN_HIT):
            return None
        h = self.meshes[i].head_end(p.axis)
        if h is None or float(h @ u) <= 0.0 or (r is not None and float(r @ h) < -MIN_HIT):
            return None
        b = self.meshes[i].band(p.axis, h)
        return b if len(b.A) else None

    def _on_axis(self, i: int, j: int) -> bool:
        """Two fasteners on one axis (a nut on its bolt, a washer under it)?"""
        pi, pj = self.pieces[i], self.pieces[j]
        if not (pi.fastener and pj.fastener) or pj.axis is None or pi.axis is None:
            return False
        d = _unit(pi.axis[1])
        if abs(float(d @ _unit(pj.axis[1]))) <= SAME:
            return False
        r = np.asarray(pj.axis[0], float) - np.asarray(pi.axis[0], float)
        return float(np.linalg.norm(r - (r @ d) * d)) < max(1e-3, 0.25 * min(self.meshes[i].diag, self.meshes[j].diag))

    def _sits_in(self, i: int, j: int) -> bool:
        """Does fastener ``i`` run through the hole of ``j`` (a stud in its nut: the thread is drawn into it)?"""
        return self.meshes[i].radii(self.pieces[i].axis)[1] <= 1.15 * self.meshes[j].radii(self.pieces[j].axis)[0]

    def first(self, i: int, u, j: int, r=None, limit: float = FAR, head: bool = False, coaxial: bool = True,
              played: bool = False, fine: bool = False) -> float | None:
        """How far piece ``i`` gets along ``u`` before it runs into piece ``j`` in its place (within ``limit``), or
        None. ``r``: piece ``i`` stands that far from its own place (task 1000a: the pieces as they are ``played``,
        ``core/freeways_played.py``). ``fine``: found free already, once more with the finer net of rays (``_window``)."""
        self.tests += 1
        mi, mj = self.meshes[i], self.meshes[j]
        if head:
            mi = mi.band(self.pieces[i].axis, u)
            if not len(mi.A):
                mi = self.meshes[i]
        elif played:
            mi = self.head_of(i, u, r) or mi
            mj = self.head_of(j, -np.asarray(u, float), None if r is None else -r) or mj
        if coaxial and self._on_axis(i, j) and abs(float(_unit(self.pieces[i].axis[1]) @ u)) > SAME:
            # the thread of one is drawn into the other: of a bolt only the head counts (task 1000a: a washer under
            # the head waits until the bolt is out), a stud and its nut pass
            h = self.meshes[j].head_end(self.pieces[j].axis)
            if h is not None:
                mj = self.meshes[j].band(self.pieces[j].axis, h)
            elif mi is self.meshes[i] and (self._sits_in(i, j) or self._sits_in(j, i)):
                if mi.head_end(self.pieces[i].axis) is None:
                    return None
                mi = mi.band(self.pieces[i].axis, mi.head_end(self.pieces[i].axis))
        si, sj = mi.samples(), mj.samples()
        if r is not None:
            si, sj = si + r, sj - r
        a = b = c = None
        if not fine:
            a = _ray_first(si, mj, u, limit=limit)
            if a is not None and not played:
                return a
            b = _ray_first(sj, mi, u, back=True, limit=limit)
        if a is None and b is None:
            c = self._window(mi, mj, si, sj, np.zeros(3) if r is None else r, u, limit, played or fine)
        got = [x for x in (a, b, c) if x is not None]
        return min(got) if got else None

    def _window(self, mi, mj, si, sj, r, u, limit, fine: bool = False) -> float | None:
        """The rays from a net of points where the two pieces overlap as seen along ``u`` – a lip of 12 mm on a side
        plate of half a metre that slides over a rail has hardly a point of its own (task 1000a). ``fine``: whatever points
        they have (a boss of 90 mm on a beam of 2 m went through the frame's flange between them)."""
        pi, pj = mi.proj(u), mj.proj(u)
        if not pi.k or not pj.k:
            return None
        r2 = r @ pi.E
        lo2 = np.maximum(pi.box[0] + r2, pj.box[0])
        hi2 = np.minimum(pi.box[1] + r2, pj.box[1])
        room = max(_shrink(mi.diag), _shrink(mj.diag))
        if np.any(hi2 - lo2 <= 2.0 * room):
            return None
        a2 = si @ pi.E
        b2 = (sj + r) @ pi.E
        if not fine and all(int(np.all((x > lo2) & (x < hi2), axis=1).sum()) >= FEW for x in (a2, b2)):
            return None
        side = 1.0 if float(_unit(u) @ pi.u) > 0.0 else -1.0
        n = (GRID, GRID)
        if fine:                                       # (a long narrow window: no more lines across than it needs)
            n = np.clip(np.ceil(FINE * (hi2 - lo2) / max(float((hi2 - lo2).max()), 1e-9)), GRID / 2, FINE).astype(int)
        at = [(np.arange(k) + 0.5) / k for k in n]
        g = np.stack(np.meshgrid(*at, indexing="ij"), axis=-1).reshape(-1, 2) * (hi2 - lo2) + lo2
        rd = float(r @ pi.u)

        def gaps(q):
            """(line, how far from a front of the one to the next face of the other that looks against it)."""
            Pi, di = pi.faces(q - r2, side)
            if not len(Pi):
                return Pi, di
            on = np.unique(Pi)                         # (only the lines that meet the one are looked at in the other)
            Pj, dj = pj.faces(q[on], -side)
            if not len(Pj):
                return Pj, dj
            Pj = on[Pj]
            o = np.argsort(Pj, kind="stable")
            Pj, dj = Pj[o], dj[o]
            s = np.searchsorted(Pj, Pi, side="left")
            cnt = np.searchsorted(Pj, Pi, side="right") - s
            if not cnt.sum():
                return Pi[:0], di[:0]
            a = np.repeat(np.arange(len(Pi)), cnt)
            b = np.arange(int(cnt.sum())) - np.repeat(np.cumsum(cnt) - cnt, cnt) + np.repeat(s, cnt)
            gap = side * (dj[b] - di[a] - rd)
            ok = (gap > MIN_HIT) & (gap <= limit)
            return Pi[a[ok]], gap[ok]
        L, gap = gaps(g)
        if not len(L):
            return None
        # none nearer than ``room`` to an edge as seen along the way (a shaft that slides in a bore of other facets)
        lines = np.unique(L)
        steps = room * np.array(((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)))
        Q, d = gaps((g[lines][None] + steps[:, None]).reshape(-1, 2))
        near = np.abs(d[None, :] - gap[:, None]) <= 4.0 * room
        at = np.searchsorted(lines, L)
        keep = np.ones(len(L), bool)
        for k in range(4):
            keep &= np.any(near & (Q[None, :] == (at + k * len(lines))[:, None]), axis=1)
        gap = gap[keep]
        return float(gap.min()) if len(gap) else None


# ---------------------------------------------------------------------------
# the jobs: the ray tests of some pieces (in a helper or here)
# ---------------------------------------------------------------------------

def _model_of(shared: dict) -> Model:
    m = shared.get("_model")
    if m is None:
        pieces = [Piece(uid=str(k), points=np.asarray(pt, float), tris=np.asarray(tr, np.int64),
                        axis=None if ax is None else (np.asarray(ax[0], float), np.asarray(ax[1], float)),
                        fastener=bool(f), keep=bool(kp))
                  for k, (pt, tr, ax, f, kp) in enumerate(shared["pieces"])]
        m = shared["_model"] = Model(pieces)
    return m


def run_job(shared: dict, job: dict):
    """One shard of a round: for each piece of ``job["todo"]`` = (i, [(way number, [j already found not in that way]),
    …]) test its ways in order, against the pieces of ``job["left"]`` in it, until one is free (``job["short"]``: over
    a short way only, ``Model.reach``). Yields its share done;
    returns [(i, [(way, cleared js, blocker or None), …]), …] – the facts the master keeps."""
    model = shared.get("model") or _model_of(shared)
    todo = job["todo"]
    short = bool(job.get("short"))
    mask = np.zeros(len(model.pieces), bool)
    mask[np.asarray(job["left"], np.int64)] = True
    for j in np.flatnonzero(~mask):              # a piece that left is never in a way again: its looks go
        model.meshes[j]._proj.clear()
    out = []
    for n, (i, ways) in enumerate(todo):
        facts = []
        wl = model.ways(i)
        for k, skip in ways:
            cleared, blocker = [], None
            skip = set(skip)
            reach = model.reach(i, wl[k].u) if short else None
            js = [j for j in model.candidates(i, wl[k].u, mask, reach) if j not in skip]   # (only the ways tried)
            for j in js:
                if model.blocks(i, wl[k], j, FAR if reach is None else reach):
                    blocker = j
                    break
                cleared.append(j)
            if blocker is None:                      # free, so far as the pieces' own points tell: once more, closely
                blocker = next((j for j in model.candidates(i, wl[k].u, mask, reach)
                                if model.blocks(i, wl[k], j, FAR if reach is None else reach, fine=True)), None)
                cleared = [j for j in cleared if j != blocker]
            facts.append((k, cleared, blocker))
            if blocker is None:
                break
        out.append((i, facts))
        if n % 4 == 3:
            yield (n + 1) / max(1, len(todo))
    return out


# ---------------------------------------------------------------------------
# the order, the distances, the windows
# ---------------------------------------------------------------------------

def stand(pieces: list, up, start: int | None = None) -> int | None:
    """Marks the pieces that stand flat on the ground (``Piece.ground``; ``up`` = up in their frame) and the one the
    assembly starts with (``Piece.start``): ``start`` when the user picked one, else what the machine stands on – of the
    big pieces on the ground the one with the widest foot; on small feet, the lowest big piece above them; a machine
    that stands on nothing flat (a loose shaft): the biggest piece. Returns its number."""
    n = len(pieces)
    if not n:
        return None
    u = _unit(up)
    E = np.stack(_frame(u), axis=1)
    lo, hi = np.zeros(n), np.zeros(n)
    a, b = np.zeros((n, 2)), np.zeros((n, 2))
    for i, p in enumerate(pieces):
        if not len(p.points):
            lo[i], hi[i] = np.inf, -np.inf
            continue
        h, q = p.points @ u, p.points @ E
        lo[i], hi[i], a[i], b[i] = h.min(), h.max(), q.min(axis=0), q.max(axis=0)
    if not np.isfinite(lo).any():
        return None
    floor, ok = float(lo.min()), np.isfinite(lo)
    tol = max(5e-4, 0.002 * (float(hi[ok].max()) - floor))
    foot = np.prod(np.maximum(b - a, 0.0), axis=1)
    whole = float(np.prod(b[ok].max(axis=0) - a[ok].min(axis=0)))
    for i, p in enumerate(pieces):
        p.ground = False
        if p.fastener or lo[i] > floor + tol or not len(p.tris):
            continue
        h = p.points @ u
        t = p.tris[np.all(h[p.tris] <= lo[i] + 0.1 * tol, axis=1)]     # its faces flat on the ground
        q = p.points @ E
        x, y = q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]
        p.ground = float(np.abs(x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]).sum()) / 2.0 > FLAT * max(float(foot[i]), 1e-12)
    auto = start is None
    if auto:
        on = [i for i, p in enumerate(pieces) if p.ground]
        big = [i for i, p in enumerate(pieces) if not p.fastener and ok[i] and foot[i] >= WIDE * whole]
        if on:
            wide = [i for i in on if i in big]
            if wide:
                start = max(wide, key=lambda i: (round(float(foot[i]), 6), hi[i] - lo[i], -i))
            elif big:
                start = min(big, key=lambda i: (round(float(lo[i]), 4), -float(foot[i]), i))
        if start is None:
            size = [float(np.prod(np.maximum(np.ptp(p.points, axis=0), 1e-9))) if len(p.points) else 0.0 for p in pieces]
            start = int(np.argmax(size))
    for i, p in enumerate(pieces):
        p.start = i == start
        p.round = bool(auto and i != start and not p.fastener and ok[i] and foot[i] >= WIDE * whole
                       and np.all(a[i] <= a[start]) and np.all(b[i] >= b[start]) and lo[i] < hi[start])
    return start


def base_of(model: Model) -> int | None:
    """The piece that stays: the one the assembly starts with (``stand``), else the biggest box."""
    if not model.pieces:
        return None
    for i, p in enumerate(model.pieces):
        if p.start:
            return i
    vol = np.prod(np.maximum(model.hi - model.lo, 1e-9), axis=1)
    return int(np.argmax(vol))


def _local_pool(model: Model):
    """A stand-in for ``clash_pool.Pool`` that works every job here (no helpers)."""
    class _Here:
        n = 0
        stats = {"helpers": 0}

        def run(self, fn, jobs, local, progress=lambda f: f):
            out = []
            for k, job in enumerate(jobs):
                gen = run_job(local, job)
                while True:
                    try:
                        f = next(gen)
                    except StopIteration as stop:
                        out.append(stop.value)
                        break
                    yield progress((k + f) / max(1, len(jobs)))
            return out
    return _Here()


def solve_steps(pieces: list, spread: float = 1.0, pool=None, shards: int = 1, progress=lambda f: f):
    """The take-apart of ``pieces`` as a generator: yields progress (0 … 1), returns a ``Result``. ``pool``: a started
    ``clash_pool.Pool`` (its helpers get the pieces once); None = everything here."""
    import time
    t0 = time.perf_counter()
    model = Model(pieces)
    n = len(pieces)
    base = base_of(model)
    fixed = {i for i, p in enumerate(pieces) if p.keep}
    if base is not None:
        fixed.add(base)
    local = {"model": model}
    if pool is None or getattr(pool, "n", 0) <= 0:
        runner = _local_pool(model)
        shards = 1
    else:
        runner = pool
        pool.share("pieces", [(np.asarray(p.points, np.float32), np.asarray(p.tris, np.int32),
                               None if p.axis is None else (np.asarray(p.axis[0], float), np.asarray(p.axis[1], float)),
                               p.fastener, p.keep) for p in pieces])
    blocked: dict = {}                     # (i, k) -> blockers found (a piece in the way stays in the way)
    cleared: dict = {}                     # (i, k) -> pieces found not in the way
    near_blocked: dict = {}                # the same over a short way
    near_cleared: dict = {}
    est = [max(1, min(8, n))]

    def leave(fixed):
        """The rounds with the pieces ``fixed`` in their place (what was found out before is kept)."""
        left = set(range(n))
        rounds: list = []
        chosen: dict = {}
        first_block: dict = {}
        shorts: set = set()
        short = False
        while True:
            movers = sorted(left - fixed)
            if not movers:
                break
            bl_, cl_ = (near_blocked, near_cleared) if short else (blocked, cleared)
            todo = []
            for i in movers:
                ways = []
                for k, _w in enumerate(model.ways(i)):
                    if bl_.get((i, k), set()) & left:
                        continue
                    ways.append((k, sorted(cl_.get((i, k), ()))))
                if ways:
                    todo.append((i, ways))
            # biggest first (the most triangles nearby: its box's size), dealt out round robin so every shard gets big and
            # small ones
            size = np.linalg.norm(model.hi - model.lo, axis=1)
            todo.sort(key=lambda t: (-float(size[t[0]]), t[0]))
            m = max(1, min(int(shards), len(todo)))
            lst = sorted(left)
            jobs = [{"todo": todo[s::m], "left": lst, "short": short} for s in range(m)] if todo else []
            done = len(rounds)
            results = yield from runner.run("freeways.run_job", jobs, local,
                                            lambda f, d=done: progress(min(0.99, (d + f) / (d + est[0]))))
            free = {}
            for res in results:
                for i, facts in res:
                    for k, cl, b in facts:
                        cl_.setdefault((i, k), set()).update(cl)
                        if b is not None:
                            bl_.setdefault((i, k), set()).add(b)
                            if not short:
                                first_block.setdefault(i, (k, b))
                        else:
                            free.setdefault(i, k)
            if not free:
                if short:
                    break
                short = True                 # nothing has a way out: a short way, once
                continue
            fast = {i: k for i, k in free.items() if pieces[i].fastener}
            air = {i: k for i, k in free.items() if not pieces[i].ground}
            take = fast or air or free       # (what stands on the ground goes last: it is there first when built)
            rounds.append(sorted(take))
            chosen.update(take)
            if short:
                shorts.update(take)
            short = False
            left -= set(take)
            est[0] = max(est[0], len(rounds) + 1)
        return rounds, chosen, left, first_block, shorts
    got = yield from leave(fixed)
    stuck = len(got[2] - fixed)
    for i in [i for i, p in enumerate(pieces) if p.round and not p.keep and i in got[2]][:2] if base is not None else ():
        if stuck <= STUCK * n:
            break
        other = yield from leave(fixed - {base} | {i})       # a cabinet round it: the machine leaves the cabinet?
        if len(other[2] - fixed - {i}) < 0.5 * stuck:
            fixed, base, got = fixed - {base} | {i}, i, other
            break
    rounds, chosen, left, first_block, shorts = got
    for i in range(n):
        model.ways(i)                    # (known before the triangles go: a stays row names its first way)
    answers, R, met = _answers(model, rounds, chosen, left, fixed, base, blocked, first_block, shorts, spread)
    if model.triangles() > KEEP_TRIS:
        model.slim()
    stats = {"seconds": time.perf_counter() - t0, "pieces": n, "rounds": R, "met": met, "tests": model.tests,
             "helpers": getattr(runner, "stats", {}).get("helpers", 0)}
    yield progress(1.0)
    res = Result(answers, R, stats)
    res.spread = spread
    res._ctx = (model, rounds, chosen, left, fixed, base, blocked, first_block, shorts)
    return res


def respread(res: Result, spread: float) -> Result:
    """The same take-apart with another spread: only the distances change – and what they need so that nothing meets on
    the way (task 1000a; without the triangles, ``Model.arm``, the distances alone)."""
    ctx = getattr(res, "_ctx", None)
    if ctx is None or abs(getattr(res, "spread", spread) - spread) < 1e-12:
        return res
    answers, R, met = _answers(*ctx, spread)
    out = Result(answers, R, dict(res.stats, rounds=R, met=met))
    out.spread = spread
    out._ctx = ctx
    return out


def solve(pieces: list, spread: float = 1.0) -> Result:
    """``solve_steps`` run to its end, here."""
    gen = solve_steps(pieces, spread)
    while True:
        try:
            next(gen)
        except StopIteration as stop:
            return stop.value


def _answers(model, rounds, chosen, left, fixed, base, blocked, first_block, shorts, spread) -> tuple:
    """(the answers, how many rounds, the uids no clear way was found for) of the rounds and ways found, at ``spread``."""
    n = len(model.pieces)
    left = set(left) | set(fixed)
    R = len(rounds)
    wins = round_windows(R)
    round_of = {i: k for k, r in enumerate(rounds) for i in r}
    dirs = [model.ways(i)[chosen[i]].u if i in chosen else np.zeros(3) for i in range(n)]
    gap = _gap(model, rounds, dirs, spread)
    dist = _distances(model, rounds, round_of, dirs, gap)
    for i in shorts:                                    # a short way: that far at most
        dist[i] = min(float(dist[i]), model.reach(i, dirs[i]))
    held: dict = {}                                     # the pieces that stay as a parked one is in their way: which
    met: list = []                                      # the pieces that go through a parked one all the same
    if model.armed:                                     # task 1000a: nothing meets on the way either
        from . import freeways_played
        rounds, chosen, dist, met, held = freeways_played.settled(
            model, rounds, chosen, dist, left, blocked, shorts, lambda i, u, among: (_need(model, i, u, among), gap))
        R = len(rounds)
        wins = round_windows(R)
        round_of = {i: k for k, r in enumerate(rounds) for i in r}
    out = []
    for i, p in enumerate(model.pieces):
        a = Answer(p.uid)
        if i in chosen:
            w = model.ways(i)[chosen[i]]
            a.u, a.text, a.distance = w.u, w.text, float(dist[i])
            if i in shorts:
                a.short, a.text = True, w.text + ", a short way"
            a.round, a.window, a.status = round_of[i], wins[round_of[i]], "out"
        elif i == base:
            a.status = "base"
        elif i in fixed:
            a.status = "keep"
        elif i in held:
            a.status, a.blocked_by = "stays", [model.pieces[held[i]].uid]
        else:
            a.status = "stays"
            kb = first_block.get(i)
            way0 = 0 if kb is None else kb[0]
            bl = sorted(blocked.get((i, way0), set()) & (left | fixed))
            if not bl:
                for (ii, _k), s in blocked.items():
                    if ii == i:
                        bl = sorted(s & (left | fixed))
                        if bl:
                            break
            a.blocked_by = [model.pieces[j].uid for j in bl]
        out.append(a)
    return out, R, [model.pieces[i].uid for i in met]


def _gap(model: Model, rounds, dirs, spread: float) -> float:
    """The room a piece leaves behind it: a third of the median piece (along its way) and 2 % of the whole."""
    lengths = [float(np.ptp(model.corners[i] @ dirs[i])) for r in rounds for i in r]
    med = float(np.median(lengths)) if lengths else 0.0
    return max(0.0, spread) * (0.35 * med + 0.02 * float(np.linalg.norm(model.whole_hi - model.whole_lo)))


def _need(model: Model, i: int, u, among) -> float:
    """How far piece ``i`` goes along ``u`` to be clear of the pieces ``among`` it sits in or beside across its way: its
    back end past their front end. A piece wholly ahead is not in its way (the way is free to the end), it passes it –
    clearing that too sent the mill's screws 1.7 m up past the column."""
    from .sequence import _across_rows
    idx = np.asarray(sorted(among) if isinstance(among, set) else among, np.int64)
    idx = idx[idx != i]
    if not len(idx):
        return 0.0
    along = model.corners[i] @ u
    lo_i, hi_i = float(along.min()), float(along.max())
    a = model.corners[idx] @ u
    near = (a.min(axis=1) < hi_i - MIN_HIT) & (a.max(axis=1) > lo_i)
    idx, a = idx[near], a[near]
    if not len(idx):
        return 0.0
    hit = _across_rows(model.corners[i], model.corners[idx], u)
    return max(0.0, float(a[hit].max()) - lo_i) if hit.any() else 0.0


def _distances(model: Model, rounds, round_of, dirs, gap: float) -> np.ndarray:
    """How far each leaving piece goes (see the module's text)."""
    from .sequence import _travels
    n = len(model.pieces)
    out = np.zeros(n)
    leaving = [i for r in rounds for i in r]
    if not leaving:
        return out
    bases = np.zeros(n)
    rnd = np.full(n, 10**9)
    for i, k in round_of.items():
        rnd[i] = k
    for i in leaving:                        # (what is still in place when it leaves)
        bases[i] = _need(model, i, dirs[i], np.flatnonzero(rnd > round_of[i])) + gap
    went = _travels(model.corners, leaving, dirs, bases, max(gap, 1e-3))
    for i in leaving:
        out[i] = went[i]
    return out
