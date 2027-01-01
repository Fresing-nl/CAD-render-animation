"""How a hedge is drawn (task 1015f): a body with a wandering surface, twigs in it, leaves on it. What makes one a beech and the
next a laurel is a row of numbers (``Spec``). Old: thin places, a bare foot, shoots that nobody cut, leaves on the ground."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import _kit


@dataclass(frozen=True)
class Spec:
    leaf: str                   # look of its leaves
    fill: str                   # look of its body from some way off
    size: float = 0.045         # m a leaf is long
    broad: float = 0.55         # its width as a share of that
    lumps: float = 0.025        # m its surface goes in and out where it is clipped
    lump: float = 0.45          # m from lump to lump
    top: float = 0.03           # m its top is not level
    round: float = 0.10         # m its upper edges are rounded
    taper: float = 0.10         # its top is this share narrower than its foot
    loose: float = 0.0          # 0 clipped … 1 grown as it likes
    foot: float = 0.0           # m bare stems under it
    droop: float = 0.35
    winter: str = "keep"        # keep | brown | bare
    bloom: float = 0.0          # blossoms a square metre
    net: bool = False           # it grows on wire between posts
    many: float = 1.0           # how dense its leaves stand


def _outline(sp: Spec, m: int) -> np.ndarray:
    """(m x 2): across -1 … 1 (left to right over the top) and up 0 … 1 of a hedge's surface, evenly along it."""
    r = min(.98, sp.round + .06 + .5 * sp.loose)
    a = np.linspace(0, math.pi / 2, 7)
    x = np.concatenate([[1.0, 1.0 + 0.10 * sp.loose], (1 - r) + r * np.cos(a)])
    y = np.concatenate([[0.0, 0.38], (1 - 0.75 * r) + 0.75 * r * np.sin(a)])
    x *= 1 - sp.taper * y
    x, y = np.append(x, 0.0), np.append(y, 1.0 + 0.04 * sp.loose)
    x, y = np.concatenate([-x, x[-2::-1]]), np.concatenate([y, y[-2::-1]])
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x) * 0.35, np.diff(y)))])
    q = np.linspace(0, s[-1], m)
    return np.column_stack([np.interp(q, s, x), np.interp(q, s, y)])


def _way(run, every: float) -> np.ndarray:
    s = run.along(every)
    if run.far:
        return s
    more = [s]
    if run.free[0]:
        more.append(run.s0 + np.array([0.05, 0.14]))
    if run.free[1]:
        more.append(run.s1 - np.array([0.05, 0.14]))
    s = np.unique(np.round(np.concatenate(more), 4))
    s = s[(s >= run.s0) & (s <= run.s1)]
    return s[np.concatenate([[True], np.diff(s) > 0.015])]


