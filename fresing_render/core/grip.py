"""A tensioner's grip on a cable, without Blender (task 0532c; study 0532 pick 2, notes n4, n5).

A tensioner has two tracks whose **gripping runs** face each other across the cable: the straight runs of their
loops whose pad faces look at each other. Along the overlap of the two rows of pad faces the cable is a straight
piece held in the tensioner (``core.paths.solve_frames(grips=…)``): its middle half a diameter off the pad faces of
the side that stands still, or on the middle plane when both sides close. The pads close on the cable's diameter by
a slide joint (the "squeeze"); the tension steps at each grip (``tension_steps``).

Metres, NumPy only. Everything here takes points in one coordinate system (the caller's: world or a carrier's).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

PARALLEL = math.radians(2.0)    # two runs within this of parallel can face each other …
OPPOSITE = math.radians(5.0)    # … when their outward normals are opposite within this
MOST_GAP = 1.0                  # m: pad faces further apart than this are no grip
SIDEWAYS = 0.1                  # m: the two runs' middle lines may lie this far apart across the cable
NEAR_GRIP = 0.3                 # m: a cable whose skin passes this close to the pad faces runs through the grip …
ALONG = math.radians(5.0)       # … when it runs within this of the grip's line
STRAIGHT = 1e-6                 # a loop's tangents that differ less than this: a straight run


def _unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=np.float64)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n > 0.0, n, 1.0)


@dataclass
class Run:
    """A track's straight run as its pads face out: the pad faces' line, where the cable would lie on them."""
    key: object                 # whatever the caller wants back (the track's key)
    points: np.ndarray          # (N, 3) points of the pad faces along the run (the pin line + the pad height)
    normal: np.ndarray          # (3,) unit: out of the loop, the way the pad faces look
    direction: np.ndarray       # (3,) unit: the way the chain runs there as its travel grows


@dataclass
class Grip:
    """Two runs that face each other across a cable."""
    a: object                   # the first run's key
    b: object                   # the other run's key
    face_a: np.ndarray          # (3,) on a's pad faces, in the middle of the grip (and between the runs across it)
    face_b: np.ndarray          # (3,) on b's pad faces, opposite face_a
    normal: np.ndarray          # (3,) unit, from a's pad faces towards b's
    direction: np.ndarray       # (3,) unit along the grip (a's run direction)
    gap: float                  # m between the pad faces
    length: float               # m: the overlap of the two rows of pad faces
    sign_a: float = 1.0         # +1: run a's chain moves along ``direction`` as its travel grows
    sign_b: float = 1.0         # +1: run b's chain moves along ``direction`` as its travel grows


def straight_runs(A: np.ndarray, X: np.ndarray, least: int = 3) -> list:
    """The straight runs of a closed loop table (``A`` (m, 3) points, ``X`` (m, 3) unit tangents in the order of
    growing travel): a list of index arrays (in order, wrapping round the table's end), each at least ``least``
    points long. A table's tangent is its link's chord (towards the hinge one pitch ahead): a run is where whole links
    lie on the straight, from their first hinges (``runs_of``'s ``reach`` adds the links' length)."""
    A = np.asarray(A, dtype=np.float64)
    X = np.asarray(X, dtype=np.float64)
    m = len(A)
    if m < 2:
        return []
    same = np.linalg.norm(X - np.roll(X, -1, axis=0), axis=1) < STRAIGHT     # i and i + 1 lie on one straight
    if same.all():
        return [np.arange(m)]
    start = int(np.flatnonzero(~same)[0]) + 1                                # begin just after a bend
    runs, cur = [], [start % m]
    for k in range(m):
        i = (start + k) % m
        if same[i]:
            cur.append((i + 1) % m)
        else:
            if len(cur) >= least:
                runs.append(np.array(cur))
            cur = [(i + 1) % m]
    if len(cur) >= least:
        runs.append(np.array(cur))
    return runs


def runs_of(key, A, X, Z, height: float, least: int = 3, reach: tuple | None = None) -> list:
    """Every straight run of a loop table as a ``Run`` whose points lie ``height`` out from the pin line along the
    table's outward normals ``Z`` (the pad faces). A table point is a link's first hinge and its frame; ``reach`` =
    (from, to) is how far along its link (m, from the first hinge, along the travel) a pad's face reaches: the run's
    points then go from its first level frame's ``from`` to its last level frame's ``to`` (task 0532c: without it a
    grip was about a link shorter than the pads that stand level)."""
    A, X, Z = (np.asarray(v, dtype=np.float64) for v in (A, X, Z))
    out = []
    P = A + Z * float(height)
    for idx in straight_runs(A, X, least):
        n = _unit(Z[idx].mean(axis=0))
        u = _unit(P[idx[-1]] - P[idx[0]]) if len(idx) > 1 else _unit(X[idx].mean(axis=0))
        pts = P[idx]
        if reach is not None:
            a = P[idx[0]] + u * float(reach[0])
            b = P[idx[-1]] + u * float(reach[1])
            span = float(np.dot(b - a, u))
            if span > 0.0:
                pts = a + np.outer(np.linspace(0.0, span, max(len(idx), int(math.ceil(span / 0.002)) + 1)), u)
        out.append(Run(key, pts, n, u))
    return out


def facing(a: Run, b: Run, parallel: float = PARALLEL, opposite: float = OPPOSITE, most_gap: float = MOST_GAP,
           sideways: float = SIDEWAYS):
    """The grip of two runs that face each other across a line – parallel within ``parallel``, outward normals
    opposite within ``opposite``, b's pad faces in front of a's (gap 0 … ``most_gap``), their middle lines at most
    ``sideways`` apart across the cable, and overlapping along it – or None."""
    u = _unit(a.direction)
    ub = _unit(b.direction)
    if abs(float(u @ ub)) < math.cos(parallel):
        return None
    n = _unit(a.normal)
    if float(n @ _unit(b.normal)) > -math.cos(opposite):
        return None
    pa, pb = np.asarray(a.points, dtype=np.float64), np.asarray(b.points, dtype=np.float64)
    ma, mb = pa.mean(axis=0), pb.mean(axis=0)
    d = mb - ma
    gap = float(d @ n)
    if not 0.0 < gap <= most_gap:
        return None
    side = d - n * gap - u * float(d @ u)
    if float(np.linalg.norm(side)) > sideways:
        return None
    ta, tb = pa @ u, pb @ u
    lo, hi = max(float(ta.min()), float(tb.min())), min(float(ta.max()), float(tb.max()))
    if hi - lo <= 0.0:
        return None
    mid = 0.5 * (lo + hi)
    face_a = ma + u * (mid - float(ma @ u)) + 0.5 * side
    return Grip(a.key, b.key, face_a, face_a + n * gap, n, u, gap, hi - lo, 1.0, 1.0 if float(u @ ub) > 0.0 else -1.0)


def best_grip(runs_a: list, runs_b: list):
    """The grip of two tracks: of every run of one that faces a run of the other, the pair with the smallest gap;
    None when no runs face each other."""
    best = None
    for ra in runs_a:
        for rb in runs_b:
            g = facing(ra, rb)
            if g is not None and (best is None or g.gap < best.gap):
                best = g
    return best


def middle(g: Grip, diameter: float, closes: str = "b") -> np.ndarray:
    """The cable's middle in the middle of the grip with the pads closed on a cable of ``diameter``: ``closes`` =
    "b" (b's side moves: the cable lies on a's pad faces), "a" (on b's), "both" (on the middle plane)."""
    r = 0.5 * float(diameter)
    if closes == "a":
        return g.face_b - g.normal * r
    if closes == "both":
        return g.face_a + g.normal * (0.5 * g.gap)
    return g.face_a + g.normal * r


def line(g: Grip, diameter: float, closes: str = "b", forward=None) -> tuple:
    """(entry, exit) of the cable's straight through the grip; ``forward`` (3,): the way the cable runs (entry first
    along it; default the grip's direction)."""
    c = middle(g, diameter, closes)
    u = g.direction if forward is None or float(np.asarray(forward, dtype=np.float64) @ g.direction) >= 0.0 \
        else -g.direction
    half = 0.5 * g.length
    return c - u * half, c + u * half


def closing(g: Grip, diameter: float, closes: str = "b") -> dict:
    """How far each side moves towards the cable to close on ``diameter`` (m; negative = it opens):
    {"a": …, "b": …}."""
    total = float(g.gap) - float(diameter)
    if closes == "both":
        return {"a": 0.5 * total, "b": 0.5 * total}
    return {"a": total if closes == "a" else 0.0, "b": total if closes == "b" else 0.0}


def passes(g: Grip, points, diameter: float, reach: float = NEAR_GRIP, along: float = ALONG) -> float:
    """Does a cable (polyline ``points`` (n, 3), its middle) run through the grip? Where it comes nearest the grip's
    middle – as a place along the polyline, ``k + f`` (point k, a share f of the way to point k + 1) – when its skin
    passes within ``reach`` of the pad faces there and it runs within ``along`` of the grip's line, else -1. A long
    straight is one piece of the polyline: its whole length counts."""
    pts = np.asarray(points, dtype=np.float64)
    if len(pts) < 2:
        return -1.0
    centre = g.face_a + g.normal * (0.5 * g.gap)
    a, b = pts[:-1], pts[1:]
    ab = b - a
    ll = np.einsum("ij,ij->i", ab, ab)
    f = np.clip(np.einsum("ij,ij->i", centre - a, ab) / np.maximum(ll, 1e-300), 0.0, 1.0)
    near = a + ab * f[:, None]
    t = (near - centre) @ g.direction
    off = near - centre - np.outer(t, g.direction)
    dist = np.where(np.abs(t) <= 0.5 * g.length, np.linalg.norm(off, axis=1), np.inf)
    k = int(np.argmin(dist + 1e-3 * np.abs(t)))
    if not np.isfinite(dist[k]) or dist[k] > 0.5 * float(g.gap) + reach - 0.5 * float(diameter):
        return -1.0
    if ll[k] <= 0.0 or abs(float(_unit(ab[k]) @ g.direction)) < math.cos(along):
        return -1.0
    return float(k) + float(f[k])


def tension_steps(top: float, back: float, n: int) -> list:
    """Task 0532c (owner's answer 2): the tension at ``n`` grips in a row, numbered from the carousel's side. The
    cable's ``top`` tension (sea side of the last grip) drops to its ``back`` tension (carousel side of the first) in
    even steps: grip i holds (top - back) / n. Returns [(carousel side, sea side, held)] per grip (kN or N, as
    given). A top tension below the back tension: the grips hold nothing (the line pulls ``top`` all through)."""
    if n <= 0:
        return []
    top, back = float(top), float(back)
    if top <= back:
        return [(top, top, 0.0) for _i in range(n)]
    step = (top - back) / n
    return [(back + step * i, back + step * (i + 1), step) for i in range(n)]
