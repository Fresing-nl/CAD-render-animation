"""How a load comes off what it stands on and is put down again, and how its slings hang slack (task 0852m).

No Blender here (NumPy only; metres, world z up). A hung load is rigid under its hook, so a film that only moves the hook
starts with the load in the air, or in the ground. Here the load meets the ground:

* ``seat``: how a load stands on ground that is not flat – the plane through three points it rests on, its centre of
  gravity between them (the lowest place its centre of gravity can take).
* ``settle``: that place as a pose (4 x 4), looked up on the surface again after each small turn.
* ``ride``: from standing (slings just tight) to hanging free: at each share of the way the load is turned that much and
  stands on its lowest point; the hook is as high as the tightest leg lets it. ``Ride.pose(dh)`` gives the load's place for
  a hook ``dh`` above the height at which it comes free: above 0 it hangs, below the ride's first height it stands and
  the slings are slack. It never goes into the surface.
* ``bow``: how far a sling of a fixed length hangs through when its ends come closer (the curve 4 · w · (1 - w), its length
  worked out exactly); ``bows`` the ways it can hang: down, out, to a side.

A pose maps the load where it rests in the project onto where it is ("rest -> now"), as the hang's own (``lifting_hang``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

STEPS = 24                   # how many places of the way between standing and hanging are worked out
TIP = 15.0                   # degrees: a load that would lie steeper than this on the ground is not put down like that
FACET = 8.5                  # degrees: a round part's flat sides (22 and more) turn it by less
CELLS = 120                  # points of the load looked under, about
EPS = 1e-9


# ---------------------------------------------------------------------------------------------------------------------
# turns

def turn(axis_angle) -> np.ndarray:
    """The 3 x 3 turn of a rotation vector (radians)."""
    v = np.asarray(axis_angle, float)
    a = float(np.linalg.norm(v))
    if a < 1e-12:
        return np.eye(3)
    x, y, z = v / a
    K = np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])
    return np.eye(3) + math.sin(a) * K + (1.0 - math.cos(a)) * K @ K


def turned_by(R) -> np.ndarray:
    """The rotation vector of a 3 x 3 turn (below a half turn)."""
    R = np.asarray(R, float)
    w = 0.5 * np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    s = float(np.linalg.norm(w))
    a = math.atan2(s, 0.5 * (float(np.trace(R)) - 1.0))
    return w * (a / s) if s > 1e-12 else np.zeros(3)


def heading(R) -> np.ndarray:
    """The part of a turn that is about the vertical (the load level again, looking the same way)."""
    a = math.atan2(R[1][0] - R[0][1], R[0][0] + R[1][1])
    return turn((0.0, 0.0, a))


def off_level(R) -> float:
    """Degrees between the load's own up and the world's."""
    R = np.asarray(R, float)
    return math.degrees(math.atan2(math.hypot(R[0, 2], R[1, 2]), R[2, 2]))


def pose(R, p, at) -> np.ndarray:
    """The 4 x 4 that turns by ``R`` and brings the point ``p`` to ``at``."""
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = np.asarray(at, float) - np.asarray(R, float) @ np.asarray(p, float)
    return M


def on(M, P) -> np.ndarray:
    return np.asarray(P, float) @ np.asarray(M, float)[:3, :3].T + np.asarray(M, float)[:3, 3]


# ---------------------------------------------------------------------------------------------------------------------
# standing

def under(P, band: float = 0.3) -> np.ndarray:
    """The numbers of the points of ``P`` (n x 3, as it stands about level) that can touch what is under the load: the lowest one of each
    cell in plan within ``band`` of the lowest, and the outermost ones."""
    P = np.asarray(P, float)
    if not len(P):
        return np.zeros(0, int)
    near = np.nonzero(P[:, 2] <= P[:, 2].min() + band)[0]
    Q = P[near]
    size = np.maximum(np.ptp(Q[:, :2], axis=0), 1e-6)
    cell = max(0.05, math.sqrt(float(size[0] * size[1]) / CELLS), float(size.max()) / CELLS)
    order = np.argsort(Q[:, 2], kind="stable")
    _u, first = np.unique(np.floor(Q[order, :2] / cell).astype(np.int64), axis=0, return_index=True)
    a = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
    # (the outermost ones: of those equally far out the lowest)
    far = np.argmax(np.column_stack([np.cos(a), np.sin(a)]) @ (Q[order, :2] - Q[:, :2].mean(axis=0)).T, axis=1)
    return near[np.unique(order[np.r_[first, far]])]


_SLOPES = np.concatenate([[(0.0, 0.0)]] + [math.tan(math.radians(d)) * np.column_stack([np.cos(_a), np.sin(_a)])
                          for d in (0.4, 1.0, 2.0, 3.5, 5.0, 7.0, 9.5, 12.0, 15.0)
                          for _a in [np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False) + 0.01]])


def touching(xy, q) -> np.ndarray:
    """The numbers of the points that can be the ones a load touches with, turned any way up to ``TIP``: ``q`` = how much higher the
    ground is than the load at ``xy``. (A load of a thousand points under its faces touches with a few dozen.)"""
    X, q = np.asarray(xy, float), np.asarray(q, float)
    if not len(q):
        return np.zeros(0, int)
    return np.unique(np.argmax(q[None] - _SLOPES @ (X - X.mean(axis=0)).T, axis=1))


def along(A, B, lo, hi, step: float) -> np.ndarray:
    """Points on the edges ``A`` -> ``B`` (n x 3 each) inside the plan rectangle ``lo`` .. ``hi``: where they enter and leave it and every
    ``step`` between."""
    A, d = np.asarray(A, float).reshape(-1, 3), np.asarray(B, float).reshape(-1, 3) - np.asarray(A, float).reshape(-1, 3)
    t0, t1 = np.zeros(len(A)), np.ones(len(A))
    for k in (0, 1):
        flat = np.abs(d[:, k]) < 1e-12
        with np.errstate(divide="ignore", invalid="ignore"):
            a, b = (lo[k] - A[:, k]) / d[:, k], (hi[k] - A[:, k]) / d[:, k]
        out = (A[:, k] < lo[k]) | (A[:, k] > hi[k])
        t0 = np.where(flat, np.where(out, 2.0, t0), np.maximum(t0, np.minimum(a, b)))
        t1 = np.where(flat, t1, np.minimum(t1, np.maximum(a, b)))
    ok = t0 <= t1
    A, d, t0, t1 = A[ok], d[ok], t0[ok], t1[ok]
    n = np.clip(np.ceil((t1 - t0) * np.linalg.norm(d[:, :2], axis=1) / step), 1, 400).astype(int)
    out = [A[n == k][:, None] + (t0[n == k][:, None] + np.linspace(0.0, 1.0, k + 1) * (t1 - t0)[n == k][:, None])[..., None]
           * d[n == k][:, None] for k in np.unique(n)]
    return np.concatenate([o.reshape(-1, 3) for o in out]) if out else np.zeros((0, 3))


def seat(xy, q, c):
    """The lowest plane z = a·x + b·y + d over all the heights ``q`` at ``xy`` where it counts, at ``c``: ((a, b, d), the
    numbers of the three points it lies on). None: ``c`` is not between the points – the load would tip over."""
    X = np.asarray(xy, float) - np.asarray(c, float)[:2]
    q = np.asarray(q, float)
    if len(X) < 3:
        return None
    a = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
    work = np.unique(np.r_[touching(X, q), np.argmax(np.column_stack([np.cos(a), np.sin(a)]) @ X.T, axis=1)])
    best = None
    for _ in range(12):
        got = _over(X[work], q[work])
        if got is None:
            return None
        tri = work[list(got)]
        best = tri, np.linalg.solve(np.column_stack([X[tri], np.ones(3)]), q[tri])
        over = q - (X @ best[1][:2] + best[1][2])
        k = int(np.argmax(over))
        if over[k] < 1e-6 or k in work:
            break
        work = np.r_[work, k]
    p, r, d = best[1]
    return (float(p), float(r), float(d - p * np.asarray(c, float)[0] - r * np.asarray(c, float)[1])), tuple(int(i) for i in best[0])


def _over(X, q):
    """The three points of ``X`` (n x 2, round the origin) whose plane through ``q`` is highest at the origin, the origin between
    them; of equally high ones a plane no point is above, then the widest three (the origin may lie right on the line of two
    points: their third says nothing). None: the origin is not between any three."""
    n, rows, top = len(X), [], -math.inf
    cross = X[:, None, 0] * X[None, :, 1] - X[:, None, 1] * X[None, :, 0]
    size = float(np.abs(X).max()) ** 2 + EPS
    for i in range(n - 2):                                        # the other two of each three at once
        j, k = np.triu_indices(n - i - 1, 1)
        j, k = j + i + 1, k + i + 1
        wi, wj, wk = cross[j, k], cross[k, i], cross[i, j]
        area = wi + wj + wk
        ok = np.abs(area) > 1e-6 * size
        ok &= (np.minimum(np.minimum(wi, wj), wk) >= -1e-9 * size) | (np.maximum(np.maximum(wi, wj), wk) <= 1e-9 * size)
        if not ok.any():
            continue
        h = (wi[ok] * q[i] + wj[ok] * q[j[ok]] + wk[ok] * q[k[ok]]) / area[ok]
        top = max(top, float(h.max()))
        m = h >= top - 1e-7
        rows.append(np.column_stack([h[m], np.abs(area[ok][m]), np.full(m.sum(), i), j[ok][m], k[ok][m]]))
    if not rows:
        return None
    R = np.concatenate(rows)
    R = R[R[:, 0] >= top - 1e-7]
    R = R[np.argsort(-R[:, 1], kind="stable")]
    best = None
    for a in range(0, len(R), 500):
        T = R[a:a + 500, 2:].astype(int)
        planes = np.linalg.solve(np.concatenate([X[T], np.ones((len(T), 3, 1))], axis=2), q[T][..., None])[..., 0]
        over = (q[None] - planes[:, :2] @ X.T - planes[:, 2:]).max(axis=1)
        good = np.flatnonzero(over < 1e-6)
        m = int(good[0]) if len(good) else int(np.argmin(over))
        if best is None or over[m] < best[0]:
            best = float(over[m]), tuple(int(x) for x in T[m])
        if len(good):
            break
    return best[1]


@dataclass
class Stand:
    pose: np.ndarray             # rest -> standing (4 x 4)
    tilt: float = 0.0            # degrees off level
    tips: bool = False           # its centre of gravity is not over what it stands on, or it would lie too steep: it is
    #                              shown level, on the highest point under it
    ground: float = 0.0          # degrees off level of what it stands on


def settle(P, cog, surface, start) -> Stand:
    """How a load (points ``P``, centre of gravity ``cog``, at rest) stands on ``surface`` (n x 2 -> n heights) from
    the level pose ``start``: turned as little as the ground asks for, its lowest point on it."""
    start = np.asarray(start, float)
    P = np.asarray(P, float)
    c0 = on(start, cog)
    at = c0[:2]

    def down(R):
        """The load turned by R over ``at``, let down onto the surface."""
        Q = (P - cog) @ R.T
        dz = float(np.max(surface(Q[:, :2] + at) - Q[:, 2]))
        return pose(R, cog, (at[0], at[1], dz))

    R = start[:3, :3]
    flat, ground = down(R), 0.0
    for _ in range(3):
        Q = (P - cog) @ R.T + (at[0], at[1], 0.0)
        got = seat(Q[:, :2], surface(Q[:, :2]) - Q[:, 2], at)
        if got is None:
            return Stand(flat, off_level(flat), True)
        a, b, _d = got[0]
        ground = _slope(Q[list(got[1]), :2], surface(Q[list(got[1]), :2]))
        n = np.array([-a, -b, 1.0]) / math.sqrt(a * a + b * b + 1.0)
        ax = np.cross((0.0, 0.0, 1.0), n)
        s = float(np.linalg.norm(ax))
        if s < 1e-7:
            break
        R = turn(ax / s * math.atan2(s, n[2])) @ R
        if off_level(R) > TIP:
            return Stand(flat, off_level(flat), True)
    M = down(R)
    a = off_level(R @ start[:3, :3].T)
    if a < FACET and on(flat, cog)[2] - on(M, cog)[2] < 0.1 * math.radians(a) * float(np.ptp(P[:, :2], axis=0).min()) / 2.0:
        return Stand(flat, off_level(flat))              # a pipe drawn with flat sides does not roll onto one
    return Stand(M, off_level(M), False, ground)


def _slope(xy, z):
    """Degrees off level of the plane through three points; 0: they lie about on a line, which says nothing."""
    u, v = np.c_[xy, z][1:] - np.r_[xy[0], z[0]]
    n = np.cross(u, v)
    if abs(n[2]) < 0.02 * max(1e-12, float(np.linalg.norm(u[:2]) * np.linalg.norm(v[:2]))):
        return 0.0
    return math.degrees(math.atan2(math.hypot(n[0], n[1]), abs(n[2])))


# ---------------------------------------------------------------------------------------------------------------------
# from standing to hanging

@dataclass
class Ride:
    """``drop`` (n, rising to 0): the hook's height below the one at which the load comes free; ``poses`` (n, 4, 4) of the
    load there; ``touch``: how far the hung load ``Eh`` has to come down (< 0) or up to just touch."""
    drop: np.ndarray
    poses: np.ndarray
    touch: float
    tight: list = field(default_factory=list)       # the leg that is tight first … (its number at each place)

    def share(self, dh) -> float:
        """0 = it stands (or the slings are slack), 1 = it hangs free."""
        if dh >= 0.0:
            return 1.0
        if dh <= self.drop[0]:
            return 0.0
        return float(np.interp(dh, self.drop, np.linspace(0.0, 1.0, len(self.drop))))

    def pose(self, dh) -> np.ndarray:
        """The load's place for a hook ``dh`` above the height at which it comes free (at most 0)."""
        return between(self.poses, self.share(dh))