def _surface(run, sp: Spec, s, m: int, inset: float):
    """(points n x m x 3, metres over the ground, how thin it is there 0 … 1): the hedge's surface, ``inset`` m further in."""
    age = run.age
    o = _outline(sp, m)
    n = len(s)
    one = np.column_stack([s, np.zeros(n), np.zeros(n)])
    end = np.ones(n)
    if not run.far:
        if run.free[0]:
            end = np.minimum(end, (s - run.s0) / 0.28)
        if run.free[1]:
            end = np.minimum(end, (run.s1 - s) / 0.28)
    end = 0.49 + 0.51 * np.sqrt(1 - (1 - np.clip(end, 0, 1)) ** 2)                   # rounded ends
    wild = 0.35 * age + sp.loose
    high = run.h * (1 - 0.19 * (1 - end)) + (sp.top + 0.10 * wild) * _kit.noise(one, 1.6, run.flip) + 0.04 * wild * _kit.noise(one, 0.5, 3)
    if run.details.get("cut") == "broken":
        high *= .48 + .52 * np.sin(np.minimum(1, np.minimum(s-run.s0, run.s1-s) / .62) * math.pi / 2)
    hole = np.clip((_kit.noise(one, 0.8, run.flip + 5) - 0.62 + 0.75 * max(0.0, age - 0.3)) * 1.8, 0, 1) if not run.far else np.zeros(n)
    hole = hole * hole * (3 - 2 * hole)
    low = sp.foot * (0.6 + 0.8 * (0.5 + 0.5 * _kit.noise(one, 0.5, 9))) + hole * min(0.34, 0.26 * run.h) * min(1.0, 0.35 + age)
    # Broken skirts trail almost to the soil in places. Keep room for the
    # projecting leaves inside the planted strip, especially by the pavement.
    skirt = np.clip(.46 + 1.65 * _kit.noise(one, .53, run.flip + 17), .04, 1.)
    low *= skirt
    half = run.wide / 2 * end * (1 - .16 * sp.loose)
    v = low[:, None] + (high - low)[:, None] * o[None, :, 1]
    x = half[:, None] * o[None, :, 0]
    G = run.ground(s)
    P = np.empty((n, m, 3))
    P[..., :2] = run.xy(np.broadcast_to(s[:, None], (n, m)), x)
    P[..., 2] = G[:, None] + v
    N = _normals(P)
    amp = sp.lumps + 0.06 * wild
    thin = np.clip((_kit.noise(P * [1, 1, 1.3], 0.75, run.flip + 11) - 0.80 + 0.85 * max(0.0, age - 0.25)) * 2.5, 0, 1) if not run.far else np.zeros((n, m))
    d = amp * _kit.noise(P, sp.lump * (1 + 0.6 * sp.loose), 2) + 0.4 * amp * _kit.noise(P, sp.lump * 0.35, 4) - inset - 0.10 * thin * min(1.0, run.wide / 0.5)
    lim = 0.42 * half[:, None]
    shift = N * np.clip(d, -lim, lim)[..., None]
    if run.close:
        # Keep each slice in its own plane. Moving along the normal at a
        # rounded end can otherwise turn the inner surface back on itself.
        axis = P[:, -1, :2] - P[:, 0, :2]
        axis /= np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-8)
        shift[..., :2] = axis[:, None] * (shift[..., :2] * axis[:, None]).sum(axis=2, keepdims=True)
    P += shift
    if run.close and len(s) > 2:
        # Ease the skin between stems. The short extra end intervals need
        # interpolation by distance. The projecting leaves keep their noise.
        weight = ((s[1:-1]-s[:-2])/(s[2:]-s[:-2]))[:, None, None]
        for _ in range(3):
            along = P[:-2]*(1-weight) + P[2:]*weight
            P[1:-1] += .55*(along-P[1:-1])
        N = _normals(P)
        v = P[..., 2] - G[:, None]
    return P, N, v, thin


def _normals(P) -> np.ndarray:
    a = np.gradient(P, axis=0)
    b = np.gradient(P, axis=1)
    N = np.cross(b, a)
    N[:, 0, 2], N[:, -1, 2] = 0.0, 0.0
    return N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)


def _sample(run, P, N, up, thin, many: float):
    """Points spread evenly over a surface (by its area): (points, normals, up, thin)."""
    a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
    A = 0.5 * np.linalg.norm(np.cross(c - a, d - b), axis=-1).ravel()
    k = int(A.sum() * many)
    if not k:
        return (np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0), np.zeros(0))
    q = np.searchsorted(np.cumsum(A), run.rng.random(k) * A.sum()).clip(0, len(A) - 1)
    i, j = np.divmod(q, P.shape[1] - 1)
    f, g = run.rng.random((2, k))

    def at(X):
        w = np.array([(1 - f) * (1 - g), f * (1 - g), f * g, (1 - f) * g])
        v = X[i, j], X[i + 1, j], X[i + 1, j + 1], X[i, j + 1]
        return sum((w_[:, None] if X.ndim == 3 else w_) * v_ for w_, v_ in zip(w, v))
    M = at(N)
    return at(P), M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9), at(up), at(thin)


