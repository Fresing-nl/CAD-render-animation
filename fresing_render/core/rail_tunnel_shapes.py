"""The shapes of a railway's tunnels, retaining walls, and of a bank's gutters and stairs (tasks 0904g, 0904i). No Blender.

A tunnel: its lining from face to face; what stands at each of them is its mouth's own file (``rail_tunnel_kinds``), made of what is here: ``face`` = a wall across the
cutting whose shoulders fall with the slopes, ``flank`` = upright walls beside the track before it, ``shell`` = the bore going on out of the hill. The ground round them is
``rail_works.Site.ground``'s."""

from __future__ import annotations

import math

import numpy as np

from . import rail_work_kinds as WK
from . import rail_works as RW
from .rail_bridge_shapes import RAIL_HIGH, Z, along, flat
from .rail_work_mesh import Mesh, i_beam, rect, tube, unit

SPRING = 2.4                     # m over the rails: here a tunnel's upright walls bend into its roof
JOINT = 6.0                      # m of wall between two joints


def build(s: RW.Site, ground) -> Mesh:
    m = Mesh(int(s.a * 10) + 23)
    m.info = {}
    if s.kind.id == "tunnel":
        _tunnel(m, s, ground)
    elif s.kind.id == "wall":
        for sg in s.sides:
            _wall(m, s, sg, ground)
    else:
        for sg in s.sides:
            _bank(m, s, sg, ground)
    return m


def fence(m, P, high=RAIL_HIGH, bars=2, most=1.9, start=True):
    """Posts and rails along the line ``P`` (n, 3), the posts at even distances."""
    P = np.asarray(P, float)
    d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    if d[-1] < 0.3:
        return
    v = np.linspace(0.0, d[-1], max(1, int(round(d[-1] / most))) + 1)
    if len(P) > 2:                                         # a post at every bend of the line
        v = np.unique(np.concatenate([np.linspace(a, b, max(1, int(round((b - a) / most))) + 1) for a, b in zip(d, d[1:]) if b - a > 1e-6]))
    o = np.stack([np.interp(v, d, P[:, i]) for i in range(3)], 1)
    t = unit((np.roll(o, -1, 0) - o)[:-1] * [1, 1, 0])
    t = np.vstack([t, t[-1:]])
    m.bars(o - Z * 0.05, o + Z * (high - 0.02), i_beam(0.055, 0.07, 0.007, 0.006), t, "zinc")
    for i in range(bars + 1):
        h = high * (i + 1) / (bars + 1)
        m.bars(o[:-1] + Z * h, o[1:] + Z * h, tube(0.024 if i == bars else 0.012, 8 if i == bars else 6), Z, "zinc", smooth=True)


# --------------------------------------------------------------------------------------------------------------------
# tunnel

def bore(s, l: float, r: float, more: float = 0.0, n: int = 24) -> np.ndarray:
    """The tunnel's inside from its right foot over the crown to its left foot: (metres left, metres over the rails)."""
    a, b = l + s.beside + more, r - s.beside - more
    sp = spring(s)
    c, w, h = 0.5 * (a + b), 0.5 * (a - b), s.crown + more - sp
    if boxy(s):                                            # flat roof, its corners broken
        y = np.concatenate([[-w], np.linspace(-w + 0.55, w - 0.55, n - 1), [w]])
        arch = np.stack([c + y, np.where(np.abs(y) > w - 1e-9, sp, sp + h)], 1)
    else:
        q = np.linspace(0.0, math.pi, n + 1)
        arch = np.stack([c + w * np.cos(q)[::-1], sp + h * np.sin(q)], 1)
    low = -s.sec.down
    return np.concatenate([[(b, low), (b, 0.5 * (low + sp))], arch, [(a, 0.5 * (low + sp)), (a, low)]])


def boxy(s) -> bool:
    """Whether it is a box under a flat roof: its beginning says so."""
    return bool(s.mouths) and s.mouths[0] in ("cover", "ramp")


def spring(s) -> float:
    return s.crown - 0.45 if boxy(s) else SPRING


