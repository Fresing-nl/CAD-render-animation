"""Loads that swing on the hook (task 0803a): a pendulum under a moving crane, NumPy only, no Blender.

``solve`` gets where the rope hangs from at every frame of the film (world, m) and how far below it the load's centre of
gravity hangs, and gives the rope's direction at every frame. It works with real time, not frames: the points are joined
by a cubic spline and the pendulum is stepped at least ``RATE`` times a second, so 24, 30 and 60 frames per second
swing the same. The same numbers in give the same bits out.

    u'' = (f − (f·u) u) / L − 2 (L'/L) u' − |u'|² u − 2 ζ ω u'          u: unit vector down the rope, f = g − a

(the exact equation of a point mass on a rope whose length L changes; ω² = g / L, ζ = the share of critical damping).

**Films run faster than cranes.** A 60 m boom that slews 90° in 4 s moves its head at up to 47 m/s: a real load would go
over the top. So the push of the crane, a, is limited softly to what gives about the style's largest angle
(``soft``): below half that the swing is exact physics, above it only the size is held back – never the timing. A crane
also cannot start in no time: a passes a short lag (``LAG``), which makes a step without easing independent of the
frame rate too.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

G = 9.81
RATE = 240.0             # steps per second at least
LAG = 0.12               # s: time constant (twice) of the crane's push
SHORTEST = 0.5           # m: a rope shorter than this swings as one of this length
LIFT = 0.3 * G           # the largest up / down push of the hoist that is felt (the rope never goes slack)
WIND = 2.0               # per second: the rope's length changes at most this share of itself in the damping (a hoist in no time)
HAND = 1.0               # extra damping (share of critical) while the load is guided at the ground


@dataclass(frozen=True)
class Style:
    top: float           # rad: the largest angle from plumb
    zeta: float          # damping, share of critical


STYLES = {"CALM": Style(math.radians(3.0), 0.12), "LIVELY": Style(math.radians(8.0), 0.05)}


def soft(x, lim):
    """The factor that keeps a size ``x`` (>= 0) under ``lim``: 1 for small x (0.985 at half the limit)."""
    return (1.0 + (x / lim) ** 4) ** -0.25


def spline(y: np.ndarray, dt: float) -> np.ndarray:
    """The second derivatives at the points of the natural cubic spline through ``y`` (n, k), ``dt`` apart."""
    n = len(y)
    m = np.zeros_like(y)
    if n < 3:
        return m
    d = 6.0 * (y[2:] - 2.0 * y[1:-1] + y[:-2]) / dt ** 2
    c = np.empty(n - 2)
    c[0] = 0.25
    d[0] = d[0] / 4.0
    for i in range(1, n - 2):
        w = 1.0 / (4.0 - c[i - 1])
        c[i] = w
        d[i] = (d[i] - d[i - 1]) * w
    for i in range(n - 4, -1, -1):
        d[i] -= c[i] * d[i + 1]
    m[1:-1] = d
    return m


def jumps(p: np.ndarray, fps: float) -> list[int]:
    """The frames (index) at which the crane stands somewhere else at once (a pose in no time): the swing starts again."""
    if len(p) < 3:
        return []
    v = np.linalg.norm(np.diff(p, axis=0), axis=1) * fps
    side = np.maximum(np.r_[0.0, v[:-1]], np.r_[v[1:], 0.0])
    return [int(i) + 1 for i in np.nonzero(v > 5.0 * side + 6.0)[0]]


def solve(pivot, length, fps: float, style: Style, hold=None, start=None) -> np.ndarray:
    """The rope's direction (n, 3; unit, world) at every frame. ``pivot`` (n, 3) m, ``length`` (n) m from the pivot to
    the centre of gravity. ``hold`` (n) 0 … 1: 1 = guided by hand (no swing left). ``start``: the first direction
    (plumb when None; a test pulls the load aside)."""
    p = np.asarray(pivot, float)
    n = len(p)
    L = np.maximum(np.broadcast_to(np.asarray(length, float), (n,)), SHORTEST)
    hold = np.zeros(n) if hold is None else np.asarray(hold, float)
    out = np.tile([0.0, 0.0, -1.0], (n, 1))
    edges = [0, *sorted({*jumps(p, fps), *jumps(L[:, None], fps)}), n]
    for a, b in zip(edges[:-1], edges[1:]):
        out[a:b] = _run(p[a:b], L[a:b], hold[a:b], fps, style, start if a == 0 else None)
    return out


def _run(p, L, hold, fps, style, start):
    n = len(p)
    dt = 1.0 / fps
    sub = max(1, math.ceil(RATE / fps - 1e-9))
    h = dt / sub
    acc = spline(p, dt).tolist()
    Lm = spline(L[:, None], dt)[:, 0].tolist()
    L, hold = L.tolist(), hold.tolist()
    lim = G * math.tan(style.top) / 2.0
    out = np.empty((n, 3))
    u = [0.0, 0.0, -1.0] if start is None else [float(x) / math.sqrt(sum(float(y) ** 2 for y in start)) for x in start]
    s = [*u, 0.0, 0.0, 0.0, *acc[0], *acc[0]]          # direction, its rate, the lagged push (two stages)
    out[0] = u

    def rate(s, i, x):
        ux, uy, uz, vx, vy, vz, b0, b1, b2, c0, c1, c2 = s
        y = 1.0 - x
        a0, a1 = acc[i], acc[i + 1]
        l0, l1, m0, m1 = L[i], L[i + 1], Lm[i], Lm[i + 1]
        ln = y * l0 + x * l1 + ((y ** 3 - y) * m0 + (x ** 3 - x) * m1) * dt * dt / 6.0
        ln = max(ln, SHORTEST)                      # (the spline swings past the ends of a very fast hoist)
        dl = (l1 - l0) / dt + ((1.0 - 3.0 * y * y) * m0 + (3.0 * x * x - 1.0) * m1) * dt / 6.0
        k = soft(math.hypot(c0, c1), lim)
        fx, fy, fz = -c0 * k, -c1 * k, -G - c2 * soft(abs(c2), LIFT)
        fu = fx * ux + fy * uy + fz * uz
        vv = vx * vx + vy * vy + vz * vz
        z = style.zeta + HAND * (y * hold[i] + x * hold[i + 1])
        d = 2.0 * max(-WIND, min(WIND, dl / ln)) + 2.0 * z * math.sqrt(G / ln)
        return (vx, vy, vz,
                (fx - fu * ux) / ln - d * vx - vv * ux,
                (fy - fu * uy) / ln - d * vy - vv * uy,
                (fz - fu * uz) / ln - d * vz - vv * uz,
                (y * a0[0] + x * a1[0] - b0) / LAG, (y * a0[1] + x * a1[1] - b1) / LAG,
                (y * a0[2] + x * a1[2] - b2) / LAG,
                (b0 - c0) / LAG, (b1 - c1) / LAG, (b2 - c2) / LAG)

    for i in range(n - 1):
        for j in range(sub):
            x0, x1 = j / sub, (j + 1) / sub
            xm = (x0 + x1) / 2.0
            k1 = rate(s, i, x0)
            k2 = rate([a + 0.5 * h * b for a, b in zip(s, k1)], i, xm)
            k3 = rate([a + 0.5 * h * b for a, b in zip(s, k2)], i, xm)
            k4 = rate([a + h * b for a, b in zip(s, k3)], i, x1)
            s = [a + h / 6.0 * (b + 2.0 * c + 2.0 * d + e) for a, b, c, d, e in zip(s, k1, k2, k3, k4)]
            r = 1.0 / math.sqrt(s[0] ** 2 + s[1] ** 2 + s[2] ** 2)
            s[0], s[1], s[2] = s[0] * r, s[1] * r, s[2] * r
            w = s[0] * s[3] + s[1] * s[4] + s[2] * s[5]      # the rate stays square to the rope
            s[3], s[4], s[5] = s[3] - w * s[0], s[4] - w * s[1], s[5] - w * s[2]
        out[i + 1] = s[:3]
    return out


def angles(u: np.ndarray) -> np.ndarray:
    """Each direction's angle from plumb (rad)."""
    return np.arctan2(np.hypot(u[:, 0], u[:, 1]), -u[:, 2])