def _branches(run, sp, brown=False):
    """Two staggered rows. Every branch starts at a point on its parent."""
    rg = run.rng
    length = run.s1 - run.s0
    n = max(1, round(length / (1.25 if run.far else .225)))
    h = run.h
    side = (1 - 2 * (np.arange(n) % 2)) * min(.225, .18 * run.wide)
    s = run.s0 + length * (np.arange(n) + rg.uniform(.08, .92, n)) / n
    base = run.ground(s, side)
    p = np.column_stack([s, side, base - .04])
    loose = sp.loose

    def grow(roots, count, rise, spread, radius, steps):
        a = np.repeat(roots, count, axis=0)
        k = len(a)
        angle = rg.uniform(0, 2 * math.pi, k)
        d = np.column_stack([np.cos(angle), np.sin(angle), np.zeros(k)])
        reach = spread * rg.uniform(.38, 1, (k, 1))
        d *= reach
        d[:, 2] = rise * rg.uniform(.68, 1.15, k)
        f = np.linspace(0, 1, steps)
        q = a[:, None] + d[:, None] * f[None, :, None]
        q[:, 1:-1] += rg.normal(0, min(.034, spread * .19), (k, steps - 2, 3))
        q[..., 0] = q[..., 0].clip(run.s0, run.s1)
        q[..., 1] = q[..., 1].clip(-run.wide * .48, run.wide * .48)
        world = np.concatenate([run.xy(q[..., 0], q[..., 1]), q[..., 2:]], axis=-1)
        r = radius * rg.uniform(.62, 1.3, (k, 1)) * np.linspace(1., .32, steps)
        run.tube(world, r, "bw_twig", 5 if run.close else 3)
        return q

    if run.far:
        tips = grow(p, 1, h * .53, .16, .038, 3)
        grow(tips[:, -1], 3, h * .56, .65, .021, 2)
        return
    if run.close and sp.loose > .5 and n > 6:
        keep = rg.random(n) > .14
        keep[0] = True
        p = p[keep]
    stems = grow(p, 1, h * .43, .14, .035 if sp.loose > .5 else .027, 4)
    if run.close and length > .6 and len(stems) > 2:
        # Pleached stems rise diagonally through the next two stools.
        q = stems[:-2, 1, None] + np.linspace(0, 1, 4)[None, :, None] * (
            stems[2:, -1, None] - stems[:-2, 1, None])
        q[:, 1:3, 1] *= -1
        run.tube(np.concatenate([run.xy(q[..., 0], q[..., 1]), q[..., 2:]], axis=-1), .013, "bw_twig", 5)
    if run.close:
        # Crooked, low side growth intertwines neighbouring stools. Each new
        # shoot starts at an existing node, including at the old cut.
        low = grow(stems[:, 1], 4, h * .09, .49, .009, 4)
        brush = grow(low[:, 1:].reshape(-1, 3), 3, h * .15, .26, .0045, 3)
        grow(brush[:, 1:].reshape(-1, 3), 2, h * .09, .19, .002, 2)
    forks = grow(stems[:, 1:].reshape(-1, 3), 2, h * .38, min(.35, run.wide * .45), .012, 4 if run.close else 3)
    shoots = grow(forks[:, 1:].reshape(-1, 3), 2 if run.close else 1, h * (.27 + .06 * loose), .23, .0052, 3)
    tips = grow(shoots[:, 1:].reshape(-1, 3), 3 if run.close else 1, h * .095, .14, .0023, 3 if run.close else 2)
    if run.close:
        laterals = grow(forks[:, -1], 3, h * .09, .38, .0036, 3)
        grow(laterals[:, 1:].reshape(-1, 3), 2, h * .08, .17, .0017, 2)
        tips = grow(tips[:, 1:].reshape(-1, 3), 1, .055, .074, .0014, 2)
    if brown:
        # Papery leaves on the younger shoots, fewer on hornbeam.
        keep = rg.random(len(tips)) < sp.many ** 3
        petiole = tips[keep, -1]
        Q = np.column_stack([run.xy(petiole[:, 0], petiole[:, 1]), petiole[:, 2]])
        run.leaves(Q, rg.normal(0, .6, Q.shape), sp.size, "bw_leaf_brown", sp.broad, droop=.82)


