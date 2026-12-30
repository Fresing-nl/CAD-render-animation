"""A machine on track sets, riding over the ground (task 0868a) – no Blender here.

A **set** holds one or more tracks and hangs on the machine's frame at a pivot: it tilts forwards and backwards and a
little sideways. ``ride`` takes the machine's way (place and heading per frame) and the ground, and gives per frame the
frame's place, each set's tilt, side tilt and slide at its pivot, and how far each track has run.

**Machine coordinates** (metres): x forward, y left, z up; z = 0 is the underside of the tracks as drawn, the origin the
point that follows the way. **Angles** in radians: ``tilt`` + = the front goes up, ``side`` + = the left side goes up.
``slide`` + = the set goes up against the frame.

How it is worked out:
- Everything is a function of the **way** (metres driven + turning), not of the time: samples ``STEP`` apart, read back
  at the frames. A machine that stands still has exactly the same numbers at every frame.
- **A set** is a stiff plate on a very stiff ground, loaded at its pivot (``_rest``): the ground is read under the whole
  footprint, so a hollow shorter than the track is bridged and a track lies on the highest points that hold it. It sinks
  a few mm into a sharp edge, no more.
- The slopes are smoothed over a short piece of way (a track that tips over an edge does so in a few decimetres), then
  the heights are worked out again: the track still touches.
- **The frame** is the best plane through the pivots (or stays level); what is left is each set's ``slide``. A set whose
  ground is too far down hangs; no set is ever pushed into the ground.
- **A track's run** is the way of its own foot point along its own direction, over the ground, in bends too.
- **A chain that gives** (task 0922a, ``Track.chain`` = ``core.track_chain.Chain``): between two rollers the shoes come up by some
  cm before the frame feels a stone. That much (``Chain.give``, ``share`` of it when stones lie under more gaps than the slack
  is good for) is taken off the ground there, and rough ground is read ``FINE`` apart in place of the footprint's points: each
  of those takes the highest place round it. ``profiles`` = the ground under a track for the chain itself.
- **A machine without pivots** (``Machine.fixed``): all its tracks are one plate, loaded at its middle. Over the top of a
  stone it tips no faster than ``_tipping``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

STEP = 0.05                 # m of way between two samples
MOST_STEPS = 40000          # samples at most: a longer way gets longer steps
CELL = 0.10                 # m, the ground's raster
FINER = 3                   # … and so many times finer where there are stones and edges
FINE = CELL / FINER
BENT = 0.008                # m: ground bent more than this over 10 cm is rough
POINT = 0.12                # m between two footprint points along a track
ACROSS = 0.30               # m between two rows of them at most, across it
SINK = 0.0003               # m: how far a set sinks on flat ground (taken off again)
HARD = 0.004                # m: from about here the ground gets much stiffer
PASSES = 5                  # at most; it ends when the frame moves less than SETTLED
SETTLED = 0.0005            # m, over the whole machine
AIR = -1000.0               # a height that means "no ground here"
HUBER = 0.10                # m: a set lower than this against the frame's plane pulls no harder (it hangs)
PULL = 1e-3                 # how much the sets' own slopes count for the frame's (only felt where the pivots leave it open)
HOLLOW = (0.12, 0.24)       # m: a dip shorter than the track and deeper than this is a hollow: the track goes over it
EARLY = 0.08                    # m before an upright edge it counts already
HANGS = 0.03                    # m: a track with less than this under it is not worth a word
NEAR = 25                       # frames between two stretches at an end that count as one
CLIMB = 0.8                     # m of height per metre of way
SIDE = 1.5                      # m a stone comes up under a track per metre it comes in sideways
SIDEWAYS = 16                   # frames before and after rough ground looked at too where a track goes sideways
ONE = "*"                       # the name of the one set of a machine without pivots
NEAR_END = math.radians(0.05)


@dataclass
class Track:
    """One track of a set: its middle line at ``y``, ``half`` its half width, ``shape`` = the underside as (x, z)
    points from back to front (lowest where it lies on the ground, the raised ends included)."""
    y: float
    half: float
    shape: list
    name: str = ""
    chain: object = None        # core.track_chain.Chain (x forward, z up in machine coordinates): its shoes give
    ground: object = None       # a ``Raster`` of its own, where it stands on another ground than the ride's (task 0934)


@dataclass
class Set:
    pivot: tuple                            # (x, y, z)
    tracks: list
    down: float = math.radians(15.0)        # how far its front goes down …
    up: float = math.radians(15.0)          # … and up
    side: float = math.radians(5.0)         # both ways; 0 = no side tilt
    name: str = ""


@dataclass
class Machine:
    sets: list
    level: bool = False                     # the frame stays level, a cylinder per set
    stroke: float = 0.30                    # m each way: the slide at the pivot (level: the cylinder)
    fixed: bool = False                     # no pivots: its tracks are fast in the frame


@dataclass
class Ride:
    """Per frame. ``place`` (n, 4, 4): machine -> world. ``tilt`` / ``side`` / ``slide`` (n, sets); ``run`` = a list per
    set of (n, tracks) metres; ``gap`` (n, sets): metres a hanging set is above its ground."""
    place: np.ndarray
    tilt: np.ndarray
    side: np.ndarray
    slide: np.ndarray
    run: list
    gap: np.ndarray
    off: np.ndarray = None                          # (n, sets): how far the highest track of a set is off the ground
    ends: list = field(default_factory=list)        # ("tilt" | "side" | "slide" | "air" | "hangs", set, first, last frame, most)


# ---------------------------------------------------------------------------------------------------------------------
# the ground
# ---------------------------------------------------------------------------------------------------------------------

class Raster:
    """The ground read once per ``cell``: ``cast(xy (m, 2), z (m,))`` -> heights (NaN = nothing), looking down on a
    machine that stands at about ``z``. A place passed again on another storey (``z`` more than ``storey`` away) is read
    again."""
    TILE = 64

    def __init__(self, cast, cell: float = CELL, storey: float = 1.0, small=None):
        self.cast, self.cell, self.storey = cast, float(cell), float(storey)
        self.tiles = {}
        self.casts = 0
        self.small = np.asarray(small, float).reshape(-1, 4) if small is not None else np.zeros((0, 4))
        self._fine = None

    @property
    def fine(self) -> "Raster":
        """The same ground ``FINER`` times finer – looked at only where this one is bent or a small thing (``small``: boxes
        x0, y0, x1, y1) lies; elsewhere what lies between its own places."""
        if self._fine is None:
            self._fine = Raster(self._closer, self.cell / FINER, self.storey)
        return self._fine

    def _closer(self, xy, z):
        c = self.cell
        i = np.floor(xy / c + 1e-6)
        off = np.array([(a, b) for a in (-1, 0, 1, 2) for b in (-1, 0, 1, 2)], float)
        order = np.lexsort((i[:, 1], i[:, 0], z))
        key = np.column_stack([z, i])[order]
        first = np.concatenate([[True], (np.diff(key, axis=0) != 0).any(1)])
        cells = key[first]
        H = np.concatenate([self((q[:, None, 1:] + off) * c, q[:, 0]) for q in np.array_split(cells, len(cells) // 4096 + 1)])
        G = H.reshape(-1, 4, 4)
        bent = np.maximum(np.abs(np.diff(G, 2, axis=1)).max((1, 2)), np.abs(np.diff(G, 2, axis=2)).max((1, 2))) > BENT
        lo = cells[:, 1:] * c
        for x0, y0, x1, y1 in self.small:
            bent |= (lo[:, 0] < x1) & (lo[:, 0] + c > x0) & (lo[:, 1] < y1) & (lo[:, 1] + c > y0)
        of = np.empty(len(xy), np.int64)
        of[order] = np.cumsum(first) - 1
        f = xy / c - i
        G = G[of]
        out = (G[:, 1, 1] * (1 - f[:, 0]) * (1 - f[:, 1]) + G[:, 2, 1] * f[:, 0] * (1 - f[:, 1])
               + G[:, 1, 2] * (1 - f[:, 0]) * f[:, 1] + G[:, 2, 2] * f[:, 0] * f[:, 1])
        k = np.flatnonzero(bent[of])
        if len(k):
            h = np.asarray(self.cast(xy[k], z[k]), float)
            self.casts += len(k)
            out[k] = np.where(np.isfinite(h), h, AIR)
        return out

    def _window(self, i0, i1, lay, need):
        """The heights of the nodes i0 … i1 (both in) as one array; those ``need`` asks for are read when unknown."""
        T = self.TILE
        out = np.full(tuple(i1 - i0 + 1), np.nan)
        spots = []
        for a in range(int(i0[0] // T), int(i1[0] // T) + 1):
            for b in range(int(i0[1] // T), int(i1[1] // T) + 1):
                o = np.array([a, b]) * T
                lo, hi = np.maximum(i0, o), np.minimum(i1, o + T - 1)
                here = (slice(lo[0] - i0[0], hi[0] - i0[0] + 1), slice(lo[1] - i0[1], hi[1] - i0[1] + 1))
                there = (slice(lo[0] - o[0], hi[0] - o[0] + 1), slice(lo[1] - o[1], hi[1] - o[1] + 1))
                if (a, b, lay) not in self.tiles:
                    if not need[here].any():
                        continue
                    self.tiles[a, b, lay] = np.full((T, T), np.nan)
                spots.append((here, there, self.tiles[a, b, lay]))
                out[here] = self.tiles[a, b, lay][there]
        new = need & np.isnan(out)
        if new.any():
            ij = np.argwhere(new)
            h = np.asarray(self.cast((ij + i0) * self.cell, np.full(len(ij), lay * self.storey)), float)
            self.casts += len(ij)
            out[ij[:, 0], ij[:, 1]] = np.where(np.isfinite(h), h, AIR)
            for here, there, tile in spots:
                tile[there] = out[here]
        return out

    def __call__(self, xy, z):
        """Heights (n, m) at ``xy`` (n, m, 2); ``z`` (n,) = about how high the machine stands there."""
        n, m = xy.shape[:2]
        out = np.empty((n, m))
        z = np.broadcast_to(np.asarray(z, float), (n,))
        lays = np.round(z / self.storey).astype(int)
        cuts = np.concatenate([[0], np.flatnonzero(np.diff(lays)) + 1, [n]])
        todo = [(a, min(a + 64, e)) for s0, e in zip(cuts[:-1], cuts[1:]) for a in range(s0, e, 64)][::-1]
        while todo:
            a, e = todo.pop()
            p = xy[a:e].reshape(-1, 2) / self.cell
            i = np.floor(p).astype(np.int64)
            i0, i1 = i.min(0), i.max(0) + 1
            if (e - a) > 1 and np.prod((i1 - i0 + 1).astype(float)) > 1e6:         # far apart: in halves
                todo += [((a + e) // 2, e), (a, (a + e) // 2)]
                continue
            u, v = (p - i).T
            wide = int(i1[1] - i0[1] + 1)
            at = (i[:, 0] - i0[0]) * wide + i[:, 1] - i0[1]
            need = np.zeros((int(i1[0] - i0[0] + 1), wide), bool)
            flat = need.reshape(-1)
            four = (at, at + wide, at + 1, at + wide + 1)
            for k in four:
                flat[k] = True
            grid = self._window(i0, i1, int(lays[a]), need).reshape(-1)
            H = [grid.take(k) for k in four]
            h = H[0] + u * (H[1] - H[0])
            h += v * (H[2] + u * (H[3] - H[2]) - h)
            low = np.minimum(np.minimum(H[0], H[1]), np.minimum(H[2], H[3]))
            if low.min() <= AIR + 1.0:           # beside a hole's edge: the nearest node, never a mean with nothing
                hole = np.flatnonzero(low <= AIR + 1.0)
                uu, vv = u[hole], v[hole]
                WW = np.stack([(1 - uu) * (1 - vv), uu * (1 - vv), (1 - uu) * vv, uu * vv], 1)
                HH = np.stack([q[hole] for q in H], 1)
                h[hole] = HH[np.arange(len(HH)), WW.argmax(1)]
            out[a:e] = h.reshape(-1, m)
        return out


# ---------------------------------------------------------------------------------------------------------------------
# a set's footprint, and how it rests
# ---------------------------------------------------------------------------------------------------------------------

@dataclass
class _Rows:
    """One track's points read from the ground: ``k`` along it x ``rows`` across, with as much again before and after
    it (``more`` points each), to see where a hollow ends."""
    at: np.ndarray                          # (k + 2 more, rows, 3), machine coordinates
    more: int
    step: float
    span: int                               # points along the part that lies flat
    fine: tuple = None                      # a track that gives: see ``_fine_points``
    ground: object = None                   # ``Track.ground``


def _fine_points(t: Track, pts, k: int, rows: int, u) -> tuple:
    """(points (f, 3) ``FINE`` apart under the track, which footprint point each belongs to (sorted), where each one's begin,
    x and z of the underside against that footprint point's, how far the shoes give there)."""
    n = max(2, int(math.ceil((u[-1] - u[0]) / FINE)) + 1)
    x = np.linspace(u[0], u[-1], n)
    v = np.linspace(-t.half, t.half, max(3, int(math.ceil(2.0 * t.half / (1.5 * FINE))) + 1))
    shape = np.asarray(sorted(t.shape), float)
    z = np.interp(x, shape[:, 0], shape[:, 1])
    a = np.clip(np.rint((x - u[0]) / (u[1] - u[0])).astype(int), 0, k - 1)
    b = np.clip(np.rint((v + t.half) / (2.0 * t.half) * (rows - 1)).astype(int), 0, rows - 1)
    who = (a[:, None] * rows + b).ravel()
    P = np.stack([np.repeat(x, len(v)), np.tile(t.y + v, n), np.repeat(z, len(v))], 1)
    order = np.argsort(who, kind="stable")
    who, P = who[order], P[order]
    first = np.flatnonzero(np.concatenate([[True], np.diff(who) > 0]))
    return P, who, first, P - pts[who], t.chain.give(P[:, 0])


def _ground_rows(t: Track) -> _Rows:
    pts, k, rows, u, flat = _track_points(t)
    pts = pts.reshape(k, rows, 3)
    step = float(u[1] - u[0])
    more = int(math.ceil(flat / step))
    lead = np.repeat(pts[:1], more, 0)
    tail = np.repeat(pts[-1:], more, 0)
    lead[:, :, 0] -= step * np.arange(more, 0, -1)[:, None]
    tail[:, :, 0] += step * np.arange(1, more + 1)[:, None]
    fine = _fine_points(t, pts.reshape(-1, 3), k, rows, u) if t.chain is not None else None
    return _Rows(np.concatenate([lead, pts, tail]), more, step, max(int(flat / step + 1e-6), 1), fine, t.ground)


def bridged(h, span: int, lean=0.0, most: float = 9.0):
    """Ground heights ``h`` (n, k) along a track: a dip no longer than ``span`` steps and deeper than ``HOLLOW`` is
    filled up to the straight line over it. ``lean`` (n, 1): the slope per step already in it. ``most``: a line that leans
    more than this per step against ``lean`` is no bridge – a set does not reach from a bank to the floor of a deep trench."""
    n, k = h.shape
    flat = h - lean * np.arange(k)[None, :]
    left, right = flat, flat
    wide = 1
    while wide < min(span, k):                              # the highest ground within reach on either side
        d = min(wide, min(span, k) - wide)
        left = np.concatenate([left[:, :d], np.maximum(left[:, d:], left[:, :-d])], 1)
        right = np.concatenate([np.maximum(right[:, :-d], right[:, d:]), right[:, -d:]], 1)
        wide += d
    rows = np.flatnonzero((np.minimum(left, right) - flat > HOLLOW[0]).any(1))
    if not len(rows):
        return h
    g = h[rows]
    top = g.copy()
    ln = np.broadcast_to(lean, (n, 1))[rows]
    for d in sorted({*range(2, span + 1, 2), span} - {1}):   # every straight line of d steps
        a, b = g[:, :-d], g[:, d:]
        far = np.abs(b - a - ln * d) > most * d
        a, up = np.where(far, AIR, a), np.where(far, 0.0, (b - a) / d)
        for i in range(1, d):
            a = a + up
            np.maximum(top[:, i:k - d + i], a, out=top[:, i:k - d + i])
    e = np.clip((top - g - HOLLOW[0]) / (HOLLOW[1] - HOLLOW[0]), 0.0, 1.0)
    out = h.copy()
    out[rows] = g + (top - g) * e * e * (3.0 - 2.0 * e)
    return out


def _track_points(t: Track) -> tuple:
    shape = np.asarray(t.shape, float)
    shape = shape[np.argsort(shape[:, 0], kind="stable")]
    length = float(shape[-1, 0] - shape[0, 0])
    k = max(3, int(math.ceil(length / POINT)) + 1)
    u = np.linspace(shape[0, 0], shape[-1, 0], k)
    z = np.interp(u, shape[:, 0], shape[:, 1])
    rows = max(2, int(math.ceil(2.0 * t.half / ACROSS)) + 1)
    U, V = np.meshgrid(u, np.linspace(-t.half, t.half, rows), indexing="ij")
    low = shape[shape[:, 1] < shape[:, 1].min() + 1e-3, 0]
    flat = float(np.ptp(low)) if len(low) > 1 else length
    return np.stack([U.ravel(), t.y + V.ravel(), np.repeat(z, rows)], 1), k, rows, u, max(flat, 1e-3)


def footprint(s: Set) -> tuple:
    """(points (m, 3) in machine coordinates on the underside, weights (m,) adding up to 1)."""
    pts, wts = [], []
    for t in s.tracks:
        p, _k, _rows, u, _flat = _track_points(t)
        pts.append(p)
        area = max(float(np.ptp(u)), 1e-3) * max(t.half, 1e-3)
        wts.append(np.full(len(p), area / len(p)))
    w = np.concatenate(wts)
    return np.concatenate(pts), w / w.sum()


def _early(h, P, ground, z, ahead, moves=None):
    """Beside an upright edge (a kerb, a trench's wall) the ground counts from ``EARLY`` before it: the nose goes up in time,
    in place of standing in the wall until the smoothed tilt has followed. ``moves`` (n,): the set comes sideways too
    (a turn on the spot)."""
    d = (np.abs(np.diff(h, axis=1)) > 0.07).any((1, 2))
    aside = (np.abs(np.diff(h, axis=2)) > 0.07).any((1, 2)) | d
    most = np.full(len(h), np.inf)                          # (a kerb beside the track is none under it – unless it goes there)
    if moves is None or not moves.all():
        most = np.where(moves, np.inf, h.max((1, 2))) if moves is not None else h.max((1, 2))
    out = h
    for k, way in ((np.flatnonzero(d), ahead), (np.flatnonzero(aside), np.stack([-ahead[:, 1], ahead[:, 0]], 1))):
        if not len(k):
            continue
        step = (way[k] * EARLY)[:, None]
        up = np.maximum(ground(P[k] + step, z[k]), ground(P[k] - step, z[k])).reshape(len(k), *h.shape[1:])
        if way is not ahead:
            up = np.minimum(up, most[k][:, None, None])
        have = out[k]
        e = np.clip((up - have - 0.05) / 0.04, 0.0, 1.0)
        out = out.copy()
        out[k] = np.where(up > AIR / 2, np.where(have > AIR / 2, have + (up - have) * e, up), have)
    return out


def _rough(h, P, ground):
    """(n,): is the ground ``h`` (n, k, rows) at ``P`` (n, k rows, 2) more than one even slope, or something small on it?"""
    out = (np.abs(np.diff(h, 2, axis=1)).max((1, 2)) > BENT) if h.shape[1] > 2 else np.zeros(len(h), bool)
    out |= np.abs(np.diff(h, axis=2) - (h[:, :1, 1:] - h[:, :1, :-1])).max((1, 2), initial=0.0) > BENT
    small = getattr(ground, "small", None)
    if small is not None and len(small):
        lo, hi = P.min(1), P.max(1)
        for x0, y0, x1, y1 in small:
            out |= (lo[:, 0] < x1) & (hi[:, 0] > x0) & (lo[:, 1] < y1) & (hi[:, 1] > y0)
    return out


def _closer(g: _Rows, s: Set, ground, xy, at, Rs, z, lean, share):
    """What the footprint's points of one track feel (n, points): the highest place round each, less what the shoes give, moved
    to the point along the slope the set has."""
    P, who, first, off, give = g.fine
    fine = getattr(ground, "fine", ground)
    out = np.empty((len(xy), len(first)))
    for a in range(0, len(xy), 128):
        e = slice(a, a + 128)
        rel = np.einsum("nij,mj->nmi", Rs[e, :2], P - np.asarray(s.pivot, float))
        h = fine(xy[e, None] + at[e, None, :2] + rel, z[e])
        h = h - give * np.sqrt(share[e, None])
        out[e] = np.maximum.reduceat(h - Rs[e, 2] @ off.T, first, axis=1)
    return out


def _read(s: Set, rows, ground, xy, at, Rs, z, lean, moves=None, shares=None):
    """Heights (n, m) under the set's footprint, hollows shorter than a track bridged; a track that gives: less what it gives
    (``shares``: per track (n,), the share of its slack each stone may take)."""
    out, every = [], ground
    for j, g in enumerate(rows):
        ground = every if g.ground is None else g.ground
        kk, nr = g.at.shape[:2]
        most = (math.tan(max(s.up, s.down)) + 0.05) * g.step
        rel = np.einsum("nij,mj->nmi", Rs[:, :2], g.at.reshape(-1, 3) - np.asarray(s.pivot, float))
        P = xy[:, None] + at[:, None, :2] + rel
        plain = ground(P, z).reshape(len(xy), kk, nr)
        h = _early(plain, P, ground, z, Rs[:, :2, 0], moves)
        if s.name != ONE:                                       # (without pivots its own balance takes it over a hollow)
            flat = h.transpose(0, 2, 1).reshape(-1, kk)
            flat = bridged(flat, g.span, np.repeat(lean, nr)[:, None] * g.step, most)
            h = flat.reshape(len(xy), nr, kk).transpose(0, 2, 1)
        if g.fine is not None:
            k = np.flatnonzero(_rough(plain, P, ground))
            if len(k):
                share = np.ones(len(k)) if shares is None else shares[j][k]
                near = _closer(g, s, ground, xy[k], at[k], Rs[k], z[k], lean[k], share).reshape(len(k), kk - 2 * g.more, nr)
                have, was = h[k, g.more:kk - g.more], plain[k, g.more:kk - g.more]
                less = s.tracks[j].chain.give(g.at[g.more:kk - g.more, :, 0])
                h = h.copy()                                    # (raised above: an edge near by, a hollow filled up)
                h[k, g.more:kk - g.more] = np.maximum(near, np.where(have > was + 0.01, have - less, AIR))
        out.append(h[:, g.more:kk - g.more].reshape(len(xy), -1))
    return np.concatenate(out, 1)


def _load_at(pts, pivot):
    """Where the pivot's load presses (x, y): under the pivot, held well inside the footprint."""
    out = []
    for a in (0, 1):
        low = pts[pts[:, 2] < pts[:, 2].min() + 1e-3]
        lo, hi = float(low[:, a].min()), float(low[:, a].max())
        mid, half = 0.5 * (lo + hi), 0.35 * (hi - lo)
        out.append(min(max(float(pivot[a]), mid - half), mid + half))
    return out


def _push(d):
    """Energy, force and stiffness of the ground per unit of weight at depth ``d`` (m)."""
    d = np.maximum(d, 0.0)
    q = (d / HARD) ** 2
    return d * d * (0.5 + 0.25 * q), d * (1.0 + q), (d > 0.0) * (1.0 + 3.0 * q)


LOAD = SINK * (1.0 + (SINK / HARD) ** 2)


def _rest(h, X, Y, B, w, lx, ly, fixed=(None, None), c_fixed=None, spring=None, start=None, tol=1e-7):
    """Plates z = c + A·X + C·Y (+ B, the raised ends) resting on heights ``h`` (n, m), loaded at (lx, ly) (n,).
    ``fixed``: (A, C) held at these values (n,) or None. ``c_fixed``: the height at X = Y = 0 is held (the set hangs on
    the frame), ``spring`` = (k, A0, C0) turns it back then. Returns (c, A, C). Convex: one answer, whatever the start."""
    n = len(h)
    D = h - B
    free = np.array([c_fixed is None, fixed[0] is None, fixed[1] is None])
    p = np.zeros((n, 3))
    if start is not None:
        p[:] = start
    else:
        low = np.where(D > AIR / 2, D, np.nan)
        with np.errstate(all="ignore"):
            top = np.nanmax(low, 1) if n else np.empty(0)
        p[:, 0] = np.where(np.isfinite(top), top, AIR)
    for i, v in enumerate((c_fixed, fixed[0], fixed[1])):
        if v is not None:
            p[:, i] = v
    if start is None and c_fixed is None:                   # touching at the highest point, however it leans
        p[:, 0] = (D - p[:, 1:2] * X - p[:, 2:3] * Y).max(1)
    if not free.any():
        return p[:, 0], p[:, 1], p[:, 2]
    L = np.stack([np.ones(n), lx, ly], 1) * (LOAD if c_fixed is None else 0.0)

    def energy(q, k):
        d = D[k] - q[:, :1] - X[k] * q[:, 1:2] - Y[k] * q[:, 2:3]
        e, f, s = _push(d)
        E = (e * w).sum(1) + (L[k] * q).sum(1)
        if spring is not None:
            E = E + 0.5 * spring[0] * ((q[:, 1] - spring[1][k]) ** 2 + (q[:, 2] - spring[2][k]) ** 2)
        return E, f, s

    idx = np.flatnonzero(free)
    act = np.arange(n)
    E, f, s = energy(p, act)
    reach = np.array([1.0, max(np.abs(X).max(), 0.1), max(np.abs(Y).max(), 0.1)]) if n else np.ones(3)
    for _it in range(80):
        Xa, Ya, fw, sw = X[act], Y[act], f * w, s * w
        sx, sy = sw * Xa, sw * Ya
        g = L[act] - np.stack([fw.sum(1), (fw * Xa).sum(1), (fw * Ya).sum(1)], 1)
        a, b, c, d, e, h_ = sw.sum(1), sx.sum(1), sy.sum(1), (sx * Xa).sum(1), (sx * Ya).sum(1), (sy * Ya).sum(1)
        Hs = np.stack([a, b, c, b, d, e, c, e, h_], 1).reshape(-1, 3, 3)
        if spring is not None:
            g[:, 1] += spring[0] * (p[act, 1] - spring[1][act])
            g[:, 2] += spring[0] * (p[act, 2] - spring[2][act])
            Hs[:, 1, 1] += spring[0]
            Hs[:, 2, 2] += spring[0]
        g, Hs = g[:, idx], Hs[:, idx][:, :, idx]
        Hs = Hs + np.eye(len(idx)) * (reach[idx] ** 2 * 1e-4)
        st = -np.linalg.solve(Hs, g[..., None])[..., 0]
        big = np.abs(st * reach[idx]).max(1)
        st *= np.minimum(1.0, 0.05 / np.maximum(big, 1e-12))[:, None]       # 5 cm a round at most
        # half steps until the energy goes down
        t = np.ones(len(act))
        q = p[act].copy()
        slope = (g * st).sum(1)
        todo = np.ones(len(act), bool)
        E2, f2, s2 = E.copy(), f.copy(), s.copy()
        for _h in range(12):
            k = np.flatnonzero(todo)
            if not len(k):
                break
            trial = p[act[k]].copy()
            trial[:, idx] += st[k] * t[k, None]
            e_, f_, s_ = energy(trial, act[k])
            ok = e_ <= E[k] + 1e-4 * t[k] * slope[k] + 1e-15
            kk = k[ok]
            q[kk], E2[kk], f2[kk], s2[kk] = trial[ok], e_[ok], f_[ok], s_[ok]
            todo[kk] = False
            t[k[~ok]] *= 0.5
        p[act] = q
        going = (np.abs(st * t[:, None] * reach[idx]).max(1) > tol) & ~todo
        if not going.any():
            break
        act, E, f, s = act[going], E2[going], f2[going], s2[going]
    return p[:, 0], p[:, 1], p[:, 2]


def _lie(h, X, Y, B, w, lx, ly, f, fixed=(None, None), start=None):
    """``_rest`` without what the set does on a flat floor (``f``). Ground that is one plane needs no search."""
    n = len(h)
    out = np.empty((n, 3))
    J = np.stack([np.ones_like(X), X, Y], 2)
    Jt = J.transpose(0, 2, 1)
    p = np.linalg.solve(np.matmul(Jt, J) + np.eye(3) * 1e-9, np.matmul(Jt, h[..., None]))[..., 0]
    even = np.abs(np.einsum("nmi,ni->nm", J, p) - h).max(1) < 1e-6
    for i, v in enumerate(fixed):
        if v is not None:
            even &= np.abs(p[:, i + 1] - v) < 1e-7
    out[even] = p[even]
    k = np.flatnonzero(~even)
    if len(k):
        got = _rest(h[k], X[k], Y[k], B[k], w, lx[k], ly[k],
                    fixed=tuple(None if v is None else v[k] + f[i + 1] for i, v in enumerate(fixed)),
                    start=None if start is None else start[k] + f)
        out[k] = np.stack(got, 1) - f
    return out[:, 0], out[:, 1], out[:, 2]


# ---------------------------------------------------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------------------------------------------------

def smooth(way, v, sigma: float):
    """``v`` (n, …) smoothed over ``sigma`` metres of ``way`` (even steps), its ends kept in place."""
    v = np.asarray(v, float)
    n = len(way)
    if n < 3 or sigma <= 0.0:
        return v.copy()
    h = (way[-1] - way[0]) / (n - 1)
    r = int(min(math.ceil(3.0 * sigma / max(h, 1e-9)), n - 1))
    if r < 1:
        return v.copy()
    k = np.exp(-0.5 * (np.arange(-r, r + 1) * h / sigma) ** 2)
    k /= k.sum()
    flat = v.reshape(n, -1)
    pad = np.concatenate([2.0 * flat[:1] - flat[1:r + 1][::-1], flat, 2.0 * flat[-1:] - flat[-r - 1:-1][::-1]])
    out = np.stack([np.convolve(pad[:, i], k, "valid") for i in range(flat.shape[1])], 1)
    return out.reshape(v.shape)


def _at(way, grid, v):
    """``v`` (m, …) given on the even ``grid``, read at ``way`` (n,) with a smooth curve (Catmull-Rom)."""
    v = np.asarray(v, float)
    m = len(grid)
    if m == 1:
        return np.repeat(v, len(way), 0)
    h = (grid[-1] - grid[0]) / (m - 1)
    t = np.clip((way - grid[0]) / h, 0.0, m - 1)
    i = np.minimum(t.astype(int), m - 2)
    f = (t - i).reshape((-1,) + (1,) * (v.ndim - 1))
    p, q = v[i], v[i + 1]
    end = (1,) * (v.ndim - 1)
    a = np.where((i > 0).reshape((-1,) + end), v[np.maximum(i - 1, 0)], 2.0 * p - q)
    b = np.where((i + 2 < m).reshape((-1,) + end), v[np.minimum(i + 2, m - 1)], 2.0 * q - p)
    ma, mb = 0.5 * (q - a), 0.5 * (b - p)
    return ((2 * f ** 3 - 3 * f ** 2 + 1) * p + (f ** 3 - 2 * f ** 2 + f) * ma + (3 * f ** 2 - 2 * f ** 3) * q
            + (f ** 3 - f ** 2) * mb)


def _turned(A, C, head):
    """(n, 3, 3): the axes of a plate with slopes ``A`` (ahead) and ``C`` (to the left) at heading ``head``: its x lies
    in the upright plane of the heading."""
    ch, sh = np.cos(head), np.sin(head)
    nx, ny = -(A * ch - C * sh), -(A * sh + C * ch)
    z = np.stack([nx, ny, np.ones_like(nx)], -1)
    z /= np.linalg.norm(z, axis=-1, keepdims=True)
    x = np.stack([ch, sh, A], -1)
    x /= np.linalg.norm(x, axis=-1, keepdims=True)
    return np.stack([x, np.cross(z, x), z], -1)


def _set_axes(tilt, side):
    """(n, 3, 3): a set's axes in the frame's: tilted (front up), then to the side (left up)."""
    ct, st, cs, ss = np.cos(tilt), np.sin(tilt), np.cos(side), np.sin(side)
    x = np.stack([ct, np.zeros_like(ct), st], -1)
    z = np.stack([-st * cs, -ss, ct * cs], -1)
    return np.stack([x, np.cross(z, x), z], -1)


def _angles(R, A, C, head):
    """(tilt, side) of a set whose underside has the slopes A, C, against the frame's axes ``R`` (n, 3, 3)."""
    z = np.einsum("nji,nj->ni", R, _turned(A, C, head)[..., 2])
    return np.arctan2(-z[:, 0], z[:, 2]), np.arcsin(np.clip(-z[:, 1], -1.0, 1.0))


def _slopes(R, tilt, side, head):
    """The slopes (ahead, left) of a set turned so against the frame."""
    z = np.einsum("nij,nj->ni", R, _set_axes(tilt, side)[..., 2])
    gx, gy = -z[:, 0] / z[:, 2], -z[:, 1] / z[:, 2]
    ch, sh = np.cos(head), np.sin(head)
    return gx * ch + gy * sh, -gx * sh + gy * ch


# ---------------------------------------------------------------------------------------------------------------------
# the frame on its pivots
# ---------------------------------------------------------------------------------------------------------------------

def _frame_plane(q, X, Y, A0, C0):
    """The plane z = c + A·X + C·Y nearest to the pivots' heights ``q`` (n, sets): a set far below it pulls no harder
    than one ``HUBER`` below (it hangs), one far above pushes harder. (A0, C0): the sets' own mean slopes – they decide
    where the pivots do not (two sets, pivots in one line)."""
    n, k = q.shape
    J = np.stack([np.ones_like(X), X, Y], 2)
    r2 = np.maximum((X ** 2 + Y ** 2).mean(1), 0.25)
    p = np.stack([q.mean(1), A0, C0], 1)
    P0 = np.stack([np.zeros(n), A0, C0], 1)
    reg = np.zeros((n, 3))
    reg[:, 1] = reg[:, 2] = PULL * r2 * k

    def energy(p):
        s = q - np.einsum("nmi,ni->nm", J, p)
        e = np.where(s < -HUBER, HUBER * (-s - 0.5 * HUBER), 0.5 * s * s + 2.0 * np.maximum(s - HUBER, 0.0) ** 2)
        return e.sum(1) + 0.5 * (reg * (p - P0) ** 2).sum(1), s

    E, s = energy(p)
    for _it in range(40):
        f = np.where(s < -HUBER, -HUBER, s + 4.0 * np.maximum(s - HUBER, 0.0))
        w = np.where(s < -HUBER, 1e-6, np.where(s > HUBER, 5.0, 1.0))
        g = -np.einsum("nm,nmi->ni", f, J) + reg * (p - P0)
        H = np.einsum("nm,nmi,nmj->nij", w, J, J)
        H[:, range(3), range(3)] += reg + 1e-9
        d = -np.linalg.solve(H, g[..., None])[..., 0]
        t = np.ones(n)
        slope = (g * d).sum(1)
        for _h in range(20):
            E2, s2 = energy(p + d * t[:, None])
            bad = E2 > E + 1e-4 * t * slope + 1e-15
            if not bad.any():
                break
            t = np.where(bad, t * 0.5, t)
        t = np.where(E2 > E + 1e-15, 0.0, t)
        p = p + d * t[:, None]
        E, s = energy(p)
        if np.abs(d * t[:, None]).max(initial=0.0) < 1e-9:
            break
    return p[:, 0], p[:, 1], p[:, 2]


# ---------------------------------------------------------------------------------------------------------------------
# the ride
# ---------------------------------------------------------------------------------------------------------------------

def way_of(xy, head, radius: float):
    """(n,) metres of way at each frame: driven + turned (at ``radius``)."""
    d = np.linalg.norm(np.diff(xy, axis=0), axis=1) + np.abs(np.diff(head)) * radius
    return np.concatenate([[0.0], np.cumsum(d)])


def ride(m: Machine, xy, head, ground, z0=None, tell=None) -> Ride:
    """``xy`` (n, 2) and ``head`` (n,; radians, 0 = +x, not wrapped) = the way of the machine's origin per frame;
    ``ground(xy (n, m, 2), z (n,))`` -> heights (a ``Raster``); ``z0``: about how high the ground is per frame."""
    whole = m
    if m.fixed:
        m = _as_one(m)
    xy, head = np.asarray(xy, float).reshape(-1, 2), np.asarray(head, float)
    n = len(xy)
    head = np.unwrap(head)
    feet = [footprint(s) for s in m.sets]
    allp = np.concatenate([f[0] for f in feet])
    radius = float(np.linalg.norm(allp[:, :2], axis=1).max())
    way = way_of(xy, head, radius)
    total = float(way[-1])
    g_n = 1 if total < 1e-9 else int(min(max(math.ceil(total / STEP), 1), MOST_STEPS)) + 1
    grid = np.linspace(0.0, total, g_n)
    # (np.interp wants a rising way: frames that stand still are left out)
    keep = np.concatenate([[True], np.diff(way) > 0.0])
    gx = np.stack([np.interp(grid, way[keep], xy[keep, i]) for i in (0, 1)], 1)
    gh = np.interp(grid, way[keep], head[keep])
    gz = np.zeros(g_n) if z0 is None else np.interp(grid, way[keep], np.asarray(z0, float)[keep])
    out = _on_grid(m, feet, grid, gx, gh, gz, ground, tell)
    # back to the frames
    cF, AF, CF = (_at(way, grid, v) for v in out["frame"])
    if m.level:
        AF, CF = np.zeros(n), np.zeros(n)
    R = _turned(AF, CF, head)
    place = np.zeros((n, 4, 4))
    place[:, :3, :3], place[:, :2, 3], place[:, 2, 3], place[:, 3, 3] = R, xy, cF, 1.0
    m = whole
    S = len(m.sets)
    lim_s = m.stroke
    tilt, side, slide, gap = (np.zeros((n, S)) for _ in range(4))
    for i, s in enumerate(m.sets if not m.fixed else ()):
        A, C = _at(way, grid, out["A"][:, i]), _at(way, grid, out["C"][:, i])
        t, sd = _angles(R, A, C, head)
        tilt[:, i] = np.clip(t, -s.down, s.up)
        side[:, i] = np.clip(sd, -s.side, s.side)
        slide[:, i] = np.clip(_at(way, grid, out["slide"][:, i]), -lim_s, lim_s)
        gap[:, i] = np.maximum(_at(way, grid, out["gap"][:, i]), 0.0)
    r = Ride(place, tilt, side, slide, runs(m, place, tilt, side, slide), gap)
    r.off = _hanging(m, r, ground)
    r.ends = ends(m, r)
    return r


def _as_one(m: Machine) -> Machine:
    """A machine without pivots as one set of all its tracks, loaded at their middle (or where the sets' pivots say)."""
    tracks = [t for s in m.sets for t in s.tracks]
    p = np.mean([s.pivot for s in m.sets], axis=0)
    wide = math.radians(60.0)
    return Machine([Set(tuple(float(v) for v in p), tracks, wide, wide, wide, ONE)], False, 0.0, True)


def _hanging(m, r, ground):
    """(n, sets): how far the ground is below a set's highest track, on the ground as it is – what is left when all is done."""
    n = len(r.place)
    fr = np.unique(np.linspace(0, n - 1, min(n, max(n // 3, 200))).round().astype(int))
    out = np.zeros((n, len(m.sets)))
    for i, rows in enumerate(stands(m, r, ground, fr, bridge=False)):
        low = np.stack([np.clip(q.min(1), 0.0, 5.0) for q in rows], 1).max(1)
        out[:, i] = np.interp(np.arange(n), fr, low)
    return out


def _before(grid, v, reach: float):
    """The highest ``v`` within ``reach`` metres of way, smoothed: what is to come is there in time."""
    n = len(grid)
    out = np.array(v, float)
    k = max(1, int(round(reach / max(grid[1] - grid[0], 1e-9)))) if n > 1 else 0
    for d in range(1, min(k, n - 1) + 1):
        out[d:] = np.maximum(out[d:], v[:-d])
        out[:-d] = np.maximum(out[:-d], v[d:])
    return smooth(grid, out, 0.3 * reach)


def _no_jump(grid, v, rate=1.5):
    """``v`` raised where it goes up or down faster than ``rate`` metres per metre of way (one number, or one per sample)."""
    w = rate * (grid - grid[0]) if np.ndim(rate) == 0 else np.concatenate([[0.0], np.cumsum(rate[1:] * np.diff(grid))])
    return np.maximum(np.maximum.accumulate(v + w) - w, np.maximum.accumulate((v - w)[::-1])[::-1] + w)


def _in_time(grid, h, z):
    """The heights ``h`` (n, points) under a machine without pivots, each going up and down no faster than ``CLIMB`` along the
    way: the nose is up when it meets a stone while the tail still stands – nothing lifts the machine as a whole."""
    out = _no_jump(grid[:, None], h, CLIMB)
    return np.where((h < AIR / 2) & (out < z[:, None] - 1.0), h, out)


def _calm(grid, v, rate=1.0):
    """``v`` with no change faster than ``rate`` per metre of way: the middle between the nearest curves above and below."""
    return 0.5 * (_no_jump(grid, v, rate) - _no_jump(grid, -v, rate))


def _lift(m, rows, grid, xy, head, ground, frame, A, C, slide, gap, moves, shares):
    """The last look: where a set still cuts into a sharp edge (the smoothed tilt, a wall) it is lifted out of it – a machine
    without pivots as a whole."""
    cF, AF, CF = frame
    R = _turned(AF, CF, head)
    for i, s in enumerate(m.sets):
        piv = np.asarray(s.pivot, float)
        for _round in range(4):
            t, sd = _angles(R, A[:, i], C[:, i], head)
            Rs = np.einsum("nij,njk->nik", R, _set_axes(np.clip(t, -s.down, s.up), np.clip(sd, -s.side, s.side)))
            at = np.einsum("nij,nj->ni", R, piv[None] + np.stack([0.0 * cF, 0.0 * cF, slide[:, i]], 1))
            h = _read(s, rows[i], ground, xy, at, Rs, cF, A[:, i], moves[i], shares[i])
            pts = footprint(s)[0]
            sunk = (h - (cF + at[:, 2])[:, None] - np.einsum("nj,mj->nm", Rs[:, 2], pts - piv))
            a, tops = 0, []
            for g in rows[i]:                                   # (a steep face counts by its run, not by its height)
                q = sunk[:, a:a + (len(g.at) - 2 * g.more) * g.at.shape[1]].reshape(len(grid), -1, g.at.shape[1])
                a += q.shape[1] * q.shape[2]
                tops.append(np.where(moves[i], q.max((1, 2)),
                                     np.minimum(np.minimum(q[:, 1:-1], q[:, 2:]), q[:, :-2]).max((1, 2))))
            sunk = np.max(tops, 0)
            need = np.maximum(sunk - 0.008, 0.0)
            if need.max() < 0.004:
                break
            if m.fixed:
                cF += _before(grid, need, 0.10)
                continue
            up = np.minimum(_before(grid, need, 0.10), np.maximum(m.stroke - slide[:, i], 0.0))
            slide[:, i] += up
            gap[:, i] += np.where(gap[:, i] > 1e-6, up, 0.0)
        if m.fixed:
            cF[:] = _no_jump(grid, cF, 0.8)
            continue
        slow = _no_jump(grid, slide[:, i])                          # over an edge it goes down, it does not drop
        gap[:, i] += np.where(gap[:, i] > 1e-6, slow - slide[:, i], 0.0)
        slide[:, i] = slow


def _tipping(m, grid, rest):
    """rad per metre of way: how fast a set may turn. A machine without pivots tips over the top of a stone (its ``rest``
    (n, 3) jumps from one side to the other there) slowly: in about a third of its length."""
    if not m.fixed or len(grid) < 2:
        return 1.0
    x = np.concatenate([np.asarray(t.shape, float)[:, 0] for t in m.sets[0].tracks])
    long = max(float(np.ptp(x)), 0.1)
    slow = min(max(3.6 / long ** 2, 0.35), 1.0)
    jump = np.abs(np.diff(rest[:, 1:], axis=0)).max(1) > 0.07
    near = _before(grid, np.concatenate([[0.0], jump.astype(float)]), 0.25 * long)
    return 1.0 + (slow - 1.0) * np.clip(near, 0.0, 1.0)


def _shares(s, rows, h, X, Y, B, c, a, b, was, grid):
    """Per track (n,): the share of its slack each stone may take. Many stones at once: each lifts the shoes less."""
    out, k0 = [], 0
    for t, g, old in zip(s.tracks, rows, was):
        kk, nr = len(g.at) - 2 * g.more, g.at.shape[1]
        e = slice(k0, k0 + kk * nr)
        k0 += kk * nr
        if t.chain is None:
            out.append(old)
            continue
        x = g.at[g.more:g.more + kk, 0, 0]
        give = t.chain.give(x)
        up = h[:, e] - (c[:, None] + a[:, None] * X[:, e] + b[:, None] * Y[:, e] + B[:, e])
        up = np.clip(up.reshape(len(h), kk, nr).max(2) + give * np.sqrt(old[:, None]), 0.0, give * np.sqrt(old[:, None]))
        need = t.chain.need(x, up)
        new = np.clip(old * 0.9 * t.chain.slack / np.maximum(need, 1e-9), 0.05, 1.0)
        out.append(np.clip(smooth(grid, np.minimum(new, 1.0), 0.05), 0.05, 1.0))
    return out


def _aside(s, xy, head):
    """(n,): the set comes sideways there (a tight bend, a turn on the spot)."""
    if len(xy) < 2:
        return np.zeros(len(xy), bool)
    ch, sh = np.cos(head), np.sin(head)
    d = np.gradient(xy + np.stack([ch * s.pivot[0] - sh * s.pivot[1], sh * s.pivot[0] + ch * s.pivot[1]], 1), axis=0)
    return np.abs(-d[:, 0] * sh + d[:, 1] * ch) > 0.2 * np.linalg.norm(d, axis=1) + 1e-9


def _on_grid(m, feet, grid, xy, head, z, ground, tell=None) -> dict:
    n, S = len(grid), len(m.sets)
    ch, sh = np.cos(head), np.sin(head)
    cF, AF, CF = z.copy(), np.zeros(n), np.zeros(n)
    A, C = np.zeros((n, S)), np.zeros((n, S))
    A0, C0 = np.zeros((n, S)), np.zeros((n, S))                 # the sets' slopes with nothing but the ground
    rows = [[_ground_rows(t) for t in s.tracks] for s in m.sets]
    slide, gap, c = np.zeros((n, S)), np.zeros((n, S)), np.zeros((n, S))
    moves = [_aside(s, xy, head) for s in m.sets]
    big = max(float(np.linalg.norm(f[0][:, :2], axis=1).max()) for f in feet)
    flats, loads = [], []
    for s, (pts, w) in zip(m.sets, feet):               # what the set does on a flat floor is its zero
        X, Y = pts[None, :, 0] - s.pivot[0], pts[None, :, 1] - s.pivot[1]
        lx, ly = _load_at(pts, s.pivot)
        loads.append((lx - s.pivot[0], ly - s.pivot[1]))
        flats.append(np.array([float(v[0]) for v in _rest(np.zeros((1, len(pts))), X, Y, pts[None, :, 2], w,
                                                 np.array([loads[-1][0]]), np.array([loads[-1][1]]))]))

    def seat(i, a, b):
        """Set ``i`` at the slopes a, b in place of its own: as low as the ground lets it."""
        s, f, (h, X, Y, B, w) = m.sets[i], flats[i], keep[i]
        k = np.flatnonzero(np.abs(a - A[:, i]) + np.abs(b - C[:, i]) > 1e-7)
        if not len(k):
            return
        A[k, i], C[k, i] = a[k], b[k]
        cc = _lie(h[k], X[k], Y[k], B[k], w, np.full(len(k), loads[i][0]), np.full(len(k), loads[i][1]), f,
                  fixed=(a[k], b[k]))[0]
        qq = np.maximum(cc, AIR) + s.pivot[2] * (np.sqrt(1.0 + a[k] ** 2 + b[k] ** 2) - up[k])
        full = (qq - (cF[k] + AF[k] * X_[k, i] + CF[k] * Y_[k, i])) / up[k]
        slide[k, i] = np.maximum(full, -m.stroke)
        gap[k, i] = (slide[k, i] - full) * up[k]

    shares = [[np.ones(n) for _t in s.tracks] for s in m.sets]
    rests = [None] * S                                      # each set's rest in the pass before: the next starts there
    for ps in range(PASSES):
        was = cF, AF, CF
        R = _turned(AF, CF, head)
        q, X_, Y_ = np.zeros((n, S)), np.zeros((n, S)), np.zeros((n, S))
        keep = []
        for i, (s, (pts, w)) in enumerate(zip(m.sets, feet)):
            tl, sd = _angles(R, A[:, i], C[:, i], head)
            Rs = np.einsum("nij,njk->nik", R, _set_axes(tl, sd))
            at = np.einsum("nij,nj->ni", R, np.stack([np.full(n, s.pivot[0]), np.full(n, s.pivot[1]),
                                                      s.pivot[2] + slide[:, i]], 1))        # pivot from the origin
            rel = np.einsum("nij,mj->nmi", Rs, pts - np.asarray(s.pivot, float))              # points from the pivot
            h = _read(s, rows[i], ground, xy, at, Rs, cF, A[:, i], moves[i], shares[i])
            if m.fixed:
                h = _in_time(grid, h, cF + at[:, 2])
            X = rel[..., 0] * ch[:, None] + rel[..., 1] * sh[:, None]
            Y = -rel[..., 0] * sh[:, None] + rel[..., 1] * ch[:, None]
            up = np.sqrt(1.0 + A[:, i] ** 2 + C[:, i] ** 2)
            B = pts[None, :, 2] * up[:, None]                                              # the raised ends
            lx, ly = np.full(n, loads[i][0]), np.full(n, loads[i][1])
            f = flats[i]
            reach = float(np.ptp(pts[:, 0]))
            sigma = max(0.08, 0.04 * reach)
            none = h.max(1) < AIR / 2                                                      # nothing under it at all
            begin = rests[i] if rests[i] is not None and not none.any() and rests[i][:, 0].min() > AIR / 2 else None
            rests[i] = np.stack(_lie(h, X, Y, B, w, lx, ly, f, start=begin), 1)
            _c, a, b = rests[i].T
            if ps < 3 and any(t.chain is not None for t in s.tracks):
                shares[i] = _shares(s, rows[i], h, X, Y, B, _c, a, b, shares[i], grid)
            a, b = np.where(none, AF, a), np.where(none, CF, b)
            A0[:, i], C0[:, i] = a, b
            raw = smooth(grid, a, 0.03), smooth(grid, b, 0.03)
            a, b = smooth(grid, a, sigma), smooth(grid, b, sigma)
            # a nose that meets a step turns the set at once: where the smoothed tilt would lift it, less of it
            lift = _lie(h, X, Y, B, w, lx, ly, f, fixed=(a, b))[0] - _c
            e = np.clip((_before(grid, np.where(none, 0.0, lift), 0.05) - 0.010) / 0.015, 0.0, 1.0)
            a, b = a + (raw[0] - a) * e, b + (raw[1] - b) * e
            t, sd = _angles(R, a, b, head)
            t, sd = np.clip(t, -s.down, s.up), np.clip(sd, -s.side, s.side)
            a, b = _slopes(R, t, sd, head)
            cc, _a, _b = _lie(h, X, Y, B, w, lx, ly, f, fixed=(a, b))
            up = np.sqrt(1.0 + a * a + b * b)
            c[:, i], A[:, i], C[:, i] = cc, a, b
            upF = np.sqrt(1.0 + AF ** 2 + CF ** 2)
            q[:, i] = cc + s.pivot[2] * (up - upF)
            X_[:, i] = at[:, 0] * ch + at[:, 1] * sh
            Y_[:, i] = -at[:, 0] * sh + at[:, 1] * ch
            keep.append((h, X, Y, B, w))
        if m.fixed:                                             # the frame is the set
            AF, CF = A[:, 0].copy(), C[:, 0].copy()
            held = c[:, 0] > AIR / 2                            # no ground under any track: it keeps its height
            here = np.arange(n)
            cc = np.where(held, c[:, 0], np.interp(here, here[held], c[held, 0])) if held.any() else z
            cF = cc - AF * X_[:, 0] - CF * Y_[:, 0]
            if tell is not None:
                tell((ps + 1) / PASSES)
            if ps > 1 and max(np.abs(a - b).max() * f for a, b, f in zip(was, (cF, AF, CF), (1.0, big, big))) < SETTLED:
                break
            continue
        soft = max(0.08, 0.04 * float(np.ptp(np.concatenate([f[0][:, 0] for f in feet]))))
        low = q < AIR / 2                                                                  # over nothing: it hangs
        if low.any():
            top = np.where(low, -np.inf, q).max(1)
            stood = np.isfinite(top)                                # no ground under any set: it keeps its height
            here = np.arange(n)
            top = np.where(stood, top, np.interp(here, here[stood], cF[stood] + 0.0) if stood.any() else z)
            q = np.where(low, np.where(stood[:, None], np.maximum(q, top[:, None] - 10.0 * max(m.stroke, 0.1)), top[:, None]), q)
        if m.level:
            cF = np.maximum(np.clip(q.mean(1), None, q.min(1) + m.stroke), q.max(1) - m.stroke)
            cF = np.maximum(smooth(grid, cF, soft), q.max(1) - m.stroke)
            AF, CF = np.zeros(n), np.zeros(n)
        else:
            cF, AF, CF = _frame_plane(q, X_, Y_, A0.mean(1), C0.mean(1))
            cF, AF, CF = (smooth(grid, v, soft) for v in (cF, AF, CF))
            over = (q - (cF[:, None] + AF[:, None] * X_ + CF[:, None] * Y_)).max(1) \
                - m.stroke * np.sqrt(1.0 + AF ** 2 + CF ** 2)
            cF = cF + np.maximum(over, 0.0)                     # never a set pushed into the ground
        up = np.sqrt(1.0 + AF ** 2 + CF ** 2)
        full = (q - (cF[:, None] + AF[:, None] * X_ + CF[:, None] * Y_)) / up[:, None]
        slide = np.maximum(full, -m.stroke)
        gap = (slide - full) * up[:, None]
        # a hanging set: held by the frame at the pivot, it turns back to the frame unless the ground holds it
        R = _turned(AF, CF, head)
        for i, s in enumerate(m.sets):
            k = np.flatnonzero(gap[:, i] > 1e-6)
            h, X, Y, B, w = keep[i]
            f = flats[i]
            if not len(k):                                      # the frame leans another way now: is it still in reach
                t, sd = _angles(R, A[:, i], C[:, i], head)
                a, b = _slopes(R, np.clip(t, -s.down, s.up), np.clip(sd, -s.side, s.side), head)
                seat(i, a, b)
                continue
            hold = c[k, i] + gap[k, i] + f[0]
            _c, a, b = _rest(h[k], X[k], Y[k], B[k], w, np.zeros(len(k)), np.zeros(len(k)), c_fixed=hold,
                             spring=(3e-4, AF[k], CF[k]))
            t, sd = _angles(R[k], a, b, head[k])
            t, sd = np.clip(t, -s.down, s.up), np.clip(sd, -s.side, s.side)
            a, b = _slopes(R[k], t, sd, head[k])
            e = np.clip(gap[k, i] / 0.05, 0.0, 1.0)             # from resting to hanging without a jump
            e = e * e * (3.0 - 2.0 * e)
            A[k, i] += (a - A[k, i]) * e
            C[k, i] += (b - C[k, i]) * e
            A[:, i], C[:, i] = smooth(grid, A[:, i], 0.08), smooth(grid, C[:, i], 0.08)
            t, sd = _angles(R, A[:, i], C[:, i], head)          # and what holds it now: a wall it comes up against
            A[:, i], C[:, i] = _slopes(R, np.clip(t, -s.down, s.up), np.clip(sd, -s.side, s.side), head)
            lx, ly = np.full(n, loads[i][0]), np.full(n, loads[i][1])
            cc, _a, _b = _lie(h, X, Y, B, w, lx, ly, f, fixed=(A[:, i], C[:, i]))
            cc = np.maximum(cc, AIR)
            qq = cc + s.pivot[2] * (np.sqrt(1.0 + A[:, i] ** 2 + C[:, i] ** 2) - up)
            full = (qq - (cF + AF * X_[:, i] + CF * Y_[:, i])) / up
            slide[:, i] = np.maximum(full, -m.stroke)
            early = _before(grid, slide[:, i], 0.20)            # lifted a little before it meets a wall
            hang = slide[:, i] - full > 1e-6
            slide[hang, i] = np.maximum(slide[hang, i], early[hang])
            gap[:, i] = (slide[:, i] - full) * up
        if tell is not None:
            tell((ps + 1) / PASSES)
        if ps > 1 and max(np.abs(a - b).max() * f for a, b, f in zip(was, (cF, AF, CF), (1.0, big, big))) < SETTLED:
            break
    rate = _tipping(m, grid, rests[0])
    for i in range(S):                                      # over an edge a set tips, it does not snap
        a, b = _calm(grid, A[:, i], rate), _calm(grid, C[:, i], rate)
        if m.fixed:
            h, X, Y, B, w = keep[0]
            a, b = smooth(grid, a, 0.08), smooth(grid, b, 0.08)
            cc = _lie(h, X, Y, B, w, np.full(n, loads[0][0]), np.full(n, loads[0][1]), flats[0], fixed=(a, b))[0]
            cF = np.where(c[:, 0] > AIR / 2, cc, cF + AF * X_[:, 0] + CF * Y_[:, 0]) - a * X_[:, 0] - b * Y_[:, 0]
            AF, CF = a, b
            A[:, 0], C[:, 0] = a, b
            break
        seat(i, a, b)
    _lift(m, rows, grid, xy, head, ground, (cF, AF, CF), A, C, slide, gap, moves, shares)
    return {"frame": (cF, AF, CF), "A": A, "C": C, "slide": slide, "gap": gap}


def runs(m: Machine, place, tilt, side, slide) -> list:
    """Per set (n, tracks): metres each track has run at each frame – the way of its own foot point along itself."""
    out = []
    R, T = place[:, :3, :3], place[:, :3, 3]
    for i, s in enumerate(m.sets):
        Rs = np.einsum("nij,njk->nik", R, _set_axes(tilt[:, i], side[:, i]))
        piv = np.asarray(s.pivot, float)
        at = T + np.einsum("nij,nj->ni", R, piv[None, :] + np.stack([0 * tilt[:, i], 0 * tilt[:, i], slide[:, i]], 1))
        x = Rs[:, :, 0]
        mid = x[1:] + x[:-1]
        mid /= np.linalg.norm(mid, axis=1, keepdims=True)
        turn = np.arctan2(x[1:, 1] * x[:-1, 0] - x[1:, 0] * x[:-1, 1], x[1:, 0] * x[:-1, 0] + x[1:, 1] * x[:-1, 1])
        half = 0.5 * turn
        arc = np.where(np.abs(half) < 1e-6, 1.0, half / np.where(np.abs(half) < 1e-6, 1.0, np.sin(half)))
        one = np.zeros((len(place), len(s.tracks)))
        for j, t in enumerate(s.tracks):
            P = at + np.einsum("nij,j->ni", Rs, np.array([piv[0], t.y, 0.0]) - piv)
            one[1:, j] = np.cumsum((np.diff(P, axis=0) * mid).sum(1) * arc)
        out.append(one)
    return out


def _wide(on, k: int):
    return np.convolve(on.astype(float), np.ones(2 * k + 1), "same")[:len(on)] > 0.5


def _sideways(Z, fr, cell, most):
    """Heights ``Z`` (n, G; of the world) of places on the ground, ``cell`` (n,): which one is the first in each frame ``fr``.
    What a track slides over sideways comes in and leaves by ``most`` (n, G) a frame, in place of being there at once."""
    n, G = Z.shape
    out = Z.copy()
    for order in (range(1, n), range(n - 2, -1, -1)):
        d = 1 if order.step > 0 else -1
        for i in order:
            j = i - d
            if abs(fr[i] - fr[j]) != 1:
                continue
            k = int(cell[i] - cell[j])                              # place g of i = place g + k of j
            a, b = max(0, -k), min(G, G - k)
            if b > a:
                np.maximum(out[i, a:b], out[j, a + k:b + k] - most[max(i, j), a:b], out=out[i, a:b])
    return out


def profiles(m: Machine, r: Ride, ground, frames=None) -> list:
    """Per set, per track: (rough (n,), x0 (k,), H (k, G), step) – how high the ground stands under a track at x0 + i * step, in the
    set's own upright plane as drawn, the highest place across a shoe; H only for the ``k`` rough frames (the others lie on one
    even slope). None for a track without a chain."""
    fr = np.arange(len(r.place)) if frames is None else np.asarray(frames)
    out, every = [], ground
    R, T = r.place[fr][:, :3, :3], r.place[fr][:, :3, 3]
    for i, s in enumerate(m.sets):
        Rs = np.einsum("nij,njk->nik", R, _set_axes(r.tilt[fr, i], r.side[fr, i]))
        piv = np.asarray(s.pivot, float)
        up = np.zeros((len(fr), 3))
        up[:, 2] = r.slide[fr, i]
        at = np.einsum("nij,nj->ni", R, piv + up)
        one = []
        for t in s.tracks:
            if t.chain is None:
                one.append(None)
                continue
            ground = every if t.ground is None else t.ground
            pts, k, rows, _u, _flat = _track_points(t)
            P = T[:, None, :2] + at[:, None, :2] + np.einsum("nij,mj->nmi", Rs[:, :2], pts - piv)
            h = ground(P, T[:, 2])
            off = (T + at)[:, None, 2] + np.einsum("nj,mj->nm", Rs[:, 2], pts - piv) - h
            flat = pts[:, 2] < pts[:, 2].min() + 1e-3                       # (not on it: it hangs there)
            rough = _rough(h.reshape(len(fr), k, rows), P, ground) | (np.abs(off[:, flat]).max(1) > BENT)
            a, b = sorted((t.chain.at(t.chain.low[0])[0], t.chain.at(t.chain.low[1])[0]))
            step = FINE
            x = a - t.chain.pitch + step * np.arange(int(math.ceil((b - a + 2.0 * t.chain.pitch) / step)) + 2)
            v = np.linspace(-t.half, t.half, max(3, int(math.ceil(2.0 * t.half / (1.5 * FINE))) + 1))
            low = float(t.chain.at(0.5 * (t.chain.low[0] + t.chain.low[1]))[1] - t.chain.out)
            # the places looked at stay where they are on the ground while the track drives on: an edge is the same edge in
            # every picture. ``along``: metres driven, ``aside``: how far each place went sideways since the frame before
            mid = np.array([0.5 * (a + b), t.y, low]) - piv
            c = (T + at)[:, :2] + np.einsum("nij,j->ni", Rs[:, :2], mid)
            f = Rs[:, :2, 0] / np.linalg.norm(Rs[:, :2, 0], axis=1)[:, None]
            dc, turn = np.diff(c, axis=0, prepend=c[:1]), np.diff(np.unwrap(np.arctan2(f[:, 1], f[:, 0])), prepend=0.0)
            turn[0] = 0.0
            along = np.cumsum((dc * f).sum(1))
            cell = np.floor(along / step + 1e-9).astype(np.int64)
            x0 = x[0] - (along - cell * step)
            aside = np.abs((f[:, 0] * dc[:, 1] - f[:, 1] * dc[:, 0])[:, None] + turn[:, None] * (x[None] - 0.5 * (a + b)))
            slips = aside.max(1) > 5e-4
            if slips.any():
                near = np.convolve((rough & _wide(slips, SIDEWAYS)).astype(float), np.ones(2 * SIDEWAYS + 1), "same") > 0.5
                rough = rough | near[:len(rough)]
            Q = np.stack([np.repeat(x - x[0], len(v)), np.tile(t.y + v, len(x)), np.full(len(x) * len(v), low)], 1)
            Q -= np.array([0.0, piv[1], piv[2]])
            which = np.flatnonzero(rough)
            H = np.empty((len(which), len(x)))
            fine = getattr(ground, "fine", ground)
            for c0 in range(0, len(which), 128):
                e = which[c0:c0 + 128]
                q = np.einsum("nij,mj->nmi", Rs[e], Q) + (T[e] + at[e] + Rs[e, :, 0] * (x0[e] - piv[0])[:, None])[:, None]
                g = fine(q[..., :2], T[e, 2])
                H[c0:c0 + 128] = np.where(g > AIR / 2, g - q[..., 2], AIR).reshape(len(e), len(x), len(v)).max(2)
            if slips.any():
                up = (T + at)[which, 2, None] + Rs[which, 2, 0][:, None] * (x0[which, None] + x - x[0] - piv[0])
                H = _sideways(H + up, which, cell[which], SIDE * aside[which] + np.linalg.norm(dc[which], axis=1)[:, None]) - up
            H = low + np.where(H > AIR / 2, H * Rs[which, 2, 2][:, None], AIR)
            one.append((rough, x0[which], H, step))
        out.append(one)
    return out


def stands(m: Machine, r: Ride, ground, frames=None, bridge: bool = True) -> list:
    """For tests and the check: per set, per track (n, k) metres each footprint point stands above the ground (− = sunk
    in); ``bridge``: a hollow shorter than the track counts as filled."""
    fr = np.arange(len(r.place)) if frames is None else np.asarray(frames)
    out = []
    R, T = r.place[fr][:, :3, :3], r.place[fr][:, :3, 3]
    head = np.arctan2(R[:, 1, 0], R[:, 0, 0])
    for i, s in enumerate(m.sets):
        Rs = np.einsum("nij,njk->nik", R, _set_axes(r.tilt[fr, i], r.side[fr, i]))
        piv = np.asarray(s.pivot, float)
        up = np.zeros((len(fr), 3))
        up[:, 2] = r.slide[fr, i]
        at = np.einsum("nij,nj->ni", R, piv + up)
        lean = _slopes(R, r.tilt[fr, i], r.side[fr, i], head)[0]
        one = []
        for t in s.tracks:
            pts = _track_points(t)[0]
            z = (T + at)[:, None, 2] + np.einsum("nj,mj->nm", Rs[:, 2], pts - piv)
            if bridge:
                h = _read(s, [_ground_rows(t)], ground, T[:, :2], at, Rs, T[:, 2], lean)
            else:
                rel = np.einsum("nij,mj->nmi", Rs[:, :2], pts - piv)
                h = (ground if t.ground is None else t.ground)(T[:, None, :2] + at[:, None, :2] + rel, T[:, 2])
            one.append(z - h)
        out.append(one)
    return out


def ends(m: Machine, r: Ride) -> list:
    """What came to its end: ("tilt" | "side" | "slide" | "air" | "hangs" (one of its tracks), set index, first frame, last frame, the most), one per stretch."""
    out = []
    for i, s in enumerate(m.sets):
        rows = (("tilt", (r.tilt[:, i] >= s.up - NEAR_END) & (s.up > 0) | (r.tilt[:, i] <= -s.down + NEAR_END) & (s.down > 0),
                 np.degrees(np.abs(r.tilt[:, i]))),
                ("side", (np.abs(r.side[:, i]) >= s.side - NEAR_END) & (s.side > 0), np.degrees(np.abs(r.side[:, i]))),
                ("air", r.gap[:, i] > 0.005, r.gap[:, i]),
                ("slide", (np.abs(r.slide[:, i]) >= m.stroke - 1e-4) & (r.gap[:, i] <= 0.005) & (m.stroke > 0.0),
                 np.abs(r.slide[:, i])),
                ("hangs", (r.off[:, i] > HANGS) & (r.gap[:, i] <= 0.005), r.off[:, i]))
        for what, hit, size in rows:
            k = np.flatnonzero(hit)
            if len(k):                                          # stretches: two less than NEAR frames apart are one
                for g in np.split(k, np.flatnonzero(np.diff(k) > NEAR) + 1):
                    if what == "hangs" and len(g) < 4 and size[g].max() < 2 * HANGS:
                        continue                                # (a nose going over a kerb)
                    out.append((what, i, int(g[0]), int(g[-1]), float(size[g].max())))
    return out
