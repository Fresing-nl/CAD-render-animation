"""Ballast of real stones (task 0904b): one sleeper bay at a time, each stone let down on those already there. No Blender.

``bay(type_id, variant, age, level)`` = the stones of one bay – from half-way to the sleeper before to half-way to the next –,
in the frame of ``rail_shapes.tie``: they lie round exactly that variant's sleeper. A kilometre of track is these few bays put
down again and again (``blender/rails.py``), so stones cost no memory per metre; a bay repeats itself at its two ends, and
the next one's stones close the seam.

Stones are crushed rock: hulls of a few points, the sizes of the kind's sieve. A stone is let down on the heights the others
have made and takes the lowest of a few places near by. What lies buried is left out. ``level``: "close" broken faces, "near"
the same stones as plain hulls, "mid" the upper ones only and simpler. Between and under them lies fine stuff (``fines``):
deep down in new ballast, nearly up to the stones in an old yard.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from . import rail_shapes as S
from . import rail_types as RT

VERSION = 1
CELL = 0.006                # m of the height grid the stones are let down on
KINDS = 24                  # stones in the library
LEVELS = ("close", "near", "mid")
SLOPE = 1.5                 # metres across per metre down (as ``rail_bed``)
FLOOR = 0.050               # m under the stones' tops: where the bed's own surface lies (``rail_track.bed``)


@dataclass(frozen=True)
class Look:
    """How the ballast of a kind of track lies. Sizes m. ``low``: its top under the sleepers' tops; ``heap``: how much the
    shoulder is heaped above them; ``fines``: how deep under the stones' tops the fine stuff begins; ``rough``: how uneven."""
    small: float
    large: float
    low: float
    heap: float
    fines: float
    rough: float


def look_of(t: RT.TrackType, age: str) -> Look:
    small, large = {"us": (0.026, 0.056), "uk": (0.034, 0.052)}.get(t.id[:2], (0.031, 0.052))
    if RT.RAILS[t.rail].mass < 25:
        small, large = 0.018, 0.036
    good = t.shoulder >= 0.38
    low, fines, rough = {"NEW": (0.012, 0.046, 0.004), "SLIGHT": (0.018, 0.036, 0.008), "WORN": (0.022, 0.013, 0.014)}[age]
    return Look(small, large, low, 0.045 if good and age != "WORN" else 0.0, fines, rough)


@dataclass(frozen=True)
class Section:
    """The ballast across: ``half`` = where its shoulder ends, ``foot`` = where its slope reaches the ground at ``down``."""
    half: float
    foot: float
    down: float
    top: float                  # the sleepers' top (all z negative: under the rails' tops)
    end: float                  # half a sleeper


def section(t: RT.TrackType) -> Section | None:
    s = RT.SLEEPERS[t.sleeper]
    if t.bed != "ballast" or not s.long:
        return None
    top = -S.seat(t) + (S.PLATE - 0.004 if s.id == "steel" else 0.0)
    down = -(RT.RAILS[t.rail].height + S.PAD + s.high + t.ballast)
    half = 0.5 * s.long + t.shoulder
    return Section(half, half + SLOPE * (top - 0.02 - down), down, top, 0.5 * s.long)


def height(t: RT.TrackType, age: str, y):
    """How high the stones' tops lie (m, z) at ``y`` across, without their unevenness."""
    c, k = section(t), look_of(t, age)
    a = np.abs(np.asarray(y, float))
    z = np.full(a.shape, c.top - k.low)
    z += k.heap * np.clip((a - c.end + 0.02) / 0.12, 0, 1) * np.clip((c.half + 0.02 - a) / 0.16, 0, 1)
    rail = np.min([np.abs(np.asarray(y, float) - r) for r in S.rail_places(t)], axis=0)
    z = np.minimum(z, np.where(rail < 0.5 * RT.RAILS[t.rail].foot + 0.03, c.top - 0.014, 1.0))
    side = c.top - 0.5 * k.low - np.maximum(a - c.half + 0.06, 0.0) / SLOPE * (1.0 + 0.0 * a)
    soft = 0.03                                                # the crest is round
    m = np.minimum(z, side) - soft * np.exp(-((z - side) / soft) ** 2) * 0.35
    return np.maximum(m, c.down)


# --------------------------------------------------------------------------------------------------------------------
# the stones
# --------------------------------------------------------------------------------------------------------------------

