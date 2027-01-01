"""What a wind farm sends over the road, made from numbers (task 0884n; no Blender): a blade, a piece of a tower – and the user's own.

``Blade(long, root, chord, bend)`` and ``Tower(long, low, high)`` say where their skin is at any place, what they weigh and where their middle is: the
carriers cut their saddles and set their clamps by them. Metres and tonnes. A load's own coordinates are its carrier's: ``d`` metres behind its round
end (a blade's root, a tower's lower flange), y to the left, z up, **the axis of the round end is y = 0, z = 0**.

A blade travels on edge: its leading edge below, its thin trailing edge above. How it bends under its own weight and what the wind does to one that is
raised is not worked out (``SAID``).

Our own shapes: a round root that turns into a wing section, widest at a fifth, the way every blade is built. Sizes: usual ones by length, between the
published reference blades (NREL 5 MW: 61.5 m, root 3.54, widest 4.65, 17.7 t; IEA 3.4 MW: 63 m, root 2.6, widest 4.3, 14.5 t; IEA 15 MW: 117 m, root 5.2,
widest 5.77, 65 t). The ones for land stay slimmer at the root: they pass under bridges.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

SAID = "How a blade bends, and the wind on a raised one, are not calculated: for a picture, no transport plan"
REST = .72                               # where the far end of a blade rests: a share of its length
TWIST = 13.0                             # degrees from the widest place to the tip


def _near(x, step=.05):
    return round(round(x / step) * step, 3)


def usual_blade(long: float) -> tuple:
    """(root, widest place, bend) of a blade of this length."""
    return _near(.95 + .026 * long), _near(1.75 + .031 * long), _near(.026 * long, .1)


def _smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


_T = (0, .03, .07, .12, .17, .21, .26, .33, .42, .52, .62, .72, .82, .90, .95, .975, .99, 1.0)
_C = (0, .00, .14, .52, .88, 1.0, .97, .875, .765, .655, .56, .475, .385, .30, .225, .165, .105, .045)        # the first four: the share between root and widest place


@dataclass(frozen=True)
class Blade:
    """``root`` = the round end's diameter, ``chord`` = the widest place, ``bend`` = how far the tip stands to one side (it is built bent away from the tower)."""
    long: float
    root: float = 0.0
    chord: float = 0.0
    bend: float = None                  # minus = to the other side: the mirror picture, for a rotor that turns the other way
    kind = "blade"

    def __post_init__(self):
        for n, v in zip(("root", "chord", "bend"), usual_blade(self.long)):
            if getattr(self, n) is None or n != "bend" and getattr(self, n) <= 0:
                object.__setattr__(self, n, v)

    # ---- by place along it (metres from the root)
    def share(self, d):
        return np.clip(np.asarray(d, float) / self.long, 0, 1)

    def wide(self, d):
        """The chord."""
        t = self.share(d)
        c = np.interp(t, _T, _C)
        return np.where(t < .21, self.root + (self.chord - self.root) * c, self.chord * c)

    def round_(self, d):
        """1 at the round end, 0 where it is a wing."""
        return 1 - _smooth((self.share(d) - .025) / .20)

    def thick(self, d):
        """Its thickness by its chord."""
        t = self.share(d)
        return np.interp(t, (0, .03, .10, .16, .21, .30, .42, .60, .80, 1), (1, 1, .72, .46, .36, .28, .24, .21, .185, .17))

    def aside(self, d):
        """How far its axis stands to one side, before it is turned straight on its carrier."""
        return self.bend * self.share(d) ** 2.3

    def twist(self, d):
        t = self.share(d)
        return np.radians(TWIST) * (np.clip((1 - t) / .79, 0, 1) ** 1.6 - .12)

    def ring(self, d, n=48, out=0.0):
        """The skin at one place: (n, 2) points (y, z) round it, from the trailing edge; ``out`` = metres outside it."""
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        c, w, h = float(self.wide(d)), float(self.round_(d)), float(self.thick(d))
        x = (1 + np.cos(a)) / 2                                                     # 1 = the trailing edge, 0 = the leading one
        half = 5 * h * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1015 * x ** 4)
        half = np.maximum(half, 0) + .5 * min(.004 / max(c, .01) + .035 * h * max(0, h - .2), .05) * x                     # (a trailing edge has a thickness)
        line = .024 * (1 - w) * np.sin(math.pi * x ** .8) + .010 * (1 - w) * np.sin(2 * math.pi * x) * (h > .2)            # hollow towards the trailing edge
        wing = np.stack([np.sign(np.sin(a)) * half + line, x], 1)
        disc = np.stack([np.sin(a) * h / 2, x], 1)
        P = (wing * (1 - w) + disc * w) * c
        axis = .5 * w + .33 * (1 - w)                                               # where the axis lies in the chord
        P = P - [0, axis * c]
        if out:
            q = np.roll(P, -1, 0) - np.roll(P, 1, 0)
            m = np.stack([q[:, 1], -q[:, 0]], 1) / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
            P = P + m * out * np.sign(np.sum((P - P.mean(0)) * m) or 1)
        t = float(self.twist(d)) * (1 - w)
        P = P @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]])
        if self.bend < 0:
            P = np.roll(P[::-1], 1, 0) * [-1, 1]
        return P + [float(self.aside(d)), 0]

    def places(self, n):
        """Where rings are wanted: close together at the root's change of shape and at the tip."""
        t = np.linspace(0, 1, n)
        t = t + .10 * np.sin(2 * math.pi * t) * (t - 1) * 1.2
        tip = 1 - np.array([.03, .018, .010, .005, .002, 0]) if n > 20 else np.array([.97, 1.0])
        return np.concatenate([t[t < tip[0] - .012], tip]) * self.long

    def straight(self, hold: float) -> float:
        """Degrees it is turned to the side, so that at ``hold`` its axis lies in the middle of its carrier."""
        return math.degrees(math.atan2(float(self.aside(hold)), hold)) if hold > 0 else 0.0

    def skin(self, places, n, hold=0.0):
        """(k, n, 3) points (d, y, z): the rings, turned straight."""
        R = np.stack([np.concatenate([np.full((n, 1), d), self.ring(d, n)], 1) for d in places])
        a = -math.radians(self.straight(hold))
        c, s = math.cos(a), math.sin(a)
        P = np.stack([R[..., 0] * c - R[..., 1] * s, R[..., 0] * s + R[..., 1] * c, R[..., 2]], -1)
        k = np.clip(np.asarray(places, float) / 3.0, 0, 1)[:, None]   # its root's face stays square to the clamp it is bolted to
        P[..., 0] = P[..., 0] * k + R[..., 0] * (1 - k)
        return P

    # ---- as a load
    @property
    def tonnes(self) -> float:
        return round(.0024 * self.long ** 2.11 * (self.root / usual_blade(self.long)[0]) ** .5, 1)

    @property
    def middle(self) -> float:
        """Its centre of gravity: metres from the root."""
        return round(.31 * self.long, 2)

    @property
    def ends(self) -> tuple:
        return self.root, 0.0


