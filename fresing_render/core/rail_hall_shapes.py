"""An inspection pit between the rails, racks with spare wheels and axles, the rails of a port crane (task 0904g). No Blender.

Sizes: ``tasks/0904/REF-track.md``. The hole a pit needs in a floor is ``pit_box``; the floor itself is cut by ``blender/rail_works.py``."""

from __future__ import annotations

import math

import numpy as np

from . import rail_works as RW
from .rail_bridge_shapes import along, flat
from .rail_work_mesh import Mesh, angle, i_beam, rect, tube

Z = np.array([0.0, 0.0, 1.0])
PIT_WALL = 0.98                  # m from the middle to the coping's outer edge
PIT_IN = 0.52                    # m from the middle to the pit's wall
STEP_UP, STEP_ON = 0.207, 0.27   # a pit's stairs
BEAM = 0.62                      # half a crane rail's concrete beam, m


def build(s: RW.Site, ground) -> Mesh:
    m = Mesh(int(s.a * 10) + 5)
    {"pit": _pit, "stands": _stands, "craneway": _craneway}[s.kind.id](m, s, ground)
    return m


def pit_box(s: RW.Site) -> tuple:
    """(middle, ahead, half its length, half its width, how deep) of the hole a pit needs in the floor."""
    p, d, _n = s.at(np.array([0.5 * s.length]))
    return p[0], d[0], 0.5 * s.length + 0.02, PIT_WALL - 0.02, RW.PIT_DEEP + 0.5


def _line(s, ground):
    u = along(s, 0.0, s.length, 2.5)
    p, _d, n = s.at(u)
    return u, p, n


# --------------------------------------------------------------------------------------------------------------------

