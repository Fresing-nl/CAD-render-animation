"""What several walls share: the body with its mitred corners, copings, piers, bricks and stones laid one by one, and what falls off
in time (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import _kit

BRICK = (0.21, 0.0525, 0.0625)      # m: a brick's length and height, and from course to course
JOINT = 0.010


def fields(run, most: float = 3.0, step: bool = True):
    """Stretches of a wall with one level (or evenly falling) top each."""
    return run.bays(most, step=step)


def body(run, h, wide, look, foot: float = 0.3, B=None, top: float = 1.0, lid: bool = True, off: float = 0.0, sides=(1.0, -1.0), lo: float = 0.0,
         short: float = 0.0) -> None:
    """A wall's plain body ``h`` high over the foot of its fields, going ``foot`` into the ground; ``top``: its thickness up there
    as a share (a battered wall). ``short``: how far (m) its free ends stand back (two bodies never end in one plane)."""
    B = fields(run) if B is None else B
    n = B.n
    s0, s1 = B.s.copy(), B.s + B.L
    s0[0] += short * bool(run.free[0])
    s1[-1] -= short * bool(run.free[1])
    deep = np.minimum(run.z(run.xy(s0)), run.z(run.xy(s1)))
    deep = np.minimum(np.minimum(deep, B.z0), B.z1) - foot + lo
    z0, z1 = B.z0 + h, B.z1 + h
    a, b = wide / 2, wide / 2 * top
    tone = np.full(n, run.flip)

    def pts(s, side, z):
        return np.column_stack([run.xy(s, side + off), z])
    flat = np.stack([s0, s1, s1, s0], 1)
    for sg in sides:
        P = np.stack([pts(s0, sg * a, deep), pts(s1, sg * a, deep), pts(s1, sg * b, z1), pts(s0, sg * b, z0)], 1)
        UV = np.stack([flat, P[..., 2]], -1)
        up = P[..., 2] - np.stack([B.z0, B.z1, B.z1, B.z0], 1)
        o = slice(None) if sg > 0 else slice(None, None, -1)
        run._put(P[:, o], UV[:, o], look, tone, None, up[:, o], [(0, 1, 2, 3)])
    if lid:
        P = np.stack([pts(s0, b, z0), pts(s1, b, z1), pts(s1, -b, z1), pts(s0, -b, z0)], 1)
        run._put(P, np.stack([flat, np.array([b, b, -b, -b]) * np.ones((n, 1))], -1), look, tone, None, h, [(0, 1, 2, 3)])
    for s, z, end in ((s0, z0, 0), (s1, z1, 1)):              # an end that is seen: a free one, or a step in its top
        other = np.append(z0[1:], -np.inf) if end else np.concatenate([[-np.inf], z1[:-1]])
        see = z > other + 1e-3
        if not run.free[1 if end else 0]:
            see[-1 if end else 0] = False
        i = np.nonzero(see)[0]
        if not len(i):
            continue
        sg = 1.0 if end else -1.0
        P = np.stack([pts(s[i], sg * a, deep[i]), pts(s[i], -sg * a, deep[i]), pts(s[i], -sg * b, z[i]), pts(s[i], sg * b, z[i])], 1)
        UV = np.stack([np.array([0, 1, 1, 0]) * wide + np.zeros((len(i), 1)), P[..., 2]], -1)
        run._put(P, UV, look, tone[i], None, P[..., 2] - P[:, :1, 2] - foot, [(0, 1, 2, 3)])


def units(run, B, long: float, gap: float = 0.006) -> tuple:
    """Stones side by side over the fields: (field, start, length)."""
    n = np.maximum(1, np.round(B.L / long).astype(int))
    i = np.repeat(B.all, n)
    k = np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)
    p = (B.L / n)[i]
    return i, k * p + gap / 2, p - gap


def lost(run, n: int, much: float = 1.0) -> np.ndarray:
    """Which of ``n`` stones have gone with the years."""
    return run.rng.random(n) < 0.16 * much * max(0.0, run.age - 0.5) if not run.far else np.zeros(n, bool)


def coping(run, h, wide, high, over, long, B=None, look: str = "bw_cope", ridge: float = 0.0) -> None:
    """Stones along the top, ``over`` m wider than the wall on each side, with a square one on every corner. ``ridge``: m their
    middle is higher."""
    B = fields(run) if B is None else B
    w = wide / 2 + over
    if run.far:
        long = 1e6
    i, u, b = units(run, B, long)
    stay = ~lost(run, len(i))
    if run.far or run.age < 0.5:
        stay[:] = True
    i, u, b = i[stay], u[stay], b[stay]
    n = len(i)
    if not n:
        return
    off = run.rng.normal(0, 0.006, n) * (0 if run.far else run.age)
    turn = run.rng.normal(0, 0.006, n) * (0 if run.far else run.age)
    if ridge:
        for sg in (1.0, -1.0):                                # two slopes
            c = np.array([(0, h, sg * w), (1, h, sg * w), (1, h + high, sg * w), (0, h + high, sg * w), (1, h + high + ridge, 0), (0, h + high + ridge, 0)])
            q = np.broadcast_to(c, (n, 6, 3)).copy()
            q[..., 0] = u[:, None] + b[:, None] * q[..., 0]
            face = np.array([(0, 1, 2, 3), (3, 2, 4, 5)])
            q = q[:, face.ravel()]
            UV = np.stack([q[..., 0], q[..., 1] + np.abs(q[..., 2])], -1)
            f = np.arange(8).reshape(2, 4)
            run._put(run.world(B, i, q), UV, look, run.tones(n), None, q[..., 1], f if sg > 0 else f[:, ::-1])
        for x, sg in ((u, -1), (u + b, 1)):
            q = np.stack([np.stack([x, np.full(n, v), np.full(n, z)], -1) for v, z in
                          ((h, -w), (h, w), (h + high, w), (h + high + ridge, 0.0), (h + high, -w))], 1)
            f = np.array([(0, 1, 2), (0, 2, 4), (4, 2, 3)])
            run._put(run.world(B, i, q), q[..., 1:], look, run.tones(n), None, q[..., 1], f[:, ::-1] if sg > 0 else f, True)
    else:
        run.box(B, i, u, u + b, h, h + high, off - w, off + w, look, turn=turn, bottom=True, grain="u")
    corner(run, B, h, high + ridge * 0.6, w, look)


def corner(run, B, lo, high, w, look) -> None:
    """A square stone on every corner inside the run, so that the copings of two legs meet in one."""
    j = np.nonzero(np.diff(B.leg) > 0)[0] + 1
    if len(j):
        run.box(B, j, -w - 0.004, w + 0.004, lo - 0.002, lo + high + 0.004, -w - 0.004, w + 0.004, look, bottom=True)


def piers(run, B, h, thick, look, every: float = 3.0, cap: float = 0.06, over: float = 0.03, ends: bool = True) -> None:
    """Thicker posts of the same masonry at the free ends, the corners and about every ``every`` m."""
    i, u = run.posts(B)
    s = B.s[i] + u
    turn = np.concatenate([[True], np.diff(B.leg) > 0, [True]])
    keep = turn.copy()
    last = -1e9
    for k in range(len(s)):
        if keep[k] or s[k] - last >= every - 0.05:
            keep[k] = True
            last = s[k]
    keep[0], keep[-1] = ends and run.free[0] and not run.gates[0], ends and run.free[1] and not run.gates[1]
    t = thick / 2
    if keep[0]:                                               # (its end is the wall's end: nothing stands past the line)
        u[0] += min(t + 0.012, B.L[0] / 2)
    if keep[-1]:
        u[-1] -= min(t + 0.012, B.L[-1] / 2)
    i, u, first, last = i[keep], u[keep], np.flatnonzero(keep) == 0, np.flatnonzero(keep) == len(keep) - 1
    if not len(i):
        return
    run.box(B, i, u - t, u + t, -0.4, h, -t, t, look, tone=np.full(len(i), run.flip))
    if cap:
        run.box(B, i, np.where(first, u - t - 0.006, u - t - over), np.where(last, u + t + 0.006, u + t + over), h, h + cap, -t - over, t + over, "bw_cope", bottom=True)


def bricks(run, B, h, wide, bond: str) -> None:
    """Every brick by itself on both faces of a wall (CLOSE)."""
    long, high, course = BRICK
    p, half = long + JOINT, (long + JOINT) / 2
    rows = int(h / course)
    F, U, V, Lg = [], [], [], []
    for r in range(-2, rows):
        if bond == "flemish":
            pat, start = [(0.0, long), (p, half - JOINT)], (0.0 if r % 2 else (p + half) / 2)
        elif bond == "english" and r % 2:
            pat, start = [(0.0, half - JOINT)], half / 2
        else:
            pat, start = [(0.0, long)], (half if r % 2 and bond == "run" else 0.0)
        per = {"flemish": p + half}.get(bond, half if len(pat) == 1 and pat[0][1] < half else p)
        for i in range(B.n):
            u = (np.arange(-1, int(B.L[i] / per) + 2) * per)[:, None] + [q[0] for q in pat] - start - (B.s[i] % per)
            e = u + [q[1] for q in pat]
            a, b = np.maximum(u, 0.0).ravel(), np.minimum(e, B.L[i]).ravel()
            k = b - a > 0.015
            F.append(np.full(k.sum(), i))
            U.append(a[k])
            Lg.append((b - a)[k])
            V.append(np.full(k.sum(), r * course))
    F, U, V, Lg = (np.concatenate(x) for x in (F, U, V, Lg))
    n = len(F)
    rg = run.rng
    for sg in (1.0, -1.0):
        out = wide / 2 + rg.normal(0, 0.0012, n)
        a, b = (np.full(n, wide / 2 - 0.03), out) if sg > 0 else (-out, np.full(n, 0.03 - wide / 2))
        run.box(B, F, U + rg.normal(0, 0.0008, n), U + Lg + rg.normal(0, 0.0008, n), V + 0.005, V + 0.005 + high + rg.normal(0, 0.0008, n), a, b, "bw_brick",
                bottom=True)


def brick_wall(run, bond: str) -> None:
    h, w = run.h, run.wide
    B = fields(run)
    look = f"bw_brick_{bond}"
    c = 0.065
    if run.close:
        body(run, h - c, w - 0.016, "bw_mortar", B=B)
        bricks(run, B, h - c, w, bond)
        if bond == "run":
            coping(run, h - c, w, .054, .038, .45, B=B, ridge=.011)
        else:
            _rowlock(run, B, h, w, c)
    else:
        body(run, h - 0.05, w, look, B=B)
        coping(run, h - 0.05, w, 0.05, 0.03, 0.45, B=B)
    piers(run, B, h + 0.06, max(0.34, w + 0.1), look)
    run.climbers(B, B.all, 0.0, B.L, 0.0, h, w / 2)
    run.grown(w / 2)


def _rowlock(run, B, h, w, c):
    i, u, b = units(run, B, 0.0725, 0.01)
    stay = ~lost(run, len(i), 0.8)
    run.box(B, i[stay], u[stay], (u + b)[stay], h - c + 0.004, h + run.rng.normal(0, 0.0015, stay.sum()), -w / 2 - 0.012, w / 2 + 0.012, "bw_brick",
            bottom=True)
    run.box(B, B.all, 0.0, B.L, h - c, h - 0.008, -w / 2, w / 2, "bw_mortar")
    corner(run, B, h - c, c, w / 2 + 0.012, "bw_cope")


def laid(run, B, h, high, long) -> tuple:
    """Stones in wandering courses on one face: (field, middle along, middle up, length, height)."""
    rg = run.rng
    F, U, V, Lg, H = [], [], [], [], []
    for i in range(B.n):
        v = -0.12
        while v < h - 0.4 * high[0]:
            t = min(rg.uniform(*high), h - v)
            u = -rg.uniform(0, long[1])
            while u < B.L[i]:
                b = rg.uniform(*long) * (0.7 + 0.6 * t / high[1])
                a, e = max(u, 0.0), min(u + b, float(B.L[i]))
                if e - a > 0.03:
                    F.append(i)
                    U.append((a + e) / 2)
                    V.append(v + t / 2 + rg.normal(0, 0.06 * t))
                    Lg.append(e - a)
                    H.append(t * rg.uniform(0.86, 1.05))
                u += b
            v += t
    return tuple(np.array(x) for x in (F, U, V, Lg, H))


def stone_faces(run, B, h, wide, high, long, look, deep: float = 0.16, top: float = 1.0, joint: float = 0.0, out: float = 0.02) -> None:
    """Both faces of a wall stone by stone."""
    for sg in (1.0, -1.0):
        i, u, v, b, t = laid(run, B, h, high, long)
        n = len(i)
        half = wide / 2 * (1 + (top - 1) * np.clip(v / h, 0, 1))
        w = sg * (half - deep / 2 + out + run.rng.normal(0, 0.012, n))
        C = run.world(B, i, np.stack([u, v, w], -1)[:, None])[:, 0]
        d = B.d[i]
        a = run.rng.normal(0, 0.05, n)
        X = np.column_stack([d[:, 0] - a * d[:, 1], d[:, 1] + a * d[:, 0], (B.z1 - B.z0)[i] / B.L[i] + run.rng.normal(0, 0.04, n)])
        run.stones(C, X, np.column_stack([b * 1.02 - joint, np.full(n, deep), t * 1.03 - joint]), look, up=v)


def tumbled(run, wide, size, look, much: float = 1.0) -> None:
    """Stones that came down and lie at the foot."""
    a = max(0.0, run.age - 0.5) * much
    if run.far or a <= 0:
        return
    n = run.rng.poisson((run.s1 - run.s0) * 1.2 * a)
    s = run.rng.uniform(run.s0, run.s1, n)
    P = run.xy(s, np.where(run.rng.random(n) < 0.5, 1, -1) * (wide / 2 + run.rng.uniform(0.05, 0.4, n)))
    q = run.rng.uniform(0, 6.283, n)
    S = np.asarray(size) * run.rng.uniform(0.7, 1.2, (n, 3))
    if n:
        run.stones(np.column_stack([P, run.z(P) + S[:, 2] * 0.25]), np.column_stack([np.cos(q), np.sin(q), 0 * q]), S, look, up=np.full(n, 0.05))


__all__ = ["body", "brick_wall", "bricks", "coping", "corner", "fields", "laid", "lost", "piers", "stone_faces", "tumbled", "units", "_kit"]