@dataclass(frozen=True)
class Tower:
    """A piece of a tower: ``low`` / ``high`` = the diameters at its lower and its upper flange."""
    long: float
    low: float = 0.0
    high: float = 0.0
    wall: float = 0.0
    kind = "tower"

    def __post_init__(self):
        low, high = usual_tower(self.long)
        for n, v in (("low", low), ("high", high if not self.low else min(high, self.low))):
            if not getattr(self, n):
                object.__setattr__(self, n, v)
        if not self.wall:
            object.__setattr__(self, "wall", round(min(.060, max(.014, .008 + .28 / self.long)), 3))

    def wide(self, d):
        return self.low + (self.high - self.low) * np.clip(np.asarray(d, float) / self.long, 0, 1)

    @property
    def tonnes(self) -> float:
        """Its shell, a tenth more for flanges, ladder and platforms."""
        return round(math.pi * (self.low + self.high) / 2 * self.long * self.wall * 7.85 * 1.10, 1)

    @property
    def middle(self) -> float:
        a, b = self.low, self.high
        return round(self.long * (a + 2 * b) / (3 * (a + b)), 2)

    @property
    def ends(self) -> tuple:
        return self.low, self.high

    def ring(self, d, n=48, out=0.0):
        a, r = np.linspace(0, 2 * math.pi, n, endpoint=False), float(self.wide(d)) / 2 + out
        return np.stack([r * np.sin(a), r * np.cos(a)], 1)

    def straight(self, hold: float) -> float:
        return 0.0


def usual_tower(long: float) -> tuple:
    """The lowest piece is short and heavy, the upper ones long and slim: (lower, upper diameter)."""
    return (4.3, 4.3) if long < 18 else (4.3, 4.0) if long < 26 else (4.0, 3.4)