def _pit(m, s, ground):
    """A concrete trough with the rails on its walls, a gutter, lamps in the walls and stairs at both ends."""
    u, p, n = _line(s, ground)
    g = 0.5 * s.track.gauge
    r = s.track.rail
    deep = RW.PIT_DEEP
    lift = max(float(np.median(p[:, 2] - ground(p[:, 0], p[:, 1]))), 0.0)
    top = -0.003 if lift < 0.05 else -0.02                 # flush with the floor, or a plinth on it
    foot, head = 0.5 * r.foot, r.head
    base = -r.height - 0.012
    for sg in (1.0, -1.0):
        # the wall the rail stands on; beside it the coping up to the floor
        wall = np.array([(PIT_IN, -deep), (PIT_IN, base - 0.05), (PIT_IN + 0.012, base - 0.038), (PIT_IN + 0.012, base), (PIT_WALL - 0.2, base), (PIT_WALL - 0.2, -deep)]) * (sg, 1.0)
        m.sweep(p, n, wall, "concrete", along=u, up=wall[:, 1])
        out = g + head + 0.035
        cope = np.array([(out, base), (PIT_WALL, base), (PIT_WALL, top), (out + 0.008, top), (out, top - 0.008)]) * (sg, 1.0)
        m.sweep(p, n, cope, "concrete", along=u, up=cope[:, 1])
        # a steel angle guards the coping's edge, a yellow line warns of it
        lip = np.array([(PIT_WALL - 0.10, top), (PIT_WALL, top), (PIT_WALL, top + 0.0015), (PIT_WALL - 0.10, top + 0.0015)]) * (sg, 1.0)
        m.sweep(p, n, lip, "paint", along=u)
        # the rail's plates and clips
        k = max(2, int(s.length / 0.65))
        v = (np.arange(k) + 0.5) * s.length / k
        P, _d, N = s.at(v)
        t, left = flat(P, N)
        c = P + left * sg * g + Z * (base + 0.006)
        m.boxes(c, t * 0.08, left * (foot + 0.075), Z * 0.006, "steel", low=0.3)
        for e in (1.0, -1.0):
            q = c + left * e * (foot + 0.028) + Z * 0.02
            m.boxes(q, t * 0.03, left * 0.030, Z * 0.012, "steel", edge=0.006, low=0.3)
            m.bolts(q + Z * 0.012, Z, 0.015, 0.018)
    # the floor with a gutter in its middle, under gratings
    fl = np.array([(-PIT_IN - 0.05, -deep - 0.2), (PIT_IN + 0.05, -deep - 0.2), (PIT_IN + 0.05, -deep + 0.012), (0.11, -deep), (0.10, -deep - 0.07), (-0.10, -deep - 0.07),
                   (-0.11, -deep), (-PIT_IN - 0.05, -deep + 0.012)])
    m.sweep(p, n, fl, "concrete", along=u, up=fl[:, 0], low=9.0)
    k = max(1, int(s.length / 0.034))
    if k < 6000:
        P, _d, N = s.at((np.arange(k) + 0.5) * s.length / k)
        t, left = flat(P, N)
        m.boxes(P - Z * (deep + 0.012), t * 0.0025, left * 0.105, Z * 0.012, "zinc", low=0.2)
    # the way down: stairs at both ends
    steps = int(round((deep + top) / STEP_UP)) - 1
    up = (deep + top) / (steps + 1)
    long_ = steps * STEP_ON
    both = s.length > 2.0 * long_ + 2.5
    for end, way in ((0.0, 1.0), (s.length, -1.0)):
        P, _d, N = s.at(np.array([end]))
        t, left = flat(P, N)
        t, left, o = t[0] * way, left[0], P[0]
        m.boxes([o + t * 0.06 + Z * (0.5 * (top - deep) - 0.1)], [t * 0.10], [left * (PIT_IN + 0.02)], [Z * (0.5 * (deep + top) + 0.1)], "concrete", edge=0.008, low=0.4)
        if end > 0.0 and not both:
            continue
        i = np.arange(steps)
        h = deep + top - up * (i + 1)
        c = o + t * (0.16 + (i[:, None] + 0.5) * STEP_ON) + Z * (-deep + 0.5 * h[:, None])
        m.boxes(c, np.tile(t * 0.5 * STEP_ON, (steps, 1)), left * (PIT_IN + 0.01), Z * (0.5 * h[:, None]), "concrete", edge=0.006, low=0.3)
        nose = o + t * (0.16 + (i[:, None] + 1.0) * STEP_ON - 0.02) + Z * (-deep + h[:, None] + 0.001)
        m.boxes(nose, np.tile(t * 0.02, (steps, 1)), left * (PIT_IN - 0.02), Z * 0.002, "paint", low=0.3)
    # lamps let into both walls, a cable pipe under them
    a, b = (long_ + 0.7, s.length - (long_ if both else 0.0) - 0.7)
    k = max(1, int(round((b - a) / 2.4)))
    v = a + (np.arange(k) + 0.5) * (b - a) / k
    P, _d, N = s.at(v)
    t, left = flat(P, N)
    for sg in (1.0, -1.0):
        c = P + left * sg * (PIT_IN - 0.012) - Z * 0.52
        m.boxes(c, t * 0.64, left * 0.022, Z * 0.075, "zinc", edge=0.006, low=0.2)
        m.boxes(c - left * sg * 0.023, t * 0.60, left * 0.003, Z * 0.045, "lamp", low=0.2)
        w = along(s, 0.25, s.length - 0.25, 2.5)
        q, _d, nn = s.at(w)
        f, l_ = flat(q, nn)
        q = q + l_ * sg * (PIT_IN - 0.022) - Z * 0.70
        m.bars(q[:-1], q[1:], tube(0.014, 8), Z, "zinc", smooth=True)


# --------------------------------------------------------------------------------------------------------------------