def between(poses, u: float) -> np.ndarray:
    """The pose at share ``u`` along ``poses`` (even shares)."""
    n = len(poses) - 1
    x = min(max(float(u), 0.0), 1.0) * n
    i = min(int(x), n - 1)
    f, A, B = x - i, poses[i], poses[i + 1]
    M = np.eye(4)
    M[:3, :3] = A[:3, :3] @ turn(turned_by(A[:3, :3].T @ B[:3, :3]) * f)
    M[:3, 3] = (1.0 - f) * A[:3, 3] + f * B[:3, 3]
    return M


def ride(Eh, stand, P, cog, legs, surface, steps: int = STEPS) -> Ride:
    """The way between standing (``stand``, 4 x 4) and hanging (``Eh``, 4 x 4 at any height, the same heading). ``legs``: [(top, bottom)] in
    the load's rest coordinates as it hangs (the tops go with the hook: ``Eh`` puts them in the world)."""
    Eh, stand = np.asarray(Eh, float), np.asarray(stand, float)
    P, cog = np.asarray(P, float), np.asarray(cog, float)
    tops = np.array([t for t, _b in legs], float).reshape(-1, 3)
    bottoms = np.array([b for _t, b in legs], float).reshape(-1, 3)
    long = np.linalg.norm(tops - bottoms, axis=1)
    T = on(Eh, tops)
    v = turned_by(stand[:3, :3].T @ Eh[:3, :3])
    a, b = on(stand, cog)[:2], on(Eh, cog)[:2]
    poses, hook, tight = [], [], []
    for u in np.linspace(0.0, 1.0, steps + 1):
        R = stand[:3, :3] @ turn(v * u) if u < 1.0 else Eh[:3, :3]
        at = (1.0 - u) * a + u * b
        Q = (P - cog) @ R.T
        dz = float(np.max(surface(Q[:, :2] + at) - Q[:, 2]))
        M = pose(R, cog, (at[0], at[1], dz)) if u > 0.0 else stand
        poses.append(M)
        if len(tops):
            B = on(M, bottoms)
            up = np.sqrt(np.maximum(long ** 2 - np.sum((B - T)[:, :2] ** 2, axis=1), 0.0))
            z = B[:, 2] + up - T[:, 2]
            tight.append(int(np.argmin(z)))
            hook.append(float(z.min()))
        else:
            hook.append(M[2, 3] - Eh[2, 3])
            tight.append(-1)
    touch = float(poses[-1][2, 3] - Eh[2, 3])
    drop = np.minimum(np.array(hook) - touch, 0.0)
    drop[-1] = 0.0
    return Ride(np.maximum.accumulate(drop), np.array(poses), touch, tight)