def _tunnel(m, s, ground):
    f0, f1 = s.faces
    mat = "wall" if s.look != "concrete" else "concrete"
    u = along(s, f0, f1, 4.0, 0.01)
    p, _d, n = s.at(u)
    l, r = s.edges(u)
    prof = np.stack([bore(s, a, b) for a, b in zip(l, r)])
    m.sweep(p, n, np.stack([prof[:, 0], prof[:, -1]], 1), "concrete", caps=False, along=u, closed=False, low=np.full(2, 9.0))
    into = min(0.5 * RW.thick(s.step), 0.2 * (f1 - f0))      # (the portals have the first bit themselves: two faces in one place render black)
    lining(m, s, f0 + into, f1 - into, mat)
    ends = [End(s, 0, ground), End(s, 1, ground)]
    _along_walls(m, s, f0 + 0.8, f1 - 0.8)
    for e in ends:
        WK.MOUTH[e.kind].build(m, e)


def lining(m, s, a, b, mat, outside=True, smooth=True):
    """The bore between two metres: its inside, and the shell round it."""
    u = along(s, a, b, 4.0, 0.01)
    p, _d, n = s.at(u)
    l, r = s.edges(u)
    prof = np.stack([bore(s, x, y) for x, y in zip(l, r)])
    k = prof.shape[1]
    m.sweep(p, n, prof, mat, caps=False, along=u, smooth=smooth and not boxy(s), closed=False, own=0.3, low=np.full(k, 9.0))
    if outside:
        outer = np.stack([bore(s, x, y, s.wall) for x, y in zip(l, r)])
        m.sweep(p, n, outer, "concrete", caps=False, along=u, smooth=smooth and not boxy(s), closed=False, low=np.full(k, 9.0))


def _along_walls(m, s, a, b):
    """Cables, a handrail, lamps and signs to the way out along both walls; the cables go into a box at the mouth, the handrail turns back into the wall."""
    if b - a < 3.0:
        return
    u = along(s, a, b, 4.0, 0.01)
    p, _d, n = s.at(u)
    l, r = s.edges(u)
    t, left = flat(p, n)
    lane = [(l + s.beside, 1.0), (r - s.beside, -1.0)]
    for e, sg in lane:
        w = p + left * (e - sg * 0.07)[:, None]
        for h, rad in ((1.95, 0.030), (2.06, 0.022), (2.16, 0.030)):
            m.bars((w + Z * h)[:-1], (w + Z * h)[1:], tube(rad, 6), Z, "rubber", smooth=True)
        m.bars((w + Z * 0.75)[:-1], (w + Z * 0.75)[1:], tube(0.022, 6), Z, "zinc", smooth=True)
        for i, way in ((0, -1.0), (-1, 1.0)):
            q = w[i] + t[i] * way * 0.16 + left[i] * (0.02 * sg)
            m.boxes([q + Z * 2.05], t[i] * 0.17, left[i] * 0.085, Z * 0.24, "zinc", 0.01)
            m.bars([w[i] + Z * 0.75], [w[i] + Z * 0.75 + left[i] * sg * 0.10], tube(0.022, 6), Z, "zinc", smooth=True)
    v = np.arange(a + 0.4, b - 0.2, 1.6)
    q, _d, nn = s.at(v)
    tv, left = flat(q, nn)
    la, lb = s.edges(v)
    for e, sg in ((la + s.beside, 1.0), (lb - s.beside, -1.0)):
        w = q + left * (e - sg * 0.044)[:, None]              # (their backs just inside the wall)
        m.bars(w + Z * 1.88, w + Z * 2.24, rect(0.05, 0.10), left, "zinc")
        m.bars(w + Z * 0.70, w + Z * 0.80, rect(0.04, 0.10), left, "zinc")
    if b - a > 40.0:                                          # long enough to need light and a way out
        i = np.arange(4, len(v) - 3, 9)
        for (e, sg), j in (((la + s.beside, 1.0), i), ((lb - s.beside, -1.0), i[1::2])):
            if not len(j):
                continue
            w = q[j] + left[j] * (e[j] - sg * 0.10)[:, None] + Z * 2.62
            m.boxes(w, tv[j] * 0.60, left[j] * 0.055, Z * 0.05, "zinc")
            m.boxes(w - left[j] * (sg * 0.03) - Z * 0.055, tv[j] * 0.56, left[j] * 0.05, Z * 0.012, "lamp")
        j = np.arange(9, len(v) - 6, 27)
        if len(j):
            for e, sg in ((la + s.beside, 1.0), (lb - s.beside, -1.0)):
                w = q[j] + left[j] * (e[j] - sg * 0.035)[:, None] + Z * 1.42
                m.boxes(w, tv[j] * 0.30, left[j] * 0.012, Z * 0.15, "sign")


