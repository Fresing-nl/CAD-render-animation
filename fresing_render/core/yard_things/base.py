"""How a thing of a quay, a port or a yard is asked for and drawn (task 1015d). Plain Python + NumPy, no Blender.

The words are those of ``tasks/1015/THINGS-API.md`` (task 1015c's things for gardens), so whoever places things asks for
both the same way. ``Thing`` = one line of a family's ``THINGS``; ``Draw`` = what its function draws with, at one of three
levels: "close" (a photo from 1 m), "near" (the normal one) and "far" (some 20 points high in the picture).

**Frame:** metres, z up, the origin on the ground in the middle of the footprint, the front to −y, the back to +y.
**Worn or new is never in the shape:** the shape only says where wear begins (``edge``: 1 on an edge that is knocked, 0 on a
face); how much stands on the thing itself and the material reads it (``blender/yard_looks.py``).
"""

from __future__ import annotations

import contextlib
import functools
import math
import random
from dataclasses import dataclass, field

import numpy as np

CLOSE, NEAR, FAR = "close", "near", "far"
LEVELS = (CLOSE, NEAR, FAR)
#: the most triangles of a thing, by its group
LIMITS = {"small": {CLOSE: 40_000, NEAR: 2_500, FAR: 120}, "middle": {CLOSE: 120_000, NEAR: 9_000, FAR: 300},
          "large": {CLOSE: 250_000, NEAR: 16_000, FAR: 400}}

#: a thing's colour by word (sRGB)
COLOURS = {
    "white": "#e8e8e3", "cream": "#ddd3b4", "grey": "#8b9196", "dark_grey": "#41474c", "black": "#1b1c1e", "blue": "#1f4e8c",
    "light_blue": "#5d93b8", "navy": "#1d2b45", "green": "#2f6a3f", "light_green": "#7aa65a", "red": "#a3251f", "maroon": "#5e2422",
    "orange": "#d8601b", "yellow": "#e8b21c", "rust": "#7a4427", "brown": "#5c4433", "teal": "#1f6f74", "primer": "#84443a",
    "wood": "#a98a5f", "oak": "#8a6a42", "concrete": "#a3a19a", "natural": "#b7a37c", "turquoise": "#3aa79c", "pink": "#c8588a"}


@dataclass(frozen=True)
class Thing:
    """One thing. ``draw(d, a)`` draws it. ``size`` the usual (wide x, deep y[, high z]); ``least`` / ``most`` how far it goes
    (None: a fixed size). ``choices`` {word: (values …)}, the first the usual one. ``forms``: how many different ones the
    number picks from. ``free(a)`` → outlines beside it that stay empty."""
    id: str
    label: str
    draw: object
    size: tuple
    least: tuple | None = None
    most: tuple | None = None
    choices: dict = field(default_factory=dict)
    at_wall: str = "free"
    on: str = "hard"
    colours: object = ("grey",)         # the usual ones, or fn(ask) -> them
    forms: int = 1
    group: str = "middle"
    free: object = None
    flat: bool = False                  # lies on the ground as a mark: nothing to bump into
    words: str = ""                     # other words it is found by


class Args:
    """What a drawing function is told: ``w``, ``d``, ``h``, its choices by word (``a["kind"]``), ``form`` (0 …) and
    ``rnd``, a random generator that always says the same for the same form."""

    def __init__(self, thing: Thing, size, picks: dict, form: int):
        self.w, self.d = float(size[0]), float(size[1])
        self.h = float(size[2]) if len(size) > 2 else 0.0
        self.picks, self.form = picks, form
        self.rnd = random.Random(f"{thing.id} {form}")

    def __getitem__(self, key):
        return self.picks[key]


# ------------------------------------------------------------------------------------------------------- small numbers


