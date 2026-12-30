"""What the look of moving water needs beside the solver's own picture (task 0862c), NumPy only, no Blender:

* ``shore`` = 0 at the window's border … 1 further in: foam and mud thin out before they reach it, never end in a line.
* ``edge`` = the white edge where water piles up against a thing or falls away behind it.
* ``Stirs`` = the soil a thing that goes over the bed whirls up (``Film(cloud=)``): only where it stands in the bed, by the
  metres it goes, more in mud than in gravel, none on rock.
* ``Skin`` = a thing's own surface round the water, cut small; ``Wet`` = how high the water stood round it picture by
  picture, and from that how wet every point of the skin is now. The same whether a film is played or jumped into.

It looks right, it is no calculation."""

from __future__ import annotations

import math

import numpy as np

F = np.float32
DOWN = 4.0              # m: the same where the river flows out of the window: a wake runs out into the river's own water
WIDE = 2.0              # m: over this width foam and mud thin out towards the window's border
SOIL = {"grass": 1.0, "sand": 1.0, "mud": 1.8, "gravel": 0.35, "snow": 0.3}      # (grass under a river is its silt)
STIRRED = 2.2          # kg/m2 for every metre a thing goes over a cell of sand
SLOWEST = 0.05          # m/s: slower stirs up nothing
DEEP, DRIES = 0.5, 0.025      # m, m/s: a wet part dries from the top down, so fast; what was deeper under dries as if DEEP
ROUND = 48              # directions round a thing in which the water's height is kept
FINE = 0.22             # m: the skin's triangles are cut until no edge is longer …
MOST = 24000            # … or there are this many
ABOVE, BELOW = 0.55, 0.45      # m of skin over and under the still water


def _smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def shore(p) -> np.ndarray:
    """Per corner of the patch's cells (ny + 1, nx + 1). The sea runs to and fro: it leaves over no side of its window."""
    runs = getattr(p, "sea", None) is None
    flows = (-p.u0c[:, 0] * p.h0[:, 0], p.u0c[:, -1] * p.h0[:, -1], -p.v0c[0] * p.h0[0], p.v0c[-1] * p.h0[-1])     # out
    out = []
    for n, qs in ((p.nx, flows[:2]), (p.ny, flows[2:])):
        x = np.arange(n + 1) * p.dx
        lo, hi = (min(DOWN if runs and float(q.mean()) > 0.02 else WIDE, 0.25 * n * p.dx) for q in qs)
        out.append(_smooth(np.minimum(x / lo, (x[-1] - x) / hi)))
    a, b = out
    return (b[:, None] * a[None]).astype(F)


def _grow(A):
    """The largest of A and its neighbours."""
    B = np.pad(A, 1)
    return np.maximum.reduce([B[1:-1, 1:-1], B[:-2, 1:-1], B[2:, 1:-1], B[1:-1, :-2], B[1:-1, 2:]])


def edge(p, pic) -> np.ndarray:
    """0 … 1 per corner: water that stands higher or lower against a thing than round about breaks there."""
    out = np.zeros((p.ny + 1, p.nx + 1), F)
    if not p.awake:
        return out
    r = max(int(round(0.18 / p.dx)), 1)
    app = p.edge_app if p.edge_app is not None else p._corners(p.app)
    for (j, i) in {(w[0].start, w[0].stop, w[1].start, w[1].stop): w for w in p.wins.values()}.values():
        q = (slice(max(j.start - r - 1, 0), min(j.stop + r + 2, p.ny + 1)),
             slice(max(i.start - r - 1, 0), min(i.stop + r + 2, p.nx + 1)))
        cells = tuple(slice(s.start, min(s.stop, n)) for s, n in zip(q, (p.ny, p.nx)))
        A = np.pad(np.minimum(p.pier[cells] * 1.4, 1), [(0, (a.stop - a.start) - (b.stop - b.start)) for a, b in zip(q, cells)])
        near = np.maximum(A, np.pad(A, ((1, 0), (1, 0)))[:-1, :-1])
        for _ in range(r):
            near = np.maximum(near, _grow(near) - F(1.0 / (r + 1)))
        high = pic["z"][q] - app[q]
        # the wave in front of a thing is glass with a thin white line where it meets it; behind it the water tears
        white = np.maximum(np.clip(near * 2 - 1, 0, 1) * np.clip((high - 0.08) / 0.4, 0, 0.30),
                           near * np.clip((-high - 0.05) / 0.25, 0, 0.42))
        out[q] = np.maximum(out[q], white * (pic["depth"][q] > 0.03))
    return out