def draw(run, sp: Spec, mixed=False) -> None:
    from . import _fence as F
    from . import flowering, hawthorn, hornbeam

    cut = run.details.get("cut", "usual")
    if mixed or run.details.get("wire") or cut == "broken":
        B = run.bays(2.5)
        F.posts(run, B, .083, 0, "bw_oak", high=min(1.16, run.h * .87))
        if not run.far:
            F.strands(run, B, np.linspace(.18, min(1.1, run.h * .79), 3), .002, "bw_zinc", off=.043)
    length = run.s1 - run.s0
    count = max(2, round(length / 1.85)) if mixed and length >= 1. else 1
    broken = cut == "broken" and length > .75
    if broken:
        count = max(3, count)
    if count == 1:
        _patch(run, sp, cut)
        return
    edges = np.linspace(run.s0, run.s1, count + 1)
    dead = int(run.rng.integers(1, count - 1)) if broken else -1
    for i, (start, end) in enumerate(zip(edges, edges[1:])):
        if i == dead:
            end -= min(.58, (end - start) * .55)
        part = _kit.Run(run.M, run.no, run.t, run.line, start, end, run.h, run.wide,
                        run.age, run.season, run.seed, run.level, details=run.details)
        if i == dead:
            part.h *= .69
            _branches(part, sp)
        else:
            local = (hornbeam.SPEC, hawthorn.SPEC, flowering.SPEC)[i % 3] if mixed else sp
            _patch(part, local, cut)


def _patch(run, sp, cut):
    from dataclasses import replace
    if "growth" in run.details:
        winter, bloom = run.details["growth"]
        sp = replace(sp, winter=winter, bloom=bloom)
    if cut in ("square", "round", "high", "wild"):
        # Keep a surveyed height. The tall cut has narrow, battered sides.
        radius, loose, taper = {"square": (.01, .01, .025), "round": (.85, .09, .04),
                                "high": (.2, .08, .42), "wild": (.32, .91, .21)}[cut]
        sp = replace(sp, round=radius, loose=loose, taper=taper, top=.01 + loose * .18,
                     lumps=.015 + loose * .085)
    elif cut != "usual":
        loose = {"trimmed": .01, "last": .34, "grown": .8, "broken": .85}[cut]
        sp = replace(sp, loose=loose, top=.014 + .15 * loose, lumps=.016 + .09 * loose,
                     foot=min(sp.foot, .15 * run.h), taper=.05 + .15 * loose)
    if run.season == "winter" and sp.winter != "keep":
        if not run.far or sp.winter == "bare":
            _branches(run, sp, brown=sp.winter == "brown")
            if not run.far:
                _litter(run, sp, sp.size)
                run.grown(run.wide * .36, share=.33, high=.17)
            return
    if sp.foot > run.h * .28:
        sp = replace(sp, foot=run.h * .28)
    rg = run.rng
    leaf, fill = sp.leaf, sp.fill
    if run.season == "winter" and sp.winter == "brown":
        leaf, fill = "bw_leaf_brown", "bw_fill_brown"
    if sp.net:
        _net(run)
    if run.far:
        s = _way(run, 1.0)
        P, _N, v, _t = _surface(run, sp, s, 7, 0.0)
        _body(run, P, v, s, fill)
        return
    s = _way(run, 0.12 if run.close else 0.30)
    m = 17 if run.close else 11
    P, N, v, thin = _surface(run, sp, s, m, 0.0)
    B, _n, vb, _t = _surface(run, sp, s, m, (0.07 if run.close else 0.05) + 0.03 * sp.loose)
    _body(run, B, vb, s, "bw_inside" if run.close else fill)
    ends = [k for k, free in ((0, run.free[0]), (len(s) - 1, run.free[1])) if free]
    _stems(run, sp)
    if run.close and sp.foot:
        # Tips of the lowest whorls reach down unevenly along either side.
        for j in (0, -1):
            roots = P[:, j]
            shoots = np.repeat(roots, 5, axis=0)
            end = shoots + rg.normal(0, .046, shoots.shape)
            end[:, 2] = np.maximum(run.z(end[:, :2]) + .022, shoots[:, 2] - rg.uniform(.01, .145, len(end)))
            run.tube(np.stack([shoots, end], 1), .002, "bw_twig", 3)
            run.leaves(end, np.repeat(N[:, j], 5, axis=0), sp.size, leaf, sp.broad, droop=.95)
    # leaves: as large as they are at CLOSE, larger and fewer from afar; hardly any in a thin place
    size = sp.size if run.close else max((1.2 if sp.size < 0.07 else 0.88) * sp.size, 0.05)
    one = (0.5 if run.close else 0.44) * size * size * sp.broad
    many = (min(5200.0, 1.5 / one) if run.close else min(330.0, 0.70 / one)) * sp.many
    if run.close and leaf in _kit._SHAPES:                    # (their leaves have gaps)
        many *= 1.7
    Q, M, u, t = _sample(run, P, N, v, thin, many)
    keep = rg.random(len(Q)) > 0.88 * t
    Q, M, u = Q[keep], M[keep], u[keep]
    for k in ends:                                            # the two ends: leaves on the cut
        ring, mid = P[k], P[k].mean(0)
        c = int(many * run.wide * run.h * 0.85)
        w = np.sqrt(rg.random(c))[:, None]
        j = rg.integers(0, m, c)
        E = mid + (ring[j] - mid) * w
        d = run.line.D[run.line.segs(s[k])] * (1 if k else -1)
        Q, M, u = np.vstack([Q, E]), np.vstack([M, np.tile([d[0], d[1], 0.15], (c, 1))]), np.concatenate([u, E[:, 2] - run.ground(s[k:k + 1])[0]])
    n = len(Q)
    out = rg.normal(-0.012, 0.018 + 0.03 * sp.loose, n) * (1.6 if run.close else 1.0) + 0.35 * size * rg.random(n)
    # young leaves are pale and stand outside; the shade of a lump is darker
    tone = np.clip(0.42 + 0.30 * rg.normal(0, 1, n) + 6.0 * out + 0.18 * _kit.noise(Q, 0.6, 7), 0, 1)
    run.leaves(Q + M * out[:, None], M, size, leaf, sp.broad, tone=tone, up=u, droop=sp.droop, spread=0.95 + 0.4 * sp.loose, plain=True)
    if thin.max() > 0.3 or sp.loose > 0.3:
        _twigs(run, P, N, v, thin)
    if sp.bloom and run.season == "summer":
        Q, M, u, t = _sample(run, P, N, v, thin, sp.bloom * (1.0 if run.close else 0.55))
        c = 5 if run.close else 1                             # a blossom: some petals round one place
        M = np.repeat(M, c, 0)
        Q = np.repeat(Q, c, 0) + M * 0.03 + rg.normal(0, 0.012 if run.close else 0.0, (len(M), 3))
        run.leaves(Q, M, 0.034 if run.close else 0.075, "bw_bloom", 0.95, tone=np.repeat(rg.random(len(u)), c), up=np.repeat(u, c), spread=0.5)
    _shoots(run, sp, P, N, v, leaf, size)
    _litter(run, sp, size)
    run.grown(run.wide / 2, high=0.30)