def turn_z(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array(((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0)))


def turn_x(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array(((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c)))


def turn_y(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array(((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c)))


def to_axis(axis) -> np.ndarray:
    """A turn that takes z to ``axis``."""
    z = np.asarray(axis, float)
    z = z / np.linalg.norm(z)
    x = np.cross((0.0, 1.0, 0.0), z)
    if np.linalg.norm(x) < 1e-6:
        x = np.array((1.0, 0.0, 0.0))
    x = x / np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


def bend(points, radius: float, steps: int = 4) -> list:
    """A line of points with its corners rounded."""
    P = [np.asarray(p, float) for p in points]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-9 or lv < 1e-9:
            continue
        u, v = u / lu, v / lv
        angle = math.acos(float(np.clip(u @ v, -1, 1)))
        if angle > math.pi - 0.02 or angle < 0.02:
            out.append(b)
            continue
        cut = min(radius / math.tan(angle / 2), 0.48 * lu, 0.48 * lv)
        p, q = b + u * cut, b + v * cut
        for k in range(steps + 1):
            t = k / steps
            out.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    out.append(P[-1])
    return out


def ring(r: float, n: int, z: float = 0.0, first: float = 0.0, x: float = 0.0, y: float = 0.0) -> list:
    return [(x + r * math.cos(first + 2 * math.pi * k / n), y + r * math.sin(first + 2 * math.pi * k / n), z) for k in range(n)]


def smooth_line(points, k: int = 6, closed: bool = False) -> list:
    """A soft line through the points (Catmull–Rom)."""
    P = np.asarray(points, float)
    n = len(P)
    if n < 3:
        return [tuple(p) for p in P]
    at = (lambda i: P[i % n]) if closed else (lambda i: P[min(max(i, 0), n - 1)])
    t = np.linspace(0, 1, k, endpoint=False)[:, None]
    out = []
    for i in range(n if closed else n - 1):
        a, b, c, e = at(i - 1), at(i), at(i + 1), at(i + 2)
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t ** 2 + (3 * b - a - 3 * c + e) * t ** 3))
    out = np.concatenate(out)
    return list(out) if closed else [*out, P[-1]]


@functools.lru_cache(maxsize=4)
def _round_box(k: int) -> tuple:
    """A box with round edges as (side, inset?, normal, faces, edge) – the same for every size (``Draw.box``)."""
    line = [(-1, 0, -math.tan(math.pi / 4 * (1 - i / k))) for i in range(k + 1)] + [(-1, 1, 0.0)]
    line += [(-c, i, -o) for c, i, o in reversed(line)]
    m, keys, rows, faces = len(line), {}, [], []
    for ax in range(3):
        for s in (-1, 1):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            idx = np.zeros((m, m), int)
            for i, (cu, iu, ou) in enumerate(line):
                for j, (cv, iv, ov) in enumerate(line):
                    side, ins, nrm = [0, 0, 0], [0, 0, 0], [0.0, 0.0, 0.0]
                    side[ax], side[u], side[v] = s, cu, cv
                    ins[u], ins[v] = iu, iv
                    nrm[ax], nrm[u], nrm[v] = float(s), ou, ov
                    ln = math.sqrt(sum(q * q for q in nrm))
                    nrm = [round(q / ln, 9) for q in nrm]
                    key = (*side, *ins, *nrm)
                    if key not in keys:
                        keys[key] = len(rows)
                        flat = iu + iv
                        rows.append((side, ins, nrm, 1.0 if flat == 0 else 0.55 if (ou, ov) == (0.0, 0.0) and flat < 2 else 0.0))
                    idx[i, j] = keys[key]
            q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
            faces.append(q if s > 0 else q[:, ::-1])
    return (np.array([r[0] for r in rows], float), np.array([r[1] for r in rows], float), np.array([r[2] for r in rows], float),
            np.concatenate(faces), np.array([r[3] for r in rows], float))


@functools.lru_cache(maxsize=1)
def _cut_box() -> tuple:
    """A box with its edges cut off: 24 points as (side, which axis they are flush with), faces, edge per face."""
    pts, at = [], {}
    for ax in range(3):
        for s in (-1, 1):
            for su in (-1, 1):
                for sv in (-1, 1):
                    side = [0, 0, 0]
                    side[ax], side[(ax + 1) % 3], side[(ax + 2) % 3] = s, su, sv
                    at[(ax, tuple(side))] = len(pts)
                    pts.append((side, [0 if i == ax else 1 for i in range(3)]))
    main, cut, tips = [], [], []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for s in (-1, 1):
            f = []
            for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                side = [0, 0, 0]
                side[ax], side[u], side[v] = s, su, sv
                f.append(at[(ax, tuple(side))])
            main.append(f if s > 0 else f[::-1])
        for su in (-1, 1):                                       # the edges along ``ax``
            for sv in (-1, 1):
                a, b = [0, 0, 0], [0, 0, 0]
                a[ax], a[u], a[v] = -1, su, sv
                b[ax], b[u], b[v] = 1, su, sv
                f = [at[(u, tuple(a))], at[(u, tuple(b))], at[(v, tuple(b))], at[(v, tuple(a))]]
                cut.append(f if su * sv < 0 else f[::-1])
    for side in [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]:
        f = [at[(0, side)], at[(1, side)], at[(2, side)]]
        tips.append(f if side[0] * side[1] * side[2] > 0 else f[::-1])
    return np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float), np.array(main), np.array(cut), np.array(tips)