class End:
    """One end of a tunnel: ``u`` where its face stands, ``way`` -1 | 1, ``out`` looking out of the hill, ``front`` m of its own work before the face."""

    def __init__(self, s, i, ground):
        self.s, self.i, self.ground = s, i, ground
        self.kind, self.front, self.u, self.way = s.mouths[i], s.fronts[i], s.faces[i], (1.0 if i else -1.0)
        p, _d, n = s.at(np.array([self.u]))
        t, left = flat(p, n)
        self.t, self.left, self.o = t[0] * self.way, left[0], p[0]
        self.l, self.r = (float(v[0]) for v in s.edges(np.array([self.u])))
        self.E, self.W = self.l + s.beside, self.r - s.beside
        self.f = -s.sec.down
        self.th = RW.thick(s.step)
        self.T = s.crown + s.wall + RW.HEAD                  # its face's upper edge over the rails

    def put(self, y, z, d):
        """``y`` left, ``z`` over the rails' tops, ``d`` out of the hill."""
        return self.o + self.left * y + Z * z + self.t * d

    def along(self, d):
        """Metres of the work ``d`` m before the face."""
        return self.u + self.way * np.asarray(d, float)


def face(m, e: End, ring="stones", pillars=False, band=True, rail=True):
    _portal(m, e.s, e.u, e.way, e.ground, ring, pillars, band, rail)


def side_top(e: End, d, sg, most, room=0.0):
    """How high (over the rails' tops) an upright wall beside the track stands ``d`` m before the face: over the ground behind it, ``most`` at most."""
    u = e.along(d)
    z = e.s.at(u)[0][:, 2]
    g = np.max([beyond(e.s, e.ground, u, sg, e.s.beside + e.th + room + w) for w in (0.15, 0.6)], 0)
    return np.clip(np.minimum(g - z + 0.35, most), e.f + 0.9, None)


def flank(m, e: End, most, mat, cope="concrete", joint=0.0, rail=False, start=None, front=None, sides=(1.0, -1.0)):
    """Upright walls on both sides of the track from the face out to ``front`` m, as high as the ground behind them (``most``: per ``d``, at most)."""
    front = e.front if front is None else front
    if front < 1.0:
        return
    d = np.linspace(0.5 * e.th - 0.03 if start is None else start, front, max(3, int(front / 1.5) + 1))
    u = e.along(d)
    p, _q, n = e.s.at(u)
    l, r = e.s.edges(u)
    for sg in sides:
        b = (l + e.s.beside) if sg > 0 else (r - e.s.beside)
        top = side_top(e, d, sg, np.broadcast_to(most(d) if callable(most) else most, d.shape))
        q = np.pad(top, 1, "edge")
        top = np.maximum(top, 0.25 * (q[:-2] + q[2:]) + 0.5 * top)
        low = np.full(len(d), e.f - 1.1)
        y0, y1 = b, b + sg * e.th
        prof = np.stack([np.stack([y0, low], 1), np.stack([y0, top], 1), np.stack([y1, top], 1), np.stack([y1, low], 1)], 1)
        m.sweep(p, n, prof, mat, along=u, own=0.5, low=top[:, None] - prof[..., 1], up=p[:, 2:] + prof[..., 1])
        c0, c1 = b - sg * 0.07, y1 + sg * 0.07
        cop = np.stack([np.stack([c0, top - 0.02], 1), np.stack([c0, top + 0.16], 1), np.stack([c1, top + 0.16], 1), np.stack([c1, top - 0.02], 1)], 1)
        m.sweep(p, n, cop, cope, along=u)
        if joint:
            v = np.arange(joint, front - 0.5, joint)
            if len(v):
                q, _x, nn = e.s.at(e.along(v))
                t, left = flat(q, nn)
                yb, zt = np.interp(v, d, b), np.interp(v, d, top)
                hz = 0.5 * (zt - e.f)
                m.boxes(q + left * (yb - sg * 0.03)[:, None] + Z * (e.f + hz)[:, None], t * 0.20, left * 0.06, Z * (hz - 0.03)[:, None], mat, 0.02)
        if rail:
            q, left = p, flat(p, n)[1]
            fence(m, q + left * (b + sg * 0.55 * e.th)[:, None] + Z * (top + 0.16)[:, None], bars=2)