def _hull(P: np.ndarray) -> np.ndarray:
    """The triangles of a few points' hull, outwards (every plane tried: fine for twenty points)."""
    n = len(P)
    i, j, k = (a.ravel() for a in np.meshgrid(*[np.arange(n)] * 3, indexing="ij"))
    ok = (i < j) & (i < k) & (j != k)
    i, j, k = i[ok], j[ok], k[ok]
    N = np.cross(P[j] - P[i], P[k] - P[i])
    d = np.einsum("fc,pc->fp", N, P) - np.einsum("fc,fc->f", N, P[i])[:, None]
    keep = (d <= 1e-9).all(1) & (np.einsum("fc,fc->f", N, N) > 1e-12)
    return np.stack([i[keep], j[keep], k[keep]], 1)


@lru_cache(maxsize=None)
def stone(kind: int, level: str) -> tuple:
    """A stone about 1 across, lying on its flat side: (points, triangles)."""
    rng = np.random.default_rng(4100 + kind)
    n = 17 if level != "mid" else 8
    d = np.random.default_rng(4100 + kind).normal(size=(40, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    # points spread over a blunt block, the farthest from each other first: chunky, sharp-edged
    P = d / (np.abs(d) ** 5).sum(1)[:, None] ** 0.2
    pick = [0]
    while len(pick) < n:
        far = np.min(np.linalg.norm(P[:, None] - P[pick][None], axis=2), axis=1)
        pick.append(int(far.argmax()))
    P = P[pick]
    rng = np.random.default_rng(5100 + kind)
    P = P * (0.5, rng.uniform(0.34, 0.45), rng.uniform(0.24, 0.36))
    sh = rng.uniform(-0.35, 0.35, 2)                           # no two sides parallel
    P[:, 0] += sh[0] * P[:, 2]
    P[:, 1] += sh[1] * P[:, 2] + 0.2 * rng.uniform(-1, 1) * P[:, 0]
    if level == "mid":
        P = P * 1.10
    F = _hull(P)
    used = np.unique(F)
    P, F = P[used], np.searchsorted(used, F)
    if level != "close":
        return P, F
    # every face in four, its new corners pushed a little: faces as rock breaks, not as glass is cut
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    u, inv = np.unique(e, axis=0, return_inverse=True)
    inv = inv.reshape(3, -1)
    mid = 0.5 * (P[u[:, 0]] + P[u[:, 1]])
    mid = mid + rng.normal(size=mid.shape) * 0.016 - 0.02 * mid
    a, b, c = F.T
    ab, bc, ca = inv + len(P)
    F = np.concatenate([np.stack(q, 1) for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return np.vstack([P * 0.985, mid]), F


@dataclass(frozen=True)
class Stones:
    """The stones of the bays of one kind: per variant, per stone its place, size, turn (3 x 3) and kind; ``show`` = how much
    of it is seen from above (0 … 1)."""
    at: list
    size: list
    turn: list
    kind: list
    show: list


def _turns(yaw, tilt, way):
    """Turned about z by ``yaw``, then tipped by ``tilt`` towards ``way``."""
    c, s = np.cos(yaw), np.sin(yaw)
    o = np.zeros_like(c)
    Z = np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, o + 1], -1)], -2)
    ax, ay = -np.sin(way), np.cos(way)
    ct, st = np.cos(tilt), np.sin(tilt)
    K = np.stack([np.stack([ct + ax * ax * (1 - ct), ax * ay * (1 - ct), ay * st], -1),
                  np.stack([ax * ay * (1 - ct), ct + ay * ay * (1 - ct), -ax * st], -1),
                  np.stack([-ay * st, ax * st, ct], -1)], -2)
    return K @ Z