# ---------------------------------------------------------------------------------------------------------------------
# a slack sling

_W = np.linspace(0.0, 1.0, 129)
_BOW = np.linspace(0.0, 1.5, 301)                   # bow / chord …
_LONG = np.array([float(np.sum(np.hypot(np.diff(_W), np.diff(4.0 * b * _W * (1.0 - _W))))) for b in _BOW])      # … length / chord


def bow(chord, length):
    """How far (m) a sling ``length`` m long hangs beside the straight line between its ends, ``chord`` m apart."""
    c = np.maximum(np.asarray(chord, float), 1e-6)
    return np.interp(np.asarray(length, float) / c, _LONG, _BOW) * c


def bows(top, bottom, middle) -> dict:
    """The ways a slack sling can hang: {"down", "out", "side"} -> unit vectors square to it. ``middle``: the line (x, y) the
    slings stand round (the hook's)."""
    top, bottom = np.asarray(top, float), np.asarray(bottom, float)
    u = (top - bottom) / max(1e-9, float(np.linalg.norm(top - bottom)))
    away = np.r_[(top + bottom)[:2] / 2.0 - np.asarray(middle, float)[:2], 0.0]
    if np.linalg.norm(away) < 1e-3:
        away = np.r_[bottom[:2] - np.asarray(middle, float)[:2], 0.0]
    if np.linalg.norm(away) < 1e-3:
        away = np.array([1.0, 0.0, 0.0])

    def square(v):
        w = v - (v @ u) * u
        n = float(np.linalg.norm(w))
        return w / n if n > 1e-6 else None
    out = square(away / np.linalg.norm(away))
    if out is None:                                     # a sling that lies along the way out: straight up is square to it
        out = square(np.array([0.0, 0.0, 1.0]))
    down = square(np.array([0.0, 0.0, -1.0]))
    return {"down": out if down is None else down, "out": out, "side": np.cross(u, out)}