def _portal(m, s, u, way, ground, ringed="stones", pillars=False, band=True, rail=True):
    th = RW.thick(s.step)
    p, _d, n = s.at(np.array([u]))
    t, left = flat(p, n)
    t, left, o = t[0] * way, left[0], p[0]                  # ``t`` looks out of the hill
    l, r = (float(v[0]) for v in s.edges(np.array([u])))
    a = bore(s, l, r)
    E, W = l + s.beside, r - s.beside
    f = -s.sec.down
    T = s.crown + s.wall + RW.HEAD
    flat_to = s.wall + RW.PORTAL                             # how far the level top goes on beside the inside
    x = (T - f - (flat_to - (s.half - s.beside)) / RW.SLOPE) / (1 / RW.SHOULDER + 1 / RW.SLOPE)
    x = max(x, 1.0)
    end = T - x / RW.SHOULDER
    q = np.array([o[:2] + left[:2] * (y) + t[:2] * (0.5 * th + 0.6) for y in np.linspace(W - flat_to - x, E + flat_to + x, 12)])
    foot = min(float(np.asarray(ground(q[:, 0], q[:, 1])).min()) - float(o[2]), f) - 1.3
    mat = "wall" if s.look != "concrete" else "concrete"
    ys = np.unique(np.round(np.concatenate([[W - flat_to - x, W - flat_to, W, E, E + flat_to, E + flat_to + x], a[:, 0]]), 5))
    top = lambda y: np.interp(y, [W - flat_to - x, W - flat_to, E + flat_to, E + flat_to + x], [end, T, T, end])      # noqa: E731
    arch = a[1:-1]
    put = lambda y, z, d: o + left * y + Z * z + t * d      # noqa: E731
    fr, bk = 0.5 * th, -0.5 * th

    def quad(P, at, low, mat=mat):
        P = np.array(P)
        m.add(P, [np.array([(0, 1, 2, 3)])], mat, np.array(at), low, closed=False)
    # the wall in upright strips: over the opening down to its roof, below its floor and beside it down to the ground
    for y0, y1 in zip(ys, ys[1:]):
        c = 0.5 * (y0 + y1)
        open_ = W < c < E
        z0, z1 = float(np.interp(y0, arch[:, 0], arch[:, 1])), float(np.interp(y1, arch[:, 0], arch[:, 1]))
        if open_:
            z0, z1 = (spring(s) if abs(y0 - W) < 1e-4 else z0), (spring(s) if abs(y1 - E) < 1e-4 else z1)
        rows = [(z0, z1, top(y0), top(y1))] if open_ else [(foot, foot, top(y0), top(y1))]
        for b0, b1, t0, t1 in rows:
            low = [t0 - b0, t1 - b1, 0.0, 0.0]
            at = [(y0, b0, 0.5), (y1, b1, 0.5), (y1, t1, 0.5), (y0, t0, 0.5)]
            A = [put(y0, b0, fr), put(y1, b1, fr), put(y1, t1, fr), put(y0, t0, fr)]
            B = [put(y0, b0, bk), put(y1, b1, bk), put(y1, t1, bk), put(y0, t0, bk)]
            sg = 1 if way < 0 else 1
            quad(A[::sg], at, low)
            quad(B[::-1], at[::-1], low[::-1])
    for y, h, d in ((W - flat_to - x, end, 0), (E + flat_to + x, end, 0)):
        quad([put(y, foot, bk), put(y, foot, fr), put(y, h, fr), put(y, h, bk)], [(0, foot, .5), (th, foot, .5), (th, h, .5), (0, h, .5)], [h - foot, h - foot, 0, 0])
    ring = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])
    k = len(a)                                               # the opening's own faces, through the wall
    V = np.concatenate([o + left * a[:, :1] + Z * a[:, 1:] + t * d for d in (fr, bk)])
    i = np.arange(k - 1)
    at = np.concatenate([np.stack([np.full(k, d + 20.0), ring, np.full(k, 0.5)], 1) for d in (fr, bk)])
    m.add(V, [np.stack([i, i + 1, i + 1 + k, i + k], 1)], mat, at, np.full(2 * k, 9.0), smooth=True, closed=False)
    if ringed:
        _arch_ring(m, s, a, put, fr, mat)
    # its coping, and what stops people from falling off it
    line = np.array([(W - flat_to - x, end), (W - flat_to, T), (E + flat_to, T), (E + flat_to + x, end)])
    c = np.array([put(y, z + 0.10, 0.03) for y, z in line])
    for i in range(3):
        d = unit(c[i + 1] - c[i])
        e0, big = (0.0, 0.0) if i != 1 else (0.11, 0.012)     # (the middle stone laps over the sloping ones, a hair larger: no two faces in one place)
        m.bars([c[i] - d * e0], [c[i + 1] + d * e0], rect(th + 0.20 + big, 0.22 + big), Z, "concrete")
    if band:
        m.bars([put(W - flat_to, T - 0.42, fr + 0.03)], [put(E + flat_to, T - 0.42, fr + 0.03)], rect(0.10, 0.16), Z, "concrete" if s.look == "concrete" else "wall")
    if rail:
        fence(m, c + Z * 0.11 + t * -0.05, bars=2)
    if pillars:                                              # pillars beside the opening
        for y in (W - s.wall - 0.75, E + s.wall + 0.75):
            z0, z1 = foot, T - 0.50
            m.boxes([put(y, 0.5 * (z0 + z1) - 0.02, fr + 0.07)], left * 0.45, t * 0.09, Z * 0.5 * (z1 - z0), "wall", 0.015)
            m.boxes([put(y, f + 0.55, fr + 0.10)], left * 0.53, t * 0.14, Z * 0.55, "concrete", 0.03)
            m.boxes([put(y, z1 - 0.10, fr + 0.10)], left * 0.52, t * 0.13, Z * 0.10, "concrete", 0.03)