def soil_of(shares, kinds) -> np.ndarray:
    """How much soil lies loose (``SOIL``) for shares (slots, …) of grounds ``kinds``."""
    return np.tensordot(np.array([SOIL.get(k, 0.0) for k in kinds]), np.asarray(shares, np.float64), 1).astype(F)


class Stirs:
    """``cloud(frame)`` for a ``Film``: the soil its things whirl up in that picture. ``soil`` per cell (``soil_of``)."""

    def __init__(self, soil):
        self.soil = np.asarray(soil, F)

    def cloud(self, film, frame):
        p = film.patch
        was, now = film.path.get(frame - 1), film.path.get(frame)
        if not was or not now or not self.soil.any():
            return None
        out = None
        for thing, a, b in zip(film.things, was, now):
            a, b = thing.place(a), thing.place(b)
            if a is None or b is None:
                continue
            c = thing.middle(b)
            far = float(np.linalg.norm((c - thing.middle(a))[:2]))
            if far * p.fps < SLOWEST or far > 5:
                continue
            w = thing.reach * float(np.linalg.norm(b[:3, :3], 2)) + p.dx
            i, j = (c[0] - p.x0) / p.dx, (c[1] - p.y0) / p.dx
            q = (slice(max(int(j - w / p.dx), 0), max(int(j + w / p.dx) + 2, 0)),
                 slice(max(int(i - w / p.dx), 0), max(int(i + w / p.dx) + 2, 0)))
            stands = p.al[q]                                     # (closed from the bed to above the water)
            if stands.size and stands.any():
                out = np.zeros((p.ny, p.nx), F) if out is None else out
                out[q] = np.maximum(out[q], stands * self.soil[q] * F(STIRRED * far))
        return out


# ------------------------------------------------------------------------------------------------ the wet band

def _cut(T, keep, fine):
    """Triangles (n, 3, 3) halved at their longest edge until none is longer than ``fine``; ``keep(T)`` = which count."""
    done = []
    T = T[keep(T)]
    n = 0
    while len(T):
        L = np.linalg.norm(T - np.roll(T, -1, 1), axis=2)        # edge k: corner k to k + 1
        k = L.argmax(1)
        ok = L.max(1) <= fine
        done.append(T[ok])
        n += int(ok.sum())
        T, k = T[~ok], k[~ok]
        if n + len(T) > MOST:
            return None
        r = np.arange(len(T))
        a, b, c = T[r, k], T[r, (k + 1) % 3], T[r, (k + 2) % 3]
        m = 0.5 * (a + b)
        T = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)])
        T = T[keep(T)]
    return np.concatenate(done) if done else np.zeros((0, 3, 3))


class Skin:
    """A thing's surface where water can reach it on its way ``path`` (matrices, or None), 2 mm out: ``P`` (points in its own
    coordinates), ``tri``. Empty when it is too much or never at the water."""

    def __init__(self, thing, path, low: float, high: float):
        self.P, self.tri = np.zeros((0, 3)), np.zeros((0, 3), np.int64)
        Ms = [M for M in path if M is not None]
        if not Ms or not len(thing.tri):
            return
        some = Ms if len(Ms) <= 24 else [Ms[int(k)] for k in np.linspace(0, len(Ms) - 1, 24)]
        up = np.unique(np.round([(*M[2],) for M in some], 3), axis=0)
        size = float(np.cbrt(max(abs(np.linalg.det(Ms[0][:3, :3])), 1e-18)))

        def keep(T):
            out = np.zeros(len(T), bool)
            for u in up:
                z = T @ u[:3] + u[3]
                out |= (z.min(1) < high + ABOVE) & (z.max(1) > low - BELOW)
            return out
        T = None
        for k in range(4):
            T = _cut(thing.P[thing.tri], keep, FINE * 2 ** k / size)
            if T is not None:
                break
        if T is None or not len(T):
            return
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        area = np.linalg.norm(n, axis=1)
        T, n = T[area > 1e-12 * size ** -2], n[area > 1e-12 * size ** -2]
        if not len(T):
            return
        q = T.reshape(-1, 3)
        _u, at = np.unique(np.round(q * size / 1e-4).astype(np.int64), axis=0, return_inverse=True)
        at = at.reshape(-1)
        nn = np.repeat(n, 3, 0)
        N = np.stack([np.bincount(at, nn[:, a]) for a in range(3)], 1)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        own = nn / np.linalg.norm(nn, axis=1, keepdims=True)
        round_ = (N[at] * own).sum(1) > 0.8                      # round faces share their points, a sharp edge does not
        key = np.where(round_, at, len(N) + np.arange(len(at)))
        _k, first, tri = np.unique(key, return_index=True, return_inverse=True)
        N = np.where(round_[:, None], N[at], own)[first]
        self.P, self.tri = q[first] + N * (0.002 / size), tri.reshape(-1, 3)