_PLAIN = np.array(((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))
_CORNERS = np.array(((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), float)


# ------------------------------------------------------------------------------------------------------------- drawing


@dataclass
class Mesh:
    """What was drawn: ``verts`` (n, 3), ``sizes`` corners per face, ``loops``, ``look`` per face (counts in ``looks``), ``soft``
    per face, ``tone`` per face (0 … 1, one number a piece: boards differ), ``uv`` and ``edge`` per corner."""
    verts: np.ndarray
    sizes: np.ndarray
    loops: np.ndarray
    look: np.ndarray
    soft: np.ndarray
    tone: np.ndarray
    uv: np.ndarray
    edge: np.ndarray
    looks: tuple

    @property
    def triangles(self) -> int:
        return int((self.sizes - 2).sum())

    def box(self) -> tuple:
        return (self.verts.min(0), self.verts.max(0)) if len(self.verts) else (np.zeros(3), np.zeros(3))


class Draw:
    """Draws one level of a thing. Every call takes a look by word first (``looks.LOOKS``)."""

    def __init__(self, level: str = NEAR, seed: int = 0, thrift: int = 0):
        self.level = level
        self.thrift = thrift                 # 0 … 3: how much is saved on round and small things (one with very many parts)
        self.close, self.near, self.far = level == CLOSE, level == NEAR, level == FAR
        self.fine = not self.far
        self._M = [np.eye(4)]
        self._rnd = random.Random(seed)
        self._v, self._sizes, self._loops, self._look, self._soft, self._tone, self._uv, self._edge = ([] for _ in range(8))
        self._n = 0
        self._looks: dict = {}

    # ---- where

    @contextlib.contextmanager
    def put(self, at=(0.0, 0.0, 0.0), turn: float = 0.0, tip: float = 0.0, roll: float = 0.0, axis=None, scale=1.0):
        """What is drawn inside stands at ``at``, turned about z, tipped about x, rolled about y (or with its z along ``axis``)."""
        M = np.eye(4)
        R = turn_z(turn) @ turn_x(tip) @ turn_y(roll)
        if axis is not None:
            R = to_axis(axis) @ R
        M[:3, :3] = R @ np.diag(np.broadcast_to(np.asarray(scale, float), 3))
        M[:3, 3] = at
        self._M.append(self._M[-1] @ M)
        try:
            yield self
        finally:
            self._M.pop()

    def n(self, near: int, close: int | None = None, far: int = 5) -> int:
        """How many sides a round thing gets at this level."""
        return far if self.far else near if self.near else close or near * 2

    def _less(self, n: int, least: int) -> int:
        return max(min(n, least), round(n * (1.0, 0.7, 0.5, 0.34)[self.thrift]))

    # ---- the one way in

    def add(self, look: str, V, faces, soft=True, uv=None, edge=None, grain: int = 0, tone: float | None = None) -> None:
        """Points and faces ((m, k) arrays or a list of corner lists). ``uv`` / ``edge`` per corner, in the order of the faces;
        without ``uv`` the faces are laid out in metres, the grain along axis ``grain``."""
        V = np.asarray(V, float).reshape(-1, 3)
        blocks = [faces] if isinstance(faces, np.ndarray) else [np.asarray([f]) for f in faces]
        blocks = [b for b in blocks if len(b)]
        if not blocks:
            return
        loops = np.concatenate([b.ravel() for b in blocks]).astype(np.int64)
        sizes = np.concatenate([np.full(len(b), b.shape[1]) for b in blocks]).astype(np.int32)
        if uv is None:
            uv = np.concatenate([self._flat(V, b, grain) for b in blocks])
            uv = uv + np.array((self._rnd.random() * 7.0, self._rnd.random() * 3.0))
        M = self._M[-1]
        if np.linalg.det(M[:3, :3]) < 0:                          # mirrored: turn the faces round
            at = 0
            keep = np.arange(len(loops))
            for k in sizes:
                keep[at:at + k] = keep[at:at + k][::-1]
                at += k
            loops, uv = loops[keep], np.asarray(uv, float)[keep]
            edge = None if edge is None else np.broadcast_to(np.asarray(edge, float), len(loops))[keep]
        self._v.append(V @ M[:3, :3].T + M[:3, 3])
        self._sizes.append(sizes)
        self._loops.append(loops + self._n)
        self._look.append(np.full(len(sizes), self._looks.setdefault(look, len(self._looks)), np.int32))
        self._soft.append(np.broadcast_to(np.asarray(soft, bool), len(sizes)).copy())
        self._tone.append(np.full(len(sizes), self._rnd.random() if tone is None else tone))
        self._uv.append(np.asarray(uv, float).reshape(-1, 2))
        self._edge.append(np.zeros(len(loops)) if edge is None else np.broadcast_to(np.asarray(edge, float), len(loops)).copy())
        self._n += len(V)

    @staticmethod
    def _flat(V, F, grain: int) -> np.ndarray:
        P = V[F]
        nrm = np.zeros((len(F), 3))
        for k in range(1, F.shape[1] - 1):
            nrm += np.cross(P[:, k] - P[:, 0], P[:, k + 1] - P[:, 0])
        ax = np.abs(nrm).argmax(1)
        u = np.where(ax == grain, (grain + 1) % 3, grain)
        w = 3 - ax - u
        rows = np.arange(len(F))[:, None]
        cols = np.arange(F.shape[1])[None]
        return np.stack([P[rows, cols, u[:, None]], P[rows, cols, w[:, None]]], -1).reshape(-1, 2)

    # ---- shapes

    def box(self, look: str, size, at=(0.0, 0.0, 0.0), turn=0.0, tip=0.0, roll=0.0, r: float | None = None, mid: bool = False, tone=None) -> None:
        """A box standing on ``at`` (the middle of its bottom; ``mid``: its own middle). ``r`` = how round its edges are."""
        h = np.asarray(size, float) / 2
        if turn or tip or roll:
            with self.put(at, turn, tip, roll):
                return self.box(look, size, (0, 0, 0), r=r, mid=mid, tone=tone)
        o = np.asarray(at, float) + (0.0, 0.0, 0.0 if mid else h[2])
        grain = int(h.argmax())
        r = min(0.004 if r is None else r, 0.45 * float(h.min()))
        save = self.thrift + (0 if self.close else 1)
        if self.far or r < 0.0008 or save >= 3 or (save == 2 and float(h.max()) < 0.12) or (self.near and float(h.max()) < 0.03):
            return self.add(look, _CORNERS * h + o, _PLAIN, soft=False, grain=grain, tone=tone)
        if save:
            side, flush, main, cut, tips = _cut_box()
            V = side * (h - flush * r) + o
            F = [*main, *cut, *tips]
            edge = np.concatenate([np.zeros(24), np.ones(48 + 24)])
            return self.add(look, V, F, soft=False, grain=grain, edge=edge, tone=tone)
        side, ins, nrm, F, edge = _round_box(2)
        inset = np.minimum(0.012, 0.3 * (h - r))
        V = side * (h - r - ins * inset) + nrm * r + o
        self.add(look, V, F, grain=grain, edge=edge[F].ravel(), tone=tone)

    def tube(self, look: str, points, r, n: int = 10, closed: bool = False, caps: bool = True, edge: float = 0.0, tone=None) -> None:
        """A round bar or pipe along the points (``r`` a number or one a point)."""
        P = np.asarray(points, float)
        keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-7]
        P = P[keep]
        if closed and len(P) > 2 and np.linalg.norm(P[0] - P[-1]) < 1e-7:
            P, keep = P[:-1], keep[:-1]
        m = len(P)
        if m < 2:
            return
        R = np.broadcast_to(np.asarray(r, float), len(keep))[keep] if np.ndim(r) else np.full(m, float(r))
        n = self._less(n if self.near else 2 * n if self.close else min(n, 5), 4 if self.thrift < 3 else 3)
        most = 8 if self.thrift < 2 else 6 if closed else 4
        if self.far and m > most and not np.ndim(r):
            pick = np.unique(np.linspace(0, m - (1 if not closed else 0), most, endpoint=not closed).astype(int).clip(0, m - 1))
            P, R = P[pick], R[pick]
            m = len(P)
        before, after = (np.roll(P, 1, 0), np.roll(P, -1, 0)) if closed else (np.vstack([P[:1], P[:-1]]), np.vstack([P[1:], P[-1:]]))
        a, b = P - before, after - P
        la, lb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
        a = a / np.where(la > 0, la, 1)[:, None]
        b = b / np.where(lb > 0, lb, 1)[:, None]
        T = a + b
        T = T / np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
        wide = 1.0 / np.clip(np.where((la > 0) & (lb > 0), np.einsum("ij,ij->i", T, b), 1.0), 0.5, 1.0)
        X = np.zeros((m, 3))
        x = np.cross(T[0], (0.0, 0.0, 1.0))
        if np.linalg.norm(x) < 1e-3:
            x = np.cross(T[0], (0.0, 1.0, 0.0))
        for i in range(m):
            x = x - T[i] * (x @ T[i])
            x = x / max(np.linalg.norm(x), 1e-9)
            X[i] = x
        Y = np.cross(T, X)
        ang = 2 * math.pi * np.arange(n) / n
        if closed:                                                   # the frame comes back turned: spread that over the ring
            back = X[-1] - T[0] * (X[-1] @ T[0])
            off = math.atan2(back @ Y[0], back @ X[0])
            ang = ang[None] - off * (np.arange(m) / m)[:, None]
        else:
            ang = np.broadcast_to(ang, (m, n))
        # (a mitre: wider across the bend's plane only)
        bendy = b - a
        ln = np.linalg.norm(bendy, axis=1)
        bendy = np.where(ln[:, None] > 1e-6, bendy / np.maximum(ln, 1e-9)[:, None], 0.0)
        D = np.cos(ang)[..., None] * X[:, None] + np.sin(ang)[..., None] * Y[:, None]
        D = D + bendy[:, None] * np.einsum("ijk,ik->ij", D, bendy)[..., None] * (wide - 1.0)[:, None, None]
        V = (P[:, None] + D * R[:, None, None]).reshape(-1, 3)
        rows = m if closed else m - 1
        i, j = np.meshgrid(np.arange(rows), np.arange(n), indexing="ij")
        i2, j2 = (i + 1) % m, (j + 1) % n
        F = np.stack([i * n + j, i * n + j2, i2 * n + j2, i2 * n + j], -1).reshape(-1, 4)
        s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]
        girth = 2 * math.pi * float(R.mean()) / n
        uv = np.stack([np.stack([s[i], s[i], s[i + 1], s[i + 1]], -1), np.stack([j, j + 1, j + 1, j], -1) * girth], -1).reshape(-1, 2)
        uv = uv + self._rnd.random() * 5.0
        tone = self._rnd.random() if tone is None else tone
        self.add(look, V, F, uv=uv, edge=edge, tone=tone)
        if caps and not closed:
            self.add(look, V[:n], [list(range(n))[::-1]], soft=False, tone=tone)
            self.add(look, V[-n:], [list(range(n))], soft=False, tone=tone)

    def rod(self, look: str, a, b, r: float, n: int = 8, **more) -> None:
        self.tube(look, (a, b), r, n, **more)

    def turned(self, look: str, profile, at=(0.0, 0.0, 0.0), axis=None, n: int = 20, edge=None, part: tuple | None = None, tone=None) -> None:
        """A turned thing: ``profile`` [(radius, height) …] from the bottom up its outside (and down its inside), about z or
        ``axis``. ``part`` (from, to) in degrees: not all the way round."""
        n = self._less(n if self.near else 2 * n if self.close else min(n, 8), 8 if self.fine else 5)
        prof = np.asarray(profile, float)
        whole = part is None
        a0, a1 = (0.0, 2 * math.pi) if whole else (math.radians(part[0]), math.radians(part[1]))
        cols = n if whole else n + 1
        ang = a0 + (a1 - a0) * np.arange(cols) / n
        V = np.stack([np.outer(prof[:, 0], np.cos(ang)), np.outer(prof[:, 0], np.sin(ang)), np.repeat(prof[:, 1:2], cols, 1)], -1)
        m = len(prof)
        i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij")
        j2 = (j + 1) % cols
        F = np.stack([i * cols + j, i * cols + j2, (i + 1) * cols + j2, (i + 1) * cols + j], -1).reshape(-1, 4)
        s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
        rr = max(float(prof[:, 0].max()), 1e-3) * (a1 - a0) / n
        uv = np.stack([np.stack([j, j + 1, j + 1, j], -1) * rr, np.stack([s[i], s[i], s[i + 1], s[i + 1]], -1)], -1).reshape(-1, 2)
        e = None
        if edge is not None:
            e = np.asarray(edge, float)
            e = np.stack([e[i], e[i], e[i + 1], e[i + 1]], -1).ravel()
        V = V.reshape(-1, 3)
        P = V[F]
        area = np.linalg.norm(np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]), axis=1)
        good = area > 1e-10                                         # (a point on the axis: no face there)
        F, corner = F[good], np.repeat(good, 4)
        with self.put(at, axis=axis):
            self.add(look, V, F, uv=(uv + self._rnd.random() * 5)[corner], edge=None if e is None else e[corner], tone=tone)

    def drum(self, look: str, r: float, h: float, at=(0.0, 0.0, 0.0), axis=None, n: int = 20, round_: float = 0.004, tone=None) -> None:
        """A closed cylinder standing on ``at``, its edges a little round."""
        q = min(round_, 0.3 * r, 0.3 * h)
        if self.far:
            prof, e = [(0, 0), (r, 0), (r, h), (0, h)], None
        else:
            prof, e = [(0, 0), (r - q, 0), (r, q), (r, h - q), (r - q, h), (0, h)], (0, 1, 1, 1, 1, 0)
            e = (0, .8, .8, .8, .8, 0) if self.close else (0, 0.3, 0.3, 0.3, 0.3, 0)
        self.turned(look, prof, at, axis, n, edge=e, tone=tone)

    def prism(self, look: str, outline, h: float, at=(0.0, 0.0, 0.0), axis=None, turn: float = 0.0, soft: bool = False, caps: bool = True,
              grain: int = 0, edge: float = 0.0, tone=None) -> None:
        """An outline (anticlockwise, x / y) pulled up by ``h``."""
        Q = np.asarray(outline, float)
        k = len(Q)
        V = np.concatenate([np.c_[Q, np.zeros(k)], np.c_[Q, np.full(k, h)]])
        j = np.arange(k)
        sides = np.stack([j, (j + 1) % k, k + (j + 1) % k, k + j], -1)
        tone = self._rnd.random() if tone is None else tone
        with self.put(at, turn=turn, axis=axis):
            self.add(look, V, sides, soft=soft, grain=2 if grain == 2 else grain, tone=tone, edge=edge)
            if caps:
                self.add(look, V, [list(range(k))[::-1], list(range(k, 2 * k))], soft=False, grain=grain, tone=tone)

    def bar(self, look: str, kind: str, size, a, b, up=(0.0, 0.0, 1.0), tone=None) -> None:
        """A steel section from ``a`` to ``b``: "I" / "U" / "T" (high, wide, web, flange), "L" (leg, leg, thick), "RHS" (high, wide),
        "FLAT" (high, thick). ``up`` = where its height points."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        z = b - a
        ln = float(np.linalg.norm(z))
        if ln < 1e-6:
            return
        z = z / ln
        y = np.asarray(up, float) - z * (np.asarray(up, float) @ z)
        if np.linalg.norm(y) < 1e-6:
            y = np.array((0.0, 1.0, 0.0)) - z * z[1]
        y = y / np.linalg.norm(y)
        M = np.eye(4)
        M[:3, :3] = np.stack([np.cross(y, z), y, z], 1)
        M[:3, 3] = a
        h, w = float(size[0]), float(size[1])
        self._M.append(self._M[-1] @ M)
        try:
            if kind in ("RHS", "FLAT") or self.far:
                w = max(w, 0.02) if self.far else w
                self.box(look, (w, h, ln), r=min(0.15 * min(w, h), 0.008) if kind == "RHS" else 0.001, tone=tone)
            else:
                self.prism(look, section(kind, size), ln, grain=2, tone=tone, edge=0.25)
        finally:
            self._M.pop()

    def grid(self, look: str, X, Y, Z, soft: bool = True, edge=None, tone=None, floor: float | None = None) -> None:
        """A surface over a grid of places (all (rows, columns)). ``floor``: nothing is drawn where it lies lower than that."""
        X, Y, Z = (np.asarray(q, float) for q in (X, Y, Z))
        r, c = Z.shape
        V = np.stack([X, Y, Z], -1).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(r - 1), np.arange(c - 1), indexing="ij")
        F = np.stack([i * c + j, i * c + j + 1, (i + 1) * c + j + 1, (i + 1) * c + j], -1).reshape(-1, 4)
        if floor is not None:
            F = F[V[F][:, :, 2].max(1) > floor]
            V = np.maximum(V, (-1e9, -1e9, -.03))
        flat = V[F]
        if np.cross(flat[:, 2] - flat[:, 0], flat[:, 3] - flat[:, 1])[:, 2].sum() < 0:
            F = F[:, ::-1]
        self.add(look, V, F, soft=soft, edge=None if edge is None else np.asarray(edge, float).reshape(-1)[F].ravel(), tone=tone)

    def panel(self, look: str, w: float, h: float, at=(0.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0), up=(0.0, 0.0, 1.0), both: bool = False) -> None:
        """A flat sheet w x h round ``at``, seen from where ``normal`` points (``both``: from the back too)."""
        N = np.asarray(normal, float) / np.linalg.norm(normal)
        U = np.asarray(up, float) - N * (np.asarray(up, float) @ N)
        U = U / np.linalg.norm(U)
        X = np.cross(U, N)
        V = np.array([np.asarray(at, float) + X * x * w / 2 + U * y * h / 2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        uv = np.array(((0, 0), (w, 0), (w, h), (0, h)), float)
        self.add(look, V, [[0, 1, 2, 3]], soft=False, uv=uv)
        if both:
            self.add(look, V - N * 0.0004, [[3, 2, 1, 0]], soft=False, uv=uv[::-1])

    def waves(self, look: str, w: float, h: float, at=(0.0, 0.0, 0.0), turn: float = 0.0, pitch: float = 0.2, deep: float = 0.04, along: bool = False,
              flat: float = 0.3) -> None:
        """A corrugated sheet standing on ``at``, seen from −y (its waves upright; ``along``: lying)."""
        if self.far:
            with self.put(at, turn):
                return self.panel(look, w, h, (0, 0, h / 2))
        long, high = (h, w) if along else (w, h)
        n = max(1, round(long / pitch))
        p = long / n
        xs, ys = [], []
        for k in range(n):
            for u, y in ((0.0, 0.0), (flat, 0.0), (0.5, deep), (0.5 + flat, deep)):
                xs.append(-long / 2 + (k + u) * p)
                ys.append(y)
        xs.append(long / 2)
        ys.append(0.0)
        X, Y = np.array(xs), np.array(ys)
        k = len(X)
        if along:
            V = np.concatenate([np.c_[np.full(k, -high / 2), Y, X + h / 2], np.c_[np.full(k, high / 2), Y, X + h / 2]])
            j = np.arange(k - 1)
            F = np.stack([j, k + j, k + j + 1, j + 1], -1)
        else:
            V = np.concatenate([np.c_[X, Y, np.zeros(k)], np.c_[X, Y, np.full(k, high)]])
            j = np.arange(k - 1)
            F = np.stack([j, j + 1, k + j + 1, k + j], -1)
        with self.put(at, turn):
            self.add(look, V, F, soft=False)

    def chain(self, look: str, points, d: float, tone=None) -> None:
        """A chain of round bar ``d`` along the points (far: a bar)."""
        if self.far:
            return self.tube(look, points, 1.4 * d, 4)
        P = np.asarray(points, float)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        step = 3.0 * d
        n = max(1, int(s[-1] / step))
        at = np.stack([np.interp((np.arange(n + 1)) * s[-1] / n, s, P[:, k]) for k in range(3)], 1)
        k, sides = ((12, 8), (8, 6), (6, 4), (6, 4))[self.thrift] if self.close else (6, 4)
        half = [((0.8 * d) * math.cos(t), 0.95 * d + 0.8 * d * math.sin(t)) for t in np.linspace(0, math.pi, k // 2 + 1)]
        path = np.array([*half, *[(-x, -y) for x, y in half]])
        for i in range(n):
            c, z = (at[i] + at[i + 1]) / 2, at[i + 1] - at[i]
            R = to_axis(z)
            x, y = (R[:, 0], R[:, 2]) if i % 2 else (R[:, 1], R[:, 2])
            self._ring(look, c + path[:, :1] * x + path[:, 1:] * y, d / 2, sides)

    def _ring(self, look, P, r, n) -> None:
        """A closed bar of exactly ``n`` sides."""
        level, self.level = (self.close, self.near, self.far), self.level
        self.close, self.near, self.far = False, True, False
        try:
            self.tube(look, P, r, n, closed=True)
        finally:
            self.close, self.near, self.far = level

    def rope(self, look: str, points, r: float, n: int = 6, closed: bool = False) -> None:
        """A laid rope: three strands when seen from close by, else a round line with the lay in its look."""
        P = np.asarray(points, float)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        lay = 7.0 * r
        if not self.close or s[-1] / lay * 3 * 7 * 12 > 60_000:
            level = self.near
            if self.close:
                return self._even(look, P, r, 10, closed)
            assert level or self.far
            return self.tube(look, P, r, n, closed=closed)
        m = max(8, int(s[-1] / lay * 7))
        t = np.linspace(0, s[-1], m)
        Q = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)
        T = np.gradient(Q, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        X = np.cross(T, (0.0, 0.0, 1.0))
        poor = np.linalg.norm(X, axis=1) < 0.2
        X[poor] = np.cross(T[poor], (1.0, 0.0, 0.0))
        X /= np.linalg.norm(X, axis=1)[:, None]
        Y = np.cross(T, X)
        for k in range(3):
            a = 2 * math.pi * (t / lay + k / 3)
            self._even(look, Q + 0.48 * r * (np.cos(a)[:, None] * X + np.sin(a)[:, None] * Y), 0.55 * r, 6, False)

    def _even(self, look, P, r, n, closed) -> None:
        level = (self.close, self.near)
        self.close, self.near = False, True
        try:
            self.tube(look, P, r, n, closed=closed)
        finally:
            self.close, self.near = level

    def ball(self, look: str, r: float, at, n: int = 12, squash: float = 1.0) -> None:
        m = max(3, (n if self.near else 2 * n if self.close else 6) // 2)
        prof = [(r * math.sin(math.pi * k / m), -r * squash * math.cos(math.pi * k / m)) for k in range(m + 1)]
        self.turned(look, prof, at, None, n)

    def bolt(self, look: str = "zinc", at=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0), d: float = 0.016, long: float = 0.0) -> None:
        """A hexagon head (or a nut on ``long`` m of thread) with its washer. Only when it is large enough to be seen."""
        if self.far or (self.near and d < 0.02):
            return
        w = 0.93 * d
        hexa = [(w * math.cos(math.pi / 3 * k), w * math.sin(math.pi / 3 * k)) for k in range(6)]
        with self.put(at, axis=axis):
            if self.near:
                return self.prism(look, hexa, 0.75 * d)
            self._even_turned(look, [(0, 0), (1.15 * d, 0), (1.15 * d, 0.13 * d), (0, 0.13 * d)], 18)
            self.prism(look, hexa, 0.6 * d, (0, 0, 0.13 * d), edge=0.8)
            self._even_turned(look, [(0.93 * w, 0.73 * d), (0.8 * w, 0.85 * d), (0, 0.85 * d)], 18)
            if long:
                self._even_turned(look, [(0.5 * d, 0.8 * d), (0.5 * d, long - 0.08 * d), (0.42 * d, long), (0, long)], 12)

    def _even_turned(self, look, prof, n) -> None:
        level = (self.close, self.near)
        self.close, self.near = False, True
        try:
            self.turned(look, prof, n=n)
        finally:
            self.close, self.near = level

    def text(self, look: str, words: str, high: float, at, normal=(0.0, -1.0, 0.0), up=(0.0, 0.0, 1.0), bold: float = 0.16,
             bow: float = 0.0) -> None:
        """Stencilled or painted letters round ``at``; none where they could not be read. ``bow``: on a tank of that radius (lying; standing: −radius)."""
        if self.far or (self.near and high < 0.035):
            return
        glyphs = _glyphs()
        N = np.asarray(normal, float) / np.linalg.norm(normal)
        U = np.asarray(up, float) - N * (np.asarray(up, float) @ N)
        U = U / np.linalg.norm(U)
        X = np.cross(U, N)
        quads, x = [], 0.0
        for ch in words.upper():
            if ch == ".":
                quads.append(((x, 0.06), (x + 0.16, 0.06), bold))
            lines = glyphs.get(ch)
            if not lines:
                x += 0.36 if ch in ". " else 0.0
                continue
            wide = 0.10 if ch in "I1" else 0.62 if ch not in "MW" else 0.84
            for line in lines:
                for a, b in zip(line, line[1:]):
                    quads.append(((x + a[0] * wide, a[1]), (x + b[0] * wide, b[1]), bold))
            x += wide + 0.34
        width = max(x - 0.34, 0.1)
        V, F = [], []
        if bow:                                                    # (short pieces follow the round)
            quads = [(tuple(np.array(a) + (np.array(b) - a) * i / 4), tuple(np.array(a) + (np.array(b) - a) * (i + 1) / 4), w) for a, b, w in quads for i in range(4)]
        for a, b, w in quads:
            a, b = np.array(a), np.array(b)
            t = b - a
            t = t / max(np.linalg.norm(t), 1e-6)
            s = np.array((-t[1], t[0])) * w / 2
            a, b = a - t * w * 0.38, b + t * w * 0.38
            k = len(V)
            V += [a - s, b - s, b + s, a + s]
            F.append((k, k + 1, k + 2, k + 3))
        if not V:
            return
        Q = (np.array(V) - (width / 2, 0.5)) * high
        lift = 0.0015 + np.repeat(np.arange(len(F)), 4)[:, None] % 7 * 0.0004 * high      # (strokes that cross never share a plane)
        if bow:
            lift = lift + 0.001 - abs(bow) + np.sqrt(np.maximum(bow * bow - Q[:, 1 if bow > 0 else 0][:, None] ** 2, 0.0))
        self.add(look, np.asarray(at, float) + N * lift + Q[:, :1] * X + Q[:, 1:] * U, np.array(F), soft=False, uv=Q[np.array(F).ravel()])

    def shapes(self, rows, looks: dict) -> None:
        """Shapes of ``core/surroundings.py`` (Box, Beam, Tube, Sphere, Loft, Quad), their materials by ``looks``."""
        from .. import surroundings as S
        for s in rows:
            look = looks[s.mat]
            if isinstance(s, S.Box):
                self.box(look, (s.sx, s.sy, s.sz), (s.x, s.y, s.z), turn=math.degrees(s.rot), r=0.002)
            elif isinstance(s, S.Beam):
                self.bar(look, "FLAT", (s.h, s.w), s.p0, s.p1)
            elif isinstance(s, S.Tube):
                self.tube(look, (s.p0, s.p1), s.r, max(4, s.seg if self.near else s.seg // 2 + 2))
            elif isinstance(s, S.Sphere):
                self.ball(look, s.r, s.c, s.seg)
            elif isinstance(s, S.Quad):
                self.add(look, np.asarray(s.pts, float), [list(range(len(s.pts)))], soft=False)
            elif isinstance(s, S.Loft):
                R = np.asarray(s.rings, float)
                m, n = R.shape[:2]
                w = n if s.closed else n - 1
                i, j = np.meshgrid(np.arange(m - 1), np.arange(w), indexing="ij")
                F = np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], -1).reshape(-1, 4)
                V = R.reshape(-1, 3)
                faces = list(F)
                if s.closed:
                    P = V[F]
                    nrm = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1])
                    out = float(np.einsum("ij,ij->", nrm, P.mean(1) - V.mean(0))) >= 0
                    if s.caps:
                        faces += [list(range(n))[::-1], [(m - 1) * n + q for q in range(n)]]
                    if not out:
                        faces = [list(f)[::-1] for f in faces]
                self.add(look, V, faces, soft=s.smooth)

    # ---- the result

    def triangles(self) -> int:
        return sum(len(q) - 2 * len(k) for q, k in zip(self._loops, self._sizes))

    def settle(self, since: int) -> None:
        """What was drawn since ``since`` = ``len(d._v)`` is set down on the ground."""
        if len(self._v) > since:
            low = min(float(V[:, 2].min()) for V in self._v[since:])
            self._v[since:] = [V - (0.0, 0.0, low) for V in self._v[since:]]

    def keep(self, most: int) -> None:
        """Leaves the smallest pieces away until no more than ``most`` triangles are left."""
        over = self.triangles() - most
        if over <= 0:
            return
        size = []
        for i, V in enumerate(self._v):
            e = np.sort(np.ptp(V, axis=0))
            size.append((float(e[2] * max(e[1], 1e-4)), i))
        gone, stays = set(), set()
        lo, hi = np.array([V.min(0) for V in self._v]), np.array([V.max(0) for V in self._v])
        near = 0.06 * (hi.max(0) - lo.min(0))
        weight = np.array([w for w, _ in size])
        for reach in (*(lo < lo.min(0) + near).T, *(hi > hi.max(0) - near).T):     # on each side the largest piece that makes its size
            stays.add(int(np.argmax(np.where(reach, weight, -1.0))))
        for _, i in sorted(size, key=lambda q: (q[1] in stays, q)):
            if over <= 0:
                break
            over -= len(self._loops[i]) - 2 * len(self._sizes[i])
            gone.add(i)
        at, n = 0, 0
        for i, V in enumerate(self._v):
            if i not in gone:
                self._loops[i] = self._loops[i] - at + n
                n += len(V)
            at += len(V)
        stay = [i for i in range(len(self._v)) if i not in gone]
        for k in ("_v", "_sizes", "_loops", "_look", "_soft", "_tone", "_uv", "_edge"):
            setattr(self, k, [getattr(self, k)[i] for i in stay])
        self._n = n

    def mesh(self) -> Mesh:
        if not self._v:
            z = np.zeros(0)
            return Mesh(np.zeros((0, 3)), z.astype(np.int32), z.astype(np.int64), z.astype(np.int32), z.astype(bool), z, np.zeros((0, 2)), z, ())
        cat = np.concatenate
        return Mesh(cat(self._v), cat(self._sizes), cat(self._loops), cat(self._look), cat(self._soft), cat(self._tone), cat(self._uv),
                    cat(self._edge), tuple(self._looks))


def dished(r: float, L: float, deep: float = .3, n: int = 7) -> list:
    """A lying tank's outline with its two round ends."""
    e = [(r * math.sin(t), deep * r * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, n)]
    return e + [(q, L - z) for q, z in e[::-1]]