def _arch_ring(m, s, a, put, fr, mat):
    """The stones round the mouth (separate ones, the middle one larger); in concrete a smooth collar."""
    d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])
    if s.look == "concrete":
        v = d
        wide, out, gap = 0.42, 0.16, 0.0
    else:
        k = 2 * int(round(d[-1] / (0.62 if s.look == "stone" else 1.2) / 2)) + 1
        v = np.linspace(0.0, d[-1], k + 1)
        wide, out, gap = (0.62 if s.look == "stone" else 0.46), 0.07, (0.006 if s.look == "stone" else 0.0)
    P = lambda x: np.stack([np.interp(x, d, a[:, 0]), np.interp(x, d, a[:, 1])], -1)            # noqa: E731
    mid = 0.5 * d[-1]

    def nrm(x):
        g = unit(P(np.minimum(x + 0.05, d[-1])) - P(np.maximum(x - 0.05, 0.0)))
        return np.stack([-g[..., 1], g[..., 0]], -1)
    sg = 1.0 if nrm(np.array([mid]))[0, 1] > 0 else -1.0
    n = len(v) - 1
    for i in range(n):
        x = np.linspace(v[i] + gap, v[i + 1] - gap, 2 if s.look != "brick" else 4)
        key = s.look != "concrete" and i == n // 2
        w, e = wide + (0.22 if key else 0.0), out + (0.06 if key else 0.0)
        q, u = P(x), nrm(x) * sg
        A = np.concatenate([q - u * 0.01, (q + u * w)[::-1]])
        k = len(A)
        V = np.array([put(y, z, fr - 0.05) for y, z in A] + [put(y, z, fr + e) for y, z in A])
        j = np.arange(k)
        h = len(x)
        r = np.arange(h - 1)
        cap = np.stack([r, r + 1, k - 2 - r, k - 1 - r], 1)
        side = np.stack([j, (j + 1) % k, (j + 1) % k + k, j + k], 1)
        if s.look == "stone":
            at = np.tile([0.39 + 0.78 * m.rng.integers(0, 60), 0.18 + 0.36 * 2 * m.rng.integers(0, 60), 0.5], (2 * k, 1)) + np.tile(np.c_[A * 0.12, np.zeros(k)], (2, 1)) * [1, 0.4, 0] * 0.5
            at[:, 1] = np.round(at[:, 1] / 0.36 - 0.5) * 0.36 + 0.18
        elif s.look == "brick":                              # bricks on edge, pointing at the middle
            z = np.concatenate([x, x[::-1]])
            at = np.tile(np.stack([np.concatenate([np.zeros(h), np.full(h, w)]), z, np.full(k, 0.5)], 1), (2, 1))
        else:
            at = np.tile(np.stack([np.concatenate([x, x[::-1]]), np.concatenate([np.zeros(h), np.full(h, w)]), np.full(k, 0.5)], 1), (2, 1))
        m.add(V, [cap, cap[:, ::-1] + k, side], mat, at, np.full(2 * k, 1.5), closed=True)