@lru_cache(maxsize=64)
def stones(type_id: str, age: str) -> Stones:
    """Every variant's bay filled, all at once (about a second)."""
    t = RT.need(RT.TYPES, type_id, "kind of track")
    c, k = section(t), look_of(t, age)
    B = S.VARIANTS
    rng = np.random.default_rng(6200 + sum(map(ord, type_id + age)))
    s = t.spacing
    nx = int(round(s / CELL))
    dx = s / nx
    far = c.foot + 0.10
    ny = int(math.ceil(2 * far / CELL))
    xs, ys = (np.arange(nx) + 0.5) * dx - 0.5 * s, (np.arange(ny) + 0.5) * CELL - far
    # the wanted height, uneven in slow waves that close on themselves along the bay
    want = np.repeat(height(t, age, ys)[None, None], B, 0).repeat(nx, 1)
    for w in range(1, 4):
        ph = rng.random((B, 2, 5)) * 2 * math.pi
        for q in range(5):
            am = rng.normal(size=(B, 1, 1)) * k.rough / 2.2 / w
            want = want + am * np.sin(2 * math.pi * w * xs / s + ph[:, 0, q, None])[:, :, None] * \
                np.sin(ys * (3.1 * (q + 1)) + ph[:, 1, q, None])[:, None, :]
    want = np.maximum(want, c.down - 0.01)
    H = np.maximum(want - 2.0 * 0.5 * (k.small + k.large) * 0.62, c.down - 0.03)
    # the sleeper stands in it
    slp = RT.SLEEPERS[t.sleeper]
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    inside = np.zeros((B, nx, ny), bool)
    for b in range(B):
        ox, oy, turn = S.lie(t, b, age)
        u, v = (X - ox) * math.cos(turn) + (Y - oy) * math.sin(turn), (Y - oy) * math.cos(turn) - (X - ox) * math.sin(turn)
        m = (np.abs(u) < 0.5 * slp.wide) & (np.abs(v) < 0.5 * slp.long)
        if slp.blocks == 2:
            m &= np.abs(np.abs(v) - S.rail_places(t)[0]) < 0.38
        inside[b] = m
    H = np.where(inside, c.top, H)
    under = -RT.RAILS[t.rail].height - 0.004                   # nothing reaches up into a rail's foot
    return _fill(rng, k, age, s, dx, far, want, H, inside, np.array(S.rail_places(t)), 0.5 * RT.RAILS[t.rail].foot, under, c.foot - 0.02)