def made(what: tuple):
    """What a load says it is (``Load.held``) -> ``Blade`` / ``Tower``: ("blade", 62.0, 2.6, 3.7, 1.6)."""
    return {"blade": Blade, "tower": Tower}[what[0]](*what[1:])


made = lru_cache(256)(made)


# --------------------------------------------------------------------------------------------- moved with what holds it
def matrix(how: str, pivot, far) -> np.ndarray:
    """One move as 4 x 4, x forward: "y" = degrees, tips up what lies **behind** the hinge · "x" = degrees about the trailer's length · "slide" = metres (x, y, z)."""
    M = np.eye(4)
    if how == "slide":
        M[:3, 3] = far
        return M
    a = math.radians(far)
    c, s = math.cos(a), math.sin(a)
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]) if how == "y" else np.array([[1, 0, 0], [0, c, -s], [0, s, c]]) if how == "x" else np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    p = np.asarray(pivot, float)
    M[:3, :3], M[:3, 3] = R, p - R @ p
    return M


def along(moves) -> np.ndarray:
    """Several, the innermost first: [(how, pivot, far)]."""
    M = np.eye(4)
    for how, pivot, far in moves:
        M = matrix(how, pivot, far) @ M
    return M


def carried(parts: list, moves) -> list:
    """The parts of a load where its raised, turned carrier holds them."""
    if not moves:
        return parts
    M = along(moves)
    return [p.moved(M[:3, :3], M[:3, 3]) for p in parts]


@lru_cache(64)
def points(what, moves=(), hold=0.0) -> np.ndarray:
    """Points of its skin (d to the rear, y, z) round the axis of its round end, as it is held."""
    n = 24
    if what.kind == "blade":
        P = what.skin(np.unique(np.concatenate([what.places(22), np.arange(.5, .3 * what.long, .8)])), n, hold).reshape(-1, 3)
    else:
        P = np.concatenate([np.concatenate([np.full((n, 1), d), what.ring(d, n)], 1) for d in (0.0, what.long)])
    if moves:
        M = along(moves)
        P = (P * [-1, 1, 1]) @ M[:3, :3].T + M[:3, 3]
        P = P * [-1, 1, 1]
    return P


def reach(what, moves=(), hold=0.0) -> tuple:
    """(front, rear, half the width, lowest, highest) round the axis of its round end, as it is held; metres, ``d`` to the rear."""
    P = points(what, tuple(moves), hold)
    lo, hi = P.min(0), P.max(0)
    return tuple(round(float(c), 4) for c in (lo[0], hi[0], max(-lo[1], hi[1]), lo[2], hi[2]))


@lru_cache(64)
def girth(what, to: float) -> float:
    """The farthest its skin lies from its axis on the first ``to`` metres: room it needs to be turned in."""
    if what.kind != "blade":
        return max(what.ends) / 2
    P = what.skin(np.linspace(0, to, 8), 48, REST * what.long)
    return float(np.linalg.norm(P[..., 1:], axis=-1).max())


def below(what, hold=0.0) -> float:
    """How far it hangs below the axis of its round end."""
    return -reach(what, (), hold)[3]


# --------------------------------------------------------------------------------------------- the user's own blade or tube
@dataclass
class Found:
    """What ``find`` saw in a mesh: ``what`` = a ``Blade`` / ``Tower`` of its size, ``place`` = 4 x 4 from the mesh to the load's coordinates (x forward, the
    round end's middle at 0, its axis along −x, a blade's leading edge down). ``sure`` = False: look at it (``why`` says what is odd)."""
    what: object
    place: np.ndarray
    sure: bool = True
    why: tuple = field(default_factory=tuple)


def _circle(P):
    """Middle and radius of the circle through points (n, 2), and how far they lie off it."""
    A = np.concatenate([2 * P, np.ones((len(P), 1))], 1)
    x, *_ = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)
    r = math.sqrt(max(0.0, x[2] + x[0] ** 2 + x[1] ** 2))
    return x[:2], r, float(np.abs(np.linalg.norm(P - x[:2], axis=1) - r).max())


def _cut(V, T, k, at):
    """Points where the mesh crosses the plane coordinate k = at."""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    a, b = V[E[:, 0]], V[E[:, 1]]
    da, db = a[:, k] - at, b[:, k] - at
    q = (da < 0) != (db < 0)
    a, b, da, db = a[q], b[q], da[q], db[q]
    return a + (b - a) * (da / (da - db))[:, None]