# --------------------------------------------------------------------------------------------------------------------
# retaining walls

def beyond(s, ground, u, sg, off):
    """The ground's height ``off`` m beside the outermost track on side ``sg``."""
    p, _d, n = s.at(u)
    l, r = s.edges(u)
    y = (l + off) if sg > 0 else (r - off)
    return np.asarray(ground(p[:, 0] + n[:, 0] * y, p[:, 1] + n[:, 1] * y), float)


def _wall(m, s, sg, ground):
    th = RW.thick(s.step)
    k = max(1, int(round(s.length / JOINT)))
    cuts = np.linspace(0.0, s.length, k + 1)
    v = np.unique(np.concatenate([cuts, np.arange(0.0, s.length, 1.0)]))
    f = s.height(v) - s.sec.down
    g = np.max([beyond(s, ground, np.clip(v, 0.3, s.length - 0.3), sg, s.beside + th + d) for d in (0.2, 0.7)], 0)
    lo = np.min([beyond(s, ground, np.clip(v, 0.3, s.length - 0.3), sg, s.beside + th + d) for d in (0.3, 0.9)], 0)
    cut = g > f + 0.15
    top = np.where(cut, g + 0.30, f + 0.30)
    wide = 3
    q = np.pad(top, wide, "edge")
    top = np.max([np.roll(q, i) for i in range(-1, 2)], 0)[wide:-wide]
    at_cut = np.array([top[np.abs(v - c) <= 1.01].max() for c in cuts])
    foot = np.where(cut, f, np.minimum(lo, f)) - 1.1
    out_ = np.full(len(v), s.beside)
    mat = "wall" if s.look != "concrete" else "concrete"
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        a_, b_ = a + (0.012 if i else 0.0), b - (0.012 if i < k - 1 else 0.0)
        u = along(s, a_, b_, 3.0)
        p, _d, n = s.at(u)
        l, r = s.edges(u)
        e = (l if sg > 0 else r)
        z = p[:, 2]
        t_ = np.interp(u, [a, b], at_cut[[i, i + 1]]) - z
        t_ = np.maximum(t_, np.interp(u, v, top) - z)        # (never lower than the ground behind it)
        b0 = np.full(len(u), foot[(v >= a - 0.5) & (v <= b + 0.5)].min()) - z
        y0, y1 = e + sg * s.beside, e + sg * (s.beside + th)
        prof = np.stack([np.stack([y0, b0], 1), np.stack([y0, t_], 1), np.stack([y1, t_], 1), np.stack([y1, b0], 1)], 1)
        up = z[:, None] + prof[..., 1]
        m.sweep(p, n, prof, mat, along=u, own=0.5, low=t_[:, None] - prof[..., 1], up=up)
        c0, c1 = e + sg * (s.beside - 0.07), e + sg * (s.beside + th + 0.07)
        w = 0.05 * abs(1.0)
        cop = np.stack([np.stack([c0, t_ - 0.02], 1), np.stack([c0, t_ + 0.15], 1), np.stack([c0 + sg * w, t_ + 0.18], 1), np.stack([c1 - sg * w, t_ + 0.18], 1),
                        np.stack([c1, t_ + 0.15], 1), np.stack([c1, t_ - 0.02], 1)], 1)
        m.sweep(p, n, cop, "concrete", along=u)
    # what stands out of the seen face: a pillar at every joint, the drains' mouths
    seen_in = np.interp(cuts, v, cut.astype(float)) > 0.5
    p, _d, n = s.at(np.clip(cuts, 0.22, s.length - 0.22))
    t, left = flat(p, n)
    l, r = s.edges(cuts)
    e = l if sg > 0 else r
    for i in range(k + 1):
        y = e[i] + sg * (s.beside - 0.05 if seen_in[i] else s.beside + th + 0.05)
        z1, z0 = at_cut[i] - 0.03, float(np.interp(cuts[i], v, foot))
        if z1 - z0 > 1.6:
            m.boxes([p[i] * [1, 1, 0] + left[i] * y + Z * (0.5 * (z0 + z1))], t[i] * 0.24, left[i] * 0.075, Z * (0.5 * (z1 - z0)), mat, 0.02)
    w = np.arange(1.5, s.length - 0.8, 2.6)
    if len(w):
        p, _d, n = s.at(w)
        _t, left = flat(p, n)
        l, r = s.edges(w)
        e = l if sg > 0 else r
        c = np.interp(w, v, cut.astype(float)) > 0.5
        y = e + sg * np.where(c, s.beside, s.beside + th)
        z = np.where(c, np.interp(w, v, f), np.interp(w, v, lo)) + 0.45
        hang = np.interp(w, v, top) - z > 0.5
        o = (p * [1, 1, 0] + left * y[:, None] + Z * z[:, None])[hang]
        d = (left * (sg * np.where(c, -1.0, 1.0))[:, None])[hang]
        m.bars(o - d * 0.05, o + d * 0.07, tube(0.055, 8), Z, "zinc", smooth=True)
        m.bars(o + d * 0.066, o + d * 0.073, tube(0.043, 8), Z, "dark")
    fall = np.abs(np.where(cut, g - f, f - lo))
    if fall.max() > 1.0:
        u = np.unique(np.round(np.concatenate([cuts, np.linspace(0.0, s.length, 2 * k + 1)]), 6))
        p, _d, n = s.at(u)
        _t, left = flat(p, n)
        l, r = s.edges(u)
        y = (l if sg > 0 else r) + sg * (s.beside + 0.55 * th)
        z = np.maximum(np.interp(u, cuts, at_cut), np.interp(u, v, top)) + 0.18
        fence(m, p * [1, 1, 0] + left * y[:, None] + Z * z[:, None], bars=2)