def lathe(m, O, axis, prof, mat, n=36, smooth=True):
    """Turned pieces: middles ``O`` (k, 3), the axis they turn about, ``prof`` (j, 2) = (along the axis, radius), a closed ring or from axis to axis."""
    O = np.asarray(O, float).reshape(-1, 3)
    a = np.asarray(axis, float)
    x = np.array([a[1], -a[0], 0.0]) / math.hypot(a[0], a[1])
    w = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    R = np.cos(w)[:, None] * x + np.sin(w)[:, None] * Z
    prof = np.asarray(prof, float)
    j = len(prof)
    V = O[:, None, None] + prof[None, None, :, :1] * a + prof[None, None, :, 1:] * R[None, :, None]
    i, k = (v.ravel() for v in np.meshgrid(np.arange(n), np.arange(j - 1), indexing="ij"))
    f = np.stack([i * j + k, (i + 1) % n * j + k, (i + 1) % n * j + k + 1, i * j + k + 1], 1)
    # against the clock seen from outside: decided once, on the first piece
    P = V[0].reshape(-1, 3) - O[0]
    c = P[f]
    vol = (np.cross(c[:, 0], c[:, 1]) * c[:, 2]).sum() + (np.cross(c[:, 0], c[:, 2]) * c[:, 3]).sum()
    if vol < 0:
        f = f[:, ::-1]
    F = (f[None] + (np.arange(len(O)) * n * j)[:, None, None]).reshape(-1, 4)
    ring = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    at = np.empty((len(O), n, j, 3))
    at[..., 0], at[..., 1], at[..., 2] = (w * float(prof[:, 1].max()))[None, :, None], ring, m.rng.random(len(O))[:, None, None]
    m.add(V.reshape(-1, 3), F, mat, at.reshape(-1, 3), np.full(V.size // 3, 0.3), smooth, closed=False)


def wheelset(m, O, axis, gauge: float, dia: float, discs, painted):
    """Wheelsets standing on rails whose tops lie under ``O`` (k, 3) (their axles' middles): rusty wheels with bright treads, an axle, brake discs."""
    r = 0.5 * dia
    in_ = 0.5 * gauge - 0.0375                             # half the way between the wheels' backs (1360 for 1435)
    O, axis = np.asarray(O, float).reshape(-1, 3), np.asarray(axis, float)
    for sg in (1.0, -1.0):
        a = axis * sg
        # outwards from the back: flange, tread, rim, web, hub
        tread = [(in_ + 0.004, r + 0.020), (in_ + 0.012, r + 0.028), (in_ + 0.020, r + 0.026), (in_ + 0.030, r + 0.008), (in_ + 0.040, r + 0.001), (in_ + 0.080, r), (in_ + 0.128, r - 0.003),
                 (in_ + 0.135, r - 0.010)]
        lathe(m, O, a, tread, "rail")
        face = [(in_ + 0.135, r - 0.010), (in_ + 0.135, r - 0.062), (in_ + 0.105, r - 0.075), (in_ + 0.088, 0.62 * r), (in_ + 0.100, 0.150), (in_ + 0.150, 0.138), (in_ + 0.150, 0.092)]
        lathe(m, O, a, face, "dark")
        back = [(in_ - 0.030, 0.092), (in_ - 0.030, 0.138), (in_ + 0.045, 0.150), (in_ + 0.062, 0.62 * r), (in_ + 0.040, r - 0.075), (in_, r - 0.062), (in_, r + 0.012), (in_ + 0.004, r + 0.020)]
        lathe(m, O, a, back, "dark")
        axle = [(0.0, 0.080), (in_ - 0.08, 0.080), (in_ - 0.03, 0.092), (in_ + 0.15, 0.092), (in_ + 0.19, 0.070), (in_ + 0.40, 0.065), (in_ + 0.405, 0.060), (in_ + 0.405, 0.0)]
        lathe(m, O, a, axle, "paint", n=20)
        if discs.any():
            q = 0.27
            lathe(m, O[discs], a, [(q - 0.055, 0.10), (q - 0.055, 0.30), (q - 0.035, 0.305), (q - 0.035, 0.295), (q + 0.035, 0.295), (q + 0.035, 0.305), (q + 0.055, 0.30), (q + 0.055, 0.10)], "rail")


def _stands(m, s, ground):
    """A pair of rails on low steel beams beside the track, a wheelset on it every ``span`` metres, held by wedges."""
    g = 0.5 * s.track.gauge
    for sg in s.sides:
        off = sg * (max(s.half, 1.75) + 1.1 + g)
        k = max(1, int(s.length / s.span))
        v = (np.arange(k) + 0.5) * s.length / k
        P, _d, N = s.at(v)
        t, left = flat(P, N)
        axis = left[len(left) // 2]
        u = along(s, 0.0, s.length, 3.0)
        p, _d, n = s.at(u)
        _t, l_ = flat(p, n)
        q = p + l_ * off
        q[:, 2] = np.max([ground(*(q + l_ * w)[:, :2].T) for w in (-g, 0.0, g)], axis=0) + 0.02
        floor = float(q[:, 2].max())
        q[:, 2] = floor
        high = 0.18
        for e in (g, -g):                                  # a beam with a flat bar on it is the rail
            a, b = q[:-1] + l_[:-1] * e, q[1:] + l_[1:] * e
            m.bars(a + Z * (0.5 * high - 0.01), b + Z * (0.5 * high - 0.01), i_beam(0.12, high - 0.02, 0.012, 0.008), Z, "paint")
            m.bars(a + Z * (high - 0.01), b + Z * (high - 0.01), rect(0.05, 0.02), Z, "rail")
        c = max(2, int(math.ceil(s.length / 1.5)) + 1)
        w, _d, nn = s.at(np.linspace(0.1, s.length - 0.1, c))
        tt, ll = flat(w, nn)
        w = w + ll * off
        w[:, 2] = floor
        m.bars(w - ll * (g + 0.12) + Z * 0.035, w + ll * (g + 0.12) + Z * 0.035, angle(0.07, 0.008), Z, "paint")
        for e in (g + 0.13, -g - 0.13):                    # feet
            m.boxes(w + ll * e - Z * 0.01, tt * 0.07, ll * 0.07, Z * 0.012, "paint", low=0.2)
            m.bolts(w + ll * e + Z * 0.002, Z, 0.012, 0.015)
        rng = np.random.default_rng(int(s.a * 7) + int(sg) + 3)
        full = rng.random(k) > 0.12
        full[0] = True
        dia = 0.92 - 0.05 * rng.random()
        O = P + left * off
        O[:, 2] = floor + high + 0.5 * dia
        O = O[full]
        T = t[full]
        wheelset(m, O, axis, s.track.gauge, dia, rng.random(len(O)) > 0.5, None)
        for e in (g + 0.03, -g - 0.03):                    # wedges on both sides of every wheel
            for f in (1.0, -1.0):
                A = O - Z * (0.5 * dia) + axis * e
                x = math.sqrt(max((0.5 * dia) ** 2 - (0.5 * dia - 0.09) ** 2, 0.0))
                for a, d in zip(A, T):
                    m.plate([a + d * f * 0.13, a + d * f * (x + 0.10), a + d * f * (x + 0.06) + Z * 0.09, a + d * f * x + Z * 0.09], axis, 0.05, "timber")


# --------------------------------------------------------------------------------------------------------------------

def _craneway(m, s, ground):
    """One heavy rail on each side of the track, on a concrete beam, with a stop at each end."""
    u = along(s, 0.0, s.length, 4.0)
    p, _d, n = s.at(u)
    t, left = flat(p, n)
    for sg in (1.0, -1.0):
        q = p + left * sg * 0.5 * s.span
        g = np.min([ground(*(q + left * w)[:, :2].T) for w in (-1.0, 0.0, 1.0)], axis=0)
        most = np.max([ground(*(q + left * w)[:, :2].T) for w in (-0.5, 0.0, 0.5)], axis=0)
        flush = float((q[:, 2] - most).max()) < 0.25       # on a quay's floor: the rail lies in a slot, level with it
        z = np.full(len(q), 0.0)
        # the beam, level with the rails of the track; as deep as the ground lies under it
        deep = np.maximum(q[:, 2] - g + 0.35, 0.65)
        lip = float((q[:, 2] - most).max()) - 0.005 if flush else 0.055      # (a hair over the floor)
        a, slot = BEAM, 0.115
        prof = np.empty((len(q), 12, 2))
        prof[:, :, 0] = np.array([-a, -a, -a + 0.02, -slot, -slot, -slot + 0.001, slot - 0.001, slot, slot, a - 0.02, a, a])
        up = np.array([0.0, -lip - 0.02, -lip, -lip, -0.10, -0.175, -0.175, -0.10, -lip, -lip, -lip - 0.02, 0.0])
        prof[:, :, 1] = up
        prof[:, 0, 1] = prof[:, 11, 1] = -deep
        m.sweep(q, n, prof, "concrete", along=u, up=np.array([1.2, 0.7, 0.68, 0.2, 0.1, 0.05, 0.0, 0.1, 0.2, 0.68, 0.7, 1.2]))
        # the rail: low, broad, a head of 120 mm
        h, f, w = 0.150, 0.110, 0.030
        rail = np.array([(-f, -h), (f, -h), (f, -h + 0.018), (w, -h + 0.045), (w, -0.060), (0.060, -0.045), (0.060, -0.012), (0.048, 0.0), (-0.048, 0.0), (-0.060, -0.012), (-0.060, -0.045),
                         (-w, -0.060), (-w, -h + 0.045), (-f, -h + 0.018)])
        q_ = q + Z * (z[:, None] + 0.002)
        m.sweep(q_, n, rail, "rail", along=u, low=0.0)
        base = q - Z * 0.1615
        m.bars(base[:-1], base[1:], rect(0.225, 0.02), Z, "steel")
        k = max(2, int(s.length / 0.75))
        if k < 4000:
            v = (np.arange(k) + 0.5) * s.length / k
            P, _d, N = s.at(v)
            T, L = flat(P, N)
            c = P + L * sg * 0.5 * s.span
            for e in (1.0, -1.0):
                x = c + L * e * 0.092 - Z * 0.118
                m.boxes(x, T * 0.045, L * 0.020, Z * 0.013, "steel", edge=0.004, low=0.2)
                m.bolts(x + Z * 0.013, Z, 0.013, 0.02)
        for end, way in ((0, 1.0), (-1, -1.0)):            # the stop: a plate on a slanting beam, a rubber buffer
            d, l_ = t[end] * way, left[end]
            o = q[end] + d * 0.35
            m.boxes([o + d * 0.35 - Z * (lip - 0.012)], [d * 0.62], [l_ * 0.24], [Z * 0.014], "paint", low=0.2)
            top = o + Z * 0.72
            for e in (0.13, -0.13):
                m.bars([o + d * 0.62 + l_ * e], [top + d * 0.56 + l_ * e], i_beam(0.14, 0.16, 0.012, 0.008), d, "paint")
                m.bars([o - d * 0.15 + l_ * e], [top + d * 0.42 + l_ * e], i_beam(0.10, 0.12, 0.010, 0.007), Z, "paint")
            m.boxes([o + d * 0.655 + Z * 0.60], [d * 0.014], [l_ * 0.24], [Z * 0.20], "paint", edge=0.004, low=0.2)
            m.bars([o + d * 0.665 + Z * 0.62], [o + d * 0.90 + Z * 0.62], tube(0.115, 20), Z, "rubber", smooth=True)
            x = np.array([(a, b) for a in (-0.18, 0.18) for b in (-0.12, 0.10, 0.85)])
            m.bolts(o + l_ * x[:, :1] + d * x[:, 1:] - Z * (lip - 0.026), Z, 0.02, 0.025)