def _skin_only(P, n=72):
    """Of a cut the outer points: the farthest in every direction from its middle."""
    if not len(P):
        return P
    c = (P.min(0) + P.max(0)) / 2
    q = P - c
    k = np.round(np.arctan2(q[:, 1], q[:, 0]) / (2 * math.pi) * n).astype(int) % n
    r = np.linalg.norm(q, axis=1)
    order = np.lexsort((-r, k))
    return P[order[np.unique(k[order], return_index=True)[1]]]


def _chord(P) -> np.ndarray:
    """The way from the leading to the trailing edge of an outline (n, 2) round the axis."""
    q = np.linspace(0, math.pi, 180, endpoint=False)
    q = q[int(np.argmax([np.ptp(P @ [math.cos(x), math.sin(x)]) for x in q]))]
    u = np.array([math.cos(q), math.sin(q)])
    s = P @ u
    return u if s.max() > -s.min() else -u


def _pieces(V, T) -> np.ndarray:
    """For every triangle the number of the piece it belongs to: corners in one place are one corner."""
    span = float(np.ptp(V[T.ravel()], axis=0).max()) or 1.0
    _u, k = np.unique(np.round(V / (span * 1e-5)).astype(np.int64), axis=0, return_inverse=True)
    E, own = k.reshape(-1)[T], np.arange(len(_u))
    while True:
        low = own[E].min(1)
        new = own.copy()
        for c in range(3):
            np.minimum.at(new, own[E[:, c]], low)
            np.minimum.at(new, E[:, c], low)
        new = new[new]
        if (new == own).all():
            return own[E[:, 0]]
        own = new


NO_SHAPE = "This part has no shape to measure"


def _clean(points, triangles) -> tuple:
    """(points, triangles of the big piece and all that lies between its ends, was something left out)."""
    try:
        V, T = np.asarray(points, float).reshape(-1, 3), np.asarray(triangles, int).reshape(-1, 3)
    except (TypeError, ValueError):
        raise ValueError(NO_SHAPE) from None
    if len(V) < 8 or not len(T) or T.min() < 0 or T.max() >= len(V) or not np.isfinite(V[T.ravel()]).all():
        raise ValueError(NO_SHAPE)
    area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    if not area.sum() > 0:
        raise ValueError(NO_SHAPE)
    part = _pieces(V, T)
    ids, k = np.unique(part, return_inverse=True)
    if len(ids) == 1:
        return V, T, False
    skin = np.bincount(k.reshape(-1), area)
    if skin.max() < .5 * skin.sum():                                                  # (triangles that do not hang together: a skin in many pieces)
        return V, T, False
    P = V[T[k == int(np.argmax(skin))].ravel()]
    c = P.mean(0)
    n = np.linalg.eigh((P - c).T @ (P - c))[1][:, 2]
    lo, hi = ((P - c) @ n).min(), ((P - c) @ n).max()
    at = ((V[T] - c) @ n)
    keep = (at.min(1) > lo - .002 * (hi - lo)) & (at.max(1) < hi + .002 * (hi - lo))
    return V, T[keep], bool((~keep).any())


def _root_way(U, T, lo, long, first, d):
    """The way the axis goes at the round end ``lo`` (first = +1: the part lies ahead of it), as a unit vector; None = not to be seen."""
    x = np.unique(T.ravel())
    P = U[x]
    ring = P[np.abs(P[:, 0] - lo) < .30 * d]
    if len(ring) >= 6:                                                # few corners: the end's own ring lies in a plane
        c = ring.mean(0)
        _w, E = np.linalg.eigh((ring - c).T @ (ring - c))
        n = E[:, 0] * (1 if E[0, 0] > 0 else -1)
        if np.abs((ring - c) @ n).max() < .004 * d and n[0] > .9:
            return n
    p, q = (_circle(_skin_only(_cut(U, T, 0, lo + first * f * long)[:, 1:])) if len(_cut(U, T, 0, lo + first * f * long)) >= 8 else (np.zeros(2), 0.0, 9.0) for f in (.006, .026))
    if max(p[2], q[2]) > .005 * d:
        return None
    n = np.array([.020 * long, *((q[0] - p[0]) * first)])
    return n / np.linalg.norm(n)