# --------------------------------------------------------------------------------------------------------------------
# a bank's gutters and stairs

def _bank(m, s, sg, ground):
    v = np.arange(0.5, s.length, 1.0)
    f = s.height(v) - s.sec.down
    g = beyond(s, ground, v, sg, s.half + 3.0)
    cut = g > f + 0.6
    edge = np.nonzero(np.diff(np.concatenate([[False], cut, [False]]).astype(int)))[0]
    dish = np.array([(-0.30, -0.25), (-0.30, 0.11), (-0.25, 0.13), (-0.15, 0.05), (-0.05, 0.025), (0.05, 0.025), (0.15, 0.05), (0.25, 0.13), (0.30, 0.11), (0.30, -0.25)])
    for a, b in zip(edge[::2], edge[1::2]):                  # a gutter at a cutting's foot
        if b - a < 3:
            continue
        u = along(s, float(v[a]), float(v[b - 1]), 2.0)
        p, _d, n = s.at(u)
        l, r = s.edges(u)
        y = (l + s.half - 0.32) if sg > 0 else (r - s.half + 0.32)
        m.sweep(p, n, np.stack([dish + [q, -s.sec.down] for q in y]), "concrete", along=u)
    k = max(1, int(round(s.length / s.span)))
    for i in range(k):
        _stairs(m, s, sg, (i + 0.5) * s.length / k, ground, dish)