def _fill(rng, k: Look, age: str, s: float, dx: float, far: float, want, H, inside, rails, foot, under, stray_from, across=False) -> Stones:
    """Stones let down on the heights ``H`` (bays, along, across) until they reach ``want``. ``across``: a patch that closes on
    itself sideways too."""
    B, nx, ny = H.shape
    ident = np.full((B, nx, ny), -1, np.int32)
    mean = 0.5 * (k.small + k.large)
    step = 0.80 * mean
    dy = 2 * far / ny if across else CELL
    edge = far if across else far - 0.02
    r = int(math.ceil(0.62 * k.large / CELL))
    di, dj = np.meshgrid(np.arange(-r, r + 1), np.arange(-r, r + 1), indexing="ij")
    di, dj = di.ravel(), dj.ravel()
    tries = np.array([(0, 0)] + [(math.cos(a), math.sin(a)) for a in np.arange(6) * math.pi / 3])
    out = [[] for _ in range(B)]
    count = 0
    bi = np.arange(B)
    for layer in range(3):
        gx, gy = np.meshgrid(np.arange(max(1, round(s / step))) * s / max(1, round(s / step)), np.arange(-edge, edge, step * 0.87),
                             indexing="ij")
        gx = gx + 0.5 * step * (np.round(gy / (step * 0.87)) % 2)
        g = np.stack([gx.ravel(), gy.ravel()], 1)
        order = np.stack([rng.permutation(len(g)) for _ in range(B)])
        P = g[order] + rng.uniform(-0.42, 0.42, (B, len(g), 2)) * step
        # at the foot of the slope they lie scattered
        stray = (np.abs(P[..., 1]) > stray_from) & (rng.random(P.shape[:2]) > 0.16)
        size = k.small + (k.large - k.small) * rng.random(P.shape[:2]) ** 1.2
        size = size * np.where(rng.random(size.shape) < 0.05, 1.18, 1.0)
        yaw, tilt, way = rng.random(size.shape) * 2 * math.pi, np.abs(rng.normal(0, 0.30, size.shape)), rng.random(size.shape) * 2 * math.pi
        kind = rng.integers(0, KINDS, size.shape)
        onto = rng.random(size.shape) < {"NEW": 0.002, "SLIGHT": 0.004, "WORN": 0.012}[age]
        for i in range(P.shape[1]):
            D = size[:, i]
            pk = P[:, i, None, :] + tries[None] * (0.40 * D)[:, None, None]           # (B, 7, 2)
            ci = np.floor((pk[..., 0] + 0.5 * s) / dx).astype(int)
            cj = np.floor((pk[..., 1] + far) / dy).astype(int)
            cj = cj if across else np.clip(cj, r, ny - r - 1)
            ii, jj = (ci[..., None] + di) % nx, cj[..., None] + dj
            jj = jj % ny if across else jj
            # how low an egg of the stone's size gets there
            cy, sy = np.cos(yaw[:, i])[:, None], np.sin(yaw[:, i])[:, None]
            u, v = (di * dx * cy + dj * dy * sy) / (0.47 * D)[:, None], (dj * dy * cy - di * dx * sy) / (0.37 * D)[:, None]
            q = u * u + v * v
            egg = np.sqrt(np.maximum(1.0 - q, 0.0)) * (0.28 * D)[:, None]
            on = q < 1.0
            h = H[bi[:, None, None], ii, jj] + egg[:, None]
            z = np.where(on[:, None], h, -9.0).max(2)                                 # its middle's height
            best = z.argmin(1)
            z = z[bi, best]
            ii, jj = ii[bi, best], jj[bi, best]
            x, y = pk[bi, best, 0], (cj[bi, best] + 0.5) * dy - far
            x = (x + 0.5 * s) % s - 0.5 * s
            a, b_ = ci[bi, best] % nx, cj[bi, best]
            if across:
                y, b_ = (y + far) % (2 * far) - far, b_ % ny
            top = z + 0.24 * D
            most = under if across else np.where(np.abs(y[:, None] - rails).min(1) < foot + 0.5 * D, under, 9.0)
            on_it = inside[bi, a, b_]
            fits = (top < want[bi, a, b_] + 0.45 * D * 0.5) & (top < most) & ~on_it & ~stray[:, i]
            if not across:
                fits |= on_it & onto[:, i] & (layer == 2) & (np.abs(y[:, None] - rails).min(1) > foot + 0.16)
            for w in np.nonzero(fits)[0]:
                m = on[w]
                hh = z[w] + egg[w][m]
                iw, jw = ii[w][m], jj[w][m]
                was = H[w, iw, jw]
                up = hh > was
                H[w, iw[up], jw[up]] = hh[up]
                ident[w, iw[up], jw[up]] = len(out[w])
                out[w].append((x[w], y[w], z[w], D[w], yaw[w, i], tilt[w, i], way[w, i], kind[w, i], m.sum()))
            count += 1
    res = Stones([], [], [], [], [])
    for b in range(B):
        a = np.array(out[b])
        seen = np.bincount(ident[b][ident[b] >= 0].ravel(), minlength=len(a)) / a[:, 8]
        keep = seen > 0.05
        a, seen = a[keep], seen[keep]
        res.at.append(a[:, :3])
        res.size.append(a[:, 3])
        res.turn.append(_turns(a[:, 4], a[:, 5], a[:, 6]))
        res.kind.append(a[:, 7].astype(int))
        res.show.append(seen)
    return res


PATCH = 0.36                # m: a square of stones as they lie in and round a turnout
LOW = S.PLATE + 0.004 - S.PAD                              # m a turnout's sleepers lie lower than plain track's on clips (plates under the rails)


def patch_top(t: RT.TrackType) -> float:
    """z of the long sleepers' tops in a turnout: the rails lie on plates there, whatever holds them outside it."""
    return -(RT.RAILS[t.rail].height + S.PLATE + 0.004)


@lru_cache(maxsize=32)
def patch_stones(type_id: str, age: str) -> Stones:
    """Squares of ``PATCH`` m full of stones, their tops about z = 0, closing on themselves both ways: put down turned, tipped and side
    by side they are the ballast between a turnout's sleepers, which lie in every direction."""
    t = RT.need(RT.TYPES, type_id, "kind of track")
    k = look_of(t, age)
    rng = np.random.default_rng(7300 + sum(map(ord, type_id + age)))
    n = int(round(PATCH / CELL))
    x = (np.arange(n) + 0.5) * PATCH / n - 0.5 * PATCH
    want = np.zeros((S.VARIANTS, n, n))
    for _ in range(5):
        a, b = rng.integers(1, 4, 2)
        ph = rng.random((S.VARIANTS, 2)) * 2 * math.pi
        want += rng.normal(size=(S.VARIANTS, 1, 1)) * k.rough / 2.4 * np.sin(2 * math.pi * a * x / PATCH + ph[:, :1])[:, :, None] * \
            np.sin(2 * math.pi * b * x / PATCH + ph[:, 1:])[:, None, :]
    H = want - 2.0 * 0.5 * (k.small + k.large) * 0.62
    return _fill(rng, k, age, PATCH, PATCH / n, 0.5 * PATCH, want, H, np.zeros(H.shape, bool), None, 0.0, k.low + 0.006, 9.0, True)