def shown(u: np.ndarray, style: Style) -> np.ndarray:
    """The directions drawn: never past the style's largest angle (a rolling ship can work a swing up)."""
    a = angles(u)
    b = a * soft(a, style.top)
    e = u[:, :2] / np.maximum(np.hypot(u[:, 0], u[:, 1]), 1e-12)[:, None]
    return np.c_[e * np.sin(b)[:, None], -np.cos(b)]


def turn(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    """(n, 3): the turn vectors (axis x angle) that take the unit vectors ``a`` onto ``b``, times ``share``."""
    c = np.cross(a, b)
    s = np.linalg.norm(c, axis=1)
    ang = np.arctan2(s, np.einsum("ij,ij->i", a, b))
    return c * np.where(s > 1e-12, ang / np.maximum(s, 1e-12), 0.0)[:, None] * share[:, None]


def matrices(rv: np.ndarray) -> np.ndarray:
    """(n, 3, 3) rotation matrices of turn vectors (Rodrigues)."""
    t = np.linalg.norm(rv, axis=1)
    k = rv / np.maximum(t, 1e-15)[:, None]
    K = np.zeros((len(rv), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 2] = -k[:, 2], k[:, 1], -k[:, 0]
    K[:, 1, 0], K[:, 2, 0], K[:, 2, 1] = k[:, 2], -k[:, 1], k[:, 0]
    return np.eye(3) + np.sin(t)[:, None, None] * K + (1.0 - np.cos(t))[:, None, None] * (K @ K)


GUIDED = 1.0             # m: this near the place where the load is set down (or picked up) hands guide it


def lows(z: np.ndarray, eps: float = 1e-3) -> list[tuple]:
    """(first, last) frame of each stretch where the hook stands lowest: before it came down (or the film starts), after
    it goes up (or the film ends)."""
    out, n, i = [], len(z), 0
    while i < n:
        j = i
        while j + 1 < n and abs(z[j + 1] - z[i]) <= eps:
            j += 1
        if (i == 0 or z[i - 1] > z[i]) and (j == n - 1 or z[j + 1] > z[j]):
            out.append((i, j))
        i = j + 1
    return out


def guided(p: np.ndarray, touch, near: float = GUIDED) -> np.ndarray:
    """(n) 0 … 1, 1 = held by hand. ``p`` (n, 3): where the hook is (m, in what the crane stands on); ``touch``: the
    frames at which the load stands on something. From each of them the load is let go over the first ``near`` m on its
    way off, and taken hold of over the last ``near`` m on its way there – whichever way it goes."""
    n = len(p)
    out = np.zeros(n)
    for f in touch:
        far = np.linalg.norm(p - p[f], axis=1) / near
        for step in (-1, 1):
            i = f
            while 0 <= i < n and far[i] < 1.0:
                x = float(far[i])
                out[i] = max(out[i], 1.0 - x * x * (3.0 - 2.0 * x))
                i += step
    return out