def _stairs(m, s, sg, u, ground, dish):
    p, _d, n = s.at(np.array([u]))
    t, left = flat(p, n)
    t, out, o = t[0], left[0] * sg, p[0]
    l, r = (float(x[0]) for x in s.edges(np.array([u])))
    o = o * [1, 1, 0] + left[0] * (l if sg > 0 else r)
    f = float(p[0, 2]) - s.sec.down
    rise, going = 0.20, 0.30
    at = lambda y, w=0.0: np.asarray(ground(o[0] + out[0] * y + t[0] * w, o[1] + out[1] * y + t[1] * w), float)      # noqa: E731
    far = float(at(np.array([s.half + 3.0]))[0])
    way = 1.0 if far > f else -1.0
    y0 = s.half + (0.05 if way > 0 else -0.25)
    kmax = int(24.0 / going)
    y = y0 + going * np.arange(kmax)
    h = f + way * rise * (np.arange(kmax) + (1.0 if way > 0 else 0.0))
    g = np.max([at(y + 0.5 * going, w) for w in (-0.4, 0.4)], 0) if way < 0 else np.min([at(y + 0.5 * going, w) for w in (-0.4, 0.4)], 0)
    if way < 0:                                              # (a tread lies on the slope, never in it)
        h = h + 0.12
    done = g > h - 0.02 if way < 0 else h > g + 0.16
    done[:3] = False
    k = int(done.argmax()) if done.any() else kmax
    if k < 4:
        return
    y, h = y[:k], h[:k]
    c = o + out * (y + 0.5 * going)[:, None] + Z * (h - 0.07)[:, None]
    m.boxes(c, t * 0.45, out * (0.5 * going + 0.025), Z * 0.07, "concrete", 0.012)
    m.boxes(c - Z * 0.14 + out * (0.12 * -way), t * 0.44, out * 0.03, Z * 0.09, "concrete")
    a = o + out * (y[0] - 0.10) + Z * (h[0] - 0.16)
    b = o + out * (y[-1] + going + 0.10) + Z * (h[-1] - 0.16 + way * rise)
    for w in (-0.51, 0.51):
        m.bars([a + t * w], [b + t * w], rect(0.12, 0.34), Z, "concrete")
    far_ = o + out * (y[-1] + going + 0.55) + Z * (h[-1] + (way * rise if way < 0 else 0.0) - 0.07)
    m.boxes([far_], t * 0.60, out * 0.55, Z * 0.09, "concrete", 0.015)
    fence(m, np.array([a, b]) + t * 0.60 + Z * 0.20, 1.0, 1, 1.6)
    q = np.linspace(0.0, 1.0, 7)[:, None]                    # a gutter down the slope beside them
    path = a + (b - a) * q - t * 1.15 + Z * 0.02
    m.sweep(path, np.tile(t[:2], (7, 1)), dish * [0.9, 1.0], "concrete")
    if way < 0:
        m.boxes([path[-1] + out * 0.30 + Z * -0.02], t * 0.45, out * 0.30, Z * 0.10, "concrete", 0.02)
