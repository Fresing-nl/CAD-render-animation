"""A hull from its long lines (task 0837c1; no Blender).

A boat of plate is drawn by a few lines that run from the transom to the stem: keel, chine, sheer. ``loft`` spans plates between them –
straight, or bowed by ``bulge`` for a round bilge –, mirrors them and closes deck and transom: one closed body, so ``core/hull_read.Hull``
can weigh it. ``Body`` is such a solid that others are joined to and cut from (manifold), with its faces sorted by what they are.
Metres; x forward (0 = the middle of her length), y to port, z up from the water she floats in at her usual weight.
"""
from __future__ import annotations

from dataclasses import dataclass

import manifold3d as m3
import numpy as np

from ..vehicles.kit import Part, auto_smooth, weld


@dataclass(frozen=True)
class Line:
    """(x, half breadth, z) points from the transom forward; ``bulge``: how far the plate from this line up to the next one bows out, as a
    share of its breadth; ``rows``: strips in that plate."""
    pts: tuple
    bulge: float = 0.0
    rows: int = 1


def curve(xs, ys, x):
    """A smooth line through points that never overshoots them (Fritsch – Carlson)."""
    xs, ys, x = np.asarray(xs, float), np.asarray(ys, float), np.asarray(x, float)
    if len(xs) == 2:
        return np.interp(x, xs, ys)
    h, d = np.diff(xs), np.diff(ys) / np.diff(xs)
    m = np.zeros(len(xs))
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    i = np.clip(np.searchsorted(xs, x, side="right") - 1, 0, len(xs) - 2)
    t = np.clip((x - xs[i]) / h[i], 0, 1)
    return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])


def sampled(line: Line, n: int):
    """n + 1 points along a line, closer together towards the stem."""
    P = np.asarray(line.pts, float)
    u = np.linspace(0, 1, n + 1)
    u = 1 - (1 - u) ** 1.55
    x = P[0, 0] + (P[-1, 0] - P[0, 0]) * u
    return np.stack([x, curve(P[:, 0], P[:, 1], x), curve(P[:, 0], P[:, 2], x)], 1)


def half(lines, n=48):
    """The plates of one side: rows of points, (rows, n + 1, 3), from the keel up."""
    L = [sampled(q, n) for q in lines]
    out = [L[0]]
    for a, b, q in zip(L, L[1:], lines):
        d = b - a
        w = np.hypot(d[:, 1], d[:, 2])[:, None]
        nrm = np.stack([0 * w[:, 0], d[:, 2], -d[:, 1]], 1) / np.maximum(w, 1e-9)              # out of the plate, in the section's plane
        fine = np.clip(np.maximum(a[:, 1], b[:, 1]) / max(1e-9, np.maximum(a[:, 1], b[:, 1]).max()) * 2.2, 0, 1)[:, None]
        for k in range(1, q.rows + 1):
            t = k / q.rows
            p = a + d * t + nrm * w * q.bulge * 4 * t * (1 - t) * fine
            p[:, 1] = np.maximum(p[:, 1], 0)
            out.append(p)
    return np.array(out)


def loft(lines, y0=0.0, inner=1.0, n=48, camber=0.0):
    """A closed hull -> (V, T). ``y0``: its middle (one hull of a catamaran); ``inner``: the breadth of the side towards the middle of the
    boat, as a share of the outer one."""
    A = half(lines, n)
    r, c = A.shape[:2]
    out = 1.0 if y0 >= 0 else -1.0
    L, R = A.copy(), A.copy()
    L[..., 1] = y0 + A[..., 1] * (1.0 if out > 0 else inner)
    R[..., 1] = y0 - A[..., 1] * (inner if out > 0 else 1.0)
    mid = (L[-1] + R[-1]) / 2
    mid[:, 2] += camber * np.minimum(1, A[-1][:, 1] / max(A[-1][:, 1].max(), 1e-9))
    V = np.concatenate([L.reshape(-1, 3), R.reshape(-1, 3), mid])
    lo, ro, mo = 0, r * c, 2 * r * c
    T = []

    def quad(a, b, d, e):
        T.extend([(a, b, d), (a, d, e)])
    for i in range(r - 1):
        for j in range(c - 1):
            a, b, d, e = i * c + j, i * c + j + 1, (i + 1) * c + j + 1, (i + 1) * c + j
            quad(lo + b, lo + a, lo + e, lo + d)                       # port: seen from port the bow is at the left
            quad(ro + a, ro + b, ro + d, ro + e)
        quad(lo + i * c, ro + i * c, ro + (i + 1) * c, lo + (i + 1) * c)      # transom, seen from astern
        e = c - 1                                                            # a blunt bow (at a stem these are nothing)
        quad(ro + i * c + e, lo + i * c + e, lo + (i + 1) * c + e, ro + (i + 1) * c + e)
    s = (r - 1) * c
    for j in range(c - 1):
        quad(lo + s + j + 1, lo + s + j, mo + j, mo + j + 1)                    # deck
        quad(ro + s + j, ro + s + j + 1, mo + j + 1, mo + j)
    T += [(lo + s, ro + s, mo), (ro + s + c - 1, lo + s + c - 1, mo + c - 1)]
    V, T = weld(V, np.array(T), 1e-6)
    return V, T


def solid(V, T) -> m3.Manifold:
    V, T = weld(np.asarray(V, float), np.asarray(T, int), 1e-5)
    M = m3.Manifold(m3.Mesh(V.astype(np.float32), T.astype(np.uint32)))
    if M.status() != m3.Error.NoError:
        raise ValueError(f"not a closed body: {M.status()}")
    return M if M.volume() > 0 else m3.Manifold(m3.Mesh(V.astype(np.float32), T[:, ::-1].astype(np.uint32)))


def prism(outline, z0, z1) -> m3.Manifold:
    """An outline [(x, y)] pushed up from z0 to z1 (each a number, or outlines may slope with ``slab``)."""
    P = np.asarray(outline, float)
    if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0:
        P = P[::-1]
    return m3.CrossSection([P]).extrude(z1 - z0).translate([0, 0, z0])


def side_prism(outline, y0, y1) -> m3.Manifold:
    """An outline [(x, z)] pushed across the boat from y0 to y1."""
    P = np.asarray(outline, float)
    if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0:
        P = P[::-1]
    return m3.CrossSection([P]).extrude(y1 - y0).transform(np.array([[1., 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]]))


def arrays(M: m3.Manifold):
    me = M.to_mesh64()
    return weld(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int), 1e-5)


def faces(M: m3.Manifold, name: str, sort, angle=28.0, node="body") -> list:
    """The body as parts, one per material: ``sort(middles, normals) -> array of keys``."""
    V, T = arrays(M)
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-15)
    keys = np.asarray(sort(V[T].mean(1), fn))
    out = []
    for k in dict.fromkeys(keys.tolist()):
        out.append(Part(f"{name} {k}".upper(), k, *auto_smooth(V, T[keys == k], angle), node))
    return out


def inset(outline, d):
    """An outline moved in by ``d`` (or out: negative)."""
    P = np.asarray(outline, float)
    if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0:
        P = P[::-1]
    got = m3.CrossSection([P]).offset(-d, m3.JoinType.Miter, 2.0).to_polygons()
    return np.asarray(max(got, key=len), float)