STEEP = 20.0                 # degrees from vertical: a sling steeper than this hangs through outwards, a flatter one downwards


def order(top, bottom) -> tuple:
    """The ways in the order they look right."""
    d = np.asarray(top, float) - np.asarray(bottom, float)
    a = math.degrees(math.atan2(float(np.hypot(d[0], d[1])), abs(float(d[2]))))
    return ("out", "side", "down") if a < STEEP else ("down", "side", "out")


def curve(top, bottom, length: float, way, w=None) -> np.ndarray:
    """Points of a slack sling from its bottom (share 0) to its top (share 1)."""
    w = np.linspace(0.0, 1.0, 25) if w is None else np.asarray(w, float)
    top, bottom = np.asarray(top, float), np.asarray(bottom, float)
    s = float(bow(np.linalg.norm(top - bottom), length))
    return bottom + w[:, None] * (top - bottom) + (4.0 * w * (1.0 - w) * s)[:, None] * np.asarray(way, float)


def drawn(V, top, bottom) -> tuple:
    """(top, bottom) of the straight part of a leg as it is drawn (points ``V``): a chain that runs through its choke hook leaves
    it a hand's width beside the point the leg is worked out to."""
    V, t, b = (np.asarray(x, float) for x in (V, top, bottom))
    d = t - b
    x = (V - b) @ d / max(1e-12, float(d @ d))
    off = np.linalg.norm(V - (b + np.clip(x, 0.0, 1.0)[:, None] * d), axis=1)
    k = (x > 0.4) & (x < 0.9) & (off < 0.25 * float(np.linalg.norm(d)))
    if k.sum() < 24 or np.ptp(x[k]) < 0.2:
        return t, b
    fit = np.linalg.lstsq(np.column_stack([np.ones(int(k.sum())), x[k]]), V[k], rcond=None)[0]
    off = np.linalg.norm(V - (fit[0] + x[:, None] * fit[1]), axis=1)
    x0 = 0.4
    for a in np.arange(0.4, 0.0, -0.02):                 # down as long as it goes on straight
        if not ((np.abs(x - a) < 0.03) & (off < 1.1 * float(off[k].max()) + 0.002)).any():
            break
        x0 = float(a)
    return fit[0] + fit[1], fit[0] + (0.0 if x0 < 0.03 else x0) * fit[1]