def section(kind: str, size) -> list:
    """A steel section's outline round its middle, anticlockwise, its height along y."""
    h, w = size[0] / 2, size[1] / 2
    if kind == "L":
        t = size[2]
        return [(-w, -h), (w, -h), (w, -h + t), (-w + t, -h + t), (-w + t, h), (-w, h)]
    t, f = size[2] / 2, size[3]
    if kind == "I":
        return [(-w, -h), (w, -h), (w, -h + f), (t, -h + f), (t, h - f), (w, h - f), (w, h), (-w, h), (-w, h - f), (-t, h - f), (-t, -h + f), (-w, -h + f)]
    if kind == "U":
        t = size[2]
        return [(-w, -h), (w, -h), (w, -h + f), (-w + t, -h + f), (-w + t, h - f), (w, h - f), (w, h), (-w, h)]
    if kind == "T":
        return [(-t, -h), (t, -h), (t, h - f), (w, h - f), (w, h), (-w, h), (-w, h - f), (-t, h - f)]
    raise ValueError(kind)


@functools.lru_cache(maxsize=1)
def _glyphs() -> dict:
    from ..vehicles.bus_letters import GLYPHS
    extra = {"/": ["0,0 1,1"], "+": [".1,.45 .9,.45", ".5,.1 .5,.8"], "!": [".5,1 .5,.35", ".5,.08 .5,.02"]}
    return {c: [[tuple(float(k) for k in p.split(",")) for p in line.split()] for line in rows] for c, rows in {**GLYPHS, **extra}.items()}