def find(points, triangles) -> Found:
    """The user's own part: a long one with a round end is a blade, one that stays round is a piece of a tower. ``ValueError`` (a sentence) for anything else.

    Its longest way is its length (of a short, wide tower: the way it is round about); the cut near each end says which one is round."""
    V, T, left = _clean(points, triangles)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    w = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    mid, w = (a + b + c) / 3, w / w.sum()
    m = w @ mid
    _s, E = np.linalg.eigh(((mid - m) * w[:, None]).T @ (mid - m))
    X = V[np.unique(T.ravel())]

    def end(U, at):
        P = _skin_only(_cut(U, T, 0, at)[:, 1:])
        return (*_circle(P), P) if len(P) >= 8 else (np.zeros(2), 0.0, 9.0, P)
    why, found = [], None
    for turn in range(3):
        R = np.roll(E[:, ::-1].T, -turn, 0)                                          # rows: along, across, across
        if np.linalg.det(R) < 0:
            R[2] = -R[2]
        U = (V - m) @ R.T
        lo, hi = ((X - m) @ R.T).min(0), ((X - m) @ R.T).max(0)
        long, wide = hi[0] - lo[0], max(hi[1] - lo[1], hi[2] - lo[2])
        slim = turn == 0 and long >= 2.2 * wide
        if not slim and long < .75 * wide:
            continue
        ends = [end(U, lo[0] + .012 * long), end(U, hi[0] - .012 * long)]
        good = [e[1] > 0 and e[2] < .03 * e[1] for e in ends]
        big = max(ends[0][1], ends[1][1])
        tube = all(good) and min(ends[0][1], ends[1][1]) > .25 * big
        if tube and 2 * big > .5 * wide or slim and any(good):
            found = (turn, slim, tube and 2 * big > .5 * wide)
            break
        if turn == 0 and slim:
            raise ValueError("Neither end of this part is round: no root and no flange to hold it by")
    if found is None:
        size = np.sort(np.ptp((X - m) @ E, axis=0))
        raise ValueError(f"This part is {size[2]:.3g} m long and {size[1]:.3g} m wide: a blade is longer, and a piece of a tower is round at both ends")
    if found[2]:                                                                     # round at both ends: a tower, its wide end first
        k = 0 if ends[0][1] >= ends[1][1] else 1
        what = Tower(round(float(long), 3), round(2 * ends[k][1], 3), round(2 * ends[1 - k][1], 3))
        if wide > 1.3 * 2 * big:
            why.append("It is wider in the middle than at its ends, or bent: is it a piece of a tower?")
    else:
        k = max((i for i in (0, 1) if good[i]), key=lambda i: ends[i][1])
        what = None
    if left:
        why.append("Loose pieces beyond its ends are left out")
    # the round end says which way it lies, better than the whole of a blade that is bent
    n = _root_way(U, T, lo[0] if k == 0 else hi[0], long, 1 if k == 0 else -1, 2 * ends[k][1])
    if n is not None:
        e = np.cross([0, 0, 1.0], n)
        e /= np.linalg.norm(e)
        R = np.stack([n, e, np.cross(n, e)]) @ R
        U = (V - m) @ R.T
        lo, hi = ((X - m) @ R.T).min(0), ((X - m) @ R.T).max(0)
        long = hi[0] - lo[0]
        ends[k] = end(U, lo[0] + .012 * long if k == 0 else hi[0] - .012 * long)
        what = None if what is None else Tower(round(float(long), 3), what.low, what.high)
    d = np.linspace(.01, .99, 50) * long
    at = lo[0] + d if k == 0 else hi[0] - d
    F = np.array([[1 if k == 0 else -1, 0, 0], [0, 1, 0], [0, 0, 1.0]])
    if what is None:
        cuts = [_skin_only(_cut(U, T, 0, x)[:, 1:]) - ends[k][0] for x in at]
        wide = np.array([max(np.ptp(P @ [math.cos(q), math.sin(q)]) for q in np.linspace(0, math.pi, 36, endpoint=False)) if len(P) > 4 else 0 for P in cuts])
        j = int(np.argmax(wide))
        P = cuts[j]
        u = _chord(P)                                                 # the chord there; the axis lies nearer to the leading edge
        what = Blade(round(float(long), 3), round(2 * ends[k][1], 3), round(float(wide.max()), 3), 0.0)
        if wide.max() < 1.05 * 2 * ends[k][1]:
            why.append("It is nowhere wider than at its round end: is it a blade?")
        if not .06 < d[j] / long < .45:
            why.append("Its widest place is not where a blade has it")
    else:
        u = np.array([0.0, 1.0])
        if abs(what.low - what.high) < .01:
            why.append("Both ends are the same: which one goes to the front is a guess")
    # to the load: along -> -x, the chord -> up
    side = np.array([-u[1], u[0]])
    G = np.stack([np.array([-1.0, 0, 0]), np.array([0.0, *side]), np.array([0.0, *u])]) @ F
    if np.linalg.det(G @ R) < 0:                                                      # (a mirror picture is no way to carry it: turned round its own chord instead)
        G[1] = -G[1]
    M = np.eye(4)
    M[:3, :3] = G @ R
    start = m + R.T @ np.array([lo[0] if k == 0 else hi[0], *ends[k][0]])
    M[:3, 3] = -M[:3, :3] @ start
    if what.kind == "blade":                                                          # its far end lies in the saddle as ours does; its tip says to which side it is bent
        S = np.eye(4)
        S[:3, :3] = R.T
        S[:3, 3] = m

        def cut(f):
            C = _cut(U, T, 0, lo[0] + f * long if k == 0 else hi[0] - f * long)
            P = _skin_only(C[:, 1:])
            C = np.concatenate([np.full((len(P), 1), lo[0] + f * long if k == 0 else hi[0] - f * long), P], 1)
            return ((C @ S[:3, :3].T + S[:3, 3]) @ M[:3, :3].T + M[:3, 3])[:, 1:]
        for _again in range(3):
            tip, there = cut(.99), cut(REST)
            if len(tip) < 5 or len(there) < 5:
                why.append("Its far end could not be measured")
                break
            what = Blade(what.long, what.root, what.chord, round(float((tip.min(0) + tip.max(0))[0] / 2 / .99 ** 2.3), 3))
            x, y = _chord(there - [what.aside(REST * what.long), 0]), _chord(what.ring(REST * what.long, 72) - [what.aside(REST * what.long), 0])
            q = math.atan2(x[0], x[1]) - math.atan2(y[0], y[1])
            Q = np.eye(4)
            Q[1:3, 1:3] = [[math.cos(q), -math.sin(q)], [math.sin(q), math.cos(q)]]
            M = Q @ M
    return Found(what, M, not why, tuple(why))