INWARD = 0.6         # m lower per m inwards: over a flat top a wave reaches only so far from the edge it stands at


class Wet:
    """The water's height round one thing, picture by picture, and how wet its skin is: ``line`` per point = how far it lies
    under the wet line (m, + wet), which sinks slowly from the highest water that was there. A length, not a share: it is
    right between two points too, however far apart they are."""

    def __init__(self, thing, skin):
        self.thing, self.skin = thing, skin
        self.high: dict = {}                                     # frame -> (heights, how far out) in ROUND directions (None: not in it)
        self.stood = None                                        # (matrix, points, direction, the next, its share, how far out)
        self.at, self.top = None, None                           # the frame ``top`` is of (per point, + DRIES since 0)

    def forget(self, frame) -> None:
        """What was kept from ``frame`` on no longer holds."""
        self.high = {f: v for f, v in self.high.items() if f < frame}
        self.at = None

    def look(self, p, who, M, frame) -> None:
        """The patch stands at ``frame``: the water beside the thing (``who`` = its key in the patch) is written down."""
        self.high[frame] = None
        w = p.wins.get(who)
        if w is None or M is None:
            return
        q = tuple(slice(max(s.start - 2, 0), s.stop + 2) for s in w)
        inside = p.cover[q] > 0.02
        beside = (_grow(_grow(inside.astype(F))) > 0) & ~inside & (p.h[q] > 0.02)
        j, i = np.nonzero(beside)
        if not len(j):
            return
        c = self.thing.middle(M)
        z = (p.h[q] + p.B[q])[j, i]
        if p.waves is not None:
            z = z + p.waves.z[q][j, i]
        x, y = p.x0 + (i + q[1].start + 0.5) * p.dx - c[0], p.y0 + (j + q[0].start + 0.5) * p.dx - c[1]
        k = np.floor((np.arctan2(y, x) / (2 * math.pi) % 1.0) * ROUND).astype(np.int64) % ROUND
        n = np.bincount(k, minlength=ROUND)
        got = np.flatnonzero(n)
        v = np.bincount(k, z, ROUND)[got] / n[got]
        r = np.bincount(k, np.hypot(x, y), ROUND)[got] / n[got] - 2 * p.dx
        self.high[frame] = np.stack([np.interp(np.arange(ROUND), got, a, period=ROUND) for a in (v, r)]).astype(F)

    def _put(self, M):
        """(points in the world, the direction they lie in, the next one, its share, how far out) with the thing at ``M``; kept while it stands."""
        if self.stood is None or len(self.stood[1]) != len(self.skin.P) or not np.array_equal(self.stood[0], M):
            V = self.skin.P @ M[:3, :3].T + M[:3, 3]
            c = self.thing.middle(M)
            a = (np.arctan2(V[:, 1] - c[1], V[:, 0] - c[0]) / (2 * math.pi) % 1.0) * ROUND - 0.5
            k = np.floor(a).astype(np.int64)
            self.stood = (M.copy(), V.astype(F), k % ROUND, (k + 1) % ROUND, (a - k).astype(F),
                          np.hypot(V[:, 0] - c[0], V[:, 1] - c[1]).astype(F))
        return self.stood[1:]

    def _over(self, M, frame):
        """How far each point lies under (+) or over (−) the water at ``frame`` (m), None = it was not in it."""
        H = self.high.get(frame)
        if H is None or M is None:
            return None
        V, k, k1, s, r = self._put(M)
        z, out = H[:, k] * (1 - s) + H[:, k1] * s
        return z - V[:, 2] - F(INWARD) * np.maximum(out - r, 0)

    def now(self, path, frame, fps):
        """(the skin's points in the world, ``line``, how far under the water (m)) at ``frame``; None = not there.
        ``path(frame)`` -> its matrix then."""
        M = path(frame)
        if M is None or not len(self.skin.P):
            return None
        sinks = DRIES / fps
        if self.at != frame:
            if self.at is not None and self.at == frame - 1:
                todo = (frame,)
            else:                                                # a jump: from the last pictures that still count
                self.top = np.full(len(self.skin.P), -np.inf)
                todo = range(max(frame - int(2 * DEEP / sinks), min(self.high, default=frame)), frame + 1)
            for f in todo:
                A = path(f)
                over = self._over(A, f)
                if over is not None:
                    self.top = np.maximum(self.top, np.minimum(over, DEEP) + sinks * f)
            self.at = frame
        d, V = self._over(M, frame), self._put(M)[0]
        return V, np.maximum(self.top - sinks * frame, -DEEP).astype(F), \
            (np.full(len(V), -9.0, F) if d is None else d)
