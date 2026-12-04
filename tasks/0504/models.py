"""Task 0504: the invented test loads as meshes (m, world, z up) – a pipe, a box beam, a pipe spool with a bend and
flanges, a skid. Made here from numbers only; nothing of any real lift. Each returns (V, T, info)."""

from __future__ import annotations

import math

import numpy as np


def _tube_mesh(path, r, n=48, closed=False):
    """A thin-walled round tube along a polyline (outer skin only, capped), triangles."""
    P = np.asarray(path, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0.0, 0.0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    N = [np.cross(T[0], ref)]
    N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(P)):
        v = N[-1] - T[i] * float(N[-1] @ T[i])
        N.append(v / np.linalg.norm(v))
    N = np.array(N)
    B = np.cross(T, N)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = (P[:, None, :] + r * (np.cos(a)[None, :, None] * N[:, None, :] + np.sin(a)[None, :, None] * B[:, None, :]))
    V = V.reshape(-1, 3)
    F = []
    m = len(P)
    for i in range(m - 1):
        for k in range(n):
            a0, a1 = i * n + k, i * n + (k + 1) % n
            b0, b1 = a0 + n, a1 + n
            F += [(a0, a1, b1), (a0, b1, b0)]
    if not closed:
        V = np.vstack([V, P[0], P[-1]])
        c0, c1 = len(V) - 2, len(V) - 1
        for k in range(n):
            F.append((c0, (k + 1) % n, k))
            F.append((c1, (m - 1) * n + k, (m - 1) * n + (k + 1) % n))
    return V, np.array(F)


def join(*parts):
    V, F, off = [], [], 0
    for v, f in parts:
        V.append(v)
        F.append(f + off)
        off += len(v)
    return np.vstack(V), np.vstack(F)


def pipe(length=6.0, od=0.610, n=48, z=None):
    """A straight pipe along x, its middle at the origin, lying with its bottom on z = 0 (unless z given)."""
    r = od / 2
    zc = r if z is None else z
    V, T = _tube_mesh([(-length / 2, 0, zc), (length / 2, 0, zc)], r, n)
    return V, T, {"name": "Pipe Ø610 × 6 m", "mass": 1110.0 * length / 6.0 * 0 + 186.0 * length, "od": od,
                  "cog": np.array([0.0, 0.0, zc]), "round": True}


def box_beam(length=5.0, b=0.40, h=0.30, chamfer=0.0):
    """A welded box beam along x (sharp corners, or a small chamfer), on z = 0."""
    hb, hh = b / 2, h / 2
    c = chamfer
    if c > 0:
        prof = [(-hb + c, -hh), (hb - c, -hh), (hb, -hh + c), (hb, hh - c), (hb - c, hh), (-hb + c, hh),
                (-hb, hh - c), (-hb, -hh + c)]
    else:
        prof = [(-hb, -hh), (hb, -hh), (hb, hh), (-hb, hh)]
    k = len(prof)
    V = []
    for x in (-length / 2, length / 2):
        for y, zz in prof:
            V.append((x, y, zz + hh))
    V = np.array(V)
    F = []
    for i in range(k):
        j = (i + 1) % k
        F += [(i, j, k + j), (i, k + j, k + i)]
    for i in range(1, k - 1):
        F.append((0, i + 1, i))
        F.append((k, k + i, k + i + 1))
    return V, np.array(F), {"name": "Box beam 400 × 300 × 5 m", "mass": 2.1e3, "cog": np.array([0.0, 0.0, hh]),
                            "round": False}


def spool(od=0.406, run=5.0, leg=2.2, bend_r=0.61, flange_od=0.60, flange_t=0.05, n=40):
    """A pipe spool: a long run along x, a 90° bend (radius 1.5 D) and a shorter leg along +y, welding-neck flanges at
    both ends. Lying flat, its bottom on z = 0."""
    r = od / 2
    zc = r
    pts = [(-run / 2, 0.0, zc), (run / 2 - bend_r, 0.0, zc)]
    for k in range(1, 13):
        t = (math.pi / 2) * k / 12
        pts.append((run / 2 - bend_r + bend_r * math.sin(t), bend_r - bend_r * math.cos(t), zc))
    pts.append((run / 2, leg, zc))
    # resample the straights so the tube frame is smooth
    P = []
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a), np.array(b)
        m = max(1, int(np.linalg.norm(b - a) / 0.25))
        for i in range(m):
            P.append(a + (b - a) * i / m)
    P.append(np.array(pts[-1]))
    body = _tube_mesh(P, r, n)
    fl1 = _tube_mesh([(-run / 2 - flange_t, 0, zc), (-run / 2 + 0.002, 0, zc)], flange_od / 2, n)
    fl2 = _tube_mesh([(run / 2, leg - 0.002, zc), (run / 2, leg + flange_t, zc)], flange_od / 2, n)
    V, T = join(body, fl1, fl2)
    V[:, 2] += flange_od / 2 - r                    # stand on the flanges
    L = run - bend_r + math.pi / 2 * bend_r + leg - bend_r
    mass = L * 120.0 + 2 * 95.0
    # CoG: the run and the leg weighted by length (the bend's share lumped at its middle)
    cx = ((run - bend_r) * (-bend_r / 2) + (math.pi / 2 * bend_r) * (run / 2 - 0.36 * bend_r) + (leg - bend_r) * (run / 2)) / L
    cy = ((math.pi / 2 * bend_r) * (0.36 * bend_r) + (leg - bend_r) * (bend_r + (leg - bend_r) / 2)) / L
    return V, T, {"name": "Pipe spool Ø406 with a 90° bend", "mass": mass, "cog": np.array([cx, cy, zc + flange_od / 2 - r]),
                  "round": True, "od": od}


def skid(length=3.2, width=1.6):
    """A skid: two long HEB-like box rails + cross beams and a vessel (a capped cylinder) on it. Returns the vessel as
    the part to wrap (the skid's own frame is a separate mesh for the picture)."""
    rails = []
    for y in (-width / 2 + 0.1, width / 2 - 0.1):
        v, f, _ = box_beam(length, 0.2, 0.2)
        v[:, 1] += y
        rails.append((v, f))
    for x in (-length / 2 + 0.2, 0.0, length / 2 - 0.2):
        v, f, _ = box_beam(width - 0.4, 0.16, 0.16)
        v = v[:, [1, 0, 2]]
        f = f[:, [0, 2, 1]]
        v[:, 0] += x
        v[:, 2] += 0.02
        rails.append((v, f))
    frame = join(*rails)
    tank = _tube_mesh([(-1.2, 0, 0.85), (1.2, 0, 0.85)], 0.6, 48)
    return frame, tank
