"""Task 0504: the slings drawn – a round sling (a tube of its EN 1492-2 colour), a flat web sling (a band with sewn
eyes) and a chain (links along the path, G1's link). Plain NumPy: vertices (m) + triangles, as G1's shapes."""

from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, REPO):
    if p not in sys.path:
        sys.path.insert(0, p)

from fresing_render.core import lifting_shapes as LS    # noqa: E402


def resample(P, step):
    """A polyline with points every ``step`` m at most (corners kept)."""
    P = np.asarray(P, float)
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        L = float(np.linalg.norm(b - a))
        if L < 1e-9:
            continue
        k = max(1, int(math.ceil(L / step)))
        for i in range(1, k + 1):
            out.append(a + (b - a) * i / k)
    return np.array(out)


def smooth(P, r, n=4):
    """Round the polyline's corners a little (Chaikin, keeps the ends): a sling never bends sharper than its thickness."""
    P = np.asarray(P, float)
    for _ in range(n):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            Q.append(0.75 * a + 0.25 * b)
            Q.append(0.25 * a + 0.75 * b)
        Q.append(P[-1])
        P = np.array(Q)
    return P


def round_sling(path, d, n=12):
    P = resample(path, max(0.01, d))
    return LS.tube(P, d / 2, n=n)


def band(path, width, thick, across):
    """A flat band along ``path``: its width along ``across`` (unit, e.g. the part's axis), its thickness square to
    both. Returns a Mesh."""
    P = resample(path, max(0.01, width / 2))
    a = np.asarray(across, float)
    Tg = np.gradient(P, axis=0)
    Tg /= np.maximum(1e-12, np.linalg.norm(Tg, axis=1))[:, None]
    Wd = a - Tg * (Tg @ a)[:, None]
    bad = np.linalg.norm(Wd, axis=1) < 1e-6
    Wd[bad] = np.cross(Tg[bad], [0.0, 0.0, 1.0])
    Wd /= np.linalg.norm(Wd, axis=1)[:, None]
    Th = np.cross(Tg, Wd)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    V = []
    for p, w, t in zip(P, Wd, Th):
        for cw, ct in corners:
            V.append(p + cw * width / 2 * w + ct * thick / 2 * t)
    V = np.array(V)
    F = []
    m = len(P)
    for i in range(m - 1):
        for k in range(4):
            a0, a1 = i * 4 + k, i * 4 + (k + 1) % 4
            F.append((a0, a1, a1 + 4, a0 + 4))
    F.append((0, 3, 2, 1))
    F.append(((m - 1) * 4, (m - 1) * 4 + 1, (m - 1) * 4 + 2, (m - 1) * 4 + 3))
    return LS._mesh(V, F)


def eye_loop(at, up, across, length, width, thick, n=20):
    """A sewn eye: the band folded into a loop above ``at`` (the hook seat or the choke point), ``length`` long."""
    up = np.asarray(up, float) / np.linalg.norm(up)
    a = np.asarray(across, float)
    side = np.cross(up, a)
    if np.linalg.norm(side) < 1e-6:
        side = np.cross(up, [1.0, 0.0, 0.0])
    side /= np.linalg.norm(side)
    r = max(0.025, 0.12 * length)
    c = np.asarray(at, float) + up * length / 2
    pts = [c + up * (-length / 2) * math.cos(2 * math.pi * k / n) + side * r * math.sin(2 * math.pi * k / n)
           for k in range(n + 1)]
    return band(pts, width, thick, a)


def bight(at, up, across, r, d, n=16):
    """A round sling's bight over a hook: a ring of radius r (tube d) standing above ``at`` in the plane of up and
    ``across``'s square."""
    up = np.asarray(up, float) / np.linalg.norm(up)
    side = np.cross(up, np.asarray(across, float))
    if np.linalg.norm(side) < 1e-6:
        side = np.cross(up, [1.0, 0.0, 0.0])
    side /= np.linalg.norm(side)
    c = np.asarray(at, float) + up * r * 0.6
    pts = [c + r * (math.cos(2 * math.pi * k / n) * side + 0.8 * math.sin(2 * math.pi * k / n) * up)
           for k in range(n)]
    return LS.tube(pts, d / 2, n=10, closed=True)


def chain(path, d):
    """Links along a polyline, one per pitch (3 d), every other turned 90°; each link along its chord."""
    P = resample(path, d)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    p = 3.0 * d
    link = LS.chain_link(d)
    parts = []
    i = 0
    while (i + 1) * p <= s[-1] + 1e-9:
        a = np.array([np.interp(i * p, s, P[:, k]) for k in range(3)])
        b = np.array([np.interp((i + 1) * p, s, P[:, k]) for k in range(3)])
        z = b - a
        L = np.linalg.norm(z)
        if L < 1e-9:
            i += 1
            continue
        z /= L
        x = np.cross(z, [0.0, 0.0, 1.0]) if abs(z[2]) < 0.99 else np.array([1.0, 0.0, 0.0])
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        ang = (math.pi / 2) * (i % 2)
        xr = x * math.cos(ang) + y * math.sin(ang)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = xr, np.cross(z, xr), z, (a + b) / 2
        parts.append(link.moved(M))
        i += 1
    return LS.join(*parts) if parts else LS.Mesh(np.zeros((0, 3)), np.zeros((0, 3), int))