@lru_cache(maxsize=128)
def patch(type_id: str, variant: int = 0, age: str = "", level: str = "near") -> S.Shape:
    """One square of stones (see ``patch_stones``), z = 0 at their tops."""
    t = RT.need(RT.TYPES, type_id, "kind of track")
    age = age or S.OF_TYPE[t.age]
    out = S.Shape()
    if section(t) is None:
        return out
    b = int(variant) % S.VARIANTS
    _laid(out, patch_stones(type_id, age), b, level, 180 + b)
    k = look_of(t, age)
    if k.fines < FLOOR - 0.008:
        n = {"close": 17, "near": 9, "mid": 4}[level]
        x = np.linspace(-0.51 * PATCH, 0.51 * PATCH, n)
        X, Y = np.meshgrid(x, x, indexing="ij")
        rng = np.random.default_rng(390 + b)
        ease = np.clip((0.5 * PATCH - np.maximum(np.abs(X), np.abs(Y))) / 0.05, 0.0, 1.0)
        Z = -k.fines + ease * 0.35 * k.rough * rng.normal(size=X.shape) * 0.6
        i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij")
        a = (i * n + j).ravel()
        out.add(np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([a, a + n, a + n + 1, a + 1], 1), "fines", True)
    return out


def _fines(t: RT.TrackType, age: str, variant: int, level: str):
    """The fine stuff between the stones: a rough skin over the whole bay, level at both ends (every bay alike there)."""
    c, k = section(t), look_of(t, age)
    d = {"close": 0.022, "near": 0.045, "mid": 0.12}[level]
    s, far = t.spacing, c.foot + 0.05
    nx, ny = max(3, int(s / d) + 1), int(2 * far / d) + 1
    x, y = np.linspace(-0.5 * s, 0.5 * s, nx), np.linspace(-far, far, ny)
    X, Y = np.meshgrid(x, y, indexing="ij")
    rng = np.random.default_rng(300 + variant)
    Z = height(t, age, Y) - k.fines
    ease = np.minimum(1.0, (0.5 * s - np.abs(X)) / 0.05)
    lump = sum(rng.normal() * np.sin(rng.uniform(8, 60) * X + rng.uniform(8, 60) * Y + rng.random() * 6.28) for _ in range(9)) / 3.0
    Z = Z + ease * lump * 0.35 * k.rough + (0.0025 if level == "close" else 0.0) * ease * rng.normal(size=Z.shape)
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij")
    a = (i * ny + j).ravel()
    return np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([a, a + ny, a + ny + 1, a + 1], 1)


def _laid(out: S.Shape, st: Stones, b: int, level: str, seed: int) -> None:
    """Variant ``b``'s stones as a mesh."""
    keep = np.nonzero(st.show[b] > (0.30 if level == "mid" else 0.05))[0]
    rng = np.random.default_rng(seed)
    chance = rng.random(len(st.show[b]))
    for kd in range(KINDS):
        w = keep[st.kind[b][keep] == kd]
        if not len(w):
            continue
        P, F = stone(kd, level)
        V = np.einsum("nij,pj->npi", st.turn[b][w], P) * st.size[b][w][:, None, None] + st.at[b][w][:, None]
        FF = (F[None] + (np.arange(len(w)) * len(P))[:, None, None]).reshape(-1, 3)
        out.add(V.reshape(-1, 3), FF, "stone", False, np.repeat(chance[w], len(P)))


@lru_cache(maxsize=256)
def _bay(type_id: str, variant: int, age: str, level: str) -> S.Shape:
    t = RT.TYPES[type_id]
    out = S.Shape()
    if section(t) is None:
        return out
    b = variant
    _laid(out, stones(type_id, age), b, level, 80 + b)
    if look_of(t, age).fines < FLOOR - 0.008:
        out.add(*_fines(t, age, b, level), "fines", True)
    return out


def bay(type_id: str, variant: int = 0, age: str = "", level: str = "near") -> S.Shape:
    """The ballast of one bay (see the module's text); nothing for track without ballast."""
    RT.need(RT.TYPES, type_id, "kind of track")
    return _bay(type_id, int(variant) % S.VARIANTS, age or S.OF_TYPE[RT.TYPES[type_id].age], level)