def onto(found: Found, rest: float = 0.0, stands=()) -> np.ndarray:
    """4 x 4 from the user's mesh to where its carrier holds it (from the round end's middle): ``rest`` = metres to where its far end lies (0: held by its root alone), ``stands`` = how it is
    raised and turned. ``trailer_space.Layout.own_load`` gives the place on the trailer."""
    a = math.radians(found.what.straight(rest)) if found.what.kind == "blade" else 0.0
    M = np.eye(4)
    c, s = math.cos(a), math.sin(a)
    M[:2, :2] = [[c, -s], [s, c]]
    M[0, 3] = -found.what.ends[0] / 2 * abs(s)                        # (its root's face stays behind the clamp)
    return along(stands) @ M @ found.place


LIMITS = {"blade": {"length": (20.0, 115.0), "root": (.8, 5.5), "chord": (.8, 6.5)}, "tower": {"length": (5.0, 45.0), "low": (1.8, 5.8), "high": (1.8, 5.8)}}       # what the carriers are made for
_NAMES = {"length": "long", "root": "across at its root", "chord": "wide at its widest place", "low": "across at its lower end", "high": "across at its upper end"}


def choices(what) -> dict:
    """The choices of a trailer that carries it: ``vehicles.change(sp, **choices(found.what))``; the load draws nothing, the user's own part goes there
    (``Layout.own_load``). ``ValueError`` in words when no carrier is made for its size."""
    got = {"length": what.long, **({"root": what.root, "chord": what.chord} if what.kind == "blade" else {"low": what.low, "high": what.high})}
    for n, v in got.items():
        lo, hi = LIMITS[what.kind][n]
        if not lo - .05 <= v <= hi + .05:
            unit = " Is the file in millimetres, and read as metres?" if what.long > 1000 else " Is the file in metres, and read as millimetres?" if what.long < .2 else ""
            raise ValueError(f"This {'blade' if what.kind == 'blade' else 'piece of a tower'} is {v:,.4g} m {_NAMES[n]}; the carriers take {lo:g} to {hi:g} m.{unit}")
        got[n] = min(hi, max(lo, round(v, 1) if n == "length" else _near(v)))
    if what.kind == "blade":
        got["bend"] = max(-6.0, min(6.0, _near(what.bend, .1)))
    return {"load": "wind_own_" + what.kind, **{"load_" + n: v for n, v in got.items()}}