def shares(V, legs, line=None) -> tuple:
    """Per vertex of a drawn sling (n x 3): (its leg's number, its share along it: 0 at the load, 1 at the hook). ``line``: the
    middle line of the part of the sling that lies round the load (m x 3): what is nearer to that than to the legs has share 0,
    and what is thicker than a leg goes with the leg's end."""
    V = np.asarray(V, float)
    best, leg, out = np.full(len(V), np.inf), np.zeros(len(V), int), np.zeros(len(V))
    for i, (t, b) in enumerate(legs):
        d = np.asarray(t, float) - np.asarray(b, float)
        x = np.clip((V - b) @ d / max(1e-12, float(d @ d)), 0.0, 1.0)
        off = np.linalg.norm(V - (np.asarray(b, float) + x[:, None] * d), axis=1)
        near = off < best
        best[near], leg[near], out[near] = off[near], i, x[near]
    for i in range(len(legs) if line is not None else 0):    # what is thicker than the leg is a hook, a loose end: rigid
        mine = leg == i
        middle = mine & (out > 0.4) & (out < 0.6)
        if middle.any():
            thick = mine & (best > 1.3 * float(best[middle].max()) + 0.02)
            out[thick] = np.round(out[thick])
    if line is not None:
        L = np.asarray(line, float)
        for a, b in zip(L[:-1], L[1:]):
            d = b - a
            x = np.clip((V - a) @ d / max(1e-12, float(d @ d)), 0.0, 1.0)
            out[np.linalg.norm(V - (a + x[:, None] * d), axis=1) < best] = 0.0
    return leg, out