def _body(run, P, up, s, look) -> None:
    """The closed body: over the top, and its underside."""
    m = P.shape[1]
    c = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P[len(P) // 2], axis=0), axis=1))])
    UV = np.stack(np.broadcast_arrays(s[:, None], c[None]), -1)
    run.skin(P, look, UV, up, turn=True)
    under = P[:, [m - 1, 0]]
    run.skin(under, look, UV[:, [m - 1, 0]], 0.0, turn=True)
    for k, end in ((0, False), (len(P) - 1, True)):
        if run.free[1 if end else 0]:
            f = np.array([(0, a, a + 1) for a in range(1, m - 1)])
            Q = P[k] if end else P[k][::-1]
            run._put(Q[None], UV[k][None], look, np.array([run.flip]), None, up[k][None], f[:, ::-1], True)


def _stems(run, sp: Spec) -> None:
    """What stands under it: seen where the foot is bare."""
    L = run.s1 - run.s0
    n = max(2, int(L / (0.28 if run.close else 0.42)))
    s = run.s0 + 0.12 + (L - 0.24) * (np.arange(n) + run.rng.uniform(0.2, 0.8, n)) / n
    side = run.rng.normal(0, 0.12 * run.wide, n)
    a = np.column_stack([run.xy(s, side), run.ground(s, side) - 0.05])
    top = 0.55 * run.h
    k = 4
    f = np.linspace(0, 1, k)[None, :, None]
    e = a + np.column_stack([run.rng.normal(0, 0.10, (n, 2)), np.full(n, top)])
    W = a[:, None] + (e - a)[:, None] * f
    W[:, 1:-1] += run.rng.normal(0, 0.02, (n, k - 2, 3))
    r = run.rng.uniform(0.010, 0.022, n)[:, None] * np.linspace(1.0, 0.55, k)
    run.tube(W, r, "bw_twig", 6 if run.close else 3)


def _twigs(run, P, N, v, thin) -> None:
    Q, M, u, t = _sample(run, P, N, v, thin, (1500.0 if run.close else 55.0))
    k = run.rng.random(len(Q)) < (0.06 if run.close else 0.25) + t
    Q, M, u = Q[k], M[k], u[k]
    n = len(Q)
    if not n:
        return
    d = M + run.rng.normal(0, 0.55, (n, 3)) + [0, 0, 0.45]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    long = run.rng.uniform(0.07, 0.17, n)[:, None]
    a = Q - d * long * 0.75 - M * 0.02
    e = Q + d * long * 0.45
    if run.close:
        run.tube(np.stack([a, (a + e) / 2 + run.rng.normal(0, 0.008, (n, 3)), e], 1), np.array([1.0, 0.8, 0.45])[None] * 0.0030, "bw_twig", 3,
                 up=np.repeat(u[:, None], 3, 1))
    else:                                                     # straight, fewer and thicker
        run.tube(np.stack([a - d * 0.03, e + d * 0.05], 1), np.array([[1.0, 0.5]]) * 0.0062, "bw_twig", 3, up=np.repeat(u[:, None], 2, 1))


def _shoots(run, sp: Spec, P, N, v, leaf, size) -> None:
    """This year's shoots stand out of the top; the longer nobody clipped it, the more and the longer."""
    much = np.clip(0.10 + 1.1 * (run.age - 0.15) + 0.8 * sp.loose, 0, 1.4)
    if run.details.get("cut") == "trimmed":
        much = .14
    if sp.net:
        much *= 0.4
    n = int((run.s1 - run.s0) * (26 if run.close else 12) * much)
    if not n:
        return
    rg = run.rng
    i = rg.integers(0, P.shape[0], n)
    m = P.shape[1]
    j = np.clip(np.round(m / 2 + rg.normal(0, m * 0.17, n)).astype(int), 1, m - 2)
    a = P[i, j] - N[i, j] * 0.03
    d = N[i, j] * 0.5 + [0, 0, 1.0] + rg.normal(0, .25 + .35 * sp.loose, (n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    long = rg.uniform(0.35, 1.0, n) * (0.09 + 0.26 * min(1.0, much))
    e = a + d * long[:, None]
    run.tube(np.stack([a, e], 1), np.array([[1.0, 0.4]]) * (0.0022 if run.close else 0.0036), "bw_twig", 3)
    k = 9 if run.close else 4
    f = np.linspace(0.25, 1.0, k)
    Q = (a[:, None] + (e - a)[:, None] * f[None, :, None]).reshape(-1, 3)
    M = np.repeat(d, k, 0) * 0.4 + rg.normal(0, 0.8, (n * k, 3))
    run.leaves(Q, M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9), size * 0.9, leaf, sp.broad,
               tone=np.clip(0.78 + 0.16 * rg.normal(0, 1, n * k), 0, 1), up=np.full(n * k, run.h), droop=-0.2)


def _litter(run, sp: Spec, size) -> None:
    fallen = 0.06 + 0.75 * run.age + (0.8 if run.season == "winter" and sp.winter != "keep" else 0.0)
    n = int((run.s1 - run.s0) * (90 if run.close else 14) * fallen)
    s = run.s0 + (run.s1 - run.s0) * run.rng.random(n)
    most = run.wide / 2 + 0.16                              # (not out on the street)
    side = np.clip(run.rng.normal(0, run.wide * 0.35 + 0.08, n), -most, most)
    Q = run.xy(s, side)
    Q = np.column_stack([Q, run.z(Q) + 0.012])
    run.leaves(Q, np.tile([0.0, 0.0, 1.0], (n, 1)), size, "bw_litter", sp.broad, up=np.full(n, 0.01), spread=0.35, droop=0.0)


def _net(run) -> None:
    B = run.bays(2.0)
    i, u = run.posts(B)
    z = u * 0
    run.wire(B, i, np.stack([np.column_stack([u, z - 0.3, z]), np.column_stack([u, z + run.h + 0.03, z])], 1), 0.024, "bw_grey", 8 if run.close else 4, cap=True)
    if not run.far:
        _kit.mesh_panel(run, B, B.all, 0.0, B.L, 0.05, run.h, 0.10, 0.10, 0.0018 if run.close else 0.0026, "bw_zinc")
